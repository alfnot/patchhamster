"""Ask a real G1 for an `IAm` and keep the raw answer.

    g1patchhamster-probe-iam --port "USB Uno MIDI Interface MIDI 1"
    g1patchhamster-probe-iam --port "USB Uno MIDI Interface MIDI 1" --passive
    g1patchhamster-probe-iam --port "Midi Through" --seconds 2

**Aufgabe 84, Messung 1, built for the session at the instrument.** It
resolves three reservations at once, and all three have been open since
Aufgabe 82 (AUFTRAG.md 101.5, 101.8):

1. **Does a real G1 answer this request at all?** The eight bytes are
   NME's, byte for byte, but nothing here has ever seen a reply to them.
2. **Does our decoding read the wire correctly?** It has only ever been
   checked against NME's decoding - the same `(d4 << 7) | d5` on both
   sides. The same wire read the other way round gives 3 456 where we
   read 27, and both sides would still agree with each other. **Only a
   raw capture breaks that circle**, which is why this tool exists rather
   than `detect.probe`, which keeps evidence and throws the bytes away.
3. **What does the instrument actually put in those fields?**

**It sends eight bytes and nothing else** - and only without `--passive`.
That is the same argument the upload gate uses (Abschnitt 99.3): an `IAm`
request overwrites nothing, on a G1 or on anything else. `--passive`
sends not one byte and listens; both paths are meant to be run at the
instrument, because 96.2 measured that the passive one decides on what is
*in the slot* rather than on what the device is.

**Everything that comes in is kept, not only what looks like an answer**
(`midi/capture.py`). Two files come out, and they are separate on
purpose: the raw record is the measurement, the decoded one is what this
project makes of it today.

Return codes: 0 an `IAm` with `sender = 1` was heard, 1 nothing that
identifies a G1 (the record is written either way), 2 a bad argument,
3 the port name, 4 no MIDI stack, 5 the files could not be written - in
which case the capture goes to stdout rather than being lost.

**And a `RESULT:` line on stdout, which says more than the digit does**
(Aufgabe 160). `3` alone carries six situations and two pairs of them
produce byte-identical sentences (159 A.1.1, measured in 164), so a
caller across a process boundary - which has the digit, stdout and
stderr, and neither the exception type nor the call site - cannot tell
them apart. The names are in `g1patchhamster.outcomes`, which is also
where the form of the line and the one exception to "it is the last
line" are written down. Everything on stderr is unchanged.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from g1patchhamster import archivort, buildinfo, livedata, outcomes
from g1patchhamster.midi import detect as detect_module
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi.capture import (
    Capture,
    InputLoss,
    RecordingPort,
    open_record,
    provenance,
    write_report,
)
from g1patchhamster.midi.detect import (
    SENDER_SYNTH,
    evidence,
    iam_request,
    is_nord_frame,
    read_iam,
)
from g1patchhamster.midi.sender import PortSender
from g1patchhamster.protection import WriteIntoProtectedFolder
from g1patchhamster.sysex.packets import SEND_STRAIGHT_THROUGH

#: Where the two files go. **Under `tests/reference/`, never under
#: `messungen/`** - Abschnitt 101.7, where that rule was written after a
#: raw `IAm` capture and a pacing ladder had both been lost to
#: `.gitignore`. A reference measurement that exists on one laptop is not
#: a reference.
DEFAULT_OUT_DIR = buildinfo.PROJECT_ROOT / "tests" / "reference" / "g1_iam"

#: How long to keep listening after the last request. Without it an
#: answer that arrives just after the window would be dropped by the very
#: tool built to catch it. `--tail` overrides it; the tests set it small
#: so that a suite of them does not spend a second per run waiting for
#: something a fake cannot send.
TAIL_S = 0.5


def _answered(capture: Capture) -> bool:
    """Has a G1 answered - not merely: did something arrive.

    `sender == 1` is the whole test, and it is not pedantry: on a
    loopback port our own request comes straight back, and it is an `IAm`
    in every other respect. `detect.evidence` refuses it for that reason
    (`sender` is 0 for the PC, `NmMessages.h:25`), and the same rule
    decides here when to stop asking.
    """
    return any(found is not None and found.kind == "IAm"
               for found in (evidence(list(e.message))
                             for e in capture.incoming))


#: Where the values start in the two places the loss is written. The
#: file has room, the terminal has not - see `probe_reject`, which has
#: four other lines to line up with in both.
LOSS_COLUMN_FILE = 18
LOSS_COLUMN_SCREEN = 13


def _decoded_report(capture: Capture, *, title: str,
                    loss: InputLoss) -> str:
    """What this project reads out of those bytes - **derived, not measured.**"""
    lines = [
        f"# {title}",
        "# DECODED, derived from the raw capture beside this file. This",
        "# can be redone at any time; the capture cannot. Where the two",
        "# disagree, the capture is right.",
        "#",
        # **Not only in the raw trailer** (103.3b). Whoever evaluates a
        # run reads this file, and by then the screen that said it is
        # long gone. Written without `#`, like the verdict block of
        # `probe_reject`, because it is a reading and not a remark.
        *loss.screen(column=LOSS_COLUMN_FILE),
        "#",
    ]
    frames = capture.incoming
    if not frames:
        lines.append("No frame received - nothing to decode.")
        return "\n".join(lines) + "\n"

    for number, event in enumerate(frames, start=1):
        message = list(event.message)
        lines.append("")
        lines.append(f"[{number}] {event.at_s * 1000:.3f} ms, "
                     f"{len(message)} bytes")
        lines.append(f"    raw:            {event.hex}")
        if not is_nord_frame(message):
            lines.append("    wire filter:    NO - not a Clavia/Nord frame "
                         "(MidiDeviceManager.cpp:105 plus F0/F7)")
            continue
        command = (message[2] >> 2) & 0x1F
        lines.append("    wire filter:    passed")
        lines.append(f"    cc:             0x{command:02X}"
                     f"   slot bits: {message[2] & 0x03}")
        found = evidence(message)
        lines.append(f"    evidence:       {found if found else 'none'}")
        answer = read_iam(message)
        if answer is None:
            continue
        payload = message[4:-1]
        who = "synth" if answer.sender == SENDER_SYNTH else "PC or unknown"
        lines.append(f"    sender:         {answer.sender}   ({who})")
        lines.append(f"    version:        {answer.version}")
        if answer.serial is None:
            lines.append("    serial:         not present - the payload ends "
                         "before byte 4")
        else:
            # **Both readings, side by side.** This is what the whole
            # measurement is for (AUFTRAG.md 101.5): the order of the two
            # seven-bit halves has only ever been checked against NME's
            # own decoding, which uses the same formula - a circle.
            # Whoever knows the real number at the instrument settles it
            # here at a glance.
            other = (payload[5] << 7) | payload[4]
            lines.append(f"    serial:         {answer.serial}"
                         "   [(d4 << 7) | d5 - our reading, NME's formula]")
            lines.append(f"    other reading:  {other}"
                         "   [(d5 << 7) | d4 - if the halves were swapped]")
            lines.append(f"    device id:      {answer.device_id}")
        byte3 = payload[3] if len(payload) > 3 else "-"
        lines.append(f"    byte 3:         {byte3}"
                     "   [reserved, UNVERIFIED - not read by anything here]")
        rest = payload[7:]
        tail = " ".join(f"{b:02X}" for b in rest) or "(nothing)"
        lines.append(f"    after byte 6:   {tail}"
                     "   [UNVERIFIED - possibly a checksum, which nobody "
                     "recomputes]")

    lines += [
        "",
        "# What this decoding assumes and the capture decides:",
        "#  * the order of the two halves of the serial number (101.5)",
        "#  * that byte 3 carries nothing that would have to be read",
        "#  * that nothing after byte 6 means anything",
    ]
    return "\n".join(lines) + "\n"


def _result(name: str, code: int, *, then: str | None = None) -> int:
    """Write the marker, then hand back the exit code.

    **Every exit of `main` goes through here**, the good one included: a
    reader must never have to guess whether a run said nothing because
    nothing went wrong or because nobody wrote the line. That is an
    invariant a test holds - there is no bare `return <digit>` left in
    this file, and `tests/test_ergebnismarke.py` checks it.

    `then` is the one thing that may follow the marker on stdout, and it
    exists for exactly one case: `capture-unwritable`, where the capture
    itself goes to stdout and has to keep its own last line
    (`capture.is_complete` reads it).
    """
    print(outcomes.result_line(name))
    if then is not None:
        print(then)
    return code


def main(argv: list[str] | None = None, backend=None, *,
         sleep=time.sleep, clock=time.monotonic) -> int:
    livedata.unlock(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    archivort.install_protection()
    parser = argparse.ArgumentParser(
        description="Ask a named port for an IAm and keep the raw answer "
                    "(Aufgabe 84, Messung 1). Sends eight bytes, or none "
                    "at all with --passive.")
    parser.add_argument("--port", default=None,
                        help="the ALSA port, named exactly or by a substring "
                             "matching exactly one. No default, no guessing.")
    parser.add_argument("--passive", action="store_true",
                        help="send nothing at all, only listen")
    parser.add_argument("--attempts", type=int, default=None,
                        help="how many requests to send (default: "
                             f"{detect_module.PROBE_ATTEMPTS})")
    parser.add_argument("--seconds", type=float, default=None,
                        help="how long to wait for an answer to each "
                             "request - or, with --passive, how long to "
                             "listen in all")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help=f"where the two files go (default: "
                             f"{DEFAULT_OUT_DIR})")
    parser.add_argument("--tail", type=float, default=TAIL_S,
                        help=f"how long to keep listening after the last "
                             f"request (default: {TAIL_S:g})")
    parser.add_argument("--label", default=None,
                        help="goes into the file names; default 'aktiv' or "
                             "'passiv'")
    parser.add_argument("--sync-record", action="store_true",
                        help="fsync the raw record after every single line. "
                             "Survives the machine dying and not only the "
                             "process - and moves the gaps it records "
                             "(88.6). Off by default.")
    args = parser.parse_args(argv)

    if backend is None:
        backend = ports_module.RtMidiBackend
    if isinstance(backend, type):
        try:
            backend = backend()
        except ports_module.MidiUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return _result(outcomes.NO_MIDI_STACK, 4)

    attempts = (detect_module.PROBE_ATTEMPTS if args.attempts is None
                else args.attempts)
    if attempts < 1:
        print("error: --attempts must be at least 1", file=sys.stderr)
        return _result(outcomes.BAD_ATTEMPTS, 2)
    if args.passive:
        window = (detect_module.LISTEN_SECONDS if args.seconds is None
                  else args.seconds)
    else:
        window = (detect_module.PROBE_INTERVAL_S if args.seconds is None
                  else args.seconds)
    out_dir = DEFAULT_OUT_DIR if args.out_dir is None else args.out_dir
    label = args.label or ("passiv" if args.passive else "aktiv")

    # **Three `try` blocks where there was one, and the exit codes and
    # the wording are untouched.** What the split buys is the only thing
    # the digit cannot say: which of the six cases of `ports.choose` this
    # is. Cases 2 and 5 - "no such output" and "no input of that name" -
    # produce byte-identical sentences, and so do 3 and 6 (Aufgabe 164,
    # measured). The call site is the sole thing that separates them, and
    # the call site is what a single `except` throws away.
    wanted = args.port or ""
    try:
        # Listed once and kept: the two ambiguous cases are told apart by
        # counting this list, and asking ALSA a second time would cost
        # another sequencer client for a question already answered.
        outs = ports_module.output_ports(backend)
    except ports_module.MidiUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _result(outcomes.NO_MIDI_STACK, 4)
    try:
        out_port = ports_module.choose(outs, wanted)
    except ports_module.PortNotFound as exc:
        print(f"error: {exc}", file=sys.stderr)
        # Both come out of `choose` as `PortNotFound`, and the sentences
        # differ - but a name read off a sentence is a name that dies of
        # a rewording. The argument itself decides.
        return _result(outcomes.PORT_UNNAMED if not wanted.strip()
                       else outcomes.PORT_NOT_FOUND, 3)
    except ports_module.AmbiguousPortName as exc:
        print(f"error: {exc}", file=sys.stderr)
        # Case 3 against case 4, by the same rule `choose` decides by:
        # more than one port carrying the name **exactly** cannot be
        # fixed by typing more of it - one of the two has to go. A
        # substring match can. Two colours, two instructions.
        exact = sum(1 for port in outs if port.name == wanted)
        return _result(outcomes.PORT_NAME_DUPLICATED if exact > 1
                       else outcomes.PORT_NAME_AMBIGUOUS, 3)
    try:
        in_port = detect_module.input_for(out_port, backend)
    except ports_module.MidiUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _result(outcomes.NO_MIDI_STACK, 4)
    except ports_module.PortNotFound as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _result(outcomes.INPUT_MISSING, 3)
    except ports_module.AmbiguousPortName as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _result(outcomes.INPUT_AMBIGUOUS, 3)

    print(f"Input:  {in_port.name}", file=sys.stderr)
    if args.passive:
        print(f"Passive: not one byte will be sent. Listening for "
              f"{window:g} s.", file=sys.stderr)
    else:
        print(f"Output: {out_port.name}", file=sys.stderr)
        print(f"Up to {attempts} requests of {len(iam_request())} bytes, "
              f"{window:g} s apart. None of this can overwrite anything.",
              file=sys.stderr)

    # **The record is opened before the port, not after the run** (88.5).
    # Everything below this line lands on the disk as it happens; on
    # 2026-08-23 a run like this one left nothing at all behind (105.10).
    title = f"IAm probe, run {label!r}"
    fields = provenance(
        Measurement="1 - IAm at the instrument (Aufgabe 84)",
        Method="passive, byte-silent" if args.passive else "asking",
        **{"Input port": in_port.name,
           "Output port": "-" if args.passive else out_port.name,
           "Command": "g1patchhamster-probe-iam "
                      + " ".join(argv or sys.argv[1:])},
    )
    record, base, record_error = open_record(out_dir, f"iam-{label}",
                                             title=title, fields=fields,
                                             sync=args.sync_record)
    if record is None:
        print(f"warning: cannot write into {out_dir}: {record_error}",
              file=sys.stderr)
        print("The run happens anyway and the capture goes to stdout at the "
              "end - but nothing is being written as it arrives.",
              file=sys.stderr)
    else:
        print(f"Record:  {record.path} (being written as it arrives)",
              file=sys.stderr)

    capture = Capture(clock=clock, journal=record)
    # What ALSA dropped before we could read it (91). Filled in when the
    # input port closes, which is before the record is finished below.
    verlust = InputLoss(capture)
    broke = None
    # **The input first, always.** With the output opened first, an
    # answer to the first request arrives at a port nobody is reading -
    # and the first request is the one most likely to be answered
    # (Aufgabe 82, `detect.probe`).
    with backend.open_input(in_port.index, capture.on_message,
                            on_loss=verlust) as ohr:
        # Asked once per tick of every window below, so an overrun lands
        # on the timeline where it happened rather than at the close.
        def nachsehen() -> None:
            verlust.poll(ohr)

        if args.passive:
            capture.note(f"passive: listening {window:g} s, sending nothing")
            _wait(capture, window, sleep, clock, until_answer=False,
                  watch=nachsehen)
        else:
            with backend.open_output(out_port.index) as opened:
                sender = PortSender(RecordingPort(opened, capture),
                                    SEND_STRAIGHT_THROUGH, sleep=sleep)
                try:
                    for versuch in range(1, attempts + 1):
                        capture.note(f"request {versuch} of {attempts}")
                        sender(iam_request())
                        _wait(capture, window, sleep, clock,
                              until_answer=True, watch=nachsehen)
                        if _answered(capture):
                            break
                except OSError as exc:
                    # The port went away. That is a measurement result
                    # too, and the capture shows how far it got - it is
                    # written below either way.
                    broke = exc
                    capture.note(f"send failed: "
                                 f"{type(exc).__name__}: {exc}")
        capture.note(f"tail: listening another {args.tail:g} s")
        _wait(capture, args.tail, sleep, clock, until_answer=False,
              watch=nachsehen)

    try:
        if record is None:
            raise record_error
        # **The raw record is closed before the decoding is begun.** The
        # decoding is derived and can be redone from the file above at
        # any time; the record cannot be redone at all (84.1). So the one
        # that matters is finished and verified first, and only then does
        # anything else get written.
        raw = record.finish(fields=verlust.field())
        decoded = write_report(out_dir / f"{base}-decoded.txt",
                               _decoded_report(capture, title=title,
                                               loss=verlust))
    except (WriteIntoProtectedFolder, OSError) as exc:
        raw_text = capture.raw_report(title=title,
                                      fields={**fields, **verlust.field()})
        # **The measurement must not die of its filing.** It cannot be
        # made a second time from here - the instrument is at the other
        # end of a cable that may already have been unplugged - so the
        # capture goes to stdout where it can be saved by hand.
        print(f"error: cannot write into {out_dir}: {exc}", file=sys.stderr)
        print("The capture itself follows on stdout. Save it by hand - it "
              "cannot be repeated without the instrument.", file=sys.stderr)
        # **The marker goes before the capture here, and only here.** The
        # capture has to keep its own `# END OF CAPTURE` as the last line
        # of stdout - that is what `capture.is_complete` reads, and what
        # tells a saved-by-hand file from a truncated one.
        return _result(outcomes.CAPTURE_UNWRITABLE, 5, then=raw_text)

    print(f"\n{len(capture.incoming)} frames received.", file=sys.stderr)
    # **Straight under the count, because it is about that count**
    # (103.1). "No IAm" and "an IAm that was discarded" look the same
    # from here, and this is the only line that tells them apart.
    for zeile in verlust.screen(column=LOSS_COLUMN_SCREEN):
        print(zeile, file=sys.stderr)
    if capture.journal_error is not None:
        print(f"warning: the live record stopped mid-run: "
              f"{capture.journal_error}. What is in the file ends there; "
              "the decoding below is complete.", file=sys.stderr)
    print(f"Raw capture: {raw}", file=sys.stderr)
    print(f"Decoded:     {decoded}", file=sys.stderr)
    for event in capture.incoming[:8]:
        print(f"  {event.at_s * 1000:9.3f} ms  {event.hex}", file=sys.stderr)
    if len(capture.incoming) > 8:
        print(f"  ... {len(capture.incoming) - 8} more", file=sys.stderr)

    if broke is not None:
        print(f"error: the port {out_port.name!r} gave up: {broke}",
              file=sys.stderr)
        return _result(outcomes.PORT_GAVE_UP, 4)
    if _answered(capture):
        print("A G1 answered (IAm with sender=1).", file=sys.stderr)
        return _result(outcomes.G1_ANSWERED, 0)
    print("No IAm with sender=1. The capture is written anyway - 'nothing "
          "came back' is a measurement too, and the file says what came "
          "instead.", file=sys.stderr)
    return _result(outcomes.NO_IAM, 1)


def _wait(capture: Capture, seconds: float, sleep, clock,
          *, until_answer: bool, watch=None) -> None:
    """Sit out the window, checking for an answer if that shortens it.

    `watch` is called once per tick and is where the input pool is asked
    what it dropped (92). **At the top of the loop**, so the first tick
    of a window also covers the gap before it - the sleep a `PortSender`
    spends after a message has no ticks of its own.
    """
    deadline = clock() + seconds
    while clock() < deadline:
        if watch is not None:
            watch()
        if until_answer and _answered(capture):
            return
        sleep(0.01)


if __name__ == "__main__":
    raise SystemExit(main())
