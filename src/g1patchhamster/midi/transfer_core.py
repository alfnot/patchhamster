"""The proven transfer path to the G1, callable without a command line.

Three steps, in the order the upload command takes them: announce the
check and require the instrument (`require_instrument`), find the input
side of the same port (`find_input`), and run the transfer (`run`). The
pre-listen server of Abschnitt 129 can call them directly instead of
rebuilding a command line around the upload.

What this module takes, and what it refuses to know:

- **It does not print.** Every line that is said before something
  happens goes through the caller's `on_notice` callback, word for
  word; the caller decides where it lands. A server that keeps a line
  protocol on stdout (Abschnitt 129.3) could not use a core that wrote
  into its streams.
- **It knows no exit codes.** Failures are raised - `NoG1Heard`,
  `MidiUnavailable`, `NoAckInput`, `AckWaitingUnavailable`,
  `AckFailure`, `OSError` - and the mapping from each exception to a
  digit stays with the command line, all of it.
- **It knows no files and builds no record.** `run` takes a finished
  `Capture`; where its journal goes, how the run is labelled and how
  the record is closed and decoded afterwards is the caller's business.
- **It knows no dry run.** A dry run opens nothing and identifies
  nothing, so it needs nothing from here; it stays with the command
  line too.
- **It takes a finished backend, never a class**, and it unlocks
  nothing: the process frame is the caller's.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import nullcontext

from g1patchhamster.midi import detect as detect_module
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi.capture import RecordingPort
from g1patchhamster.midi.detect import iam_request, require_g1
from g1patchhamster.midi.sender import AckFailure, PortSender
from g1patchhamster.sysex.packets import run_transfer


class NoAckInput(Exception):
    """The policy waits for ACKs and there is no input to read them from.

    Under an ACK policy a missing input side is fatal and always was:
    every packet would wait on an answer that has nothing to arrive on.
    `reason` is the refusal the input-side match gave - a `PortNotFound`
    or an `AmbiguousPortName` - for a caller that wants the cause
    rather than the sentence.
    """

    def __init__(self, reason: Exception | None) -> None:
        super().__init__(str(reason))
        self.reason = reason


def require_instrument(port: ports_module.Port, backend, *,
                       ask: bool = True,
                       seconds: float | None = None,
                       on_notice: Callable[[str], None]) -> list:
    """The gate in front of the transfer: announce it, then require a G1.

    Said before it happens, not reported after: these are the first
    bytes the caller puts on a port it has not identified yet, and the
    whole gate exists because of what a wrong port costs. The constants
    are read through the module, not imported by value: `seconds` and
    the tests both change what is actually done, and a line that named
    the built-in figure would be describing a different run.

    Raises `NoG1Heard` if nothing identified itself, and lets
    `MidiUnavailable` and `OSError` out untouched - what each of them
    means for an exit code is the caller's business, not this one's.
    Returns what was heard, the way `require_g1` counts it.
    """
    if not ask:
        on_notice("Listening only (--passive): nothing will be sent to "
                  "find out what this is.")
    else:
        interval = (detect_module.PROBE_INTERVAL_S if seconds is None
                    else seconds)
        on_notice(f"Asking {port.name} for an IAm: up to "
                  f"{detect_module.PROBE_ATTEMPTS} requests of "
                  f"{len(iam_request())} bytes, {interval:g} s apart. "
                  "Nothing this can overwrite.")
    heard = require_g1(port, backend, ask=ask, seconds=seconds)
    on_notice(f"G1 heard on {port.name}: "
              f"{', '.join(str(e) for e in heard[:3])}"
              f"{' ...' if len(heard) > 3 else ''}")
    return heard


def find_input(port: ports_module.Port, backend, *,
               policy) -> tuple[ports_module.Port | None, Exception | None]:
    """The input side of the same instrument, or why there is none.

    Matched by name - output 2 and input 2 are routinely different
    devices, which is the mistake `detect.input_for` exists to prevent.
    **Asked for on every policy, not only under ACKs**: without an open
    input there is nothing to record, and 118.5.4 is precisely a run
    that listened to nothing and kept nothing.

    Returns `(listening, listen_error)`: the input-side port, or `None`
    beside the refusal that stood in the way. Under an ACK policy a
    missing input raises `NoAckInput` instead - unchanged: it is fatal
    and always was.
    """
    listening = listen_error = None
    try:
        listening = detect_module.input_for(port, backend)
    except (ports_module.PortNotFound, ports_module.AmbiguousPortName) as exc:
        listen_error = exc
    if listening is None and policy.wait_for_ack:
        raise NoAckInput(listen_error)
    return listening, listen_error


def run(transfer, port: ports_module.Port,
        listening: ports_module.Port | None, backend, *,
        capture, on_loss, reader, note: str,
        on_notice: Callable[[str], None]):
    """The transfer itself: open the ports, send, raise what failed.

    Everything arrives finished - the backend, the `Capture`, the loss
    bookkeeping for `on_loss`, the `AckReader` (or `None` when the
    policy does not wait) - and the `TransferOutcome` comes back.
    `note` is written into the capture right before the first packet;
    what it says is the caller's, this only places it.

    An `AckFailure` is noted in the capture and raised once both ports
    are closed, so the caller can still close the record over it - the
    failure the record exists for. `AckWaitingUnavailable` and
    `MidiUnavailable` pass through untouched.
    """
    def on_message(message) -> None:
        """One frame to both readers, **the record first.**

        `open_input` takes one callback and there are two things that
        want it. The capture goes first because it stamps in its own
        first line (`Capture.on_message`) and a stamp taken after a
        parse would be a stamp of our own work. What that costs the ACK
        is one buffered write and a flush - 26 us on the median gap
        measured in 88.6 - against a 5 000 ms timeout.
        """
        capture.on_message(message)
        if reader is not None:
            reader.on_message(message)

    ack_failure = None
    # **The input first, always** - the rule `probe_iam` states: with
    # the output opened first, an answer to the first packet arrives
    # at a port nobody is reading.
    # `poll` is not called anywhere below: this path has no listening
    # loop of its own - `PortSender` spends the gaps - so the loss is
    # read once, when the port closes. That is the resolution Aufgabe
    # 92 warns about: the number is right, its timestamp is the close
    # and not the moment it happened.
    ohr = (nullcontext() if listening is None
           else backend.open_input(listening.index, on_message,
                                   on_loss=on_loss))
    with ohr:
        with backend.open_output(port.index) as opened:
            if reader is not None:
                on_notice(f"Waiting for an ACK after every packet, reading "
                          f"on {listening.name}. Up to "
                          f"{transfer.policy.timeout_ms} ms per packet; a "
                          "refusal ends it sooner.")
            # Built before the first packet: a policy that cannot be
            # honoured must fail with the wire untouched, not halfway
            # through a transfer with the synth left parked.
            sender = PortSender(RecordingPort(opened, capture),
                                transfer.policy, await_ack=reader)
            capture.note(note)
            try:
                outcome = run_transfer(transfer, sender)
            except AckFailure as exc:
                # **Noted here, raised once the ports are closed.** This
                # is the failure the record exists for, and one let out
                # through the open ports would leave the caller nothing
                # to file about it.
                ack_failure = exc
                capture.note(f"upload stopped: "
                             f"{type(exc).__name__}: {exc}")
    if ack_failure is not None:
        raise ack_failure
    return outcome
