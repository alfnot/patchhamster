"""A MIDI backend without MIDI, so the tests can run anywhere.

Same idea as `hardware/fake.py`: the real implementation talks to
something that is not always there, so the interface gets a second
implementation that always is. Half of what A6 has to be tested for is
what happens when things go *wrong* - an ambiguous port name, a port that
vanishes mid-transfer, a G1 that says nothing - and none of those can be
arranged on demand with real hardware.

It mimics measured behaviour, not sensible behaviour, where the two
differ. In particular `FakeInput` delivers to the callback from the
calling thread rather than from a reader thread: what is being tested is
what the detector does with the bytes, and a real thread would add a race
to every test that has nothing to do with the question.

**`FakeG1` is the one thing here that is not measured, and it says so.**
Since Aufgabe 83 a backend can answer what is sent to it, which is what
makes the ACK path testable at all. What it answers is NME's *model* of a
G1 - one ACK per bulk packet, strictly alternating
(`ConnectionManager.cpp:679-699`, `:1159-1163`) - and nothing in this
project has ever seen a real one. Where the model is silent, the fake
takes the pessimistic side and says so at the option: it does not answer
the closing packet by default, because whether the instrument does is the
seventh open question of 83.7.
"""

from __future__ import annotations

from g1patchhamster.midi.ports import MidiUnavailable, SequencerFull
from g1patchhamster.sysex.midi7 import from_midi_bytes, to_midi_bytes
from g1patchhamster.sysex.packets import is_closing_packet


class FakeOutput:
    """An opened output port that keeps what it was given."""

    def __init__(self, name: str, fail_after: int | None = None,
                 on_sent=None) -> None:
        self.name = name
        self.messages: list[tuple[int, ...]] = []
        self.closed = False
        self._fail_after = fail_after
        self._on_sent = on_sent

    def send(self, message: list[int]) -> None:
        if self.closed:
            raise OSError(f"port {self.name!r} is closed")
        if self._fail_after is not None and len(self.messages) >= self._fail_after:
            # The port going away mid-transfer: the case that leaves a
            # synth parked, and the reason `run_transfer` has a `finally`.
            raise OSError(f"port {self.name!r} went away")
        self.messages.append(tuple(message))
        if self._on_sent is not None:
            # **After the port took it, not before.** A device that
            # answered a packet the port refused would be a device that
            # cannot exist, and the failing-port tests would stop testing
            # anything.
            self._on_sent(list(message))

    def close(self) -> None:
        self.closed = True

    def __enter__(self) -> FakeOutput:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        self.close()
        return False


class FakeInput:
    """An opened input port that replays a prepared list of frames."""

    def __init__(self, name: str, frames, on_message, on_loss=None) -> None:
        self.name = name
        self.closed = False
        self._on_message = on_message
        self._on_loss = on_loss
        #: Nothing is ever dropped here - see `FakeBackend.open_input`.
        self.lost = 0
        for frame in frames:
            on_message(list(frame))

    def events_lost(self) -> int:
        """Always zero. The counterpart of `ports._RtMidiInput`'s."""
        return self.lost

    def close(self) -> None:
        self.closed = True
        if self._on_loss is not None:
            self._on_loss(self.lost)

    def deliver(self, message) -> None:
        """Hand the reader one more frame after it was opened."""
        self._on_message(list(message))

    def __enter__(self) -> FakeInput:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        self.close()
        return False


#: `NmCmd::Ack`, and NME's two upload commands. Repeated here rather than
#: imported so that the fake does not drag the reader it is used to test
#: into its own imports - `ack.py` reads `detect.py`, `detect.py` reads
#: `sender.py`, and a fake that joined that chain would be a fake nobody
#: could import from inside it.
ACK_COMMAND = 0x16
NM_INFO_COMMAND = 0x14
IAM_COMMAND = 0x00
BULK_COMMANDS = (0x1C, 0x1D, 0x1E, 0x1F)
#: `NmCmd::PatchHandling` (`NmMessages.h:17`) - what `selectSlot` goes
#: out on. Repeated here for the same reason as the four above.
PATCH_HANDLING_COMMAND = 0x17
#: `sc = RequestPatch` and the `GetPatch Header` pair - the two requests
#: a slot name costs (128.13, 130.5). Repeated from `sysex/slotnamen.py`
#: for the same reason as every constant above.
REQUEST_PATCH_SUB = 0x35
GET_PATCH_SUB = 0x20
GET_HEADER_SUB = 0x28


def _frame(command: int, slot: int, payload, checksum: bool) -> list[int]:
    message = [0xF0, 0x33, ((command & 0x1F) << 2) | (slot & 0x03), 0x06,
               *payload]
    if checksum:
        # The same sum as everywhere else in this protocol: F0 in, F7 out
        # (`UploadPacketizer.cpp:78-83`). Whether the G1 puts one on an
        # ACK is inferred and not established (83.1), which is why it is
        # an argument here and not a fact.
        message.append(sum(message) % 128)
    message.append(0xF7)
    return message


def ack_frame(pid1: int = 27, ack_type: int = 0x7F, pid2: int = 27, *,
              slot: int = 0, checksum: bool = True) -> list[int]:
    """One ACK, built the way `SysEx::encode` builds one.

    >>> " ".join(f"{b:02X}" for b in ack_frame())
    'F0 33 58 06 1B 7F 1B 36 F7'

    Those nine bytes are the ones generated from Javier's own encoder in
    `tests/reference/nme_ack/ack_probe.txt`, so this builder is checked
    against his code and not against an idea of it.

    **`ack_type` defaults to 0x7F and that is a placeholder**, not a
    finding: what an upload ACK really carries is unknown, because NME
    never reads the field (83.7, Punkt 2). Nothing in this project
    compares it - see `ack.py`.
    """
    return _frame(ACK_COMMAND, slot, [pid1, ack_type, pid2], checksum)


#: The fields the G1 at the development machine answered with, as
#: **NME decoded them** - `sender 1`, Version 3.03, Seriennummer 27,
#: deviceId 1 (Abschnitt 96.2).
#:
#: **The raw bytes of that answer no longer exist** (101.7: the capture
#: lived under `messungen/`, which is in `.gitignore`), so this frame is
#: assembled *from the decoding* rather than copied from the wire. That
#: is exactly the circle Messung 1 exists to break: whether the two
#: seven-bit halves of the serial number are in this order is the open
#: question, and a fake built from our own reading cannot answer it. It
#: reproduces what we believe, which is enough to test the tool and not
#: enough to confirm the belief.
IAM_ANSWER = (1, 3, 3, 0, 0, 27, 1)


def iam_answer_frame(payload=IAM_ANSWER, *, slot: int = 0,
                     checksum: bool = False) -> list[int]:
    """What a G1 is believed to answer an `IAm` request with.

    >>> " ".join(f"{b:02X}" for b in iam_answer_frame())
    'F0 33 00 06 01 03 03 00 00 1B 01 F7'

    `checksum=False` by default because the request carries none either -
    PDL2 specifies none for this message (`NmMessages.cpp:8`,
    `ConnectionManager.cpp:220`) - and because whether the *answer* has
    one is unknown. `detect.read_iam` reads the first seven payload bytes
    and ignores anything after them, so both cases are meant to work;
    `checksum=True` is here so a test can say so.
    """
    return _frame(IAM_COMMAND, slot, list(payload), checksum)


def rejection_frame(code: int | None = 4, *, pid: int = 0, slot: int = 0,
                    checksum: bool = True) -> list[int]:
    """`NMInfo sc=0x7e`: the refusal, on the channel it really uses.

    >>> " ".join(f"{b:02X}" for b in rejection_frame())
    'F0 33 50 06 00 7E 04 7B F7'

    `code=None` builds the frame without a data byte at all - the case
    where NME reads `-1` and `ack.read_rejection` reads `None`.
    """
    data = [] if code is None else [code]
    return _frame(NM_INFO_COMMAND, slot, [pid, 0x7E, *data], checksum)


def slot_activated_frame(slot: int = 3, *, pid: int = 0,
                         header_slot: int = 0) -> list[int]:
    """`SlotActivated` **as the G1 sends it**, not as we send it.

    >>> " ".join(f"{b:02X}" for b in slot_activated_frame(3))
    'F0 33 50 06 00 09 03 05 F7'

    Those nine bytes are copied off the wire, which makes this the one
    builder in this file that is not a model: they are line 29 of
    `tests/reference/g1_iam/iam-aktiv-20260823-092049-raw.txt`, one of
    eight such frames the G1 sent when its buffered front-panel presses
    came out (Aufgabe 86, Nebenfund).

    Note the two differences from our own frame: `cc = 0x14` (`NMInfo`)
    rather than `0x17`, and `pid = 0` rather than `0x41`. The synth
    reports; it does not command.
    """
    return _frame(NM_INFO_COMMAND, header_slot, [pid, 0x09, slot], True)


#: The ten payload bytes between the section type and the `PatchName2`
#: marker of the one fully measured header answer (slot A, `EnhancDX`,
#: `doku/messung-aufgabe192/ap1-name-a-header-…-raw.txt`). What they
#: mean is unknown; the measured slot-C answer carries *different*
#: values there, so they depend on the patch. The fake replays the
#: slot-A values for every patch, which is a model and says so.
HEADER_MIDDLE = bytes.fromhex("01 fc 07 f0 80 7e 7d 02 fe e5")


def state_ack_frame(pid: int, *, slot: int = 0) -> list[int]:
    """The ACK a `RequestPatch` earns, as the G1 sent it nine times.

    >>> " ".join(f"{b:02X}" for b in state_ack_frame(0))
    'F0 33 58 06 00 36 00 37 F7'

    Those nine bytes are the measured answer for an empty slot A
    (`doku/messung-aufgabe209/README.md`); with `pid=1` and `slot=3` it
    is the measured answer for the uploaded slot D. In every measured
    frame byte 5 and byte 7 carry the same value - modelled as equal
    here; whether they can differ is unmeasured.
    """
    return ack_frame(pid, 0x36, pid, slot=slot)


def patch_header_frame(slot: int, pid: int, name: str) -> list[int]:
    """The one-section answer to `GetPatch Header`, shaped as measured.

    Envelope as both measured answers had it: `cc = 0x1E`, the slot in
    the header byte, the bare `pid` at byte 5, a valid checksum. The
    payload is the slot-A middle (`HEADER_MIDDLE`) with the asked-for
    name behind the `PatchName2` marker: a name shorter than 16
    characters gets one `0x00` behind it (measured for `EnhancDX`), a
    16-character name gets nothing (measured for `GXGlocks_origina`),
    and a longer one is the test's bug, not something to cut quietly.
    """
    encoded = name.encode("latin-1")
    if len(encoded) > 16:
        raise ValueError(f"a G1 name has at most 16 characters: {name!r}")
    if len(encoded) < 16:
        encoded += b"\x00"
    raw = bytes([33]) + HEADER_MIDDLE + bytes([39]) + encoded
    message = [0xF0, 0x33, ((0x1E & 0x1F) << 2) | (slot & 0x03), 0x06,
               pid & 0x7F, *to_midi_bytes(raw)]
    message.append(sum(message) % 128)
    message.append(0xF7)
    return message


class FakeG1:
    """Answers bulk-upload packets. NME's model of a G1, not a measurement.

    Hand it to `FakeBackend(answer=...)` and every packet that goes out of
    an opened output port comes back as an ACK on every opened input port.
    That is what NME establishes: one packet, then wait; the next goes out
    of `onAckReceived` (`ConnectionManager.cpp:679-699`, `:1159-1163`).

    The three ways it can misbehave are the three failures 83.7 asks for,
    and they are the reason this class exists rather than a lambda:

    * `silent_from` - answers nothing from that packet on. The ACK
      timeout, at a packet number that is not the first.
    * `reject_at` - answers that packet with `NMInfo sc=0x7e` instead. A
      refusal is **not** an ACK with a bad value in it (83.4).
    * `extra_at` - answers that packet twice. NME skips a packet over
      this (83.1); nothing here may.

    `ack_closing` is off by default: the empty closing packet gets no
    answer, because nobody knows whether the instrument sends one and the
    sender must not depend on it either way (83.7, Punkt 6).

    **Aufgabe 87 adds the three behaviours the three runs have to tell
    apart** (87.6). They are three settings and not one enum, because a
    G1 could do more than one of them and an enum would quietly say it
    cannot:

    * `reject_over` with a data packet over the limit - the refusal
      answers **the data packet**. Run A would then have its answer
      inside the listening window.
    * `reject_closing` - the refusal answers **the closing packet**.
      That is the reading 105.2 arrived at for 2026-08-23, and until
      run C nothing distinguishes it from the first.
    * `silent_from=1` - the G1 answers **nothing**. Then `code=5` was
      never a statement about the upload at all.

    None of the three is a measurement. They are the three readings that
    are open, built so that a tool which cannot separate them fails a
    test here instead of wasting a session at the instrument.
    """

    def __init__(self, *, silent_from: int | None = None,
                 reject_at: int | None = None, code: int = 4,
                 extra_at: int | None = None, ack_closing: bool = False,
                 chatter=(), answers_iam: bool = True,
                 iam_payload=IAM_ANSWER,
                 reject_over: int | None = None,
                 ack_before_reject: bool = False,
                 reject_closing: bool = False,
                 closing_code: int | None = None,
                 answers_slot_focus: bool = False,
                 holds: dict[int, tuple[int, str]] | None = None,
                 state_acks: int = 1,
                 state_silent=(), header_silent=()) -> None:
        self.silent_from = silent_from
        self.reject_at = reject_at
        self.code = code
        self.extra_at = extra_at
        self.ack_closing = ack_closing
        #: Answer an `IAm` request with `IAM_ANSWER`. On by default since
        #: Aufgabe 84 - a fake that stayed silent to the one question this
        #: project asks would be a fake nobody could test the asking
        #: against. `answers_iam=False` is the switched-off instrument.
        self.answers_iam = answers_iam
        self.iam_payload = tuple(iam_payload)
        #: Refuse a bulk packet whose **raw** payload is longer than this
        #: (`PACKET_BYTES` is 166). Javiers Punkt 2, Abschnitt 57.2: a
        #: packet over the limit comes back as `sc=0x7e code=4`, and the
        #: checksum it names is fine.
        self.reject_over = reject_over
        #: **The one thing Messung 2 is about** (103.6). Both orders are
        #: possible and NME does not say which one the instrument uses:
        #:
        #: * `True` - ACK first, refusal after: the ACK is sent **on
        #:   receipt**, before the packet is checked.
        #: * `False` - refusal only: the ACK comes **after the check**,
        #:   and a packet that fails it never gets one.
        #:
        #: A fake that could only do one of them would let a tool that
        #: cannot tell them apart pass its tests.
        self.ack_before_reject = ack_before_reject
        #: **Refuse the empty closing packet** with `NMInfo sc=0x7e`.
        #:
        #: What the G1 answers to a `last` packet with no payload has
        #: never been written down by anybody (86.6, last row of the
        #: open questions), and on 2026-08-23 the only `code=5` this
        #: project has ever seen arrived 87 ms after one. This is that
        #: reading, made testable - not a claim that it is what happens.
        self.reject_closing = reject_closing
        #: The code for that refusal; `code` when not given. Separate,
        #: because a run may want `4` on the data packet and `5` on the
        #: closing one, and one field could not say that.
        self.closing_code = code if closing_code is None else closing_code
        #: Answer `SlotActivated` the way the front panel does
        #: (`slot_activated_frame`). **Off by default**, same rule as
        #: `ack_closing`: whether the G1 replies to it is unmeasured
        #: (86.6, first row), and the pessimistic side is the one to
        #: build against.
        self.answers_slot_focus = answers_slot_focus
        #: What the four slots hold: `{slot: (pid, name)}`. Empty by
        #: default - the state a G1 restarted with the PATCH/LOAD key
        #: held really is in (`doku/messung-aufgabe209/README.md`).
        #: `RequestPatch` on a holding slot is answered with that pid,
        #: on an empty one with `0` - both measured. **That an empty
        #: slot answers `GetPatch Header` with silence is a model, not a
        #: measurement**: `GetPatch` has never been sent to a measured
        #: empty slot, and the pessimistic side is the one to build
        #: against, same rule as `ack_closing`.
        self.holds = dict(holds or {})
        #: How many identical ACKs one `RequestPatch` earns. Measured:
        #: one to five on a single request, byte-identical, and 130.5
        #: says a reader expecting exactly one is wrongly built - this
        #: knob is how a test says that.
        self.state_acks = state_acks
        #: Slots whose `RequestPatch` gets no answer at all - the mute
        #: slot that must not ruin the other three (Aufgabe 211, 2b).
        self.state_silent = set(state_silent)
        #: Slots that ACK but never answer `GetPatch Header` - the case
        #: "claims to hold a patch, cannot name it".
        self.header_silent = set(header_silent)
        #: `RequestPatch` frames seen, and `GetPatch Header` frames seen.
        self.state_requests = 0
        self.header_requests = 0
        #: Bulk packets seen with a raw payload over `reject_over`.
        self.refused = 0
        #: Closing packets seen, of any kind.
        self.closings = 0
        #: `SlotsSelected`/`SlotActivated` frames seen.
        self.focused = 0
        #: `IAm` requests answered.
        self.asked = 0
        #: Frames to mix into the answer stream - the idle Lights/Meters
        #: traffic, an echo, whatever a test wants the reader to have to
        #: ignore. Sent before the ACK, because that is the awkward order.
        self.chatter = list(chatter)
        #: Bulk packets seen, 1-based once it has seen one.
        self.packets = 0

    def __call__(self, message) -> list[list[int]]:
        if len(message) < 5 or message[1] != 0x33:
            return []
        command = (message[2] >> 2) & 0x1F
        if command == IAM_COMMAND:
            # Only a *request* is answered - `sender = 0`, the PC
            # (`NmMessages.h:25`). An answer that answered answers would
            # make two of these talk to each other for ever, and on a
            # loopback port the tool would hear its own question come
            # back as a G1.
            payload = message[4:-1]
            if not self.answers_iam or not payload or payload[0] != 0:
                return []
            self.asked += 1
            return [*self.chatter,
                    iam_answer_frame(self.iam_payload,
                                     slot=message[2] & 0x03)]
        if command == PATCH_HANDLING_COMMAND:
            payload = message[4:-2]
            if len(payload) >= 3 and payload[0] == 0x41 and payload[1] in (
                    0x07, 0x09):
                self.focused += 1
                if self.answers_slot_focus and payload[1] == 0x09:
                    return [*self.chatter,
                            slot_activated_frame(payload[2] & 0x03)]
            if (len(payload) == 2 and payload[0] == 0x41
                    and payload[1] == REQUEST_PATCH_SUB):
                # `RequestPatch`: answered with the state ACK, holding
                # slots with their pid, empty ones with 0 - measured
                # nine times (209, Nachtrag 2). The chatter rides along
                # once; the extra ACKs are byte-identical, as measured.
                slot = message[2] & 0x03
                self.state_requests += 1
                if slot in self.state_silent:
                    return list(self.chatter)
                pid = self.holds[slot][0] if slot in self.holds else 0
                return [*self.chatter,
                        *([state_ack_frame(pid, slot=slot)]
                          * self.state_acks)]
            if (len(payload) == 3 and payload[1] == GET_PATCH_SUB
                    and payload[2] == GET_HEADER_SUB):
                # `GetPatch Header`: one section answer with the name,
                # but only for a slot that holds a patch under exactly
                # the asked-for pid. A wrong pid earning silence is a
                # model; what it really earns is unmeasured.
                slot = message[2] & 0x03
                self.header_requests += 1
                held = self.holds.get(slot)
                if (held is None or slot in self.header_silent
                        or held[0] != payload[0]):
                    return list(self.chatter)
                return [*self.chatter,
                        patch_header_frame(slot, held[0], held[1])]
            return []
        if command not in BULK_COMMANDS:
            return []
        if is_closing_packet(message):
            self.closings += 1
            if self.reject_closing:
                # **Before the `ack_closing` branch below**, because a
                # refusal is not an ACK with a bad value in it (83.4) -
                # a fake that answered both would be describing a
                # channel that does not exist.
                return [*self.chatter,
                        rejection_frame(self.closing_code,
                                        slot=message[2] & 0x03)]
        if self.reject_over is not None and not is_closing_packet(message):
            raw = from_midi_bytes(message[5:-2])
            if len(raw) > self.reject_over:
                self.refused += 1
                slot = message[2] & 0x03
                refusal = rejection_frame(self.code, slot=slot)
                if self.ack_before_reject:
                    return [*self.chatter, ack_frame(slot=slot), refusal]
                return [*self.chatter, refusal]
        # The same test the sender uses to decide not to wait
        # (`packets.is_closing_packet`), so that the two halves of that
        # question cannot drift apart.
        if is_closing_packet(message) and not self.ack_closing:
            return []
        self.packets += 1
        if self.silent_from is not None and self.packets >= self.silent_from:
            return list(self.chatter)
        slot = message[2] & 0x03
        if self.reject_at == self.packets:
            return [*self.chatter, rejection_frame(self.code, slot=slot)]
        answers = [*self.chatter, ack_frame(slot=slot)]
        if self.extra_at == self.packets:
            answers.append(ack_frame(slot=slot))
        return answers


class FakeBackend:
    """Stands in for `RtMidiBackend`.

    `available=False` reproduces the sandbox: `python-rtmidi` present, the
    ALSA sequencer refusing to open. That is not a hypothetical - it is
    what every command in this package does inside the build sandbox, and
    the message it produces is the one a reader will have to act on.

    `answer` is a callable that gets every message an output port
    accepted and returns the frames the device sends back; `FakeG1` above
    is one. Without it the backend is what it always was: a port that
    keeps what it is given and a device that never says anything.
    """

    def __init__(self, outputs=(), inputs=(), *, frames=(),
                 available: bool = True, full: bool = False,
                 fail_after: int | None = None,
                 answer=None) -> None:
        self.outputs = list(outputs)
        self.inputs = list(inputs)
        self.frames = list(frames)
        self.available = available
        #: With `available=False`: the sequencer is there and has no
        #: client left (`SequencerFull`, Aufgabe 424, E3) rather than
        #: missing altogether.
        self.full = full
        self.opened: list[FakeOutput] = []
        self.listened: list[FakeInput] = []
        self._fail_after = fail_after
        self._answer = answer

    def _answered(self, message) -> None:
        if self._answer is None:
            return
        for frame in self._answer(list(message)) or ():
            for port in self.listened:
                # A closed port hears nothing. Without this the fake
                # would deliver into a reader the transfer has already
                # finished with, which no cable does.
                if not port.closed:
                    port.deliver(frame)

    def _check(self) -> None:
        if not self.available and self.full:
            raise SequencerFull(
                "the ALSA sequencer has no client left - all of its places "
                "for programs are taken (FakeBackend: full=True)"
            )
        if not self.available:
            raise MidiUnavailable(
                "the ALSA sequencer would not open (FakeBackend: "
                "available=False) - in a sandbox this usually means "
                "/dev/snd is missing"
            )

    def output_names(self) -> list[str]:
        self._check()
        return list(self.outputs)

    def input_names(self) -> list[str]:
        self._check()
        return list(self.inputs)

    def open_output(self, index: int) -> FakeOutput:
        self._check()
        port = FakeOutput(self.outputs[index], fail_after=self._fail_after,
                          on_sent=self._answered)
        self.opened.append(port)
        return port

    def open_input(self, index: int, on_message,
                   on_loss=None) -> FakeInput:
        """`on_loss` is taken and reported as **zero**, not ignored.

        A fake has no ALSA pool to overrun, and that is the honest
        answer rather than an evasion: nothing was dropped here. Saying
        `None` would mean *unknown* (`ports.input_events_lost`) and
        would make every test read as if the question had not been
        asked (Aufgabe 91).
        """
        self._check()
        port = FakeInput(self.inputs[index], self.frames, on_message,
                         on_loss=on_loss)
        self.listened.append(port)
        return port
