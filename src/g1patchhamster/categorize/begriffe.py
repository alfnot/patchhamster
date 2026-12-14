"""The Begriffe of the column browser and the tags of the presorted
folders, as one table (Auftrag Abschnitt 198.2 E1-E9 and 202.2 (15);
Aufgabe 384, Etappe B2).

A **Begriff** is the fine name below an Oberkategorie - `Moog` under
`Synth`, `Choir` under `EmulationsOfInstruments`. It is what the column
browser will offer in its right-hand column (Etappe E/F). Since Aufgabe 433
the list can be filtered and counted by it (ui/data.py, `Filter.terms` and
`term_counts`) and this module says what there is to offer (`VOCABULARY`,
at the end); nothing shows it yet.

**One row per presorted folder**, keyed by (tree, folder, third level):

  tree         as index/classify.py gives it: "CategoriesArchive" or
               "Smith_Tony"
  folder       Tony Smyth's folder name ("BASS 3.03"), or
               "<category>/<subcategory>" in CategoriesArchive
               ("Bass/BassDistorted") - as written on disk
  third level  files.third_level (Aufgabe 383), "" where there is none

and it gives the Oberkategorie, the Begriff (None: the folder names
nothing finer than its Oberkategorie), the Feinbegriff (below) and the
tags its files carry.

**Where it comes from.** Bericht 360, `d3-abbildung.tsv`, columns
`M3_unterkategorie` and `M3_tags` - possibility M3, which Auftrag 198.2 E1
decided - with these exceptions and readings:

  E2  GLASS 3.03 -> Synth > Glass, WIERD SYN 3.03 -> Synth > Weird,
      DUAL SOUND 3.03 -> Pad > Dual Sound (M3 left them without a Begriff
      and made "glass" a tag; Auftrag 12.1 and 12.4 still hold)
  E4  ARP -> Synth > ARP (taxonomy.py has had it since Aufgabe 380)
  E6  Tony's eleven collective folders get ONE composite Begriff each,
      "Name / Name", word for word as in doku/messung-aufgabe362/proto.py
  E7  English, as the column is; the German folder names were already
      translated there (Chor -> Choir, Afrika -> Africa)
  E8  @ marks: nothing to do
  E9  the world-music folders below World stay instrument Begriffe -
      which is why the third level is part of the key
  "Name..." (a family in Bericht 360) is the Begriff "Name"; "*" (a
  collective folder that does not commit itself) is no Begriff.
  Setzung of Aufgabe 384, not decided: LineIn/Telephone_Vinylizer_Various,
  the one CategoriesArchive folder naming two Begriffe, gets the composite
  "Telephone / Vinylizer", after the pattern of E6.

Tags: the column M3_tags without "glass", "less attack", "event" and
"mystic" (Auftrag 202.2 (15)) - which leaves exactly the 24 of
tags.CONTROLLED_TAGS besides "arpeggio". A folder's tags come from here,
not from the words of its name (categorize/pipeline.py); before Aufgabe
384 they did, which missed every character word in a third-level folder
name ("OrganMellow" sat under "Organ", Bericht 360, D.3). Since Aufgabe
442 the two folders `Synth/SynthLessAttack01` and `02` carry one more,
"soft-attack" (tags.py says why and why it is written so): the one
Feinbegriff below "ohne Begriff" that no tag covered, at the moment the
column browser stopped showing those Feinbegriffe.

**Feinbegriffe** (Aufgabe 400; Auftrag Abschnitt 209.2): a third step
below (Oberkategorie, Begriff), for the 122 folders that would otherwise
be indistinguishable in the reference table - 26 groups of folders that
share one (Oberkategorie, Begriff) (Bericht 396, E.1: `BassNormal` and
`BassDistorted` both "Bass"). The Feinbegriff names what tells a folder
apart from the others of its group, in this program's own words, never a
sorter's folder name (Auftrag 207.6). 62 of the 122 have one, 24
different ones, English like the Begriffe (Auftrag 198.2 E7); the other
140 rows have None. The values are the proposals of Bericht 398, E.1
(`doku/messung-aufgabe398/vorschlag_feinbegriffe.py`, rules F1 to F12 in
Bericht 398, E.2), every one of them accepted by the Auftraggeber on
2026-10-06 (Auftrag 209.2, Frage 9) - including "none" for Keyboard,
MIDI Controlled, Freak, Hard, Mystic, Cheap, Wicked, Event and Modified
(Frage 5). Model M-B (Frage 1): the Begriffe stay as they are, the
Feinbegriff is a step of its own. It stands beside a folder tag of the
same word where there is one ("Distorted" and `distorted`, Frage 2).
Being a column here, it is covered by the stamp N2 of the reference
table like the rest of this table (Fragen 6 and 8; reference.py).

**The index keeps the raw folder name** as Unterkategorie, as before; the
Begriff is derived when the rows are loaded (`begriff_for`, called from
ui/data.load_rows and ui/undo.refreshed), as Bericht 369 C.1 proposed.
Since Etappe C a row carried over to a byte-identical twin (step 2) keeps
the raw folder name too, and the third level of its source on the row. A
change to a Begriff here therefore needs no new classification; a change
to the tags does (pipeline.CLASSIFICATION_FORMAT). The Feinbegriff of a
step 1 or step 2 row is derived the same way (`feinbegriff_for`, Auftrag
209.2, Frage 3). Step 2b is the exception: the reference table carries
Begriff and Feinbegriff ready-made, and step 2b stores them on the row -
the Begriff in the column `unterkategorie`, the Feinbegriff in a column
of its own (Auftrag 208.3, Frage 3; 209.2, Frage 4). A change to a
Begriff or Feinbegriff here reaches those rows only with a new table
(N1, N2 in reference.py). An assignment made by hand is stored the same
way - the Begriff the user chose in `unterkategorie`, the Feinbegriff in
its column (Etappe H, Aufgabe 444) - and is an entry of `VOCABULARY`
when it is written (ui/edits.add_category); a Begriff renamed here later
would leave such a row with the old word.

**Regrouped in Aufgabe 533** (the Auftraggeber's review of 2026-10-23,
E1 to E12; Bericht 533): what belongs together stands together. Folders
that had Begriffe of their own became Feinbegriffe below a common one -
`Keys/DX7` is Keys > Piano / EP / Clav > DX7, `Synth/Moog` Synth >
Original Synths > Moog, `EmulationsOfInstruments/Vox/Chor` Voice > Choir
-, a few Begriffe were renamed ("Drone" -> "Pads / Drone", Drum "Loops"
-> "Drum Loops"), and the Oberkategorien kept their keys (Synth is shown
as "Other", ui/texts). The counts of Feinbegriffe above are those of
Aufgabe 400. Two entries stand in a second place as well (`ALSO`), one in
another place instead (`INSTEAD`); both are applied when rows are built,
so the index stays as it is. The words changed, so the reference table
was built anew (N1).

The Oberkategorie column repeats taxonomy.py, which step 1 of the
pipeline reads; tests/test_begriffe.py keeps the two equal.

Qt-free, like the rest of categorize/.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import NamedTuple

from g1patchhamster import provenance
from g1patchhamster.categorize.taxonomy import CATEGORIES_ARCHIVE_TO_OBERKATEGORIE
from g1patchhamster.index.classify import CATEGORIES_ARCHIVE

#: The tree name index/classify.py stores for Tony Smyth's folders.
SMITH_TONY = "Smith_Tony"


@dataclass(frozen=True)
class FolderEntry:
    oberkategorie: str | None
    begriff: str | None
    tags: tuple[str, ...]
    #: The step below the Begriff (Aufgabe 400), or None.
    feinbegriff: str | None = None


# tree, folder, third level, Oberkategorie, Begriff, Feinbegriff, tags - in
# the order of d3-abbildung.tsv (generated by
# doku/messung-aufgabe384/d_tabelle.py). The Feinbegriff column was set
# by doku/messung-aufgabe400/c1_feinbegriffe.py from Bericht 398, E.1.
_ROWS: tuple[tuple[str, str, str, str | None, str | None, str | None, tuple[str, ...]], ...] = (
    # --- Tony Smyth, SORTED CLAVIA 3.03
    (SMITH_TONY, 'ACCORDION HARMONIUM 3.03', '', 'Keys', 'Accordion / Harmonium', None, ()),
    (SMITH_TONY, 'ACOUSTIC 3.03', '', 'EmulationsOfInstruments', None, None, ('acoustic',)),
    (SMITH_TONY, 'ANA and PHAT 3.03', '', 'Synth', None, 'Analog / Phat', ('analog', 'phat')),
    (SMITH_TONY, 'ARP', '', 'Synth', 'Original Synths', 'ARP', ()),
    (SMITH_TONY, 'ATMOSPHERES 3.03', '', 'Effect', 'Atmosphere', None, ()),
    (SMITH_TONY, 'AUDIO PROCESS 3.03', '', 'LineIn', None, None, ()),
    (SMITH_TONY, 'BASS 3.03', '', 'Bass', None, None, ()),
    (SMITH_TONY, 'BELL,CHIME,GONG 3.03', '', 'EmulationsOfInstruments', 'Bell / Chime / Gong', None, ()),
    (SMITH_TONY, 'BRASS 3.03', '', 'EmulationsOfInstruments', 'Brass', None, ()),
    (SMITH_TONY, 'BREATH CONTROLED 3.03', '', None, None, None, ()),
    (SMITH_TONY, 'BRIGHT SYN 3.03', '', 'Synth', None, 'Bright', ('bright',)),
    (SMITH_TONY, 'DARK SYN 3.03', '', 'Synth', None, 'Dark', ('dark',)),
    (SMITH_TONY, 'DISTORTED &INDUSTRIAL3.03', '', 'Synth', None, 'Distorted / Industrial', ('distorted', 'industrial')),
    (SMITH_TONY, 'DRUM 3.03', '', 'Drum', None, None, ()),
    (SMITH_TONY, 'DUAL SOUND 3.03', '', 'Pad', 'Dual Sound', None, ()),
    (SMITH_TONY, 'EFFECTS & NOISE 3.03', '', 'Effect', 'Effects / Noise', None, ()),
    (SMITH_TONY, 'FLUTE 3.03', '', 'EmulationsOfInstruments', 'Flute', None, ()),
    (SMITH_TONY, 'GLASS 3.03', '', 'Synth', 'Glass', None, ()),
    (SMITH_TONY, 'GONG 3.03', '', 'EmulationsOfInstruments', 'Bell / Chime / Gong', 'Gong', ()),
    (SMITH_TONY, 'GUITAR,SITAR, KOTO 3.03', '', 'EmulationsOfInstruments', 'Guitar / Sitar / Koto', None, ()),
    (SMITH_TONY, 'HARMONICA Harmonium 3.03', '', 'EmulationsOfInstruments', 'Harmonica / Harmonium', None, ()),
    (SMITH_TONY, 'HARP 3.03', '', 'EmulationsOfInstruments', 'Harp', None, ()),
    (SMITH_TONY, 'HARPSICHORD 3.03', '', 'Keys', 'Harpsichord', None, ()),
    (SMITH_TONY, 'LEAD & POWER 3.03', '', 'Lead', None, 'Power', ('power',)),
    (SMITH_TONY, 'LFO, S&H,TREMELO 3.03', '', 'Synth', None, 'LFO / S&H / Tremolo', ('repetitive',)),
    (SMITH_TONY, 'METAL 3.03', '', 'Effect', None, 'Metallic', ('metallic',)),
    (SMITH_TONY, 'MINI MOOG 3.03', '', 'Synth', 'Original Synths', 'Moog', ()),
    (SMITH_TONY, 'ORCHESTRA and ORCH HIT 3.03', '', 'Pad', 'Orchestra / Orch Hit', None, ('hit',)),
    (SMITH_TONY, 'ORGAN and CLAV 3.03', '', 'Keys', 'Organ / Clav', None, ()),
    (SMITH_TONY, 'PADS and DRONE 3.03', '', 'Pad', 'Pads / Drone', None, ()),
    (SMITH_TONY, 'PERCUSSION, BLIPS, PITCHED 3.03', '', 'EmulationsOfInstruments', 'Percussion / Blips / Pitched', None, ()),
    (SMITH_TONY, 'PIANO, EP, CLAV 3.03', '', 'Keys', 'Piano / EP / Clav', None, ()),
    (SMITH_TONY, 'RESONANT SYN 3.03', '', 'Synth', None, 'Resonant', ('resonant',)),
    (SMITH_TONY, 'SEQUENCE & PATTERNS3.03', '', 'Loops', 'Sequence / Patterns', None, ()),
    (SMITH_TONY, 'SLOW ATTACK', '', 'Pad', None, 'Slow Attack', ('slow',)),
    (SMITH_TONY, 'SMALL or SHORT SYN 3.03', '', 'Synth', None, 'Short', ('short',)),
    (SMITH_TONY, 'SPLIT3.03', '', None, None, None, ()),
    (SMITH_TONY, 'STEELDRUM3.03', '', 'EmulationsOfInstruments', 'Percussion / Blips / Pitched', 'Steel Drum', ()),
    (SMITH_TONY, 'STRINGS 3.03', '', 'EmulationsOfInstruments', 'Strings', None, ()),
    (SMITH_TONY, 'SYNTH FX 3.03', '', 'Effect', 'Synth FX', None, ()),
    (SMITH_TONY, 'SYNTHY 3.03', '', 'Synth', None, None, ()),
    (SMITH_TONY, 'THEREMIN 3.03', '', 'Lead', 'Theremin', None, ()),
    (SMITH_TONY, 'VIOLIN & CELLO 3.03', '', 'EmulationsOfInstruments', 'Strings', 'Violin / Cello', ()),
    (SMITH_TONY, 'VOCODER 3.03', '', 'LineIn', 'Vocoder', None, ()),
    (SMITH_TONY, 'VOICE 3.03', '', 'EmulationsOfInstruments', 'Voice', None, ()),
    (SMITH_TONY, 'WIERD SYN 3.03', '', 'Synth', 'Weird', None, ()),
    # --- CategoriesArchive
    (CATEGORIES_ARCHIVE, 'Bass/BassDistorted', '', 'Bass', None, 'Distorted', ('distorted',)),
    (CATEGORIES_ARCHIVE, 'Bass/BassNormal', '', 'Bass', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassSlap', '', 'Bass', 'Slap Bass', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassSynthMellow', '', 'Bass', 'Synth Bass', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Bass/BassSynthSeq', '', 'Bass', 'Bass Sequence', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassSynthSonstiges', '', 'Bass', 'Synth Bass', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassSynthSub', '', 'Bass', 'Sub Bass', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassSynthTypisch1', '', 'Bass', 'Synth Bass', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassSynthTypisch2', '', 'Bass', 'Synth Bass', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/BassTeppich', '', 'Bass', 'Bass Carpet', None, ()),
    (CATEGORIES_ARCHIVE, 'Bass/Drum&Bass', '', 'Bass', 'Drum & Bass', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Alien', 'Alien', 'Effect', 'Alien', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Alien', 'AlienEffectSpace', 'Effect', 'Alien', 'Space', ('space',)),
    (CATEGORIES_ARCHIVE, 'Effect/Alien', 'AlienKeyboard', 'Effect', 'Alien', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Alien', 'AlienRandom', 'Effect', 'Alien', 'Random', ('random',)),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'EffectSpace', 'Effect', 'Effects / Noise', 'Space', ('space',)),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'Effects01', 'Effect', 'Effects / Noise', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'Effects02', 'Effect', 'Effects / Noise', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'EffectsKeyboard01', 'Effect', 'Effects / Noise', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'EffectsKeyboard02', 'Effect', 'Effects / Noise', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'EffectsKeyboardMellow', 'Effect', 'Effects / Noise', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'EffectsMellow', 'Effect', 'Effects / Noise', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'Noise', 'Effect', 'Effects / Noise', 'Noise', ()),
    (CATEGORIES_ARCHIVE, 'Effect/Effects', 'Random', 'Effect', 'Effects / Noise', 'Random', ('random',)),
    (CATEGORIES_ARCHIVE, 'Effect/Nature', 'Human', 'Effect', 'Human', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Nature', 'Mechanic', 'Effect', 'Mechanic', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Nature', 'Nature', 'Effect', 'Nature', None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Sound01', '', 'Effect', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Effect/Sound02', '', 'Effect', None, None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Bell', 'Bell_X', 'EmulationsOfInstruments', 'Bell / Chime / Gong', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Bell', 'BellsMellow', 'EmulationsOfInstruments', 'Bell / Chime / Gong', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Bell', 'Bells_Clear', 'EmulationsOfInstruments', 'Bell / Chime / Gong', 'Clear', ('clear',)),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Bell', 'Bells_Efx', 'EmulationsOfInstruments', 'Bell / Chime / Gong', 'FX', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Brass', 'Brass', 'EmulationsOfInstruments', 'Brass', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Brass', 'BrassSolo', 'EmulationsOfInstruments', 'Brass', 'Solo', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Brass', 'SynthBrass', 'EmulationsOfInstruments', 'Brass', 'Synth', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Flute', '', 'EmulationsOfInstruments', 'Flute', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Guitar', '', 'EmulationsOfInstruments', 'Guitar / Sitar / Koto', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Harp', '', 'EmulationsOfInstruments', 'Harp', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Orchestral', '', 'EmulationsOfInstruments', 'Orchestra', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Strings', 'Strings', 'EmulationsOfInstruments', 'Strings', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Strings', 'StringsSolo', 'EmulationsOfInstruments', 'Strings', 'Solo', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Strings', 'SynthStrings', 'EmulationsOfInstruments', 'Strings', 'Synth', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Vox', 'Chor', 'EmulationsOfInstruments', 'Voice', 'Choir', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Vox', 'Pipes', 'EmulationsOfInstruments', 'Flute', 'Pipes', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Vox', 'Vox', 'EmulationsOfInstruments', 'Voice', None, ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/Vox', 'Words', 'EmulationsOfInstruments', 'Voice', 'Words', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/World', 'Afrika', 'EmulationsOfInstruments', 'World', 'Africa', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/World', 'Didgeridoo', 'EmulationsOfInstruments', 'World', 'Didgeridoo', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/World', 'FarEast', 'EmulationsOfInstruments', 'World', 'Far East', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/World', 'Western', 'EmulationsOfInstruments', 'World', 'Western', ()),
    (CATEGORIES_ARCHIVE, 'EmulationsOfInstruments/World', 'World+FX', 'EmulationsOfInstruments', 'World', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/Accordeon', '', 'Keys', 'Accordion / Harmonium', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/ChurchOrgan', '', 'Keys', 'Organ / Clav', 'Church Organ', ()),
    (CATEGORIES_ARCHIVE, 'Keys/Clavinet', '', 'Keys', 'Piano / EP / Clav', 'Clavinet', ()),
    (CATEGORIES_ARCHIVE, 'Keys/DX7', '', 'Keys', 'Piano / EP / Clav', 'DX7', ()),
    (CATEGORIES_ARCHIVE, 'Keys/E-Piano', '', 'Keys', 'Piano / EP / Clav', 'E-Piano', ()),
    (CATEGORIES_ARCHIVE, 'Keys/Farfisa', '', 'Keys', 'Organ / Clav', 'Farfisa', ()),
    (CATEGORIES_ARCHIVE, 'Keys/Harpsichord', '', 'Keys', 'Harpsichord', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/Organ', 'Distorted', 'Keys', 'Organ / Clav', 'Distorted', ('distorted',)),
    (CATEGORIES_ARCHIVE, 'Keys/Organ', 'Leslie', 'Keys', 'Organ / Clav', 'Leslie', ('leslie',)),
    (CATEGORIES_ARCHIVE, 'Keys/Organ', 'Organ', 'Keys', 'Organ / Clav', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/Organ', 'OrganMellow', 'Keys', 'Organ / Clav', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Keys/Organ', 'Various', 'Keys', 'Organ / Clav', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/Piano', 'Piano', 'Keys', 'Piano / EP / Clav', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/Piano', 'PianoMellow', 'Keys', 'Piano / EP / Clav', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Keys/Piano', 'PianoSynth', 'Keys', 'Piano / EP / Clav', 'Synth Piano', ()),
    (CATEGORIES_ARCHIVE, 'Keys/Rhodes', '', 'Keys', 'Piano / EP / Clav', 'Rhodes', ()),
    (CATEGORIES_ARCHIVE, 'Keys/Various', '', 'Keys', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/VariousMellow', '', 'Keys', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Keys/VintageKeys', '', 'Keys', 'Vintage Keys', None, ()),
    (CATEGORIES_ARCHIVE, 'Keys/Wurlitzer', '', 'Keys', 'Piano / EP / Clav', 'Wurlitzer', ()),
    (CATEGORIES_ARCHIVE, 'Lead/Lead01', '', 'Lead', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Lead/Lead02', '', 'Lead', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Lead/LeadDistorted01', '', 'Lead', None, 'Distorted', ('distorted',)),
    (CATEGORIES_ARCHIVE, 'Lead/LeadDistorted02', '', 'Lead', None, 'Distorted', ('distorted',)),
    (CATEGORIES_ARCHIVE, 'Lead/LeadMellow', '', 'Lead', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Lead/LeadSweep', '', 'Lead', None, 'Sweep', ('sweep',)),
    (CATEGORIES_ARCHIVE, 'LineIn/Chorus_Reverb', '', 'LineIn', 'Chorus / Reverb', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Compressor', '', 'LineIn', 'Compressor', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Distortion', '', 'LineIn', 'Distortion', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/DrumFx', '', 'LineIn', 'Drum FX', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Filter', '', 'LineIn', 'Filter', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Gated', '', 'LineIn', 'Gated', None, ('gated',)),
    (CATEGORIES_ARCHIVE, 'LineIn/LoopFollower', '', 'LineIn', 'Loop Follower', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/PitchShift', '', 'LineIn', 'Pitch Shift', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/SoundProcess', '', 'LineIn', 'Sound Process', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/SoundProcessFreak', '', 'LineIn', 'Sound Process', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/SoundProcessHard', '', 'LineIn', 'Sound Process', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/StereoMaximizer', '', 'LineIn', 'Stereo Maximizer', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Studio', '', 'LineIn', 'Studio', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Telephone_Vinylizer_Various', '', 'LineIn', 'Telephone / Vinylizer', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Vocoder01', '', 'LineIn', 'Vocoder', None, ()),
    (CATEGORIES_ARCHIVE, 'LineIn/Vocoder02', '', 'LineIn', 'Vocoder', None, ()),
    (CATEGORIES_ARCHIVE, 'Loops/Arrangments', '', 'Loops', 'Arrangement', None, ()),
    (CATEGORIES_ARCHIVE, 'Loops/Sequences', '', 'Loops', 'Sequence / Patterns', None, ()),
    (CATEGORIES_ARCHIVE, 'Loops/SequencesMidiControlled', '', 'Loops', 'Sequence / Patterns', None, ()),
    (CATEGORIES_ARCHIVE, 'Loops/TechnoArrangements', '', 'Loops', 'Arrangement', 'Techno', ()),
    (CATEGORIES_ARCHIVE, 'Loops/TechnoArrangementsMidiControlled', '', 'Loops', 'Arrangement', 'Techno', ()),
    (CATEGORIES_ARCHIVE, 'MultiSounds/MultiSounds', '', 'MultiSounds', None, None, ()),
    (CATEGORIES_ARCHIVE, 'MultiSounds/MultiSoundsHit', '', 'MultiSounds', None, 'Hit', ('hit',)),
    (CATEGORIES_ARCHIVE, 'MultiSounds/MultiSoundsMellow', '', 'MultiSounds', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'MultiSounds/MultiSoundsPad', '', 'MultiSounds', 'Pad', None, ()),
    (CATEGORIES_ARCHIVE, 'Pad/Pad01', '', 'Pad', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Pad/Pad02', '', 'Pad', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Pad/PadEvent', '', 'Pad', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Pad/PadEventMellow', '', 'Pad', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Pad/PadMellow', '', 'Pad', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Pad/PadMystic', '', 'Pad', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Pad/PadPercussive', '', 'Pad', None, 'Percussive', ('percussive',)),
    (CATEGORIES_ARCHIVE, 'Pad/PadPercussiveMellow', '', 'Pad', None, 'Percussive', ('mellow', 'percussive')),
    (CATEGORIES_ARCHIVE, 'Pad/PadPercussiveSweep', '', 'Pad', None, 'Percussive', ('percussive', 'sweep')),
    (CATEGORIES_ARCHIVE, 'Pad/PadSlowRise', '', 'Pad', None, 'Slow Attack', ('slow',)),
    (CATEGORIES_ARCHIVE, 'Pad/PadSweep01', '', 'Pad', None, 'Sweep', ('sweep',)),
    (CATEGORIES_ARCHIVE, 'Pad/PadSweep02', '', 'Pad', None, 'Sweep', ('sweep',)),
    (CATEGORIES_ARCHIVE, 'Pad/PadSweepMellow', '', 'Pad', None, 'Sweep', ('mellow', 'sweep')),
    (CATEGORIES_ARCHIVE, 'Percussion/Bassdrum', '', 'Drum', 'Bass Drum', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Claps', '', 'Drum', 'Claps', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Gong', '', 'Drum', 'Gong', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/HiHats', '', 'Drum', 'Hi-Hats', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Kits', '', 'Drum', 'Drum Kits', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Loops', '', 'Drum', 'Drum Loops', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/MidiControlled', '', 'Drum', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Snare', '', 'Drum', 'Snare', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Toms', '', 'Drum', 'Toms', None, ()),
    (CATEGORIES_ARCHIVE, 'Percussion/Various', '', 'Drum', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/303&like', '', 'Synth', 'Original Synths', '303', ()),
    (CATEGORIES_ARCHIVE, 'Synth/Cheap', '', 'Synth', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/Distorted', '', 'Synth', None, 'Distorted', ('distorted',)),
    (CATEGORIES_ARCHIVE, 'Synth/Flat', '', 'Synth', None, 'Flat', ('flat',)),
    (CATEGORIES_ARCHIVE, 'Synth/FlatMellow', '', 'Synth', None, 'Flat', ('flat', 'mellow')),
    (CATEGORIES_ARCHIVE, 'Synth/FlatSweep01', '', 'Synth', None, 'Flat', ('flat', 'sweep')),
    (CATEGORIES_ARCHIVE, 'Synth/FlatSweep02', '', 'Synth', None, 'Flat', ('flat', 'sweep')),
    (CATEGORIES_ARCHIVE, 'Synth/Mellow01', '', 'Synth', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Synth/Mellow02', '', 'Synth', None, 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Synth/Moog', '', 'Synth', 'Original Synths', 'Moog', ()),
    (CATEGORIES_ARCHIVE, 'Synth/Power', '', 'Synth', None, 'Power', ('power',)),
    (CATEGORIES_ARCHIVE, 'Synth/Sequence01', '', 'Synth', 'Sequence', None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/Sequence02', '', 'Synth', 'Sequence', None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/SequenceMellow', '', 'Synth', 'Sequence', 'Mellow', ('mellow',)),
    (CATEGORIES_ARCHIVE, 'Synth/SequenceModified', '', 'Synth', 'Sequence', None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/Sounds_Gated_EFX_Arpeg01', '', 'Synth', None, 'Gated', ('gated',)),
    (CATEGORIES_ARCHIVE, 'Synth/Sounds_Gated_EFX_Arpeg02', '', 'Synth', None, 'Gated', ('gated',)),
    (CATEGORIES_ARCHIVE, 'Synth/Sweep01', '', 'Synth', None, 'Sweep', ('sweep',)),
    (CATEGORIES_ARCHIVE, 'Synth/Sweep02', '', 'Synth', None, 'Sweep', ('sweep',)),
    (CATEGORIES_ARCHIVE, 'Synth/SweepAttack', '', 'Synth', None, 'Sweep', ('sweep',)),
    (CATEGORIES_ARCHIVE, 'Synth/SweepMellow', '', 'Synth', None, 'Sweep', ('mellow', 'sweep')),
    (CATEGORIES_ARCHIVE, 'Synth/SynthHeavyAttack01', '', 'Synth', None, 'Heavy Attack', ('heavy',)),
    (CATEGORIES_ARCHIVE, 'Synth/SynthHeavyAttack02', '', 'Synth', None, 'Heavy Attack', ('heavy',)),
    (CATEGORIES_ARCHIVE, 'Synth/SynthHeavyAttack03', '', 'Synth', None, 'Heavy Attack', ('heavy',)),
    (CATEGORIES_ARCHIVE, 'Synth/SynthLessAttack01', '', 'Synth', None, 'Less Attack', ('soft-attack',)),
    (CATEGORIES_ARCHIVE, 'Synth/SynthLessAttack02', '', 'Synth', None, 'Less Attack', ('soft-attack',)),
    (CATEGORIES_ARCHIVE, 'Synth/Various', '', 'Synth', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/Wicked01', '', 'Synth', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/Wicked02', '', 'Synth', None, None, ()),
    (CATEGORIES_ARCHIVE, 'Synth/WickedMellow', '', 'Synth', None, 'Mellow', ('mellow',)),
)

TABLE: dict[tuple[str, str, str], FolderEntry] = {
    (tree, folder, level): FolderEntry(oberkategorie=ober, begriff=begriff, tags=tags,
                                       feinbegriff=fein)
    for tree, folder, level, ober, begriff, fein, tags in _ROWS
}

#: Step 3 of the pipeline names an Unterkategorie in one case only, the ARP
#: synthesizer rule (heuristic.py, Auftrag 202.2 (1)); it is an entry too -
#: since Aufgabe 533 the Feinbegriff "ARP" below "Original Synths", as for
#: Tony Smyth's ARP folder (decision of 2026-10-23, E3; Bericht 533, H2).
#: (Begriff, Feinbegriff).
_HEURISTIC_BEGRIFFE = {("Synth", "ARP"): ("Original Synths", "ARP")}

# A CategoriesArchive assignment stores the Oberkategorie, not the folder
# it came from; the mapping is one to one (only Percussion is renamed).
_CA_FOLDER_FOR_OBERKATEGORIE = {
    ober: folder for folder, ober in CATEGORIES_ARCHIVE_TO_OBERKATEGORIE.items()
}


def folder_entry(
    tree: str | None, category: str | None, subcategory: str | None, third_level: str | None,
) -> FolderEntry | None:
    """The row for a file's presorted folder, from the columns of `files`;
    None outside the two trees and for a folder the table does not know."""
    if tree == CATEGORIES_ARCHIVE:
        if not category or not subcategory:
            return None
        return TABLE.get((tree, f"{category}/{subcategory}", third_level or ""))
    if tree == SMITH_TONY:
        return TABLE.get((tree, category, "")) if category else None
    return None


def folder_tags(
    tree: str | None, category: str | None, subcategory: str | None, third_level: str | None,
) -> tuple[str, ...]:
    """The tags a file gets from its presorted folder; () if none."""
    entry = folder_entry(tree, category, subcategory, third_level)
    return entry.tags if entry is not None else ()


#: The herkunft of a step 2 row: it names the presorted folder of a
#: byte-identical twin (Etappe C, Aufgabe 391). Step 2b's hash_reference is
#: not among them - its rows name no folder but carry the Begriff itself
#: (Auftrag 208.3, Frage 3; Aufgabe 400).
CARRIED = frozenset({provenance.HASH_BOTH_TREES, provenance.HASH_ONE_TREE})


#: The herkunft of a row that carries its Begriff and its Feinbegriff
#: ready-made, in the columns `unterkategorie` and `feinbegriff`: step 2b
#: (the reference table brought them, Aufgabe 400) and an assignment made
#: by hand (the user chose them, Aufgabe 444). Nothing is looked up.
STORED = frozenset({provenance.HASH_REFERENCE, provenance.MANUAL})


def _named_folder(
    herkunft: str, oberkategorie: str, unterkategorie: str | None, third_level: str | None,
) -> FolderEntry | None:
    """The row of the presorted folder a step 1 or step 2 assignment
    names, or None - for every other herkunft too."""
    if herkunft == provenance.PRESORTED_TONY_SMYTH:
        return folder_entry(SMITH_TONY, unterkategorie, None, None)
    if herkunft == provenance.PRESORTED_CATEGORIES_ARCHIVE:
        return folder_entry(CATEGORIES_ARCHIVE, _CA_FOLDER_FOR_OBERKATEGORIE.get(oberkategorie),
                            unterkategorie, third_level)
    if herkunft in CARRIED:
        entry = folder_entry(SMITH_TONY, unterkategorie, None, None)
        if entry is None or entry.oberkategorie != oberkategorie:
            entry = folder_entry(CATEGORIES_ARCHIVE, _CA_FOLDER_FOR_OBERKATEGORIE.get(oberkategorie),
                                 unterkategorie, third_level)
        return entry
    return None


def begriff_for(
    herkunft: str, oberkategorie: str, unterkategorie: str | None, third_level: str | None,
) -> str | None:
    """The Begriff of one stored category assignment, or None.

    Five kinds of assignment have one: those of step 1, which name the
    file's own presorted folder; those of step 2, which name the folder of
    a twin (since Etappe C); those of step 2b, whose Unterkategorie is the
    Begriff from the reference table (Aufgabe 400; Auftrag 208.3, Frage 3);
    the ARP synthesizer rule of step 3; and an assignment made by hand,
    whose Unterkategorie is the Begriff the user chose (Etappe H, Aufgabe
    444) - None where the user named the Oberkategorie alone, "ohne
    Begriff". Like a step 2b row it is read as it is stored; that it is a
    word of the vocabulary is seen to where it is written
    (ui/edits.add_category).

    `third_level` is the one of the folder the assignment names: the
    file's own for step 1, the one stored on the row for step 2 (the
    caller picks, ui/data.assignments_with_begriffe). A step 2 row does not
    say which tree its folder is in; the folder names of the two trees do
    not overlap, so (Oberkategorie, Unterkategorie) does
    (tests/test_carried_unterkategorie.py keeps it so)."""
    if herkunft in STORED:
        return unterkategorie
    if herkunft == provenance.HEURISTIC_FILENAME:
        return _HEURISTIC_BEGRIFFE.get((oberkategorie, unterkategorie), (None, None))[0]
    entry = _named_folder(herkunft, oberkategorie, unterkategorie, third_level)
    return entry.begriff if entry is not None else None


def feinbegriff_for(
    herkunft: str, oberkategorie: str, unterkategorie: str | None, third_level: str | None,
    stored: str | None,
) -> str | None:
    """The Feinbegriff of one stored category assignment, or None.

    A step 2b row stores its own (`stored`, the column `feinbegriff` of
    category_assignments): the reference table brought it, there is no
    folder to look it up by. So does an assignment made by hand (Aufgabe
    444): the user chose it. A step 1 or step 2 row finds it by its folder,
    exactly as `begriff_for` finds the Begriff (Auftrag 209.2, Frage 3:
    derived when rows load, the index unchanged). So does the ARP rule of
    step 3 since Aufgabe 533 (`_HEURISTIC_BEGRIFFE`). Every other row has
    none."""
    if herkunft in STORED:
        return stored
    if herkunft == provenance.HEURISTIC_FILENAME:
        return _HEURISTIC_BEGRIFFE.get((oberkategorie, unterkategorie), (None, None))[1]
    entry = _named_folder(herkunft, oberkategorie, unterkategorie, third_level)
    return entry.feinbegriff if entry is not None else None


# --- the vocabulary: what the column browser offers (Etappe E) -------------


class Term(NamedTuple):
    """One entry below an Oberkategorie, as the list is filtered and
    counted by it: a Begriff, "ohne Begriff", or a Feinbegriff under one
    of the two (decisions of 2026-10-10 on Bericht 432, Fragen 1 and 2).
    The column browser shows all of them but the Feinbegriffe under
    "ohne Begriff" (decision of 2026-10-11 on Bericht 439, Frage 4 (1)
    (b); Aufgabe 442) - those are found by their tags.

    `Term("Organ")` is the Begriff, `Term("Organ", "Leslie")` the
    Feinbegriff below it, `Term(None)` "ohne Begriff" and
    `Term(None, "Bright")` a Feinbegriff below that. A plain tuple of the
    same two values is the same entry."""

    begriff: str | None
    feinbegriff: str | None = None


#: "ohne Begriff" - the last entry of every right-hand column (Auftrag
#: Abschnitt 198.3 N6).
OHNE_BEGRIFF = Term(None)

#: The eleven Oberkategorien in the order the column browser lists them:
#: first the five of the group "Synth" (`GROUPS`), then the others, each
#: part **by the name shown** - Synth is shown as "Other", and
#: EmulationsOfInstruments as "Instrumente" / "Instruments", which stand
#: at the same place in both languages (decision of the Auftraggeber of
#: 2026-10-23, E1, Aufgabe 533; it replaces the order by number of
#: 2026-10-10 on Bericht 432, Frage 7 (c)). **The order stands here and
#: nowhere else**; tests/test_terms.py checks that it is by name in both
#: languages. The names are those of taxonomy.py, which keeps no list of
#: its own; tests/test_terms.py keeps the two equal. The category pills
#: are not ordered by this - they still follow the row counts of the index
#: (ui/data.collect_categories).
OBERKATEGORIEN: tuple[str, ...] = (
    "Bass", "Lead", "MultiSounds", "Synth", "Pad",
    "Drum", "Effect", "EmulationsOfInstruments", "Keys", "LineIn", "Loops",
)

#: The groups of the left list: a heading that is no Oberkategorie, and the
#: Oberkategorien below it, indented (E1, Aufgabe 533). The heading takes
#: no click and no key and has no number; its wording is
#: `texts.group_label`. Loops is not among them (E11).
GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Synth", ("Bass", "Lead", "MultiSounds", "Synth", "Pad")),
)

#: An entry that stands **in another place as well** (Weg A, decision of
#: 2026-10-23 on Bericht 533, H1 a); E8, E9, H2): every assignment that
#: carries the key gets a second one with the value, derived when the
#: rows are built (`ui/data.by_precedence`), never stored. Keyed by the
#: entry, not by a folder, so that a row of step 2b or one made by hand
#: is placed the same way. (Oberkategorie, Begriff, Feinbegriff).
ALSO: dict[tuple[str, str | None, str | None], tuple[str, str | None, str | None]] = {
    ("Keys", "Piano / EP / Clav", "DX7"): ("Synth", "Original Synths", "DX7"),
    ("Lead", "Theremin", None): ("EmulationsOfInstruments", "Theremin", None),
}

#: An entry that is shown **in another place instead** (E12, decision of
#: 2026-10-23 on Bericht 533, H3): CategoriesArchive's MultiSoundsPad is a
#: Pad without a Begriff. The Oberkategorie is what the index stores, so
#: the move is made when the rows are built (`ui/data.assignments_with_
#: begriffe`), for the automatic assignments only - one made by hand names
#: what the user chose. The reference table keeps "MultiSounds", as
#: taxonomy.py does.
INSTEAD: dict[tuple[str, str | None, str | None], tuple[str, str | None, str | None]] = {
    ("MultiSounds", "Pad", None): ("Pad", None, None),
}


def shown_entry(
    oberkategorie: str, unterkategorie: str | None, herkunft: str, manual: bool,
    carried_level: str | None, feinbegriff: str | None, third_level: str | None,
) -> tuple[str, str | None, str | None]:
    """(Oberkategorie, Begriff, Feinbegriff) of one stored category row as
    the list shows it - the columns of category_assignments, with
    `carried_level` the third level stored on the row and `third_level`
    the file's own. A row carried from a twin is looked up by the one
    stored on it, every other row by the file's; an automatic row whose
    entry is shown in another place stands there (`INSTEAD`).

    The one reading `ui/data.assignments_with_begriffe` builds the rows by
    and `index/db.automatic_in_force` tells a rejected row by (Aufgabe 596:
    a rejection names the entry shown, K1 of Bericht 595)."""
    level = carried_level if herkunft in CARRIED else third_level
    entry = (oberkategorie, begriff_for(herkunft, oberkategorie, unterkategorie, level),
             feinbegriff_for(herkunft, oberkategorie, unterkategorie, level, feinbegriff))
    return entry if manual else INSTEAD.get(entry, entry)

#: The twelfth Oberkategorie, the user's own categories (Etappe I, Aufgabe
#: 489; Auftrag Abschnitt 201.3 (2), 202.2 (8) to (12)). **A fixed key**,
#: stored as the Oberkategorie of a category by hand like any other, and
#: shown in the language of the window - "Eigene Kategorien" / "My
#: categories" (decisions (1) and (9) of 2026-10-17 on Bericht 488;
#: `texts.oberkategorie_label`). A later name costs no migration, and what
#: the index holds does not depend on the language. Its Begriffe are the
#: user's, listed in the index (`index/db.user_categories`), and they come
#: into a vocabulary through `with_user_categories` - never into
#: `VOCABULARY` itself, which stays the fixed eleven.
MYPATCHES = "MyPatches"


@dataclass(frozen=True)
class Vocabulary:
    """Which Oberkategorien there are, the Begriffe of each, and the
    Feinbegriffe below each Begriff or below "ohne Begriff" - whether or
    not a single patch carries them (decision of 2026-10-10 on Bericht
    432, Frage 4 (a): everything is shown, also at 0).

    **A value, not this module's table.** `VOCABULARY` below is the one
    built from the table; whoever counts or lists takes a `Vocabulary` and
    is handed that one by default. MyPatches (Etappe I, Aufgabe 489)
    brings one more Oberkategorie with Begriffe from a list of the user's
    - `with_user_categories` gives the vocabulary that has it (the window
    is handed the one of its index, `ui/data.index_vocabulary`), and
    nothing that reads a vocabulary needs to know there were eleven."""

    oberkategorien: tuple[str, ...]
    #: Oberkategorie -> its Begriffe, in the order of the table.
    begriffe: Mapping[str, tuple[str, ...]]
    #: (Oberkategorie, Begriff or None for "ohne Begriff") -> Feinbegriffe.
    feinbegriffe: Mapping[tuple[str, str | None], tuple[str, ...]]
    #: The Oberkategorien that have no entry "ohne Begriff" - MyPatches:
    #: an assignment to "Eigene Kategorien" alone would say nothing
    #: (decision (10) of 2026-10-17 on Bericht 488). The eleven have it.
    without_ohne_begriff: frozenset[str] = frozenset()

    def terms(self, oberkategorie: str) -> tuple[Term, ...]:
        """The entries below one Oberkategorie: every Begriff, each
        followed by its Feinbegriffe, then "ohne Begriff" and its own -
        which the column browser counts and does not show (`Term`) -,
        unless the Oberkategorie has none (`without_ohne_begriff`).
        () for an Oberkategorie the vocabulary does not have. The order
        is the table's; sorting by how often an entry occurs is the
        widget's business (Etappe E2)."""
        if oberkategorie not in self.oberkategorien:
            return ()
        column: list[Term] = []
        last = () if oberkategorie in self.without_ohne_begriff else (None,)
        for begriff in (*self.begriffe.get(oberkategorie, ()), *last):
            column.append(Term(begriff))
            column.extend(Term(begriff, fein)
                          for fein in self.feinbegriffe.get((oberkategorie, begriff), ()))
        return tuple(column)

    def has(self, oberkategorie: str, begriff: str | None = None,
            feinbegriff: str | None = None) -> bool:
        """Whether (Oberkategorie, Begriff, Feinbegriff) is an entry of
        this vocabulary - one of `terms(oberkategorie)`, "ohne Begriff"
        (no Begriff, no Feinbegriff) included."""
        return (oberkategorie in self.oberkategorien
                and Term(begriff, feinbegriff) in self.terms(oberkategorie))

    def with_oberkategorie(self, oberkategorie: str, begriffe: Iterable[str],
                           ohne_begriff: bool = True) -> Vocabulary:
        """This vocabulary and one more Oberkategorie after the others,
        with the Begriffe given and no Feinbegriffe - and without "ohne
        Begriff" where `ohne_begriff` is False."""
        if oberkategorie in self.oberkategorien:
            raise ValueError(f"the vocabulary already has {oberkategorie!r}")
        return Vocabulary(
            oberkategorien=(*self.oberkategorien, oberkategorie),
            begriffe={**self.begriffe, oberkategorie: tuple(dict.fromkeys(begriffe))},
            feinbegriffe=self.feinbegriffe,
            without_ohne_begriff=(self.without_ohne_begriff if ohne_begriff
                                  else self.without_ohne_begriff | {oberkategorie}),
        )

    def with_user_categories(self, names: Iterable[str]) -> Vocabulary:
        """This vocabulary with MyPatches after the others: the user's
        categories as its Begriffe, **by name** - the order of the column
        browser on the right and of the second drop-down (decision (15) of
        2026-10-17 on Bericht 488) -, no "ohne Begriff" (10) and no
        Feinbegriffe (16). By `str.casefold`, as the drop-down sorts the
        Begriffe of the eleven (`ui/detail.term_choices`); two names that
        differ in their case alone cannot both be there (14)."""
        return self.with_oberkategorie(MYPATCHES, sorted(names, key=str.casefold),
                                       ohne_begriff=False)


def vocabulary_of(
    oberkategorien: Iterable[str],
    entries: Iterable[tuple[str, str | None, str | None]],
) -> Vocabulary:
    """The vocabulary of `oberkategorien`, in that order, holding every
    (Oberkategorie, Begriff, Feinbegriff) of `entries` once, in the order
    first seen. An entry below an Oberkategorie that is not listed is an
    error rather than a Begriff nobody is offered."""
    oberkategorien = tuple(oberkategorien)
    begriffe: dict[str, list[str]] = {ober: [] for ober in oberkategorien}
    feinbegriffe: dict[tuple[str, str | None], list[str]] = {}
    for ober, begriff, fein in entries:
        if ober not in begriffe:
            raise ValueError(f"{ober!r} is not among the Oberkategorien")
        if begriff is not None and begriff not in begriffe[ober]:
            begriffe[ober].append(begriff)
        if fein is not None and fein not in feinbegriffe.setdefault((ober, begriff), []):
            feinbegriffe[(ober, begriff)].append(fein)
    return Vocabulary(
        oberkategorien=oberkategorien,
        begriffe={ober: tuple(found) for ober, found in begriffe.items()},
        feinbegriffe={pair: tuple(found) for pair, found in feinbegriffe.items()},
    )


#: Everything `begriff_for` and `feinbegriff_for` can derive from this
#: module: the folders of the table and the Begriffe of step 3 - each
#: where it is shown (`INSTEAD`), and the second places of `ALSO`. A step
#: 2b row carries what the reference table brought, and that table is
#: built from this one (reference.py).
VOCABULARY = vocabulary_of(
    OBERKATEGORIEN,
    [
        *(INSTEAD.get(entry, entry) for entry in (
            (row.oberkategorie, row.begriff, row.feinbegriff)
            for row in TABLE.values() if row.oberkategorie is not None)),
        *((ober, begriff, fein) for (ober, _unter), (begriff, fein) in _HEURISTIC_BEGRIFFE.items()),
        *ALSO.values(),
    ],
)
