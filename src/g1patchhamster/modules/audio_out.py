"""Which audio output a patch sends to.

**One parameter, deliberately - not the parameter extraction from Auftrag
Abschnitt 8/16.1, which stays deferred.** The Nord Modular User Manual v3.0
puts it plainly: "The audio outputs OUT 1-4 route the audio signals from
the four virtual mix buses". A patch chooses its bus in its own output
module, independently of the slot it is loaded into - so a patch saved on
1/2 stays silent when only output 4 is monitored, whatever the preview slot
says. That observation is what this exists to answer.

Reading it is cheap for a reason worth writing down: in v3.0 the module
type stands in the ParameterDump line **itself**, so the area-pairing trap
that cost the cable graph 95% wrong endpoints does not arise here at all -
nothing has to be paired with anything.

Where the two halves come from:

* **Which modules and which parameter index** are derived from
  `data/modules.xml` at load time, via `role="audio,out,assign"`. The
  catalog states it, so it is not repeated here by hand.
* **What the values mean** cannot come from there: the file only names a
  formatter (`fmtChannelSelectOut1/2`) without defining it. The tables
  below are transcribed from Animatek NME's `source/format/
  ValueFormatters.cpp` (GPLv3), which is a statement about the hardware
  rather than code taken across - see catalog.py on the licence footing of
  this project's use of the NME/Nomad material.

**The two formats count their destinations differently, and this file got
that wrong until 2026-08-15 (Auftrag 20).** v3.0 stores the destination
0-based, matching the label tables below; v2.10 stores it 1-based. Read
alike, every v2.10 patch came out one label too far along its list. The
evidence, all of it measurable in the archive:

* Not one of the 6889 v2.10 patches was shown as sending to 1/2, and
  6660 of the 6858 patches shown as 3/4 were v2.10 files. A format cannot
  decide where its patches send.
* Value 0 appears in 97.0% of v3.0's 2Output modules and in 10 of 6965
  v2.10 ones; value 1 in 99.6% of the v2.10 ones. The distributions are
  the same shape, shifted by one.
* For the six-destination module, v2.10 never stores 0 and never 5 - the
  ends of a 0-based range, exactly the two a 1-based one cannot reach.
* NME's own reader says so in as many words, and had it costed: "a
  verbatim copy lands every factory patch on outputs 3/4".

Measured over all 50681 files **after** the correction: 91.8% send to 1/2,
2.2% to 1/2 and L, 1.9% to 1/2 and CVA, 0.5% to 3/4. (Before it, the same
count read 78.6% to 1/2 and 13.5% to 3/4 - and that 13.5% was very nearly
the 13.6% share of v2.10 files in the archive, which is what a
format-shaped error looks like from the outside.) The value is stored in
every single one of the 56418 output modules found - nothing here falls
back on an assumed default - and the parameter offset was confirmed
against the catalog's own value range (3 out-of-range readings
archive-wide, all in files already known to be damaged).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
import xml.etree.ElementTree as ET

from g1patchhamster.parser.scan import ParseResult
from g1patchhamster.parser.sections import parse_v2_keyvalues

_NS = "{http://nmedit.sf.net/ns/ModuleDescriptions}"
_ASSIGN_ROLE = "audio,out,assign"

#: Value -> label, keyed by the formatter named in modules.xml. Transcribed
#: from NME's ValueFormatters.cpp; "CVA" is the CV output A.
_LABELS: dict[str, tuple[str, ...]] = {
    "fmtChannelSelectOut2": ("1/2", "3/4", "CVA"),
    "fmtChannelSelectOut1": ("1", "2", "3", "4", "L", "R"),
}

#: 4Output has no destination parameter at all - it feeds all four.
FIXED_ALL = "1-4"
_ALL_OUTPUTS_MODULE = "4Output"

#: Display order, so the same set of destinations always reads the same way
#: regardless of the order the modules happen to sit in the file.
_ORDER = ("1/2", "3/4", "1", "2", "3", "4", "L", "R", "CVA", FIXED_ALL)

_MODULE_N_RE = re.compile(r"^Module\s+(\d+)$")


@dataclass(frozen=True)
class AudioOutputs:
    """What the patch says about where its sound goes."""

    #: Distinct destinations, in `_ORDER`. Empty when nothing was readable.
    labels: tuple[str, ...] = ()
    #: Output modules found, readable or not. Zero means the patch has none
    #: - which is a fact about the patch, not a parse failure.
    module_count: int = 0
    #: Output modules whose stored value is outside the catalog's range.
    #: Named separately so the panel can say "unknown" rather than silently
    #: dropping an output the patch really has.
    unreadable: int = 0


@dataclass(frozen=True)
class _OutputModule:
    type_id: int
    parameter_index: int | None   # None for 4Output
    labels: tuple[str, ...]


@lru_cache(maxsize=1)
def output_modules() -> dict[int, _OutputModule]:
    """Output-assigning module types, read out of the catalog."""
    xml_path = resources.files("g1patchhamster.data") / "modules.xml"
    root = ET.fromstring(xml_path.read_text(encoding="utf-8"))

    found: dict[int, _OutputModule] = {}
    for module in root.iter(f"{_NS}module"):
        index = module.get("index")
        if index is None:
            continue
        if module.get("name") == _ALL_OUTPUTS_MODULE:
            found[int(index)] = _OutputModule(int(index), None, (FIXED_ALL,))
            continue
        for parameter in module.iter(f"{_NS}parameter"):
            if parameter.get("role") != _ASSIGN_ROLE:
                continue
            labels = _LABELS.get(parameter.get("formatter") or "")
            position = parameter.get("index")
            # Only the modules whose values this module can name. 1-4Switch
            # carries the same role but routes *inside* the patch, not to a
            # physical output, and has no formatter - it is not an answer to
            # "where does this go".
            if labels and position is not None:
                found[int(index)] = _OutputModule(int(index), int(position), labels)
            break
    return found


def audio_outputs(result: ParseResult) -> AudioOutputs:
    if not result.ok:
        return AudioOutputs()
    if result.format_family == "3.0":
        raw = _read_v3(result)
    elif result.format_family == "2.10":
        raw = _read_v2(result)
    else:
        return AudioOutputs()

    labels = {label for label in raw if label is not None}
    return AudioOutputs(
        labels=tuple(sorted(labels, key=_ORDER.index)),
        module_count=len(raw),
        unreadable=sum(1 for label in raw if label is None),
    )


def _label(module: _OutputModule, values: list[int]) -> str | None:
    if module.parameter_index is None:
        return module.labels[0]
    if module.parameter_index >= len(values):
        return None
    value = values[module.parameter_index]
    return module.labels[value] if 0 <= value < len(module.labels) else None


def _read_v3(result: ParseResult) -> list[str | None]:
    """`[ParameterDump]` lines read `index type count value0 value1 ...`.

    The type is in the line, so every ParameterDump section can be walked
    without pairing it to its ModuleDump - see the module docstring.
    """
    catalog = output_modules()
    found: list[str | None] = []
    for name, content in result.sections:
        if name != "ParameterDump":
            continue
        for line in content.splitlines():
            fields = line.split()
            if len(fields) < 3:
                continue
            try:
                type_id, count = int(fields[1]), int(fields[2])
            except ValueError:
                continue
            module = catalog.get(type_id)
            if module is None:
                continue
            values = []
            for field in fields[3:3 + count]:
                try:
                    values.append(int(field))
                except ValueError:
                    break
            found.append(_label(module, values))
    return found


def _read_v2(result: ParseResult) -> list[str | None]:
    """v2.10 keeps parameters in the module's own section, as P<n>.

    **And counts its destinations from 1, where 3.0 counts from 0** - the
    correction of 2026-08-15 (Auftrag 20). Reading both the same way put
    every v2.10 patch in the archive one label too far along its own list.
    """
    catalog = output_modules()
    found: list[str | None] = []
    for name, content in result.sections:
        if not _MODULE_N_RE.match(name):
            continue
        kv = parse_v2_keyvalues(content)
        type_id = kv.get("Type", "")
        if not type_id.lstrip("-").isdigit():
            continue
        module = catalog.get(int(type_id))
        if module is None:
            continue
        if module.parameter_index is None:
            found.append(module.labels[0])
            continue
        raw = kv.get(f"P{module.parameter_index}")
        if raw is None or not raw.lstrip("-").isdigit():
            found.append(None)
            continue
        values = _positional(kv, module.parameter_index)
        values[module.parameter_index] = _from_one_based(values[module.parameter_index])
        found.append(_label(module, values))
    return found


def _from_one_based(value: int) -> int:
    """A v2.10 destination as the 0-based index 3.0 and `_LABELS` use.

    Clamped at 0 rather than allowed to go negative. A stored 0 means the
    output is switched off: Clavia's editor writes destination 0 and mute 1
    for it (Aufgabe 482), and `legacy_values.convert` appends that mute
    since Aufgabe 483. The label is therefore Clavia's own - destination 0,
    "1/2" - but this list shows the destination, not whether the output is
    muted, for 2.10 and 3.0 alike. *(Until Aufgabe 483 this said "ten
    modules in the archive" store 0 - the count of 2026-08 - and that "the
    first destination" beat "no destination"; Clavia mutes them.)*
    """
    return max(0, value - 1)


def _positional(kv: dict[str, str], upto: int) -> list[int]:
    """P0..Pn as a list, so v2.10 and v3.0 reach `_label` the same way."""
    values: list[int] = []
    for position in range(upto + 1):
        raw = kv.get(f"P{position}")
        values.append(int(raw) if raw is not None and raw.lstrip("-").isdigit() else -1)
    return values
