"""Module classes for the fingerprint strip (Auftrag 17.2).

Seven classes, derived from the eleven `category` values data/modules.xml
already carries - not invented here. Three of them needed a decision, all
three recorded below with the module names that forced it:

* **Clock modules are split out of their catalog categories.** Auftrag 17.2
  names the class "Sequencer/Clock", but the catalog spreads clocks across
  two other categories: `ClkGen` and `ClkRndGen` sit under LFO, `ClkDiv`
  and `ClkDivFix` under Logic. Left alone, a patch driven by a clock
  divider would show no sequencer segment at all.
* **`Audio` becomes "Effekt".** Its members are all processors of an
  existing signal - Clip, Compressor, Delay, Overdrive, Phaser, RingMod,
  Shaper, StereoChorus and so on - which is what the Auftrag's "Effekt"
  means. The catalog name is about signal type, not role.
* **`Morph` counts as modulation.** It is a performance modulation source,
  the same role an LFO plays, so it joins LFO/Mod rather than Utility.

Everything else maps straight through: Mixer, In/Out, Control and the
remaining Logic modules are Utility.

**The G1-Mods layer since Aufgabe 591** (`catalog.load_mods_layer`;
decision F-2 of the Auftraggeber of 2026-10-30 on Bericht 590, C2): its
modules take the class of their category with " (mods)" cut off, by the
same table. Two categories Clavia's catalog does not have: "Sequencer",
spelt right, and "MIDI" - NoteOut and CCOut, outputs like Clavia's
"In/Out", so Utility. No eighth class; seven colours are already more
than colour-blind eyes can keep apart. 8Counter goes by its category,
Logic, to Utility, and not with the clock dividers. A category the
layer may bring one day and nobody has placed is UNKNOWN, unlike
Clavia's fallback to Utility: the layer changes fast, and a wrong class
is worse than a visibly missing one. Asked for a v3.0 patch only - see
`class_of`.

The order of CLASS_ORDER is deliberate and is also the order segments are
drawn in - roughly the signal flow of a patch, from what makes sound to
what routes it. Because the order is fixed, position carries identity
alongside colour: the leftmost band is always oscillators. That matters:
seven colours where any two can touch cannot be made colour-blind-safe
(measured - see ui/theme.py), so colour alone must not be the only channel.
"""

from __future__ import annotations

from collections import Counter

from g1patchhamster.modules.catalog import lookup, lookup_mods

OSCILLATOR = "oscillator"
FILTER = "filter"
ENVELOPE = "envelope"
LFO = "lfo"
EFFECT = "effect"
SEQUENCER = "sequencer"
UTILITY = "utility"
UNKNOWN = "unknown"

#: Fixed drawing order. Never sorted by count - a class must keep its
#: position from row to row or the strip stops being comparable.
CLASS_ORDER = (OSCILLATOR, FILTER, ENVELOPE, LFO, EFFECT, SEQUENCER, UTILITY, UNKNOWN)

_BY_CATALOG_CATEGORY = {
    "Oscillator": OSCILLATOR,
    "Filter": FILTER,
    "Envelope": ENVELOPE,
    "LFO": LFO,
    "Audio": EFFECT,
    "Seqencer": SEQUENCER,  # the catalog's own spelling, not a typo here
    "Morph": LFO,
    "Logic": UTILITY,
    "Mixer": UTILITY,
    "In/Out": UTILITY,
    "Control": UTILITY,
}

#: Clocks, by module name, overriding the category they are filed under.
_CLOCK_MODULE_NAMES = frozenset({"ClkGen", "ClkRndGen", "ClkDiv", "ClkDivFix"})

#: What the G1-Mods layer appends to each of its categories.
_MODS_SUFFIX = " (mods)"

#: The layer's categories, without the suffix: Clavia's, and the two it
#: does not have (see the module docstring).
_BY_MODS_CATEGORY = {
    **_BY_CATALOG_CATEGORY,
    "Sequencer": SEQUENCER,
    "MIDI": UTILITY,
}


def class_of(type_id: int, family: str | None = None) -> str:
    """The fingerprint class of one module type id.

    Returns UNKNOWN for type ids the catalog does not resolve - type 6
    ("Morph", 0.38% of all modules in the archive) is the only such id
    today. Reported honestly rather than folded into Utility, for the same
    reason texts.DETAIL_UNKNOWN_MODULE_TYPE spells it out in the detail
    panel: a wrong class is worse than a visibly missing one. Since
    Aufgabe 512 the fingerprint strip and the detail panel leave the
    morph module of a 2.10 patch out before asking (`extract.is_legacy_morph`);
    the index's `structure_vector` still counts it here.

    **`family`, the patch's format, since Aufgabe 591.** For "3.0" a
    number Clavia's catalog does not describe is looked up in the G1-Mods
    layer as well; for any other format, and without one, it stays
    UNKNOWN - type 6 of a 2.10 file is the morph module, not the layer's
    "Random" (Bericht 590, BF-2). Every caller with a patch passes its
    `format_family`; the legend asks without one, for Clavia's numbers.
    """
    module_type = lookup(type_id)
    if module_type is None:
        return _mods_class(type_id) if family == "3.0" else UNKNOWN
    if module_type.name in _CLOCK_MODULE_NAMES:
        return SEQUENCER
    return _BY_CATALOG_CATEGORY.get(module_type.category, UTILITY)


def _mods_class(type_id: int) -> str:
    """The class of a G1-Mods module type, or UNKNOWN."""
    module_type = lookup_mods(type_id)
    if module_type is None:
        return UNKNOWN
    category = module_type.category.removesuffix(_MODS_SUFFIX)
    return _BY_MODS_CATEGORY.get(category, UNKNOWN)


def class_counts(type_ids, family: str | None = None) -> dict[str, int]:
    """How many modules of each class, in CLASS_ORDER, omitting empties.
    `family` as for `class_of`."""
    counts = Counter(class_of(t, family) for t in type_ids)
    return {name: counts[name] for name in CLASS_ORDER if counts[name]}
