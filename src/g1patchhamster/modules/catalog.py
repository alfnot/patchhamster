"""Module type catalog: numeric module ID -> name/category.

Auftrag Abschnitt 5 Punkt 2 requires a clean module-ID table instead of
substring matching. Source: data/modules.xml, taken from
~/Animatek-NME/data/modules.xml - but that is where we *found*
it, not where it comes from. Its own header says "This file is part of
Nomad": Copyright 2006 Christian Schneider, NMedit Project, GPL version 2
or later, module descriptions based on Jan Punter's reverse-engineering
work. The chain is Nomad -> NME -> here, and NME is a fellow user of the
file rather than its author.

(nmedit/'s copy, named in Animatek-NME's CLAUDE.md, does not exist locally
- verified - so NME's own copy was the only one available.)

**Licensing.** PatchHamster is GPL-3.0-only (decision E1 of the
Auftraggeber of 2026-09-21, `license` in pyproject.toml). This file is
under the GPL version 2 "or (at your option) any later version", so it
can be passed on as part of a GPL-3.0-only program; its copyright header
stays as it came, which is what the licence requires. It is one of two
files from a foreign source that ship in the package - `data/mods-modules.xml`
is the other, see below. Both may be in the tree because the program
needs them to run, their origin stands here and in a test, and every
difference from the source is named and guarded by a test (Auftrag
Abschnitt 240.6, the exception to rule 2 of "Zwei Regeln fuer fremde
Dateien"). **Since Aufgabe 512 one value in it differs** - MasterOsc's
`kbt` has the maximum 127, not 1 (AUFTRAG 190.3, 190.6 Weg (1);
Entscheid des Auftraggebers vom 2026-10-21) - and the file says so in a
notice under that header, as GPL-2 section 2a and GPL-3 section 5a ask;
`tests/test_katalog_masterosc_kbt.py` holds it to exactly that.

**Second borrowing from the same source, noted 2026-08-09 for
Arbeitspaket 10:** modules.xml names value formatters
(`fmtChannelSelectOut1/2`) without defining them, so what a stored output
value *means* is not in this file. Those two label tables - {"1/2","3/4",
"CVA"} and {"1","2","3","4","L","R"} - were transcribed from Animatek NME's
`source/format/ValueFormatters.cpp`, which is GPLv3, into
`modules/audio_out.py`. Ten strings describing what the hardware's own
front panel shows, not code carried across; the same footing as the
protocol facts this project already relies on. Recorded here so the licence
survey has both borrowings in one place rather than one of them in a file
nobody rereads.

**Third use of the same file, added for Auftrag 20 (Abschnitt 36):** the
per-module `<parameter class="parameter">` list and the `<def-signal>`
table. The first says how many knobs a module type has, in which order,
with which range and default - which is exactly what a `[ParameterDump]`
line is a list of values for, and what a later SysEx upload has to
bit-pack. The second gives the cable colour field its meaning. Both are
read straight out of the file; nothing is transcribed by hand here.

**Why a static file instead of the live list_module_types/describe_module_type
API named in Auftrag Abschnitt 12.2 as the intended source:** Arbeitspaket 3
is part of the offline indexing/classification pipeline, and Auftrag
Abschnitt 8 requires that this pipeline work without the G1 or NME running
("Indexieren, Klassifizieren, Suchen und Stöbern dürfen keine Hardware
voraussetzen"). Sourcing the catalog from NME's socket would make indexing
50681 files depend on NME being open with the bridge enabled every single
run - exactly the hardware dependency Abschnitt 8 rules out for this part
of the app. A static file also indexes the whole archive reproducibly
against one fixed catalog snapshot, not whatever a live NME instance
happens to report at that moment. The live API remains a reasonable way to
later cross-check or extend this table (e.g. it might resolve the
type=6/"Morph" gap noted in Arbeitspaket 3's report) once Arbeitspaket 6
(NME-Socket-Client) exists - not attempted here, and not needed for this
Arbeitspaket to work standalone.

**A second file since Aufgabe 591: the G1-Mods layer** (Weg F of Bericht
590; decision F-1 of the Auftraggeber of 2026-10-30, Weg (i)).
`data/mods-modules.xml` is Animatek NME's `data/mods-modules.xml` at its tag
v0.25.0 (commit 4633b16dbc101e3daeb19d93f019a07c0fc8ff47), byte for byte
(sha256 a3e0ce75…f874, 34 525 bytes). NME did not write it either: its own
head says it is written by G1-Mods' `tools/make_nme_data.py` from G1-Mods'
`modules/` folders - github.com/animatek/G1-Mods, commit
1fe69f6b4d1c62a6935f47aaba8f290a2bc674e9, which rebuilds it byte for byte
(Bericht 590, A1) - and that it is "GPL-3.0-only". Its origin stands here
and in `tests/test_g1mods_formatgrenze.py`, not in the file, so that the
file stays the one taken over.

Fourteen module types a modified G1 operating system adds, none of them a
number this catalog describes. Read by `load_mods_layer`, and asked by
two places only - the v3.0 reader (`extract._extract_v3`, the field
`ModuleInstance.mods`) and `classes.class_of` for a v3.0 patch. **Never
mixed into `lookup`**: in a v2.10 file type 6 is Clavia's morph module,
in the layer it is "Random", and mixed in, 9 of the 15 v2.10 reference
files with a morph module would be sent with a Random module (Bericht
590, BF-3). Nothing is sent from the layer: a module only it describes
keeps `catalog` None and is refused as before.

The file has no namespace and no `<def-signal>` table: its connectors
name their signal by word, which this catalog's table turns into a key.
It has no version number either, and G1-Mods rebuilt type 123 under the
same number from 5 to 12 parameters in one day (Bericht 590, BF-4, BF-5).
Whoever replaces it changes classes, vectors and Merkmale of the patches
that carry its modules, so the test that holds its sha256 names
`similarity.VECTOR_FORMAT` too (F-7): a new file with an old number is a
red test, a new number reads the index anew at the next start.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources

_NS = "{http://nmedit.sf.net/ns/ModuleDescriptions}"


@dataclass(frozen=True)
class ParameterSpec:
    """One knob of a module type, as data/modules.xml describes it.

    Only the `class="parameter"` entries are collected. A module
    description also carries `class="morph"` and `class="custom"` rows -
    those are the morph assignments and the editor's own display options,
    they have their own index sequence, and no `[ParameterDump]` value
    belongs to them.

    The three defaults (minimum 0, maximum 127, default 0) are the ones
    the file itself leaves implicit; they are the same values NME's own
    reader fills in (`ModuleDescriptions.cpp`), not a guess made here.
    `maximum` is the one that will matter beyond display: the SysEx
    encoding derives a parameter's bit width from it.
    """

    index: int
    name: str
    default: int = 0
    minimum: int = 0
    maximum: int = 127
    formatter: str | None = None
    role: str | None = None


@dataclass(frozen=True)
class ConnectorSpec:
    """One socket of a module type.

    `signal` is the `<def-signal>` key - 0 audio, 1 control, 2 logic, 3
    master-slave. It is also what an upload writes as a cable's colour:
    NME takes the signal type of the connector the cable leaves from
    rather than the colour the .pch happened to store, so a serialiser
    that wants to match it has to ask the catalog too.
    """

    index: int
    name: str
    is_output: bool
    signal: int


@dataclass(frozen=True)
class ModuleType:
    index: int
    name: str
    fullname: str
    category: str
    #: The module's knobs, in the order a `[ParameterDump]` line lists
    #: their values. Empty for the module types that have none - Keyboard
    #: and the four area in/out modules among them, which is why a patch
    #: has fewer ParameterDump lines than modules.
    parameters: tuple[ParameterSpec, ...] = ()
    #: `class="custom"` rows - the editor's own display settings, which
    #: the synth stores all the same. Their defaults are what an upload
    #: writes for a patch whose file carries no CustomDump.
    custom: tuple[ParameterSpec, ...] = ()
    #: Every socket, inputs and outputs together, in document order.
    connectors: tuple[ConnectorSpec, ...] = ()
    #: How many grid rows the module occupies on screen. Only an upload
    #: of a v2.10 patch needs it - see `sysex.serialize._legacy_rows`.
    height: int = 1

    @property
    def default_title(self) -> str:
        """What a module is called when its file never named it.

        `fullname`, which the 16-character string field then cuts down -
        "Master Oscillator" arrives as "Master Oscillato". Read out of
        NME's `Module::createFromDescriptor`, not inferred from the shape
        of the reference bytes.
        """
        return self.fullname


# Modules that receive keyboard/note-gate input, by catalog index - used to
# derive the "runs standalone" property (Auftrag Abschnitt 2). Identified
# by name in data/modules.xml: Keyboard(1), KeyboardPatch(63),
# NoteDetect(67), KeybSplit(100), PolyAreaIn(127). Best-effort from module
# names, not an exhaustive protocol-level definition - flagged as such
# wherever it is used.
NOTE_TRIGGER_MODULE_INDICES = frozenset({1, 63, 67, 100, 127})
AUDIO_IN_MODULE_INDEX = 2
OSCILLATOR_CATEGORY = "Oscillator"


def _int(element: ET.Element, name: str, fallback: int) -> int:
    raw = element.get(name)
    if raw is None or not raw.lstrip("-").isdigit():
        return fallback
    return int(raw)


def _parameters(module: ET.Element, wanted: str = "parameter",
                ns: str = _NS) -> tuple[ParameterSpec, ...]:
    """The module's `class="parameter"` rows, in their stated index order.

    Sorted rather than trusted to be in document order: the order is what
    maps a ParameterDump value onto a knob, so it is worth taking from the
    attribute that states it. (Measured: the file lists them in order
    everywhere, so this sort changes nothing today - it just means a later
    edit of the file cannot silently shift every value by one.)
    """
    specs = [
        ParameterSpec(
            index=_int(p, "index", 0),
            name=p.get("name") or "",
            default=_int(p, "defaultValue", 0),
            minimum=_int(p, "minValue", 0),
            maximum=_int(p, "maxValue", 127),
            formatter=p.get("formatter"),
            role=p.get("role"),
        )
        for p in module.iter(f"{ns}parameter")
        if p.get("class") == wanted
    ]
    return tuple(sorted(specs, key=lambda spec: spec.index))


def _connectors(module: ET.Element, signals: dict[str, int],
                ns: str = _NS) -> tuple[ConnectorSpec, ...]:
    return tuple(
        ConnectorSpec(
            index=_int(c, "index", 0),
            name=c.get("name") or "",
            is_output=c.get("type") == "output",
            signal=signals.get(c.get("signal") or "", 6),
        )
        for c in module.iter(f"{ns}connector")
    )


def _module_types(root: ET.Element, ns: str) -> dict[int, ModuleType]:
    """Every `<module>` of a description file, by its index. `ns` is the
    file's namespace - Clavia's catalog has one, the G1-Mods layer none."""
    by_name = {name: key for key, name in signal_types().items()}
    found: dict[int, ModuleType] = {}
    for m in root.iter(f"{ns}module"):
        index = m.get("index")
        if index is None:
            continue
        found[int(index)] = ModuleType(
            index=int(index),
            name=m.get("name") or "",
            fullname=m.get("fullname") or "",
            category=m.get("category") or "",
            parameters=_parameters(m, ns=ns),
            custom=_parameters(m, "custom", ns),
            connectors=_connectors(m, by_name, ns),
            height=next((_int(a, "value", 1) for a in m.iter(f"{ns}attribute")
                         if a.get("name") == "height"), 1),
        )
    return found


@lru_cache(maxsize=1)
def load_catalog() -> dict[int, ModuleType]:
    xml_path = resources.files("g1patchhamster.data") / "modules.xml"
    root = ET.fromstring(xml_path.read_text(encoding="utf-8"))
    return _module_types(root, _NS)


def lookup(type_id: int) -> ModuleType | None:
    return load_catalog().get(type_id)


#: The G1-Mods layer, next to modules.xml (see the module docstring).
MODS_LAYER_FILE = "mods-modules.xml"


@lru_cache(maxsize=1)
def load_mods_layer() -> dict[int, ModuleType]:
    """The module types of the G1-Mods layer (Aufgabe 591), by number.

    Read as `load_catalog` reads Clavia's file, without the namespace the
    layer does not have, and with Clavia's `<def-signal>` keys for the
    words its connectors use. Its categories carry " (mods)" - "LFO
    (mods)" - and are left as written; `classes.class_of` reads them.
    """
    xml_path = resources.files("g1patchhamster.data") / MODS_LAYER_FILE
    return _module_types(ET.fromstring(xml_path.read_bytes()), "")


def lookup_mods(type_id: int) -> ModuleType | None:
    """The G1-Mods layer's description of `type_id`, or None.

    **Not a second `lookup`.** Only for a module of a v3.0 file that
    Clavia's catalog does not describe - the callers ask the format
    first (see the module docstring).
    """
    return load_mods_layer().get(type_id)


#: The firmware the OS of G1-Mods answers with in its `IAm`, **the one
#: place this program tells that OS from Clavia's** (Aufgabe 592, decision
#: of the Auftraggeber of 2026-10-30/31; here since Aufgabe 747, F-3 (a),
#: so that `hardware/nme.py` reads it without Qt - up to 746 it stood in
#: `ui/connect_button.py`, which imports it from here). Clavia never
#: released a 3.09: G1-Mods' builder writes it in place of Clavia's 3.03 so
#: that an editor can tell the two apart - NME v0.25.0 to v0.27.0,
#: `source/midi/ConnectionManager.h`, `kModsVersionHigh = 3,
#: kModsVersionLow = 9` (Bericht 589, B2; HALT-Meldung 747). Measured at the
#: G1-Emu with the G1-Mods OS on 2026-10-31: `F0 33 00 06 01 03 09 3F 7F 7F
#: 01 F7`, read as "3.09" (Bericht 592, A). **Two readers:** the display
#: (`connect_button.face_for`) and, since Aufgabe 747 (S7), the way through
#: NME, which sends a patch with G1-Mods modules only to a G1 whose
#: `synthOsVersion` is this (`hardware/nme.py`, `ModsNotOnSynth`). The way
#: through the server still refuses every such patch (Stufe 2 not built).
MODS_FIRMWARE = "3.09"


@lru_cache(maxsize=1)
def signal_types() -> dict[int, str]:
    """Signal key -> name, from the catalog's own `<def-signal>` table.

    This is what a cable's first field holds. The Nord Modular editor
    draws each signal type in its own colour and lets the user hide them
    by colour, which is why the field reads as "colour" - but the number
    is the signal type, and the file states the mapping rather than
    leaving it to be guessed: 0 audio, 1 control, 2 logic, 3 master-slave,
    4/5 user, 6 none. Measured over 3000 patches, cables carrying an audio
    connector are overwhelmingly 0, control 1, logic 2, master-slave 3.
    """
    xml_path = resources.files("g1patchhamster.data") / "modules.xml"
    root = ET.fromstring(xml_path.read_text(encoding="utf-8"))
    found: dict[int, str] = {}
    for signal in root.iter(f"{_NS}signal"):
        key = signal.get("key")
        if key is not None and key.lstrip("-").isdigit():
            found[int(key)] = signal.get("type") or ""
    return found
