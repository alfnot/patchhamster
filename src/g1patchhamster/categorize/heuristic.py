"""First-pass Oberkategorie heuristic from filename and module signature.

Deliberately simple and meant to be measured, not perfected up front -
that measurement is the actual point of Arbeitspaket 4 (Auftrag Abschnitt
10, "Der eigentliche Gewinn").

Matching works on **tokens**, not raw substrings or plain \\b-anchored
regex. Two things forced this design, found while writing tests against
Auftrag Abschnitt 5 Punkt 2's two documented real bugs:

1. Plain substring matching reintroduces exactly those bugs: "seq" would
   still be found inside concatenated "Amps"+"EqLow", "arp" could in
   principle surface inside an unrelated longer word.
2. Strict \\b word-boundary regex overcorrects: real archive filenames are
   heavily camelCase-concatenated with no separator at all ("DeepBass01",
   "TR909Kick", "BrassyBass01" - all seen in the Schritt-2 sample). \\b
   does not fire between two letters or between a letter and a digit, so
   "Bass" in "DeepBass01" would never match under \\bbass\\b either -
   caught by this module's own test suite before this file was committed.

The fix: split the filename stem into tokens at camelCase and digit/letter
boundaries ("DeepBass01" -> ["Deep", "Bass", "01"], "AmpsEqLow" ->
["Amps", "Eq", "Low"] - "seq" never re-forms because "Eq" and "Low" are
separate tokens), then match keywords against whole tokens, case-
insensitive. This satisfies real concatenated names while keeping the
Auftrag 5.2 bugs unreproducible - both are covered by regression tests.

**Update after the first Arbeitspaket-4 measurement** (MultiSounds 0.0%,
Effect 2.6%, Synth 4.0% - Auftraggeber-Rueckmeldung 2026-08-06): new
keywords were cross-checked against taxonomy.py's own measured mapping
before being added, not picked from intuition. That cross-check caught two
pre-existing mistakes in the *original* keyword sets, not just gaps in the
three weak ones - "atmo"/"atmosphere" was filed under Pad even though
ATMOSPHERES 3.03 measures to Effect, and "string"/"strings" was filed
under Pad even though STRINGS 3.03 measures to EmulationsOfInstruments.
Both moved to match the measured ground truth. "dual" and "orchestra"/
"orch" were added to Pad instead of the more obvious-sounding MultiSounds,
because DUAL SOUND 3.03 and ORCHESTRA and ORCH HIT 3.03 both measure to
Pad, not MultiSounds - MultiSounds still has no Smith_Tony category to
crib keywords from (Vorschlag Abschnitt 4: no dominant hash-overlap
mapping exists for it at all), so its keywords below are a genuine guess,
unlike every other category's.

**Update after the undetermined-files sample (11'642 files, 200 sampled,
Auftraggeber-Rueckmeldung 2026-08-06):** two more fixes.

1. Acronym-prefixed compound words did not tokenize: "FMBass04" produced
   one token "fmbass" (never matching the existing "bass" keyword) because
   the only camelCase rule split lowercase->uppercase, and there is no
   lowercase letter between the "M" and "B" in "FMBass" for it to anchor
   on. Added a second camelCase rule for the acronym case (uppercase
   letter followed by an uppercase+lowercase word start), the standard
   fix for this class of tokenizer gap. Verified against every existing
   tokenize()/guess_from_filename() test case before committing to it -
   none of them change; "TR909Kick" continues to split on the digit
   boundary as before, "AmpsEqLow" has no consecutive-uppercase run so the
   new rule never touches the Auftrag 5.2 regression case.
2. A handful of new keywords, each grounded the same way as before (a
   taxonomy.py category name, not intuition): "koto" (GUITAR,SITAR,
   KOTO 3.03 - was already cited in this module's own comment but never
   actually added, a plain oversight), "noise" (EFFECTS & NOISE 3.03),
   "lfo" (LFO,S&H,TREMELO 3.03, alongside the already-present "tremolo").
   "hoover" (Synth) and "echo"/"impulse" (Effect) have no taxonomy
   category to cite - a rave "hoover" lead/bass sound and delay/convolution
   reverb are well-known enough domain terms to include anyway, but this
   is judgement, not measurement, and flagged as such.
   Deliberately still excluded: "filter" and "scratch" - both appear
   across patches of essentially every category (a filter sweep showcase
   is just as often a Synth patch as an Effect patch) with no taxonomy
   category name to settle the question either way; adding either would
   be a guess dressed up as a measurement.

**No Oberkategorie "Arp" any more** (Auftrag Abschnitt 198.2 E4, 201.2 (1)
and (2), 202.2 (1); Aufgabe 380). The keyword set Arp ("arp", "arpeggio",
"arpeggiator") is gone. The token "arp" is ambiguous - the ARP synthesizer
company as often as an arpeggio - and arpeggio is a way of playing, not a
kind of sound, so it became a tag instead (categorize/tags.py). What is
left in its place, at the same position in the order (after Drum, before
Bass), is variant V2 of Bericht 369: the token "arp" together with an ARP
model name makes the file `Synth` with Unterkategorie `ARP`, the same
place Tony Smyth's folder ARP now lands in (taxonomy.py). The model names
are matched as substrings of the whole name, not as tokens, because
tokenize drops digits and "2600" is by far the most frequent of them
(Bericht 367, B.2: 43 of the 47 groups).
"""

from __future__ import annotations

import re

from g1patchhamster.modules.features import PURE_EFFECT
from g1patchhamster.modules.properties import PatchProperties

_TOKEN_SPLIT_RE = re.compile(r"[A-Za-z]+")


def tokenize(stem: str) -> list[str]:
    spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stem)
    spaced = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", spaced)  # acronym|Word boundary, e.g. "FM|Bass"
    spaced = re.sub(r"(?<=[A-Za-z])(?=[0-9])", " ", spaced)
    spaced = re.sub(r"(?<=[0-9])(?=[A-Za-z])", " ", spaced)
    return [t.lower() for t in _TOKEN_SPLIT_RE.findall(spaced)]


# Oberkategorie -> set of whole-token keywords (lowercase). Checked in this
# order; first category with a matching token wins. The ARP synthesizer
# rule below is checked right after the set named in _ARP_SYNTH_AFTER.
_KEYWORD_SETS: list[tuple[str, frozenset[str]]] = [
    ("Drum", frozenset({
        "kick", "snare", "hihat", "hat", "drum", "drums", "perc", "percussion",
        "clap", "tom", "cymbal", "ride", "conga", "bongo", "shaker",
    })),
    ("Bass", frozenset({"bass", "sub"})),
    ("Lead", frozenset({"lead", "solo"})),
    ("Pad", frozenset({
        "pad", "ambient", "drone", "dual", "orchestra", "orch",  # dual/orchestra: DUAL SOUND, ORCHESTRA and ORCH HIT measure to Pad
    })),
    ("Keys", frozenset({"piano", "epiano", "organ", "clav", "rhodes", "wurli", "accordion", "harpsichord"})),
    ("EmulationsOfInstruments", frozenset({
        "brass", "trumpet", "sax", "flute", "guitar", "violin", "cello",
        "harp", "bell", "chime", "gong", "choir", "voice", "sitar", "koto",
        "harmonica", "acoustic", "steeldrum",
        "string", "strings",  # measures to EmulationsOfInstruments, not Pad
    })),
    ("LineIn", frozenset({"vocoder", "talkbox", "talk"})),
    ("Loops", frozenset({"loop", "loops", "sequence", "seq"})),
    ("MultiSounds", frozenset({"multi", "layer", "layered", "combo", "combi"})),  # ungrounded, see docstring
    ("Synth", frozenset({
        "synth", "moog", "analog", "ana", "resonant", "phat", "glass",
        "industrial", "tremolo", "lfo", "hoover",
    })),
    ("Effect", frozenset({
        "delay", "reverb", "chorus", "flanger", "phaser", "distortion", "distort", "fx",
        "wah", "vibrato", "overdrive", "fuzz", "bitcrush", "compressor",
        "atmo", "atmosphere",  # measures to Effect, not Pad
        "noise", "echo", "impulse",
    })),
]

# Variant V2 (Auftrag Abschnitt 202.2 (1)): the token "arp" plus one of
# these model names of ARP Instruments synthesizers. The list is Bericht
# 367, B.2, word for word - fixed there before anything was counted.
# Lowercase, matched as substrings of the lowercased name.
ARP_MODEL_WORDS: tuple[str, ...] = (
    "2600", "odyssey", "omni", "axxe", "solina", "avatar", "quadra", "prosoloist",
    "pro soloist", "explorer", "chroma", "1601",
)
ARP_SYNTH_OBERKATEGORIE = "Synth"
ARP_SYNTH_UNTERKATEGORIE = "ARP"
# Where the keyword set Arp stood before it was removed.
_ARP_SYNTH_AFTER = "Drum"


def is_arp_synthesizer(stem: str) -> bool:
    """True when the name says "ARP synthesizer": the token "arp" and a
    model name. "arp" alone is not enough - it is an arpeggio at least as
    often (Bericht 367, B.2)."""
    if "arp" not in tokenize(stem):
        return False
    lowered = stem.lower()
    return any(word in lowered for word in ARP_MODEL_WORDS)


def guess_from_filename_with_unterkategorie(stem: str) -> tuple[str, str | None] | None:
    """(Oberkategorie, Unterkategorie) from the name, or None.

    The Unterkategorie is None for every keyword set; only the ARP
    synthesizer rule names one."""
    tokens = set(tokenize(stem))
    for category, keywords in _KEYWORD_SETS:
        if tokens & keywords:
            return category, None
        if category == _ARP_SYNTH_AFTER and is_arp_synthesizer(stem):
            return ARP_SYNTH_OBERKATEGORIE, ARP_SYNTH_UNTERKATEGORIE
    return None


def guess_from_filename(stem: str) -> str | None:
    guess = guess_from_filename_with_unterkategorie(stem)
    return guess[0] if guess is not None else None


def guess_from_module_signature(props: PatchProperties) -> str | None:
    """Deliberately narrow: only the one signal Arbeitspaket 3 makes
    unambiguous (audio input, no oscillator -> pure effect). Guessing
    finer categories from module content needs parameter-level signal
    (e.g. envelope length for "short AD envelope" in Auftrag Abschnitt 2's
    own example) that Arbeitspaket 3 does not extract - left for a later,
    measured iteration rather than guessed now."""
    if props.likely_pure_effect:
        return "Effect"
    return None


def guess_from_features(features: frozenset[str]) -> str | None:
    """guess_from_module_signature, answered from the Merkmale the index
    stored when it read the file (files.features) - so that classifying
    needs no file at all (Aufgabe 421, Befund B68). The same rule:
    features_for adds PURE_EFFECT exactly where `likely_pure_effect` holds,
    from the same compute_properties. A change to one of the two has to go
    into the other, or an unchanged file gets another category depending on
    whether its folder was there."""
    if PURE_EFFECT in features:
        return "Effect"
    return None
