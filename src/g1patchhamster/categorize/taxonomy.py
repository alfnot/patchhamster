"""Oberkategorie assignment for files inside the two presorted trees.

**Provisional, not the approved taxonomy.** Auftrag Abschnitt 12.4: the
full Ober-/Unterkategorie mapping proposed in Vorschlag Abschnitt 4 is
"noch nicht einzeln freigegeben, aber datengestuetzt". This module is used
here only to measure classification quality (Arbeitspaket 4) and to
populate the category_assignments table pending that approval - it is not
a final, user-facing taxonomy decision.

The 11 Oberkategorien: the 11 CategoriesArchive categories (with
`Percussion` renamed to `Drum`, Auftrag 12.3). Auftrag Abschnitt 12.1 had
a twelfth, `Arp`; Auftrag 198.2 E4 dropped it (Aufgabe 380), and Tony
Smyth's ARP folder now maps into `Synth`.

CategoriesArchive folder name -> Oberkategorie is the identity mapping
except Percussion -> Drum.

Smith_Tony folder name -> Oberkategorie below was recomputed directly from
the Arbeitspaket-2 SQLite index (not copied from the Vorschlag Abschnitt 4
table by hand, which turned out to have two transcription errors caught
while building this: THEREMIN 3.03 was missing entirely, and METAL 3.03's
dominant category was mis-transcribed as Effect - the real tally is a 2/2
tie between Effect and Pad, broken here in favour of Effect only to match
what was already shown to the Auftraggeber; it is genuinely ambiguous, not
a confident answer). Six categories have zero hash overlap with
CategoriesArchive and are set via Auftrag 12.1's explicit decisions
instead of measurement:
  - ARP -> "Synth" (Unterkategorie "ARP", like MINI MOOG; Auftrag 198.2
    E4 - until Aufgabe 380 its own Oberkategorie "Arp")
  - GLASS, WIERD SYN -> "Synth"
  - GONG -> folds into BELL,CHIME,GONG -> "EmulationsOfInstruments"
  - BREATH CONTROLED, SPLIT -> not mapped at all (Auftrag 12.2: these are
    Eigenschaften, not categories - files in these two folders fall
    through to hash/heuristic classification like any non-presorted file)
"""

from __future__ import annotations

CATEGORIES_ARCHIVE_TO_OBERKATEGORIE: dict[str, str] = {
    "Bass": "Bass",
    "Effect": "Effect",
    "EmulationsOfInstruments": "EmulationsOfInstruments",
    "Keys": "Keys",
    "Lead": "Lead",
    "LineIn": "LineIn",
    "Loops": "Loops",
    "MultiSounds": "MultiSounds",
    "Pad": "Pad",
    "Percussion": "Drum",  # Auftrag 12.3
    "Synth": "Synth",
}

# Recomputed from index/g1patchhamster_index.sqlite (Arbeitspaket 2), see module
# docstring. "n/total" hash-overlap counts noted for the weak/tied cases.
SMITH_TONY_TO_OBERKATEGORIE: dict[str, str] = {
    "ACCORDION HARMONIUM 3.03": "Keys",
    "ACOUSTIC 3.03": "EmulationsOfInstruments",
    "ANA and PHAT 3.03": "Synth",
    "ATMOSPHERES 3.03": "Effect",
    "AUDIO PROCESS 3.03": "LineIn",
    "BASS 3.03": "Bass",
    "BELL,CHIME,GONG 3.03": "EmulationsOfInstruments",
    "BRASS 3.03": "EmulationsOfInstruments",
    "BRIGHT SYN 3.03": "Synth",
    "DARK SYN 3.03": "Synth",
    "DISTORTED &INDUSTRIAL3.03": "Synth",
    "DRUM 3.03": "Drum",
    "DUAL SOUND 3.03": "Pad",
    "EFFECTS & NOISE 3.03": "Effect",
    "FLUTE 3.03": "EmulationsOfInstruments",
    "GUITAR,SITAR, KOTO 3.03": "EmulationsOfInstruments",
    "HARMONICA Harmonium 3.03": "EmulationsOfInstruments",
    "HARP 3.03": "EmulationsOfInstruments",
    "HARPSICHORD 3.03": "Keys",
    "LEAD & POWER 3.03": "Lead",
    "LFO, S&H,TREMELO 3.03": "Synth",
    # The one mapping in this table whose evidence points elsewhere.
    # Re-measured 2026-08-10 across the whole index: 162 sounds, of which
    # only 8 have a twin in CategoriesArchive at all, and the strongest
    # partner among those is Pad at 25%. The Auftraggeber decided to leave
    # it on Effect - 8 pieces of evidence, a quarter of them agreeing on
    # an alternative, is noise rather than a counter-finding, and the
    # earlier measurement showed a 2/2 tie. Recorded so the next person to
    # run that measurement knows it was seen and weighed, not missed.
    "METAL 3.03": "Effect",
    "MINI MOOG 3.03": "Synth",
    "ORCHESTRA and ORCH HIT 3.03": "Pad",
    "ORGAN and CLAV 3.03": "Keys",
    "PADS and DRONE 3.03": "Pad",
    "PERCUSSION, BLIPS, PITCHED 3.03": "EmulationsOfInstruments",
    "PIANO, EP, CLAV 3.03": "Keys",
    "RESONANT SYN 3.03": "Synth",
    "SEQUENCE & PATTERNS3.03": "Loops",
    "SLOW ATTACK": "Pad",
    "SMALL or SHORT SYN 3.03": "Synth",
    "STEELDRUM3.03": "EmulationsOfInstruments",
    "STRINGS 3.03": "EmulationsOfInstruments",
    "SYNTH FX 3.03": "Effect",
    "SYNTHY 3.03": "Synth",
    "THEREMIN 3.03": "Lead",
    "VIOLIN & CELLO 3.03": "EmulationsOfInstruments",
    "VOCODER 3.03": "LineIn",
    "VOICE 3.03": "EmulationsOfInstruments",
    # Auftrag 12.1, no hash data available. ARP changed by Auftrag 198.2 E4:
    # a Unterkategorie of Synth like MINI MOOG, no Oberkategorie of its own.
    "ARP": "Synth",
    "GLASS 3.03": "Synth",
    "WIERD SYN 3.03": "Synth",
    "GONG 3.03": "EmulationsOfInstruments",  # folds into BELL,CHIME,GONG
    # BREATH CONTROLED 3.03, SPLIT3.03: deliberately absent, see docstring.
}


def oberkategorie_for_tree_category(tree: str, category: str | None) -> str | None:
    """Oberkategorie for a file classified by tree membership, or None if
    the category is unmapped (missing subfolder, or a Auftrag-12.2
    Eigenschaft folder like BREATH CONTROLED/SPLIT)."""
    if category is None:
        return None
    if tree == "CategoriesArchive":
        return CATEGORIES_ARCHIVE_TO_OBERKATEGORIE.get(category)
    if tree == "Smith_Tony":
        return SMITH_TONY_TO_OBERKATEGORIE.get(category)
    return None
