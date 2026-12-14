"""Filterable Merkmale: what a patch demonstrably contains (Auftrag 18.3).

A different kind of statement from both other axes, and the reason it gets
its own filter section rather than joining the tags:

======================  ==========================  ======================
                        Tag (Abschnitt 16)          Merkmal (this file)
======================  ==========================  ======================
Evidence                folder and file names       the modules themselves
Example                 ``#mellow``, ``#dark``      polyphon, Filtermodul
Certainty               a guess, with a confidence  measured
======================  ==========================  ======================

Because a Merkmal is measured rather than guessed, it carries **no
confidence and no Herkunft**, and the confidence filter must not touch it -
there is nothing for that filter to say about a fact. Auftrag 11.1 requires
Herkunft precisely because categories and tags *are* uncertain; recording
"Herkunft: the file says so" here would be noise.

**Only six of the eleven candidates are offered.** Measured over 1500
random patches, the rest are true of nearly everything and would be pills
that never narrow anything:

===================  =======  ===================  =======
offered              share    left out             share
===================  =======  ===================  =======
Filtermodul           50.8%   Utility-Modul         100.0%
monophon              24.9%   Oszillator             97.3%
Sequencer/Clock       18.9%   Hüllkurve              92.5%
läuft selbständig     15.5%   Effektmodul            83.8%
Audio-Eingang          4.3%   LFO                    83.1%
reiner Effekt-Patch    1.9%
===================  =======  ===================  =======

The same lesson the fingerprint strip learned about Utility: a signal
present in everything carries no information, however easy it is to
compute.

**A seventh since Aufgabe 591: "braucht G1-Mods"** - the patch carries a
module of the G1-Mods layer (`ModuleInstance.mods`, v3.0 only), which an
unmodified G1 cannot play. Measured like the others, from the modules.
Last in the order: no archive patch carries it. And its pill stands only
where a patch does (`SHOWN_ONLY_WHEN_FOUND`; decision F-3 of 2026-10-30
on Bericht 590) - "(0)" in nearly every index would be a pill that never
narrows anything, the case the table above was cut down to avoid.
"""

from __future__ import annotations

from g1patchhamster.modules.classes import FILTER, SEQUENCER, class_of
from g1patchhamster.modules.extract import PatchModules
from g1patchhamster.modules.properties import compute_properties

HAS_FILTER = "filter"
MONOPHONIC = "mono"
HAS_SEQUENCER = "sequencer"
STANDALONE = "standalone"
AUDIO_IN = "audio_in"
PURE_EFFECT = "pure_effect"
G1MODS = "g1mods"

#: Fixed order, most discriminating first - the same order the filter pills
#: appear in, so the most useful one is not buried at the bottom.
FEATURE_ORDER = (
    HAS_FILTER,
    MONOPHONIC,
    HAS_SEQUENCER,
    STANDALONE,
    AUDIO_IN,
    PURE_EFFECT,
    G1MODS,
)

#: Merkmale whose pill stands only where at least one patch carries them
#: (Aufgabe 591, F-3); the others stand also at (0).
SHOWN_ONLY_WHEN_FOUND = frozenset({G1MODS})


def features_for(patch: PatchModules) -> frozenset[str]:
    """Which Merkmale hold for this patch.

    `monophon` is deliberately absent, not False, when the voice count is
    unknown: `polyphonic` is None for the handful of files whose header is
    damaged (Arbeitspaket 3), and calling those monophonic would state
    something the file does not say.
    """
    if not patch.modules:
        return frozenset()

    properties = compute_properties(patch)
    classes = {class_of(module.type_id, patch.format_family) for module in patch.modules}

    found = set()
    if FILTER in classes:
        found.add(HAS_FILTER)
    if SEQUENCER in classes:
        found.add(HAS_SEQUENCER)
    if properties.polyphonic is False:
        found.add(MONOPHONIC)
    if properties.runs_standalone:
        found.add(STANDALONE)
    if properties.has_audio_in:
        found.add(AUDIO_IN)
    if properties.likely_pure_effect:
        found.add(PURE_EFFECT)
    if any(module.mods is not None for module in patch.modules):
        found.add(G1MODS)
    return frozenset(found)


def encode(features: frozenset[str]) -> str:
    """Storage form for the index: the keys in FEATURE_ORDER, comma-joined.

    The empty string for "measured, none apply" - deliberately not NULL.
    NULL is reserved for "never measured", which is what an index built
    before this column existed holds, and the two have to stay apart: the
    first is an answer, the second means the filter section cannot be
    trusted and must say so rather than show six pills matching nothing.
    """
    return ",".join(name for name in FEATURE_ORDER if name in features)


def decode(blob: str | None) -> frozenset[str] | None:
    """None stays None - see encode()."""
    if blob is None:
        return None
    return frozenset(part for part in blob.split(",") if part in FEATURE_ORDER)
