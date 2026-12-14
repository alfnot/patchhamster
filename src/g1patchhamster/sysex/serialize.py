"""Turning a read patch back into the sixteen sections the G1 expects.

Aufgabe 37 (Schritt A3).

**What a section serialiser does, and why it is not simply the reader run
backwards.** The reader's job is to survive whatever a file contains:
fifty thousand patches written by a dozen editors over twenty years, some
with no line breaks, some with words where numbers belong, one truncated
mid-record. It answers "what does this file say", and its virtue is that
it never gives up.

The writer's job is the opposite virtue. Everything it produces will be
sent to a synthesizer that has no way to say "that field looked odd" - a
wrong bit width does not produce an error, it produces a patch that
loads and sounds wrong, or a transfer that stops with a checksum
complaint pointing at the wrong place. So the writer must be strict where
the reader is forgiving, and refuse rather than improvise.

That is why the two are separate modules and separate steps. A single
"convert" routine would have had to be lenient and strict at once, and
would have ended up being lenient - the file in front of you is always
concrete, the synth reading it later is always hypothetical.

Two more asymmetries that make the pair unequal on purpose:

* **The file has less than the upload needs.** A v2.10 patch has no
  CustomDump at all, and no patch has a `pedalMode`. The writer fills
  those from the catalog and from documented constants; the reader would
  be lying if it did the same.
* **The file has more than the upload carries.** Free-text notes, the
  second direction flag on every cable, the colour actually stored.
  Dropped here, kept there.

Nothing in this module sends anything. Packetisation and the SysEx
envelope are step A5.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from g1patchhamster.modules.catalog import lookup
from g1patchhamster.modules.extract import AREA_COMMON, AREA_POLY, ModuleInstance, PatchModules
from g1patchhamster.sysex.bitstream import BitWriter, bit_width

#: Section type bytes, in the order `serializeForUpload` emits them. The
#: order is the order the upload stream carries, so it is not sortable.
SECTION_ORDER = (
    ("PatchName", 55), ("Header", 33),
    ("ModuleDump_poly", 74), ("ModuleDump_common", 74),
    ("NoteDump", 105),
    ("CableDump_poly", 82), ("CableDump_common", 82),
    ("ParameterDump_poly", 77), ("ParameterDump_common", 77),
    ("MorphMap", 101), ("KnobMap", 98), ("ControlMap", 96),
    ("CustomDump_poly", 91), ("CustomDump_common", 91),
    ("NameDump_poly", 90), ("NameDump_common", 90),
)

#: A name field is sixteen characters, and the null terminator is written
#: **only if the name is shorter than that** - a sixteen-character name
#: occupies exactly sixteen bytes with no terminator at all. Read out of
#: NME's `writeString16`, and it is the reason a default title arrives cut
#: to "Master Oscillato" rather than "Master Oscillator".
NAME_FIELD = 16

#: Header fields the upload writes as constants rather than from the file.
#: NME's serialiser notes their provenance: "Java always sends" - the
#: reference implementation of the protocol, which is where this project's
#: format knowledge ultimately comes from too.
#:
#: `PEDAL_MODE` is the one Aufgabe 35 flagged as unanswerable from a .pch:
#: the upload header has the field and the file's 23 numbers have no
#: position for it. It is not guessed here - NME writes a literal 1, and
#: says why.
PEDAL_MODE = 1

#: What a header carries when the file has no separator position - the
#: split between the two areas on screen. v2.10 has no such field at all,
#: and NME's Header struct is initialised to this, so that is what a
#: legacy upload sends. Read out of `Patch.h`, not inferred.
DEFAULT_SEPARATOR = 4000
_UNKNOWN2 = 0
_UNKNOWN3 = 0xF
_UNKNOWN4 = 0

#: The highest cable colour the format defines - `catalog.signal_types()`
#: names 0 through 6. The field is three bits and would hold a 7, but the
#: field's size is not the test: that lesson cost a silent divergence at
#: `FilterF.slope` in Aufgabe 37, where a value fitted its two bits and
#: still named a setting the module does not have.
MAX_COLOUR = 6

#: MasterOsc's `kbt` is described as a switch and written with seven bits
#: - the exception Aufgabe 34 confirmed against the reference data, where
#: leaving it out broke three of fourteen patches. It applies to writing
#: for the same reason it applies to reading. Since Aufgabe 512 the
#: catalog says 127 (AUFTRAG 190.6, Weg (1)) and `bit_width` gives the
#: same seven bits; the exception stays, so the width does not hang on
#: the one corrected line alone.
_WIDE_PARAMETER = (97, 2)


class UnknownModule(Exception):
    """A module whose type the catalog cannot describe.

    Not an error to be handled by the serialiser: what to do about it is
    the user's decision, because the honest options are "upload without
    this module" and "do not upload". See `plan_upload`.
    """

    def __init__(self, modules: list[ModuleInstance]) -> None:
        self.modules = modules
        super().__init__(f"{len(modules)} module(s) not in the catalog")


class ValueOutOfRange(Exception):
    """A stored value that does not fit the field it must be written in.

    Refused rather than clamped or wrapped. NME clamps; this does not,
    and the difference is deliberate - see Aufgabe 34's report. Three
    values in the fourteen reference patches were affected then, all in
    v2.10 files, all of them a `waveform` or `slope` selector one step
    above what the catalog says the module offers.

    Since Aufgabe 512 the preview server names it in its answer
    (`failure` "value_out_of_range"), and the window calls such a patch
    "beschädigt" (B4). Counted over today's index before 512: 61 rows,
    50 of them `MasterOsc.kbt`, which the corrected catalog line now
    lets through (Bericht 511, C1; Bericht 512, H-2).
    """


def _fits(value: int, width: int, where: str) -> int:
    if value < 0 or value >> width:
        raise ValueOutOfRange(f"{where}: {value} does not fit in {width} bits")
    return value


@dataclass(frozen=True)
class Conversion:
    """A value this project changed on its way to the wire, recorded.

    Not an error and not a question - the change has already been made by
    the time one of these exists. It is here so that the upload does not
    happen silently, which is the one thing AUFTRAG 148.3 forbids: *"Die
    Umwandlung wird GEMELDET, nicht still vollzogen."*

    **It carries no patch name.** `_header` takes a patch and knows
    nothing about what it is called (AUFTRAG 160.2); the name lives on
    `UploadPlan.name`, which is where a caller pairs the two up.

    `found` is `None` where the file carried no readable value at all.
    """

    #: The field as the upload names it, spelled as `_fits` would.
    field: str
    #: What the file said, or `None` where it said nothing.
    found: int | None
    #: What went out instead.
    used: int
    #: Which of the three cases this was - one of the `WAS_*` constants
    #: below. **`found` alone cannot say it**: a file that has a header
    #: without the key and a file that has no readable header at all
    #: both arrive here as `None`, and 13 archive files are of the
    #: second kind against 41 of the first (Aufgabe 290, measured).
    #: Only the writer knows which, so it says so here rather than
    #: leaving a reader to guess from the patch a second time.
    was: str


#: `found` carries a number the field has no room for.
WAS_IMPLAUSIBLE = "implausible"
#: The file has a header, and it does not name the key.
WAS_NO_KEY = "no-key"
#: The file has no readable header at all - a different statement, and
#: AUFTRAG 148.3 does not rule on it (162.8 Punkt 3). Carried apart so
#: that a caller can say so instead of claiming a key was missing.
WAS_NO_HEADER = "no-header"


#: What an unusable `octaveShift` becomes. Clavia's editor writes this
#: for every implausible value **and** for the missing key - measured for
#: 1, 2, 3, 58, 110, 111, 123 and for absence (AUFTRAG 139.6), and
#: re-measured over all 29 reference pairs in Aufgabe 256.
OCTAVE_SHIFT_DEFAULT = 2

#: How wide the field is on the wire. A value outside `0 .. 7` is the
#: "implausible" of AUFTRAG 148.3 - and that is all this project can say,
#: because the material only ever showed 1, 2 and 3 coming back unchanged.
OCTAVE_SHIFT_BITS = 3


def _octave_shift(header, conversions: list[Conversion] | None) -> int:
    """Clavia's answer for `octaveShift`, and a note when it was needed.

    **Deliberately not `_fits`.** Refusing here is what cost three of the
    twenty Clavia reference pairs and 163 archive patches their upload
    (AUFTRAG 143.4, 160.4), and the refusal was never decided - Abschnitt
    42 ruled on values above a *catalog maximum*, which is a different
    site and a different question (AUFTRAG 137.3, 148.3). The decision
    that applies here is 148.3: follow Clavia.

    **The other forty-nine `_fits` sites keep refusing**, including the
    catalog-maximum check in `_parameter_dump`. Widening the exception
    class instead of this one site would have decided AUFTRAG 137.8
    Punkt 5 without anybody asking it (160.5 W4).
    """
    found = header.octave_shift if header is not None else None
    if found is not None and 0 <= found < (1 << OCTAVE_SHIFT_BITS):
        return found
    if conversions is not None:
        if header is None:
            was = WAS_NO_HEADER
        elif found is None:
            was = WAS_NO_KEY
        else:
            was = WAS_IMPLAUSIBLE
        conversions.append(
            Conversion("octaveShift", found, OCTAVE_SHIFT_DEFAULT, was))
    return OCTAVE_SHIFT_DEFAULT


def _parameter_width(type_id: int, spec) -> int:
    if (type_id, spec.index) == _WIDE_PARAMETER:
        return 7
    return bit_width(spec.maximum)


def _write_name(writer: BitWriter, name: str) -> None:
    """Sixteen characters, then a terminator only if there is room."""
    text = name[:NAME_FIELD]
    for char in text:
        writer.write(ord(char) if ord(char) < 256 else ord("?"), 8)
    if len(text) < NAME_FIELD:
        writer.write(0, 8)


def _title(module: ModuleInstance) -> str:
    """The module's name, or the catalog's long name for its type.

    The fallback is NME's: `Module::createFromDescriptor` seeds every
    module's title from `fullname`, and only a NameDump entry replaces it.
    """
    if module.instance_name:
        return module.instance_name
    return module.catalog.default_title if module.catalog else ""


def _in_area(patch: PatchModules, area: int) -> list[ModuleInstance]:
    """The modules of one half that can be uploaded at all.

    Modules whose type the catalog cannot describe are left out here, and
    that is not this function quietly deciding: `plan_upload` has already
    made it a question the user answered. NME drops the same modules on
    *read*, so leaving them out is also what keeps the two byte-for-byte
    comparable.
    """
    return [m for m in patch.modules if m.area == area and m.catalog is not None]


# --- the sixteen sections ---------------------------------------------


def _patch_name(patch: PatchModules, name: str) -> bytes:
    writer = BitWriter()
    writer.write(55, 8)
    for _ in range(3):
        writer.write(0, 8)          # padding, as NME writes it
    _write_name(writer, name)
    return writer.to_bytes()


def _header(patch: PatchModules, conversions: list[Conversion] | None = None) -> bytes:
    """The patch's own settings, and the one field that is not refused.

    `conversions` is where `octaveShift` records a substitution it had to
    make. Left out, the substitution still happens - the bytes do not
    depend on whether anybody is listening - and the note is dropped.
    """
    writer = BitWriter()
    writer.write(33, 8)
    header = patch.sections.header
    voices = (header.voices if header else patch.voices) or 1
    writer.write(_fits(header.key_range_min if header else 0, 7, "keyRangeMin"), 7)
    writer.write(_fits(header.key_range_max if header else 127, 7, "keyRangeMax"), 7)
    writer.write(_fits(header.velocity_range_min if header else 0, 7, "velRangeMin"), 7)
    writer.write(_fits(header.velocity_range_max if header else 127, 7, "velRangeMax"), 7)
    writer.write(_fits(header.bend_range if header else 0, 5, "bendRange"), 5)
    writer.write(_fits(header.portamento_time if header else 0, 7, "portamentoTime"), 7)
    writer.write(1 if (header and header.portamento) else 0, 1)
    writer.write(PEDAL_MODE, 1)
    writer.write(_fits(max(0, voices - 1), 5, "voices"), 5)   # 0-based on the wire
    writer.write(_UNKNOWN2, 2)
    # The default only where the format has no such field. A v3.0 patch
    # that really says 0 must keep its 0 - using `or` here cost
    # Keeonaehhpahhh its byte parity for exactly that reason.
    if header is not None and patch.format_family != "2.10":
        separator = header.separator_position
    else:
        separator = DEFAULT_SEPARATOR
    writer.write(_fits(separator, 12, "separatorPosition"), 12)
    writer.write(_octave_shift(header, conversions), OCTAVE_SHIFT_BITS)
    visible = (header.cable_visibility if header else ()) + (True,) * 7
    for shown in visible[:7]:
        writer.write(1 if shown else 0, 1)
    writer.write(_fits(header.retrigger_common if header else 0, 1, "retriggerCommon"), 1)
    writer.write(_fits(header.retrigger_poly if header else 0, 1, "retriggerPoly"), 1)
    writer.write(_UNKNOWN3, 4)
    writer.write(_UNKNOWN4, 3)
    return writer.to_bytes()


def _legacy_rows(modules: list[ModuleInstance]) -> dict[int, int]:
    """Where a v2.10 patch's modules end up on the G1's screen.

    v2.10 stores a column and a row per module but nothing about how tall
    a module is, so two modules in the same column can be written on top
    of one another. NME pushes them apart on load: within each column, in
    (row, index) order, each module starts at or below the first free row,
    and the next free row is one gap beyond its own height.

    Ported rather than invented, and only for v2.10 - a v3.0 file already
    holds usable positions. It is the last thing that kept the legacy
    patches from serialising byte-for-byte like NME's, and it is a
    statement about the screen, not about the sound.
    """
    ordered = sorted(modules, key=lambda m: (m.x or 0, m.y or 0, m.index))
    next_free: dict[int, int] = {}
    rows: dict[int, int] = {}
    for module in ordered:
        column = module.x or 0
        row = max(module.y or 0, next_free.get(column, 0))
        rows[module.index] = row
        next_free[column] = row + (module.catalog.height if module.catalog else 1) + 1
    return rows


def _module_dump(patch: PatchModules, area: int) -> bytes:
    writer = BitWriter()
    writer.write(74, 8)
    writer.write(area, 1)
    modules = _in_area(patch, area)
    rows = _legacy_rows(modules) if patch.format_family == "2.10" else {}
    writer.write(_fits(len(modules), 7, "module count"), 7)
    for module in modules:
        # Type before index here, and index before type in ParameterDump.
        # Not an oversight in either place - the two sections genuinely
        # disagree (Aufgabe 34).
        writer.write(_fits(module.catalog.index, 7, "module type"), 7)
        writer.write(_fits(module.index, 7, "module index"), 7)
        writer.write(_fits(module.x or 0, 7, "xpos"), 7)
        writer.write(_fits(rows.get(module.index, module.y or 0), 7, "ypos"), 7)
    return writer.to_bytes()


def _note_dump(patch: PatchModules) -> bytes:
    writer = BitWriter()
    writer.write(105, 8)
    notes = patch.sections.held_notes

    def write(note) -> None:
        writer.write(_fits(note[0], 7, "note"), 7)
        writer.write(_fits(note[1], 7, "attack"), 7)
        writer.write(_fits(note[2], 7, "release"), 7)

    if len(notes) >= 2:
        write(notes[0])
        writer.write(_fits(len(notes) - 2, 5, "note count"), 5)
        write(notes[1])
        for note in notes[2:]:
            write(note)
    else:
        # Two silent notes at middle C, which is what NME writes for a
        # patch that held none. The section is not optional.
        write((64, 0, 0))
        writer.write(0, 5)
        write((64, 0, 0))
    return writer.to_bytes()


def _cable_dump(patch: PatchModules, area: int) -> bytes:
    writer = BitWriter()
    writer.write(82, 8)
    writer.write(area, 1)
    known = {m.index for m in _in_area(patch, area)}
    cables = [
        c for c in patch.cables
        if c.area == area and c.source_module in known and c.target_module in known
    ]
    writer.write(_fits(len(cables), 15, "cable count"), 15)
    for cable in cables:
        source_is_output = cable.a_is_output or cable.b_is_output
        # **The colour is the file's, not the catalog's** - AUFTRAG.md
        # Abschnitt 47, and a reversal of what this wrote until Aufgabe 41.
        #
        # It used to be derived from the source connector's signal type,
        # because that is what NME does and byte parity with NME was the
        # only verification available. Then the Auftraggeber ran the
        # comparison on Clavia's own editor: it preserves the stored
        # colour, proven by three round-tripped files and by a fourth
        # where a module was moved - the file changed in exactly that one
        # line and the CableDump not at all.
        #
        # What settled it was not the round trip but a picture. In
        # GreyTest08 the cable runs from an OscC output into OscSlvE's
        # *Mst* input: a master-slave coupling, which the file records as
        # 3 (grey). The catalog calls that output "out, audio", so the
        # derivation wrote 0 (red). The derivation can only see where a
        # cable comes *from*, never where it goes - so the stored value
        # is not merely different here, it is the more accurate one.
        #
        # Two further findings pointed the same way. Values 4 and 5
        # ("user1"/"user2") appear on 7898 archive cables and on no
        # catalog connector at all (Aufgabe 40), so deriving could never
        # produce them.
        #
        # And in 6836 of 111158 sampled cables the derived colour would
        # have made a cable visible that its own header had hidden - but
        # **that number is weaker than it reads**, and the correction
        # belongs beside it rather than in a report nobody rereads. Of
        # the 2618 patches measured, 1137 carry the identical flag
        # pattern 1 0 0 0 1 1 1 ("show audio only"). At over a thousand
        # exact repetitions that is an editor's saved default far more
        # than it is a thousand separate decisions, and since deriving
        # mostly lands on 0 (red), those patches produce nearly the whole
        # count on their own.
        #
        # What survives the correction is the mechanical argument, which
        # needs no count at all: the colour and the seven visibility
        # switches come out of the same file and are read together, so
        # recomputing one while copying the other makes the pair
        # disagree - whatever the author meant by it.
        writer.write(_colour_of(cable), 3)
        writer.write(_fits(cable.source_module, 7, "cable source"), 7)
        writer.write(_fits(cable.source_connector, 6, "source connector"), 6)
        writer.write(1 if source_is_output else 0, 1)
        writer.write(_fits(cable.target_module, 7, "cable target"), 7)
        writer.write(_fits(cable.target_connector, 6, "target connector"), 6)
    return writer.to_bytes()


def _colour_of(cable) -> int:
    """The cable's stored colour, refused if the format does not define it.

    Four cables in the whole archive carry 8, 10 or 12 - none of which
    the three-bit field could even hold. They are refused by name rather
    than truncated, for the same reason a parameter above its maximum is
    (A3-Vorentscheidung 1): a colour nobody can name is a defect in the
    file, and silently turning 8 into 0 would hide it.
    """
    if not 0 <= cable.color <= MAX_COLOUR:
        raise ValueOutOfRange(
            f"cable {cable.module_a}/{cable.connector_a} -> "
            f"{cable.module_b}/{cable.connector_b}: colour {cable.color} "
            f"is outside the defined range 0..{MAX_COLOUR}"
        )
    return cable.color


def _parameter_dump(patch: PatchModules, area: int) -> bytes:
    writer = BitWriter()
    writer.write(77, 8)
    writer.write(area, 1)
    modules = [m for m in _in_area(patch, area) if m.catalog and m.catalog.parameters]
    writer.write(_fits(len(modules), 7, "parameter module count"), 7)
    for module in modules:
        writer.write(_fits(module.index, 7, "module index"), 7)
        writer.write(_fits(module.catalog.index, 7, "module type"), 7)
        offset = 0
        for position, spec in enumerate(module.catalog.parameters):
            width = _parameter_width(module.catalog.index, spec)
            if position < len(module.parameters):
                # Roh übernommen. **Seit Aufgabe 58 rechnet der Leser
                # um**, nicht mehr diese Stelle: hier stand
                # `- _out_assign_offset(patch, spec)`, und mit der
                # Umrechnung im Leser wäre das die zweite Verkleinerung
                # desselben Wertes gewesen.
                value = module.parameters[position]
            else:
                # Short of what the type has - a v2.10 module without the
                # mute switch OS 3.0 added and without a `BP0` to fill it
                # from. The catalog's default is what NME puts there too.
                #
                # **Der Zweig deckt seit der `BP0`-Reparatur weniger ab,
                # und das ist Absicht** (AUFTRAG 139.2/139.3, Aufgabe
                # 236). Wo die Datei `BP0` traegt, liefert
                # `extract._v2_bp_tail` den Schwanz, und `position <
                # len(module.parameters)` greift schon oben. Hier landen
                # nur noch Typen **ohne** `BP0` - und fuer die sagt 228s
                # Regel "Clavia schreibt 0", was die gemessenen Vorgaben
                # dieser Stellen auch sind. Die Begruendung "was NME
                # hinschreibt" traegt diesen Zweig also nicht mehr allein;
                # sie war genau die Begruendung, die 140.1 fuer `BP0`
                # verworfen hat.
                #
                # **And since Aufgabe 483 less again:** where one of the
                # thirteen selectors stores a 2.10 0, `legacy_values.convert`
                # appends mute/bypass 1 - Clavia writes 1 there, not 0
                # (Aufgabe 482, 19 of 19). The switch lands here only for
                # any other selector value, and for those Clavia writes 0
                # (46 of 46).
                value = spec.default
            where = f"{module.catalog.name}.{spec.name} (module {module.index})"
            # Against the catalog's maximum, not only against the bit
            # width - they are not the same test, and the difference is
            # exactly where a value slips through. FilterF.slope has
            # maximum 2 and fits in two bits, so a stored 3 passes the
            # width check and is still a value the module does not have.
            # NME clamps it; decision C.1 refuses it.
            if value > spec.maximum:
                raise ValueOutOfRange(
                    f"{where}: {value} is above the catalog maximum {spec.maximum}")
            writer.write(_fits(max(0, value), width, where), width)
            offset += 1
    return writer.to_bytes()


def _morph_map(patch: PatchModules) -> bytes:
    writer = BitWriter()
    writer.write(101, 8)
    sections = patch.sections
    for value in sections.morph_values:
        writer.write(_fits(value, 7, "morph value"), 7)
    for value in sections.morph_keyboard:
        writer.write(_fits(value, 2, "morph keyboard"), 2)
    writer.write(_fits(len(sections.morphs), 5, "morph count"), 5)
    for morph in sections.morphs:
        writer.write(_fits(morph.area, 1, "morph area"), 1)
        writer.write(_fits(morph.module, 7, "morph module"), 7)
        writer.write(_fits(morph.parameter, 7, "morph parameter"), 7)
        writer.write(_fits(morph.morph, 2, "morph index"), 2)
        writer.write(morph.depth & 0xFF, 8)      # signed, written as two's complement
    return writer.to_bytes()


def _knob_map(patch: PatchModules) -> bytes:
    writer = BitWriter()
    writer.write(98, 8)
    assigned = {k.knob: k for k in patch.sections.knobs}
    for knob in range(23):
        mapping = assigned.get(knob)
        if mapping is None:
            writer.write(0, 1)
            continue
        writer.write(1, 1)
        writer.write(_fits(mapping.area, 2, "knob area"), 2)
        writer.write(_fits(mapping.module, 7, "knob module"), 7)
        writer.write(_fits(mapping.parameter, 7, "knob parameter"), 7)
    return writer.to_bytes()


def _control_map(patch: PatchModules) -> bytes:
    writer = BitWriter()
    writer.write(96, 8)
    controls = patch.sections.controls
    writer.write(_fits(len(controls), 7, "control count"), 7)
    for control in controls:
        writer.write(_fits(control.control, 7, "control number"), 7)
        writer.write(_fits(control.area, 2, "control area"), 2)
        writer.write(_fits(control.module, 7, "control module"), 7)
        writer.write(_fits(control.parameter, 7, "control parameter"), 7)
    return writer.to_bytes()


def _custom_dump(patch: PatchModules, area: int) -> bytes:
    """Per-module display settings - and where the catalog fills a gap.

    Only modules whose type *has* custom settings get an entry. Where the
    file carried one of the right length it is used; otherwise the
    catalog's defaults are written. A v2.10 file has no CustomDump at all
    (Aufgabe 35), so for legacy patches this section is built entirely
    from the catalog - which is what NME does, and what the format
    requires: all sixteen sections travel, whether or not the file had
    something to say about them.
    """
    writer = BitWriter()
    writer.write(91, 8)
    writer.write(area, 1)
    stored = {c.module: c.values for c in patch.sections.custom if c.area == area}

    entries: list[tuple[int, tuple[int, ...]]] = []
    for module in _in_area(patch, area):
        if not module.catalog or not module.catalog.custom:
            continue
        defaults = tuple(spec.default for spec in module.catalog.custom)
        values = stored.get(module.index)
        entries.append((module.index, values if values is not None
                        and len(values) == len(defaults) else defaults))

    writer.write(_fits(len(entries), 7, "custom count"), 7)
    for index, values in entries:
        writer.write(_fits(index, 7, "custom module"), 7)
        writer.write(_fits(len(values), 8, "custom value count"), 8)
        for value in values:
            writer.write(_fits(value, 8, f"custom value of module {index}"), 8)
    return writer.to_bytes()


def _name_dump(patch: PatchModules, area: int) -> bytes:
    writer = BitWriter()
    writer.write(90, 8)
    writer.write(area, 1)
    modules = _in_area(patch, area)
    writer.write(_fits(len(modules), 7, "name count"), 7)
    for module in modules:
        writer.write(_fits(module.index, 8, "name index"), 8)
        _write_name(writer, _title(module))
    return writer.to_bytes()


# --- and the whole of it ----------------------------------------------


@dataclass
class UploadPlan:
    """What an upload would consist of, and what it would leave behind.

    Produced before anything is sent, so that the one question a machine
    must not answer for itself - "may I drop this module?" - can be put
    to the person whose patch it is.
    """

    patch: PatchModules
    name: str
    #: Modules whose type the catalog cannot describe. Every one of them
    #: needs the user's word before serialisation can go ahead.
    unknown: list[ModuleInstance] = field(default_factory=list)
    accepted: set[int] = field(default_factory=set)
    #: Substitutions carried out while writing - filled by `sections()`,
    #: empty until it has run.
    #:
    #: **This one does not refuse.** `unknown` above carries a *question*
    #: and `sections()` refuses until it is answered; this carries a
    #: *fact*, and the upload goes ahead either way. The decision is
    #: AUFTRAG 160.1: the channel carries, and what the caller does with
    #: it is the caller's to decide. `build_transfer` hands this plan
    #: back, so both its callers can name the patch - `self.name` is
    #: right here, and `_header` had no way to know it (160.2).
    #:
    #: **Nobody displays it yet.** AUFTRAG 160.7 Punkt 1: the announcer
    #: is not decided, so as far as the user is concerned the conversion
    #: is still silent.
    conversions: list[Conversion] = field(default_factory=list)

    @property
    def needs_confirmation(self) -> bool:
        return any(id(m) not in self.accepted for m in self.unknown)

    def accept(self, module: ModuleInstance) -> None:
        """Record that the user agreed to upload without this module."""
        self.accepted.add(id(module))

    def sections(self) -> list[bytes]:
        if self.needs_confirmation:
            raise UnknownModule([m for m in self.unknown if id(m) not in self.accepted])
        # Emptied first: called twice, the plan describes the second run,
        # not both of them.
        self.conversions.clear()
        return serialize(self.patch, self.name, self.conversions)


def plan_upload(patch: PatchModules, name: str) -> UploadPlan:
    """Look before writing: which modules would silently go missing.

    A module the catalog does not describe cannot be uploaded - it has no
    type number the synth would understand and no parameter layout to
    write. NME drops such modules on read without a word. Type 6 ("Morph")
    is the only one in this archive, 0.38% of all modules.

    Dropping it silently is the one thing this must not do, and deciding
    for the user is the other. So the plan is handed back with the
    question attached, and `sections()` refuses until each one has been
    answered.

    **Who answers it** is the caller's: `g1patchhamster-upload` asks for
    `--drop-unknown`; the preview server answers yes for the morph module
    of a 2.10 patch alone (`extract.is_legacy_morph`, Aufgabe 512) - the
    Auftraggeber's decision, made once for all such patches because
    nothing it carries is lost (Bericht 511, C2), not a guess made here.
    """
    return UploadPlan(
        patch=patch,
        name=name,
        unknown=[m for m in patch.modules if m.catalog is None],
    )


def serialize(patch: PatchModules, name: str,
              conversions: list[Conversion] | None = None) -> list[bytes]:
    """The sixteen sections, in upload order, as plain 8-bit bytes.

    Modules the catalog cannot describe are left out - `plan_upload` is
    where that becomes a question rather than a silence.

    `conversions`, if given, collects the substitutions the writer had to
    make (see `Conversion`). Passed through rather than returned, so that
    the twenty-odd callers who only want bytes keep working unchanged;
    the one caller who wants both is `UploadPlan.sections`.
    """
    return [
        _patch_name(patch, name),
        _header(patch, conversions),
        _module_dump(patch, AREA_POLY),
        _module_dump(patch, AREA_COMMON),
        _note_dump(patch),
        _cable_dump(patch, AREA_POLY),
        _cable_dump(patch, AREA_COMMON),
        _parameter_dump(patch, AREA_POLY),
        _parameter_dump(patch, AREA_COMMON),
        _morph_map(patch),
        _knob_map(patch),
        _control_map(patch),
        _custom_dump(patch, AREA_POLY),
        _custom_dump(patch, AREA_COMMON),
        _name_dump(patch, AREA_POLY),
        _name_dump(patch, AREA_COMMON),
    ]
