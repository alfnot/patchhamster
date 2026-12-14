"""One packet, and what the synth answers - **and to which packet.**

    g1patchhamster-probe-reject --port "USB Uno" --slot 3 --payload-bytes 166
    g1patchhamster-probe-reject --port "USB Uno" --slot 3 --payload-bytes 166 --select-slot
    g1patchhamster-probe-reject --port "USB Uno" --slot 3 --closing-only

**Aufgabe 84 built this for one question; Aufgabe 87 rebuilt it because
the answer it gave on 2026-08-23 was not an answer.** The run reported
"ACK, then refusal - the ACK comes ON RECEIPT". The timestamps in its own
raw capture said something else
(`tests/reference/g1_reject/reject-166byte-20260823-093148-raw.txt`,
read in 105.2):

      70.009 ms   ACK on the data packet
    5081.217 ms   the tool sends the CLOSING PACKET
    5087.416 ms   refusal, code=5

The refusal came **6.2 ms after the closing packet** and five seconds
after the data packet, which had been acknowledged and left alone the
whole time. The verdict had compared the order of two answers and never
asked what either of them answered. **That is fixed here** (87.3): every
incoming frame is reported with the last thing that went out before it,
and the verdict is built from that pairing instead of from a sequence.
`tests/test_probes.py` plays that capture back through the new verdict,
so the fix is checked against the wire and not only against the fake.

*(105.2 says 87 ms. That is the gap to the `listening` note at 5 000 ms;
the packet itself went out at 5 081. Both numbers are in the same file
and neither changes the attribution.)*

## The three runs, and what each one settles

Three readings of `code=5` are open after Aufgabe 86, and one session
separates them:

* **Run A - default, no flag.** A legal packet (`--payload-bytes 166`),
  then the listening window, and **the closing packet only afterwards**.
  If the G1 is silent through the window, `code=5` was never a statement
  about the upload at all.
* **Run B - `--select-slot`.** The same, with NME's `selectSlot` in
  front of it: `SlotsSelected`, `SlotActivated`, 200 ms
  (`sysex/slotfocus.py`). If the refusal goes away, the missing step was
  the slot focus.
* **Run C - `--closing-only`.** The closing packet alone, no data packet
  before it. If `code=5` comes back, it belongs to the closing packet
  and nothing else - and it is the only frame for which this project has
  ever actually seen one.

**`--closing-after-listen` was proposed and is deliberately not here.**
It would be a switch with no effect: the closing packet has gone out
after the listening window since Aufgabe 84, from the `finally` at the
end of the run (that is exactly how it came to be at 5 081 ms in the
capture above). What was missing on 23 August was not a different order
on the wire, it was that the report did not distinguish *before the
closing packet* from *after* it. A flag whose on and off states produce
the same bytes would suggest the run had been changed when only its name
had. What did change: the window after the closing packet is now as long
as the one before it, because since 105.2 it is half the measurement and
not a courtesy.

**The closing packet is part of every run, on every path** (57.3, 84.2).
After a normal run, after an exception, after Ctrl+C, and in run C it is
the run. It is only ever sent *later*, never left out: a run that leaves
the G1 parked is worse than a run that measures nothing. In run C it goes
out first and is then not repeated - one closing packet is what frees the
instrument, and a second one during the listening window would be a
second stimulus in a run built to have exactly one.

**What Ctrl+C leaves behind - and it is not a torn-off record**
(Aufgabe 106.3). The signal is noted, not obeyed: `InterruptGuard` sets
a flag, `_listen` reads it between two ticks, writes
`Ctrl+C - listening cut short` into the timeline at the moment it
happened, and returns. The run then walks out through the closing
packet and reaches `record.finish()` by the normal path - so the raw
record carries **the end marker AND the note that says where it was
cut**. Both, and both are needed: the marker keeps meaning *this run
reached its own end*, and the note is the only thing that tells a
reader the end came early. It looks like a contradiction from a
distance, which is why it is written down here rather than left to be
rediscovered.

`probe_iam` has no such guard. A Ctrl+C there raises wherever the
interpreter happens to stand and leaves the record without a trailer -
which is what an aborted run is meant to look like
(`LiveRecord.__exit__`, "No trailer from here").

**The measurement is void either way** (113.8): the flag stays set, so
the window after the closing packet ends at once as well. What is
saved here is the *readability* of the record, not the run. A run
ended with Ctrl+C has to be repeated.

Return codes: 0 something came back and the record says what, 1 nothing
came back at all, 2 a bad argument, 3 the port name, 4 no MIDI stack,
5 the files could not be written - in which case the capture goes to
stdout rather than being lost. The closing packet goes out in every one
of those cases.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from g1patchhamster import archivort, buildinfo, livedata
from g1patchhamster.midi import detect as detect_module
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi.ack import read_ack, read_rejection
from g1patchhamster.midi.capture import (
    Attributed,
    Capture,
    InputLoss,
    NOTHING_YET,
    OUTGOING,
    RecordingPort,
    attribute,
    open_record,
    provenance,
    write_report,
)
from g1patchhamster.midi.sender import PortSender
from g1patchhamster.protection import WriteIntoProtectedFolder
from g1patchhamster.slots import SLOT_NAMES
from g1patchhamster.sysex.packets import (
    PACKET_BYTES,
    SEND_STRAIGHT_THROUGH,
    SLOTS,
    InterruptGuard,
    Packet,
    close_transfer,
    frame,
    is_closing_packet,
    slot_label,
)
from g1patchhamster.sysex.slotfocus import (
    SLOT_FOCUS_DELAY_MS,
    read_slot_focus,
    select_slot,
)

#: Under `tests/reference/`, never under `messungen/` - Abschnitt 101.7.
DEFAULT_OUT_DIR = buildinfo.PROJECT_ROOT / "tests" / "reference" / "g1_reject"

#: One byte over NME's limit (`PACKET_BYTES = 166`,
#: `UploadPacketizer` cuts there). The smallest violation there is.
OVERLONG_BYTES = PACKET_BYTES + 1

#: How long to listen after the packet. NME's own limit for an upload
#: ACK is 5 000 ms (`ConnectionManager.h:331`), and a G1 that has said
#: nothing by then has said nothing.
LISTEN_S = 5.0

#: How long to keep listening **after the closing packet** - and since
#: 105.2 that is no longer a tail, it is the second half of the
#: measurement.
#:
#: It used to be 0.5 s, on the grounds that whether the G1 answers the
#: empty `last` packet was an open question worth leaving the ear open
#: for. On 2026-08-23 it answered after 6 ms, which was luck: the one
#: refusal this project has ever recorded landed inside a window that had
#: been sized for a curiosity. It is now the same 5 s as the window
#: before the closing packet, because the two are now the same question
#: asked of two packets. `--tail` overrides it.
TAIL_S = 5.0

#: What `describe_sent` calls each kind of message. The verdict groups by
#: these exact strings, so they are constants rather than literals in a
#: format string.
DATA_PACKET = "data packet"
CLOSING_PACKET = "closing packet"
UNKNOWN_SENT = "an unrecognised message"

#: The four readings of what answered **the data packet**. The first two
#: are the question of 103.6; they are only reachable now if both answers
#: arrived before the closing packet went out.
ON_RECEIPT = ("ACK, then refusal, both on the data packet - the ACK "
              "comes ON RECEIPT")
AFTER_CHECK = ("refusal on the data packet and no ACK - the ACK comes "
               "AFTER THE CHECK")
ACCEPTED = "ACK on the data packet and no refusal - it was accepted"
UNEXPECTED = "refusal, then ACK, both on the data packet - unexpected order"
#: The reading that 2026-08-23 actually produced, and that the old
#: verdict could not express.
DATA_SILENT = ("nothing came back on the data packet - it was neither "
               "acknowledged nor refused")
DATA_NOT_SENT = "no data packet was sent in this run (--closing-only)"

#: The same four readings for **the closing packet**.
CLOSING_REFUSED = ("a refusal came in after the closing packet - it "
                   "answers the closing packet, not the data packet")
CLOSING_ACKED = "an ACK came in after the closing packet"
CLOSING_BOTH = "both an ACK and a refusal came in after the closing packet"
CLOSING_SILENT = "nothing came back after the closing packet"
CLOSING_NOT_SENT = ("THE CLOSING PACKET DID NOT GO OUT - the instrument "
                    "may be parked")

#: What the run as a whole settles. **A run that settles nothing says
#: so** (87.3) rather than producing a sentence the data do not carry.
NOTHING = ("nothing came back at all - this run settles nothing, and "
           "that is the finding, not an error")
#: **Not the same thing, and the difference is the interesting one.**
#: "The G1 said nothing" and "the G1 said plenty, none of it an answer"
#: are two diagnoses - the idle stream, a front-panel press, our own echo
#: on a loopback port. `ack.AckReader` counts those separately for the
#: same reason (`ack.py`, `ignored`); collapsing them here would throw
#: the distinction away again in the one line a reader looks at.
NO_ANSWERS = ("frames came back, but not one of them was an ACK or a "
              "refusal - this run settles nothing")
STATEMENT_DATA = ("the data packet was answered before the closing "
                  "packet went out, so the answers above are about it")
STATEMENT_CLOSING = ("everything that came back arrived after the "
                     "closing packet - NO STATEMENT about the data "
                     "packet follows from this run")
STATEMENT_BOTH = ("answers arrived on both sides of the closing packet - "
                  "read the list below, the two are not one finding")
STATEMENT_UNASKED = ("answers arrived, but after neither the data packet "
                     "nor the closing packet - see the list; NO STATEMENT "
                     "about either of them follows from this run")


def overlong_payload(count: int = OVERLONG_BYTES) -> bytes:
    """`00 01 02 ... `, `count` bytes. Deterministic on purpose.

    >>> overlong_payload(4)
    b'\\x00\\x01\\x02\\x03'

    Content that is not patch data, so that nothing about this packet is
    a second reason for a refusal - and distinct bytes, so that a partial
    echo would be readable at its offset. Above 256 it wraps, which only
    matters if somebody raises `--payload-bytes` that far.
    """
    return bytes(i % 256 for i in range(count))


def overlong_packet(slot: int, count: int = OVERLONG_BYTES) -> list[int]:
    """The data packet this tool sends.

    `is_first=True` because a bulk transfer starts here - and that is
    what parks the synth (57.3), which is why the closing packet below is
    not optional. `is_last=False` because a packet flagged `last` would
    end the transfer in the same breath and the G1 would never be in the
    state a real upload has it in.

    Built with `frame`, which does not enforce the 166-byte limit - `cut`
    does, and `cut` is exactly what has to be bypassed here. NME's
    packetiser cannot produce this packet either; Javier's report of what
    the synth answers to one (57.2) came from somewhere else.

    **At 166 bytes it is not overlong at all**, and that is now the usual
    way to run this tool: runs A and B want a packet the G1 has no reason
    to refuse, so that a refusal means something other than the length.
    The name stayed because the function did.
    """
    return frame(Packet(data=overlong_payload(count), sections_ended=0,
                        label="Messung 2"),
                 is_first=True, is_last=False, slot=slot)


def describe_sent(message) -> str:
    """Name one outgoing message, **from its bytes.**

    >>> describe_sent(close_transfer(3))
    'closing packet'
    >>> describe_sent(overlong_packet(3, 166))
    'data packet'

    Recognised rather than announced, the same rule as
    `packets.is_closing_packet` and `slotfocus.read_slot_focus` follow
    and for the same reason: the raw capture is the record, and an
    attribution built from what the tool *meant* to send could not be
    checked against the record by the person reading it.
    """
    message = list(message)
    if is_closing_packet(message):
        return CLOSING_PACKET
    focus = read_slot_focus(message)
    if focus is not None:
        return focus
    if len(message) >= 5 and message[1] == 0x33:
        command = (message[2] >> 2) & 0x1F
        if 0x1C <= command <= 0x1F:
            return DATA_PACKET
    return UNKNOWN_SENT


@dataclass(frozen=True)
class Answer:
    """One frame that was an ACK or a refusal, and what it followed."""

    #: `"ACK"` or `"refusal"`.
    kind: str
    #: The `describe_sent` name of the last message before it.
    after: str
    at_s: float
    delta_s: float | None
    text: str

    def render(self) -> str:
        when = "-" if self.delta_s is None else f"+{self.delta_s * 1000:.1f} ms"
        return f"{self.kind} after {self.after} ({when}): {self.text}"


@dataclass(frozen=True)
class Reading:
    """The verdict, in three sentences and the evidence for them.

    Three and not one, because 105.2 showed that one sentence cannot hold
    it: the same run says something about the data packet, something else
    about the closing packet, and a third thing about whether either
    statement is worth anything.
    """

    data_packet: str
    closing: str
    statement: str
    answers: list[Answer] = field(default_factory=list)

    @property
    def order(self) -> list[str]:
        """The bare sequence, kept for a reader who distrusts the rest."""
        return [answer.kind for answer in self.answers]


def _classify(kinds: list[str], *, empty: str, ack_only: str,
              refusal_only: str, ack_first: str, refusal_first: str) -> str:
    if not kinds:
        return empty
    if "refusal" not in kinds:
        return ack_only
    if "ACK" not in kinds:
        return refusal_only
    return (ack_first if kinds.index("ACK") < kinds.index("refusal")
            else refusal_first)


def verdict(capture: Capture) -> Reading:
    """What answered which packet. **Pairing, not sequence.**

    The pairing is the last message on the wire before the frame arrived,
    and nothing stronger is available: the G1 sends no correlation id and
    the frame itself does not say what it is about. So the report puts
    the pairing next to every frame and lets a person read the conclusion
    off it, which is what 87.3 asks for - *"Dann liest ein Mensch die
    Zuordnung ab, statt sie dem Werkzeug zu glauben."*
    """
    answers: list[Answer] = []
    for item in attribute(capture, describe_sent):
        message = list(item.event.message)
        ack = read_ack(message)
        refusal = read_rejection(message)
        if ack is not None:
            answers.append(_answer("ACK", item, str(ack)))
        elif refusal is not None:
            answers.append(_answer("refusal", item, f"refusal, {refusal}"))

    # **From the outgoing events, not from the attributions.** A packet
    # that went out and was never answered leaves no attribution behind,
    # and that is exactly the case the two `empty=` sentences below have
    # to tell apart: "sent and unanswered" against "never sent".
    sent = {describe_sent(list(event.message))
            for event in capture.events if event.direction == OUTGOING}
    on_data = [a.kind for a in answers if a.after == DATA_PACKET]
    on_closing = [a.kind for a in answers if a.after == CLOSING_PACKET]

    data = _classify(on_data,
                     empty=(DATA_SILENT if DATA_PACKET in sent
                            else DATA_NOT_SENT),
                     ack_only=ACCEPTED, refusal_only=AFTER_CHECK,
                     ack_first=ON_RECEIPT, refusal_first=UNEXPECTED)
    closing = _classify(on_closing,
                        empty=(CLOSING_SILENT if CLOSING_PACKET in sent
                               else CLOSING_NOT_SENT),
                        ack_only=CLOSING_ACKED, refusal_only=CLOSING_REFUSED,
                        ack_first=CLOSING_BOTH, refusal_first=CLOSING_BOTH)

    if not answers:
        statement = NOTHING if not capture.incoming else NO_ANSWERS
    elif on_data and on_closing:
        statement = STATEMENT_BOTH
    elif on_data:
        statement = STATEMENT_DATA
    elif on_closing:
        statement = STATEMENT_CLOSING
    else:
        statement = STATEMENT_UNASKED
    return Reading(data_packet=data, closing=closing, statement=statement,
                   answers=answers)


def _answer(kind: str, item: Attributed, text: str) -> Answer:
    return Answer(kind=kind, after=item.after, at_s=item.event.at_s,
                  delta_s=item.delta_s, text=text)


#: Where the values start in the two places the verdict block is
#: printed. They differ - the file has room, the terminal has not - and
#: `InputLoss.screen` has to be told which one it is writing into so
#: that its line stands in the same column as the four above it.
VERDICT_COLUMN_FILE = 18
VERDICT_COLUMN_SCREEN = 16


def _decoded_report(capture: Capture, *, title: str, slot: int,
                    payload_bytes: int, run: str, loss: InputLoss) -> str:
    reading = verdict(capture)
    lines = [
        f"# {title}",
        "# DECODED, derived from the raw capture beside this file. Where",
        "# the two disagree, the capture is right.",
        "#",
        f"# Run: {run}",
        f"# Target: {slot_label(slot)}",
        f"# Data packet: {payload_bytes} payload bytes "
        f"(limit {PACKET_BYTES}, NME's packetiser cuts there)",
        "#",
        f"Order:            {' -> '.join(reading.order) or '(empty)'}",
        f"Data packet:      {reading.data_packet}",
        f"Closing packet:   {reading.closing}",
        f"This run:         {reading.statement}",
        # **The fifth line, and the four above it untouched** (103.2).
        # The Ablaufliste quotes those four word for word and Aufgabe 101
        # checked that they still match; what the loss adds is a doubt
        # about them, not a change to them.
        *loss.screen(column=VERDICT_COLUMN_FILE),
        "",
        "# Every answer with the last message that went out before it",
        "# (87.3). That pairing is 'what was on the wire first', NOT",
        "# 'what caused this' - the G1 sends nothing that would say so.",
    ]
    for answer in reading.answers:
        lines.append(f"#   {answer.render()}")
    if not reading.answers:
        lines.append("#   (no ACK and no refusal in this run)")
    lines += [
        "#",
        "# What the two data-packet readings mean (AUFTRAG.md 103.6):",
        f"#   {ON_RECEIPT}",
        f"#   {AFTER_CHECK}",
        "#",
    ]
    if not capture.incoming:
        lines.append("No frame received - nothing to decode.")
        return "\n".join(lines) + "\n"

    for number, item in enumerate(attribute(capture, describe_sent), start=1):
        message = list(item.event.message)
        lines.append("")
        lines.append(f"[{number}] {item.event.at_s * 1000:.3f} ms, "
                     f"{len(message)} bytes")
        lines.append(f"    raw:            {item.event.hex}")
        when = ("" if item.delta_s is None
                else f", +{item.delta_s * 1000:.1f} ms")
        after = ("nothing had been sent yet" if item.after == NOTHING_YET
                 else item.after)
        lines.append(f"    after:          {after}{when}")
        ack = read_ack(message)
        refusal = read_rejection(message)
        focus = read_slot_focus(message)
        if ack is not None:
            lines.append(f"    read as:        {ack}")
            lines.append("    type:           "
                         f"0x{ack.ack_type:02X}   [0x7F measured once at "
                         "the instrument, 105.3 - still not checked here]")
        elif refusal is not None:
            lines.append(f"    read as:        refusal, {refusal}")
            if refusal.code == 4:
                lines.append("    note:           NME calls code 4 "
                             "'checksum error'; here it means the length "
                             "(57.2)")
            if refusal.code == 3:
                lines.append("    note:           NME's table calls code 3 "
                             "a 'patch message warning'; measured on a run "
                             "in which no patch message was sent at all "
                             "(115.1)")
            if refusal.code == 5:
                lines.append("    note:           NME's table calls code 5 "
                             "'no slot focused'; measured with the slot in "
                             "focus (115.1). The G1 sent the number 05 and "
                             "nothing else (86.5).")
        elif focus is not None:
            lines.append(f"    read as:        {focus} - the synth's own "
                         "slot report, or a front-panel press (105.8)")
        else:
            lines.append("    read as:        neither ACK nor refusal - "
                         "idle stream, echo, or something unknown")
    return "\n".join(lines) + "\n"


def _listen(seconds: float, *, clock, sleep, guard, capture: Capture,
            watch=None) -> None:
    """Sit out a window, and stop early if Ctrl+C was noted.

    `watch` is called once per tick and is where the input pool is asked
    what it dropped (92). **At the top of the loop**, so the first tick
    of a window also covers the gap before it - the 79 ms a
    `PortSender` sleeps after a full packet has no ticks of its own.
    """
    deadline = clock() + seconds
    while clock() < deadline:
        if watch is not None:
            watch()
        if guard.requested:
            capture.note("Ctrl+C - listening cut short")
            return
        sleep(0.01)


def main(argv: list[str] | None = None, backend=None, *,
         sleep=time.sleep, clock=time.monotonic) -> int:
    livedata.unlock(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    archivort.install_protection()
    parser = argparse.ArgumentParser(
        description="Send one packet, record what comes back with "
                    "timestamps and with the packet each answer followed, "
                    "and free the synth afterwards (Aufgabe 87).")
    parser.add_argument("--port", default=None,
                        help="the ALSA port, named exactly or by a substring "
                             "matching exactly one. No default.")
    parser.add_argument("--slot", type=int, default=None,
                        help=f"which slot the packet addresses, one of "
                             f"{SLOTS} - required, like everywhere else in "
                             "this package. Those numbers are ours; the "
                             f"front panel is lettered {' '.join(SLOT_NAMES)}, "
                             f"so --slot {SLOTS[-1]} is the slot marked "
                             f"{SLOT_NAMES[-1]} (Abschnitt 120).")
    parser.add_argument("--payload-bytes", type=int, default=OVERLONG_BYTES,
                        help=f"raw payload bytes (default: {OVERLONG_BYTES}, "
                             f"one over the limit). {PACKET_BYTES} is a "
                             "legal packet and is what runs A and B want.")
    parser.add_argument("--select-slot", action="store_true",
                        help="run B: send NME's selectSlot first "
                             "(SlotsSelected + SlotActivated, then "
                             f"{SLOT_FOCUS_DELAY_MS} ms) - the one step "
                             "before an upload that this project has never "
                             "sent (Aufgabe 86)")
    parser.add_argument("--closing-only", action="store_true",
                        help="run C: send the closing packet and nothing "
                             "else, then listen. Answers whether code=5 "
                             "belongs to the closing packet.")
    parser.add_argument("--seconds", type=float, default=LISTEN_S,
                        help=f"how long to listen after the packet "
                             f"(default: {LISTEN_S:g}, NME's ACK timeout)")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help=f"where the two files go (default: "
                             f"{DEFAULT_OUT_DIR})")
    parser.add_argument("--tail", type=float, default=TAIL_S,
                        help=f"how long to listen after the closing packet "
                             f"(default: {TAIL_S:g})")
    parser.add_argument("--sync-record", action="store_true",
                        help="fsync the raw record after every single line. "
                             "Survives the machine dying and not only the "
                             "process - and moves the gaps it records "
                             "(88.6). Off by default.")
    parser.add_argument("--label", default=None,
                        help="goes into the file names")
    args = parser.parse_args(argv)

    if args.slot not in SLOTS:
        print(f"error: --slot is required and must be one of {SLOTS}. This "
              "packet does not overwrite the slot, but it does park the "
              "instrument on it, and a slot nobody named is a slot nobody "
              "checked. The front panel carries no numbers to name it "
              f"by: its four slots are marked {' '.join(SLOT_NAMES)}, "
              f"and --slot {SLOTS[-1]} is the one marked "
              f"{SLOT_NAMES[-1]} (Abschnitt 120).", file=sys.stderr)
        return 2
    if args.payload_bytes < 1:
        print("error: --payload-bytes must be at least 1", file=sys.stderr)
        return 2

    if backend is None:
        backend = ports_module.RtMidiBackend
    if isinstance(backend, type):
        try:
            backend = backend()
        except ports_module.MidiUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 4

    out_dir = DEFAULT_OUT_DIR if args.out_dir is None else args.out_dir
    run = ("C - the closing packet alone" if args.closing_only
           else "B - data packet with slot focus first" if args.select_slot
           else "A - data packet, then the closing packet after the window")
    label = args.label or _default_label(args)

    try:
        out_port = ports_module.choose(ports_module.output_ports(backend),
                                       args.port or "")
        in_port = detect_module.input_for(out_port, backend)
    except ports_module.MidiUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except (ports_module.PortNotFound, ports_module.AmbiguousPortName) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3

    message = overlong_packet(args.slot, args.payload_bytes)
    print(f"Input:  {in_port.name}", file=sys.stderr)
    print(f"Output: {out_port.name}", file=sys.stderr)
    print(f"Run {run}", file=sys.stderr)
    print(f"Target: {slot_label(args.slot)}", file=sys.stderr)
    if args.select_slot:
        print(f"First:  SlotsSelected + SlotActivated, then "
              f"{SLOT_FOCUS_DELAY_MS} ms (NME's selectSlot)", file=sys.stderr)
    if args.closing_only:
        print("Then:   the closing packet ALONE - no data packet in this run.",
              file=sys.stderr)
    else:
        print(f"Then:   one packet, {args.payload_bytes} payload bytes, "
              f"{len(message)} bytes on the wire. Not an upload.",
              file=sys.stderr)
        print(f"Then:   {args.seconds:g} s of listening, and only then the "
              "closing packet - so that an answer to the one is never read "
              "as an answer to the other (105.2).", file=sys.stderr)
    print(f"Last:   {args.tail:g} s of listening after the closing packet.",
          file=sys.stderr)

    # **The record is opened before the port, not after the run** (88.5).
    # This is the tool whose run of 2026-08-23 was lost: the machine
    # froze, both paths were printed, and neither file ever existed
    # (105.10). From here on every line is on the disk as it happens.
    title = f"reject probe, run {label!r}"
    fields = provenance(
        Run=run,
        Payload=("none - closing packet only" if args.closing_only
                 else f"{args.payload_bytes} bytes (limit {PACKET_BYTES})"),
        Slot=slot_label(args.slot),
        **{"Slot focus": "sent (NME's selectSlot)" if args.select_slot
                         else "not sent",
           "Input port": in_port.name,
           "Output port": out_port.name,
           "Command": "g1patchhamster-probe-reject "
                      + " ".join(argv or sys.argv[1:])},
    )
    record, base, record_error = open_record(out_dir, f"reject-{label}",
                                             title=title, fields=fields,
                                             sync=args.sync_record)
    if record is None:
        print(f"warning: cannot write into {out_dir}: {record_error}",
              file=sys.stderr)
        print("The run happens anyway and the capture goes to stdout at the "
              "end - but nothing is being written as it arrives.",
              file=sys.stderr)
    else:
        print(f"Record: {record.path} (being written as it arrives)",
              file=sys.stderr)

    capture = Capture(clock=clock, journal=record)
    # What ALSA dropped before we could read it (91). Filled in when the
    # input port closes, which is before the record is finished below.
    verlust = InputLoss(capture)
    close_message = close_transfer(args.slot)
    closed = False
    broke = None
    tail = args.seconds if args.closing_only else args.tail
    with backend.open_input(in_port.index, capture.on_message,
                            on_loss=verlust) as ohr:
        # Asked once per tick of every window below, so an overrun lands
        # on the timeline where it happened rather than at the close.
        def nachsehen() -> None:
            verlust.poll(ohr)

        with backend.open_output(out_port.index) as opened:
            sender = PortSender(RecordingPort(opened, capture),
                                SEND_STRAIGHT_THROUGH, sleep=sleep)
            # Ctrl+C is noted, not obeyed on the spot - otherwise it
            # tears the packet apart, or worse, the closing packet
            # (`packets.InterruptGuard`, AUFTRAG.md 86.5).
            with InterruptGuard() as guard:
                try:
                    if args.select_slot:
                        capture.note(
                            f"slot focus for {slot_label(args.slot)}: "
                            "SlotsSelected + SlotActivated (NME's selectSlot)")
                        for focus_frame in select_slot(args.slot):
                            sender(focus_frame)
                        capture.note(f"settling {SLOT_FOCUS_DELAY_MS} ms "
                                     "(NME's slotFocusDelayMs)")
                        _listen(SLOT_FOCUS_DELAY_MS / 1000.0, clock=clock,
                                sleep=sleep, guard=guard, capture=capture,
                                watch=nachsehen)
                    if args.closing_only:
                        # **Run C sends the closing packet as the
                        # measurement**, not as the way out. It still
                        # counts as the way out: `closed` is set, so the
                        # `finally` does not send a second one into the
                        # window it is listening in.
                        capture.note("closing packet ALONE - run C, no data "
                                     "packet before it")
                        sender(close_message)
                        closed = True
                    else:
                        capture.note(f"packet with {args.payload_bytes} "
                                     f"payload bytes to "
                                     f"{slot_label(args.slot)}")
                        sender(message)
                        capture.note(f"listening {args.seconds:g} s - the "
                                     "closing packet comes AFTER this")
                        _listen(args.seconds, clock=clock, sleep=sleep,
                                guard=guard, capture=capture,
                                watch=nachsehen)
                except OSError as exc:
                    # **The port went away - and that is a measurement
                    # result of its own.** It is noted, the capture is
                    # written anyway, and the closing packet is still
                    # attempted.
                    broke = exc
                    capture.note(f"send failed: "
                                 f"{type(exc).__name__}: {exc}")
                finally:
                    # **Unavoidable.** After an exception, after Ctrl+C,
                    # and even if the packet above never went out: an
                    # instrument waiting for the rest of a transfer is
                    # silent on every channel (57.3).
                    if not closed:
                        capture.note("closing packet (frees the instrument)")
                        try:
                            sender(close_message)
                        except Exception as exc:  # noqa: BLE001
                            # Deliberately broad and deliberately not
                            # re-raised: anything escaping here would
                            # replace the real cause - the same rule
                            # `run_transfer` follows in its own `finally`
                            # (86.5).
                            capture.note("closing packet DID NOT go out: "
                                         f"{type(exc).__name__}: {exc}")
                        else:
                            closed = True
                    if closed:
                        capture.note(f"listening {tail:g} s after the "
                                     "closing packet")
                        _listen(tail, clock=clock, sleep=sleep, guard=guard,
                                capture=capture, watch=nachsehen)

    reading = verdict(capture)
    # **The one field that cannot be in the header.** Whether the closing
    # packet went out is only known once it has, or has failed to - so it
    # goes into the trailer, where `RECORD_END` explains why that is the
    # right place for anything of that kind.
    closing_field = {"Closing packet": "sent" if closed else "DID NOT go out",
                     **verlust.field()}
    try:
        if record is None:
            raise record_error
        # **The raw record is closed and verified first, the decoding
        # after** (84.1): the decoding is derived and can be redone from
        # the file above at any time, the record cannot be redone at all.
        raw = record.finish(fields=closing_field)
        decoded = write_report(
            out_dir / f"{base}-decoded.txt",
            _decoded_report(capture, title=title, slot=args.slot,
                            payload_bytes=args.payload_bytes, run=run,
                            loss=verlust))
    except (WriteIntoProtectedFolder, OSError) as exc:
        raw_text = capture.raw_report(title=title,
                                      fields={**fields, **closing_field})
        # **The measurement must not die of its filing** - and this one
        # parks an instrument to get its answer. Losing it to a refused
        # path would mean parking the G1 again for the same question.
        print(f"error: cannot write into {out_dir}: {exc}", file=sys.stderr)
        print("The capture itself follows on stdout. Save it by hand - it "
              "cannot be repeated without the instrument.", file=sys.stderr)
        print(raw_text)
        return 5

    print(f"\nOrder:          {' -> '.join(reading.order) or '(nothing)'}",
          file=sys.stderr)
    print(f"Data packet:    {reading.data_packet}", file=sys.stderr)
    print(f"Closing packet: {reading.closing}", file=sys.stderr)
    print(f"This run:       {reading.statement}", file=sys.stderr)
    # **The doubt belongs where the verdict is read** (103). Directly
    # under the four lines, before the answers that back them up: a
    # reader who stops after the block has still seen it.
    for zeile in verlust.screen(column=VERDICT_COLUMN_SCREEN):
        print(zeile, file=sys.stderr)
    for answer in reading.answers:
        print(f"  {answer.render()}", file=sys.stderr)
    if capture.journal_error is not None:
        print(f"warning: the live record stopped mid-run: "
              f"{capture.journal_error}. What is in the file ends there; "
              "the decoding beside it is complete.", file=sys.stderr)
    print(f"Raw capture: {raw}", file=sys.stderr)
    print(f"Decoded:     {decoded}", file=sys.stderr)
    if not closed:
        print("WARNING: the closing packet did not go out. The instrument "
              "may be parked - g1patchhamster-unstick --slot "
              f"{args.slot} --port {out_port.name!r} --send",
              file=sys.stderr)
    if broke is not None:
        print(f"error: the port {out_port.name!r} gave up: {broke}",
              file=sys.stderr)
        return 4
    return 0 if capture.incoming else 1


def _default_label(args) -> str:
    """The file-name stem, saying which of the three runs this was.

    The three runs of one session land in one directory within minutes of
    each other, and `reject-166byte-...` three times over would be three
    files nobody can tell apart afterwards. The run belongs in the name.
    """
    if args.closing_only:
        return "lauf-c-nur-abschluss"
    if args.select_slot:
        return f"lauf-b-zugriff-{args.payload_bytes}byte"
    return f"lauf-a-{args.payload_bytes}byte"


if __name__ == "__main__":
    raise SystemExit(main())
