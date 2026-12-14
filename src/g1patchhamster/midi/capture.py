"""Everything that arrives on a port, kept raw - and the raw record wins.

**Aufgabe 84.** Both measurements planned for the session at the G1 need
the same thing and neither needs a detector: a record of *what came back*,
byte for byte, in the order it came, with the time it came. Not what a
parser made of it.

**Why raw, and why that is the whole point** (Abschnitt 101.5, 101.7).
The decoding of an `IAm` answer has only ever been checked against NME's
own decoding - the same formula on both sides, `(d4 << 7) | d5`. If the
order were the other way round the same wire would read 3 456 instead of
27 and both sides would still agree with each other. **Only a raw
capture breaks that circle**, and a capture that is stored decoded has
thrown away the one thing it was made for: the decoding can be repeated
later, the wire cannot.

Two records come out of a session, and they are two files on purpose:

* the **raw** one - hex bytes, timestamps, our own outgoing messages
  marked as such, and nothing interpreted;
* the **decoded** one - what this project makes of those bytes today,
  clearly labelled as derived and re-derivable.

**Where they go is a rule, not a preference** (101.7): under
`tests/reference/`, never under `messungen/`, which is in `.gitignore`.
Two reference measurements have already been lost that way - the pacing
ladder of Aufgabe 74 and the raw `IAm` capture of Aufgabe 80. A record
that only exists on one laptop is not a reference.

**Since Aufgabe 88 the raw record is written line by line, while the run
is still going** (`LiveRecord`). Until then it was assembled in memory
and written once at the end, which is why the run of 2026-08-23 left
nothing behind at all: the machine froze mid-measurement, the tool never
reached its own write, and the `type` of that ACK and the error code of
the 167-byte packet are gone (105.10, 108.5). `fsync` was the answer to a
different question - it makes a *finished* write durable and does nothing
for a run that never finishes.

**The timestamps are arrival times in this process**, taken when the
callback runs, not wire times. `ports._RtMidiInput` hands the callback a
message and drops rtmidi's own delta, and widening that contract would
reach into `detect.py` and `ack.py`, which both want "one frame" and
nothing else. What the measurement asks of the timestamps is *order*
(103.6: ACK first or refusal only), and for order a stamp taken microseconds
after the frame arrived is as good as one taken by the driver. What they
must not be read as: how long the synth took to answer. *[The difference
between the two is unmeasured. Up to Aufgabe 549 it was bounded by the
callback latency of python-rtmidi, which nobody here has measured
either. Since 549 rtmidi calls nothing back: `ports._RtMidiInput` takes
the frames out of rtmidi's queue every `ports.INPUT_TICK_S` (1 ms), so a
frame waits there up to one tick, plus the wake-up delay of the reader
thread, before it is stamped. Measured against the callback (Bericht
549, C.5): about 0.5 ms later in the median, about 1 ms at the 99th
percentile, the largest 1.03 ms beyond the callback's largest. The order
is unchanged - not one stamp went backwards in those runs.]*
"""

from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from g1patchhamster import buildinfo
from g1patchhamster.protection import WriteIntoProtectedFolder, guard_write

#: Marks in the record. One character, because the record is read by eye
#: at the instrument and every column counts.
INCOMING = "<"
OUTGOING = ">"
NOTE = "#"

#: **The last line of a finished record.** A capture that does not end
#: with it stopped before its tool did - see `is_complete`.
#:
#: A trailer and not a header, and that was a decision (88.5). A header
#: written last would mark completeness just as well and would cost the
#: provenance: a run that dies would leave bytes with no commit, no port
#: name and no command above them, which is a record nobody can place. So
#: the provenance goes first, where a crash cannot take it, and the one
#: thing that genuinely is not known until the end - *did this finish* -
#: goes last, where it genuinely belongs.
RECORD_END = "# END OF CAPTURE"


def is_complete(text: str) -> bool:
    """Did the run that wrote this record reach its own end?

    >>> is_complete(RECORD_END + " - 1 received, 0 sent, 0 notes.")
    True
    >>> is_complete("  0.000 < 3  F0 33 F7")
    False

    **The last non-empty line, not any line**, so that a record cut off
    mid-way cannot be mistaken for a finished one by a marker that
    happens to sit further up - and so that a file truncated in the
    middle of the trailer reads as what it is.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    return bool(lines) and lines[-1].startswith(RECORD_END)


@dataclass(frozen=True)
class Event:
    """One line of the record: when, which way, and the bytes."""

    #: Seconds since the capture was opened.
    at_s: float
    direction: str
    message: tuple[int, ...] = ()
    #: Only for `NOTE` lines - a sentence in the timeline, never bytes.
    text: str = ""

    @property
    def hex(self) -> str:
        return " ".join(f"{b:02X}" for b in self.message)

    def render(self) -> str:
        """The line as it lands in the raw file."""
        if self.direction == NOTE:
            return f"{self.at_s * 1000:10.3f} {NOTE}    {self.text}"
        return (f"{self.at_s * 1000:10.3f} {self.direction} "
                f"{len(self.message):3d}  {self.hex}")


class Capture:
    """An open ear. Keeps **everything**, filters nothing.

    `on_message` goes to `backend.open_input`; `sent` and `note` are
    called by the tool so that the record shows both directions in one
    timeline. That the outgoing messages are in there is not decoration:
    "the answer came 71 ms after the request" is a statement about two
    events, and a record with only one of them cannot make it.

    **Nothing is dropped for looking wrong.** Not a frame from another
    manufacturer, not a five-byte stub, not a running-status mess. A
    capture that only keeps what it recognises is a capture that can only
    confirm what was already believed - and the stub trap of 101.2 and
    103.1 is exactly the shape of thing that would be filtered away here.
    """

    def __init__(self, *, clock=time.monotonic, journal=None) -> None:
        self._clock = clock
        self._started = clock()
        #: Appended from the MIDI reader's thread and from the tool's
        #: thread. `list.append` is one operation, which is all the
        #: synchronisation this needs - same argument as `ack.AckReader`.
        self.events: list[Event] = []
        #: A `LiveRecord`, or `None` for a capture that is only ever read
        #: from memory - which is what every test that does not care
        #: about the file uses, and what the tools fall back to when the
        #: record could not be opened at all.
        self._journal = journal
        #: Set if writing to the journal ever raised. The run does not
        #: stop for it (see `_add`), and the tool reports it.
        self.journal_error: BaseException | None = None

    @property
    def elapsed_s(self) -> float:
        return self._clock() - self._started

    def _add(self, event: Event) -> None:
        """Keep the event, then write it - **in that order.**

        The list first, because it is what the verdict and the decoded
        report are built from and it cannot fail. The file second,
        because it can.

        **A journal that fails does not end the measurement.** The run
        may be standing at an instrument with a packet already sent, and
        a tool that raised here would leave the synth parked to report a
        full disk. The failure is kept, the journal is dropped, and the
        capture carries on into memory exactly as it did before Aufgabe
        88 - which is the state this whole change improves on, not a
        state that loses anything.
        """
        self.events.append(event)
        if self._journal is None:
            return
        try:
            self._journal.event(event)
        except Exception as exc:  # noqa: BLE001 - the run must not die of it
            self.journal_error = exc
            self._journal = None
            self.events.append(Event(
                event.at_s, NOTE,
                text=f"live record stopped: {type(exc).__name__}: {exc}"))

    def holding(self):
        """The window in which a send is on its way out - see `LiveRecord`.

        A null context when there is no journal: nothing is being
        ordered, so there is nothing to hold back.
        """
        if self._journal is None:
            return nullcontext()
        return self._journal.hold()

    def on_message(self, message) -> None:
        """One frame in. Called by the backend, on its own thread.

        **The stamp is taken here and nowhere else.** It is the first
        thing that happens, before the tuple is built and long before
        anything reaches a file: what the record states is when the port
        gave the bytes up, not when this process got round to writing
        them down. Aufgabe 84 set this trap once already with the
        outgoing side (`RecordingPort`), and a stamp taken at write time
        would set it again from the other end.
        """
        stamp = self.elapsed_s
        self._add(Event(stamp, INCOMING, tuple(message)))

    def sent(self, message, at_s: float | None = None) -> None:
        """One message out, recorded by the tool that sent it.

        `at_s` because the moment that belongs in the record is when the
        port took the bytes, not when the call returned - see
        `RecordingPort`.
        """
        stamp = self.elapsed_s if at_s is None else at_s
        self._add(Event(stamp, OUTGOING, tuple(message)))

    def note(self, text: str) -> None:
        """A sentence in the timeline - what was done, not what arrived."""
        self._add(Event(self.elapsed_s, NOTE, text=text))

    @property
    def incoming(self) -> list[Event]:
        return [e for e in self.events if e.direction == INCOMING]

    def counts(self) -> tuple[int, int, int]:
        """Received, sent, notes - the three numbers the trailer names."""
        received = sum(1 for e in self.events if e.direction == INCOMING)
        sent = sum(1 for e in self.events if e.direction == OUTGOING)
        return received, sent, len(self.events) - received - sent

    def raw_report(self, *, title: str, fields: dict[str, str]) -> str:
        """The whole raw record as one string, sorted, ready to write.

        **This is no longer how a run reaches the disk** - `LiveRecord`
        is (88.5). What is left for it is the case where the record could
        not be opened at all and the capture has to go to stdout to be
        saved by hand, and there the whole thing exists in memory anyway.

        Sorted by the stamp, which the live record cannot be: two threads
        append here - the MIDI reader and the tool - and a frame that
        arrives while `send` is still returning would otherwise sit above
        the message that provoked it. Stable, so equal stamps keep their
        insertion order.
        """
        received, sent, notes = self.counts()
        lines = [raw_header(title=title, fields=fields, live=False)]
        lines += [event.render() + "\n"
                  for event in sorted(self.events, key=lambda e: e.at_s)]
        if not received:
            lines.append("\n# Not a single frame received.\n")
        lines.append(raw_trailer(received=received, sent=sent, notes=notes))
        return "".join(lines)


def raw_header(*, title: str, fields: dict[str, str], live: bool) -> str:
    """Everything above the first byte.

    The header carries provenance and the body carries bytes. Keeping the
    two apart matters more here than anywhere else in this project: the
    body is the measurement, and the day somebody re-derives the decoding
    it must be possible to say which bytes came off the wire without
    trusting a single line above them.

    **`live` changes what the header promises, not what it contains.** A
    live record is written in arrival order and may end anywhere; a
    report built in one piece is sorted and always ends where it meant
    to. A reader has to be told which one is in front of them, because
    the two look identical from the third line down.
    """
    lines = [f"# {title}",
             "# RAW CAPTURE, nothing decoded. The decoding is in the",
             "# file beside this one and can be repeated; this capture",
             "# cannot (AUFTRAG.md 101.5, 101.7).",
             "#"]
    if live:
        lines += [
            "# WRITTEN LIVE: every line reached the disk as it happened,",
            "# not at the end of the run (88.5). A run that stops in the",
            "# middle leaves everything up to that point. **Complete only",
            f"# if the last line reads {RECORD_END!r}.**",
            "#",
        ]
    for name, value in fields.items():
        lines.append(f"# {name + ':':<22}{value}")
    lines += [
        "#",
        "# Time in ms since the input port was opened, stamped when the",
        "# frame reached this process - not when it left the wire.",
    ]
    if live:
        lines += [
            "# Lines are in the order this process wrote them, which is",
            "# not always stamp order: a frame can arrive while a send is",
            "# still returning. THE STAMP IS THE RECORD - sort by it. The",
            "# trailer says how many lines were out of order.",
        ]
    lines += [
        f"# {OUTGOING} = sent by us   {INCOMING} = received   {NOTE} = note",
        "#",
    ]
    return "\n".join(lines) + "\n"


def raw_trailer(*, received: int, sent: int, notes: int,
                out_of_order: int = 0, fields: dict[str, str] | None = None,
                ) -> str:
    """The end of the record, and the proof that it has one.

    The counts are in it so that a file which was cut off on a line
    boundary is still recognisable as short: the marker alone says the
    tool got here, the numbers say what it had by then, and a reader can
    compare them with the lines above.
    """
    lines = ["#"]
    for name, value in (fields or {}).items():
        lines.append(f"# {name + ':':<22}{value}")
    order = ("" if not out_of_order
             else f" {out_of_order} line(s) out of stamp order.")
    lines.append(f"{RECORD_END} - {received} received, {sent} sent, "
                 f"{notes} notes.{order}")
    return "\n".join(lines) + "\n"


def _fsync_directory(directory: Path) -> None:
    """Make a name durable, not only its content.

    Best-effort, exactly as in `write_report`: it fails on filesystems
    that do not allow opening a directory for it, and a file that is
    safely written but whose directory entry is not yet durable is still
    far better than the previous state. It does not raise.
    """
    try:
        handle = os.open(directory, os.O_RDONLY)
    except OSError:  # pragma: no cover - depends on the filesystem
        return
    try:
        os.fsync(handle)
    except OSError:  # pragma: no cover - depends on the filesystem
        pass
    finally:
        os.close(handle)


#: What is said **under** an `Input loss` line that carries a number,
#: and only then (Aufgabe 103, Punkt 2). The `^` points at the number,
#: and the sentence continues the `FRAMES ARE MISSING` the value ends
#: on, so that the two read as one statement.
#:
#: **Deliberately free of "above" and "below".** In `probe_reject` the
#: four verdict lines stand over it, in `probe_iam` the verdict
#: (`A G1 answered` / `No IAm`) comes after the file paths, further
#: down. A caveat that named a direction would be wrong in one of the
#: two tools, and a wrong pointer is worse than none.
LOSS_CAVEAT = (
    "^ so every judgement of this run is about what arrived here, not",
    "  about what the G1 sent: an ACK or a refusal that is absent may",
    "  have been discarded rather than never sent.",
)


class InputLoss:
    """What ALSA dropped, on its way into the record - **twice.**

    **Aufgabe 91.** An input pool that runs full drops frames and
    announces it only on `stderr`, where nothing reads it: the record
    would be short, would carry its end marker, and would look whole.
    That is the state 105.10 and 108.5 are about, one layer lower -
    there the file was missing, here the file is there and lies by
    omission.

    Hand it to `backend.open_input(..., on_loss=...)`; the backend calls
    it once, when the port closes, with the number of events the
    sequencer could not take (`ports.input_events_lost`).

    **And `poll` puts it where it happened** (Aufgabe 92). Read only at
    the close, the note carried the timestamp of the port closing: in
    the run of 91 it said 3 008 ms for a burst that happened at 70 ms,
    which for a session at the instrument is the difference between
    *this run is unusable* and *the burst at 70 ms lost frames, the rest
    stands*. The listening loops now ask between their own ticks, and
    each increase gets the timestamp of the tick that saw it.

    **The resolution is the tick and no better, and where there are no
    ticks there is none.** A loop asks every 10 ms; the gap a
    `PortSender` sleeps after a message has no ticks at all, so a loss
    inside the 79 ms after a full packet is reported at the first tick
    of the window that follows it. Tightening that would mean reading
    `/proc` from inside the sender, which is the wrong layer for it.

    **Two places, because one of them is not enough.** The note goes on
    the timeline, where a person reading the record at the instrument
    sees it. But the read-back that `verdict` is built on skips every
    `#` line - measured, not assumed - so a program replaying the record
    would judge it as if nothing had gone missing. `field` therefore
    puts the same fact in the trailer, next to `Closing packet`, where
    it survives being read by a machine. It is written **always**, `none`
    included: "asked and nothing lost" and "never asked" are different
    statements and a record has to be able to make both.

    **Three places, because two of them were not enough either**
    (Aufgabe 103). Both of the above are files. At the instrument the
    screen is what is read, and there the tool said "it was accepted"
    while the doubt about that verdict sat in a file nobody had open
    yet - a judgement that does not follow from the data, which is the
    case 108.2 is about. `screen` therefore says the same thing a third
    time, on `stderr` next to the four verdict lines and in the head of
    the decoded file, where it is read while the run is being evaluated
    and the screen is long gone.
    """

    def __init__(self, capture: "Capture") -> None:
        self._capture = capture
        #: Events ALSA discarded, `None` while unknown or unasked.
        self.lost: int | None = None
        #: Whether anything answered at all.
        self.asked = False
        #: How much of `lost` has already been put on the timeline.
        #: **The guard against counting twice**: the close reports the
        #: run's whole total, and whatever a tick has already named must
        #: not be said a second time.
        self.noted = 0
        #: The increases, in the order they were seen. Their sum is
        #: `lost` - the demonstration of Aufgabe 92 checks exactly that,
        #: because two numbers that are supposed to agree and are never
        #: compared are two numbers.
        self.steps: list[int] = []

    def poll(self, port) -> None:
        """Ask the port now. Called from a listening loop, every tick.

        Cheap enough to do at 10 ms: one `/proc` read and one search.
        Measured in 92 against the gaps it sits in.
        """
        self._record(port.events_lost())

    def __call__(self, lost: int | None) -> None:
        """The port closed. The last word on the run's total."""
        self.asked = True
        self._record(lost)

    def _record(self, lost: int | None) -> None:
        if lost is None:
            return
        self.asked = True
        self.lost = lost
        if lost <= self.noted:
            return
        more = lost - self.noted
        self.noted = lost
        self.steps.append(more)
        # **The increase first, the total after it.** What a reader wants
        # at this line is what went missing *here*; the running total is
        # for tying the line to the trailer.
        # **Pool or queue** (Aufgabe 550; Bericht 549, B3): since 549 the
        # count includes rtmidi's queue (`ports._RtMidiInput.events_lost`),
        # where an overrun is a suspicion rather than a reading. Keeps
        # "discarded N events here", which `tools/pruefstand/eichung92.py`
        # reads.
        self._capture.note(
            f"INPUT OVERRUN: the input discarded {more} events here "
            f"({lost} so far in this run) - in the ALSA input pool, or "
            "possibly in rtmidi's queue - FRAMES ARE MISSING FROM THIS "
            "RECORD. The number counts pool cells and suspected queue "
            "overruns, not frames."
        )

    def field(self) -> dict[str, str]:
        """The trailer entry. See the class docstring for why it exists."""
        if not self.asked or self.lost is None:
            return {"Input loss": "unknown - the pool could not be read"}
        if not self.lost:
            return {"Input loss": "none"}
        return {"Input loss": f"{self.lost} ALSA events discarded (pool "
                              f"cells, not frames) - FRAMES ARE MISSING"}

    def screen(self, *, column: int) -> list[str]:
        """The same fact for a screen: the line, and the caveat under it.

        `column` is where the values of the lines around it begin, so
        that this one lines up with them and the `^` of `LOSS_CAVEAT`
        lands under the number it is about.

        **The line comes always, all three states word for word as in
        `field`.** One that appeared only on a loss would be ambiguous
        in exactly the place it matters: absent, a reader could not tell
        *nothing was lost* from *nobody asked*. Its presence is itself
        half the answer.

        **The caveat only with a number, and as a line of its own.**
        Both were decisions (103.2):

        * *Own line, not a tail on the first.* The `Input loss` line is
          a measurement - a number and its unit - and `eichung91` and
          `eichung92` read exactly that shape out of the record. The
          caveat is not a measurement but a statement about the *other*
          lines. Hung on the end of the first, it would make one line
          that is half reading and half verdict, and it would have to be
          short enough for the column layout - which is how a caveat
          shrinks to "(unsafe)" and gets skipped. On its own it has room
          to say **why** the verdict no longer carries.
        * *Only with a number.* The ambiguity that forces the first line
          to be unconditional does not apply here: whether the caveat is
          missing because nothing was lost or because nothing was asked
          is answered by the line right above it, which always names its
          state. `unknown` gets none, because "the pool could not be
          read" already says that the check did not happen - claiming
          frames are missing there would be the same fault in the other
          direction.
        """
        (name, value), = self.field().items()
        lines = [f"{name + ':':<{column}}{value}"]
        if self.lost:
            lines += [" " * column + rest for rest in LOSS_CAVEAT]
        return lines


#: What is said about a frame that arrived before anything was sent.
#: It is a real case and not a defect: the G1 buffers and dumps its
#: backlog the moment the port opens (105.6), so a capture routinely
#: starts with frames that answer nothing at all.
NOTHING_YET = "nothing sent yet"


@dataclass(frozen=True)
class Attributed:
    """One incoming frame, and **what was sent last before it arrived.**

    **This is 87.3 in one dataclass, and 105.2 is why it exists.** On
    2026-08-23 the tool reported "ACK, then refusal - the ACK comes on
    receipt". The timestamps said something else: the ACK came 70 ms
    after the data packet, the refusal 87 ms after the *closing* packet,
    five seconds later. The verdict had compared the order of two
    answers and never asked which question either of them answered.

    The attribution is deliberately dumb: the last thing on the wire
    before this frame arrived. It cannot be more than that from here -
    the G1 sends no correlation id, and nothing in the frame says what it
    is about. **So this is not "the packet that caused it", it is "the
    packet that was on the wire before it"**, and the report says so, so
    that a reader draws the conclusion instead of the tool.
    """

    event: Event
    #: The name of the last outgoing message, or `NOTHING_YET`.
    after: str
    #: When that message went out. `None` if there was none.
    after_at_s: float | None

    @property
    def delta_s(self) -> float | None:
        """How long after that message this frame arrived."""
        if self.after_at_s is None:
            return None
        return self.event.at_s - self.after_at_s


def attribute(capture: "Capture", name) -> list[Attributed]:
    """Every incoming frame with the outgoing message that preceded it.

    `name` turns an outgoing message into a short label; it is passed in
    rather than living here because `capture.py` knows about bytes and
    timestamps and deliberately not about what any of them mean.

    **Read from the same sorted timeline the raw file shows**, so the
    attribution a person reads off the record by eye and the one the
    verdict is built on cannot disagree.
    """
    ordered = sorted(capture.events, key=lambda e: e.at_s)
    out: list[Attributed] = []
    last_name, last_at = NOTHING_YET, None
    for event in ordered:
        if event.direction == OUTGOING:
            last_name, last_at = name(list(event.message)), event.at_s
        elif event.direction == INCOMING:
            out.append(Attributed(event, last_name, last_at))
    return out


class RecordingPort:
    """An opened output port that tells the capture what went out.

    **Wrapped around the port and not bolted onto the sender**, because
    of *when* the stamp is taken. `PortSender.__call__` sends, then
    sleeps out the gap that message owes the wire, and only then returns
    - so a tool that recorded the send after the call would stamp it 3 to
    40 ms late, and in a record whose whole statement is the *order* of
    two events that is not a rounding error, it is a wrong answer. Here
    the stamp is taken the moment the port has taken the bytes.

    A send that raises records nothing, which is the truth: those bytes
    did not go out.
    """

    def __init__(self, port, capture: "Capture") -> None:
        self._port = port
        self._capture = capture
        self.name = getattr(port, "name", "")

    def send(self, message) -> None:
        # **The stamp first, then the hold, then the bytes.** Everything
        # that arrives while the port has the message is written *after*
        # it in the live record, because it happened after it - see
        # `LiveRecord.hold`. Without the hold a loopback port, which
        # answers inside `send`, would file its echo above the message it
        # echoed, and 84's whole lesson about order would be undone by
        # the very change that was meant to make the record safer.
        stamp = self._capture.elapsed_s
        with self._capture.holding():
            self._port.send(message)
            self._capture.sent(message, at_s=stamp)


def provenance(**extra: str) -> dict[str, str]:
    """The header fields both tools share.

    **`Working tree` is in here on purpose.** A measurement is
    usually made from a working tree that is ahead of the last commit -
    this one certainly is, Aufgabe 84 ends without a commit - and a
    header that named only the commit would describe a state that never
    ran (`buildinfo.py`).
    """
    stand = buildinfo.current()
    modified = {True: "differs from the commit", False: "matches the commit",
                None: "unknown"}[stand.modified]
    fields = {
        "Date (local)": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Commit": stand.commit or "unknown",
        "Working tree": modified,
    }
    fields.update(extra)
    return fields


#: What a run produces: the raw record and the decoding beside it.
KINDS = ("raw", "decoded")


def run_base(directory: Path, stem: str, kinds=KINDS) -> str:
    """`<stem>-<Zeitstempel>`, and a counter if that is taken.

    **Never a fixed name, so a second run cannot overwrite the first.**
    At the instrument a measurement gets repeated - another slot, another
    cable, the passive path after the asking one - and the second run is
    not a correction of the first, it is a second measurement. Anything
    that had to be deleted to make room for it would be gone for good.

    **The counter is not belt-and-braces**, it is the case a test found:
    the stamp has one-second resolution, and two runs from one command
    line are easily inside one second. The stamp alone would have
    silently overwritten the first of them - the exact loss 101.7 is
    about, only faster.

    One base for both files of a run, so the pair keeps the same name and
    a raw record can never end up beside somebody else's decoding.
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    def frei(base: str) -> bool:
        return not any((directory / f"{base}-{kind}.txt").exists()
                       for kind in kinds)

    base = f"{stem}-{stamp}"
    if frei(base):
        return base
    zaehler = 2
    while not frei(f"{base}-{zaehler}"):
        zaehler += 1
    return f"{base}-{zaehler}"


def write_report(path: Path, text: str) -> Path:
    """Write one report through the archive guard, and say where.

    Through `guard_write` like every write in this package
    (`protection.py`): `--out-dir` takes a path from the command line,
    and the archive is one careless argument away.

    **The bytes are on the disk before this returns, not in a cache**
    (105.10, Aufgabe 87.4). On 2026-08-23 the machine froze a few seconds
    after a run; the tool had printed both paths, and neither file
    existed afterwards. `Path.write_text` closes the file, which hands
    the data to the kernel and no further - a page-cache write survives a
    crashing *process* and not a crashing *machine*, and the machine was
    the one that went. So: `fsync` on the file, then `fsync` on the
    directory, because the file's own sync says nothing about whether its
    name is in the directory yet.

    **And then it is looked at.** The caller prints a path afterwards,
    and the whole complaint in 105.10 is that the message ran ahead of
    reality - so the last thing here is a check that the file is there
    and the right size, raising `OSError` if it is not. A report that
    cannot be verified is reported as a failed write, and the tools
    already know what to do with that: the capture goes to stdout.

    The directory `fsync` is best-effort (`_fsync_directory`).

    **This is still how the *decoded* file is written, and only that
    one** (88.5). The decoding is derived and can be redone from the raw
    record at any time, so there is nothing in it worth streaming; the
    raw record goes through `LiveRecord` instead, because it is the one
    thing a crash can destroy for good.
    """
    target = guard_write(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    with open(target, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    _fsync_directory(target.parent)
    if not target.exists() or target.stat().st_size != len(data):
        raise OSError(
            f"{target} was written but is not there afterwards - the "
            "message must not run ahead of the file (105.10)"
        )
    return target


#: Whether a live record calls `fsync` after every single line.
#:
#: The two modes protect against different things and they do not cost
#: the same:
#:
#: * `flush` alone hands the line to the kernel. It survives the process
#:   dying - an exception, a segfault, a `kill -9`, an unplugged port -
#:   because the page cache belongs to the kernel and not to us.
#: * `fsync` on top hands it to the disk. It also survives the *machine*
#:   dying, which is exactly the case of 2026-08-23.
#:
#: **Off, and it is the second one that is off, and that was measured
#: rather than assumed** (88.6, `tools/pruefstand/mitschnitt_kosten.py`,
#: 20 x 80 frames over Midi Through on the development laptop, none lost,
#: written to btrfs):
#:
#:     gaps between arriving frames    median     p95        worst
#:     no record at all                0.010 ms   0.028 ms   3.17 ms
#:     live, flush only                0.026 ms   0.053 ms   1.15 ms
#:     live, fsync per line            2.362 ms   2.899 ms   8.87 ms
#:
#: `fsync` costs **2.5 ms per line** on this filesystem. The fourteen
#: frames of 105.6 arrived inside 2.1 ms in all; written that way they
#: would have been spread over 35 ms, and the record would have been a
#: record of its own writing. `flush` costs 16 us on the median gap,
#: which is a twentieth of one DIN-MIDI byte (320 us at 31 250 baud).
#:
#: So the cheap mode is the default and the expensive one is
#: `--sync-record`, for a run where surviving the machine matters more
#: than the gaps. **What the default gives up is stated and not glossed
#: over** (88.9): with `flush` alone a machine that freezes still takes
#: whatever the page cache was holding.
#:
#: *[The same measurement written to `/tmp` says fsync costs 0.001 ms.
#: `/tmp` is tmpfs and fsync there does nothing at all - which is how
#: that number came about, and why the tool now names the filesystem
#: and warns.]*
SYNC_EVERY_LINE = False


class LiveRecord:
    """The raw record, on the disk **while the run is still going.**

    **Aufgabe 88.5. The case it exists for is 2026-08-23** (105.10,
    108.5): the development machine froze while `probe_reject` was
    running, the tool never reached its own write, and the two numbers
    that run was made for - the `type` of the ACK and the error code of
    the 167-byte packet - do not exist anywhere. The `fsync` of Aufgabe
    87 answers a different question. It makes a *finished* write
    durable; it has nothing to say about a run that never finishes.

    So: the header goes down when the port opens, every event goes down
    as it happens, and the trailer goes down when the tool is done. The
    file is never rewritten and never truncated - **the good record is
    never destroyed to make a better one**, which is the whole lesson of
    101.7 read forwards.

    What is given up for that is the sorting. `raw_report` orders by
    stamp; a record written as it happens cannot, because the order in
    which two threads reach this class is not the order of their stamps.
    The stamps themselves are untouched - they are taken in
    `Capture.on_message` and `RecordingPort.send` and only ever carried
    here - so the ordering is recoverable by anyone who sorts on column
    one, which is what `attribute` and `verdict` already do. The header
    says so and the trailer counts the lines it happened to.
    """

    def __init__(self, path: Path, *, title: str, fields: dict[str, str],
                 sync: bool = SYNC_EVERY_LINE) -> None:
        target = guard_write(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        #: Where it is being written. Named before the first line, so a
        #: tool can report the path it is *filling* rather than one it
        #: hopes to fill later.
        self.path = target
        self.sync = sync
        self.received = 0
        self.sent = 0
        self.notes = 0
        #: Lines whose stamp is below the line before them. Not a defect
        #: and not hidden: it is the price of writing in arrival order,
        #: and a number in the trailer is what makes it a known price.
        self.out_of_order = 0
        self._last_at: float | None = None
        self._bytes = 0
        #: Lines waiting for a send to finish, and how deep the hold is.
        self._held: list[Event] = []
        self._holding = 0
        #: A write that failed where it could not be raised - see
        #: `_flush_held`. Handed on at the next `event`.
        self.failure: BaseException | None = None
        # `Capture.on_message` runs on the MIDI reader's thread and
        # `sent`/`note` on the tool's. A `write` of one whole line is
        # atomic under the buffered writer's own lock, but `write` plus
        # `flush` plus `fsync` is three calls, and the counters above are
        # not atomic at all.
        self._lock = threading.Lock()
        self._handle = open(target, "w", encoding="utf-8", newline="\n")
        self._put(raw_header(title=title, fields=fields, live=True))
        # **Once, here.** A file whose name is not yet in the directory
        # is a file that survives nothing; after this the name is durable
        # and every later line only has to reach the file itself.
        _fsync_directory(target.parent)

    def _put(self, text: str) -> None:
        self._handle.write(text)
        # **Always flushed, whatever `sync` says.** Without it the line
        # sits in this process's own buffer, where a segfault takes it -
        # and then the record would be exactly as safe as the one this
        # class replaces, only harder to read.
        self._handle.flush()
        if self.sync:
            os.fsync(self._handle.fileno())
        self._bytes += len(text.encode("utf-8"))

    @contextmanager
    def hold(self):
        """Keep lines back for as long as a send is in the port's hands.

        **The one place where a line is not written the instant it
        exists, and the reason is order.** `RecordingPort` stamps an
        outgoing message *before* handing it to the port and files it
        *after* the port has taken it, because a send that raises must
        not leave bytes in the record that never went out. Anything that
        arrives in between therefore reaches this class first while
        carrying a later stamp - and on a loopback port that is not a
        rare race, it is every single frame: `FakeOutput` and Midi
        Through both answer inside `send`.

        So the lines that fall in that window are held, and written when
        it closes, in stamp order. **What that costs is stated rather
        than hidden**: for the length of one `send`, those lines are in
        memory and not on the disk. It is the only such window left, it
        is bounded by how long a port takes to accept a message, and
        that was measured too: over Midi Through a `send` returns in
        **0.0022 ms** (median of 1600, p95 0.007 ms, worst 0.11 ms -
        88.6). It is the price of a record that still reads forwards.

        Held lines are written even if the send raised: they arrived, and
        what did not happen is the *sending*, not the receiving.
        """
        with self._lock:
            self._holding += 1
        try:
            yield
        finally:
            self._flush_held()

    def _flush_held(self) -> None:
        with self._lock:
            self._holding = max(0, self._holding - 1)
            if self._holding or not self._held:
                return
            waiting = sorted(self._held, key=lambda e: e.at_s)
            self._held = []
            try:
                for event in waiting:
                    self._line(event)
            except Exception as exc:  # noqa: BLE001 - see below
                # **Kept, not raised.** This runs in the `finally` of
                # `RecordingPort.send`. An exception from here would
                # come out of a *send*, replace whatever really went
                # wrong there, and end a measurement over a full disk -
                # the one thing `Capture._add` exists to prevent. It is
                # handed on at the next event instead, through the path
                # that already knows what to do with it.
                self.failure = exc

    def event(self, event: Event) -> None:
        """One line, now. Called from whichever thread made the event."""
        if self.failure is not None:
            raise self.failure
        with self._lock:
            if self._holding:
                self._held.append(event)
                return
            self._line(event)

    def _line(self, event: Event) -> None:
        """Count it and put it down. **The lock is already held.**"""
        if self._last_at is not None and event.at_s < self._last_at:
            self.out_of_order += 1
        self._last_at = event.at_s
        if event.direction == INCOMING:
            self.received += 1
        elif event.direction == OUTGOING:
            self.sent += 1
        else:
            self.notes += 1
        self._put(event.render() + "\n")

    def finish(self, fields: dict[str, str] | None = None) -> Path:
        """Write the trailer, close, and **look at what is on the disk.**

        `fields` are the things that are not known until the end - for
        `probe_reject` whether the closing packet went out at all. They
        go here rather than into the header for the reason `RECORD_END`
        gives: the header must be writable before the run, or a crashed
        run loses its provenance.

        The check at the end is 105.10 (`write_report` does the same):
        the caller prints this path afterwards, and the complaint that
        started all of this was a message that ran ahead of its file.

        **Idempotent - and still not to be called from a `finally`.**
        A second call is harmless in itself: it finds the handle closed,
        writes nothing, and only repeats the check. But a `finally`
        would call it on exactly the paths where the run did *not* reach
        its end, and the trailer would then state the opposite of what
        it means. `__exit__` below refuses the trailer for that reason
        - see **No trailer from here** - and the test
        `test_ein_abgebrochener_lauf_sieht_nicht_aus_wie_ein_ganzer`
        holds `probe_iam` to it. Whoever wants an aborted run closed has
        to settle first how the record is to say that it was aborted;
        `probe_reject` has settled it, and its `Ctrl+C` note is how.

        **CORRECTION (Aufgabe 106).** This paragraph read: *"Idempotent,
        so a `finally` that calls it twice costs nothing."* That was an
        invitation to the one caller this class refuses to serve, and it
        described a pattern the tree has never had: the only `finally`
        anywhere near a `finish()` is in
        `tools/pruefstand/mitschnitt_kosten.py`, and it restores
        something else. Demonstrated rather than argued - built into
        `probe_iam`, the `finally` turns exactly one test red, and it is
        the one that carries the intent.
        """
        with self._lock:
            # A hold that never closed - only reachable if a send tore
            # the process open. The lines arrived; they go down.
            for event in sorted(self._held, key=lambda e: e.at_s):
                self._line(event)
            self._held = []
            if not self._handle.closed:
                if not self.received:
                    self._put("\n# Not a single frame received.\n")
                self._put(raw_trailer(received=self.received, sent=self.sent,
                                      notes=self.notes,
                                      out_of_order=self.out_of_order,
                                      fields=fields))
                # The trailer is the one line that is always synced: it
                # is the statement "this record is whole", and a
                # statement that outlives the bytes it is about would be
                # worse than no statement.
                os.fsync(self._handle.fileno())
                self._handle.close()
        _fsync_directory(self.path.parent)
        if not self.path.exists() or self.path.stat().st_size != self._bytes:
            raise OSError(
                f"{self.path} was written but is not there afterwards - the "
                "message must not run ahead of the file (105.10)"
            )
        return self.path

    def __enter__(self) -> LiveRecord:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        # **No trailer from here.** Leaving by way of an exception is
        # exactly the case the marker exists to make visible, and a
        # context manager that tidily marked it complete would be the
        # defect this class was built against.
        with self._lock:
            for event in sorted(self._held, key=lambda e: e.at_s):
                self._line(event)
            self._held = []
            if not self._handle.closed:
                self._handle.flush()
                self._handle.close()
        return False


def open_record(directory: Path, stem: str, *, title: str,
                fields: dict[str, str], sync: bool = SYNC_EVERY_LINE,
                ) -> tuple[LiveRecord | None, str | None, Exception | None]:
    """Claim a free name and open the raw record on it, **before the run.**

    Returns `(record, base, error)`; exactly one of `record` and `error`
    is set. `base` is the shared stem the decoded file is named from at
    the end, so the pair keeps one name (`run_base`).

    **A refused directory is found out here and not two minutes later.**
    That is a second gain from writing live, and it is worth naming: the
    old order ran the whole measurement and then discovered it had
    nowhere to put it - at an instrument, with a packet already sent and
    a synth already parked. Now the tool knows before it opens a port.

    It still does not *stop* for it. The measurement runs either way and
    the capture goes to stdout to be saved by hand, because a run that
    cannot be filed is not a run that should not happen - the tools have
    done that since Aufgabe 84 and the tests hold them to it.
    """
    try:
        base = run_base(directory, stem)
        record = LiveRecord(directory / f"{base}-raw.txt", title=title,
                            fields=fields, sync=sync)
    except (WriteIntoProtectedFolder, OSError) as exc:
        return None, None, exc
    return record, base, None
