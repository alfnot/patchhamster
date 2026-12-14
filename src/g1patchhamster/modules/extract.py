"""Extract the module list, cable count and voice count from a parsed patch.

Field order for v3.0 ModuleDump records ("index type xpos ypos") was
determined empirically, not assumed from docs/RESEARCH.md's SysEx section
(which documents "type:7 index:7 xpos:7 ypos:7" for the binary wire
protocol - a different serialization). Verified against 3168 real
ModuleDump blocks: the first field is unique within every single block
(0 duplicates), which is only consistent with it being a per-module index
- a "type" field would be expected to repeat constantly (patches commonly
use multiple oscillators/filters of the same type). Cross-checked by
decoding 011_patches/3Phase/ESBrassFirst.pch's ModuleDump against
data/modules.xml with this field order: the resulting module list (2x
SpectralOsc, PercOsc, Mixer, Keyboard, 2x ADSR, 2x FilterB, ...) is
musically coherent for a keyboard-played brass patch.

v3.0 voice count: no explicit "Voices=" field like v2.10 has. Position 7
(0-indexed) of the Header's numeric line lines up with where "Voices"
falls in v2.10's named field sequence (KbRangeMin, KbRangeMax, VelRangeMin,
VelRangeMax, BendRange, PMMode, PMTime, Voices, ...), and its value
distribution across ~4800 real v3.0 files is bounded to plausible voice
counts (1 most common, then 8/4/12/2/32/3/16/...) with a maximum of 32 -
matching docs/RESEARCH.md's documented Nord Modular polyphony ceiling
("simple patches up to ~32 voices") exactly. Sicherheit: hoch, but this is
a positional inference, not a documented field name - flagged accordingly.

v2.10 cables: no separate CableDump section like v3.0. Each module's own
section carries its incoming connections as Im<n>/Ih<n>/Ic<n> triples -
counting Im<n>= keys across all modules counts incoming cables.

**Correction (Auftrag 20, 2026-08-15) to what this file said before:** the
triple was described here as "source module, unclear third value, source
connector", i.e. Ic as the connector. That is the wrong way round. Ih
carries the connector, packed with a flag; Ic carries the cable colour.
Three independent findings, all of them checked against the archive:

* Ih's values are 0-8 and 64-67 and nothing else (17093 keys). That is a
  6-bit connector index with bit 6 used as a flag, exactly as NME's own
  reader takes it (`PchFileIO.cpp`): bit 6 set means the far end is an
  output, clear means it is another input - a cable daisy-chained off an
  input, which v3.0 writes just as plainly.
* Reading Ih that way and asking the catalog what signal the named
  connector carries splits Ic cleanly: audio connectors get Ic 0, control
  1, logic 2, master-slave 3. Those are the catalog's own `<def-signal>`
  keys, and the same numbers v3.0 puts in a cable's first field. Had Ic
  been the connector index, that lookup would have produced noise.
* Ic never exceeds 3, and a v2.10 header carries exactly four cable
  visibility flags (Cable0..Cable3) where v3.0 has seven.

**v2.10 parameters: `P<n>` is not the whole list.** A module section may
also carry `BP0`, and where it does, the parameters the file stores as
`P<n>` stop short of what the catalog knows - the missing tail is the 32
bits of `BP0`, the least significant first (AUFTRAG 139.2, Aufgabe 228,
held at 20 modules by Aufgabe 234). `EventSeq` is the loudest case: its
32 step values are *all* of them bits, which is why this file used to
describe them as kept "somewhere other than `P<n>`". The somewhere is
`BP0`. Six types carry the key - `EventSeq`, `CtrlSeq`, `NoteSeqB`,
`OscSineBank`, `NoteSeqA`, `Vocoder` - in 871 of 6794 archive files, and
0 modules of those types lack it. See `_v2_bp_tail`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from g1patchhamster.modules import legacy_values
from g1patchhamster.modules.catalog import ModuleType, lookup, lookup_mods, signal_types
from g1patchhamster.modules.sections import _MORPH_TYPE, PatchSections, extract_sections
from g1patchhamster.parser.scan import ParseResult
from g1patchhamster.parser.sections import (
    parse_v2_keyvalues,
    split_v3_parameter_records,
    split_v3_records,
)

_MODULE_N_RE = re.compile(r"^Module (\d+)$")
_IM_KEY_RE = re.compile(r"^Im(\d+)$")

#: The two halves of a patch. Every module and every cable sits in exactly
#: one of them, and a module index only identifies a module *within* its
#: own area - both areas number their modules from 1. Until now this was
#: implicit in the shape of the code (a list index into `area_positions`);
#: it is a stored field so that a caller, and a later SysEx upload, can ask.
AREA_POLY = 1     # the polyphonic voice area, once per voice
AREA_COMMON = 0   # the common area, once per patch

_MODULE_RECORD = 4  # index type xpos ypos
_CABLE_RECORD = 7   # colour, then module/connector/direction for each end

#: How a dump section says which half it describes. "true" is in here
#: because two archive files write their flags as words throughout - see
#: `sections.WORD_FLAGS`. NME's reader takes "true" as 0 and files those
#: two patches' poly modules under the common area; the files plainly mean
#: the opposite, and say "false" for the section that follows.
_POLY_FLAGS = frozenset({"1", "true"})

#: What v2.10 packs into Ih<n>: the low six bits are the connector index,
#: bit 6 says whether that connector is an output. See the module docstring.
_V2_CONNECTOR_MASK = 0x3F
_V2_IS_OUTPUT_BIT = 0x40


def _area(flag: str) -> int:
    return AREA_POLY if flag in _POLY_FLAGS else AREA_COMMON


@dataclass
class ModuleInstance:
    index: int
    type_id: int
    catalog: ModuleType | None  # None if type_id is not in data/modules.xml
    #: What the author called this module - "AmpEnv" rather than
    #: "ADSR". v2.10 keeps it in the module's own section as `Name=`,
    #: v3.0 in a NameDump; `extract_modules` fills it from whichever
    #: the file has, so callers need not know. None when the file gives
    #: the module no name at all (3.7% of modules archive-wide).
    instance_name: str | None = None
    #: Which half of the patch this module sits in - AREA_POLY or
    #: AREA_COMMON. v2.10 has no area marker and is read as all-poly, the
    #: same reading NME's own loader takes.
    area: int = AREA_POLY
    #: Where the module sits on the editor's grid. **Not pixels**: x is the
    #: column (measured range 0-6 over the whole archive) and y the row
    #: (0-88). None only when the file did not say.
    x: int | None = None
    y: int | None = None
    #: The knob settings the patch was saved with, in the order
    #: `catalog.parameters` lists them. Empty both for a module type that
    #: has no knobs and for one whose values the file did not carry - the
    #: catalog says which of the two it is.
    parameters: tuple[int, ...] = ()
    #: The G1-Mods layer's description of this module (Aufgabe 591, Weg F
    #: of Bericht 590) - for the name, the class and the Merkmal, nothing
    #: else. Set by the v3.0 reader alone, and only where `catalog` is
    #: None; `catalog` stays None, so the serialiser, `plan_upload` and
    #: `is_legacy_morph` see such a module as before: not sendable.
    #: **Never set for a v2.10 file**, whose type 6 is Clavia's morph
    #: module and the layer's type 6 "Random" (Bericht 590, BF-3).
    mods: ModuleType | None = None

    @property
    def category(self) -> str | None:
        return self.catalog.category if self.catalog else None

    def parameter_pairs(self) -> list[tuple[str, int]]:
        """(knob name, value), for as far as the two lists line up.

        Measured over 77814 v3.0 parameter records: the count the file
        states, the number of values it then writes, and the number of
        knobs the catalog describes agree every single time, with no
        exceptions. The zip is still written to be short-safe, because
        the catalog is a third-party file this project does not control.
        """
        if not self.catalog:
            return []
        return [
            (spec.name, value)
            for spec, value in zip(self.catalog.parameters, self.parameters)
        ]


@dataclass(frozen=True, slots=True)
class Cable:
    """One patch cord, with everything the file says about it.

    The seven numbers are kept as written rather than reduced to "these
    two modules are joined", because writing a patch back out to the G1
    needs every one of them: which connector, on which side, in which
    area, and in which colour.

    **Why the two ends are `a`/`b` and not `source`/`target`.** The file's
    field order is not signal order. Measured over all 2082846 cables in
    the archive, by the pair of direction flags:

    ====================  =========  ========================================
    (a, b)                    share  what it is
    ====================  =========  ========================================
    input, output            78.16%  the ordinary cable, written backwards
    input, input             20.56%  daisy chain - one input tapped off another
    output, input             1.29%  the ordinary cable, written forwards
    output, output          5 cables  impossible; damaged rows
    ====================  =========  ========================================

    So the first field is the *destination* in 98.7% of rows, and for a
    fifth of the archive there is no source end at all in the usual sense.
    Naming the fields "source" and "target" would have been wrong twice
    over. The direction flags are what carries the answer, and
    `source_module` and the three properties beside it read them.
    """

    area: int
    #: The signal type the cable carries, which is also the colour the
    #: editor draws it in - `catalog.signal_types()` names the numbers.
    color: int
    module_a: int
    connector_a: int
    a_is_output: bool
    module_b: int
    connector_b: int
    b_is_output: bool

    @property
    def signal(self) -> str | None:
        """"audio", "control", "logic", "master-slave", ... or None."""
        return signal_types().get(self.color)

    @property
    def is_chained(self) -> bool:
        """Both ends are inputs: this cable taps a signal off another
        cable rather than off an output. 21.7% of the archive's cables."""
        return not self.a_is_output and not self.b_is_output

    # The end flagged as an output is where the signal comes from. When
    # neither is - the chained case, and the five rows where both claim to
    # be outputs - end b is taken as upstream, which is how NME resolves
    # the same row. Inherited reading, not a documented fact, and it only
    # decides which way round such a pair is named: both ends are stored
    # either way, so a caller that cares can check `is_chained` and look.
    @property
    def source_module(self) -> int:
        return self.module_a if self.a_is_output else self.module_b

    @property
    def source_connector(self) -> int:
        return self.connector_a if self.a_is_output else self.connector_b

    @property
    def target_module(self) -> int:
        return self.module_b if self.a_is_output else self.module_a

    @property
    def target_connector(self) -> int:
        return self.connector_b if self.a_is_output else self.connector_a


@dataclass
class PatchModules:
    modules: list[ModuleInstance] = field(default_factory=list)
    cable_count: int = 0
    voices: int | None = None
    #: Cables as pairs of positions in `modules`, not as the patch's own
    #: module indices - those are handed out per area and repeat across
    #: areas, so they are not unique within a patch. Undirected: the pair is
    #: whichever two modules the cable joins. Cables whose endpoints cannot
    #: be resolved are dropped here but still counted in cable_count, so the
    #: two numbers may differ (measured: 0.3% of cables, in the same
    #: malformed-header files Arbeitspaket 1 already knows about).
    edges: list[tuple[int, int]] = field(default_factory=list)
    #: The same cables unreduced, in file order, area by area. `edges` is
    #: the projection this project's similarity search wanted; this is what
    #: the patch actually says.
    cables: list[Cable] = field(default_factory=list)
    #: "3.0" or "2.10". Carried because some facts about a patch depend
    #: on which format stated them - the output destination is 1-based in
    #: v2.10 and 0-based on the wire, so an upload cannot convert without
    #: knowing (Aufgabe 34).
    format_family: str | None = None
    #: Everything else the file says - the full header, module names, knob
    #: and controller and morph assignments, held notes, custom settings,
    #: free text. Read by `modules/sections.py`, which is where the six
    #: grammars are documented (Aufgabe 35).
    #:
    #: Filled by `extract_modules`, so nothing has to parse a file twice.
    #: The class is still called PatchModules, which is now narrower than
    #: what it holds; renaming it would touch a dozen call sites for a
    #: word, and the word is not what makes this readable.
    sections: PatchSections = field(default_factory=PatchSections)


def is_legacy_morph(patch: PatchModules, module: ModuleInstance) -> bool:
    """Whether `module` is the morph module of a v2.10 file (AUFTRAG 138.1).

    Type 6, called "Morph" by the 2.10 editor. The catalog, the ROM 3.03
    and Clavia's editor 3.03 have no module of that number; 3.0 keeps the
    four morph values in a section of its own, and `sections._read_v2`
    takes them out of this module into it (rule `R4`) - so nothing it
    carries is lost when it is left out, which is what Clavia's editor
    does on converting such a file (AUFTRAG 145.4; Bericht 511, C2: 59 of
    59 pairs). Since Aufgabe 512 the preview server leaves it out without
    a question, and the detail panel and the fingerprint strip do not show
    it (Entscheid des Auftraggebers vom 2026-10-21).

    **Only this one**: type 6 in a v3.0 file, or any other number the
    catalog does not describe, is a module PatchHamster cannot account
    for, and stays one. The same three conditions as the place where the
    reader takes the values: the format, the number, no catalog entry.
    """
    return (patch.format_family == "2.10" and module.type_id == _MORPH_TYPE
            and module.catalog is None)


def _extract_v3(result: ParseResult) -> PatchModules:
    """v3.0: module and cable sections are grouped, not interleaved.

    The section order is ModuleDump, ModuleDump, CableDump, CableDump - one
    pair per area (poly and common) - so the *i*-th CableDump belongs to the
    *i*-th ModuleDump. Pairing each CableDump with the ModuleDump that
    happens to precede it, which is the obvious reading, mismatches 95.3% of
    cable endpoints; pairing by position leaves 0.3% (measured over 21004
    cables in 500 files). The two area flag lines confirm it: head "1" pairs
    with head "1", "0" with "0".

    A cable record is always 7 fields (147888 of 147888 archive-wide),
    read as `colour, moduleA, connectorA, directionA, moduleB, connectorB,
    directionB`. All seven are kept - see `Cable`.

    `[ParameterDump]` is paired the same way and for the same reason. Its
    records name their own module index and type, so they could in
    principle be matched without pairing at all; going through the same
    per-area map instead means a module index is resolved once, by one
    rule, and a record naming a module the area does not have is dropped
    rather than landing on a same-numbered module in the other half.
    """
    modules: list[ModuleInstance] = []
    cable_count = 0
    voices = None
    # Per area, all three kept in section order so they can be paired by
    # position below.
    area_positions: list[dict[int, int]] = []   # patch module index -> position
    area_cables: list[list[Cable]] = []
    area_parameters: list[list[tuple[int, int, tuple[int, ...]]]] = []

    for name, content in result.sections:
        if name == "ModuleDump":
            flag, records = split_v3_records(content, _MODULE_RECORD)
            area = _area(flag)
            positions: dict[int, int] = {}
            for index, type_id, x, y in records:
                positions[index] = len(modules)
                described = lookup(type_id)
                modules.append(
                    ModuleInstance(
                        index=index,
                        type_id=type_id,
                        catalog=described,
                        # Here and nowhere else: the format is 3.0, and
                        # Clavia's catalog has no entry (Aufgabe 591).
                        mods=lookup_mods(type_id) if described is None else None,
                        area=area,
                        x=x,
                        y=y,
                    )
                )
            area_positions.append(positions)
        elif name == "CableDump":
            flag, records = split_v3_records(content, _CABLE_RECORD)
            area = _area(flag)
            cable_count += len(records)
            area_cables.append([
                Cable(
                    area=area,
                    color=color,
                    module_a=module_a,
                    connector_a=connector_a,
                    a_is_output=bool(direction_a),
                    module_b=module_b,
                    connector_b=connector_b,
                    b_is_output=bool(direction_b),
                )
                for color, module_a, connector_a, direction_a,
                    module_b, connector_b, direction_b in records
            ])
        elif name == "ParameterDump":
            _flag, parameter_records = split_v3_parameter_records(content)
            area_parameters.append(parameter_records)
        elif name == "Header":
            fields = None
            for line in content.split("\n"):
                if line.startswith("Version="):
                    continue
                candidate = line.split()
                if len(candidate) > 7:
                    fields = candidate
                    break
            if fields is not None:
                try:
                    voices = int(fields[7])
                except ValueError:
                    voices = None

    edges: list[tuple[int, int]] = []
    cables: list[Cable] = []
    for area_index, area_cable_list in enumerate(area_cables):
        positions = area_positions[area_index] if area_index < len(area_positions) else {}
        cables.extend(area_cable_list)
        for cable in area_cable_list:
            if cable.module_a in positions and cable.module_b in positions:
                edges.append((positions[cable.module_a], positions[cable.module_b]))

    for area_index, parameter_records in enumerate(area_parameters):
        positions = area_positions[area_index] if area_index < len(area_positions) else {}
        for index, type_id, values in parameter_records:
            position = positions.get(index)
            # The type in the record is redundant with the one the
            # ModuleDump already gave; a disagreement would mean the
            # pairing is wrong, so the values are left off rather than
            # written onto a module they may not belong to. Measured over
            # the archive: this never fires.
            if position is not None and modules[position].type_id == type_id:
                modules[position].parameters = values

    return PatchModules(
        modules=modules,
        cable_count=cable_count,
        voices=voices,
        edges=edges,
        cables=cables,
    )


def _number(kv: dict[str, str], key: str) -> int | None:
    raw = kv.get(key)
    if raw is None or not raw.lstrip("-").isdigit():
        return None
    return int(raw)


def _v2_parameters(kv: dict[str, str]) -> tuple[int, ...]:
    """P0, P1, P2 ... up to the first one the section does not have.

    Stopping at the first gap rather than filling it from the catalog's
    default: this reads what the file says, and a value nobody wrote down
    is not a value. The tail beyond this list is not guesswork either -
    `_v2_bp_tail` reads it out of `BP<n>`.

    **A v2.10 module often has one value fewer than the catalog lists,
    and that is not a defect.** Counted over the 145803 v2.10 modules in
    the archive whose type the catalog knows: 118481 match it exactly and
    25757 fall one short - and for 98.7% of those the missing knob is
    named `mute`, `Mute` or `bypass`, a switch OS 3.0 added and OS 2.x did
    not have. The other 1565 have bigger gaps, led by EventSeq (747),
    whose 32 step values 2.10 keeps in `BP0`, one per bit.

    In every one of these cases the values that *are* there line up with
    the front of the catalog's list, which is what makes reading them
    positionally safe: a v2.10 file is a shorter list of the same knobs,
    not a different one.
    """
    values: list[int] = []
    while True:
        value = _number(kv, f"P{len(values)}")
        if value is None:
            return tuple(values)
        values.append(value)


def _v2_bp_tail(kv: dict[str, str], described, stored: tuple[int, ...]
                ) -> tuple[int, ...]:
    """The parameters `BP0` carries, appended behind the stored `P<n>`.

    **AUFTRAG 139.2**, measured in Aufgabe 228 and held at 20 modules by
    Aufgabe 234: where a 2.10 file stores fewer parameters than 3.0 knows,
    the missing tail is the bits of `BP0`, the least significant first.
    Has the type no `BP0`, Clavia writes 0 - which is what the catalog
    default already does, so this returns the stored list unchanged.

    **Raw bits, on purpose: this runs BEFORE `legacy_values.convert`.**
    That is the one design decision of this repair (AUFTRAG 140.7 Punkt
    1), and Aufgabe 236 Teil A measured it rather than arguing it. Of the
    221 tail positions in the twenty Clavia reference pairs, 10 carry a
    conversion rule - `OscSineBank.osc2..osc6 mute` in `05_IceCoast` and
    `07_DirtOrgan`, both with `BP0=31`. At all ten the raw bit is 1 and
    Clavia's own output is 0, so the `mute` inversion does apply to these
    bits. Appending them here lets `convert` do it, instead of a second
    copy of the rule table further down.

    `BP0` is signed (`-2075745061` occurs). In Python `(negative >> n) & 1`
    gives the right bit for `n < 32`; beyond 32 it would give ones
    forever, so the tail is cut at 32 bits. Measured over the whole
    archive in Aufgabe 229: 0 modules need a tail longer than 32.
    """
    if described is None:
        return stored
    missing = len(described.parameters) - len(stored)
    if missing <= 0:
        return stored
    word = _number(kv, "BP0")
    if word is None:
        return stored
    return stored + tuple((word >> n) & 1 for n in range(min(missing, 32)))


def _extract_v2(result: ParseResult) -> PatchModules:
    """v2.10 has no CableDump: each module's own section lists its incoming
    cables as Im<n>/Ih<n>/Ic<n>, where n is the number of the input those
    three describe. So a cable is "into input n of the module owning this
    section, from Im<n>", and Ih/Ic say from which connector and in what
    colour - see the module docstring for how those two were decoded.

    Each cable is built with the owning module as end **a** and the far
    end as **b**, which is the layout v3.0 uses for 98.1% of its rows and
    the one `Cable.source_module` resolves correctly in both the plain and
    the daisy-chained case. The two formats therefore hand the rest of the
    program the same shape, and only this function knows they differ.

    v2.10 names no areas. Every module is read as belonging to the poly
    area, which is what NME's loader does with the same files. It is a
    convention rather than a statement by the file, and `AREA_POLY` here
    should be read as "unstated" as much as "poly"."""
    modules: list[ModuleInstance] = []
    cables: list[Cable] = []
    cable_count = 0
    voices = None
    positions: dict[int, int] = {}       # patch module index -> position
    incoming: list[tuple[int, int]] = []  # (owning module index, source index)

    for name, content in result.sections:
        if name == "Header":
            header_kv = parse_v2_keyvalues(content)
            if "Voices" in header_kv:
                try:
                    voices = int(header_kv["Voices"])
                except ValueError:
                    voices = None
            continue

        m = _MODULE_N_RE.match(name)
        if not m:
            continue
        idx = int(m.group(1))
        kv = parse_v2_keyvalues(content)
        type_id = int(kv["Type"]) if "Type" in kv and kv["Type"].lstrip("-").isdigit() else None
        if type_id is None:
            continue
        positions[idx] = len(modules)
        described = lookup(type_id)
        modules.append(
            ModuleInstance(
                index=idx,
                type_id=type_id,
                catalog=described,
                instance_name=kv.get("Name"),
                area=AREA_POLY,
                # Col/Row, the same grid v3.0 writes as xpos/ypos.
                x=_number(kv, "Col"),
                y=_number(kv, "Row"),
                # **Umgerechnet, nicht roh** (Aufgabe 58). 2.10 kodiert
                # Wahlschalter um eins verschoben und `mute` umgekehrt;
                # Clavias eigener Editor rechnet beim Speichern nach 3.0
                # genau so um. Hier einmal, damit jeder Verbraucher
                # dieselbe Kodierung sieht - siehe legacy_values.py.
                # **Der `BP0`-Schwanz kommt VOR der Umrechnung** -
                # AUFTRAG 139.2, Entwurfsentscheidung 140.7 Punkt 1,
                # gemessen in Aufgabe 236 Teil A. Siehe `_v2_bp_tail`.
                # Since Aufgabe 483 the conversion may make the list one
                # longer: a stored 0 at one of the thirteen selectors gets
                # mute/bypass 1 appended, as Clavia writes it
                # (`legacy_values.SELECTORS_WITH_OFF`).
                parameters=legacy_values.convert(
                    described,
                    _v2_bp_tail(kv, described, _v2_parameters(kv)),
                ),
            )
        )

        for key in kv:
            connection = _IM_KEY_RE.match(key)
            if not connection:
                continue
            cable_count += 1
            input_index = int(connection.group(1))
            source = _number(kv, key)
            if source is None:
                continue
            incoming.append((idx, source))
            packed = _number(kv, f"Ih{input_index}")
            if packed is None:
                # Which two modules are joined is already recorded above.
                # Through which connector is not, and a cable record with
                # a made-up connector would be worse than one fewer. The
                # archive has an Ih for every single Im (17093 of each),
                # so this is a guard, not a case that is known to occur.
                continue
            cables.append(
                Cable(
                    area=AREA_POLY,
                    color=_number(kv, f"Ic{input_index}") or 0,
                    module_a=idx,
                    connector_a=input_index,
                    a_is_output=False,
                    module_b=source,
                    connector_b=packed & _V2_CONNECTOR_MASK,
                    b_is_output=bool(packed & _V2_IS_OUTPUT_BIT),
                )
            )

    edges = [
        (positions[source], positions[target])
        for target, source in incoming
        if source in positions and target in positions
    ]
    return PatchModules(
        modules=modules,
        cable_count=cable_count,
        voices=voices,
        edges=edges,
        cables=cables,
    )


def extract_modules(result: ParseResult) -> PatchModules:
    """The whole file: modules and cables here, the rest in `sections.py`.

    Both halves come from the one parse. `extract_sections` is handed
    `_area` so that the two agree on what a section flag means without
    either importing the other's idea of it.
    """
    if not result.ok:
        return PatchModules()
    if result.format_family == "3.0":
        patch = _extract_v3(result)
    elif result.format_family == "2.10":
        patch = _extract_v2(result)
    else:
        return PatchModules()
    patch.format_family = result.format_family
    # **The modules go in as well** (Aufgabe 245, Weg `a2` of AUFTRAG
    # 152.3): three of the five v2.10 rules ask which module is the
    # type-6 morph module, and this is the one place that has already
    # read every `Type=` in the file. The alternative was a second
    # `Type=` reader inside `sections.py`; there is still exactly one.
    patch.sections = extract_sections(result, _area, patch.modules)
    # One field for both formats. v2.10 keeps a module's title inside its
    # own section and `_extract_v2` has always read it; v3.0 keeps it in a
    # NameDump, which nothing read until Aufgabe 35. Copying it onto the
    # module here means every caller asks the same question of the same
    # attribute, and neither has to know which format it is looking at.
    for module in patch.modules:
        if module.instance_name is None:
            module.instance_name = patch.sections.names.get((module.area, module.index))
    return patch
