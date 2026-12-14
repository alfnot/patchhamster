"""What MIDI ports exist, and choosing exactly one of them.

**The whole point of this module is that it refuses to guess.** A G1 has
no safe slot - every upload overwrites what is in the target slot - so a
port chosen by position is a patch destroyed on whichever device happened
to enumerate first. `choose` therefore has no default, no "first one
found", and no fallback: it matches, or it raises with the list of what
it saw.

Abbreviating is allowed and is not guessing. A caller who types
`Uno` when exactly one port contains `Uno` has named a port; a caller who
types `MIDI` when three do has not, and gets `AmbiguousPortName` with all
three spelled out. The exact full name always wins over a substring, so a
port whose whole name is contained in another's can still be picked.

The backend is behind a small interface for the same reason `hardware/`
has one: the tests must be able to exercise the choosing, the refusing
and the sending on a machine with no sequencer at all, and `fake.py`
provides that. `RtMidiBackend` is the real one, over `python-rtmidi` under
Linux and over `supriya-midi` on the Mac and under Windows (`supriya.py`).

**And it reports what ALSA dropped before we could read it**
(`input_events_lost`, Aufgabe 91). An input pool that runs full loses
frames and says so only on `stderr`; nothing reads that, so a record
could be short and still look whole. The counter that does not lie is
ALSA's own, and it is read when the port closes.
"""

from __future__ import annotations

import errno
import itertools
import os
import re
import sys
import threading
import time
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable


#: Where the ALSA sequencer publishes what every client's pools did.
#:
#: **This is a file and not a callback, and that was not the first
#: choice** (Aufgabe 91). `rtmidi.MidiIn.set_error_callback` looks like
#: the right hook and is blind to exactly this case: `alsaMidiHandler`
#: writes the overrun straight to `stderr` with `perror`, past RtMidi's
#: own error mechanism. Measured, both registration orders, 60 packets
#: with 55 to 59 lost: the callback fired **zero** times while the
#: message appeared on `stderr` as usual. It does fire for other errors
#: - `openPort` with a bad index reaches it - which is how the wiring
#: was confirmed rather than assumed.
SEQ_CLIENTS = "/proc/asound/seq/clients"

#: What our own input client is called on the sequencer, so that its
#: pool can be found again. The process id is in it because two runs on
#: one machine would otherwise be two clients of the same name.
#:
#: It is visible: `aconnect -l` and every other MIDI tool shows this
#: instead of the generic `RtMidiIn Client`. That is a small gain rather
#: than a cost - during a measurement it says which client is ours.
CLIENT_NAME = "g1patchhamster"


def is_own_port(name: str) -> bool:
    """Whether a listed port belongs to a PatchHamster process - **by its
    name, never by its number** (Aufgabe 510, B5).

    The named inputs of `RtMidiBackend.open_input` are writable, so every
    listing of outputs shows them: a running pre-listen server has two
    (`-0` from the instrument detection, `-1` held for the orders;
    measured in Aufgabe 510, C5), and the port dialog offered both as if
    they led to a synth. The client number moves with every start; the
    name is ours.

    >>> is_own_port("g1patchhamster-in-60491-0:RtMidi input 128:0")
    True
    >>> is_own_port("G1-Emu:PC Port 128:0")
    False
    """
    return name.startswith(CLIENT_NAME)


#: Distinguishes the inputs of one process. **Module level and not per
#: backend, and that cost a wrong measurement** (Aufgabe 91): the ALSA
#: client is *not* removed by `close_port`, and it stays listed in
#: `SEQ_CLIENTS` the whole time. A counter that restarted with each
#: `RtMidiBackend` therefore handed the second input of a process the
#: name of the first, and `input_events_lost` read the dead client's
#: block: two runs, one starved and one paced, both reported the same 17
#: lost events. A counter that reports the same number either way
#: measures nothing.
#:
#: **Nor is the client removed when the `MidiIn` object is collected**,
#: as this comment said until Aufgabe 549 (Bericht 548, B4 and W2):
#: python-rtmidi 1.5.8 frees it only in `delete()` - its `__dealloc__`
#: tests `hasattr(self, "thisptr")`, which is false for a `cdef` field -
#: so without `delete()` it lived until the process ended. Measured: three
#: closed and collected inputs, three clients left; `SequencerFull` after
#: 61 inputs in one process. `_RtMidiInput.close` calls `delete()` since
#: Aufgabe 549. The counter stays: two inputs open at the same time still
#: need two names.
_opened_inputs = itertools.count()

#: How long the reader thread of an input sleeps when rtmidi's queue is
#: empty (Aufgabe 549). One millisecond: at the highest rate measured
#: from a G1, 2 600 frames/s (Aufgabe 184), that is under three frames per
#: look. It is also the most a frame waits in the queue before
#: `on_message` sees it - the offset `capture`'s timestamps gained over
#: the callback, which delivered on arrival. A shorter tick buys nothing
#: against loss (the queue is the buffer, not the tick) and costs wake-ups.
INPUT_TICK_S = 0.001

#: How many frames rtmidi's queue of an input holds, of which one fewer
#: can be used (Aufgabe 549). Without a callback this queue is the only
#: buffer between the sequencer and Python, and rtmidi drops a frame when
#: it is full and says so only on `stderr` - the overrun of Aufgabe 91 one
#: layer up. python-rtmidi's default of 1024 holds 0.39 s at 2 600
#: frames/s; 16 384 holds 6.3 s. A reader that is only as late as the tick
#: needs a handful of places; the rest is for a reader that does not get
#: the GIL for a while. The cost is 32 bytes per place (`MidiMessage`: a
#: vector and a double), 512 KiB per open input. A full queue cannot be
#: ruled out, so the reader counts the one sign of it that it can see
#: (`_RtMidiInput.queue_overruns`).
INPUT_QUEUE_LIMIT = 16384

#: How long `close` lets the reader hand on what is still queued
#: (Aufgabe 549). A bound in time and not in frames: a reader slower
#: than the sender never sees the queue empty. The first bound, one
#: queue's worth, turned that into a close of 16 384 x 20 ms, about
#: 5.5 minutes - block G of the bench, 20 ms per frame at 100 frames/s,
#: 10 of 10 closes past the deadline. 0.1 s is a few thousand frames
#: of a realistic callback (26 us each with capture and ACK reader,
#: Abschnitt 88.6) and a twentieth of the bench's 2 s deadline.
INPUT_DRAIN_S = 0.1


def input_events_lost(client_name: str, path: str = SEQ_CLIENTS) -> int | None:
    """`Alloc failures` of that client's **input** pool, or `None`.

    The number of events the sequencer could not put into the pool
    because it was full - which is to say, frames that were dropped
    before this process ever saw them. A fresh client starts at zero and
    `open_input` makes a fresh one, so it counts exactly one run.

    **It is a count of pool cells, not of frames**, and the caller has
    to say so wherever it prints it: 39 lost frames measured 17 here.
    What it is good for is the question "did anything get lost at all",
    and for that it was calibrated over 16 runs - eight starved, eight
    paced - with no false alarm and nothing missed (Aufgabe 91).

    `None` when the file, the client or the field is not there: this is
    Linux and ALSA only, and a missing number must read as *unknown*
    rather than as *nothing lost*.
    """
    try:
        text = Path(path).read_text()
    except OSError:  # pragma: no cover - no /proc, or no ALSA
        return None
    for block in text.split("\nClient "):
        # The name is quoted on the client's own line, which is the
        # first line of the block.
        if f'"{client_name}"' not in block.split("\n", 1)[0]:
            continue
        # **After `Input pool`, not anywhere in the block.** Every client
        # has an output pool with a counter of the same name directly
        # above it, and reading that one would report zero for ever.
        parts = block.split("Input pool", 1)
        if len(parts) < 2:
            return None
        found = re.search(r"Alloc failures\s*:\s*(\d+)", parts[1])
        return int(found.group(1)) if found else None
    return None


class MidiUnavailable(Exception):
    """No MIDI stack to talk to.

    Either the MIDI library of this platform is not installed (`rtmidi()`),
    or it is and the MIDI system would not open - under Linux, the ALSA
    sequencer. The second happens more often than it
    sounds: a sandbox with a minimal `/dev` and no `/dev/snd` produces
    exactly this, and the message says so, because the alternative is
    half an hour spent suspecting the MIDI code.

    Two cases are told apart by their own type, because each has a remedy
    of its own: `RtMidiMissing` (the first half) and `SequencerFull` (one
    case of the second).
    """


class RtMidiMissing(MidiUnavailable):
    """The MIDI library would not import - the first half of `MidiUnavailable`.

    `python-rtmidi` under Linux, `supriya-midi` on the Mac and under Windows,
    with no falling back from one to the other (Auftrag 244.7, F-6).

    Told apart since Aufgabe 581 (Auftraggeber 2026-10-30): on a machine
    without `python-rtmidi` the port dialog said "plug the interface in",
    and no cable brings a missing package. Raised only by `rtmidi()`.

    **Not remembered**: Python keeps no record of a failed import, so the
    next call imports again, and a package installed while the program
    runs is found then - measured in Bericht 581, A.1, with the directory
    the package lands in already on `sys.path`.
    """


class SequencerFull(MidiUnavailable):
    """The ALSA sequencer is there, and has no client left to give.

    The one case of `MidiUnavailable` that has a remedy a user can carry
    out (Aufgabe 424, E3): the kernel hands out 64 clients to programs
    (`max clients : 192`, of which 0 to 127 are its own; Bericht 221,
    Teil C), and when they are all taken, every new `MidiOut` or `MidiIn`
    fails - on 2026-09-06 with `open /dev/snd/seq failed: Cannot allocate
    memory` (Auftrag 137). Ending the programs that hold them is the
    remedy, and the only one: no cable and no interface brings a client
    back. Told apart from the rest by `sequencer_full`, never by the
    wording of rtmidi's own message, which names no cause.
    """


class InterfaceMissing(MidiUnavailable):
    """The input an order needs is gone from the list, and so is its device.

    Aufgabe 630 (628 F-2 (a)): raised by `vorhoer_diener.HeldPorts` when the
    name is not listed and no listed name is the same device under other
    connection numbers. **Not every name that is no longer listed is this**:
    an interface plugged back in under a new ALSA number gives the same words,
    and stays a plain `MidiUnavailable` - the interface is there. Told apart by
    this type, never by the wording.
    """


class PortNotFound(Exception):
    """Nothing matched the name the caller asked for."""


class AmbiguousPortName(Exception):
    """More than one port matched. Refused rather than resolved."""


@dataclass(frozen=True)
class Port:
    """One port: the index the backend wants, and the full name.

    The name is what gets printed before anything is sent. It is the
    whole name as the backend reports it, client and port number
    included - `Midi Through:Midi Through Port-0 14:0` - because a
    shortened name in a confirmation line is a confirmation of something
    else.
    """

    index: int
    name: str

    def __str__(self) -> str:
        return f"{self.name} (Index {self.index})"


@runtime_checkable
class Backend(Protocol):
    """What this package needs from a MIDI library.

    Four methods, so that `fake.py` can be a stand-in worth trusting.
    Anything larger would be a description of `python-rtmidi` rather than
    of what is used.
    """

    def output_names(self) -> list[str]: ...

    def input_names(self) -> list[str]: ...

    def open_output(self, index: int): ...

    def open_input(self, index: int, on_message, on_loss=None): ...


def uses_supriya() -> bool:
    """Whether MIDI on this platform goes through `supriya-midi`.

    The Mac and Windows, and nothing else: Linux stays on `python-rtmidi`
    (Entscheid F-4 (b), Auftrag 239), and so does an unknown system, as it
    gets ALSA from `backend_api`. Public since Aufgabe 621: the window and the
    preview choose their sentence for a missing package by the same answer.
    """
    return sys.platform == "darwin" or sys.platform.startswith("win")


def rtmidi():
    """The `rtmidi` module or its stand-in, or a sentence saying why not.

    Imported here rather than at module scope: the library is optional,
    and Auftrag Abschnitt 8 requires indexing, classifying and browsing to
    work without any of the hardware side present.

    **On the Mac and under Windows this is an object from `supriya.py`**
    that answers like the module (V-A, Auftrag 244.7), and only that:
    `python-rtmidi` is not tried there, installed or not (F-6). Everything
    below this function is the same on all three.
    """
    if uses_supriya():
        from g1patchhamster.midi import supriya

        try:
            return supriya.stand_in()
        except ImportError as exc:
            raise RtMidiMissing(
                "supriya-midi is not installed - `pip install "
                "g1patchhamster[midi]`"
            ) from exc
    try:
        import rtmidi as module
    except ImportError as exc:  # pragma: no cover - depends on the machine
        raise RtMidiMissing(
            "python-rtmidi is not installed - `pip install "
            "g1patchhamster[midi]`"
        ) from exc
    return module


#: The device every ALSA sequencer client is opened through - by
#: `snd_seq_open` in libasound, and so by every `rtmidi.MidiOut()`.
SEQ_DEVICE = "/dev/snd/seq"


def sequencer_full(device: str = SEQ_DEVICE) -> bool:
    """Whether the sequencer refuses a new client **for lack of room**.

    Asked only after a client would not open, and asked of the kernel
    rather than of rtmidi: rtmidi reports every failure of `snd_seq_open`
    with the same sentence and no cause, while the kernel's answer to
    opening the device is the errno itself. **`ENOMEM` is the full
    table** - `snd_seq_open` in the kernel answers it when no client
    number is left (`seq_clientmgr.c`; the "Cannot allocate memory" of
    Auftrag 137). A missing device (`ENOENT`, the sandbox), a refused one
    (`EACCES`) or any other errno is not "full" and stays the general
    `MidiUnavailable`.

    Opening the device makes a client when there is room, and it is
    closed again at once; when there is none, nothing is made. False
    when the device opens - the table had room after all, so whatever
    failed was something else.
    """
    try:
        fd = os.open(device, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as exc:
        return exc.errno == errno.ENOMEM
    os.close(fd)
    return False


def _release(handle) -> None:
    """Give a listing handle's ALSA client back **now**.

    `del handle` does not (Aufgabe 424, Teil B): python-rtmidi says so in
    its own docstring of `delete` - "the destruction of the C++ instance
    may be delayed for an arbitrary amount of time, until the Python
    garbage collector cleans up the instance". Measured on 2026-10-09 at
    the device (Bericht 423, Teil D): one `RtMidiOut Client` per opening
    of the port dialog, all of them still there when the window closed,
    and so one of the 64 places gone each time.

    `delete()` frees the C++ object and with it the client. The handle is
    unusable afterwards, which is why this is only ever called on a
    handle that was made for one question and has answered it.
    """
    handle.delete()


class _RtMidiOutput:
    """One opened output port. Closed explicitly, not at garbage collection."""

    def __init__(self, handle) -> None:
        self._handle = handle
        self._closed = False

    def send(self, message: list[int]) -> None:
        # Since `close` deletes the handle, a send after it would be a
        # segmentation fault rather than a send to a closed port.
        if self._closed:
            raise RuntimeError("send on a closed MIDI output")
        self._handle.send_message(message)

    def close(self) -> None:
        # **Once**, as for the input: after `delete()` every call on the
        # handle is a segmentation fault (python-rtmidi says so).
        if self._closed:
            return
        self._closed = True
        try:
            self._handle.close_port()
        finally:
            # **And the client given back** (Bericht 550, B2): an
            # output's client outlives `close_port` exactly as an input's
            # does - see `_opened_inputs`.
            self._handle.delete()

    def __enter__(self) -> _RtMidiOutput:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        self.close()
        return False


class _RtMidiInput:
    """One opened input port, read by a thread of its own.

    `ignore_types(sysex=False)` is not optional and not a preference:
    python-rtmidi drops SysEx by default, so a reader left at the default
    would report a perfectly working port as receiving nothing. That is
    the failure mode this module exists to avoid producing.

    **Polled, not called back** (Aufgabe 549, W1 of Bericht 547). Until
    then rtmidi called `on_message` from its own reader thread, which had
    to take the GIL for every frame - and `close_port` joins that thread
    while holding the GIL. A frame arriving in that moment hung the
    process for good (Auftrag 123.6, 128.7; Bericht 548: 82 hangs in
    20 000 closes at 100 frames/s). Without a callback, rtmidi's reader
    never enters Python: it puts each frame into its queue, and `_read`
    takes them out with `get_message` and hands them on. `close` stops
    that thread first, with a plain `join`, and only then closes the
    port - by then nothing is waiting for the GIL.
    """

    def __init__(self, handle, on_message, client_name: str = "",
                 on_loss=None) -> None:
        self._handle = handle
        self._on_message = on_message
        self._client_name = client_name
        self._on_loss = on_loss
        #: What ALSA dropped, filled in by `close`. `None` until then,
        #: and `None` afterwards if the pool could not be read at all.
        self.lost: int | None = None
        #: How often rtmidi's queue may have run full, cumulative. Read
        #: into `events_lost` - see `_take`.
        self.queue_overruns = 0
        #: The longest run of frames taken without the queue running dry:
        #: how close it came to `INPUT_QUEUE_LIMIT`. For measurements.
        self.deepest = 0
        self._run = 0
        self._limit = INPUT_QUEUE_LIMIT
        self._closed = False
        self._handle_gone = False
        self._stop = threading.Event()
        # **A daemon**, so that an input somebody forgot to close cannot
        # keep the interpreter from exiting. Named after the client, so
        # that a `py-spy` stack says whose reader it is.
        self._thread = threading.Thread(target=self._read,
                                        name=client_name or "midi-in",
                                        daemon=True)
        self._thread.start()

    def _read(self) -> None:
        while not self._stop.is_set():
            if not self._take():
                self._stop.wait(INPUT_TICK_S)
        if self._handle_gone:
            return  # closed from inside `on_message`: nothing left to read
        # **What is already queued still goes out**: the callback had
        # every frame on arrival, and a frame that came in during the
        # last tick before `close` belongs to the run as much as one
        # that came earlier. For `INPUT_DRAIN_S` at most, so that a
        # reader slower than the sender still ends; what is left then
        # is not handed on.
        deadline = time.monotonic() + INPUT_DRAIN_S
        while time.monotonic() < deadline and self._take():
            pass

    def _take(self) -> bool:
        """Hand on one frame; `False` when the queue was empty."""
        got = self._handle.get_message()
        if got is None:
            self._run = 0
            return False
        # **A full queue is the only place rtmidi drops a frame, and it
        # is visible from here**: emptying a full queue takes `limit - 1`
        # frames without one empty look in between, so a run that long
        # is a possible overrun. Possible, not certain - a reader that
        # caught up just before the edge gives the same run - and it is
        # counted rather than left on `stderr`, where rtmidi puts it.
        self._run += 1
        self.deepest = max(self.deepest, self._run)
        if self._run >= self._limit - 1:
            self.queue_overruns += 1
            self._run = 0
        try:
            self._on_message(got[0])
        except Exception:  # noqa: BLE001 - one frame must not end the reading
            # The callback path read on after an exception and said
            # nothing (measured in Aufgabe 549). Reading on stays; the
            # silence does not.
            traceback.print_exc()
        return True

    def events_lost(self) -> int | None:
        """What ALSA has dropped **so far**, read now.

        Added in Aufgabe 92 so that a listening loop can ask between two
        of its own ticks and put the answer on the timeline where it
        happened. Until then the pool was read once, at `close`, and the
        note carried the timestamp of the port closing rather than of
        the loss - in the run of 91 that was 3 008 ms for a burst that
        happened at 70 ms.

        The value is cumulative for this client, so a caller that wants
        an increase has to keep the previous one (`capture.InputLoss`).

        **And it includes rtmidi's queue since Aufgabe 549**
        (`queue_overruns`): without a callback a drop happens there and
        not in the pool, and a count that left it out would say *nothing
        lost* about a record that is short. Pool cells plus possible
        overruns are two units in one number; what the number is good
        for stays the same - whether anything got lost at all.
        """
        pool = (input_events_lost(self._client_name)
                if self._client_name else None)
        if not self.queue_overruns:
            return pool
        return (pool or 0) + self.queue_overruns

    def close(self) -> None:
        # **Once.** After `delete()` every call on the handle is a
        # segmentation fault (python-rtmidi says so), not an error.
        if self._closed:
            return
        self._closed = True
        # **The reader first, with a plain `join`.** While the caller
        # waits here it does not hold the GIL, and rtmidi's own reader,
        # which `close_port` joins below with the GIL held, never needs
        # it: there is no callback. Not joined from the reader itself
        # (a `close` inside `on_message`), which would wait for its own end.
        self._stop.set()
        if self._thread is not threading.current_thread():
            self._thread.join()
        # **The pool is read before the port is closed**, because a
        # client that has gone leaves no block behind to read. After the
        # reader, so that its last overruns are in the count.
        self.lost = self.events_lost()
        try:
            self._handle.close_port()
        finally:
            # **And the client given back** (Bericht 548, B4):
            # `close_port` leaves it, and python-rtmidi never frees it
            # on collection either - see `_opened_inputs`.
            self._handle.delete()
            self._handle_gone = True
        if self._on_loss is not None:
            # **Reported on the way out and not raised.** A record that
            # is short is still the measurement; ending the run over it
            # would throw away the frames that did arrive.
            self._on_loss(self.lost)

    def __enter__(self) -> _RtMidiInput:
        return self

    def __exit__(self, *exc_info: object) -> bool:
        self.close()
        return False


def backend_api(module):
    """Die Rückwand dieser Plattform, als Konstante des `rtmidi`-Moduls.

    **Benannt und nicht geerbt, auf allen drei Plattformen.**
    `rtmidi.MidiOut()` ohne API-Argument nimmt irgendeine der
    einkompilierten Rückwände, und auf einer Maschine mit laufendem JACK
    ist das nicht ALSA (`API_UNIX_JACK` ist in diesem Bau einkompiliert,
    Aufgabe 201). Was für JACK gegen ALSA gilt, gilt auf jeder Plattform,
    auf der mehr als eine Rückwand gebaut wurde - deshalb hat jeder Zweig
    hier seine Konstante und keiner überlässt die Wahl der Bibliothek.

    Der Aufbau ist der von `index/location._data_dir_for`: macOS, dann
    Windows, dann der Rest als `else`. Ein unbekanntes System bekommt
    damit ALSA, also das Verhalten von vor Aufgabe 201, und keinen
    Fehler.
    """
    if sys.platform == "darwin":
        # Seit Aufgabe 620 ist `module` hier das Stellvertreter-Objekt. Am G1
        # gefahren hat diese Rückwand das Messskript aus Bericht 584, nicht
        # diese Kapsel: R3 ist am G1 nie gelaufen (Auftrag 244.6), die Prüfung
        # steht in Bauschritt 4.
        return module.API_MACOSX_CORE
    if sys.platform.startswith("win"):
        # Unter Windows ebenso: das Messskript aus Bericht 585, nicht die Kapsel.
        return module.API_WINDOWS_MM
    return module.API_LINUX_ALSA


class RtMidiBackend:
    """RtMidi, through `python-rtmidi` or `supriya-midi`, backend pinned.

    Both libraries bind RtMidi, which is what the name says; `rtmidi()`
    chooses between them. Under Linux this is `python-rtmidi` over ALSA,
    pinned to ALSA on purpose: `rtmidi.MidiOut()` without an API argument
    picks whichever backend it was built with, and on a machine with JACK
    running that is not ALSA. The whole of A6 is measured against ALSA
    sequencer ports, so the API is named rather than inherited.
    """

    def __init__(self) -> None:
        self._rtmidi = rtmidi()

    def _make(self, kind: str, name: str | None = None, **options):
        try:
            api = backend_api(self._rtmidi)
            if name is None:
                return getattr(self._rtmidi, kind)(api)
            return getattr(self._rtmidi, kind)(api, name=name, **options)
        except Exception as exc:  # noqa: BLE001 - rtmidi raises its own types
            # Deliberately broad: rtmidi raises `SystemError` here, which
            # says nothing about MIDI, and the usual cause is an
            # environment without /dev/snd rather than a defect.
            if uses_supriya():
                # No ALSA there, so nothing to ask it and nothing to say about
                # it. `sequencer_full` would itself fall over under Windows,
                # which has no `os.O_NONBLOCK` (P3, Auftrag 238.6).
                raise MidiUnavailable(
                    f"the MIDI system would not open ({type(exc).__name__}: "
                    f"{exc})"
                ) from exc
            if sequencer_full():
                # The one cause a user can do something about, asked of
                # the kernel (Aufgabe 424, E3) - see `SequencerFull`.
                raise SequencerFull(
                    f"the ALSA sequencer has no client left - all of its "
                    f"places for programs are taken "
                    f"({type(exc).__name__}: {exc})"
                ) from exc
            raise MidiUnavailable(
                f"the ALSA sequencer would not open ({type(exc).__name__}: "
                f"{exc}) - in a sandbox this usually means /dev/snd is "
                "missing"
            ) from exc

    def output_names(self) -> list[str]:
        handle = self._make("MidiOut")
        try:
            return list(handle.get_ports())
        finally:
            _release(handle)

    def input_names(self) -> list[str]:
        handle = self._make("MidiIn")
        try:
            return list(handle.get_ports())
        finally:
            _release(handle)

    def open_output(self, index: int) -> _RtMidiOutput:
        handle = self._make("MidiOut")
        try:
            handle.open_port(index)
        except BaseException:
            # **A failed open gives its client back too** (Bericht 549,
            # B9): the client exists from `_make` on, before `open_port`,
            # and nothing else would ever delete it. The caller sees the
            # same exception.
            handle.delete()
            raise
        return _RtMidiOutput(handle)

    def open_input(self, index: int, on_message,
                   on_loss=None) -> _RtMidiInput:
        # **Named, so that its pool can be found again** (`CLIENT_NAME`,
        # `input_events_lost`). Without a name of our own the sequencer
        # lists it as `RtMidiIn Client`, which is what every other
        # rtmidi program on the machine is called too.
        name = f"{CLIENT_NAME}-in-{os.getpid()}-{next(_opened_inputs)}"
        handle = self._make("MidiIn", name=name,
                            queue_size_limit=INPUT_QUEUE_LIMIT)
        try:
            handle.ignore_types(sysex=False, timing=True, active_sense=True)
            # **No callback** (Aufgabe 549) - see `_RtMidiInput`. The
            # reader starts after `open_port`, and nothing is lost in
            # between: without a callback, what arrives is queued until
            # it is read, which for a passive G1 detector includes the
            # announcement it was waiting for.
            handle.open_port(index)
        except BaseException:
            # The same for an input - see `open_output`.
            handle.delete()
            raise
        return _RtMidiInput(handle, on_message, name, on_loss)


def output_ports(backend: Backend) -> tuple[Port, ...]:
    return tuple(Port(i, name) for i, name in enumerate(backend.output_names()))


def input_ports(backend: Backend) -> tuple[Port, ...]:
    return tuple(Port(i, name) for i, name in enumerate(backend.input_names()))


def choose(ports: tuple[Port, ...], wanted: str) -> Port:
    """The one port the caller named, or an exception naming the rest.

    >>> ports = (Port(0, "Midi Through:Midi Through Port-0 14:0"),)
    >>> choose(ports, "Through").index
    0

    An empty `wanted` is refused rather than treated as "any": a shell
    variable that did not expand is the commonest way to arrive here with
    nothing, and "any" would then mean "the first one".
    """
    if not wanted or not wanted.strip():
        raise PortNotFound(
            "no port named - there is no default port and no first port; "
            f"choose one of: {_listing(ports)}"
        )

    exact = [p for p in ports if p.name == wanted]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        # Two ports with byte-identical names. ALSA allows it - two of the
        # same interface - and there is nothing left to tell them apart
        # by, so this refuses instead of taking the lower index.
        raise AmbiguousPortName(
            f"{len(exact)} ports are called exactly {wanted!r}; they cannot "
            f"be told apart by name: {_listing(exact)}"
        )

    partial = [p for p in ports if wanted in p.name]
    if len(partial) == 1:
        return partial[0]
    if not partial:
        raise PortNotFound(
            f"no port matches {wanted!r}; available: {_listing(ports)}"
        )
    raise AmbiguousPortName(
        f"{wanted!r} matches {len(partial)} ports: {_listing(partial)}"
    )


def _listing(ports: tuple[Port, ...] | list[Port]) -> str:
    if not ports:
        return "(none - nothing is offering a MIDI port)"
    return ", ".join(repr(p.name) for p in ports)
