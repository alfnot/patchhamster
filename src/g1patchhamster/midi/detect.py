"""Is a G1 on this port? Answered by asking it, never by the name.

**A name check does not work, and Aufgabe 74 is the reason it is not
here.** The port name belongs to the interface, not to the instrument. On
the development machine the G1 hangs on a port called `USB Uno MIDI
Interface MIDI 1`; the word Nord appears nowhere in it. A name filter
would refuse the one port that is right and would pass any port somebody
named "Nord".

**Until Aufgabe 82 the recognition was passive, and Aufgabe 80 measured
that it decides on the wrong thing** (Abschnitt 96.2). The same switched
on, healthy G1 on the same cable produced 8.2 frames/s of `Lights` with a
patch that moved an LED and **nothing at all, over 315 s**, with a silent
patch in the slot. What the passive test actually asks is what is *in the
slot* - a property that has nothing to do with "is this a G1".

So it asks now. That is the client's decision of 2026-08-22 (Abschnitt
99.3) and it turns a chance event into an answer: an `IAm` **is a reply,
not an announcement** (96.2 corrects 76.1 on this), so waiting for one
without asking is waiting for something that does not come.

**What asking costs, stated plainly**: eight bytes leave the machine
before anything is known about what is on the other end. If that is not a
G1 it gets a short manufacturer SysEx message it cannot act on - the same
argument that lets `unstick` past the gate (88.3): the gate exists to
stop an **upload** on the wrong port, and a request overwrites nothing.
`listen` below is still here, still byte-for-byte silent, and
`g1patchhamster-upload --passive` still reaches it.

Two things a G1 says that nothing else does:

* an **IAm with `sender == 1`**. `sender` is 0 for the PC and 1 for the
  synth (`NmMessages.h:25`, `NmMessages.cpp:19-37`). This is what the
  probe asks for.
* its **idle stream**: `cc == 0x14` (NMInfo) with a subcommand of 0x39
  Lights, 0x3a Meters or 0x05 VoiceCount. Those are exactly the three
  NME suppresses in its own debug log because they arrive constantly
  (`MidiDeviceManager.cpp:120-126`). It is collected while the probe
  waits, because it is free - but after 96.2 it is no longer relied on.

The wire filter is NME's, at `MidiDeviceManager.cpp:105`:
`size < 5 || data[1] != 0x33 || data[3] != 0x06`.

**What this cannot do, stated where it will be read:** a *parked* G1
answers none of this. Stuck in bulk-receive it says nothing at all - no
ACKs, no reply to IAm, not even the idle stream
(`ConnectionManager.cpp:623-628`, Javiers Punkt 3, Abschnitt 57.3/57.4).
The detection is therefore blind exactly when the instrument is broken.
That is why the gate below guards the upload and **not** the unstick
command; the reasoning is in `require_g1`.
"""

from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass

from g1patchhamster import outcomes, weiche
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi.sender import PortSender
from g1patchhamster.sysex.packets import (
    CLAVIA,
    NORD_MODULAR,
    SEND_STRAIGHT_THROUGH,
    SYSEX_END,
    SYSEX_START,
)

#: NME's `NmCmd::IAm` and `NmCmd::NMInfo` (`NmMessages.h:13,15`).
I_AM = 0x00
NM_INFO = 0x14
#: `IAmMessage.sender`: 0 = PC, 1 = synth (`NmMessages.h:25`).
SENDER_PC = 0
SENDER_SYNTH = 1
#: The version the PC puts in its own IAm - **ours, not the synth's**.
#: NME hard-codes 3.3 there (`ConnectionManager.cpp:217-218`), and the
#: 3.3 the G1 answered with in Aufgabe 80 is a different number that
#: happens to be the same.
PROBE_VERSION_HIGH = 3
PROBE_VERSION_LOW = 3
#: The three NMInfo subcommands an idle G1 streams by itself. The names
#: are NME's (`MidiDeviceManager.cpp:123`) and nothing here checks that
#: they are right.
#:
#: **What two of them carry has now been measured** - four front-panel
#: presses on 2026-08-25, one slot at a time, each followed by
#: `probe_iam` (Abschnitt 115.4):
#:
#: `0x05` has **four fields, one per slot, in front-panel order** - the
#: field of the slot in focus is the one that is set:
#:
#:     front panel 1   08 00 00 00        two slots lit  04 00 04 00
#:     front panel 2   00 08 00 00
#:     front panel 3   00 00 08 00
#:     front panel 4   00 00 00 08
#:
#: The position is settled, four of four. **The value is not**: it was 8
#: with one slot lit, 4 and 4 with two, and 1 once, right after a
#: 166-byte packet had been accepted. Eight split into four and four is
#: what NME's name would predict of a voice count; that is a reading, and
#: it is not measured.
#:
#: `0x39` is 16 bytes and carries **the slot in its header byte, not in
#: its payload** - `0x50` through `0x53` follow the slot in focus, and
#: the checksum follows the header. The payload was all zeros in every
#: frame of that session; the capture of 2026-08-23 has a second form,
#: `00 15 05 00 00 00 00 00`, alternating with the zero one. Nothing
#: here reads either.
IDLE_SUBCOMMANDS: dict[int, str] = {
    0x39: "Lights",
    0x3A: "Meters",
    0x05: "VoiceCount",
}


class NoG1Heard(Exception):
    """Nothing on the port identified itself as a G1 within the time given.

    **`case` says which of the refusals this is, and it has to be read**
    (Aufgabe 160, Teil C). Three different situations are raised as this
    one type, and one of them is not about the instrument at all: a port
    with no input side of its own gets `input-missing` here, and it means
    *re-plug the interface*, not *switch the G1 on*. Aufgabe 164 drove
    it and called it a trap: a caller that goes by the type alone shows
    yellow where red belongs, and a G1 restart puts all four slots back
    to EnhancDX (123.10).

    The names are `g1patchhamster.outcomes`'. **The message is not
    parsed and must not be** - it is prose and it is allowed to change.

    Why a field and not a second exception type: the gate in front of
    `upload` catches `NoG1Heard` and nothing else, and it exists because
    an upload on the wrong port destroys a slot. A new type would slip
    past that `except` - and, worse, would then be free to disappear
    into one of the broad `except Exception` handlers in this package
    without a word. The type stays; only its answer to "which one" gets
    finer. `NmeRefused.code`, `UploadRejected.rejection` and
    `AckFailure.packet` are the same move.
    """

    def __init__(self, message: str, *, case: str) -> None:
        super().__init__(message)
        #: One of the names in `g1patchhamster.outcomes`. Required, not
        #: defaulted: a default would be a wrong answer waiting for the
        #: next raise site that forgot it.
        self.case = case


@dataclass(frozen=True)
class Evidence:
    """One frame that says "G1", kept with what made it say so."""

    kind: str
    detail: str
    message: tuple[int, ...]

    def __str__(self) -> str:
        return f"{self.kind} ({self.detail})"


@dataclass(frozen=True)
class IAmAnswer:
    """The fields of an IAm frame - and `None` where there were none.

    **`None`, never 0.** The four identifying fields exist only from the
    seventh payload byte on; a shorter answer does not have a serial
    number of zero, it has no serial number, and a report that printed
    "serial 0" would be inventing one.
    """

    sender: int
    version_high: int
    version_low: int
    serial: int | None
    device_id: int | None

    @property
    def version(self) -> str:
        """The instrument's firmware, **written the way the instrument
        writes it**: the minor with two digits.

        The frame carries two 7-bit numbers, and nothing in it says how
        many digits the minor has. Two renderings by Clavia decide it,
        and both are about this very device:

        * the front panel shows `3.03` at power-up
          *[Auskunft des Auftraggebers, 2026-09-06]*;
        * the EPROM on the board carries the sticker
          "MODULAR RACK Ver: 3.03" (Auftrag 87.1, read off a photo of
          the board).

        The measured minor is `3` in all 71 recorded IAm frames
        (`doku/messung-aufgabe220/README.md`), so `{low:02d}` is the one
        rule that turns what the frame says into what the device says.
        Until Aufgabe 220 this printed `3.3`, a number the instrument
        shows nowhere.

        **What is assumed here, and what it costs if it is wrong:** that
        the panel's minor and the frame's `version_low` are the same
        number. With one device and one firmware the rule is confirmed at
        exactly one point, and the two formats differ *only* for a minor
        below ten - for `10` and up both print the same string. So the
        padding can be wrong only in the case it was measured in, and it
        is right there.

        **Not the same number as `PROBE_VERSION_LOW`**, which is what
        *this* side claims in its own request and stays NME's constant.

        >>> IAmAnswer(1, 3, 3, 27, 1).version
        '3.03'
        >>> IAmAnswer(1, 3, 12, 27, 1).version
        '3.12'
        """
        return f"{self.version_high}.{self.version_low:02d}"

    @property
    def detail(self) -> str:
        """For the report: what the frame said, and nothing it did not."""
        parts = [f"sender={self.sender}", f"version {self.version}"]
        if self.serial is not None:
            parts.append(f"serial {self.serial}")
        if self.device_id is not None:
            parts.append(f"device {self.device_id}")
        return ", ".join(parts)


def is_nord_frame(message) -> bool:
    """NME's wire filter, plus the two checks JUCE made for it.

    >>> is_nord_frame([0xF0, 0x33, 0x00, 0x06, 0x40, 0xF7])
    True
    >>> is_nord_frame([0xF0, 0x43, 0x00, 0x06, 0x40, 0xF7])
    False

    NME checks `data[1]` and `data[3]` and not the envelope, because JUCE
    handed it a message it had already decided `isSysEx()`. Here the
    bytes come from whatever the port delivered, so the envelope is
    checked too rather than assumed.
    """
    return (len(message) >= 5
            and message[0] == SYSEX_START
            and message[-1] == SYSEX_END
            and message[1] == CLAVIA
            and message[3] == NORD_MODULAR)


def read_iam(message) -> IAmAnswer | None:
    """The IAm frame's fields, or `None` if the frame does not have them.

    >>> answer = read_iam([0xF0, 0x33, 0x00, 0x06, 1, 3, 3, 0, 0, 27, 1, 0xF7])
    >>> answer.version, answer.serial, answer.device_id
    ('3.03', 27, 1)

    **The trap this exists to close** (Aufgabe 82, Teil 1.2): NME's own
    `IAmMessage::decode` returns its *default* fields for a payload
    shorter than three bytes and reports **no error**
    (`NmMessages.cpp:22-23`). Those defaults include `sender = 0`, which
    reads as "a PC answered". A detector that believed the return value
    unchecked would take a stub of a frame for a PC - and, one negation
    further on, for a definite statement that this is not a G1. Here a
    frame that cannot answer the question returns `None` and says so.

    The payload is the frame without `F0 33 <header> 06` and without
    `F7` (`SysExCodec.cpp:32-60`). Layout, from `NmMessages.cpp:19-38`
    and `NmMessages.h:22-32`:

        0     sender        7 bit
        1,2   version       high, low
        3     reserved, ignored - and **not** read here either
        4,5   serial        14 bit, `(d4 << 7) | d5`
        6     deviceId

    Two things are deliberately not asserted anywhere in this project,
    because nobody has looked at a recorded answer byte by byte: what
    byte 3 carries, and whether the answer ends in a checksum before its
    `F7`. Neither changes the indices above - a trailing checksum would
    sit past byte 6, where NME ignores it too, since it sets
    `checksumPresent` for no incoming frame (`SysExCodec.cpp`).

    Unlike NME the four identifying fields are read whatever `sender`
    says. NME gates them on `sender == 1 && length >= 7` (`:30`); here
    the length alone decides, and what to make of a `sender` other than 1
    is the caller's business - `evidence` below refuses it outright.
    """
    if not is_nord_frame(message):
        return None
    if (message[2] >> 2) & 0x1F != I_AM:
        return None

    payload = message[4:-1]
    if len(payload) < 3:
        return None

    serial = device_id = None
    if len(payload) >= 7:
        serial = (payload[4] << 7) | payload[5]
        device_id = payload[6]
    return IAmAnswer(sender=payload[0], version_high=payload[1],
                     version_low=payload[2], serial=serial,
                     device_id=device_id)


def evidence(message) -> Evidence | None:
    """What, if anything, this frame proves about the sender.

    `None` for everything that is not one of the two. A frame from a G1
    that is merely *plausible* - an ACK, a parameter change - is not
    accepted: those can be echoes of our own traffic on a loopback port,
    and a detector that accepted its own reflection would pass every
    port in the machine. Our own request is exactly such an echo, which
    is why `sender` is checked and not merely read.
    """
    if not is_nord_frame(message):
        return None

    cc = (message[2] >> 2) & 0x1F
    payload = message[4:-1]

    if cc == I_AM:
        answer = read_iam(message)
        if answer is not None and answer.sender == SENDER_SYNTH:
            return Evidence("IAm", answer.detail, tuple(message))
        return None

    # NMInfo payload is pid, sc, data..., checksum - so the subcommand is
    # `message[5]`, which is where NME reads it (`MidiDeviceManager.cpp:126`).
    if cc == NM_INFO and len(payload) >= 2 and payload[1] in IDLE_SUBCOMMANDS:
        name = IDLE_SUBCOMMANDS[payload[1]]
        return Evidence("NMInfo", f"sc 0x{payload[1]:02x} {name}",
                        tuple(message))

    return None


def iam_request() -> list[int]:
    """The eight bytes that ask. NME's, byte for byte.

    >>> " ".join(f"{b:02X}" for b in iam_request())
    'F0 33 00 06 00 03 03 F7'

    Built here rather than copied out of a capture, so that every byte
    keeps its source (Aufgabe 82, Teil 1.1):

        F0     SYSEX_START                     `SysExCodec.h:9`
        33     Clavia                          `SysExCodec.h:11`
        00     (cc 0x00 << 2) | slot 0         `SysExCodec.h:16-19`
        06     Nord Modular                    `SysExCodec.h:12`
        00     sender = 0, the PC              `ConnectionManager.cpp:216`
        03 03  our version, 3.3                `ConnectionManager.cpp:217`
        F7     SYSEX_END                       `SysExCodec.cpp:27`

    **No checksum, and that is not an omission**: `sendMessage` is called
    with `addChecksum = false` (`ConnectionManager.cpp:220`), because
    PDL2 specifies none for this message (`NmMessages.cpp:8`). Appending
    one would make the frame nine bytes long and is the obvious wrong
    move here, which is why a test spells out all eight.

    There is no slot argument. The two lowest bits of the header byte are
    the slot everywhere else in this protocol, but NME sends this message
    with them clear and nothing establishes that they mean anything in an
    IAm. A parameter would be an invented meaning.
    """
    header = ((I_AM & 0x1F) << 2) | 0
    return [SYSEX_START, CLAVIA, header, NORD_MODULAR,
            SENDER_PC, PROBE_VERSION_HIGH, PROBE_VERSION_LOW, SYSEX_END]


def listen(port: ports_module.Port, seconds: float, backend, *,
           sleep=time.sleep, clock=time.monotonic) -> list[Evidence]:
    """Open the input port, listen for `seconds`, send nothing at all.

    The passive path, kept intact after Aufgabe 82 made asking the
    default: `--passive` reaches it, and it is the only thing to reach
    for when a port must not be written to at all.

    Returns every piece of evidence heard, not just the first, and always
    waits the window out. The idle stream repeats, so a second one is
    cheap; and an IAm cannot be waited for here at all - Aufgabe 80
    established it is a reply and not an announcement (96.2), so on this
    path only the idle stream can ever arrive.
    """
    heard: list[Evidence] = []

    def on_message(message: list[int]) -> None:
        found = evidence(message)
        if found is not None:
            heard.append(found)

    with backend.open_input(port.index, on_message):
        deadline = clock() + seconds
        while clock() < deadline:
            sleep(0.01)
    return heard


#: How many times to ask.
#:
#: **The reason is loss, not latency.** Either direction can drop the
#: message: the request can fail to arrive, or the answer can fail to
#: come back, and on DIN-MIDI neither leaves a trace - Aufgabe 80
#: measured exactly that shape of failure, 60 packets sent and 0 arrived
#: without a single send error (96.1). One request means one chance. Two
#: further requests cost **sixteen bytes** and remove two of the ways a
#: healthy G1 can be declared absent.
#:
#: **What does *not* justify this: the two answers of Aufgabe 80**, at
#: 1.1 s and 5.8 s after NME's handshake (96.2). They cannot be shown to
#: be two answers to one request. `connect()` has two callers
#: (`MainComponent.cpp:3552`, `:3668`), so two answers may simply have
#: been two calls - in which case the 5.8 s says nothing whatever about
#: how long an answer to a single request takes. The figure is not used
#: here, and it should not be quoted here later either.
#:
#: The number itself is NME's: three attempts is what it allows a patch
#: request (`maxPatchRequestAttempts = 3`, `ConnectionManager.h:400`),
#: and Javiers Punkt 5 names the same three.
PROBE_ATTEMPTS = 3

#: How long to wait for an answer before asking again.
#:
#: NME's own handshake deadline, `NmProtocol::timeoutMs = 3000`
#: (`NmProtocol.h:47`): after that it gives up with "No response from
#: synth (timeout)" (`ConnectionManager.cpp:2081-2093`). Three attempts
#: therefore listen for nine seconds in all before the gate refuses.
PROBE_INTERVAL_S = 3.0


def _answered(heard: list[Evidence]) -> bool:
    """Has the question been answered - not merely: was something heard.

    The idle stream is collected as it goes by, but it is not what was
    asked for and it is the thing 96.2 disqualified, so it must not stop
    the asking.
    """
    return any(found.kind == "IAm" for found in heard)


def input_for(port: ports_module.Port, backend) -> ports_module.Port:
    """The input side of the port that was named. **Matched by name.**

    The probe writes to an output port and reads from an input port, and
    the two lists are numbered separately: output 2 and input 2 are
    routinely different devices. Taking the output's index over to the
    input side would mean sending the question to one instrument and
    waiting for the answer from another - which fails as "no G1 on that
    port" on a perfectly good port, and the passive path did exactly this
    before Aufgabe 82.

    `choose` does the matching, so the whole-name-beats-substring rule
    and the refusal to resolve an ambiguity are the same ones the command
    line gets.

    **One step further than `choose`, and only after its `PortNotFound`**
    (Aufgabe 603, E1): the input of the same ALSA client, see
    `_sibling_input`. `choose` itself is unchanged (E3), and what it
    finds or calls ambiguous goes first (E2) - the interfaces and the
    standalone emulator never get this far.

    **Under Windows a rule of its own, instead of all of the above**
    (Aufgabe 690, 618 F-4 (a)): the names without their WinMM numbers,
    see `_winmm_input`. Linux and the Mac never take that branch.
    """
    inputs = ports_module.input_ports(backend)
    if sys.platform.startswith("win"):
        # Instead of `choose` and not after it: under WinMM the number on a
        # name is its place in the list, so a whole name that `choose` finds
        # among the inputs can be another device's (618 W5).
        return _winmm_input(port, inputs)
    try:
        return ports_module.choose(inputs, port.name)
    except ports_module.PortNotFound:
        sibling = _sibling_input(port, inputs)
        if sibling is None:
            # The refusal `choose` gave, unchanged: no sibling, or more
            # than one and nothing to tell them apart by.
            raise
        return sibling


#: How RtMidi writes an ALSA port: `<client>:<port> <client number>:<port
#: number>` - `JUCE:G1-Emu PC Port 128:2`. The client is what stands
#: before the first colon, as `port_choice` and `connect_button` read it.
#: A client name with a colon of its own would be cut at it; that cannot
#: pair two different clients, because the client number has to match
#: too.
_ALSA_NAME = re.compile(
    r"(?P<client>[^:]*):(?P<port>.*) (?P<client_no>\d+):(?P<port_no>\d+)")


def _sibling_input(port: ports_module.Port,
                   inputs: tuple[ports_module.Port, ...]
                   ) -> ports_module.Port | None:
    """The one input of the same ALSA client with the same port name, or
    `None` (Aufgabe 603, E1).

    **Why there can be one at all.** The interfaces and the standalone
    emulator have one ALSA port for both directions, so the output's
    whole name is the input's (`G1-Emu:PC Port 128:0`). The G1-Emu plugin
    in a host does not: JUCE creates one port per direction, and the two
    differ in the port number alone - measured on 2026-11-01 with the
    plugin in Bitwig, `JUCE:G1-Emu PC Port 128:2` out and `...128:1` in
    (Bericht 603, A1). Neither name contains the other, so `choose`
    found nothing, the gate heard nothing, and "connect" failed on a
    plugin that answers (A2, A3).

    Taken only when client name, client number and port name are the
    same and the port number differs - and only when exactly one input
    is like that. Two are as unresolvable as two equal names in `choose`,
    and this does not guess either.
    """
    own = _ALSA_NAME.fullmatch(port.name)
    if own is None:
        return None
    found = []
    for candidate in inputs:
        other = _ALSA_NAME.fullmatch(candidate.name)
        if (other is not None
                and other["client"] == own["client"]
                and other["client_no"] == own["client_no"]
                and other["port"] == own["port"]
                and other["port_no"] != own["port_no"]):
            found.append(candidate)
    return found[0] if len(found) == 1 else None


#: What RtMidi puts after every port name under WinMM: a blank and the
#: port's place in its own list (`getPortName` of `MidiInWinMM` and
#: `MidiOutWinMM`; Bericht 585, `a1-winmm-quellen-rohausgabe.txt`).
#: Measured on 2026-10-30 on a Windows machine with the mioXC: outputs
#: `Microsoft GS Wavetable Synth 0` and `mioXC 1`, input `mioXC 0`
#: (Berichte 585 and 586). **Anchored at the end, one number of any
#: length** - the eleventh port of a list is `... 10`.
_WINMM_NUMBER = re.compile(r" \d+$")


def _winmm_device_name(name: str) -> str:
    """The name without the number WinMM's listing put on it."""
    return _WINMM_NUMBER.sub("", name)


def _winmm_input(port: ports_module.Port,
                 inputs: tuple[ports_module.Port, ...]) -> ports_module.Port:
    """The one input that has the output's name once both have lost their
    WinMM number - or a refusal (Aufgabe 690, 618 F-4 (a)).

    **Why `choose` cannot pair them under Windows.** WinMM lists outputs
    and inputs apart, and RtMidi makes every name unique by its place in
    its list: the mioXC is `mioXC 1` out and `mioXC 0` in. Neither contains
    the other, so `choose` found no input and the server refused (Bericht
    618, W1 and B-8). And where it does find one it can be wrong: with two
    mioXC, `mioXC 1` is the output of the one and the input of the other
    (618 W5).

    So the numbers are cut off both sides and the rest compared for
    equality - not as a substring, which would be a second way to guess.
    Exactly one input like that is the pair. None is `PortNotFound`; more
    than one is `AmbiguousPortName`, because two interfaces of one name
    differ in nothing but their places, and an output's place says nothing
    about its input's. **No port is taken on a refusal** (Abschnitt
    126.6), not even the only input there is.

    Never asked under Linux or on the Mac (`input_for`): `MIDI 1` and
    `MIDI 10` are names of their own there (`port_choice`, the comment on
    `_CONNECTION_NUMBERS`), and CoreMIDI puts no number on a name (Bericht
    618, M1 to M6).
    """
    wanted = _winmm_device_name(port.name)
    same = [found for found in inputs
            if _winmm_device_name(found.name) == wanted]
    if len(same) == 1:
        return same[0]
    if not same:
        listing = (", ".join(repr(found.name) for found in inputs)
                   or "(none - nothing is offering a MIDI input)")
        raise ports_module.PortNotFound(
            f"no input is called {wanted!r} with a WinMM number after it, "
            f"as the output {port.name!r} is; available: {listing}")
    listing = ", ".join(repr(found.name) for found in same)
    raise ports_module.AmbiguousPortName(
        f"{len(same)} inputs are called {wanted!r} with a WinMM number "
        f"after it, as the output {port.name!r} is; they cannot be told "
        f"apart by name: {listing}")


def probe(port: ports_module.Port, backend, *,
          input_port: ports_module.Port | None = None,
          attempts: int | None = None, interval: float | None = None,
          sleep=time.sleep, clock=time.monotonic) -> list[Evidence]:
    """Ask up to three times, listening throughout. Everything heard.

    **The input is opened first and stays open for the whole window.** An
    output opened first would leave the answer to the first request
    arriving at a port nobody is reading - and that request is the one
    most likely to be answered.

    Returns as soon as an IAm arrives, because there is nothing further
    to gain: the question has been answered. Anything else heard on the
    way is kept and reported, but does not shorten the wait.
    """
    if attempts is None:
        attempts = PROBE_ATTEMPTS
    if interval is None:
        # Read at call time and not as a default argument: a default is
        # bound at `def`, so a test that set the constant would find it
        # had changed nothing. Same reason as `LISTEN_SECONDS`.
        interval = PROBE_INTERVAL_S

    heard: list[Evidence] = []

    def on_message(message: list[int]) -> None:
        found = evidence(message)
        if found is not None:
            heard.append(found)

    listening = input_port if input_port is not None else port
    with backend.open_input(listening.index, on_message):
        with backend.open_output(port.index) as opened:
            # Through `PortSender` like every other send in this package,
            # and straight through: there is no ACK to an IAm, so a
            # policy that waited for one would time out on every success.
            send = PortSender(opened, SEND_STRAIGHT_THROUGH, sleep=sleep)
            for _ in range(attempts):
                send(iam_request())
                deadline = clock() + interval
                while clock() < deadline:
                    if _answered(heard):
                        break
                    sleep(0.01)
                if _answered(heard):
                    break
    return heard


#: How long the passive path listens before giving up. Only reached with
#: `--passive` now. A G1 that is powered on, not parked **and playing a
#: patch that moves something** streams Lights continuously; the three
#: qualifications are why this is no longer the default (96.2).
LISTEN_SECONDS = 2.0


def require_g1(port: ports_module.Port, backend, *,
               seconds: float | None = None,
               ask: bool = True,
               listener=listen, asker=probe) -> list[Evidence]:
    """The gate in front of an upload. Raises `NoG1Heard` if nothing did.

    **This guards the upload and nothing else** - the decision is the
    client's, recorded in Aufgabe 75, Teil 2.2, and the reasoning is
    worth having next to the code it constrains.

    A parked G1 is silent on every channel: no ACKs, no answer to IAm,
    not even the idle stream (Abschnitt 57.4). So a gate on the unstick
    command would fail to recognise the instrument precisely when
    somebody is trying to unstick it. It would be at its strictest
    exactly when it most needs to be got round.

    What justifies the asymmetry is what the two commands put on the
    wire. **An upload on the wrong port destroys something**: it
    overwrites a slot, and there is no slot that is safe to overwrite. A
    closing packet is seven bytes with the `last` flag set and no
    payload; on anything that is not a G1 it is a short manufacturer
    SysEx message that nothing will act on. Since Abschnitt 99.3 the
    same is true of this gate's own eight-byte question.

    `seconds` is the wait for one answer when asking, and the whole
    listening window when `ask=False`.
    """
    try:
        listening = input_for(port, backend)
    except (ports_module.PortNotFound,
            ports_module.AmbiguousPortName) as exc:
        # Not a stray traceback and not a silent fallback to the output's
        # index: without an input side of its own, this port cannot be
        # listened to at all, and that is a refusal like any other.
        #
        # **But it is a different refusal from the two below, and until
        # Aufgabe 160 nothing said so.** These two are cases 5 and 6 of
        # `ports.choose` - the interface, not the instrument. The wrapper
        # stays, so the upload stays blocked exactly as before; `case`
        # carries what the wrapper used to swallow.
        raise NoG1Heard(
            f"{port.name!r} has no input side that can be told apart: "
            f"{exc}. Nothing can be heard from it, so nothing can be "
            "proved about it, and the upload stays blocked.",
            case=(outcomes.INPUT_MISSING
                  if isinstance(exc, ports_module.PortNotFound)
                  else outcomes.INPUT_AMBIGUOUS),
        ) from exc

    if not ask:
        window = LISTEN_SECONDS if seconds is None else seconds
        heard = listener(listening, window, backend)
        if not heard:
            raise NoG1Heard(
                f"nothing on {port.name!r} identified itself as a G1 in "
                f"{window:g} s of listening, and --passive sent nothing to "
                "ask. Only the idle Lights/Meters/VoiceCount stream can "
                "arrive unasked, and Abschnitt 96.2 measured that a G1 "
                "with a silent patch in its slot produces none of it for "
                "minutes at a time. Without --passive this would have "
                "asked.",
                case=outcomes.NO_G1_PASSIVE,
            )
        return heard

    attempts = PROBE_ATTEMPTS
    interval = PROBE_INTERVAL_S if seconds is None else seconds
    heard = asker(port, backend, input_port=listening, attempts=attempts,
                  interval=interval)
    if not heard:
        # The Python this runs in, not a bare `python` (Aufgabe 524, Bericht
        # 523 B-1): installed, the package lives only in install.sh's venv,
        # and a bare `python` there is the system's, which cannot find it.
        python = sys.executable or "python"
        unstick = f"{python} -m g1patchhamster.cli.unstick"
        if weiche.frozen():
            # Frozen there is no interpreter for `-m` (649 B-5): the program
            # itself, through its switch (Aufgabe 653). In quotes, because
            # under Windows it lives below "Program Files".
            unstick = f'"{python}" {weiche.TOOL_MARK} unstick'
        raise NoG1Heard(
            f"nothing on {port.name!r} identified itself as a G1. Asked "
            f"{attempts} times with an {len(iam_request())}-byte IAm "
            f"request, {interval:g} s apart, and listened throughout for "
            "an answer with sender=1 and for the idle "
            "Lights/Meters/VoiceCount stream. If the instrument is on and "
            "connected, it may be parked in bulk-receive state, in which "
            "case it is silent on every channel - "
            f"`{unstick} --port ... --send` is "
            "the command for that, and it is deliberately not gated on "
            "this check.",
            case=outcomes.NO_G1_ASKED,
        )
    return heard
