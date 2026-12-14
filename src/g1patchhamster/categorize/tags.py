"""Sonic-character tags: flat, orthogonal to the category hierarchy.

Decided 2026-08-07. A tag is neither a category (Auftrag 11.1, hierarchical,
one Ober-/Unterkategorie pair per assignment) nor an Eigenschaft (Auftrag
12.2, read off the module content and therefore deterministic). "Mellow"
cannot be derived from module types at all - it is name evidence, uncertain
like a category but flat and repeatable like a property. Hence its own
table and its own vocabulary.

**The automatic vocabulary is controlled** (Auftraggeber decision): a tag
filter is worthless if the same character exists under three spellings.
Manual tags stay free-form - Auftrag Abschnitt 2 explicitly lets the user
invent their own; the schema accepts any string, only automatic assignment
is restricted to the list below.

## The list of the first release (Auftrag 202.2 (15), Aufgabe 384)

The 28 M3 tags of Bericht 360 (column `M3_tags` of
`doku/messung-aufgabe360/d3-abbildung.tsv`) without "glass", "less
attack", "event" and "mystic" - 24 - and "arpeggio". The four fall under
the rules below: a tag that says the same as a category (Glass is a
Begriff under Synth, Auftrag 198.2 E2), a word meaningless on its own, a
subjective judgement. All 14 of the first list (below) are among the 24;
new are acoustic, analog, clear, industrial, leslie, metallic, random,
repetitive, short and space.

**A folder's tags come from the Begriffe table**, categorize/begriffe.py,
not from the words of the folder name: Bericht 360 read each folder once,
by hand ("METAL 3.03" is metallic, "LFO, S&H,TREMELO 3.03" repetitive,
"SynthLessAttack01" nothing), and only the table knows the third level of
CategoriesArchive ("Keys/Organ/OrganMellow" is mellow, though its
Unterkategorie is "Organ"). **A filename's tags** still come from its
words, matched whole against this vocabulary - so "PadMellow" or
"SpaceDrone" says mellow or space, but "MetalHit" says only hit.

## How the first list was derived (2026-08-07)

Not invented. Tokens were counted across every Unterkategorie folder name
in both presorted trees, then filtered to those appearing in at least two
different Oberkategorien with at least 100 files - the signature of a word
that *modifies* categories instead of naming one. Every candidate was then
judged individually for whether it actually describes a sound.

Group A (met the rule and describes a sound):
    mellow 712 files / 6 Oberkategorien, sweep 645/3, power 557/2,
    hit 418/2, distorted 382/3, gated 170/2

Rejected despite meeting the rule, with reasons:
    - "sequence" (891/2): duplicates the Loops Oberkategorie. A tag that
      means the same as a category adds nothing and splits filtering.
    - "attack" (823/2): meaningless on its own. It occurs in both
      "SLOW ATTACK" and "SynthHeavyAttack" - opposite characters. Tagging
      both "attack" would actively mislead. Resolved by taking the
      meaningful halves instead ("slow", "heavy", group B).
    - "gong" (439/2): an instrument, not a character. It spans two
      Oberkategorien only because the two sorters disagreed about where
      gongs belong, which is category ambiguity, not modification.
    - "midi"/"controlled" (36): a control method. Structurally an
      Eigenschaft in the sense of Auftrag 12.2, not a sonic character.

Group B - only one Oberkategorie, so the rule above misses them, but they
are unambiguous character words (and "bright"/"dark" were named as the
prime examples in the discussion that led to this feature):
    slow 407, phat 384, bright 287, flat 247, heavy 213, dark 179,
    percussive 138, resonant 134

Rejected from group B: "wicked" (213) and "cheap" (27) - subjective
judgements about quality, not descriptions of a sound.

Decided by the Auftraggeber, not derived by the rule above - "arpeggio"
(Auftrag Abschnitt 201.2 (3), Aufgabe 380): a way of playing across every
kind of sound, which is why it is a tag and not the Oberkategorie "Arp" it
used to be. It is the first tag whose name is not the word that carries
it: found in the words "arpeggio" and "arpeggiator", never in a bare "arp"
(the ARP synthesizer as often as an arpeggio, and "Classic(H)arp" is a
harp) and not in "arpeggios" either - the decision names two words, and
tokens are matched whole.

"soft-attack" (decisions of 2026-10-11 on Bericht 439, Frage 4 (2) (ii),
and of 2026-10-12 on Bericht 441, Frage 2 (c); Aufgabe 442): the character
of the two folders `Synth/SynthLessAttack01` and `02`, whose Feinbegriff
"Less Attack" the column browser no longer shows (ui/browser.py). It
lifts Auftrag 202.2 (15) for this one tag - "less attack" itself stays
out, and so do "glass", "event" and "mystic". **Written with a hyphen,
not a space:** the search splits its entry at spaces, so `tag:soft
attack` would ask for the tag "soft" and the free text "attack"
(ui/data.split_query; Bericht 441, Halt 2). **It comes from the Begriffe
table and the reference table only, never from a filename:** tokens are
runs of letters (heuristic._TOKEN_SPLIT_RE), so no token ever has a
hyphen in it, and "SoftAttack" says nothing - which is as it should be,
"attack" alone meaning nothing (above).
"""

from __future__ import annotations

from collections.abc import Iterable

from g1patchhamster import provenance

from g1patchhamster.categorize.heuristic import tokenize

# The 24 M3 tags of the first release (Auftrag 202.2 (15)) - with
# "soft-attack" below, exactly the tags the folders of
# categorize/begriffe.py carry.
_TAGS_FIRST_RELEASE = frozenset({
    "acoustic", "analog", "bright", "clear", "dark", "distorted", "flat", "gated",
    "heavy", "hit", "industrial", "leslie", "mellow", "metallic", "percussive", "phat",
    "power", "random", "repetitive", "resonant", "short", "slow", "space", "sweep",
})

# Decided individually, see the docstring.
_TAGS_DECIDED = frozenset({"arpeggio", "soft-attack"})

CONTROLLED_TAGS = _TAGS_FIRST_RELEASE | _TAGS_DECIDED

# Token -> the tag it stands for. Every tag is found under its own name -
# but for "soft-attack", which no token can spell - and only these extra
# words lead to a tag of another name.
_TAG_FOR_TOKEN: dict[str, str] = {tag: tag for tag in CONTROLLED_TAGS} | {
    "arpeggiator": "arpeggio",
}

HERKUNFT_ORDNER = provenance.FOLDER_NAME
HERKUNFT_DATEINAME = provenance.HEURISTIC_FILENAME
# A byte-identical twin of this file carried the tag. The evidence is the
# same evidence, about the same patch - see pipeline.py for why this is not
# a weaker kind of statement and does not get a lower confidence.
HERKUNFT_HASH = provenance.HASH_TRANSFER
HERKUNFT_MANUELL = provenance.MANUAL

# A curated folder name is strong evidence, a filename guess is weak - the
# same scale categories use, so the GUI's existing confidence filter works
# on tags unchanged.
CONFIDENCE_ORDNER = provenance.CONFIDENCE_HIGH
CONFIDENCE_DATEINAME = provenance.CONFIDENCE_LOW


def tags_in_text(text: str | None) -> set[str]:
    """Controlled-vocabulary tags whose words occur as whole tokens in `text`.

    Reuses the category heuristic's tokenizer, so the same CamelCase and
    acronym handling applies ("PadMellow" -> mellow, "FlatSweep01" ->
    flat + sweep) and the Auftrag 5.2 substring traps stay closed. A token
    can stand for a tag of another name ("Arpeggiator" -> arpeggio), see
    _TAG_FOR_TOKEN."""
    if not text:
        return set()
    return {_TAG_FOR_TOKEN[token] for token in tokenize(text) if token in _TAG_FOR_TOKEN}


def tags_for_file(folder_tags: Iterable[str] | None, file_stem: str) -> list[tuple[str, str, str]]:
    """Returns (tag, confidence, herkunft) triples for one file.

    `folder_tags` are the tags of the file's presorted folder, from the
    Begriffe table (begriffe.folder_tags) - no longer read off the folder
    name. A folder tag wins over the same tag found in the filename -
    reporting it twice with different confidence would just be noise. A
    tag found only in the filename is still recorded, at low confidence."""
    from_folder = set(folder_tags or ())
    from_filename = tags_in_text(file_stem) - from_folder

    result = [(t, CONFIDENCE_ORDNER, HERKUNFT_ORDNER) for t in sorted(from_folder)]
    result += [(t, CONFIDENCE_DATEINAME, HERKUNFT_DATEINAME) for t in sorted(from_filename)]
    return result
