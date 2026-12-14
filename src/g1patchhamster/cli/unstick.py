"""Free a G1 left parked in bulk-receive state (A5.3).

    g1patchhamster-unstick                 # slot 0, hex to stdout
    g1patchhamster-unstick --slot 2
    g1patchhamster-unstick --slot 2 --out close.syx

An upload that stops without a packet flagged `last` can leave the synth
waiting for the rest of a transfer that will never arrive. What is known
about that state, and from where (Aufgabe 525, C3):

* **Seen at a real G1, after an upload the synth refused** (NME issue
  #40, opened by animatek, closed with ff68d80): the refusal was the
  checksum fault of issue #39, in section 14 of 16 of SY-1
  RndBlips1.pch. After it the G1 sent 0 bytes for several seconds, did
  not answer the first packet sent again, and NME reported "handshake
  timeout". What freed it was a **complete** upload, with its `last`
  packet.
* **Not measured: that an empty `last` packet is enough.** The issue
  proposes it, and NME does it that way (`ConnectionManager.cpp`, the
  comment above `closeUploadTransfer`); this command sends the same
  seven bytes. That they free a G1 parked as in the issue nobody has
  seen.
* **A silent abort is a different state** (Bericht 519): the G1-Emu,
  stopped after 7 of 8 packets with no `last` and no refusal, went on
  answering IAm. A refusal was not measured there, and the Emu sends no
  idle stream at all.

**Silence in the Lights/VoiceCount stream is the sign to look for** -
the 0 bytes of the issue -, and it is the reason this exists as a
command of its own rather than a flag on the upload: by the time it is
needed, the upload that caused it is long over, quite possibly in
another session.

    g1patchhamster-unstick --slot 2 --port "USB Uno MIDI Interface MIDI 1" --send

**Printing is still the default; sending needs `--send` and `--port`.**
The hex form stays the default output because the bytes are also useful
by hand - `amidi -p <port> -S "$(...)"` or any SysEx tool - and because a
command whose default action puts bytes on a wire is a command that does
it by accident.

**`--port` is required for `--send`, named in full in the output before
anything goes out, and never guessed.** No default, no first port, no
list this command picks from. Same rule as the upload, same reason: the
port name belongs to the interface, not to the instrument.

**And unlike the upload, this is deliberately *not* gated on
identifying a G1 first.** That is the client's decision (Aufgabe 75, Teil
2.2) and the argument is short: a G1 parked as in issue #40 was silent
on every channel - nothing at all for several seconds, no answer to the
packet sent again (Abschnitt 57.4 says the same after NME). A gate here
would fail to recognise the instrument
precisely when somebody is trying to free it; it would be at its
strictest exactly when it most needs to be got round.

Aufgabe 82 did not change that. The gate on the upload now *asks* -
Abschnitt 99.3 - and the question goes unanswered by a parked instrument
just as the listening did.

What makes the asymmetry safe is what the two commands put on the wire.
An upload on the wrong port **destroys something** - it overwrites a slot,
and no slot is safe. This message is seven bytes with the `last` flag set
and no payload; on anything that is not a G1 it is a short manufacturer
SysEx message that nothing will act on.

No `livedata.unlock()` here, unlike the other entry points. That call
declares a process entitled to open the user's real index and settings,
and this one reads neither; it needs a slot number and nothing else.
Leaving the guard armed costs this command nothing and keeps the "too
careful" failure mode, which is the one to have.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from g1patchhamster import archivort
from g1patchhamster.midi import ports as ports_module
from g1patchhamster.midi.sender import PortSender
from g1patchhamster.protection import (
    WriteIntoProtectedFolder,
    guard_write,
)
from g1patchhamster.slots import SLOT_NAMES
from g1patchhamster.sysex.packets import (
    SEND_STRAIGHT_THROUGH,
    SLOTS,
    close_transfer,
    slot_label,
)


def render(message: list[int]) -> str:
    """The message as spaced uppercase hex, the form SysEx tools expect."""
    return " ".join(f"{b:02X}" for b in message)


def main(argv: list[str] | None = None, backend=None) -> int:
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    #
    # Still no `livedata.unlock()`, for the reason the module docstring
    # gives. The consequence is deliberate: if the handover to the new
    # setting is still due, writing it is refused here and reported, the
    # floor stands anyway, and the next start of the main window does it
    # properly.
    archivort.install_protection()
    parser = argparse.ArgumentParser(
        description="Build the empty terminating packet that frees a G1 "
                    "stuck in bulk-receive state. Prints it; sends it only "
                    "with --send and a named --port.")
    parser.add_argument("--slot", type=int, default=0,
                        help=f"target slot, one of {SLOTS} (default: 0). "
                             "The front panel does not number its slots, "
                             f"it letters them {' '.join(SLOT_NAMES)}: "
                             f"--slot {SLOTS[-1]} is the one marked "
                             f"{SLOT_NAMES[-1]} (Abschnitt 120).")
    parser.add_argument("--out", type=Path, default=None,
                        help="also write the raw bytes to this .syx file")
    parser.add_argument("--quiet", action="store_true",
                        help="print only the hex, no explanation")
    parser.add_argument("--port", default=None,
                        help="the ALSA output port to send to, named exactly "
                             "or by a substring matching exactly one")
    parser.add_argument("--send", action="store_true",
                        help="actually put the seven bytes on --port")
    args = parser.parse_args(argv)

    try:
        message = close_transfer(args.slot)
    except ValueError as exc:
        # The slot lives in the two lowest bits of the header byte, so a
        # value outside 0..3 would not fail - it would quietly close a
        # different slot. `close_transfer` refuses; this reports it.
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(render(message))
    if args.out is not None:
        # **Through the guard, and write what it hands back.** `--out`
        # takes a path from the command line, and the archive is one
        # `--out ~/Dokumente/…` away. That this file has nothing to do
        # with the archive is not the point: the rule is that every write
        # in the package passes here, and `tests/test_protection.py`
        # walks the tree to make sure none slips by.
        try:
            guard_write(args.out).write_bytes(bytes(message))
        except WriteIntoProtectedFolder as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 3
    if args.send:
        code = _send(message, args, backend)
        if code:
            return code
    if not args.quiet:
        # **Both numbers** (105.4, 87.5). This command is reached with
        # an instrument already misbehaving, and "which slot did I just
        # free" is exactly the question somebody gets wrong there.
        print(f"\n{len(message)} bytes, {slot_label(args.slot)}: the empty "
              "`last` packet.", file=sys.stderr)
        if not args.send:
            print("Send it to the synth's SysEx input to end the parked "
                  "transfer - either with --send --port ..., or by hand.",
                  file=sys.stderr)
        if args.out is not None:
            print(f"Raw bytes written to {args.out}", file=sys.stderr)
    return 0


def _send(message: list[int], args, backend) -> int:
    """Put the seven bytes on the port the caller named. Zero on success.

    Deliberately no `require_g1` here - see the module docstring. What is
    *not* skipped is naming the port in full before sending: the user
    typed an abbreviation, and echoing the abbreviation back would confirm
    nothing.
    """
    if backend is None:
        backend = ports_module.RtMidiBackend
    if isinstance(backend, type):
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

    print(f"Port: {port.name}", file=sys.stderr)
    try:
        with backend.open_output(port.index) as opened:
            # SEND_STRAIGHT_THROUGH, not the default policy: there is
            # nothing here to wait for. A parked G1 answers nothing at
            # all - that is what being parked means - so a sender that
            # waited for an ACK would time out on every success.
            PortSender(opened, SEND_STRAIGHT_THROUGH)(list(message))
    except ports_module.MidiUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except OSError as exc:
        print(f"error: sending on {port.name!r} failed: {exc}",
              file=sys.stderr)
        return 4
    print(f"Sent {len(message)} bytes to {port.name}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
