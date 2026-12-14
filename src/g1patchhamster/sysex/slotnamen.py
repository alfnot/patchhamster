"""The two request frames a slot name costs, and the answer they earn.

Aufgabe 211, on the measurements of 128.13 and 130.5: `RequestPatch` on
a slot earns an ACK whose fifth byte carries a `pid`; `GetPatch Header`
(`sc 0x20`, extra byte `0x28`) with exactly that `pid` earns **one**
section answer, and the name stands in it. Eight requests for four
names, no First/Last bookkeeping - the whole-patch download of 130.2
and 130.3 is deliberately not built here.

**This module is the pure half**: bytes in, bytes or fields out, no
port, no timing, no device. Sending the frames and waiting between them
belongs to the Vorhoer-Diener, which owns the ports. The split is the
same as `packets.py`/`slotfocus.py` against `transfer_core.py`, and for
the same reason: everything here is testable against the measured
frames of `doku/messung-aufgabe192/` without ALSA.

**Why neither existing builder serves.** `packets.frame` builds bulk
*upload* envelopes (`cc = 0x1C | flags`, `COMMAND_BIT` set) - a
different message family. `slotfocus._frame` builds `PatchHandling`
frames but pins the header slot to **zero**, because NME's
slot-management commands carry the target in the payload
(`ConnectionManager.cpp:468-469`). The two requests here do the
opposite, and that is measured, not chosen: `RequestPatch` went out as
`5C 5D 5E 5F` for A B C D (`doku/messung-aufgabe209/README.md`,
Nachtrag 2 - all four measured), and both `GetPatch Header` frames
carried the target slot in the header byte too
(`doku/messung-aufgabe192/`, Marken `ap1-name-a-header`,
`ap1-name-header`). So this module has its own `_frame`, with the slot
in the header.

**Reading the ACK is not done here.** The ACK on `RequestPatch` has the
shape `midi/ack.py` already reads (`F0 33 58+slot 06 pid type pid2 cs
F7`); the Diener uses `ack.read_ack` for it, and `sysex/` keeps not
importing `midi/` - the dependency runs the other way, as
`slotfocus.py` states.

**What the fifth byte means is deliberately left open.** 128.13 read it
as a value per slot (A = 0, C = 1); the runs of 2026-09-05
(`doku/messung-aufgabe209/README.md`, Nachtrag 2) show four empty slots
all carrying `0` and an uploaded slot jumping to `1`, and the
consultant reads it as the pid of the patch the slot *holds* [mittel,
gefolgert]. Nothing in this module decides that question: the `pid`
that goes into `get_patch_header` is whatever the ACK carried, echoed
byte for byte, and the Diener reports it per slot so that every run at
the device feeds the question instead of assuming an answer.
"""

from __future__ import annotations

from dataclasses import dataclass

from g1patchhamster.sysex.midi7 import from_midi_bytes
from g1patchhamster.sysex.packets import (
    BULK_UPLOAD,
    CLAVIA,
    NORD_MODULAR,
    SLOTS,
    SYSEX_END,
    SYSEX_START,
)
from g1patchhamster.sysex.slotfocus import PATCH_HANDLING, PATCH_MANAGER

#: `sc = RequestPatch`, the second payload byte of the first request.
#: Measured at the device (128.13, and all four slots in
#: `doku/messung-aufgabe209/README.md`, Nachtrag 2); NME sends the same
#: subcommand before its thirteen `GetPatch` messages
#: (`doku/messung-aufgabe185/AUSWERTUNG.md`, Abschnitt 9).
REQUEST_PATCH = 0x35

#: `sc = GetPatch`, the second payload byte of the second request.
GET_PATCH = 0x20

#: The extra byte that selects the header section. `0x28` earned the
#: one-section answer with the name in it, both measured runs (128.13).
#: What the other values select is the whole-patch download of 130.2 and
#: not this module's question.
GET_HEADER = 0x28

#: What the answer's unpacked payload carries at position 0: the
#: section type `Header`. **Decimal 33**, not `0x33` - 128.13 writes
#: "33" and the measured payload byte is `0x21`.
HEADER_SECTION = 33

#: What it carries at position 11: `PatchName2`. Decimal 39, `0x27` on
#: the wire - *"String$name (no padding, used by synth PatchPacket
#: responses)"* (128.13).
PATCH_NAME2 = 39

#: Where the name starts, right behind the `PatchName2` byte.
NAME_AT = 12

#: The longest name the G1 ever answered: `GXGlocks_origina`, 16
#: characters where the file said `GXGlocks_original.pch` (128.13).
#: Nothing here cuts or pads to this figure - it is written down so the
#: display side knows what "the whole name" can mean.
NAME_LIMIT = 16


def _frame(slot: int, payload) -> list[int]:
    """A `PatchHandling` frame with the **target slot in the header**.

    The envelope rule is the one everything in this protocol uses:
    `F0 33 <header> 06 <payload> <sum> F7`, the sum running from `F0`
    through the last payload byte, `F7` outside it.
    """
    if slot not in SLOTS:
        raise ValueError(f"slot {slot} is not one of {SLOTS}")
    message = [SYSEX_START, CLAVIA,
               ((PATCH_HANDLING & 0x1F) << 2) | slot,
               NORD_MODULAR, *payload]
    message.append(sum(message) & 0x7F)
    message.append(SYSEX_END)
    return message


def request_patch(slot: int) -> list[int]:
    """`RequestPatch` for one slot - the frame that earns the ACK.

    >>> " ".join(f"{b:02X}" for b in request_patch(0))
    'F0 33 5C 06 41 35 7B F7'

    Those eight bytes are the measured request for slot A; B, C and D
    differ in the header byte and the checksum only
    (`doku/messung-aufgabe209/README.md`, Nachtrag 2, all four sent and
    answered at the device on 2026-09-05).
    """
    return _frame(slot, [PATCH_MANAGER, REQUEST_PATCH])


def get_patch_header(slot: int, pid: int) -> list[int]:
    """`GetPatch Header` with the `pid` the ACK carried, echoed as is.

    >>> " ".join(f"{b:02X}" for b in get_patch_header(0, 0))
    'F0 33 5C 06 00 20 28 4D F7'
    >>> " ".join(f"{b:02X}" for b in get_patch_header(2, 1))
    'F0 33 5E 06 01 20 28 50 F7'

    Both doctests are the measured frames of 2026-09-03
    (`doku/messung-aufgabe192/`, Marken `ap1-name-a-header` and
    `ap1-name-header`). Note the first payload byte: it is the bare
    `pid`, **without** the `0x40` bit that `PATCH_MANAGER` and an
    upload's `cmdPid` carry - measured, not derived.
    """
    if slot not in SLOTS:
        raise ValueError(f"slot {slot} is not one of {SLOTS}")
    if not 0 <= pid <= 0x7F:
        raise ValueError(f"pid {pid} is not a seven-bit value")
    return _frame(slot, [pid, GET_PATCH, GET_HEADER])


@dataclass(frozen=True)
class HeaderAnswer:
    """One incoming bulk frame, read as far as reading is honest.

    `name` is filled only when the unpacked payload carries the measured
    signature - `HEADER_SECTION` at position 0 and `PATCH_NAME2` at
    position 11. A bulk frame without it still comes back as a
    `HeaderAnswer` with `name=None`, because "an answer arrived and
    could not be read" and "no answer arrived" are two different
    findings and the caller must be able to tell them apart.
    """

    slot: int
    #: The five command bits as they arrived. Both measured answers
    #: carried `0x1E` - `first` clear, `last` set, read by the upload's
    #: convention. Whether that convention governs incoming frames is
    #: unmeasured; the bits are reported, not judged.
    cc: int
    #: Byte 5 of the answer, where an upload puts `0x40 | pid`. Both
    #: measured answers carried the bare pid of the request here.
    pid: int
    #: The name, `NAME_AT` onwards, cut at the first `0x00` - measured:
    #: `EnhancDX` arrives `0x00`-terminated, `GXGlocks_origina` fills
    #: all 16 places and has no terminator. Not padded, not completed,
    #: not compared to any file name (F2 of Aufgabe 211).
    name: str | None
    #: The unpacked section bytes, complete, for whoever needs to look
    #: further than the name.
    payload: bytes
    #: Whether the frame's own sum matches (`F0` in, `F7` out). Both
    #: measured answers carry a valid one. Not used to *reject* a frame
    #: here - the caller decides what a damaged answer is worth.
    checksum_ok: bool
    message: tuple[int, ...]

    @property
    def first(self) -> bool:
        return bool(self.cc & 0x01)

    @property
    def last(self) -> bool:
        return bool(self.cc & 0x02)


def read_header_answer(message) -> HeaderAnswer | None:
    """Read one frame as a bulk answer, or `None` for anything else.

    `None` means "not a bulk frame at all" - the idle stream, an ACK,
    a refusal. The Ruhestrom frame that arrived *before* the measured
    slot-C answer (`F0 33 52 06 01 39 ...`, Marke `ap1-name-header`) is
    the case this distinction exists for: a reader that took the first
    incoming frame for the answer would have read the front panel.

    >>> read_header_answer([0xF0, 0x33, 0x52, 0x06, 0x01, 0x39, 0x00,
    ...                     0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    ...                     0x36, 0xF7]) is None
    True
    """
    message = list(message)
    if len(message) < 7:
        return None
    if (message[0] != SYSEX_START or message[1] != CLAVIA
            or message[3] != NORD_MODULAR or message[-1] != SYSEX_END):
        return None
    if any(not 0 <= byte <= 0x7F for byte in message[2:-1]):
        return None
    cc = (message[2] >> 2) & 0x1F
    if (cc & 0x1C) != BULK_UPLOAD:
        return None
    checksum_ok = sum(message[:-2]) % 128 == message[-2]
    payload = from_midi_bytes(message[5:-2])
    name = None
    if (len(payload) > NAME_AT and payload[0] == HEADER_SECTION
            and payload[NAME_AT - 1] == PATCH_NAME2):
        raw_name = payload[NAME_AT:]
        end = raw_name.find(0)
        if end >= 0:
            raw_name = raw_name[:end]
        # latin-1: lossless for any byte, so what the G1 said survives
        # verbatim. Every measured name is plain ASCII; what a name
        # outside ASCII would mean is unmeasured.
        name = raw_name.decode("latin-1")
    return HeaderAnswer(slot=message[2] & 0x03, cc=cc, pid=message[4],
                        name=name, payload=payload, checksum_ok=checksum_ok,
                        message=tuple(message))
