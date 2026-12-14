"""The names of the cases the four command line tools can end in.

**One name per case, not per exit code.** The exit codes are what they
have always been and nothing here changes them; they are simply not
enough. Aufgabe 159 counted it: `probe_iam`'s `3` carries six different
situations, `upload`'s `4` carries five, and the same digit means
different things in different tools - `5` is "the files could not be
written" in the two probes and "the patch file is no good" in `upload`.
A reader who has only the digit cannot act on it.

**And a caller across a process boundary has only the digit** (Aufgabe
164). Exception type and call site - the two things a library caller
tells the cases apart by - do not survive `subprocess`. Aufgabe 164
measured the pairs that are then left indistinguishable: cases 2 and 5
of `ports.choose` produce byte-identical sentences, and so do cases 3
and 6. That is why this file exists, and why `probe_iam` writes the name
of its case on stdout as `RESULT: <name>`.

**What a wrong name costs, stated where it will be read.** The button
this is built for has two colours, and they are two different
instructions:

* **red** - re-plug the interface. The port is not there.
* **yellow** - switch the G1 on, check the DIN cable. The port is there
  and the instrument is not answering.

Aufgabe 153 calls the red line "the one line that saves a restart", and
a G1 restart puts all four slots back to EnhancDX (123.10). Showing
yellow where red belongs therefore costs more than a click.

## The catalogue is wider than what is applied

Only `probe_iam` writes these names today. The other three tools are
listed all the same, because the point of a shared place is that two
tools with the same case get **the same name** - and there are eleven
such shared cases below. Where a name is applied by no tool yet, the
comment says which tool the case belongs to and where it is raised.

## The form of the marker

    RESULT: port-not-found

`RESULT: ` (eight characters), then the name, then the end of the line.
**The name is the whole rest of the line** - there are no further
fields, and that is a decision rather than an omission: port names carry
spaces, colons and digits (`Midi Through:Midi Through Port-0 14:0`), so
any `key=value` tail would need quoting rules that a reader without a
library cannot be relied on to get right. A caller that wants the port
name already has it - it passed it in. Everything else stays where it
has always been, in the plain text on stderr.

**Exactly one such line per run, on stdout**, and it is the last line of
stdout - with one exception, written out because it is load-bearing: in
`capture-unwritable` the capture itself follows on stdout, because that
is the whole point of that case, and `capture.is_complete` reads the
**last** non-empty line of it. So a reader takes *the one line that
begins with the prefix*, not *the last line*.

Not stderr: `doku/messung-aufgabe158/messung158.py` reads the last
non-empty stderr line as the verdict of a run. That is a measurement
belonging to its day and it is not to be broken.
"""

from __future__ import annotations

#: What every marker line begins with. Eight characters including the
#: space; `line[len(RESULT_PREFIX):]` is the name.
RESULT_PREFIX = "RESULT: "


# --- the MIDI stack itself ------------------------------------------

#: `4` - `ports.MidiUnavailable`: either `python-rtmidi` is not
#: installed, or it is and the ALSA sequencer would not open (a sandbox
#: without `/dev/snd` is the common one).
#: **All four tools**, and several call sites in each: building the
#: backend, listing the ports, opening a port, sending. They share one
#: name because they share one condition and one next step.
NO_MIDI_STACK = "no-midi-stack"


# --- the port name: the six cases of `ports.choose` -------------------
#
# Aufgabe 159 A.1.1 numbered these 1 to 6 and Aufgabe 164 drove every
# one of them. Cases 1 to 4 arise on the output side, 5 and 6 on the
# input side in `detect.input_for`. In the tools they all end in `3`,
# and 2 is byte-identical to 5 and 3 to 6 - which is exactly what the
# names below are for.

#: `3` - case 1: no `--port` was given at all. `choose` is called with
#: `args.port or ""` and refuses an empty name rather than taking the
#: first port. **All four tools.**
PORT_UNNAMED = "port-unnamed"

#: `3` - case 2: the name matches no output port.
#: `no port matches '<name>'; available: ...`
#: **All four tools.** Byte-identical in wording to `input-missing`.
PORT_NOT_FOUND = "port-not-found"

#: `3` - case 3: two or more output ports carry **exactly** this name.
#: ALSA allows it - two of the same interface - and there is nothing
#: left to tell them apart by, so unplugging one is the only fix.
#: **All four tools.** Byte-identical in wording to `input-ambiguous`.
PORT_NAME_DUPLICATED = "port-name-duplicated"

#: `3` - case 4: the name is a substring of several output ports. Unlike
#: case 3 this one the caller can fix by typing more of the name.
#: **All four tools.**
PORT_NAME_AMBIGUOUS = "port-name-ambiguous"

#: `3` - case 5: an output port of that name exists, but there is no
#: input port of the same name - and, since Aufgabe 603, not exactly one
#: input of the same ALSA client with the same port name either
#: (`detect._sibling_input`) - so nothing can be heard back from it.
#: **`probe_iam` and `probe_reject`** (`detect.input_for`, exit `3`);
#: **`upload`** reaches the same case inside `detect.require_g1`, where
#: it comes out as `NoG1Heard` and exit `6` - see `NoG1Heard.case`.
INPUT_MISSING = "input-missing"

#: `3` - case 6: several input ports match the output's name.
#: Same three tools as `input-missing`.
INPUT_AMBIGUOUS = "input-ambiguous"

#: `3` - **`upload` only**, and it is not one of the six above: under an
#: ACK-waiting policy the input side could not be resolved, so no ACK
#: could be read. Suchtext `so no ACK can be read from it`.
ACK_INPUT_UNUSABLE = "ack-input-unusable"

#: `3` - **`unstick` only**: `--out` points inside the protected folder.
#: The one place where `3` is not about a port name at all
#: (`protection.WriteIntoProtectedFolder`).
WRITE_INTO_PROTECTED_FOLDER = "write-into-protected-folder"


# --- arguments --------------------------------------------------------

#: `2` - **`probe_iam`**: `--attempts` below 1.
BAD_ATTEMPTS = "bad-attempts"

#: `2` - **`probe_reject`**: `--payload-bytes` below 1.
BAD_PAYLOAD_BYTES = "bad-payload-bytes"

#: `2` - the slot named is not one of `SLOTS`, or none was named where
#: one is required. **`probe_reject`, `unstick` and `upload`** - one
#: name, although the three get there differently: the two probes and
#: `upload` check `args.slot not in SLOTS` themselves, `unstick` has a
#: default of 0 and lets `close_transfer` refuse anything outside 0..3.
#: The instruction is the same in all three: name a slot in 0..3.
BAD_SLOT = "bad-slot"

#: `2` - **`upload`**: no patch file was given.
NO_PATCH_FILE = "no-patch-file"


# --- the filing -------------------------------------------------------

#: `5` - **`probe_iam` and `probe_reject`**: the raw record or the
#: decoding could not be written, so the capture goes to stdout instead
#: of being lost. **This is the one case in which the marker is not the
#: last line of stdout** - the capture follows it.
CAPTURE_UNWRITABLE = "capture-unwritable"

#: `5` - **`upload`**: the catalogue does not know some of the patch's
#: modules, so they would go missing without a word.
UNKNOWN_MODULES = "unknown-modules"

#: `5` - **`upload`**: the patch file could not be read or parsed.
#: Shares the digit `5` with `capture-unwritable` and means the opposite
#: end of the run - Aufgabe 159 calls this the most dangerous of the
#: collisions between the tools, because both are about a file.
PATCH_UNREADABLE = "patch-unreadable"

#: `5` - **`upload`**: the patch carries a value the format has no room
#: for, so it cannot be sent as it stands. The third case at `5`, after
#: `unknown-modules` and `patch-unreadable`.
PATCH_UNSENDABLE = "patch-unsendable"


# --- the wire ---------------------------------------------------------

#: `4` - an `OSError` while sending on a port that had opened: the port
#: went away mid-run. **`probe_iam`, `probe_reject` and `unstick`.**
PORT_GAVE_UP = "port-gave-up"

#: `4` - **`upload`**: an `OSError` while asking for the `IAm`. Its own
#: case because nothing was learned about the instrument here.
ASK_FAILED = "ask-failed"

#: `6` - **`upload`**, through `detect.require_g1` with `ask=True`:
#: asked three times, nothing identified itself as a G1.
NO_G1_ASKED = "no-g1-asked"

#: `6` - **`upload` with `--passive`**, through `detect.require_g1` with
#: `ask=False`: listened for the idle stream, nothing came.
NO_G1_PASSIVE = "no-g1-passive"

#: `7` - **`upload`**: the policy waits for the synth's ACK and nothing
#: here reads ACKs. Refused before the first packet.
ACK_WAITING_UNAVAILABLE = "ack-waiting-unavailable"


# --- how a run ended --------------------------------------------------

#: `0` - **`probe_iam`**: an `IAm` with `sender = 1` was heard. A G1 is
#: on that port.
G1_ANSWERED = "g1-answered"

#: `1` - **`probe_iam`**: nothing that identifies a G1. The record is
#: written either way. This does **not** separate "nothing came at all"
#: from "something came, but no `IAm`" - that distinction is not in the
#: exit code either and needs `/proc/asound/cards` (STAND.md, Lage 2
#: gegen Lage 4).
NO_IAM = "no-iam"

#: `0` - **`probe_reject`**: some frame came back. **Not a verdict on
#: the run** - a G1 tips out its backlog when the port opens (105.6),
#: so this is near certain and says almost nothing
#: (`AUFTRAG-ARCHIV-110-120.md`, Suchtext `Der Rückgabewert ist nicht
#: das Urteil`).
FRAMES_RECEIVED = "frames-received"

#: `1` - **`probe_reject`**: not one frame came back.
NOTHING_RECEIVED = "nothing-received"

#: `0` - **`unstick`** without `--send`: the closing packet was built,
#: and written to `--out` if one was given. Nothing went on the wire.
PACKET_WRITTEN = "packet-written"

#: `0` - **`unstick`** with `--send`: the closing packet went out.
PACKET_SENT = "packet-sent"

#: `0` - **`upload --list-ports`**: the listing was printed.
PORTS_LISTED = "ports-listed"

#: `0` - **`upload --dry-run`**: the messages were built, nothing sent.
DRY_RUN = "dry-run"

#: `0` - **`upload`**: the transfer finished.
UPLOAD_COMPLETE = "upload-complete"

#: `1` - **`upload`**: the transfer did not finish.
UPLOAD_INCOMPLETE = "upload-incomplete"

#: `8` - **`upload`**: the transfer ran, and the synth may be left
#: parked in bulk-receive state.
SYNTH_LEFT_PARKED = "synth-left-parked"

#: `9` - **`upload`**: the transfer stopped - refused by the synth, or
#: no answer. A closing packet was sent on the way out.
UPLOAD_STOPPED = "upload-stopped"


#: Every name above, in one place. **This is the catalogue** - a name
#: that is not in here is not a name, and `result_line` refuses it.
NAMES = frozenset({
    NO_MIDI_STACK,
    PORT_UNNAMED,
    PORT_NOT_FOUND,
    PORT_NAME_DUPLICATED,
    PORT_NAME_AMBIGUOUS,
    INPUT_MISSING,
    INPUT_AMBIGUOUS,
    ACK_INPUT_UNUSABLE,
    WRITE_INTO_PROTECTED_FOLDER,
    BAD_ATTEMPTS,
    BAD_PAYLOAD_BYTES,
    BAD_SLOT,
    NO_PATCH_FILE,
    CAPTURE_UNWRITABLE,
    UNKNOWN_MODULES,
    PATCH_UNREADABLE,
    PATCH_UNSENDABLE,
    PORT_GAVE_UP,
    ASK_FAILED,
    NO_G1_ASKED,
    NO_G1_PASSIVE,
    ACK_WAITING_UNAVAILABLE,
    G1_ANSWERED,
    NO_IAM,
    FRAMES_RECEIVED,
    NOTHING_RECEIVED,
    PACKET_WRITTEN,
    PACKET_SENT,
    PORTS_LISTED,
    DRY_RUN,
    UPLOAD_COMPLETE,
    UPLOAD_INCOMPLETE,
    SYNTH_LEFT_PARKED,
    UPLOAD_STOPPED,
})


def result_line(name: str) -> str:
    """The marker line for that name, or `KeyError` if it is not one.

    >>> result_line(PORT_NOT_FOUND)
    'RESULT: port-not-found'

    **It refuses rather than passes through**, so that a name invented
    at a call site cannot reach a reader that has no entry for it. The
    catalogue is the point; a marker that could carry anything would be
    another table that drifts.
    """
    if name not in NAMES:
        raise KeyError(f"{name!r} is not in the catalogue in {__name__}")
    return f"{RESULT_PREFIX}{name}"


def name_in(text: str) -> str | None:
    """The one marker name in that output, or `None` if there is none.

    >>> name_in("Some line\\nRESULT: g1-answered\\n")
    'g1-answered'
    >>> name_in("nothing here") is None
    True

    **The one line with the prefix, not the last line** - see the module
    docstring on `capture-unwritable`. Raises `ValueError` if there is
    more than one, because "exactly one per run" is the contract and a
    reader that silently took the first would hide a broken one.
    """
    found = [line[len(RESULT_PREFIX):].strip()
             for line in text.splitlines()
             if line.startswith(RESULT_PREFIX)]
    if len(found) > 1:
        raise ValueError(f"{len(found)} marker lines, expected one: {found}")
    return found[0] if found else None
