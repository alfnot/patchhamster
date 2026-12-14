"""Reading what the synth says back - the half of A6 that was missing.

`WAIT_FOR_EACH_ACK` has been the default policy since A5.3 and has never
been executable: `PortSender` refuses it unless it is handed something
that can read an ACK, and until now nothing could. This is that
something, and Aufgabe 83, Teil 1 is what it is built on
(`doku/ack-befund-aufgabe83.md`, with every citation into Javier
Melgar's NME at file and line).

**What an ACK proves, and what it does not.** It carries no packet
number, and NME assigns none - it counts. The whole of its packet
bookkeeping is one line, `ConnectionManager.cpp:1155`:

    uploadPacketIndex++;

So an ACK proves *one of my packets was answered*, never *this packet
arrived*. Nothing here pretends otherwise: the reader below hands back
one event per wait and counts nothing against a packet number. Unlike
NME it also never *skips* a packet over it - `run_transfer` walks its own
list, so an ACK too many costs pacing and not a section of the patch
(83.1, the "ein ACK zuviel" row).

**Three outcomes, not two.** A packet the synth dislikes is answered on a
different channel entirely: an `NMInfo` (`cc = 0x14`) with `sc = 0x7e`,
which `NmProtocol::dispatchMessage` sends down another branch long before
any field is compared (`NmProtocol.cpp:113-160`). A reader that watched
only for ACKs would sit out the full timeout on a packet that was
answered in 60 ms, and would then report "no answer" where there was one
that said what was wrong. So `read_rejection` is not a nicety; it is the
second half of the same question.

**The `type` field is deliberately not checked. That is an open
question, not an oversight.** What `type` an *upload* ACK carries is
written down nowhere, because NME never reads it: `onAckReceived` looks
at `msg.type` only for `0x38` and `0x13/0x15`, and the upload branch
takes any value at all (`ConnectionManager.cpp:1147-1163`). A check
against a guessed value would throw away valid ACKs and would look
exactly like a broken instrument while doing it - the transfer would die
of a timeout with a perfectly good answer sitting in the queue. The two
errors do not cost the same: accepting a foreign ACK-shaped frame costs
one mis-paced packet, refusing a real ACK costs the transfer. **To be
answered at the device, from a capture of one upload ACK** (83.7,
Punkt 2). Until then this reads the three fields and judges none of them.

The price is stated rather than hidden: an `ACK type=0x38`
(`PatchLoadResponse`) arrives when somebody loads a patch from the front
panel, and here it counts as an answer. That is NME's hole too
(83.8) - there it *skips a packet*, here it only shortens one wait.

**No checksum is checked either, for the same kind of reason.** NME
verifies none on any incoming frame: `checksumPresent` (`SysExCodec.h:46`)
is declared once and never set anywhere in the tree. Whether the G1 even
appends one to an ACK is inferred and not established (83.1). A check
against a sum this project has never seen would be a check against a
guess.

**Everything else on the wire is ignored, and never counted.** The G1 is
talkative (57.4): `Lights`, `Meters`, `VoiceCount`, `KnobChange` are all
`cc = 0x14` with other subcommands, a panel parameter change is
`cc = 0x13`, and our own packets coming back on a loopback port are
`cc = 0x1c-0x1f`. None of them can be read as an ACK, which is why this
reader does not need the `sender` check that `detect.evidence` needs.

**A frame that cannot answer the question is not an answer.** NME's
`AckMessage::decode` returns its *default* fields for a short payload and
reports no error, so the five-byte stub `F0 33 58 06 F7` decodes as a
valid ACK with `pid1 = type = pid2 = 0` and counts a packet forward
(83.1, generated in `tests/reference/nme_ack/ack_probe.txt`). It is the
same trap as `IAmMessage::decode` (101.2), and it is a property of NME's
decoders rather than a one-off. Here a frame without the three fields
returns `None` and is ignored - never accepted, never fatal.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass

from g1patchhamster.midi.detect import NM_INFO, is_nord_frame
from g1patchhamster.midi.sender import AckTimeout, UploadRejected

#: `NmCmd::Ack` (`NmMessages.h:16`). The header byte for slot 0..3 is
#: `58 59 5A 5B`, generated in `tests/reference/nme_ack/ack_probe.txt`.
ACK = 0x16

#: The subcommand that turns an NMInfo into a refusal
#: (`ConnectionManager.cpp:1824`). It is not an ACK type and never was.
ERROR_SUBCOMMAND = 0x7E

#: The smallest ACK payload that carries all three fields
#: (`ACK := 0:1 pid1:7 0:1 type:7 0:1 pid2:7`, `NmMessages.cpp:76`).
#: Below it NME hands back zeros and calls them fields; here it is a
#: frame that says nothing.
ACK_PAYLOAD_FIELDS = 3

#: `synthErrorName`, `ConnectionManager.cpp:64-73`, complete - it is the
#: only table of these codes in the tree, and **it names no source for a
#: single one of them.**
#:
#: **Three of the four have now been measured against the instrument, and
#: all three measurements contradict the text.** Each text is therefore
#: kept exactly as NME writes it, with what was measured in brackets
#: behind it - the wording stays readable, the reading does not. What the
#: G1 sends is a number; what these words mean is unknown.
#:
#: **Code 4**: the synth answers `checksum error` to a packet whose
#: checksum is fine but which is longer than 166 payload bytes (Javier
#: Melgar's Punkt 2, Abschnitt 57.2).
#:
#: **Code 5**: three runs of one session on 2026-08-25, no restart
#: between them, the front panel untouched on slot 1. Run B took the slot
#: into focus first - `SlotActivated` got an ACK of its own, the G1
#: reported its own mask back, and the target slot's light stayed on -
#: and `code=5` came anyway, 6.2 ms after the closing packet. What
#: separates the runs is not the focus but whether a **data packet** went
#: out before the closing packet: without one, code 3; with one, code 5
#: (Abschnitt 115.1).
#:
#: **Code 3**: measured in run C, where nothing but the closing packet
#: was ever sent - no patch message anywhere in the run for a
#: `patch message warning` to be about.
#:
#: **Codes 3 and 6 call themselves non-fatal and end the upload anyway**,
#: here as in NME: `ConnectionManager.cpp:1824` asks only for `sc == 0x7e`
#: and never looks at the code. Nobody has established that this is right;
#: what is established is that a warning in the middle of a bulk transfer
#: leaves the receiver in a state nobody here can describe.
SYNTH_ERRORS: dict[int, str] = {
    3: "NME: 'non-fatal patch message warning' "
       "(115.1: no patch message was in that run)",
    4: "checksum error (57.2: the packet was too long, the sum was fine)",
    5: "NME: 'no slot focused' (115.1: measured with the slot in focus)",
    6: "NME: 'non-fatal patch message warning' (never seen here)",
}


@dataclass(frozen=True)
class Ack:
    """The three fields of an ACK, and the slot nobody reads.

    `pid1` and `pid2` are **patch** identifiers, not packet numbers: NME
    writes `pid1` into `slotPatchIds[uploadSlot]`
    (`ConnectionManager.cpp:1151`), the same number that comes back from a
    patch request and travels in every `ParameterChangeMessage`. Over the
    19 packets of one upload it is the *same* value.

    **What the instrument actually sent, four ACKs so far** (115.6b) - and
    it does not look like one patch identifier written twice:

        23.08.  data packet, slot 3      pid1=0  pid2=3
        25.08.  run A, data packet, slot 3   pid1=1  pid2=4
        25.08.  run B, data packet, slot 3   pid1=2  pid2=5
        25.08.  run B, SlotActivated, slot 0 pid1=0  pid2=0

    `pid1` counts up by one per data packet within a session; `pid2` sits
    a constant 3 above it. **Three is also the slot every one of those
    uploads went to**, and no run has yet used a different slot, so
    `pid2 = pid1 + 3` and `pid2 = pid1 + slot` are the same sentence here.
    One run into another slot separates them. Until then this is four
    numbers, not a rule.
    """

    pid1: int
    #: Kept, printed, and **not** compared - see the module docstring.
    ack_type: int
    pid2: int
    #: The slot from the header byte. NME never looks at it
    #: (`dispatchMessage` passes only the payload on,
    #: `NmProtocol.cpp:136`); it is carried here because it would be a
    #: second way to tell an upload ACK from a foreign one, if it turns
    #: out to be set (83.7, Punkt 7 - unmeasured).
    slot: int
    message: tuple[int, ...]

    def __str__(self) -> str:
        return (f"ACK pid1={self.pid1} type=0x{self.ack_type:02X} "
                f"pid2={self.pid2} slot={self.slot}")


@dataclass(frozen=True)
class Rejection:
    """`NMInfo sc=0x7e`: the synth says no, on its own channel."""

    #: `None` when the frame carries no data byte at all. NME arrives at
    #: `-1` there (`ConnectionManager.cpp:1826`, `msg.data` empty), which
    #: is the same statement with a number in front of it.
    code: int | None
    slot: int
    message: tuple[int, ...]

    @property
    def text(self) -> str:
        return SYNTH_ERRORS.get(self.code, "unknown")  # type: ignore[arg-type]

    def __str__(self) -> str:
        code = "none" if self.code is None else str(self.code)
        return f"sc=0x7e code={code} ({self.text})"


def _command(message) -> int:
    """`cc`, the five bits above the slot in the header byte."""
    return (message[2] >> 2) & 0x1F


def read_ack(message) -> Ack | None:
    """The ACK's three fields, or `None` if the frame does not have them.

    >>> frame = [0xF0, 0x33, 0x58, 0x06, 27, 0x7F, 27, 0x36, 0xF7]
    >>> ack = read_ack(frame)
    >>> ack.pid1, ack.ack_type, ack.pid2, ack.slot
    (27, 127, 27, 0)
    >>> ack.message == tuple(frame)
    True
    >>> read_ack([0xF0, 0x33, 0x58, 0x06, 0xF7]) is None
    True

    **The two 27s are Javier's encoder, not a G1's answer**: they are
    the patch id in `tests/reference/nme_ack/ack_probe.txt`, and the one
    upload ACK this project has ever measured read `pid1=0, pid2=3`
    (`F0 33 5B 06 00 7F 03 F7`, 105.3). Nothing here compares either
    field, so the difference costs nothing - it is written down so that
    nobody reads the line as a captured answer.

    The last line is the stub trap, and it is why this function exists
    rather than a two-line inline check: NME decodes those five bytes into
    a valid ACK and counts a packet forward (83.1).

    The payload is the frame without `F0 33 <header> 06` and without `F7`
    (`SysExCodec.cpp:32-60`). A checksum, if the G1 sends one, sits at the
    end of it and is neither stripped nor checked - NME does neither
    either, and the probe shows where it lands: a nine-byte ACK gives
    `payload=4` with the sum in `AckMessage::payload`.
    """
    if not is_nord_frame(message):
        return None
    if _command(message) != ACK:
        return None
    payload = message[4:-1]
    if len(payload) < ACK_PAYLOAD_FIELDS:
        return None
    return Ack(pid1=payload[0], ack_type=payload[1], pid2=payload[2],
               slot=message[2] & 0x03, message=tuple(message))


def read_rejection(message) -> Rejection | None:
    """The refusal in an `NMInfo sc=0x7e`, or `None` for anything else.

    >>> frame = [0xF0, 0x33, 0x50, 0x06, 0, 0x7E, 4, 0x7B, 0xF7]
    >>> refusal = read_rejection(frame)
    >>> refusal.code, refusal.slot
    (4, 0)
    >>> refusal.message == tuple(frame)
    True

    The layout is `pid, sc, data..., checksum` (`NmMessages.cpp:130-145`),
    so the error code is the first data byte - `msg.data[0]` where NME
    reads it (`ConnectionManager.cpp:1826`).

    **Three payload bytes are the minimum**, as in NME
    (`NMInfoMessage::decode`, `NmMessages.cpp:131-133`): `pid`, `sc` and
    one more. With exactly three there is no way to tell a code from a
    checksum, and NME resolves that by reading no code at all - so does
    this, and says `None` rather than inventing a 4 out of a checksum
    that happens to be 4.
    """
    if not is_nord_frame(message):
        return None
    if _command(message) != NM_INFO:
        return None
    payload = message[4:-1]
    if len(payload) < 3 or payload[1] != ERROR_SUBCOMMAND:
        return None
    code = payload[2] if len(payload) >= 4 else None
    return Rejection(code=code, slot=message[2] & 0x03, message=tuple(message))


#: How often to look at the queue while waiting, in seconds.
#:
#: One millisecond, not the 10 ms `detect.listen` uses. The round trip
#: this waits for is around 66 ms for a full packet (63.04 ms of line time
#: plus 2.88 ms for the ACK, 83.6), so a 10 ms poll would add up to 10 ms
#: to every one of 19 packets - a fifth of a second of pure looking. At
#: 1 ms it is 19 ms, and the loop still yields, which is the thing
#: Aufgabe 75 measured as mattering (`MINIMUM_GAP_MS`).
POLL_S = 0.001


class AckReader:
    """Collects frames from the input port; hands out one answer per wait.

    Two halves that run on different threads. `on_message` is called by
    the MIDI backend - a reader thread with `python-rtmidi`, the calling
    thread with `midi/fake.py` - and only appends. `__call__` is what
    `PortSender` waits in, and only pops. `collections.deque` is what
    makes that safe without a lock: `append` and `popleft` are single
    operations.

    `clock` and `sleep` are injected for the same reason as in
    `detect.listen`: a test must be able to run a five second timeout out
    without spending five seconds.
    """

    def __init__(self, *, clock=time.monotonic, sleep=time.sleep,
                 poll_s: float = POLL_S) -> None:
        self._events: deque[Ack | Rejection] = deque()
        self._clock = clock
        self._sleep = sleep
        self._poll_s = poll_s
        #: Frames the port delivered, of any kind at all.
        self.heard = 0
        #: Frames that were neither an ACK nor a refusal - the idle
        #: stream, panel traffic, our own echo, a stub. Counted rather
        #: than dropped silently, because "the G1 said nothing" and "the
        #: G1 said plenty, none of it an answer" are two different
        #: diagnoses and the second one is the interesting one.
        self.ignored = 0
        #: ACKs handed to a caller.
        self.acknowledged = 0
        self.last: Ack | None = None

    def on_message(self, message) -> None:
        """Take one frame from the port. Called from the reader's thread."""
        self.heard += 1
        event = read_ack(message)
        if event is None:
            event = read_rejection(message)
        if event is None:
            self.ignored += 1
            return
        self._events.append(event)

    def __call__(self, timeout_ms: int) -> Ack:
        """Wait for the next answer. **Raises on the two bad ones.**

        Raising rather than returning a verdict is what makes the closing
        packet happen: `run_transfer` sends it from a `finally`, and a
        `finally` is only reached by an exception, a `break` or the end of
        the loop (`packets.py:535-547`). A reader that returned `False`
        here would leave the synth parked in bulk-receive state, which is
        the one outcome all of A5.3 exists to prevent.
        """
        deadline = self._clock() + timeout_ms / 1000.0
        while True:
            # The queue first, the clock second: a frame that is already
            # in hand is an answer even if the deadline has just passed,
            # and a zero timeout with an answer waiting must not fail.
            while self._events:
                event = self._events.popleft()
                if isinstance(event, Rejection):
                    raise UploadRejected(
                        f"the synth refused the packet: {event}. This came "
                        "back as an NMInfo and not as an ACK - two channels, "
                        "not two values of one field (83.4). Nothing is "
                        "retried: NME has no retry for an upload packet "
                        "either, and a packet the synth said no to is not a "
                        "packet that got lost.",
                        rejection=event,
                    )
                self.acknowledged += 1
                self.last = event
                return event
            if self._clock() >= deadline:
                raise AckTimeout(
                    f"no answer within {timeout_ms} ms. That limit is NME's "
                    "own for an upload ACK (`uploadAckTimeoutMs`, "
                    "`ConnectionManager.h:331`) and about 75 times the "
                    "66 ms a full packet and its ACK need on the wire "
                    f"(83.6). {self.heard} frames arrived on the input port "
                    f"in all, {self.ignored} of them neither ACK nor "
                    "refusal. A G1 that is parked in bulk-receive state is "
                    "silent on every channel (57.3/57.4), and so is one on "
                    "another cable."
                )
            self._sleep(self._poll_s)
