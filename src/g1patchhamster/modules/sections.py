"""The rest of what a .pch file says, beyond its modules and cables.

Aufgabe 35 (Schritt A2). `extract.py` reads the three sections that
describe the patch's *structure* - which modules, wired how, set to what.
This module reads the other six, plus the full header. Together they are
everything an upload needs; individually they are the parts nobody needed
until now, which is why they were never read.

**What they are for**, since most of them are not obvious from the name:

* **NameDump** - the names the user gave each module ("Bass Osc" rather
  than "OscB"). v2.10 keeps these inside each module's own section; v3.0
  gave them a section of their own, and this project has been showing
  them for legacy patches and nothing for modern ones ever since.
* **KnobMapDump** - the Nord Modular has 23 physical knobs above its
  display, and a patch may tie any of them to any parameter of any
  module. This is that wiring: knob 7 turns the filter's cutoff. Without
  it an uploaded patch looks right and cannot be played with.
* **CtrlMapDump** - the same idea for incoming MIDI controllers: CC 74
  moves this parameter. What a patch offers a sequencer or a second
  keyboard.
* **MorphMapDump** - the four "morphs" are the G1's macro controls: one
  movement changes many parameters at once, each by its own amount, which
  is what makes a single wheel sound musical rather than mechanical. The
  section holds the four current values and, per assignment, which
  parameter follows which morph and how far (`range`, signed).
* **CurrentNoteDump** - which notes were held when the patch was saved.
  Trivial in itself, and the reason a freshly loaded patch can make a
  sound before anything is played.
* **CustomDump** - per-module settings that are not parameters: an
  oscillator's frequency display in Hz or semitones, and suchlike. The
  editor's business, but the synth stores them, so an upload carries
  them.

**KeyboardAssignment has no section of its own on the wire, and it is not
lost.** It is four two-bit values that ride inside MorphMap - see
`MorphMapping` below.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import NamedTuple

from g1patchhamster.parser.sections import WORD_FLAGS, parse_v2_keyvalues

#: v3.0 dump sections carry an area flag; these do not, because they
#: describe the patch rather than one of its halves. The flag is instead
#: a field of each individual assignment.
_UNSECTIONED = ("KnobMapDump", "CtrlMapDump", "MorphMapDump", "KeyboardAssignment")

_NOTES_SECTIONS = ("Notes", "NOTES")


class NoteSlot(NamedTuple):
    """One held note: which, how hard, how long after release."""

    note: int
    attack: int
    release: int


class KnobMapping(NamedTuple):
    """One of the 23 front-panel knobs, tied to one parameter."""

    knob: int
    area: int
    module: int
    parameter: int


class CtrlMapping(NamedTuple):
    """One incoming MIDI controller, tied to one parameter."""

    control: int
    area: int
    module: int
    parameter: int


class MorphMapping(NamedTuple):
    """One parameter following one of the four morphs, by `depth`.

    `depth` is signed: a morph may push a parameter down as readily as up,
    and half the point of a macro control is that one movement raises some
    things while lowering others.
    """

    morph: int
    area: int
    module: int
    parameter: int
    depth: int


class CustomEntry(NamedTuple):
    """A module's non-parameter settings - display units and the like."""

    area: int
    module: int
    values: tuple[int, ...]


@dataclass(frozen=True)
class PatchHeader:
    """The patch's own settings, as the `[Header]` line lists them.

    Twenty-three numbers in one line, and until Aufgabe 35 this project
    read exactly one of them (`voices`, position 7). The names come from
    NME's reader, which is the only place they are written down at all.

    **`voices` is 1-based here and 0-based on the wire.** The file says 4
    and the upload writes 3. A detail with teeth: read it wrong and every
    patch arrives one voice short, and a monophonic patch arrives with
    none.

    **`pedal_mode` is missing on purpose.** The upload header has a field
    for it and the .pch line does not - 23 numbers, and no position for
    it. So it cannot be read from a file, and step A3 will have to write
    something; recorded here so that whoever does knows it is a gap in
    the file format rather than in this reader.
    """

    key_range_min: int
    key_range_max: int
    velocity_range_min: int
    velocity_range_max: int
    bend_range: int
    portamento_time: int
    portamento: bool
    voices: int
    separator_position: int
    #: `None` where the file carries no readable `OctShift` at all - only
    #: a v2.10 file can do that, and 41 of the main archive's 6 791 do
    #: (Aufgabe 256). **Not folded onto 0**: 225 more v2.10 files write
    #: `OctShift=0` out, and a reader that folded the two together would
    #: hand the writer no way to tell "the file says nothing" from "the
    #: file says zero" - AUFTRAG 148.3 needs exactly that difference.
    octave_shift: int | None
    retrigger_poly: int
    retrigger_common: int
    #: Four values NME's own reader calls unknown1..4 and neither project
    #: has decoded. Kept because an upload has to write them back, and
    #: writing back what was there beats writing a guess.
    unknown: tuple[int, int, int, int]
    #: Which cable colours the editor shows, in `catalog.signal_types`
    #: order: audio, control, logic, master-slave, user1, user2, none.
    #: v2.10 has four of these, v3.0 seven.
    cable_visibility: tuple[bool, ...]

    #: Positions of the 23 numbers, by name. Written out because the line
    #: is otherwise unreadable, and because two of them (7 and 8) are
    #: adjacent, both small, and easy to swap.
    FIELD_COUNT = 23


@dataclass
class PatchSections:
    """Everything in a .pch that is not a module, a cable or a parameter."""

    header: PatchHeader | None = None
    #: Module titles by (area, module index). v3.0 only - v2.10 keeps them
    #: in the module's own section, where `extract` already reads them.
    names: dict[tuple[int, int], str] = field(default_factory=dict)
    custom: list[CustomEntry] = field(default_factory=list)
    held_notes: list[NoteSlot] = field(default_factory=list)
    knobs: list[KnobMapping] = field(default_factory=list)
    controls: list[CtrlMapping] = field(default_factory=list)
    #: The four morphs' current values, and their keyboard assignments -
    #: the `[KeyboardAssignment]` section, which rides inside MorphMap on
    #: the wire rather than having a section of its own.
    morph_values: tuple[int, int, int, int] = (0, 0, 0, 0)
    morph_keyboard: tuple[int, int, int, int] = (0, 0, 0, 0)
    morphs: list[MorphMapping] = field(default_factory=list)
    #: The `[Notes]` free text. No counterpart in an upload - the synth is
    #: never told - but it is what the file says, and 23.1% of v3.0 files
    #: and every v2.10 file carry one.
    notes: str | None = None
    #: The name the patch calls itself. v2.10 keeps one in its header;
    #: v3.0 has none at all, and NME falls back to the file name there -
    #: which is why an upload takes its name as an argument rather than
    #: reading it here. Since Aufgabe 534 (P8 (a)) the program's upload
    #: passes the file name for both formats (`cli/upload.build_transfer`);
    #: this field is read, and sent nowhere.
    patch_name: str | None = None


def _ints(text: str) -> list[int]:
    """Every number in `text`, with true/false counted as 1/0.

    The two files that spell their flags as words (Auftrag 20, see
    `parser.sections.WORD_FLAGS`) do it in these sections too, not only
    in the module and cable dumps: Grandma2001's MorphMapDump begins each
    row with `false` where every other file writes `0`. Dropping the word
    instead of reading it shifts every field of the row by one, which
    produced morph assignments in area 8 of a patch that has two areas -
    the kind of value that is obviously wrong only if somebody looks.
    """
    found = []
    for token in text.split():
        if token in WORD_FLAGS:
            found.append(WORD_FLAGS[token])
        elif token.lstrip("-").isdigit():
            found.append(int(token))
    return found


def _header_from_line(numbers: list[int]) -> PatchHeader | None:
    if len(numbers) < PatchHeader.FIELD_COUNT:
        return None
    return PatchHeader(
        key_range_min=numbers[0],
        key_range_max=numbers[1],
        velocity_range_min=numbers[2],
        velocity_range_max=numbers[3],
        bend_range=numbers[4],
        portamento_time=numbers[5],
        portamento=bool(numbers[6]),
        voices=numbers[7],
        separator_position=numbers[8],
        octave_shift=numbers[9],
        retrigger_poly=numbers[10],
        retrigger_common=numbers[11],
        unknown=(numbers[12], numbers[13], numbers[14], numbers[15]),
        cable_visibility=tuple(bool(n) for n in numbers[16:23]),
    )


def _header_from_keyvalues(kv: dict[str, str]) -> PatchHeader | None:
    """v2.10's named header. A different shape, not a shorter one.

    It carries four cable-visibility flags where v3.0 has seven, no
    separator position at all, and its own spellings. NME does not map
    this onto its header struct - the legacy path leaves the header at
    its defaults - so an upload built from a v2.10 patch gets defaults
    there either way. Read here anyway: it is what the file says, and a
    reader that skips it is not the complete reader this step is for.
    """
    def number(key: str, fallback: int = 0) -> int:
        raw = kv.get(key)
        return int(raw) if raw is not None and raw.lstrip("-").isdigit() else fallback

    def number_or_none(key: str) -> int | None:
        """The same, but a missing key stays missing.

        Used for `OctShift` alone, because it is the one header key where
        absence and zero mean different things downstream (AUFTRAG 148.3,
        and the field's own comment).
        """
        raw = kv.get(key)
        return int(raw) if raw is not None and raw.lstrip("-").isdigit() else None

    if "Voices" not in kv:
        return None
    return PatchHeader(
        key_range_min=number("KbRangeMin"),
        key_range_max=number("KbRangeMax", 127),
        velocity_range_min=number("VelRangeMin"),
        velocity_range_max=number("VelRangeMax", 127),
        bend_range=number("BendRange"),
        portamento_time=number("PMTime"),
        portamento=bool(number("PMMode")),
        voices=number("Voices", 1),
        separator_position=0,          # v2.10 has none
        octave_shift=number_or_none("OctShift"),
        retrigger_poly=number("Retrig"),
        retrigger_common=number("Retrig"),
        unknown=(0, 0, 0, 0),
        cable_visibility=tuple(bool(number(f"Cable{n}")) for n in range(4)),
    )


def _mapping_rows(content: str, width: int) -> list[list[int]]:
    """Rows of `width` numbers, however the file breaks them into lines.

    Read as one token stream for the same reason `split_v3_records` is:
    a file that puts two rows on one line is otherwise read as one.
    """
    numbers = _ints(content)
    return [numbers[at:at + width] for at in range(0, len(numbers) - width + 1, width)]


def extract_sections(result, area_of, modules=()) -> PatchSections:
    """Read every section `extract_modules` does not.

    `area_of` turns a v3.0 dump section's flag into an area, so that both
    readers agree on what "1" means without either importing the other.

    `modules` are the ones `extract_modules` has already read, and only
    the v2.10 reader uses them: three of its five rules ask which module
    is the type-6 morph module (AUFTRAG 149.4). **Duck-typed on purpose**
    - `extract.py` imports this module, so importing `ModuleInstance`
    back would close a ring (AUFTRAG 152.3). Four attributes are read and
    no others: `.index`, `.type_id`, `.area`, `.parameters`.
    """
    sections = PatchSections()
    if result.format_family == "3.0":
        _read_v3(result, sections, area_of)
    elif result.format_family == "2.10":
        _read_v2(result, sections, modules)
    return sections


def _read_v3(result, out: PatchSections, area_of) -> None:
    for name, content in result.sections:
        if name == "Header" and out.header is None:
            for line in content.split("\n"):
                if line.startswith("Version="):
                    continue
                header = _header_from_line(_ints(line))
                if header is not None:
                    out.header = header
                    break
        elif name == "NameDump":
            lines = [l for l in content.split("\n") if l.strip()]
            if not lines:
                continue
            area = area_of(lines[0].split()[0])
            for line in lines[1:]:
                index, _, title = line.strip().partition(" ")
                if index.isdigit() and title.strip():
                    out.names[(area, int(index))] = title.strip()
        elif name == "CustomDump":
            lines = [l for l in content.split("\n") if l.strip()]
            if not lines:
                continue
            area = area_of(lines[0].split()[0])
            for line in lines[1:]:
                numbers = _ints(line)
                if len(numbers) < 2:
                    continue
                count = numbers[1]
                out.custom.append(
                    CustomEntry(area, numbers[0], tuple(numbers[2:2 + count]))
                )
        elif name == "CurrentNoteDump":
            numbers = _ints(content)
            out.held_notes.extend(
                NoteSlot(*numbers[at:at + 3]) for at in range(0, len(numbers) - 2, 3)
            )
        elif name == "KnobMapDump":
            out.knobs.extend(
                KnobMapping(knob=row[3], area=row[0], module=row[1], parameter=row[2])
                for row in _mapping_rows(content, 4)
            )
        elif name == "CtrlMapDump":
            out.controls.extend(
                CtrlMapping(control=row[3], area=row[0], module=row[1], parameter=row[2])
                for row in _mapping_rows(content, 4)
            )
        elif name == "MorphMapDump":
            numbers = _ints(content)
            if len(numbers) >= 4:
                out.morph_values = tuple(numbers[:4])
            for at in range(4, len(numbers) - 4, 5):
                area, module, parameter, morph, depth = numbers[at:at + 5]
                out.morphs.append(
                    MorphMapping(morph=morph, area=area, module=module,
                                 parameter=parameter, depth=depth)
                )
        elif name == "KeyboardAssignment":
            numbers = _ints(content)
            if len(numbers) >= 4:
                out.morph_keyboard = tuple(numbers[:4])
        elif name in _NOTES_SECTIONS and out.notes is None:
            out.notes = content


_MODULE_N_RE = re.compile(r"^Module (\d+)$")

#: `M0=`, `M17=` and so on: the module an assignment points at. The digits
#: are the assignment's place - the knob number in `[Knobs]`, the
#: controller number in `[Controllers]`, the slot in `[Morphs]`.
_ASSIGNMENT_KEY_RE = re.compile(r"^M(\d+)$")

#: A `[Voices]` line is `0=1916475`: the key is the note's place, the
#: value three bytes packed low to high.
_VOICE_KEY_RE = re.compile(r"^(\d+)$")

#: The morph module. v2.10 keeps the four morph values and the keyboard
#: assignment inside it rather than in a section, and v3.0 has no such
#: module at all - `serialize._in_area` drops it again on the way out,
#: because the catalog does not describe it.
_MORPH_TYPE = 6

#: Where an assignment onto the morph module lands once it is on the wire:
#: **AUFTRAG 149.4 rule `R1`**, read off Clavia's own editor at 13 entries
#: over 5 pairs. The 2 is the file's own area number, the one `_read_v3`
#: stores unconverted for these three sections - not `extract.AREA_COMMON`,
#: which is 0. The two numberings meet nowhere else.
_MORPH_AREA = 2
_MORPH_MODULE = 1

#: v2.10 names no area, and `extract._extract_v2` reads every module as
#: poly. Repeated rather than imported: `extract` imports this module.
#: Only reached by an assignment onto a module the file does not carry.
_UNSTATED_AREA = 1

#: **Rule `R2`**: these two controllers on the morph module are not
#: controller assignments at all - they are the keyboard assignment, and
#: the controller number says which of its two values to write. All 2 952
#: occurrences in the archive point at the morph module, none elsewhere
#: (AUFTRAG 149.4).
_KEYBOARD_CONTROLLERS = {126: 2, 127: 1}

#: **Rule `R3`**: controller 32 has no place on the wire. 83 entries in
#: the archive, all of them on ordinary modules.
_DROPPED_CONTROLLER = 32

#: **Rule `R5`**: Clavia writes one silent middle C in front of the
#: `[Voices]` triples. The same note `serialize._note_dump` already writes
#: twice for a patch that held none.
_LEADING_NOTE = NoteSlot(64, 0, 0)


def _v2_number(kv: dict[str, str], key: str) -> int | None:
    """One `Key=Value` as a number, `None` if it is not one.

    Word flags for the same reason `_ints` reads them: the two files of
    Auftrag 20 spell their flags out in every section, not only in the
    dumps.
    """
    raw = kv.get(key)
    if raw is None:
        return None
    if raw in WORD_FLAGS:
        return WORD_FLAGS[raw]
    return int(raw) if raw.lstrip("-").isdigit() else None


def _assignments(content: str) -> list[tuple[int, dict[str, str]]]:
    """`[(place, keyvalues), ...]` in file order, one per `M<n>=` key."""
    kv = parse_v2_keyvalues(content)
    found = []
    for key in kv:
        match = _ASSIGNMENT_KEY_RE.match(key)
        if match:
            found.append((int(match.group(1)), kv))
    return found


def _read_v2(result, out: PatchSections, modules=()) -> None:
    """v2.10, which names its sections differently.

    **`[Morphs]`, `[Knobs]`, `[Controllers]` and `[Voices]` are read here
    since Aufgabe 245** - the d3 repair, decided in AUFTRAG 142.11 as Weg
    B and built as Weg (a2) (`148.2`, `152.3`). Until then they were
    deliberately skipped because NME skips them too, which meant a v2.10
    patch lost its knob, controller and morph assignments on the way to
    the synth. Clavia's own editor does not lose them, and AUFTRAG 149
    measured what it writes instead: 499 positions over 20 pairs, all of
    them explained by the five rules below.

    **The rules live here and not in the four section writers** - `148.2`,
    Weg (a): `PatchSections` then means the same thing for both formats,
    device addresses and notes with their leading triple, and a rule that
    turns out wrong is corrected in one function rather than four.

    | | what it does | wire evidence |
    |---|---|---|
    | `R1` | an assignment onto the type-6 module becomes `area 2, module 1` | 13 entries, 5 pairs |
    | `R2` | controllers 126/127 on it are the keyboard assignment, not controllers | 6 entries, 4 pairs |
    | `R3` | controller 32 falls away | 3 entries, 3 pairs |
    | `R4` | the four morph values are `P0..P3` of that module | 8 positions, 4 pairs |
    | `R5` | `(64, 0, 0)` goes in front of the `[Voices]` triples | 20 pairs |

    **The order of the two steps on `ControlMap` is fixed, not free**
    (AUFTRAG 152.2, measured at `11_B3`): `R1` first, then the sort.
    Sorting first puts controller 31 in a different place, because `R1`
    rewrites its address afterwards.

    **Why the sort is here and not in `serialize._control_map`**: there it
    would sort both formats' sides and make the byte comparison against
    Clavia blind to the very thing it checks (AUFTRAG 152.1).
    """
    morph_modules = {m.index for m in modules if m.type_id == _MORPH_TYPE}
    areas = {m.index: m.area for m in modules}

    def ziel(index: int) -> tuple[int, int]:
        """(area, module) of an assignment - rule `R1`."""
        if index in morph_modules:
            return _MORPH_AREA, _MORPH_MODULE
        return areas.get(index, _UNSTATED_AREA), index

    keyboard = list(out.morph_keyboard)
    for name, content in result.sections:
        if name == "Header":
            values = parse_v2_keyvalues(content)
            out.header = _header_from_keyvalues(values)
            out.patch_name = values.get("Name") or None
        elif name == "Knobs":
            for knob, kv in _assignments(content):
                modul = _v2_number(kv, f"M{knob}")
                parameter = _v2_number(kv, f"P{knob}")
                if modul is None or parameter is None:
                    continue
                area, modul = ziel(modul)
                out.knobs.append(KnobMapping(knob=knob, area=area,
                                             module=modul, parameter=parameter))
        elif name == "Controllers":
            for control, kv in _assignments(content):
                modul = _v2_number(kv, f"M{control}")
                parameter = _v2_number(kv, f"P{control}")
                if modul is None or parameter is None:
                    continue
                if control == _DROPPED_CONTROLLER:          # R3
                    continue
                if control in _KEYBOARD_CONTROLLERS and modul in morph_modules:
                    if 0 <= parameter < len(keyboard):      # R2
                        keyboard[parameter] = _KEYBOARD_CONTROLLERS[control]
                    continue
                area, modul = ziel(modul)                   # R1
                out.controls.append(CtrlMapping(control=control, area=area,
                                                module=modul, parameter=parameter))
        elif name == "Morphs":
            for slot, kv in _assignments(content):
                modul = _v2_number(kv, f"M{slot}")
                parameter = _v2_number(kv, f"P{slot}")
                morph = _v2_number(kv, f"G{slot}")
                depth = _v2_number(kv, f"D{slot}")
                if None in (modul, parameter, morph, depth):
                    continue
                area, modul = ziel(modul)
                out.morphs.append(MorphMapping(morph=morph, area=area, module=modul,
                                               parameter=parameter, depth=depth))
        elif name == "Voices":
            kv = parse_v2_keyvalues(content)
            for key in kv:
                if not _VOICE_KEY_RE.match(key):
                    continue
                packed = _v2_number(kv, key)
                if packed is None or packed < 0:
                    continue
                out.held_notes.append(NoteSlot(packed & 0xFF, (packed >> 8) & 0xFF,
                                               (packed >> 16) & 0xFF))
        elif name in _NOTES_SECTIONS and out.notes is None:
            out.notes = content

    out.morph_keyboard = tuple(keyboard)

    # **After `R1`, never before it** - AUFTRAG 152.2. Clavia sorts its
    # controllers by the address they end up at, so a controller the rule
    # moved onto `(2, 1)` sorts by that and not by where the file put it.
    # Measured at `11_B3`: the two orders differ, and by one controller.
    out.controls.sort(key=lambda c: (c.area, c.module, c.parameter))

    # `R4`. The values are taken unconverted, which is not luck: the
    # catalog does not describe type 6, and `legacy_values.convert`
    # returns a module of unknown type unchanged (AUFTRAG 148.1).
    for module in modules:
        if module.type_id == _MORPH_TYPE:
            werte = tuple(module.parameters[:4])
            out.morph_values = werte + (0,) * (len(out.morph_values) - len(werte))
            break

    # `R5`. Only where the file held a note at all: with no triples the
    # list stays empty, and `serialize._note_dump` writes the two silent
    # notes it always wrote - the same bytes a single leading note would
    # produce, since one note is below its two-note floor.
    if out.held_notes:
        out.held_notes.insert(0, _LEADING_NOTE)
