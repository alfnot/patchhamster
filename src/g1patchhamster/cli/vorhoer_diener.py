"""The pre-listen server of Abschnitt 129: one detection, N transfers.

    g1patchhamster-vorhoer --port "USB Uno MIDI Interface MIDI 1"

A long-lived child for the window to talk to - today driven from a
terminal; wiring it to the window is deliberately not part of this. It
identifies the instrument **once** (`require_instrument`, up to three
requests), holds the output open from then on - the input only while an
order needs it, since Aufgabe 550 (`HeldPorts`) - and takes orders over
`stdin` for the life of the process. Each order is a transfer into a
named slot over the proven upload path: `transfer_core` does the
sending, and nothing here re-invents what `cli/upload.py` builds - the
capture, the loss bookkeeping, the ACK reader and the note are put
together the same way, from the same parts.

**The protocol is Variante A of Abschnitt 129.3**: one JSON object per
line in, one or more JSON lines out, and nothing else ever appears on
`stdout`. The announcements the transfer core makes on the way
(`on_notice`) go out as their own `{"notice": ...}` lines, never as
prose between them - the one contract the parent relies on is that
every stdout line parses. An order carries `{"id", "op", "path",
"slot"}`; every answer carries the order's `id` back.

**Since Aufgabe 218 the `ready` line carries the instrument** as well:
`firmware`, and `serial`/`device` where the answer had them. The four
fields it always had are untouched, and the new ones are simply absent
when no `IAm` was heard - a client that reads the line with `.get`
cannot tell the difference from the line it read before. The same
aufgabe adds the third real op, `{"id", "op": "iam"}`: one `IAm` round
over the held output (and, since 550, an input of its own), for a parent
that wants to know whether the instrument is still there without sending
a patch. See `_serve_iam`.

**Since Aufgabe 211 there is a second real op**: `{"id", "op": "slots"}`
asks all four slots what they hold, over the measured two-request path
of 128.13 and 130.5 (`RequestPatch` for the pid, `GetPatch Header` for
the name). The answer is one line with one entry per slot; a slot that
does not answer gets its finding written into its own entry and the
other three are asked anyway. See `_serve_slots`.

**A failed order does not end the server.** The answer says what
failed and the next order is read. Only a lost connection ends it: a
port that goes away mid-transfer cannot serve the next order, so that
one failure is final. And `stdin` giving EOF is the orphan guard of
Abschnitt 129.3: the parent is gone, the ports still open are closed in
order, the process ends with 0.

**That promise had a hole until Aufgabe 221**, and it is worth naming
because the shape of it will recur: `_serve` caught the two exceptions
`build_transfer` was documented to raise and let a third one through.
`ValueOutOfRange` descends from `Exception`, not from `ValueError`, so
`except (OSError, ValueError)` walked straight past it and a single
unsendable patch took the process with it. Whatever `build_transfer`
can raise must be named here by its own name; inheritance is not the
place to be economical.

**Each run leaves a raw record, and a ring keeps the last 50**
(Abschnitt 129.5, decision R-2). The record is the same live capture
the upload files, written as it arrives, so the run that just went
wrong is always still on disk. What the ring gives up is history:
counting over many runs is what `g1patchhamster-upload` by hand is
for, where the full archive rule holds unchanged. The decoded report
is not written here - it is derived and can be redone from the raw
file at any time, and a ring member's decoding would be deleted with
it anyway.
"""

from __future__ import annotations

import argparse
import json
import signal
import sys
import time
from collections import deque
from pathlib import Path

from g1patchhamster import archivort, buildinfo, livedata, weiche
from g1patchhamster.cli.upload import build_transfer
from g1patchhamster.index import location
from g1patchhamster.midi import detect as detect_module
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi import transfer_core
from g1patchhamster.midi.ack import AckReader, read_ack, read_rejection
from g1patchhamster.midi.capture import (
    KINDS,
    Capture,
    InputLoss,
    open_record,
    provenance,
)
from g1patchhamster.midi.detect import NoG1Heard
from g1patchhamster.midi.sender import (
    AckFailure,
    AckTimeout,
    AckWaitingUnavailable,
    PortSender,
    UploadRejected,
)
from g1patchhamster.parser.scan import parse_patch_file
from g1patchhamster.protection import WriteIntoProtectedFolder, guard_write
from g1patchhamster.sysex import slotnamen
from g1patchhamster.sysex.packets import (
    ACK_FLOOR_GAP_MS,
    SEND_STRAIGHT_THROUGH,
    SLOTS,
    WAIT_FOR_EACH_ACK,
    InterruptGuard,
    close_transfer,
    slot_label,
)
from g1patchhamster.sysex.serialize import UnknownModule, ValueOutOfRange
from g1patchhamster.ui import port_choice

#: How many runs the ring keeps. Abschnitt 129.5 decided the ring and
#: left the figure open; the client set it at 50 for this build. The
#: one place the number stands.
RING_RUNS = 50

#: The file-name stem every run of this server starts with. The ring
#: deletes by this prefix and by nothing else, so records other tools
#: keep in the same directory are never its to take.
RING_STEM = "vorhoer"

#: Where the runs go unless `--out-dir` says otherwise - **started from
#: the source**. Under `tests/reference/` like the upload's records and
#: for the same reason - the rule of Abschnitt 101.7. Neither the frozen
#: nor the installed program uses it: see `default_out_dir`.
DEFAULT_OUT_DIR = buildinfo.PROJECT_ROOT / "tests" / "reference" / "g1_vorhoer"

#: Where the runs go in the frozen and in the installed program, below
#: PatchHamster's data folder (`index.location.data_dir`, beside the
#: index). Aufgabe 703, decision D-129: frozen, `PROJECT_ROOT` is the
#: program's own folder, and L3 found the records there after uninstalling
#: (Bericht 701, B-4) - the uninstaller leaves them, and the next
#: installation asked whether to install into an existing folder. Aufgabe
#: 729, decision D-247: installed with `install.sh`, `PROJECT_ROOT` is
#: `…/venv/lib/python3.<x>`, and the records went into the venv (measured
#: in Bericht 729). The name keeps its word "frozen" from 703.
FROZEN_OUT_SUBDIR = Path("mitschnitte") / "g1_vorhoer"


def default_out_dir() -> Path:
    """Where the ring lives when `--out-dir` names nothing.

    Frozen (`weiche.frozen`) or installed (not `buildinfo.from_source_tree`,
    Aufgabe 729): `FROZEN_OUT_SUBDIR` below the data folder. From the
    source tree: `DEFAULT_OUT_DIR`. Both read when called, so that a test
    can bend them. Creates nothing - the folder comes with the first record
    (`capture.LiveRecord`), through `guard_write` like every write.
    """
    if weiche.frozen() or not buildinfo.from_source_tree():
        return location.data_dir() / FROZEN_OUT_SUBDIR
    return DEFAULT_OUT_DIR

#: How long one wait of the slots op may last - for the ACK and for the
#: section answer alike. It is the upload policy's ACK limit (NME's
#: `uploadAckTimeoutMs = 5000`), taken rather than invented: the
#: measured answers came in 9 to 31 ms, but a number of our own with no
#: source behind it would be a guess dressed as a measurement. What the
#: limit costs is visible in the worst case: a slot that never answers
#: `GetPatch Header` spends the full wait, and a G1 with four such
#: slots spends four of them.
SLOT_NAME_WAIT_MS = WAIT_FOR_EACH_ACK.timeout_ms

#: How often the slots op looks at its queue - `midi/ack.py`'s figure,
#: for `AckReader`'s reason.
SLOT_NAME_POLL_S = 0.001

#: The pause between one slot's exchange and the next. Four rounds
#: back to back is more than was ever measured (Aufgabe 211, F3); NME's
#: 40 ms inter-section floor is the only measured-adjacent pacing figure
#: this project has, so it stands here too.
SLOT_NAME_GAP_S = ACK_FLOOR_GAP_MS / 1000.0


#: The exit code of a server ended by SIGTERM through `_Ending` - the
#: number a shell reports for a process the signal killed (128 + 15), so
#: a parent reading the code learns the same either way. Which of the two
#: it was, the notice line says.
TERMINATED = 143


class _Terminated(Exception):
    """Raised by `_Ending` out of a wait or an op that owes nothing."""


class _Ending:
    """SIGTERM, caught - so that a transfer ends the way Ctrl+C ends it.

    **Why** (Aufgabe 521, C1): `packets.run_transfer` sends the closing
    packet in a `finally`, and Python runs no `finally` for a signal it
    has no handler for. The window ends a server with `terminate()` - in
    `abort_order` after fifteen seconds, in `close()` and `_abandon` after
    the EOF was not enough - and up to Aufgabe 520 a server ended that way
    mid-transfer left the G1 parked in the order's slot.

    Three places a SIGTERM can land, three answers:

    * **inside a transfer** - `InterruptGuard` holds SIGINT there, and the
      signal is handed to it as if it were Ctrl+C: the loop stops at the
      next packet boundary and the closing packet goes out. The order
      answers, and the loop in `main` ends after it.
    * **waiting for the next order** (`idle`) - nothing is owed; the wait
      ends at once.
    * **anywhere else** - an `iam` or `slots` round, the preparation of a
      transfer, the record: nothing is owed there either, and waiting for
      the op to finish could take longer than the parent's grace. It ends
      at once, as the wait does.

    **What it cannot do**: SIGKILL has no handler, and `abort_order` sends
    it two seconds after SIGTERM (`END_GRACE_SECONDS`) - a transfer still
    waiting for an ACK then (up to 5 s per packet) is cut without its
    closing packet. That case is the client's: it remembers the slot and
    the next server sends the packet first (`--close-first`, D1). On
    Windows `terminate()` is `TerminateProcess` and sends no SIGTERM
    (Auftrag 133.7) - this handler never runs there.

    Installed only where Python allows it, the main thread; elsewhere the
    server behaves as it did up to 520.
    """

    def __init__(self) -> None:
        self.requested = False
        self.idle = False
        self._previous = None
        self._installed = False

    def install(self) -> None:
        try:
            self._previous = signal.getsignal(signal.SIGTERM)
            signal.signal(signal.SIGTERM, self._caught)
        except (ValueError, OSError, AttributeError):
            self._installed = False
        else:
            self._installed = True

    def uninstall(self) -> None:
        if self._installed:
            signal.signal(signal.SIGTERM, self._previous)
            self._installed = False

    def _caught(self, signum: int, frame) -> None:
        self.requested = True
        interrupt = signal.getsignal(signal.SIGINT)
        if not self.idle and isinstance(getattr(interrupt, "__self__", None),
                                        InterruptGuard):
            # A transfer is running: its guard notes the stop and the
            # loop ends between two packets, closing packet included.
            interrupt(signal.SIGINT, frame)
            return
        raise _Terminated()


class _Lease:
    """One order's loan of a port: leaving it calls `on_release`.

    For the held output that is nothing at all - the port stays open.
    For the input it is the close (`HeldPorts._close_input`).
    """

    def __init__(self, port, on_release=None) -> None:
        self._port = port
        self._on_release = on_release

    def __enter__(self):
        return self._port

    def __exit__(self, *exc_info: object) -> bool:
        if self._on_release is not None:
            self._on_release()
        return False


class HeldPorts:
    """The output, held for the server's whole life; the input, per order.

    `transfer_core.run` opens and closes its ports through the backend
    it is handed. Handing it the real one would open and close the
    output on every order too - against the point of a server that pays
    its setup once (Abschnitt 129.3). So this stands in the backend's
    place for exactly the two calls `run` makes: it lends out the output
    it already holds and turns that close into a release. `detect.probe`
    makes the same two calls, which is what lets the `iam` op of Aufgabe
    218 ask over the held output without a second one being opened.

    **The input is not held since Aufgabe 550** (Weg e, Auftraggeber
    2026-10-26, on F1 of Bericht 549). Up to 549 it was opened here once
    and lent out like the output - and since 549 an open input is read
    by a thread that wakes every millisecond (`ports.INPUT_TICK_S`):
    0.8 % of a core and some 940 wake-ups a second for as long as the
    window was connected, for frames nobody between two orders wanted.
    The G1's unasked slot announcements (Abschnitt 128.11) had no run to
    belong to; they were dropped and counted in `idle_frames`, which
    nothing read. Now `open_input` opens a fresh input through the real
    backend for each order, and leaving the lease closes it; between
    two orders nothing listens and nothing wakes.

    * **The input first, always** - per order now. Every op asks for the
      input before its output lease and before its first send:
      `transfer_core.run` (pre-listen), `detect.probe` (`iam`),
      `_serve_slots`. With the output first, an answer could arrive at a
      port nobody is reading.
    * **Found by name, not by the start's index.** rtmidi opens an input
      by its position in the list of sources, and that list changes: the
      held output is itself a source and joins it the moment it opens,
      and every interface plugged in or out moves it. The index found
      at the start can name another port an order later - measured in
      Aufgabe 550, it named our own output; the name, which carries the
      client and port numbers, cannot. A name that is no longer listed
      is a lost connection, the one fatal case. Since Aufgabe 630 it says
      why when it can: `InterfaceMissing`, see `_why_lost`.
    * **Loss is the fresh client's own count.** Each order's input is a
      new ALSA client, so what its close reports (`on_loss`) is exactly
      that order's loss. The cumulative bookkeeping that stood here up
      to 549 has nothing left to do.

    The price is an ALSA client opened and closed per order, and a
    listing to find it by name; Bericht 550, Teil D, has the figures.
    """

    def __init__(self, backend, output_port: ports_module.Port,
                 input_port: ports_module.Port) -> None:
        self._backend = backend
        self._input_name = input_port.name
        self._lent = None
        self._output = backend.open_output(output_port.index)

    def _input_index(self) -> int:
        listed = ports_module.input_ports(self._backend)
        for found in listed:
            if found.name == self._input_name:
                return found.index
        reason = f"the input {self._input_name!r} is no longer listed"
        # Aufgabe 630: the same device under other connection numbers is an
        # interface plugged back in, not a missing one (`InterfaceMissing`).
        device = port_choice.device_name(self._input_name)
        if any(port_choice.device_name(found.name) == device for found in listed):
            raise ports_module.MidiUnavailable(reason)
        raise ports_module.InterfaceMissing(reason)

    def open_input(self, index: int, on_message, on_loss=None) -> _Lease:
        # `index` is the one found at the start, and deliberately unused:
        # see the class docstring.
        try:
            opened = self._backend.open_input(self._input_index(),
                                              on_message, on_loss=on_loss)
        except ValueError as exc:
            # rtmidi's `InvalidPortError`: the list moved between the
            # lookup and the open. Not a ValueError the callers know.
            raise ports_module.MidiUnavailable(
                f"the input {self._input_name!r} would not open: "
                f"{exc}") from exc
        self._lent = opened
        return _Lease(opened, self._close_input)

    def open_output(self, index: int) -> _Lease:
        return _Lease(self._output)

    def _close_input(self) -> None:
        lent, self._lent = self._lent, None
        if lent is not None:
            lent.close()

    def close(self) -> None:
        # Output first on the way down, the reverse of the way up - and
        # an input still lent out even if the output's close raises (a
        # SIGTERM between the open and its `with`): EOF means the parent
        # is gone and nobody would retry.
        try:
            self._output.close()
        finally:
            self._close_input()


def prune_ring(directory: Path) -> list[str]:
    """Drop the oldest runs until at most `RING_RUNS` are left.

    A run is everything that shares one `run_base` name - the raw
    record, and a decoding somebody may have derived beside it by hand.
    Grouped from the file names the way `open_record` builds them
    (`<stem>-<stamp>[-counter]-<kind>.txt`), and only names under this
    server's own stem are ever considered: records other tools keep in
    the same directory are not the ring's to take.

    Age is the files' mtime, not the stamp in the name: the stamp sits
    behind a label that can itself contain digits and dashes, and a
    parse that guessed where the label ends would age some runs wrong.
    Returns the bases that were dropped, oldest first.
    """
    if not directory.is_dir():
        return []
    runs: dict[str, list[Path]] = {}
    for kind in KINDS:
        suffix = f"-{kind}.txt"
        for path in directory.glob(f"{RING_STEM}-*{suffix}"):
            runs.setdefault(path.name[:-len(suffix)], []).append(path)
    surplus = len(runs) - RING_RUNS
    if surplus <= 0:
        return []

    def age(item) -> tuple[float, str]:
        base, files = item
        return min(f.stat().st_mtime for f in files), base

    dropped = []
    for base, files in sorted(runs.items(), key=age)[:surplus]:
        for file in files:
            # Through the guard, like every write in this package: a
            # ring that lets 50 runs age and then deletes is exactly
            # the case the guard exists for. A refusal raises out of
            # here; the caller turns it into a notice, because a ring
            # that cannot clean is a blemish and a server that died
            # over it would be an outage.
            guard_write(file).unlink()
        dropped.append(base)
    return dropped


class _FrameLog:
    """Frames from the held input, queued for the slots exchange.

    The same two-thread shape as `AckReader`: the backend's reader
    thread appends, the exchange pops, and `deque` makes that safe
    without a lock. It does not classify - the exchange does, because
    which frame counts as what depends on which slot is being asked.
    """

    def __init__(self) -> None:
        self.frames: deque[list[int]] = deque()

    def __call__(self, message) -> None:
        self.frames.append(list(message))


def _await(log: _FrameLog, entry: dict, slot: int, *, header: bool):
    """One wait of the slots exchange: the next frame that answers.

    With `header=False` it returns the first ACK for `slot` -
    **the first, deliberately**: one request earned between one and five
    byte-identical ACKs at the device, and 130.5 says a reader that
    expects exactly one is wrongly built. The extras arrive during the
    header wait and are counted into `entry["acks"]` there, never
    treated as a failure (F1).

    With `header=True` it returns the first bulk frame for `slot`. A
    refusal (`NMInfo sc=0x7e`) ends either wait at once with the finding
    in `entry["error"]` - `ack.py`'s lesson: a question the synth
    answered with "no" must not run out the clock waiting for a "yes".
    Everything else - Ruhestrom, foreign slots' frames - is counted as
    ignored and skipped; the measured slot-C answer arrived *behind* a
    Ruhestrom frame, so skipping is not hygiene but the measured need.

    Returns `None` on timeout or refusal; `entry` tells the two apart.
    """
    deadline = time.monotonic() + SLOT_NAME_WAIT_MS / 1000.0
    while True:
        while log.frames:
            message = log.frames.popleft()
            entry["heard"] += 1
            ack = read_ack(message)
            if ack is not None and ack.slot == slot:
                entry["acks"] += 1
                if not header:
                    return ack
                if (ack.pid1, ack.pid2) != (entry["pid"], entry["pid2"]):
                    # Every measured extra ACK was byte-identical to the
                    # first. One that is not would bear on the pid
                    # question of 128.13, so it is reported, not dropped.
                    entry.setdefault("pid_variants", []).append(
                        [ack.pid1, ack.pid2])
                continue
            rejection = read_rejection(message)
            if rejection is not None:
                entry["error"] = f"the synth refused: {rejection}"
                return None
            answer = slotnamen.read_header_answer(message)
            if answer is not None and answer.slot == slot and header:
                return answer
            entry["ignored"] += 1
        if time.monotonic() >= deadline:
            return None
        time.sleep(SLOT_NAME_POLL_S)


def _slot_entry(out, log: _FrameLog, slot: int) -> tuple[dict, bool]:
    """One slot's two requests, and everything they found out.

    Returns `(entry, fatal)`; `fatal` only when a port went away, the
    same single fatal case `_serve` has. The entry always says what was
    measured: the pid the ACK carried (byte 5 and byte 7, both, for the
    question 128.13 left open), how many ACKs came, whether a section
    answer came, and the frames themselves as hex - so that every run
    against the device is a measurement and not just a display.

    A slot that ACKs but never answers the header gets `answered:
    false` and **no error**: whether that is "the slot is empty" or "the
    answer was lost" is exactly what no measurement has decided
    (`GetPatch` has never been sent to a known-empty slot). The client
    decides what to show; this side only reports.
    """
    entry = {"slot": slot, "acks": 0, "pid": None, "pid2": None,
             "name": None, "answered": False, "heard": 0, "ignored": 0}
    try:
        out.send(slotnamen.request_patch(slot))
    except (ports_module.MidiUnavailable, OSError) as exc:
        entry["error"] = f"connection lost: {type(exc).__name__}: {exc}"
        return entry, True
    ack = _await(log, entry, slot, header=False)
    if ack is None:
        if "error" not in entry:
            entry["error"] = f"no ACK within {SLOT_NAME_WAIT_MS} ms"
        return entry, False
    entry["pid"], entry["pid2"] = ack.pid1, ack.pid2
    entry["ack_frame"] = _hex(ack.message)
    try:
        out.send(slotnamen.get_patch_header(slot, ack.pid1))
    except (ports_module.MidiUnavailable, OSError) as exc:
        entry["error"] = f"connection lost: {type(exc).__name__}: {exc}"
        return entry, True
    answer = _await(log, entry, slot, header=True)
    if answer is None:
        return entry, False
    entry["answered"] = True
    entry["answer_frame"] = _hex(answer.message)
    entry["answer_cc"] = answer.cc
    entry["answer_pid"] = answer.pid
    if not answer.checksum_ok:
        # 128.6: the line damages frames. A name out of a damaged frame
        # would be shown as if the G1 had said it.
        entry["error"] = "the answer fails its own checksum"
    elif answer.name is None:
        entry["error"] = "the answer carries no name signature"
    else:
        entry["name"] = answer.name
    return entry, False


def _hex(message) -> str:
    return " ".join(f"{byte:02X}" for byte in message)


def _refusal(exc: Exception) -> dict:
    """The `ready: false` line for a setup that failed with `exc`.

    **Additive since Aufgabe 424** (E3): when the ALSA sequencer had no
    client left (`ports.SequencerFull`), the line carries
    `"sequencer_full": true`, so the parent can say the one thing that
    helps - restart - instead of the cable advice. The key is absent in
    every other case, never false, for the reason `_instrument_fields`
    gives: a line without it looks exactly as it did before.

    **The same since Aufgabe 588** (F-1 of Bericht 581) for a machine
    without `python-rtmidi` (`ports.RtMidiMissing`): `"rtmidi_missing":
    true`, so the parent can ask for the package instead of the G1.
    Absent in every other case, never false. The two never stand together:
    `RtMidiMissing` comes from building the backend, before any sequencer
    client is asked for.

    **The same since Aufgabe 630** (628 F-2 (a)) for a remembered port that
    is not in the list (`ports.PortNotFound`): `"interface_missing": true`,
    so the parent can name the interface instead of the G1. An ambiguous
    name does not count: there, more than one is there.
    """
    line = {"ready": False, "error": str(exc)}
    if isinstance(exc, ports_module.SequencerFull):
        line["sequencer_full"] = True
    if isinstance(exc, ports_module.RtMidiMissing):
        line["rtmidi_missing"] = True
    if isinstance(exc, ports_module.PortNotFound):
        line["interface_missing"] = True
    return line


def _why_lost(exc: Exception) -> dict:
    """What a fatal answer adds to `error` when the cause has its own remedy.

    Additive since Aufgabe 630, as in `_refusal`: `"interface_missing": true`
    for an interface gone from the list (628 F-2 (a)), `"sequencer_full":
    true` for an ALSA sequencer with no client left while the server runs
    (630 F-5 (a); Aufgabe 424, E3, had it for the start only). Absent in every
    other case, never false.
    """
    if isinstance(exc, ports_module.InterfaceMissing):
        return {"interface_missing": True}
    if isinstance(exc, ports_module.SequencerFull):
        return {"sequencer_full": True}
    return {}


def _instrument_fields(heard) -> dict:
    """Firmware and serial out of what the detection heard - if it heard them.

    The detection already has these: every `IAm` it accepted is kept as
    an `Evidence` with the raw frame in `message`, and `detect.read_iam`
    reads `version_high/low` and `serial` out of exactly those bytes.
    Until Aufgabe 218 the server threw all of it away and reported the
    *count* of evidence, so the one thing the button is supposed to show
    - the firmware of the instrument on the other end - died at the
    `ready` line.

    **Absent keys, never null.** A run can be ready without an `IAm`: the
    gate accepts the idle Lights/Meters/VoiceCount stream as evidence too
    (`detect.require_g1`), and a shorter-than-seven-byte payload has no
    serial number at all (`detect.IAmAnswer`: "None, never 0"). In both
    cases the key is simply not there, which is what keeps the extension
    additive - a `ready` line without an IAm looks exactly as it did
    before.

    The first `IAm` wins. Every measured answer was one instrument
    answering; two different instruments on one port is not a case this
    project has seen, and picking the first is at least a rule that can
    be stated.
    """
    for found in heard:
        if getattr(found, "kind", None) != "IAm":
            continue
        answer = detect_module.read_iam(list(found.message))
        if answer is None:
            continue
        fields = {"firmware": answer.version}
        if answer.serial is not None:
            fields["serial"] = answer.serial
        if answer.device_id is not None:
            fields["device"] = answer.device_id
        return fields
    return {}


class _HeldWithLoss:
    """`HeldPorts` with an `on_loss` the caller could not pass itself.

    `detect.probe` opens its input with two arguments, because the
    backend it was written against needs no more. Without an `on_loss`
    the round's loss would go unreported; eight lines here carry it into
    the `iam` answer instead of changing a measured signature.

    Up to Aufgabe 549 there was a second reason: `HeldPorts` counted the
    loss of one held input cumulatively, and a round that released
    without an `on_loss` pushed its loss onto whichever run released
    next. Since 550 each order has an input of its own and nothing
    carries over.
    """

    def __init__(self, held: HeldPorts, on_loss) -> None:
        self._held = held
        self._on_loss = on_loss

    def open_input(self, index: int, on_message):
        return self._held.open_input(index, on_message,
                                     on_loss=self._on_loss)

    def open_output(self, index: int):
        return self._held.open_output(index)


def _serve_iam(order: dict, *, port: ports_module.Port,
               listening: ports_module.Port, held: HeldPorts,
               seconds: float | None,
               on_notice) -> tuple[dict, bool]:
    """One `IAm` round over the held output - the op of Aufgabe 218.

    **It sends `detect.iam_request()` and nothing else**, and it does so
    by calling `detect.probe` rather than by rebuilding it: the eight
    bytes are then the same eight bytes by construction, not by a
    promise this file would have to keep in step. What those bytes are
    allowed to do is settled where they are built - "Since Abschnitt
    99.3 the same is true of this gate's own eight-byte question"
    (`detect.require_g1`): they overwrite nothing, and on anything that
    is not a G1 they are a short manufacturer SysEx message nothing acts
    on. No slot is named, no patch is sent, no record is filed.

    **Three requests, not one**, at `detect.PROBE_INTERVAL_S` apart
    unless `--listen-seconds` says otherwise. `PROBE_ATTEMPTS` is 3
    because either direction can drop the message (96.1), and a round
    that asked once would call a healthy G1 absent more often than the
    gate at startup does. A button that is more pessimistic than the
    gate behind it would be a new way of lying. The good case costs
    nothing extra: `probe` returns as soon as an `IAm` arrives.

    **Nothing heard is a finding, not a failure**: `ok` stays true and
    `firmware` is absent, the same division `_slot_entry` makes for a
    mute slot ("The client decides what to show; this side only
    reports"). The one `fatal` is the one `_serve` has - a port that
    went away.
    """
    reply: dict = {"id": order.get("id"), "op": "iam",
                   "output": port.name, "input": listening.name}
    on_notice(f"iam: asking {port.name}")
    loss: list = []
    try:
        heard = detect_module.probe(port, _HeldWithLoss(held, loss.append),
                                    input_port=listening, interval=seconds)
    except (ports_module.MidiUnavailable, OSError) as exc:
        reply.update(ok=False, fatal=True, **_why_lost(exc),
                     error=f"connection lost: {type(exc).__name__}: {exc}")
        return reply, True
    reply["heard"] = len(heard)
    reply["evidence"] = [str(found) for found in heard]
    reply.update(_instrument_fields(heard))
    if loss and loss[0]:
        reply["lost"] = loss[0]
    reply["ok"] = True
    return reply, False


def _serve_slots(order: dict, *, port: ports_module.Port,
                 listening: ports_module.Port, held: HeldPorts,
                 on_notice) -> tuple[dict, bool]:
    """All four slots asked, one entry each - the op of Aufgabe 211.

    Serially, A to D, each slot's exchange finished (or timed out)
    before the next begins, with `SLOT_NAME_GAP_S` between them: at no
    point are two requests in flight. What stays open regardless is the
    twelve follow-up requests each answered header leaves unasked -
    up to four times, which is more than was ever measured (F3); both
    measured runs left theirs open without harm, and *"zweimal ist ein
    Befund, keine Zusage"* (130.5) is why this sentence is in the
    protocol documentation and the report rather than silently assumed
    away.

    A mute slot writes its finding into its own entry. **Since Aufgabe
    534 a slot without any ACK ends the round** (P4, Auftraggeber
    2026-10-24): up to 533 the round went on (2b of 211), and a G1 that
    answered nothing cost four waits of `SLOT_NAME_WAIT_MS`, 20 s, before
    the window could turn red - while the first mute slot had already
    decided it, because the client reads a round with a mute slot, or
    with fewer than four entries, as `{}` (`sysex_client._names_from`).
    A slot that ACKs and then sends no name does not end it. No raw
    record is filed: the frames that matter ride back in the entries as
    hex, so a run at the device documents itself without adding a second
    record stream to the ring.
    """
    reply: dict = {"id": order.get("id"), "op": "slots"}
    log = _FrameLog()
    entries: list[dict] = []
    fatal = False
    loss: list = []
    try:
        # Opened per order since Aufgabe 550 (`HeldPorts`), so it can
        # fail here - the same single fatal case as a send that fails.
        lent = held.open_input(listening.index, log, on_loss=loss.append)
    except (ports_module.MidiUnavailable, OSError) as exc:
        reply.update(slots=entries, ok=False, fatal=True, **_why_lost(exc),
                     error=f"connection lost: {type(exc).__name__}: {exc}")
        return reply, True
    with lent:
        with held.open_output(port.index) as out:
            for slot in SLOTS:
                on_notice(f"slots: asking {slot_label(slot)}")
                entry, fatal = _slot_entry(out, log, slot)
                entries.append(entry)
                if fatal or not entry["acks"]:
                    break
                time.sleep(SLOT_NAME_GAP_S)
    reply["slots"] = entries
    if loss and loss[0]:
        reply["lost"] = loss[0]
    if fatal:
        reply.update(ok=False, fatal=True,
                     error=entries[-1].get("error", "connection lost"))
    else:
        reply["ok"] = True
    return reply, fatal


def _serve(order: dict, line: str, *, port: ports_module.Port,
           listening: ports_module.Port, held: HeldPorts, out_dir: Path,
           command: str, on_notice) -> tuple[dict, bool]:
    """One pre-listen transfer, and everything it leaves behind.

    Returns `(reply, fatal)`. `fatal` is `True` only when a connection
    was lost; every other failure is the reply's to tell and the
    server's to survive.
    """
    reply: dict = {"id": order.get("id"), "op": "vorhoeren"}
    path = order.get("path")
    slot = order.get("slot")
    if not isinstance(path, str) or not path:
        return {**reply, "ok": False, "error": "no path given"}, False
    if slot not in SLOTS:
        return {**reply, "ok": False,
                "error": f"slot must be one of {SLOTS}, not {slot!r}"}, False

    patch = Path(path)
    # Asked before `build_transfer`, because that would not say it:
    # `parse_patch_file` folds a missing or unreadable file into a
    # failed `ParseResult`, `extract_modules` folds that into an empty
    # patch, and the chain ends in a one-packet transfer that would
    # overwrite the slot with nothing - measured, not assumed. The
    # parse runs twice this way; a wrong overwrite costs more.
    parsed = parse_patch_file(patch)
    if not parsed.ok:
        return {**reply, "ok": False,
                "error": f"{patch}: {parsed.error}"}, False
    try:
        # **The morph module of a 2.10 file goes without a word** (Aufgabe
        # 512, B1; Entscheid des Auftraggebers vom 2026-10-21): left out
        # as Clavia's editor leaves it out, its four values travel in the
        # morph section (`extract.is_legacy_morph`). Up to 511 this was
        # `False`, and 7964 rows of the index were refused (Bericht 511).
        _, transfer = build_transfer(patch, slot, WAIT_FOR_EACH_ACK, False,
                                     drop_legacy_morph=True)
    except UnknownModule as exc:
        # Since Aufgabe 512 only a module that is *not* the 2.10 morph
        # module lands here - none in today's index (Bericht 511, C1: all
        # 7964 were type 6 in 2.10). Kept as the guard for one.
        names = ", ".join(f"type {t}" for t in
                          sorted({m.type_id for m in exc.modules}))
        # `failure` names it (Aufgabe 510, B6), additive like the two of
        # Aufgabe 508: the cause is in the patch, and up to 509 the window
        # could tell that only from the English prose and said "check the
        # connection". Absent for every other refusal.
        refused = {**reply, "ok": False, "failure": "unknown_module",
                   "error": "the catalog cannot describe these modules, so "
                            f"they would go missing without a word: {names}"}
        # **`"g1mods": true` since Aufgabe 591** (S5; D1 of Bericht 590),
        # additive like `sequencer_full`: every refused module is one of
        # the G1-Mods layer (`ModuleInstance.mods`), so the window can say
        # so. `failure` stays `unknown_module`. Mixed with a number nobody
        # describes, absent - not even a G1 with G1-Mods could play that
        # patch. Absent in every other case, never false.
        if all(module.mods is not None for module in exc.modules):
            refused["g1mods"] = True
        return refused, False
    except ValueOutOfRange as exc:
        # Aufgabe 221. **The one that killed the server.**
        # `ValueOutOfRange` is a plain `Exception`, not a `ValueError`,
        # so the clause below never saw it, and a patch storing a number
        # the format has no room for ended the process instead of the
        # order. NME clamps or masks such a value silently; refusing it
        # is Aufgabe 34's decision and stays. What changes is only that
        # the refusal is an answer about this one patch. Up to Aufgabe 256
        # 335 of 50681 archive files tripped `octaveShift` alone; that one
        # is converted since (AUFTRAG 148.3), and 61 rows of today's index
        # are left, for five reasons (Bericht 511, C1).
        #
        # `failure` names it since Aufgabe 512 (B4), additive like
        # `unknown_module`: up to 511 the window said "check the
        # connection" for a patch no connection will carry. The value
        # itself stays in `error`, for stderr.
        return {**reply, "ok": False, "failure": "value_out_of_range",
                "error": f"this patch cannot be sent as it stands: {exc}"}, \
               False
    except (OSError, ValueError) as exc:
        return {**reply, "ok": False, "error": f"{patch}: {exc}"}, False

    label = patch.stem
    title = f"vorhoeren, run {label!r}"
    fields = provenance(
        Patch=str(patch),
        Slot=slot_label(slot),
        Policy=transfer.policy.name,
        Packets=f"{len(transfer.messages)} including the closing packet",
        **{"Input port": listening.name,
           "Output port": port.name,
           # The command line that started the SERVER process. It must
           # not pretend to be the run's: a server has N runs in one
           # process, and a per-run command line was never typed
           # (Abschnitt 129.5).
           "Command": command,
           # What set THIS run off: the order line, word for word.
           "Request": line},
    )
    record, _, record_error = open_record(out_dir, f"{RING_STEM}-{label}",
                                          title=title, fields=fields)
    if record is None:
        on_notice(f"cannot write into {out_dir}: {record_error}. The "
                  "transfer happens anyway; the capture rides back in "
                  "the answer instead.")

    capture = Capture(journal=record)
    verlust = InputLoss(capture)
    reader = AckReader()
    ack_failure = fatal_error = None
    outcome = None
    try:
        outcome = transfer_core.run(
            transfer, port, listening, held,
            capture=capture, on_loss=verlust, reader=reader,
            note=f"vorhoeren of {patch}: {len(transfer.messages)} packets "
                 f"to {slot_label(slot)}, policy {transfer.policy.name}",
            on_notice=on_notice)
    except AckFailure as exc:
        # Raised once the leases are back; the record still gets closed
        # below - the failure the record exists for.
        ack_failure = exc
    except AckWaitingUnavailable as exc:
        reply.update(ok=False, error=str(exc))
    except (ports_module.MidiUnavailable, OSError) as exc:
        # The one failure the server does not survive: with a port gone
        # there is nothing to serve the next order on.
        fatal_error = exc
        capture.note(f"vorhoeren stopped: {type(exc).__name__}: {exc}")
        reply.update(ok=False, fatal=True, **_why_lost(exc),
                     error=f"connection lost: {type(exc).__name__}: {exc}")

    raw = None
    if record is not None:
        try:
            raw = record.finish(fields=verlust.field())
        except (WriteIntoProtectedFolder, OSError) as exc:
            on_notice(f"cannot finish the record: {exc}")
    if capture.journal_error is not None:
        on_notice(f"the live record stopped mid-run: "
                  f"{capture.journal_error}. What is in the file ends "
                  "there.")

    reply.update(acks=reader.acknowledged, ignored=reader.ignored,
                 heard=reader.heard)
    if raw is not None:
        reply["record"] = str(raw)
    else:
        # A run that cannot be filed still leaves its capture - in the
        # answer, since prose on stdout would break the protocol.
        reply["record"] = None
        reply["capture"] = capture.raw_report(
            title=title, fields={**fields, **verlust.field()})

    if fatal_error is not None:
        return reply, True
    if ack_failure is not None:
        where = ("" if ack_failure.packet is None
                 else f" at packet {ack_failure.packet} of "
                      f"{len(transfer.messages)}")
        reply.update(ok=False, error=f"upload stopped{where}: {ack_failure}")
        # **Which of the two it was, by name** (Aufgabe 508): the light at
        # the headphones says "refused" and "did not answer" apart, and up
        # to 507 the parent could only have told them from the English
        # prose above. Additive, like the fields of Aufgabe 218: absent
        # for every other failure, so an older parent reads the line as
        # it always did.
        if isinstance(ack_failure, UploadRejected):
            reply["failure"] = "rejected"
        elif isinstance(ack_failure, AckTimeout):
            reply["failure"] = "no_ack"
        return reply, False
    if outcome is None:
        # `AckWaitingUnavailable` filled the reply above.
        return reply, False
    reply.update(ok=bool(outcome.completed), sent=outcome.sent,
                 reason=outcome.reason, completed=outcome.completed,
                 parked=outcome.synth_left_parked)
    return reply, False


def main(argv: list[str] | None = None, backend=None,
         stdin=None, stdout=None) -> int:
    # First thing in every entry point: this process IS the application,
    # so it may open the user's real index and settings - see livedata.py.
    livedata.unlock(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    archivort.install_protection()
    parser = argparse.ArgumentParser(
        description="Serve pre-listen transfers over stdin: identify the "
                    "instrument once, then take one JSON order per line "
                    '({"id", "op", "path", "slot"}). Every order '
                    "overwrites the slot it names.")
    parser.add_argument("--port", required=True,
                        help="the ALSA port, named exactly or by a "
                             "substring that matches exactly one; a full "
                             "name whose connection numbers moved finds "
                             "the same device under the new ones")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="where the ring of raw records lives "
                             f"(default: {default_out_dir()})")
    parser.add_argument("--listen-seconds", type=float, default=None,
                        help="how long to wait for an answer to each of "
                             "the three IAm requests")
    parser.add_argument("--close-first", type=int, default=None,
                        choices=SLOTS, metavar="SLOT",
                        help="send the empty closing packet to this slot "
                             "before anything else (owed by an order a "
                             "previous server was ended in)")
    args = parser.parse_args(argv)

    # Parameters rather than the globals so that the tests can drive the
    # whole protocol in-process, without a subprocess and without ALSA -
    # the same reason `main` takes a backend, like the upload's does.
    lines_in = sys.stdin if stdin is None else stdin
    out = sys.stdout if stdout is None else stdout

    def say(payload: dict) -> None:
        # One line per statement, flushed at once: the parent aligns
        # itself to these lines, and a buffered ready line would be
        # exactly the wrong signal.
        out.write(json.dumps(payload, ensure_ascii=True) + "\n")
        out.flush()

    if backend is None:
        backend = ports_module.RtMidiBackend
    if isinstance(backend, type):
        # Constructed here rather than at parse time so that --help still
        # works on a machine with no MIDI stack.
        try:
            backend = backend()
        except ports_module.MidiUnavailable as exc:
            say(_refusal(exc))
            return 4

    try:
        # **The window's rule, not `choose` alone** (Aufgabe 521, B1): the
        # whole name, a substring, then the same device under other
        # connection numbers - `port_choice` holds it for all three places
        # that connect. Up to 520 this was `ports.choose`, and a name the
        # window had just shown as found was refused here (Bericht 423,
        # W-7). Nothing is written from here: this process may not touch
        # the settings, and the window has written the new name before it
        # started this one (`cli/gui.port_for_connect`).
        found = port_choice.require_remembered_port(
            args.port, ports_module.output_ports(backend))
    except ports_module.MidiUnavailable as exc:
        say(_refusal(exc))
        return 4
    except (ports_module.PortNotFound,
            ports_module.AmbiguousPortName) as exc:
        say(_refusal(exc))
        return 3
    port = found.port
    if found.renumbered:
        say({"notice": f"{args.port!r} is not there; the same device is "
                       f"{port.name!r} now (other connection numbers)"})

    if args.close_first is not None:
        # **The closing packet a given-up order owes, before anything
        # else** (Aufgabe 521, D1): the server before this one was ended
        # mid-order (`SysExClient.abort_order`) and may have left the G1
        # parked in that slot. It goes out ahead of the detection's IAm,
        # paced like any packet; a G1 that is not parked ignores it
        # (`packets.run_transfer`: "harmless where it is unnecessary").
        try:
            with backend.open_output(port.index) as opened:
                PortSender(opened, SEND_STRAIGHT_THROUGH)(
                    close_transfer(args.close_first))
        except (ports_module.MidiUnavailable, OSError) as exc:
            say(_refusal(exc))
            return 4
        say({"notice": f"closing packet sent to "
                       f"{slot_label(args.close_first)} before the "
                       "detection - owed by an order that was given up"})

    # Once per server life, the whole point of the shape (129.3). The
    # notices land on stdout as protocol lines, before the ready line.
    try:
        heard = transfer_core.require_instrument(
            port, backend, seconds=args.listen_seconds,
            on_notice=lambda text: say({"notice": text}))
    except NoG1Heard as exc:
        say(_refusal(exc))
        return 6
    except ports_module.MidiUnavailable as exc:
        say(_refusal(exc))
        return 4
    except OSError as exc:
        say({"ready": False,
             "error": f"asking on {port.name!r} failed: {exc}"})
        return 4

    try:
        listening, _ = transfer_core.find_input(port, backend,
                                                policy=WAIT_FOR_EACH_ACK)
    except transfer_core.NoAckInput as exc:
        say({"ready": False,
             "error": f"{port.name!r} has no input side that can be told "
                      f"apart, so no ACK can be read from it: {exc.reason}"})
        return 3

    try:
        held = HeldPorts(backend, port, listening)
    except (ports_module.MidiUnavailable, OSError) as exc:
        say(_refusal(exc))
        return 4

    out_dir = default_out_dir() if args.out_dir is None else args.out_dir
    command = ("g1patchhamster-vorhoer "
               + " ".join(sys.argv[1:] if argv is None else argv))
    # Additive since Aufgabe 218: the four fields that were here stay
    # exactly as they were, and firmware/serial/device join them when the
    # detection actually heard an IAm - see `_instrument_fields`.
    ready = {"ready": True, "output": port.name, "input": listening.name,
             "heard": len(heard)}
    ready.update(_instrument_fields(heard))
    say(ready)

    code = 0
    ending = _Ending()
    try:
        ending.install()
        while not ending.requested:
            # Idle only while waiting for the next order: a SIGTERM here
            # ends the wait at once (`_Ending`).
            ending.idle = True
            try:
                line = lines_in.readline()
            finally:
                ending.idle = False
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                order = json.loads(line)
            except ValueError as exc:
                say({"ok": False, "error": f"not a JSON line: {exc}"})
                continue
            if not isinstance(order, dict):
                say({"ok": False, "error": "not a JSON object"})
                continue
            op = order.get("op")
            if op == "ping":
                # The cheapest witness that the line is alive - the
                # parent's liveness check, and the protocol's own test.
                say({"id": order.get("id"), "op": op, "ok": True})
                continue
            if op == "iam":
                reply, fatal = _serve_iam(
                    order, port=port, listening=listening, held=held,
                    seconds=args.listen_seconds,
                    on_notice=lambda text: say({"notice": text}))
                say(reply)
                if fatal:
                    code = 4
                    break
                continue
            if op == "slots":
                reply, fatal = _serve_slots(
                    order, port=port, listening=listening, held=held,
                    on_notice=lambda text: say({"notice": text}))
                say(reply)
                if fatal:
                    code = 4
                    break
                continue
            if op != "vorhoeren":
                say({"id": order.get("id"), "op": op, "ok": False,
                     "error": f"unknown op {op!r}"})
                continue
            reply, fatal = _serve(order, line, port=port,
                                  listening=listening, held=held,
                                  out_dir=out_dir, command=command,
                                  on_notice=lambda text:
                                      say({"notice": text}))
            say(reply)
            # The ring, after every run - failed runs wrote a record too.
            try:
                dropped = prune_ring(out_dir)
            except (WriteIntoProtectedFolder, OSError) as exc:
                say({"notice": f"ring: cleaning {out_dir} failed: {exc}"})
            else:
                if dropped:
                    say({"notice": f"ring: dropped {len(dropped)} oldest "
                                   f"runs, {RING_RUNS} kept"})
            if fatal:
                code = 4
                break
    except _Terminated:
        pass
    finally:
        # The orphan guard of Abschnitt 129.3, and the ordinary end too:
        # EOF on stdin, the held output closed (and an input, if one is
        # still lent out), then out.
        ending.uninstall()
        held.close()
    if ending.requested:
        try:
            say({"notice": "SIGTERM: the server ended in order, both ports "
                           "closed"})
        except (OSError, ValueError):
            # The parent may have stopped reading; the end stands anyway.
            pass
        if code == 0:
            code = TERMINATED
    return code


if __name__ == "__main__":
    raise SystemExit(main())
