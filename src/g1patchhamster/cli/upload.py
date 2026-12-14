"""Send a patch to a chosen ALSA port (A6).

    g1patchhamster-upload --list-ports
    g1patchhamster-upload --port "USB Uno MIDI Interface MIDI 1" \\
                          --slot 2 --straight-through Patch.pch
    g1patchhamster-upload --dry-run --slot 0 Patch.pch

**This is the first command in the project that can overwrite something
on an instrument.** Everything above it produces values; this one puts
them on a wire. Both of its safety rules follow from one fact: a G1 has
no safe slot. Whatever is in the target slot is gone.

**The port is named, never found.** No default, no first port, no
guessing - `--port` is required for a real send and must match exactly
one port, and the full name is printed before anything goes out.

**The slot is named too**, for the same reason. A default of 0 would make
"I forgot the argument" and "I meant slot 0" the same command line.

**The instrument is recognised by asking it, not by its name** (Teil 2 of
Aufgabe 75, and `midi/detect.py` for why a name check cannot work). Since
Abschnitt 99.3 the check asks: up to three eight-byte `IAm` requests, 3 s
apart, because Aufgabe 80 measured that the purely passive test decides
on what is *in the slot* rather than on what the device is (96.2).
`--passive` keeps the old byte-silent behaviour. The gate guards this
command and deliberately not `g1patchhamster-unstick`, which is argued
in `detect.require_g1`.

**Every packet is waited for.** Since Aufgabe 83 the default policy is
executable: the input side of the same port is opened alongside the
output, and `midi/ack.py` reads the synth's answer to each packet before
the next one goes out. Three things can come back - an ACK, a refusal
(`NMInfo sc=0x7e`, a different message on a different channel) or
nothing - and the last two end the transfer at a named packet number
instead of pushing the rest of the patch at an instrument that has
stopped listening. `--straight-through` sends the old way, paced by the
computed gap alone.

`--dry-run` needs no port and no G1, because it sends nothing. It is the
mode for the question "what would go out", and it runs the same
`run_transfer` as the real thing, so what it prints is what would be
sent - the closing packet included.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from g1patchhamster import archivort, buildinfo, livedata
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi import transfer_core
from g1patchhamster.midi.ack import AckReader, read_ack, read_rejection
from g1patchhamster.midi.capture import (
    Capture,
    InputLoss,
    attribute,
    open_record,
    provenance,
    write_report,
)
from g1patchhamster.midi.detect import NoG1Heard
from g1patchhamster.midi.sender import (
    AckFailure,
    AckWaitingUnavailable,
    DryRunSender,
    UploadRejected,
    describe,
)
from g1patchhamster.modules.extract import extract_modules, is_legacy_morph
from g1patchhamster.parser.scan import parse_patch_file
from g1patchhamster.protection import WriteIntoProtectedFolder
from g1patchhamster.sysex.packets import (
    SEND_STRAIGHT_THROUGH,
    SLOTS,
    WAIT_FOR_EACH_ACK,
    is_closing_packet,
    plan_packets,
    run_transfer,
    slot_label,
)
from g1patchhamster.sysex.serialize import (
    WAS_NO_HEADER,
    WAS_NO_KEY,
    UnknownModule,
    ValueOutOfRange,
    plan_upload,
)


#: Where the two files of a run go. **Under `tests/reference/`, never
#: under `messungen/`** - the rule of Abschnitt 101.7, and the same
#: directory shape the two probes already use. An upload at the
#: instrument is a device run like theirs; 118.5.4 is the finding that
#: this was the only one of the three that left nothing behind.
DEFAULT_OUT_DIR = buildinfo.PROJECT_ROOT / "tests" / "reference" / "g1_upload"

#: Where the values start in the two places the input loss is written.
#: The file has room, the terminal has not - the same split
#: `probe_iam` makes, and for the same reason.
LOSS_COLUMN_FILE = 18
LOSS_COLUMN_SCREEN = 12


def describe_sent(message) -> str:
    """Name one outgoing message, **from its bytes.**

    Two kinds leave this command and no others: the packets of the
    transfer, and the closing packet `run_transfer` sends from its
    `finally`. Recognised rather than announced, the rule
    `probe_reject.describe_sent` follows and for the same reason: an
    attribution built from what the tool *meant* to send could not be
    checked against the record by the person reading it.

    Passed to `attribute`, which takes the namer from the tool on
    purpose - `capture.py` knows bytes and stamps and deliberately not
    what any of them mean.
    """
    return ("closing packet" if is_closing_packet(list(message))
            else "data packet")


def _decoded_report(capture: Capture, *, title: str, loss: InputLoss) -> str:
    """What this project reads out of those bytes - **derived, not measured.**

    Every incoming frame with the message that was on the wire before it.
    **That pairing is the point** (118.5.4, second consequence): a run
    that ends in `AckTimeout` cannot say from its counts alone whether
    the synth was silent or whether an answer went missing, and the only
    thing that can settle it afterwards is which packet each frame
    followed. `Attributed` says what it is - the last thing sent, not
    the cause - so the reader draws the conclusion and not the tool.
    """
    lines = [
        f"# {title}",
        "# DECODED, derived from the raw capture beside this file. This",
        "# can be redone at any time; the capture cannot. Where the two",
        "# disagree, the capture is right.",
        "#",
        *loss.screen(column=LOSS_COLUMN_FILE),
        "#",
    ]
    paare = attribute(capture, describe_sent)
    if not paare:
        lines.append("No frame received - nothing to decode.")
        return "\n".join(lines) + "\n"

    for number, item in enumerate(paare, start=1):
        message = list(item.event.message)
        delta = ("" if item.delta_s is None
                 else f", {item.delta_s * 1000:.3f} ms after it")
        lines.append("")
        lines.append(f"[{number}] {item.event.at_s * 1000:.3f} ms, "
                     f"{len(message)} bytes")
        lines.append(f"    raw:            {item.event.hex}")
        lines.append(f"    after:          {item.after}{delta}")
        ack = read_ack(message)
        if ack is not None:
            lines.append(f"    reading:        {ack}")
            continue
        rejection = read_rejection(message)
        if rejection is not None:
            lines.append(f"    reading:        {rejection}")
            continue
        lines.append("    reading:        neither an ACK nor a refusal")
    return "\n".join(lines) + "\n"


class NothingLeftToSend(Exception):
    """`--drop-unknown` would leave no module at all (Aufgabe 591, S6;
    decision F-6 of the Auftraggeber of 2026-10-30, D3 of Bericht 590).

    Measured on a patch made of G1-Mods modules only: one packet of 91
    bytes, an empty patch, that would have overwritten the slot (Bericht
    589, BF-9). Refused for **every** patch, not only for G1-Mods ones: a
    switch that empties a slot is data lost at the instrument, whatever
    the modules were. `modules` are the ones that would have been left
    out. A patch that has no module in its file is not this case and is
    sent as before - that is what the file says.
    """

    def __init__(self, modules: list) -> None:
        self.modules = modules
        super().__init__(f"all {len(modules)} module(s) would be left out")


def refused_names(modules) -> str:
    """The types of refused modules, for stderr: "type 6 (Random)" for a
    module of the G1-Mods layer, behind "G1-Mods: "; "type 93" for one
    nobody describes (Aufgabe 591)."""
    types = sorted({(m.type_id, m.mods.name if m.mods is not None else None)
                    for m in modules})
    mods = [f"type {t} ({name})" for t, name in types if name is not None]
    other = [f"type {t}" for t, name in types if name is None]
    return "; ".join(part for part in (
        "G1-Mods: " + ", ".join(mods) if mods else "", ", ".join(other)) if part)


def build_transfer(path: Path, slot: int, policy, drop_unknown: bool, *,
                   drop_legacy_morph: bool = False):
    """The patch as a planned transfer, or the two refusals it can raise.

    A module the catalog cannot describe has no type number the synth
    would understand. NME drops such modules without a word; `plan_upload`
    turns that silence into a question, and this refuses to answer it on
    the user's behalf unless they said `--drop-unknown` - `UnknownModule`.

    **The second one is `ValueOutOfRange`**, and it was missing from this
    line until Aufgabe 222: a value the file carries and the format has
    no room for, `octaveShift: 115` being the measured one. It comes out
    of `plan.sections()` like the first, it is not a `ValueError`, and
    both callers - this command and the preview server's `_serve` - have
    to name it themselves.

    **`octaveShift` is no longer one of them** (AUFTRAG 148.3, built in
    Aufgabe 256). An implausible or missing value becomes `2`, the way
    Clavia's editor does, and the substitution is recorded on
    `plan.conversions` instead of stopping the upload. The plan comes
    back from here, so a caller that wants to say *which* patch it
    happened to has both halves in one place - `plan.conversions` and
    `plan.name`, plus the `path` it passed in. `_header`, where the
    substitution is made, has neither (AUFTRAG 160.2).

    **Nothing here announces it.** Who does is AUFTRAG 160.7 Punkt 1 and
    is not decided; until then the channel carries and nobody reads it.

    **`drop_legacy_morph` answers the question for one module only** -
    the morph module of a v2.10 file (`extract.is_legacy_morph`), left out
    the way Clavia's editor leaves it out. The preview server passes it
    since Aufgabe 512 (Entscheid des Auftraggebers vom 2026-10-21: such
    patches are sent without a word); any other module the catalog cannot
    describe is still refused with `UnknownModule`. This command keeps
    `--drop-unknown` as a switch that defaults to refusing (same decision,
    Frage 6) and does not pass it.

    **The third refusal since Aufgabe 591 is `NothingLeftToSend`**: with
    `drop_unknown`, when every module of the patch would be left out.
    """
    patch = extract_modules(parse_patch_file(path))
    # **The file's name, never the `Name=` of a v2.10 header** (Aufgabe
    # 534, P8 (a), Auftraggeber 2026-10-24): the list and the banner name
    # the file, and up to 533 the G1 showed another name for 5 291 of the
    # 11 906 readable v2.10 files - "No Name" for 630, "Project" for
    # `Contrasts` (Bericht 534, C2). A v3.0 file has no header name and
    # always went by its file name. `serialize._write_name` cuts it to 16.
    plan = plan_upload(patch, path.stem)
    if drop_unknown:
        for module in plan.unknown:
            plan.accept(module)
        if plan.unknown and all(m.catalog is None for m in patch.modules):
            raise NothingLeftToSend(list(plan.unknown))
    elif drop_legacy_morph:
        for module in plan.unknown:
            if is_legacy_morph(patch, module):
                plan.accept(module)
    sections = plan.sections()
    return plan, plan_packets(sections, slot=slot, policy=policy)


def _list_ports(backend, out) -> int:
    outputs = ports_module.output_ports(backend)
    inputs = ports_module.input_ports(backend)
    print("Outputs:", file=out)
    for port in outputs or ():
        print(f"  {port.name}", file=out)
    if not outputs:
        print("  (none)", file=out)
    print("Inputs:", file=out)
    for port in inputs or ():
        print(f"  {port.name}", file=out)
    if not inputs:
        print("  (none)", file=out)
    return 0


def _notice(text: str) -> None:
    """The screen half of the transfer core's announcements.

    The core does not print - a server that keeps a line protocol on
    stdout (Abschnitt 129.3) could not use one that did - so it hands
    every line here, and this command puts it where all its other
    lines go: stderr.
    """
    print(text, file=sys.stderr)


def unreadable_reason(parsed) -> str:
    """Why this file cannot be sent, in one clause, for the person.

    **Four wordings, not one** (AUFTRAG 291 Abschnitt 2.3).
    `parse_patch_file` keeps these cases apart in its own `error` field
    already (`parser/scan.py`, Suchtexte `empty file`, `no recognized
    Version= line`, `version line found but no sections parsed`), and a
    single "not a valid patch file" would throw 244 files of version
    1.10 into the same pot as three empty ones - denying the
    Auftraggeber exactly the answer he would need.

    **The version case reads the version out.** `raw_version` carries it
    even when `family` is `None` (`parser/detect.py`, Suchtext
    `raw_version = text[match.start()`), and it is `None` for a file with
    no version line at all - which is what tells those two apart here.

    **And a fifth shape exists**, which 291's table of four does not
    name: `parse_patch_file` folds an `OSError` - a missing file, a
    directory, no permission - into a failed `ParseResult` too, as it
    does any unexpected exception. Those two pass `error` through
    unchanged rather than get a sentence of their own: the wording is
    the operating system's and inventing one over it would say less.

    English, because this command is (Aufgabe 290: three hits for
    `texts` in `cli/`, all three in `gui.py`).
    """
    error = parsed.error or "the file could not be read"
    if error == "empty file":
        return "the file is empty"
    if error.startswith("no recognized Version= line"):
        if parsed.raw_version:
            return (f"this is a Nord Modular patch version "
                    f"{parsed.raw_version}, and only 2.10 and 3.0 can be read")
        return 'no "Version=Nord Modular patch" line was found'
    if error == "version line found but no sections parsed":
        return "a version line was found but no sections"
    return error


def _conversion_line(name: str, conversion) -> str:
    """One substitution, in words, for the person who ran the upload.

    **It says what was changed, and nothing about how it sounds.**
    Aufgabe 289 went looking for the place where `octaveShift` reaches a
    note - keyboard or MIDI - and did not find it. What is measured is
    that the value in the file was changed; that is all this claims
    (AUFTRAG 290, Entscheidung 2).

    **It names the patch**, which is the whole reason the channel hangs
    off the return value rather than off `_header`: at 163 to 335
    patches per full archive run, a message without a name cannot be
    placed (AUFTRAG 160.1, 160.2).

    **Three wordings, not two.** `found` is `None` for both a missing
    key and an unreadable header, and telling a user their header is
    unreadable when it is merely quiet about one key would be a wrong
    statement about their file - 41 archive files are of the first kind
    against 13 of the second. `Conversion.was` is what keeps them apart
    (AUFTRAG 162.8 Punkt 3, Aufgabe 290).
    """
    if conversion.was == WAS_NO_HEADER:
        what = (f"the file has no readable header, so {conversion.field} "
                "is unknown")
    elif conversion.was == WAS_NO_KEY:
        what = f"{conversion.field} is not in the file"
    else:
        what = (f"{conversion.field} was {conversion.found}, which the "
                "format has no room for")
    return f"{name}: {what}; written as {conversion.used} instead"


def main(argv: list[str] | None = None, backend=None) -> int:
    # First thing in every entry point: this process IS the application,
    # so it may open the user's real index and settings - see livedata.py.
    livedata.unlock(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    archivort.install_protection()
    parser = argparse.ArgumentParser(
        description="Send a patch to a named ALSA port. There is no default "
                    "port and no default slot: every upload overwrites "
                    "whatever is in the target slot.")
    parser.add_argument("patch", type=Path, nargs="?", default=None,
                        help="the .pch file to send")
    parser.add_argument("--port", default=None,
                        help="the ALSA output port, named exactly or by a "
                             "substring that matches exactly one")
    parser.add_argument("--slot", type=int, default=None,
                        help=f"target slot, one of {SLOTS} - required, and "
                             "its contents are overwritten")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the packets instead of sending them; "
                             "needs no port and no synth")
    parser.add_argument("--straight-through", action="store_true",
                        help="do not wait for the synth's ACK between "
                             "packets (see packets.SEND_STRAIGHT_THROUGH)")
    parser.add_argument("--list-ports", action="store_true",
                        help="print the ALSA ports and stop")
    parser.add_argument("--listen-seconds", type=float, default=None,
                        help="how long to wait for an answer to each of the "
                             "three IAm requests - or, with --passive, how "
                             "long to listen in all")
    parser.add_argument("--passive", action="store_true",
                        help="do not ask: listen only, sending nothing at "
                             "all. Weaker - a G1 whose slot holds a silent "
                             "patch says nothing for minutes (96.2)")
    parser.add_argument("--drop-unknown", action="store_true",
                        help="upload without modules the catalog cannot "
                             "describe, instead of refusing")
    # **No switch turns the record off**, and that is the decision, not
    # an omission (118.5.4). The record is the evidence for a run at the
    # instrument, and evidence that has to be asked for beforehand is
    # missing on exactly the runs that go wrong - `LiveRecord` exists
    # because a crash on 2026-08-23 took a whole measurement with it.
    # `probe_reject` and `probe_iam` have no such switch either; these
    # two are theirs, word for word.
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="where the raw record and its decoding go "
                             f"(default: {DEFAULT_OUT_DIR})")
    parser.add_argument("--sync-record", action="store_true",
                        help="fsync the raw record after every single line. "
                             "Costs about 2.5 ms per line (88.6) and buys "
                             "surviving the machine dying, not the process")
    parser.add_argument("--label", default=None,
                        help="the file-name stem of the run (default: the "
                             "patch's own name)")
    args = parser.parse_args(argv)

    if backend is None:
        backend = ports_module.RtMidiBackend

    if args.list_ports:
        try:
            if isinstance(backend, type):
                backend = backend()
            return _list_ports(backend, sys.stdout)
        except ports_module.MidiUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 4

    if args.patch is None:
        print("error: no patch file given", file=sys.stderr)
        return 2
    if args.slot not in SLOTS:
        print(f"error: --slot is required and must be one of {SLOTS} - there "
              "is no default, because a default would overwrite a slot "
              "nobody named", file=sys.stderr)
        return 2

    policy = SEND_STRAIGHT_THROUGH if args.straight_through else WAIT_FOR_EACH_ACK

    # Asked before `build_transfer`, because that would not say it:
    # `parse_patch_file` folds a missing or unreadable file into a failed
    # `ParseResult`, `extract_modules` folds that into an empty patch, and
    # the chain ends in a one-packet transfer that would overwrite the
    # slot with nothing - measured, not assumed. The parse runs twice this
    # way; a wrong overwrite costs more.
    #
    # Word for word the check `cli/vorhoer_diener._serve` has carried
    # since Aufgabe 221 (Suchtext `if not parsed.ok`); only the answer
    # differs - a line and an exit code instead of a protocol reply. It
    # was the one of `build_transfer`'s two callers without it
    # (AUFTRAG 291 Abschnitt 0).
    #
    # **`5`, and the name for it is already in `outcomes.py`** - the
    # digit means "the patch is no good, nothing was opened and nothing
    # was sent", and `PATCH_UNREADABLE` was written for exactly this case
    # and never reached until now.
    parsed = parse_patch_file(args.patch)
    if not parsed.ok:
        print(f"error: {args.patch}: {unreadable_reason(parsed)}; "
              "nothing was sent", file=sys.stderr)
        return 5

    try:
        plan, transfer = build_transfer(args.patch, args.slot, policy,
                                        args.drop_unknown)
    except UnknownModule as exc:
        if all(m.mods is not None for m in exc.modules):
            # Aufgabe 591 (S6; D1 of Bericht 590): every one of them is a
            # module of the G1-Mods layer. Mixed with a number nobody
            # describes, the sentence below, as on the server's road.
            print(f"error: G1-Mods modules, which this program cannot send "
                  f"yet: {refused_names(exc.modules).removeprefix('G1-Mods: ')}. "
                  "Pass --drop-unknown to upload without them.", file=sys.stderr)
            return 5
        names = ", ".join(f"type {t}" for t in
                          sorted({m.type_id for m in exc.modules}))
        print(f"error: the catalog cannot describe these modules, so they "
              f"would go missing without a word: {names}. Pass "
              "--drop-unknown to upload without them.", file=sys.stderr)
        return 5
    except NothingLeftToSend as exc:
        # Aufgabe 591 (S6; F-6 of 2026-10-30): `5`, the digit for "the
        # patch is no good, nothing was opened and nothing was sent".
        print(f"error: nothing would be left to send: every module is one "
              f"this program cannot send ({refused_names(exc.modules)}).",
              file=sys.stderr)
        return 5
    except ValueOutOfRange as exc:
        # **A value the patch carries but the format has no room for**
        # (Aufgabe 222). `ValueOutOfRange` is an `Exception` and not a
        # `ValueError`, so the clause below never saw it and the command
        # ended in a traceback - measured on `Stockholm.pch`,
        # `octaveShift: 115 does not fit in 3 bits`. The same hole
        # `_serve` inherited from here and closed in Aufgabe 221.
        #
        # **`5` and not a free `10`.** In this command the digit means
        # "the patch is no good, nothing was opened and nothing was
        # sent", and it already carries two cases that mean exactly
        # that - `unknown-modules` and `patch-unreadable` in
        # `outcomes.py`. This is the third of the same kind, so it gets
        # the same digit. `0`-`9` are all taken here and free values
        # start at `10` (Aufgabe 159, C.1); none of the four tools uses
        # a two-digit code today, and being the first would say this
        # case is unlike its two neighbours when it is not.
        #
        # **What it does not get is a name**, and that is a gap rather
        # than a decision: `outcomes.py` holds one name per case, this
        # case is new, and adding one is the Auftraggeber's call.
        print(f"error: {args.patch}: {exc}", file=sys.stderr)
        return 5
    except (OSError, ValueError) as exc:
        print(f"error: {args.patch}: {exc}", file=sys.stderr)
        return 5

    print(f"{args.patch}: {describe(transfer)}", file=sys.stderr)

    # **The announcer AUFTRAG 160.7 Punkt 1 left open** - Weg (A) of
    # 162.6, decided 2026-09-20. `148.3` asks for the substitution to be
    # "gemeldet, nicht still vollzogen", and until here the channel
    # carried while nobody read it.
    #
    # **One line per substitution, deliberately not a summary.** A full
    # archive run reaches 388 of them (162.5) and whoever runs it wants
    # the names. **Before the `--dry-run` return**, because a dry run is
    # exactly where somebody checks a patch before sending it.
    for conversion in plan.conversions:
        _notice(_conversion_line(plan.name, conversion))

    if args.dry_run:
        # **Nothing is opened and nothing is chosen.** A dry run that
        # needed a port would be a dry run nobody could do at their desk.
        sender = DryRunSender()
        outcome = run_transfer(transfer, sender)
        print(f"\ndry run: {outcome.sent} messages, nothing sent",
              file=sys.stderr)
        return 0

    if isinstance(backend, type):
        # Constructed here rather than at parse time, and here rather
        # than before the returns above, so that --help, a bad argument,
        # an unreadable patch and a dry run all still work on a machine
        # with no MIDI stack. It stood before them until Aufgabe 299,
        # which is why a dry run asked for `python-rtmidi` and exited 4
        # on the first machine that had none (297 Abschnitt 3.4).
        # `--list-ports` is the one caller left above; it builds the
        # backend inside its own `try`, which already answered
        # `MidiUnavailable` with the same line and the same 4.
        try:
            backend = backend()
        except ports_module.MidiUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 4

    try:
        port = ports_module.choose(ports_module.output_ports(backend),
                                   args.port or "")
    except ports_module.MidiUnavailable as exc:
        # Kept apart from a wrong port name on purpose: "there is no MIDI
        # stack here" and "that name matches nothing" lead to two
        # different next steps, and one exit code for both would hide it.
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except (ports_module.PortNotFound, ports_module.AmbiguousPortName) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3

    # **The full name, before anything goes out.** Not the abbreviation
    # the user typed - that is the thing being confirmed, not the answer.
    print(f"Port: {port.name}", file=sys.stderr)
    # **Through `slot_label`, like every other line that names a slot.**
    # The number is our argument; the letter is what the person standing
    # at the instrument can read off the box (118.5.5). This is the one
    # warning that runs before the first byte goes out, so it is the one
    # place where reading the wrong slot still costs nothing.
    print(f"{slot_label(args.slot)} will be overwritten.", file=sys.stderr)

    try:
        transfer_core.require_instrument(port, backend,
                                         ask=not args.passive,
                                         seconds=args.listen_seconds,
                                         on_notice=_notice)
    except NoG1Heard as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 6
    except ports_module.MidiUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except OSError as exc:
        # The port went away between being chosen and being asked. Its
        # own exit code, not the G1's: nothing was learned about the
        # instrument here.
        print(f"error: asking on {port.name!r} failed: {exc}",
              file=sys.stderr)
        return 4

    try:
        listening, listen_error = transfer_core.find_input(
            port, backend, policy=transfer.policy)
    except transfer_core.NoAckInput as exc:
        print(f"error: {port.name!r} has no input side that can be told "
              f"apart, so no ACK can be read from it: {exc.reason}. "
              "--straight-through sends without reading answers.",
              file=sys.stderr)
        return 3

    # **The record is opened before the ports, not after the run** (88.5).
    # From here on every line is on the disk as it happens; the run this
    # is built against is the one that leaves nothing when the machine
    # freezes (105.10).
    out_dir = DEFAULT_OUT_DIR if args.out_dir is None else args.out_dir
    label = args.label or args.patch.stem
    title = f"upload, run {label!r}"
    fields = provenance(
        Patch=str(args.patch),
        Slot=slot_label(args.slot),
        Policy=transfer.policy.name,
        Packets=f"{len(transfer.messages)} including the closing packet",
        **{"Input port": "-" if listening is None else listening.name,
           "Output port": port.name,
           "Command": "g1patchhamster-upload "
                      + " ".join(argv or sys.argv[1:])},
    )
    record = base = record_error = None
    if listening is None:
        # Nothing to listen on, so nothing to record. The upload is the
        # purpose and the record is the evidence - it does not get a vote
        # on whether the run happens.
        print(f"warning: {port.name!r} has no input side that can be told "
              f"apart: {listen_error}. Nothing is recorded and no answer "
              "is read.", file=sys.stderr)
    else:
        record, base, record_error = open_record(out_dir, f"upload-{label}",
                                                 title=title, fields=fields,
                                                 sync=args.sync_record)
        if record is None:
            print(f"warning: cannot write into {out_dir}: {record_error}",
                  file=sys.stderr)
            print("The upload happens anyway and the capture goes to stdout "
                  "at the end - but nothing is being written as it arrives.",
                  file=sys.stderr)
        else:
            print(f"Record: {record.path} (being written as it arrives)",
                  file=sys.stderr)

    capture = Capture(journal=record)
    # What ALSA dropped before we could read it (91). Filled in when the
    # input port closes, which is before the record is finished below.
    verlust = InputLoss(capture)
    # Built before the input is opened, because the transfer core's
    # callback closes over it: an `AckReader` created afterwards would
    # not be reading.
    reader = AckReader() if transfer.policy.wait_for_ack else None

    ack_failure = None
    try:
        outcome = transfer_core.run(
            transfer, port, listening, backend,
            capture=capture, on_loss=verlust, reader=reader,
            note=f"upload of {args.patch}: "
                 f"{len(transfer.messages)} packets to "
                 f"{slot_label(args.slot)}, policy "
                 f"{transfer.policy.name}",
            on_notice=_notice)
    except AckFailure as exc:
        # Raised once both ports are closed. Kept rather than rethrown:
        # the record is closed and the receipts are printed below,
        # before this becomes an exit code.
        ack_failure = exc
    except AckWaitingUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 7
    except ports_module.MidiUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4

    # **The raw record is closed and verified first, the decoding after**
    # (84.1): the decoding is derived and can be redone from the file
    # above at any time, the record cannot be redone at all.
    raw = decoded = None
    if listening is not None:
        try:
            if record is None:
                raise record_error
            raw = record.finish(fields=verlust.field())
            decoded = write_report(
                out_dir / f"{base}-decoded.txt",
                _decoded_report(capture, title=title, loss=verlust))
        except (WriteIntoProtectedFolder, OSError) as exc:
            # **Where this parts company with the two probes, on purpose.**
            # They `return 5` here, because for them the filing *is* the
            # result. This command's result is on the instrument: the
            # patch is already in the slot, and failing the run over its
            # paperwork would report a successful upload as a failure.
            # So: a warning, the capture on stdout to be saved by hand,
            # and the exit code keeps saying what happened to the upload.
            print(f"warning: cannot write into {out_dir}: {exc}",
                  file=sys.stderr)
            print("The upload itself was not affected. The capture follows "
                  "on stdout - save it by hand if this run mattered.",
                  file=sys.stderr)
            print(capture.raw_report(title=title,
                                     fields={**fields, **verlust.field()}))

    def _absage_auf_das_abschlusspaket():
        """The refusal that answered the closing packet, or `(None, None)`.

        **Read out of the capture, not out of `AckReader`.** The closing
        packet is deliberately never waited for (`PortSender.__call__`,
        Suchtext `not is_closing_packet(message)`), so its answer is
        never popped from the reader's queue - that is the whole of
        118.5.2. The capture has it, because the capture has every frame.

        `attribute` pairs each frame with the message that was on the
        wire before it, and says what that is: the last thing sent, not
        the cause. The line printed from this says the same.
        """
        for item in attribute(capture, describe_sent):
            if item.after != "closing packet":
                continue
            refusal = read_rejection(list(item.event.message))
            if refusal is not None:
                return item, refusal
        return None, None

    def _belege() -> None:
        """What the run counted and what came back, wherever it comes out.

        **One helper and not two blocks** (118.5.2a): the count line used
        to sit behind the `return` of the failure path, so an upload that
        died of an `AckTimeout` printed no counts at all - the one case
        where "did the G1 say anything?" is the question being asked.
        """
        if reader is not None:
            # What came back, including what was ignored: "the G1 said
            # nothing" and "the G1 said plenty, none of it an answer" are
            # two different diagnoses and only the counts tell them apart.
            # **`heard` is the third of them** (118.5.2b): it counts every
            # frame before any distinction, and until now it reached the
            # user only inside the text of a timeout. The other two mean
            # exactly what they meant before.
            print(f"{reader.acknowledged} ACKs read, {reader.ignored} other "
                  f"frames ignored, {reader.heard} frames heard in all on "
                  "the input port.", file=sys.stderr)
        item, refusal = _absage_auf_das_abschlusspaket()
        if refusal is not None:
            # **The one frame this command used to throw away** (118.5.2).
            # Six device runs delivered it, 6 ms after the closing packet,
            # and the listening window there is the sender's 40 ms gap
            # (Aufgabe 143, `doku/messung-aufgabe143/`). The wording is
            # `Rejection.__str__`, the same the decoding beside the record
            # uses - one refusal must not read two ways.
            wann = ("" if item.delta_s is None
                    else f", {item.delta_s * 1000:.1f} ms after it")
            print(f"The synth answered the closing packet{wann}: {refusal}",
                  file=sys.stderr)
        # **Under the counts, because it is about them** (103.1). "The
        # synth said nothing" and "an answer was dropped on the way in"
        # end in the same silence, and this is the only line that tells
        # them apart - which is the second half of 118.5.4.
        for zeile in verlust.screen(column=LOSS_COLUMN_SCREEN):
            print(zeile, file=sys.stderr)
        if capture.journal_error is not None:
            print(f"warning: the live record stopped mid-run: "
                  f"{capture.journal_error}. What is in the file ends "
                  "there; the decoding beside it is complete.",
                  file=sys.stderr)
        if raw is not None:
            print(f"Raw capture: {raw}", file=sys.stderr)
        if decoded is not None:
            print(f"Decoded:     {decoded}", file=sys.stderr)

    if ack_failure is not None:
        # **The transfer is already closed** - `run_transfer` sends the
        # closing packet out of its `finally` before this arrives here,
        # which is the whole reason a failed wait raises instead of
        # returning a verdict.
        where = ("" if ack_failure.packet is None
                 else f" at packet {ack_failure.packet} of "
                      f"{len(transfer.messages)}")
        kind = ("refused by the synth"
                if isinstance(ack_failure, UploadRejected)
                else "no answer from the synth")
        print(f"error: upload stopped{where} - {kind}: {ack_failure}",
              file=sys.stderr)
        # Not "the synth is free": `run_transfer` swallows a failing
        # closing packet so that it cannot displace the real cause, and
        # on this path its outcome never gets built. What can be said is
        # what was attempted.
        print("A closing packet was sent on the way out, so the synth "
              "should not be parked - unless the port had gone too. If the "
              f"instrument is silent now: g1patchhamster-unstick --slot "
              f"{args.slot} --port {port.name!r} --send", file=sys.stderr)
        _belege()
        return 9

    print(f"\n{outcome.sent} messages sent, {outcome.reason}", file=sys.stderr)
    _belege()
    if outcome.closed:
        print("A closing packet went out - the transfer did not finish.",
              file=sys.stderr)
    if outcome.synth_left_parked:
        print("WARNING: the synth may be parked in bulk-receive state. Run "
              f"g1patchhamster-unstick --slot {args.slot} --port "
              f"{port.name!r} --send", file=sys.stderr)
        return 8
    return 0 if outcome.completed else 1


if __name__ == "__main__":
    raise SystemExit(main())
