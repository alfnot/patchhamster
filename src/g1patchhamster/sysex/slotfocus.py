"""The two frames NME sends before an upload, and the pause after them.

**Aufgabe 87, Teil 1.** `selectSlot` is the one step NME takes before the
two upload paths that ever had to be repaired against real hardware, and
the one step this project has never sent (Aufgabe 86,
`doku/slotzugriff-aufgabe86.md`). It is two frames and a wait:

    F0 33 5C 06 41 07 01 4E F7      SlotsSelected, mask = slot 3 only
    F0 33 5C 06 41 09 03 52 F7      SlotActivated, slot 3
    ...200 ms...

**Nothing here is an upload**, which is why this module exists at all
rather than being folded into `packets.py`: these are `PatchHandling`
messages built by `SysEx::encode` (`SysExCodec.cpp:6-30`), while an
upload packet is built by `UploadPacketizer::frame`
(`UploadPacketizer.cpp:60-85`) and does *not* go through that codec. Two
envelopes that look alike and are not the same code on either side.

**The bytes are checked against Javier's own encoder, not against a
reading of it.** `tests/reference/nme_slot/slot_probe.cpp` is compiled
against `SysExCodec.cpp` and prints all four slots;
`tests/test_slotfocus.py` compares this module's output against that
file line by line. Same method as `ack_probe.cpp` in Aufgabe 83 -
translate, do not transcribe.

**The header byte carries slot 0, for all four slots.** That was the
open question in the assignment, and it is answered by the source rather
than by arithmetic: both calls pass the literal `0` as the slot argument
(`ConnectionManager.cpp:482` and `:501`), and the comment above them says
why - *"libnmProtocol sends slot-management commands with SysEx header
slot 0; the target slot lives in the payload"* (`:468-469`). So
`0x5C` = `cc 0x17`, slot bits 0, four times out of four. The
counter-example is in the reference file too, so that a typo in this
module cannot accidentally look like one of NME's frames.

**What this module does not claim.** That the G1 needs these frames is
open, and 86.5 lists five reasons to doubt it - including NME's own
hardware note, where `code=5` came back *immediately after* an
`ActivateSlot`. This module puts the step within reach of a measurement;
it does not assert that the step is the missing one.

**The measurement has since been made, and the frames work** (Abschnitt
115.1, run B of 2026-08-25). All three halves of the step were seen at
the instrument:

* `SlotActivated` got an **ACK of its own** after 6.6 ms - one ACK for
  the two frames, `F0 33 58 06 00 7F 00 F7`, header slot 0 like the
  frames it answers. That is the second open question of 86.6, answered:
  something comes back. *Which* of the two frames it answers is not
  decided by it, because only one came.
* 43 ms later the G1 reported its own mask back unasked
  (`sc=0x07`, mask `0x01`), and the light of the target slot stayed on.
* **And `code=5` came anyway**, 6.2 ms after the closing packet, exactly
  as in the run without the focus. What changes the code is not the focus
  but whether a data packet went out first (115.1).

So the frames reach the instrument and do what they say. **They are not
the missing step**, and 86.5's third point stands.
"""

from __future__ import annotations

from g1patchhamster.sysex.packets import (
    CLAVIA,
    NORD_MODULAR,
    SLOTS,
    SYSEX_END,
    SYSEX_START,
)

#: `NmCmd::PatchHandling` (`NmMessages.h:17`). With header slot 0 this
#: gives the header byte `0x5C` - the only header byte this module ever
#: produces.
PATCH_HANDLING = 0x17

#: `pid = PatchManagerCommand`, the first payload byte of both frames
#: (`ConnectionManager.cpp:479`, `:498`).
PATCH_MANAGER = 0x41

#: `sc = SlotsSelected` (`ConnectionManager.cpp:499`).
SLOTS_SELECTED = 0x07

#: `sc = SlotActivated` (`ConnectionManager.cpp:480`).
SLOT_ACTIVATED = 0x09

#: The header slot NME puts on both frames: **zero, never the target
#: slot** (`ConnectionManager.cpp:482`, `:501`).
HEADER_SLOT = 0

#: How long NME waits between the focus and the first upload packet.
#:
#: **Taken from NME, not estimated**, and it is the same number in both
#: places that send the focus: `slotFocusDelayMs = 200`
#: (`BankTransferManager.h:103`, *"selectSlot -> uploadPatch settle"*)
#: and the literal `200` in `juce::Timer::callAfterDelay`
#: (`MainComponent.cpp:2146`).
#:
#: **Nothing measured stands behind it.** Neither occurrence carries a
#: measurement, an issue number or a comment saying where 200 came from -
#: 86.6 lists it among the open questions. It is used here because
#: guessing a different number would be worse, not because 200 is known
#: to be right.
SLOT_FOCUS_DELAY_MS = 200


def slot_mask(slots) -> int:
    """The enable mask for a set of slots: `1 << (3 - i)` per slot.

    >>> [f"0x{slot_mask([s]):02X}" for s in SLOTS]
    ['0x08', '0x04', '0x02', '0x01']
    >>> f"0x{slot_mask([0, 1, 2, 3]):02X}"
    '0x0F'

    `ConnectionManager.cpp:491-495`. **The formula is confirmed against
    the device**, not only against NME: the capture of 09:20 on
    2026-08-23 has four front-panel presses, each followed by the mask
    the G1 itself reports, and all four match
    (`tests/reference/g1_iam/iam-aktiv-20260823-092049-raw.txt`, Aufgabe
    86, Nebenfund).

    **Confirmed a second time, one slot at a time** (115.3): on
    2026-08-25 each of the four slots was pressed on the front panel on
    its own and `probe_iam` run after it. The mask runs backwards and the
    activation number forwards, four of four:

        front panel  1     2     3     4
        sc=0x07   0x08  0x04  0x02  0x01     <- this function
        sc=0x09   0x00  0x01  0x02  0x03     <- `slot_activated`

    The last two columns were written down as **predictions before the
    measurement** and came in as predicted. The two directions really are
    opposite, and they are opposite in the G1 as well as in NME.

    The reversal - `1 << slot` - is the obvious wrong version and gives
    the same value for no slot at all, which is why this is a named
    function with a doctest rather than an expression inside the frame
    builder.
    """
    mask = 0
    for slot in slots:
        if slot not in SLOTS:
            raise ValueError(f"slot {slot} is not one of {SLOTS}")
        mask |= 1 << (3 - slot)
    return mask


def _frame(payload) -> list[int]:
    """`SysEx::encode(PatchHandling, 0, payload, addChecksum=true)`.

    `SysExCodec.cpp:6-30`: `F0 33 <header> 06 <payload> <sum> F7`, with
    the sum running from `F0` through the last payload byte and `F7`
    outside it (`SysExCodec.h:29-35`). The same rule as an upload packet
    uses, arrived at through different code on Javier's side.
    """
    message = [SYSEX_START, CLAVIA,
               ((PATCH_HANDLING & 0x1F) << 2) | HEADER_SLOT,
               NORD_MODULAR, *payload]
    message.append(sum(message) & 0x7F)
    message.append(SYSEX_END)
    return message


def slots_selected(mask: int) -> list[int]:
    """`SlotsSelected`: which slots are enabled, as one mask byte.

    >>> " ".join(f"{b:02X}" for b in slots_selected(slot_mask([3])))
    'F0 33 5C 06 41 07 01 4E F7'

    **The mask is an argument and has no default on purpose.** NME
    refuses to send one until it knows the synth's real state and asks
    for it instead - *"Never guess: without the synth's real state we'd
    disable pinned slots"* (`ConnectionManager.cpp:465-467`, `:526-532`).
    A default here would be exactly that guess, made silently, and it
    would switch off somebody's other three slots.
    """
    if not 0 <= mask <= 0x7F:
        raise ValueError(f"mask 0x{mask:X} is not a seven-bit value")
    return _frame([PATCH_MANAGER, SLOTS_SELECTED, mask])


def slot_activated(slot: int) -> list[int]:
    """`SlotActivated`: give this slot the focus (blinking LED).

    >>> " ".join(f"{b:02X}" for b in slot_activated(3))
    'F0 33 5C 06 41 09 03 52 F7'

    `ConnectionManager.cpp:478-483`. The slot goes in the **payload**;
    the header byte stays `0x5C`. The G1 sends the same subcommand back
    when somebody presses a slot button on the front panel
    (`ConnectionManager.h:151-152`, and measured: four presses in the
    capture of 09:20), so this frame is one half of a conversation that
    already exists rather than an invention.
    """
    if slot not in SLOTS:
        raise ValueError(f"slot {slot} is not one of {SLOTS}")
    return _frame([PATCH_MANAGER, SLOT_ACTIVATED, slot])


def select_slot(slot: int, enabled=None) -> list[list[int]]:
    """Both frames, in NME's order: the mask first, the focus second.

    >>> for message in select_slot(3):
    ...     print(" ".join(f"{b:02X}" for b in message))
    F0 33 5C 06 41 07 01 4E F7
    F0 33 5C 06 41 09 03 52 F7

    `enabled` is the set of slots that stay enabled; the target slot is
    always added to it. `None` means "only the target slot", which is the
    honest position for this project: **we do not know the G1's real
    mask**, and NME would ask for it before sending one
    (`ConnectionManager.cpp:473-476`).

    That is a real cost and it is stated rather than hidden: at the
    instrument this switches the other three slots *off* in the mask. For
    a measurement into a slot that was backed up beforehand that is
    acceptable; for anything resembling normal use it is not, and the
    mask would have to be read from the synth first (`RequestSynthSettings`,
    `NmMessages.cpp:537-540`, or the unsolicited `sc=0x07` the G1 sends
    after a restart, `tests/reference/g1_idle/nach_neustart.log:8`).

    **Two frames and not one**, because NME cannot separate them: they go
    out of the same function, always both, and whether the G1 needs both
    is the second open question of 86.6.
    """
    slots = {slot} if enabled is None else {slot, *enabled}
    return [slots_selected(slot_mask(sorted(slots))), slot_activated(slot)]


def read_slot_focus(message) -> str | None:
    """Name a slot-focus frame, or `None`. For reading a capture back.

    >>> read_slot_focus(slot_activated(2))
    'SlotActivated slot 2'
    >>> read_slot_focus(slots_selected(0x01))
    'SlotsSelected mask 0x01'
    >>> read_slot_focus([0xF0, 0x33, 0x50, 0x06, 0x00, 0x7E, 5, 0x7C, 0xF7])

    **Recognised by its bytes**, like `packets.is_closing_packet` and for
    the same reason: the capture is the record, and a reader that had to
    be told what it was looking at could only confirm what the tool
    already believed.

    **The G1's own frames count too**, and they are not the same bytes:
    a front-panel press comes back as `F0 33 50 06 00 09 03 05 F7` -
    `cc = 0x14` (`NMInfo`) and `pid = 0`, where ours has `cc = 0x17` and
    `pid = 0x41`. The synth reports, it does not command. Both are
    accepted because both say which slot has the focus and both belong
    in a report; the two forms are checked separately rather than by
    ignoring `pid`, so that some other `NMInfo` subcommand cannot slip
    through on a payload byte that happens to be 7 or 9.

    >>> read_slot_focus([0xF0, 0x33, 0x50, 0x06, 0x00, 0x09, 3, 0x05, 0xF7])
    'SlotActivated slot 3'
    """
    message = list(message)
    if len(message) < 7 or message[0] != SYSEX_START:
        return None
    if message[1] != CLAVIA or message[3] != NORD_MODULAR:
        return None
    command = (message[2] >> 2) & 0x1F
    payload = message[4:-1]
    if len(payload) < 3:
        return None
    ours = command == PATCH_HANDLING and payload[0] == PATCH_MANAGER
    # `NmCmd::NMInfo`, `NmMessages.h:14`. Written out rather than
    # imported: `midi/detect.py` has the constant, and `sysex/` does not
    # read `midi/` - the dependency runs the other way.
    theirs = command == 0x14 and payload[0] == 0x00
    if not (ours or theirs):
        return None
    if payload[1] == SLOTS_SELECTED:
        return f"SlotsSelected mask 0x{payload[2]:02X}"
    if payload[1] == SLOT_ACTIVATED:
        return f"SlotActivated slot {payload[2]}"
    return None
