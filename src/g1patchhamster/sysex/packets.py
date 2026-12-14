"""Sections into finished SysEx packets: the last step before the wire.

Step A5.2. `serialize.py` produces sixteen sections as plain 8-bit bytes
and `midi7.py` re-packs bytes into 7-bit values; this lays the sections
end to end, cuts the stream into packets, and frames each packet as the
message the G1 accepts.

**One continuous stream, not one packet per section.** The sections are
concatenated first and cut afterwards, so a packet boundary regularly
falls inside a section and a 7-bit group regularly straddles a section
boundary. NME learned this the hard way: a packet per section worked
until a section grew past about a kilobyte, at which point the synth
answers with a bogus checksum error and the transfer dies - reachable
with any patch of roughly 99 modules (`UploadPacketizer.h`, issue #39).

Which packet a section is *counted* in follows from the same rule and is
easy to get subtly wrong: a section ends inside whichever packet took its
last byte, so a section whose last byte exactly fills a packet is counted
in **that** packet and not the next one. This falls out of closing a full
packet only when the next byte arrives, which is what `cut` below does
and what NME's `UploadPacketizer::cut` does at lines 19-31.

The envelope, from `UploadPacketizer.cpp:61-85`:

    F0 33 hh 06 cmdPid <7-bit payload> cs F7

    hh     = ((cc & 0x1F) << 2) | (slot & 3), with
             cc = 0x1c | first | last<<1
    cmdPid = 0x40 | (sectionsEnded & 0x3F)   -- 0:1 command:1 pid:6
    cs     = sum(F0 … last payload byte) % 128

The checksum covers `F0` and stops before itself; `F7` is outside it.
That was the one detail this project had only approximately right until
Aufgabe 70 pinned it to those lines and to NME's own test
(`test_upload_packetizer.cpp:184`).

**Packet size and ACK policy are a constant and a swappable strategy**,
never a hard-wired value - the standing instruction from AUFTRAG.md
Abschnitt 44.5. The ACK policy is declared here and consumed by the
sending step (A6); nothing in this module talks to a device.

**The closing packet, and when it is *not* wanted** (A5.3). The synth
waits for a packet flagged `last`. NME issue #40 saw a real G1 stay
silent after an upload **it refused** (the checksum fault of #39,
section 14 of 16): 0 bytes for several seconds, no answer to the first
packet sent again, NME's "handshake timeout" - and a **complete**
upload, `last` packet included, freed it. That an empty `last` packet
is enough is the issue's proposal, not a measurement; NME sends one
(`ConnectionManager.cpp`, the comment above `closeUploadTransfer`), and
`close_transfer` below builds the same one. A **silent** abort without
`last` is another state: the G1-Emu went on answering IAm after one
(Bericht 519), and no refusal was measured there (Aufgabe 525, C3).

The trap is that a *finished* transfer needs none of it: the last regular
packet already carries the `last` flag, and NME sends nothing after it -
`sendNextUploadPacket` returns at `ConnectionManager.cpp:640-677` without
going near `closeUploadTransfer`, whose three callers are a disconnect
(`:251`), an ACK timeout (`:711`) and a rejection (`:1836`). So the empty
packet is what an *aborted* transfer owes the synth, not a full stop
appended to every one. `run_transfer` below draws exactly that line.
"""

from __future__ import annotations

import signal
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from g1patchhamster.slots import SLOT_NAMES
from g1patchhamster.sysex.midi7 import to_midi_bytes

#: Largest raw 8-bit payload the synth accepts in one packet. Named
#: rather than written into the cut, because this is exactly the figure a
#: late correction from the other side would change.
PACKET_BYTES = 166

#: The four slots the G1 offers. The header carries the slot in its two
#: lowest bits, so a value outside this range would silently land in
#: another slot instead of failing.
SLOTS = (0, 1, 2, 3)


def slot_label(slot: int) -> str:
    """`slot 3 (Frontplatte: D)` - both names, wherever a slot is named.

    >>> slot_label(3)
    'slot 3 (Frontplatte: D)'
    >>> slot_label(0)
    'slot 0 (Frontplatte: A)'

    **The number is our argument, the letter is what the person at the
    instrument reads off the box.** The cost of the confusion is not
    abstract: the checklist before a measurement is "back up the target
    slot", and backing up the wrong one is a patch lost with the tool
    reporting success. 106 asks for both in the user interface and in the
    tools; this is the tools' half.

    **Until Aufgabe 132 the second half was a number**, `slot + 1`, and
    nobody had ever read it off a front panel - the 2026-08-23 run saw
    the *fourth* slot fail and the note wrote that down as "slot 4"
    (120.3). A wrong number here is worse than no second name at all,
    because it looks like something one could go and read; and "4" is
    also the *count* of slots, so it holds up exactly as long as the
    reader keeps recalculating. `A B C D` is what the box says.

    Out of range is refused rather than named, for the reason
    `close_transfer` refuses it and NME refuses it (Abschnitt 9): a slot
    is two bits wide everywhere, so a bad value does not fail by itself -
    it quietly becomes a different, real slot.

    >>> slot_label(4)
    Traceback (most recent call last):
    ValueError: slot must be one of (0, 1, 2, 3), not 4

    The German word is deliberate in an otherwise English string. It is
    what is printed on the instrument and what the operator will be
    looking at while reading this line.
    """
    if slot not in SLOTS:
        raise ValueError(f"slot must be one of {SLOTS}, not {slot}")
    return f"slot {slot} (Frontplatte: {SLOT_NAMES[slot]})"


SYSEX_START = 0xF0
SYSEX_END = 0xF7
CLAVIA = 0x33
NORD_MODULAR = 0x06
#: `cc` before the first/last flags are folded in.
BULK_UPLOAD = 0x1C
#: Bit 6 of the first payload byte: "this is a bulk upload command".
COMMAND_BIT = 0x40


#: DIN-MIDI's data rate, in baud. Not a tunable: it is written into the
#: MIDI 1.0 specification and into the hardware at both ends, and the G1
#: is a 1998 device with a plain UART behind its socket.
MIDI_BAUD = 31250

#: Bits on the wire per byte. MIDI's serial format is 8-N-1: one start
#: bit, eight data bits, one stop bit, no parity. So ten bits go out for
#: every eight that arrive - the reason the wire is slower than a naive
#: 31250/8 suggests, and the single most common way to get this figure
#: wrong by 25%.
BITS_PER_WIRE_BYTE = 10

#: 3125 bytes per second, or 320 us per byte. Derived rather than
#: written down, so that the two figures it comes from stay visible.
WIRE_BYTES_PER_SECOND = MIDI_BAUD // BITS_PER_WIRE_BYTE

#: How much longer than the bare wire time to wait after each message.
#:
#: **This factor is insurance, not a measurement, and it is labelled as
#: such on purpose.** Aufgabe 80 measured the wire time itself as
#: sufficient - at a 63 ms gap all 60 packets arrived - so the
#: measurement offers nothing above 1.0 to calibrate against. What it is
#: bought with:
#:
#: * **UART clock tolerance.** Two independent crystals, one of them
#:   from 1998. 8-N-1 framing tolerates a few percent of drift by
#:   design, which means a byte can legitimately take a few percent
#:   longer at the receiving end than 320 us.
#: * **The receiver's own work between packets.** The G1 has to sum 197
#:   bytes, check them and store them, and nobody here has ever measured
#:   how long its microcontroller takes over that. It scales with the
#:   packet, which is why this is a factor and not a fixed addend.
#: * **Javier Melgar's point 5:** larger patches fail more often. That
#:   is exactly the signature of a per-packet shortfall, which multiplies
#:   by the number of packets.
#:
#: Rounded up rather than fitted, because the two errors do not cost the
#: same. Too much gap costs 0.3 s on a whole patch (19 packets go from
#: 1.17 s to 1.47 s of pacing). Too little costs the entire transfer,
#: with no exception and no return value - 96.1 measured 0 of 60 arriving
#: without a single send error.
GAP_SAFETY_FACTOR = 1.25

#: A floor under the computed gap - **no longer the gap itself.**
#:
#: Until Aufgabe 81 this constant *was* the pacing, and at 2.0 ms it was
#: 31 times too small: a 197-byte packet occupies DIN-MIDI for 63 ms, and
#: at a 2 ms gap none of 60 packets arrived (96.1). The pacing is now
#: `gap_after_ms` below, computed from the message's own length. This
#: number keeps a different and much smaller job, and it is spelled out
#: here so that nobody reads 2.0 as "the gap" a second time:
#:
#: **It guarantees that a sleep happens at all, for messages too short
#: for the wire calculation to force one.** That is the one thing
#: Aufgabe 75 actually established, and it has nothing to do with the
#: wire: a Python process that sends without ever yielding starves its
#: own reader, and `time.sleep(0)` - zero wait, but a yield - fixed it
#: completely where no gap at all lost 196 of 200.
#:
#: **Where it binds, honestly:** 2.0 ms of gap corresponds to 5 bytes at
#: the factor above, so the floor takes over only below six bytes. Every
#: message this project sends is longer - the shortest, the empty closing
#: packet, is 7 bytes and computes to 2.8 ms. So the floor never binds
#: today. It is a guard on the argument, not a working value, and it
#: exists because `PortSender` takes any MIDI message, not only ours.
MINIMUM_GAP_MS = 2.0

#: The floor under the gap **when the sender waits for an ACK** - and it
#: is NME's number, not this project's.
#:
#: `uploadInterSectionDelayMs = 40` (`ConnectionManager.h:332`), spent on
#: `ConnectionManager.cpp:1159`: NME waits for the ACK **and then another
#: 40 ms** before the next packet goes out. Twenty times the floor this
#: project inherited from Aufgabe 75.
#:
#: **This contradicts 98.5, deliberately, and the contradiction is the
#: point.** 98.5 argued that once ACKs are read the gap collapses to
#: `MINIMUM_GAP_MS`, because waiting for the wire time *and* for the ACK
#: is waiting twice for the same fact. The argument is sound and the
#: instrument does not care about arguments: NME is the implementation
#: that demonstrably drives a G1, and it waits the 40 ms. Being stricter
#: than the working implementation is the wrong direction to be wrong in.
#:
#: **Why the 40 ms might be real** (Javier Melgar does not say - the
#: CHANGELOG calls them "short inter-section delays" and stops there, and
#: nothing in NME measures them): an ACK proves the synth is done with
#: the *previous* packet. That it is ready for the *next* one is a
#: different statement, and the 40 ms would be the room for it.
#: *[Begründete Vermutung. Neither Javier nor this project has measured
#: it.]*
#:
#: **What it costs, named rather than hidden** (`GobrinIce07`, the
#: largest reference patch, 19 packets, 3 665 bytes): the pacing itself
#: falls from 1.466 s to 19 x 40 ms = 0.76 s, but the transfer is now
#: paced by the round trip and takes about **2.0 s** instead of the
#: 1.47 s of pure pacing - 19 x (63 ms of line time + 2.9 ms of ACK +
#: 40 ms) is 2.01 s for full packets, 1.99 s with this patch's actual
#: byte count. Half a second per upload, bought with the fact that every
#: packet is now *known* to have been answered rather than assumed to
#: have had enough time.
ACK_FLOOR_GAP_MS = 40.0


def wire_time_ms(byte_count: int) -> float:
    """How long `byte_count` bytes occupy DIN-MIDI, in milliseconds.

    >>> round(wire_time_ms(197), 2)
    63.04
    >>> round(wire_time_ms(7), 2)
    2.24

    The lower bound of a transfer, not an estimate: it assumes the sender
    emits bytes back to back with no idle between them, which is the
    fastest the line can legally go.
    """
    if byte_count < 0:
        raise ValueError(f"a message of {byte_count} bytes makes no sense")
    return byte_count * 1000.0 / WIRE_BYTES_PER_SECOND


def gap_after_ms(byte_count: int, *,
                 safety_factor: float = GAP_SAFETY_FACTOR,
                 minimum_ms: float = MINIMUM_GAP_MS) -> float:
    """The gap to leave after a message of `byte_count` bytes.

    >>> round(gap_after_ms(197), 1)
    78.8
    >>> round(gap_after_ms(7), 1)
    2.8

    **Why the gap has to be at least the wire time, and not merely
    "enough in practice".** Aufgabe 80 found 60 of 60 packets arriving at
    a 40 ms gap, which is less than the 63 ms a 197-byte packet needs.
    That is not evidence that 40 ms is safe: it is evidence that
    something between the sender and the DIN socket buffered the 23 ms
    per packet that the wire could not take, 1.4 s of it over the run.
    A gap below the wire time is a debt, and it grows with every packet -
    which is why it shows up as "larger patches fail more often" rather
    than as an error.
    """
    return max(minimum_ms, wire_time_ms(byte_count) * safety_factor)


@dataclass(frozen=True)
class AckPolicy:
    """How the sender paces packets - the swappable half of 44.5.

    Declared here and used by the sending step, so that a correction to
    the pacing is one value rather than a rebuild. It deliberately holds
    no code: what to *do* while waiting belongs to whoever owns the MIDI
    port, and putting it here would tie this module to a device.
    """

    name: str
    #: Wait for the synth's ACK before sending the next packet. NME does,
    #: and its comment says why: the synth answers a packet it did not
    #: like, and a sender that has already moved on cannot say which one.
    wait_for_ack: bool
    #: How long to wait before calling the transfer failed.
    timeout_ms: int
    #: How much longer than the bare wire time to wait - see
    #: `GAP_SAFETY_FACTOR`. Carried by the policy rather than by the
    #: sender so that pacing stays one declared value (Abschnitt 44.5).
    #:
    #: **Unused while `wait_for_ack` is set**: there the ACK does the
    #: pacing and the gap is the floor. Kept on the field rather than
    #: removed, because a policy is one declared thing and a policy that
    #: dropped `wait_for_ack` would need it back.
    safety_factor: float = GAP_SAFETY_FACTOR
    #: The floor under the computed gap - see `MINIMUM_GAP_MS`. Defaulted
    #: away from zero so that a policy written later cannot arrive at "no
    #: sleep at all" by omission.
    minimum_gap_ms: float = MINIMUM_GAP_MS

    def gap_after_ms(self, byte_count: int) -> float:
        """The gap this policy wants after a message of that length.

        **A method and not a field**, because the answer depends on the
        message. That is the whole correction of Aufgabe 81: one number
        for every packet was the same number for a 7-byte closing packet
        and a 197-byte payload packet, and 96.1 measured what that costs.

        **And it depends on whether anything is waited for.** With
        `wait_for_ack` the length drops out of the answer entirely: the
        wire time is no longer being *estimated*, it has been *observed* -
        the ACK cannot arrive before the packet has. What is left is the
        floor, and under this policy the floor is NME's 40 ms
        (`ACK_FLOOR_GAP_MS`), not the 2 ms yield.
        """
        if self.wait_for_ack:
            return self.minimum_gap_ms
        return gap_after_ms(byte_count, safety_factor=self.safety_factor,
                            minimum_ms=self.minimum_gap_ms)

    def __str__(self) -> str:  # pragma: no cover - for reports and logs
        return self.name


#: What NME does, and therefore the default until measured otherwise.
#:
#: **Both numbers are NME's, and the placeholder that stood here until
#: Aufgabe 83 is gone.** Until Teil 2 this policy carried the same pacing
#: as the other one and a `timeout_ms` of 3 000 with a wrong source
#: attached to it; nothing spent either, because nothing could read an
#: ACK. `midi/ack.py` can, so the numbers now have to be right.
#:
#: **The limit is 5 000 ms, and where the 3 000 came from is a
#: correction** (83.6). `NmProtocol::timeoutMs = 3000` (`NmProtocol.h:47`)
#: belongs to `NmProtocol`'s reply queue, and **upload packets never
#: enter it**: `sendNextUploadPacket` writes to the port through
#: `sendRawSysEx` (`ConnectionManager.cpp:698`, `:1028-1034`), past the
#: queue. Those 3 000 ms have never governed an upload in NME. NME's
#: actual limit for an upload ACK is `uploadAckTimeoutMs = 5000`
#: (`ConnectionManager.h:331`), and that is what stands here.
#:
#: 3 000 would also have been enough - both figures are tens of times the
#: 66 ms a full packet and its ACK need on the wire (83.6). Being
#: stricter than the implementation that demonstrably works is a decision
#: nobody has evidence for, and Javier Melgar has the device. What the
#: extra 2 000 ms cost is two seconds, once, in the failure case only.
#:
#: **The gap is the floor, and the floor is 40 ms** (`ACK_FLOOR_GAP_MS`,
#: NME's `uploadInterSectionDelayMs`). The reasoning, including where it
#: contradicts 98.5 and what it costs, is at that constant.
WAIT_FOR_EACH_ACK = AckPolicy("wait for each ACK", wait_for_ack=True,
                              timeout_ms=5000,
                              minimum_gap_ms=ACK_FLOOR_GAP_MS)
#: The alternative, kept because it is the obvious thing to try if the
#: hardware turns out to be faster without the round trip. Untested
#: against a synth - nothing here has ever talked to one.
#:
#: **This is the policy the computed gap is for, and the only one that
#: spends it.** Waiting for an ACK paces the sender by itself;
#: this one has nothing else pacing it at all, so the gap is the only
#: thing standing between `run_transfer` and handing the port 19 packets
#: as fast as the loop runs. 96.1 measured what that comes to on real
#: DIN-MIDI: 0 of 60 packets through, no error raised.
#:
#: **What changed when ACKs became readable (Aufgabe 83, Teil 2).** The
#: prediction this comment carried was half right and is kept here with
#: the correction, because being wrong in writing is the cheapest kind:
#:
#: * *Right:* the length drops out of the gap under `WAIT_FOR_EACH_ACK`.
#:   An ACK proves what the computed gap could only assume - the packet
#:   is in and the receiver is done with it - so waiting the wire time as
#:   well would be waiting twice for the same fact.
#: * *Right:* the wire time moves into the timeout, which is why that
#:   figure has to be at least wire time plus the ACK's own travel
#:   (66 ms for a full packet, 83.6) or a healthy synth gets declared
#:   failed. 5 000 ms is 75 times that.
#: * **Wrong:** "the pacing collapses to `minimum_gap_ms`" was written
#:   with this project's 2 ms floor in mind. NME waits for the ACK and
#:   *then* 40 ms (`ACK_FLOOR_GAP_MS`). The floor under an ACK policy is
#:   NME's number now.
SEND_STRAIGHT_THROUGH = AckPolicy("send straight through", wait_for_ack=False,
                                  timeout_ms=0)


@dataclass(frozen=True)
class Packet:
    """One packet's raw payload, before the envelope goes round it."""

    data: bytes
    #: How many sections ended inside this packet. Travels in the low six
    #: bits of `cmdPid`; the synth uses it to know when a section is
    #: complete.
    sections_ended: int
    #: Which sections those were, for a report. Never sent.
    label: str = ""


@dataclass(frozen=True)
class Transfer:
    """A whole upload: the messages, and how to pace them."""

    messages: tuple[tuple[int, ...], ...]
    packets: tuple[Packet, ...]
    slot: int
    policy: AckPolicy = WAIT_FOR_EACH_ACK
    packet_bytes: int = PACKET_BYTES

    def __len__(self) -> int:
        return len(self.messages)


def cut(sections: Sequence[bytes], labels: Sequence[str] = (),
        packet_bytes: int = PACKET_BYTES) -> list[Packet]:
    """The sections laid end to end and cut into packets.

    >>> [p.sections_ended for p in cut([b"ab", b"cd"], packet_bytes=3)]
    [1, 1]

    Three bytes per packet and two sections of two: the first packet
    takes `ab` and `c`, so section one ends in it; section two ends in
    the second packet. Which is the whole rule in one line.
    """
    if packet_bytes < 1:
        raise ValueError(f"packet size {packet_bytes} makes no sense")

    packets: list[Packet] = []
    data = bytearray()
    ended = 0
    label = ""

    for index, section in enumerate(sections):
        for byte in section:
            # **Closed only when the next byte arrives**, never when it
            # becomes full. That is what puts a section ending exactly on
            # a packet boundary into that packet rather than the next.
            if len(data) == packet_bytes:
                packets.append(Packet(bytes(data), ended, label))
                data, ended, label = bytearray(), 0, ""
            data.append(byte)
        ended += 1
        if index < len(labels):
            label = f"{label}, {labels[index]}" if label else labels[index]

    if data:
        packets.append(Packet(bytes(data), ended, label))
    return packets


def frame(packet: Packet, is_first: bool, is_last: bool, slot: int) -> list[int]:
    """One packet as the SysEx message the synth accepts.

    >>> frame(Packet(b"", 0, ""), is_first=False, is_last=True, slot=0)[:4]
    [240, 51, 120, 6]

    Every value returned is a legal MIDI byte, `F0` and `F7` included:
    the header cannot exceed 0x7F because `cc` is five bits and the slot
    two, and the payload comes from `to_midi_bytes`.
    """
    if slot not in SLOTS:
        raise ValueError(f"slot {slot} is not one of {SLOTS}")

    cc = BULK_UPLOAD | (1 if is_first else 0) | (2 if is_last else 0)
    header = ((cc & 0x1F) << 2) | (slot & 0x03)
    command_pid = COMMAND_BIT | (packet.sections_ended & 0x3F)

    message = [SYSEX_START, CLAVIA, header, NORD_MODULAR, command_pid]
    message.extend(to_midi_bytes(packet.data))
    # **`F0` in, `F7` out.** The sum runs over everything written so far
    # and stops before the checksum itself; the closing byte is appended
    # afterwards and is not part of it (`UploadPacketizer.cpp:78-83`).
    message.append(sum(message) % 128)
    message.append(SYSEX_END)
    return message


def plan_packets(sections: Iterable[bytes], slot: int = 0,
                 labels: Sequence[str] = (),
                 packet_bytes: int = PACKET_BYTES,
                 policy: AckPolicy = WAIT_FOR_EACH_ACK) -> Transfer:
    """Sections in, a complete transfer out.

    A patch with no bytes at all would produce no packets, and a transfer
    of nothing is a caller's mistake rather than an empty success - the
    synth would be left waiting for a `last` packet that never comes.
    """
    packets = cut(list(sections), labels, packet_bytes)
    if not packets:
        raise ValueError("nothing to send: the sections are all empty")

    last = len(packets) - 1
    messages = tuple(
        tuple(frame(packet, index == 0, index == last, slot))
        for index, packet in enumerate(packets)
    )
    return Transfer(messages=messages, packets=tuple(packets), slot=slot,
                    policy=policy, packet_bytes=packet_bytes)


#: The packet the closing message carries: no bytes at all and no section
#: endings. NME builds the same thing as a default-constructed `Packet`
#: (`UploadPacketizer.cpp:89`); naming it here keeps the one property that
#: matters - that it is *empty* - in sight instead of inside a call.
CLOSE_PACKET = Packet(data=b"", sections_ended=0, label="")


def close_transfer(slot: int = 0) -> list[int]:
    """The empty `last` packet that gets a parked synth talking again.

    >>> [f"{b:02x}" for b in close_transfer(0)]
    ['f0', '33', '78', '06', '40', '61', 'f7']

    Seven bytes, and the payload really is absent rather than zero: an
    empty `data` gives `to_midi_bytes` nothing to pack, so no data byte
    is emitted at all - which is why the message is `F0 33 hh 06 40 cs
    F7` and not eight bytes with a `00` in the middle.

    It is an ordinary frame with `first` clear and `last` set, so it
    carries a real checksum like every other packet
    (`UploadPacketizer.cpp:87-91`). Whether the synth *reads* that
    checksum or only looks at the `last` flag is not known here - it is
    the first open question in the letter to Javier of 2026-08-20. A
    correct sum is right either way, which is why this goes through
    `frame` rather than shipping seven hard-coded bytes.
    """
    return frame(CLOSE_PACKET, is_first=False, is_last=True, slot=slot)


def is_closing_packet(message) -> bool:
    """Is this the empty `last` packet, for whichever slot?

    >>> is_closing_packet(close_transfer(2))
    True
    >>> is_closing_packet(close_transfer(2)[:-1] + [0x00, SYSEX_END])
    False

    **Recognised by its bytes, not announced by the caller.** The
    alternative was a second argument to `send`, and `send` is the seam
    `run_transfer` was built around: `Callable[[list[int]], object]`, one
    argument, three implementations. Widening it for one caller's benefit
    would put the knowledge "this one is the closing packet" into every
    sender that will ever exist.

    It cannot collide with a real packet. The closing packet is seven
    bytes because its payload is genuinely absent, and `cut` never
    produces an empty packet - every regular packet carries at least one
    data byte, so the shortest real `last` packet is eight bytes long.

    `PortSender` uses it for one thing: not waiting for an ACK after it
    (the reasoning is there).
    """
    message = list(message)
    if len(message) != 7 or message[0] != SYSEX_START:
        return False
    if message[1] != CLAVIA or message[3] != NORD_MODULAR:
        return False
    return message == close_transfer(message[2] & 0x03)


@dataclass(frozen=True)
class TransferOutcome:
    """How a transfer ended, and whether the synth was left free."""

    #: Messages handed to the sender, the closing packet included.
    sent: int
    #: The `last`-flagged regular packet went out. The synth is free and
    #: no closing packet is owed.
    completed: bool
    #: An extra closing packet was built and handed to the sender.
    closed: bool
    reason: str
    #: The closing packet's bytes, for a report or a log line.
    close_message: tuple[int, ...] | None = None
    #: The sender refused the closing packet too. Recorded rather than
    #: raised: it must never displace whatever ended the transfer.
    close_error: str | None = None

    @property
    def synth_left_parked(self) -> bool:
        """The one question worth asking afterwards.

        True only if neither route freed the synth - the transfer did not
        finish *and* the closing packet could not be handed over either.
        """
        return not self.completed and not self.closed


class InterruptGuard:
    """Ctrl+C noted, not obeyed on the spot.

    **Public since Aufgabe 84**, because there is a second caller: the
    167-byte probe in `cli/probe_reject.py` owes the same closing packet
    to the same instrument and must not be torn apart mid-packet either.
    A private copy there would have been the same code with the same
    reasoning and one place to forget it.

    Python's default handler raises `KeyboardInterrupt` wherever the
    interpreter happens to stand, which during a transfer is somewhere
    inside the sender - mid-packet. `finally` would still send the
    closing packet, but it would follow half a torn packet, and a second
    Ctrl+C arriving while that closing packet is on its way would tear
    that one too. So the handler only sets a flag and the loop reads it
    *between* packets, where stopping is clean. This is the SIGINT
    handling Javier asks for alongside try/finally (Abschnitt 57.4); a
    long upload is precisely where an impatient Ctrl+C lands.

    Outside the main thread Python refuses to install a handler. That is
    not an error here: the transfer still runs and `finally` still
    closes it, only the tidy stop between packets is unavailable.
    """

    def __init__(self) -> None:
        self.requested = False
        self.armed = False
        self._previous = None

    def __enter__(self) -> InterruptGuard:
        try:
            self._previous = signal.getsignal(signal.SIGINT)
            signal.signal(signal.SIGINT, self._note)
        except (ValueError, OSError):
            self.armed = False
        else:
            self.armed = True
        return self

    def _note(self, signum: int, frame_: object) -> None:
        self.requested = True

    def __exit__(self, *exc_info: object) -> bool:
        # **Restored even when the transfer blew up.** A command that
        # left its own handler installed would make the next Ctrl+C in
        # the same process do nothing at all.
        if self.armed:
            signal.signal(signal.SIGINT, self._previous)
        return False


def run_transfer(transfer: Transfer,
                 send: Callable[[list[int]], object]) -> TransferOutcome:
    """Hand a transfer's messages to `send`, and never leave the synth parked.

    `send` is whatever puts bytes on the wire; nothing here opens a port,
    and A6 owns that end. Every exit runs through the same `finally`:

    * **finished** - the `last`-flagged packet went out, so the synth is
      already free and *no* closing packet follows. NME does the same and
      the reason is not thrift: an extra empty `last` packet is a second
      transfer terminator for a transfer that already ended.
    * **exception** - the closing packet goes out, then the exception
      carries on. Swallowing it would report a failed upload as a
      success. Since Aufgabe 83 this is also how a failed wait for an
      ACK arrives here: `sender.AckTimeout` and `sender.UploadRejected`
      raise for exactly this reason, because a `finally` is the only
      thing that sends the closing packet.
    * **Ctrl+C** - the loop stops at the next packet boundary and the
      closing packet goes out. This returns normally, with `reason`
      saying so, because who should die of an interrupt is the caller's
      decision, not this function's.

    A transfer that never sent anything still gets a closing packet. The
    synth is most likely not parked in that case, but the packet is
    harmless where it is unnecessary and the alternative is guessing how
    far the first packet got.
    """
    total = len(transfer.messages)
    sent = 0
    completed = False
    reason = "complete"
    close_message: tuple[int, ...] | None = None
    close_error: str | None = None

    with InterruptGuard() as guard:
        try:
            for index, message in enumerate(transfer.messages):
                if guard.requested:
                    reason = f"interrupted by Ctrl+C after {sent} of {total}"
                    break
                send(list(message))
                sent += 1
                # Set *after* the sender took it: if `send` raised on the
                # final packet we do not know the synth saw it, and a
                # closing packet too many beats a synth left deaf.
                if index == total - 1:
                    completed = True
        finally:
            if not completed:
                close_message = tuple(close_transfer(transfer.slot))
                try:
                    send(list(close_message))
                except Exception as exc:  # noqa: BLE001 - see below
                    # Deliberately broad and deliberately not re-raised.
                    # This runs inside `finally`; an exception escaping
                    # here would replace the real cause of the failure
                    # with a follow-on symptom.
                    close_error = f"{type(exc).__name__}: {exc}"
                else:
                    sent += 1

    return TransferOutcome(
        sent=sent, completed=completed,
        closed=close_message is not None and close_error is None,
        reason=reason, close_message=close_message, close_error=close_error,
    )
