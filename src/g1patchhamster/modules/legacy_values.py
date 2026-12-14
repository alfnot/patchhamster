"""What format 2.10 encodes differently from 3.0, undone on read.

Aufgabe 58, on the evidence collected in Aufgabe 47/48/51 (AUFTRAG.md
Abschnitt 56). Clavia's own editor converts these values when it saves a
2.10 patch as 3.0. The values "one above the catalog maximum" that this
project refused for 3235 patches were never invalid - they were read
wrong.

**Undone on read, once, here.** Every consumer then sees one encoding.
The alternative - each consumer correcting for itself - is what the
project already had for output destinations, in two places that had to
remember (`serialize._out_assign_offset` and `audio_out._from_one_based`),
and the second one is why the first was needed.

Three rules, all 2.10 only:

1. **Selectors: value - 1.** A named list, not a derived feature. Aufgabe
   51 measured why: no catalog attribute separates them. `FilterF.slope`
   is shifted and `FilterE.slope` is not - same parameter name, same
   absent formatter, opposite behaviour. The list is also the only form
   whose expected divergence from NME stays countable, which is what
   makes the A4b comparison able to notice it growing.
2. **`role="mute"`: 1 - value.** An inversion, not a shift: 2.10 stores
   "oscillator on" where 3.0 stores "muted". `DrumMaker.pch` carries both
   directions in one file (0 -> 1 at module 2, 1 -> 0 at module 4), which
   a subtraction with clamping could not produce.
3. **`role` containing `out,assign`: value - 1.** Already known since
   Auftrag 20, and the one rule NME applies too (`PchFileIO.cpp:306`).

**Exactly one rule per parameter.** `1-4Switch.out` sits on the list *and*
carries `audio,out,assign`; applying both would subtract two. The
dispatch below is a chain, not three passes, so that cannot happen - and
a test holds it there.

**And one addition, Aufgabe 483: a stored 0 at thirteen selectors means
"off".** 2.10 counts these selectors from 1 and keeps 0 for a module that
is switched off; 3.0 has a mute or bypass switch for that instead. Clavia's
editor writes such a module as selector 0 **and mute/bypass 1** - measured
at 19 of 19 modules in Aufgabe 482, with mute/bypass 0 at all 46 modules of
the same types whose selector was not 0. See `SELECTORS_WITH_OFF`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only, no import at runtime
    from g1patchhamster.modules.catalog import ModuleType

#: The role that marks an output destination. Substring, as NME tests it:
#: `morph,assign` also contains "assign" and must not be caught.
OUT_ASSIGN = "out,assign"
MUTE = "mute"

#: Evidence for a selector being read one too high. **Each entry says what
#: it rests on**, so that whoever reads this list later can tell a
#: measurement from an inference without AUFTRAG.md open beside them.
#:
#: "Editor" means: the patch named here went through Clavia's own editor,
#: which wrote the converted value into its 3.0 output. The pairs are in
#: `tests/reference/zaehlweise_210/`, and a test compares against them.
#:
#: "Analogie" means: no editor proof of its own. Carried by its family -
#: every family here has at least two members proven at the editor - and
#: by the distribution measurement of Aufgabe 47, whose figure is given.
SHIFTED_SELECTORS: dict[tuple[str, str], str] = {
    ("OscB", "waveform"): "Editor: HappyPulse (4 -> 3 und 1 -> 0)",
    ("OscA", "waveform"): "Editor: NLpower (Modul 3 und 10), Bass02 (3 -> 2)",
    ("OscSlvA", "waveform"): "Editor: Bass02 (4 -> 3)",
    ("LFOC", "waveform"): "Editor: NLpower (1 -> 0)",
    ("LFOSlvA", "waveform"): "Editor: octavia2 (5 -> 4)",
    ("FilterE", "filter type"): "Editor: Recheman (4 -> 3), NLpower (1 -> 0)",
    ("FilterF", "slope"): "Editor: Bass02 (3 -> 2)",
    ("SpectralOsc", "partials"): "Editor: Recheman (2 -> 1)",
    ("1-4Switch", "out"): "Editor: NLpower (4 -> 3)",
    # --- kein eigener Editor-Beleg -------------------------------------
    ("LFOA", "waveform"): (
        "Analogie: Familie LFO, belegt an LFOC und LFOSlvA. "
        "Aufgabe 47: TVD 0,538 unverschoben gegen 0,086 verschoben, "
        "34 betroffene Patches. Kein eigener Beleg."
    ),
    ("4-1Switch", "in"): (
        "Analogie: Familie Schalter, belegt an 1-4Switch.out. "
        "Aufgabe 47: TVD 0,589 unverschoben gegen 0,201 verschoben, "
        "2 betroffene Patches. Kein eigener Beleg."
    ),
}

#: The entries above that rest on an inference rather than a measurement.
#: Named so a report can say so without re-reading the prose.
BY_ANALOGY = frozenset(
    key for key, why in SHIFTED_SELECTORS.items() if why.startswith("Analogie")
)

#: The selectors whose stored 0 in 2.10 means "off": (type, selector) ->
#: (the mute or bypass switch 3.0 sets to 1 for it, evidence). The thirteen
#: entries of NME's `kLegacySelectorWithOff` (Bericht 481, E1); the
#: Auftraggeber decided on all thirteen (2026-10-17, Bericht 482 F3,
#: Frage 1 (a)).
#:
#: "Editor" means the same as above, but the pairs are in
#: `tests/reference/clavia_pch_wahlschalter/` and the comparison is
#: `tests/test_clavia_wahlschalter.py`. "Analogie" means no editor proof of
#: its own, carried by its family - and neither of the two occurs with a 0
#: in any 2.10 file of the archive (Bericht 481, E5), so the inference has
#: no effect there.
#:
#: In every one of the thirteen types the switch is the **last** catalog
#: position, the one OS 3.0 added - which is why a 2.10 file never stores
#: it (0 of 44418 modules, Bericht 481 E2) and why `convert` can simply
#: append it.
SELECTORS_WITH_OFF: dict[tuple[str, str], tuple[str, str]] = {
    ("2Output", "destination"): ("mute", "Editor: 01_MS20_WK Modul 30 (0 -> Mute 1)"),
    ("1Output", "dest"): ("mute", "Editor: 02_StereoEff02 Modul 15 (0 -> Mute 1)"),
    ("OscA", "waveform"): ("Mute", "Editor: 03_talkbox2 Modul 1 (0 -> Mute 1)"),
    ("OscB", "waveform"): ("mute", "Editor: 04_Moogish Modul 2, 3 und 4 (0 -> Mute 1)"),
    ("OscSlvA", "waveform"): ("mute", "Editor: 05_ChurchOrg01 Modul 12, 25 und 26 (0 -> Mute 1)"),
    ("LFOA", "waveform"): ("mute", "Editor: 06_EnvelopOsc Modul 24, 28, 29 und 31 (0 -> Mute 1)"),
    ("LFOC", "waveform"): ("mute", "Editor: 07_HorrorWhist Modul 14 (0 -> Mute 1)"),
    ("FilterE", "filter type"): ("bypass", (
        "Editor: 08_31819 Modul 6, 01_SineHarm Modul 8 und 02_MetalHurl Modul 6 "
        "(0 -> Bypass 1); die zwei letzten ohne Meldung beim Laden (Bericht 484, C1)")),
    ("4-1Switch", "in"): ("mute", "Editor: 01_MS20_WK Modul 6 (0 -> Mute 1)"),
    ("1-4Switch", "out"): ("mute", "Editor: 09_NLharpsich Modul 9 und 18 (0 -> Mute 1)"),
    ("FilterF", "slope"): ("bypass", "Editor: 10_DoubleOrgan Modul 6 (0 -> Bypass 1)"),
    # --- kein eigener Editor-Beleg -------------------------------------
    ("LFOSlvA", "waveform"): ("mute", (
        "Analogie: Familie LFO, belegt an LFOA und LFOC. Im Bestand 0 Module "
        "mit 0 an dieser Stelle (Bericht 481, E5). Kein eigener Beleg.")),
    ("SpectralOsc", "partials"): ("mute", (
        "Analogie: Familie Oszillator, belegt an OscA, OscB und OscSlvA. Im "
        "Bestand 0 Module mit 0 an dieser Stelle (Bericht 481, E5). "
        "Kein eigener Beleg.")),
}

#: The entries of `SELECTORS_WITH_OFF` that rest on an inference.
OFF_BY_ANALOGY = frozenset(
    key for key, (_switch, why) in SELECTORS_WITH_OFF.items() if why.startswith("Analogie")
)

#: One entry per type, so `convert` can look it up by the type alone.
_OFF_BY_TYPE = {type_name: (selector, switch)
                for (type_name, selector), (switch, _why) in SELECTORS_WITH_OFF.items()}


def rule_for(type_name: str, spec) -> str | None:
    """Which rule applies here: "shift", "mute", "out" or None.

    Split out from `convert` so the A4b comparison can ask the same
    question the reader answers, rather than keeping its own copy of the
    list - one list, two readers.
    """
    if (type_name, spec.name) in SHIFTED_SELECTORS:
        return "shift"
    role = spec.role or ""
    if OUT_ASSIGN in role:
        return "out"
    if role == MUTE:
        return "mute"
    return None


def convert(catalog: ModuleType | None, values: tuple[int, ...]) -> tuple[int, ...]:
    """The stored 2.10 values, as 3.0 would have written them.

    Values are clamped at zero, and at the thirteen selectors of
    `SELECTORS_WITH_OFF` a stored 0 also switches the module off: the
    mute or bypass position is appended as 1. Both together are what
    Clavia's editor writes - selector 0 and mute/bypass 1 at 19 of 19
    modules (Aufgabe 482). The 0 is not "outside the format's range", as
    this docstring said until Aufgabe 483; in 2.10 it means "off". *(It
    cited "Auftrag 20" for that - meaning Aufgabe 20, which is recorded in
    AUFTRAG Abschnitt 37 and counted output destinations from 1; the "ten
    modules archive-wide" storing 0 were the count of 2026-08, ten of 6965
    2Output modules. Neither said what the 0 means.)*

    **The raw value decides, not the converted one** - after `max(0, x - 1)`
    a stored 0 and a stored 1 are both 0. The switch is appended only when
    the file stops exactly in front of it, which in every one of the
    thirteen types means: it stored everything but the last position. A
    file that stores the switch itself keeps its own value (it happens in
    no 2.10 file of the archive, Bericht 481 E2, so nothing measured says
    otherwise); a list shorter than that is left as it is, because
    appending there would leave a gap. No message: like `shift` and
    `mute`, this is the format's encoding, converted the way Clavia
    converts it, not a replaced value.

    A module whose type the catalog does not describe is returned
    unchanged: without the parameter list there is no way to tell which
    position means what, and guessing would be worse than leaving it.

    **The `BP0` tail arrives here already appended** (`extract._v2_bp_tail`,
    AUFTRAG 139.2). The loop below therefore converts those positions like
    any other, which is the whole point of appending them before this call
    and not after: the rule table stays in one place. `position >= len(out)`
    still breaks for the ordinary short list - a v2.10 module without the
    `mute` switch OS 3.0 added, and without a `BP0` to fill it from.
    Aufgabe 236 Teil A measured that the order is not cosmetic: 10 of the
    221 tail positions in the twenty Clavia pairs carry rule `"mute"`, and
    at all ten Clavia's own output agrees with converting them.
    """
    if catalog is None or not catalog.parameters:
        return values

    out = list(values)
    for position, spec in enumerate(catalog.parameters):
        if position >= len(out):
            break
        rule = rule_for(catalog.name, spec)
        if rule == "mute":
            out[position] = max(0, 1 - out[position])
        elif rule is not None:              # "shift" or "out", both minus one
            out[position] = max(0, out[position] - 1)

    # Appended after the loop and as 1, the 3.0 value: the `mute` inversion
    # above is for what a 2.10 file stores, and this is not stored.
    off = _OFF_BY_TYPE.get(catalog.name)
    if off is not None:
        names = [spec.name for spec in catalog.parameters]
        selector, switch = names.index(off[0]), names.index(off[1])
        if selector < len(values) and values[selector] == 0 and len(values) == switch:
            out.append(1)
    return tuple(out)
