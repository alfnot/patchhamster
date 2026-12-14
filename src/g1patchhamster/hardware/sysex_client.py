"""Previewing over the project's own MIDI path - no NME involved.

`PreviewTarget` gets its third implementation here: `NmeClient` talks to
Animatek NME's control socket, `FakeNme` stands in for the tests, and
this one drives the pre-listen server of Auftrag Abschnitt 129 as a
child process. The server speaks one JSON object per line: orders go in
on its stdin, and every stdout line is an answer, a `notice`, or the
one-time `ready` line - measured at the device on 2026-09-05, with the
G1 audibly switching patches.

**The server is started by `connect_server()` and by nothing else**
(Aufgabe 219; Auftrag 129.9: "Ohne Verbindung kein Vorhoeren"). Up to
Aufgabe 218 it was started at first need - any order paid the cold
start as a side effect, and with a remembered port the first need was
the window opening itself. Now the orders demand a connected server
instead of arranging one: `open_patch` raises `PreviewNotConnected`,
`loaded_slots` answers `{}`, exactly as they already answered their
other failures. This is the guarantee behind the connect button; the
greyed-out affordances in the window are only the courtesy.

The point of keeping the server (Abschnitt 129.3) is unchanged: the
connect press pays the expensive part once - the process start (25.8 ms
measured) plus the one-time instrument detection (3 to 9.6 s measured) -
and every preview after it only the transfer. Because that first wait
looks like a defect if nobody says what it is, `on_cold_start` fires
just before the slow start, and 129.3 makes that visibility a
requirement, not a nicety.

**Since Aufgabe 218 the connection can be asked for by name.**
`connect_server()` starts the server and returns a `ServerInfo` - the
port, and the firmware and serial the detection heard; `ask_iam()` asks
the running server for a fresh `IAm` over the output it already holds
and - since Aufgabe 550 - an input opened for that order alone,
without sending a patch (built in 218, wired to nothing - E2 of 219
keeps it lying ready on purpose). `on_ready` and `on_gone` join
`on_cold_start`, so a display can follow the same three moments this
class already lives through; since Aufgabe 219 the connect button does -
since Aufgabe 427 two of them: the window says its own two steps from
the request on (`ui/preview.py`, P5) and leaves `on_cold_start` unwired.

**Failures come out as the five exception types the preview dialog
already knows** - decided by the Auftraggeber for this build: the
message table upstairs translates exactly `NmeUnreachable`,
`NmeTimeout`, `PatchFileMissing`, `UnplayablePatch` and `NmeRefused`
into sentences, and a sixth type would land on screen as a bare
`str(error)`. That two of those names say "Nme" while no NME is
involved is a known blemish, kept deliberately: renaming them is a
separate task, together with the wording of the sentences.

**`loaded_slots()` asks the server's `slots` op** (Aufgabe 211): the
measured two-request path per slot - `RequestPatch` for the pid,
`GetPatch Header` for the name (128.13, 130.5). Every slot the round
decided is in the dict: with its name, or with `None` for a slot that
acknowledged with the measured empty signature (`pid` and `pid2` both
0) and then answered nothing - **read as empty, and that reading is an
assumption**: `GetPatch` has never been sent to a known-empty slot, so
"empty" and "the answer was lost" cannot yet be told apart by
measurement. Any other finding - a mute slot, a refusal, a damaged
answer, a nonzero pid without a name - makes the whole answer `{}`.
Empty means "I know nothing", never "all free"; the display side draws
that distinction (a slot at the G1 is practically never free - after
every restart the device loads EnhancDX into all four, Auftrag
Abschnitt 123.10).

**`{}` is what the connect button now reads as a failure** (E2 of
Aufgabe 250): the names are the evidence that the line carries in both
directions, so a round that found out nothing turns the button red
rather than leaving a green face over a connection nobody tested
backwards (126.5).

**Dying is arranged twice.** The ordinary way is the server's own
orphan guard: `close()` closes the child's stdin, EOF makes the server
shut both MIDI ports in order and exit 0. That covers the common case,
where the window has already waited for the preview worker and the
server sits between orders. A server wedged inside a transfer would not
see the EOF until the transfer ends, so terminate() with a grace
period and kill() after it stay as the backstop - never SIGTERM alone
(Auftrag Abschnitt 133.7; terminate() reached a wedged child in 2.4 ms
when it was measured).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, Queue
from threading import Lock, Thread
from typing import Callable

from g1patchhamster import weiche
from g1patchhamster.hardware.nme import (
    DEFAULT_PREVIEW_SLOT,
    MidiInterfaceMissing,
    MidiSupportMissing,
    MidiSystemFull,
    NmeError,
    NmeRefused,
    NmeTimeout,
    NmeUnreachable,
    PatchFileMissing,
    PreviewNotConnected,
    UnplayablePatch,
    _default_parse_check,
)
from g1patchhamster.slots import SLOT_NAMES

#: Longest silence tolerated while the server starts up, per line. The
#: slow part is the one-time detection: up to three IAm requests 3 s
#: apart, 9.648 s measured against a real Uno. The server announces the
#: phases as `notice` lines and every line restarts this clock, so the
#: budget covers one silent stretch, not the whole start.
READY_WAIT_SECONDS = 20.0

#: Longest silence tolerated while an order runs, per line. A safety
#: net, not the working limit: the sender's own per-packet ACK deadline
#: turns a mute instrument into an answer line by itself, and a healthy
#: transfer keeps the line audibly alive with notices and sub-second
#: packet gaps. Only a wedged server goes this quiet.
ANSWER_WAIT_SECONDS = 30.0

#: How long the EOF on stdin gets before terminate() follows, and how
#: long terminate() gets before kill() follows. **The 2.0 is not
#: justified here.** Until Aufgabe 219 this line pointed at the probe
#: widget's own grace (`TERMINATE_GRACE_MS`); `bebba52` deleted that
#: constant together with the child it guarded, and the number was
#: kept as it stood. Nothing in the code says why two seconds and not
#: one or five. What *is* measured still holds: the times it covers
#: are far below it (orderly EOF shutdown and terminate() both act
#: within milliseconds).
END_GRACE_SECONDS = 2.0

#: The name of the reading thread each server child gets (Aufgabe 639).
#: A name and not only an object, so that a leak can be counted from
#: outside - `threading.enumerate()` is how the tests look for it.
READER_THREAD_NAME = "sysex-client-reader"


class UploadStopped(NmeRefused):
    """The G1 took part and the upload stopped: it refused a packet
    (`failure` "rejected") or did not answer one (`failure` "no_ack").

    **A refusal like any other** - a subclass, so everything that knows
    `NmeRefused` knows this one too, and the code is the same
    `open_patch_failed`. What it adds is the one fact the light at the
    headphones needs and the prose cannot carry safely (Aufgabe 508): the
    server names it in the additive `failure` field of its answer.
    """

    def __init__(self, message: str, failure: str):
        super().__init__("open_patch_failed", message)
        self.failure = failure


class UnknownModules(NmeRefused):
    """The server would not send the patch: it carries a module the
    catalog cannot describe (`failure` "unknown_module"). Up to Aufgabe
    511 that was every 2.10 patch with its morph module, type 6; since
    512 the server sends those without it, and this is left as the guard
    for any other number - none in today's index.

    **The G1 never took part** - unlike `UploadStopped`, nothing went
    out. A refusal all the same, with the same code, so everything that
    knows `NmeRefused` knows this one; what it adds is the name the
    window needs to say that the cause is in the patch (Aufgabe 510, B6),
    read from the additive `failure` field rather than from the prose.
    """

    failure = "unknown_module"
    #: Whether every refused module is one of the G1-Mods layer - see
    #: `ModsModules`. Read by attribute (`preview.said_for`).
    g1mods = False

    def __init__(self, message: str):
        super().__init__("open_patch_failed", message)


class ModsModules(UnknownModules):
    """`UnknownModules`, where every refused module is one of the G1-Mods
    layer (Aufgabe 591, S5; D1 of Bericht 590): the server's answer says
    `"g1mods": true` beside `failure` "unknown_module". A subclass, so
    everything that knows `UnknownModules` - the light, its tooltip -
    still holds; the banner says that PatchHamster cannot send G1-Mods
    modules yet, instead of "not in Clavia's module list".
    """

    g1mods = True


class DamagedPatch(NmeRefused):
    """The server would not send the patch: it stores a value the format
    or the catalog has no room for (`failure` "value_out_of_range", the
    serialiser's `ValueOutOfRange`) - a morph index of 4, 599 voices, a
    cable colour of 8 (Bericht 511, C1).

    Built like `UnknownModules` (Aufgabe 512, B4): **the G1 never took
    part**, the code is the same `open_patch_failed`, and the name comes
    from the additive `failure` field, not from the prose, which carries
    the value for stderr.
    """

    failure = "value_out_of_range"

    def __init__(self, message: str):
        super().__init__("open_patch_failed", message)


@dataclass(frozen=True)
class ServerInfo:
    """What the server said about the connection it holds.

    Read out of two lines of the same shape: the one-time `ready` line
    and the answer to the `iam` op (Aufgabe 218 gave both the same
    fields). `port` is the output side the server opened, `input_port`
    the input side it listens on - both as the server named them, not as
    the settings spell them, because a substring in the settings can
    match a longer real name.

    **`None`, never a stand-in.** A server can be ready without ever
    having heard an `IAm`: the detection accepts the idle
    Lights/Meters/VoiceCount stream as evidence too. Then `firmware` is
    `None` and the caller has to say so rather than print a version it
    was never told - which is exactly the fault Aufgabe 217 found in the
    button's green caption, where "v3.3" was a constant in the source.
    """

    port: str
    input_port: str
    heard: int
    firmware: str | None = None
    serial: int | None = None
    device: int | None = None


def _whole_number(value) -> int | None:
    # `isinstance(True, int)` is true, and a protocol line is somebody
    # else's JSON: a `"serial": true` must not become a serial of 1.
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _server_info(line: dict) -> ServerInfo:
    """One protocol line read into the object, defensively.

    Every field is taken only when it has the type it should have. A
    line is the output of another process, and one that has been
    upgraded or downgraded under a running window is exactly the case
    the additive protocol is built for.
    """
    firmware = line.get("firmware")
    port = line.get("output")
    listening = line.get("input")
    return ServerInfo(
        port=port if isinstance(port, str) else "",
        input_port=listening if isinstance(listening, str) else "",
        heard=_whole_number(line.get("heard")) or 0,
        firmware=firmware if isinstance(firmware, str) and firmware else None,
        serial=_whole_number(line.get("serial")),
        device=_whole_number(line.get("device")),
    )


def _lost_connection(answer: dict) -> NmeUnreachable:
    """What a fatal answer becomes (Aufgabe 630), by its fields alone: `is
    True`, and never by the wording of `error`."""
    error = answer.get("error", "") or "the MIDI connection was lost"
    if answer.get("sequencer_full") is True:
        return MidiSystemFull(error)
    if answer.get("interface_missing") is True:
        return MidiInterfaceMissing(error)
    return NmeUnreachable(error)


def _spawn(args: list[str]) -> subprocess.Popen:
    # stderr stays inherited on purpose: ALSA grumbles there, and that
    # belongs in the terminal, not parsed and not silently dropped.
    return subprocess.Popen(args, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=None)


@dataclass
class _Reader:
    """One child's reading thread and the queue it fills (Aufgabe 639).

    Tied to the one `proc` it reads: a queue is never handed on to the
    next child, so a chunk the old child wrote late - after a timeout,
    before `kill()` reached it - stays in the old queue, which nobody
    reads any more.
    """

    proc: subprocess.Popen
    chunks: Queue
    thread: Thread


def _pump(stream, chunks: Queue) -> None:
    """The reading thread: the child's stdout, chunk by chunk, into its queue.

    **Why a thread and not `select`** (Aufgabe 639; Auftrag 189, way T in
    the chunk form; decided 2026-11-06, 637 F-1 (a)): on Windows
    `select.select` takes sockets only and refuses a pipe with
    `WSAENOTSOCK` (10038). A blocking read in a thread of its own works on
    every platform - it is what CPython's own `Popen.communicate` does on
    Windows.

    The chunks go in exactly as `os.read` returns them, so the caller's
    deadline still restarts per chunk, not per line (V5, 637 F-3 (a)).
    The end of the file goes in once, as `b""`, and the thread ends with
    it. It holds the stream object, not only its number, so the
    descriptor cannot be closed and handed to another file while this
    reads. An `OSError` or a closed stream reads as the end: this side
    cannot tell it from one, and the callers already have their answer
    for an end (S-3 of Bericht 639).
    """
    while True:
        try:
            chunk = os.read(stream.fileno(), 65536)
        except (OSError, ValueError):
            chunk = b""
        chunks.put(chunk)
        if not chunk:
            return


def _let_the_reader_go(reader: _Reader | None) -> None:
    """Wait a little for the reading thread of a child that is gone.

    Its read returns at the child's end, so the thread is through within
    milliseconds; the join only makes "gone" true when the caller returns
    rather than a moment later. A child even `kill()` could not confirm
    away keeps its thread - a daemon, blocked in `os.read`, which the
    interpreter does not wait for at exit; joining it would only hang the
    caller (Auftrag 189.6: the thread is freed by ending the child, and
    by nothing else).
    """
    if reader is None or reader.proc.poll() is None:
        return
    reader.thread.join(END_GRACE_SECONDS)


def _names_from(entries) -> dict[int, str | None]:
    """The display's dict out of the server's per-slot findings.

    Three rules, in order, per slot:

    1. A named slot is in the dict, with its name.
    2. A slot whose ACK carried the measured empty signature - `pid`
       and `pid2` both 0, at least one ACK, no error - is in the dict
       with `None`, which the display reads as "leer" (E4 of Aufgabe
       250). **That "no name behind pid 0/0" means "empty" is an
       assumption** (the four empty slots of 2026-09-05 all carried
       0/0, but the full slot A of 2026-09-03 carried 0/0 *and*
       answered with its name - so 0/0 alone proves nothing, and only
       the missing name tips this reading). A full slot whose answer
       was lost would look the same and would be shown as "leer"; the
       risk is written down rather than hidden, and only a device
       measurement of `GetPatch` at a known-empty slot can retire it.
    3. Everything else - a mute slot, a refusal, a damaged or unreadable
       answer, a nonzero pid with no name, a malformed entry - makes
       the *whole* answer `{}`. Findings this side cannot vouch for must
       not be laundered into a claim about a slot.

    **Since Aufgabe 250 an empty slot is named rather than left out**
    (E4). Up to 249 it was absent, and the display read absence from a
    non-empty dict as "frei" - which made four empty slots at the G1
    indistinguishable from a round that found out nothing, both `{}`.
    That distinction is what E1/E2 now hang the button's colour on, so
    it has to be carried rather than inferred: a round that decided
    every slot answers with a dict of `len(SLOT_NAMES)` entries, and
    only a round that decided nothing answers `{}`.
    """
    if not isinstance(entries, list) or len(entries) != len(SLOT_NAMES):
        return {}
    named: dict[int, str | None] = {}
    seen: set[int] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            return {}
        slot = entry.get("slot")
        if not isinstance(slot, int) or not 0 <= slot < len(SLOT_NAMES) \
                or slot in seen:
            return {}
        seen.add(slot)
        name = entry.get("name")
        if isinstance(name, str) and name:
            named[slot] = name
            continue
        if (entry.get("error") is None and entry.get("acks")
                and entry.get("pid") == 0 and entry.get("pid2") == 0):
            named[slot] = None
            continue
        return {}
    return named


class SysExClient:
    """The pre-listen server, held as a child and spoken to per line.

    `port_provider` is called at each cold start and answers with the
    user's chosen ALSA port name, or `""` for "none chosen yet" - read
    fresh every time, because the choice can change while the window is
    open. `spawn` and `parse_check` are seams for the tests, like the
    backend parameter of the server itself.
    """

    def __init__(self, port_provider: Callable[[], str], *,
                 out_dir: Path | None = None, parse_check=None, spawn=None,
                 ready_wait: float = READY_WAIT_SECONDS,
                 answer_wait: float = ANSWER_WAIT_SECONDS):
        self._port_provider = port_provider
        self._out_dir = out_dir
        self._parse_check = parse_check or _default_parse_check
        self._spawn = spawn or _spawn
        self._ready_wait = ready_wait
        self._answer_wait = answer_wait
        #: Called right before a slow start (process plus detection), so
        #: a display can announce the wait. Assigned, not passed in. The
        #: window's controller wired itself up here until Aufgabe 426;
        #: since 427 it announces its two steps from the request and
        #: leaves this unset (`ui/preview.py`, P5).
        self.on_cold_start: Callable[[], None] | None = None
        #: The other two moments of the same life, added in Aufgabe 218
        #: and built exactly like `on_cold_start`: `on_ready` when the
        #: server's `ready` line has been read, with what it said;
        #: `on_gone` when a child this side was talking to has been let
        #: go. Together the three are enough for a display to follow the
        #: connection without asking - which is the whole of way (b1) in
        #: Auftrag 129.9.
        #:
        #: **Both fire while the client's lock is held**, like
        #: `on_cold_start` before them, and both fire on the preview
        #: worker thread. A handler that does more than hand the fact on
        #: (a queued Qt signal is the intended one) would hold up the
        #: order that is running.
        #:
        #: `close()` deliberately fires neither: it is the window's own
        #: end at `aboutToQuit`, where a queued signal would arrive at a
        #: widget already being torn down.
        self.on_ready: Callable[[ServerInfo], None] | None = None
        self.on_gone: Callable[[], None] | None = None
        #: True when the last slot round came back and not one request in
        #: it was acknowledged - since Aufgabe 534 the round ends at the
        #: first slot without an ACK, so this is "slot A said nothing".
        #: False for a round that heard an ACK, and for one that did not
        #: come back at all: nothing is known then. Read by the window to
        #: choose the sentence beside red (`preview.no_names_message`).
        self.slots_unanswered = False
        self._proc: subprocess.Popen | None = None
        self._info: ServerInfo | None = None
        self._ready = False
        self._buffer = bytearray()
        #: The reading thread of the child in `_proc`, and its queue - since
        #: Aufgabe 639, in place of `select` (`_pump`). Started right after
        #: the spawn, or at the first read of a child set from outside;
        #: dropped together with `_proc` by `_abandon` and `close`.
        self._reader: _Reader | None = None
        self._order_number = 0
        #: The slot of the `vorhoeren` order in flight, `None` between
        #: orders. Written by the order's own thread, read by `abort_order`.
        self._order_slot: int | None = None
        #: The slot whose closing packet the next server sends first
        #: (Aufgabe 521, D1), or `None`. **Written by `abort_order`, read
        #: and cleared by `_ensure_server` and `close`** - never at the same
        #: time: the connect after a given-up order is queued only once the
        #: ending is done (`PreviewController._on_aborted`), and a press in
        #: between waits on the preview pool behind the order that
        #: `abort_order` is ending.
        self._owed_close: int | None = None
        # One order at a time. The preview pool is single-threaded
        # already; the lock keeps that a property of this class rather
        # than of its one current caller.
        self._lock = Lock()

    # --- the interface ------------------------------------------------

    def open_patch(self, path: Path, slot: int = DEFAULT_PREVIEW_SLOT) -> str:
        # The same three local guards as the socket client, in the same
        # order, so the two implementations answer bad input with the
        # same exception - the drift the interface test exists to catch.
        if slot not in range(len(SLOT_NAMES)):
            raise NmeRefused("invalid_slot",
                             f"slot must be 0-{len(SLOT_NAMES) - 1} (A-D)")
        if not Path(path).is_file():
            raise PatchFileMissing(str(path))
        if not self._parse_check(path):
            raise UnplayablePatch(str(path))

        with self._lock:
            self._require_connected()
            self._order_number += 1
            order_id = f"p{self._order_number}"
            order = {"id": order_id, "op": "vorhoeren",
                     "path": str(Path(path).resolve()), "slot": slot}
            self._order_slot = slot
            try:
                try:
                    self._proc.stdin.write(
                        (json.dumps(order, ensure_ascii=True) + "\n")
                        .encode("utf-8"))
                    self._proc.stdin.flush()
                except OSError as exc:
                    self._abandon()
                    raise NmeUnreachable(
                        f"the preview server is gone: {exc}") from exc
                answer = self._read_answer(order_id)
            finally:
                self._order_slot = None

        if answer.get("ok"):
            # The server reports no patch name of its own; the file's
            # stem is what it labels the run with, and it is what the
            # fake returns too.
            return Path(path).stem
        error = answer.get("error", "")
        if answer.get("fatal"):
            # A lost port ends the server (its one fatal case). Forget
            # the child so the next press starts a fresh one - the user
            # may have replugged by then.
            self._abandon()
            raise _lost_connection(answer)
        failure = answer.get("failure")
        if failure in ("rejected", "no_ack"):
            raise UploadStopped(error, failure)
        if failure == UnknownModules.failure:
            if answer.get("g1mods") is True:
                raise ModsModules(error)
            raise UnknownModules(error)
        if failure == DamagedPatch.failure:
            raise DamagedPatch(error)
        raise NmeRefused("open_patch_failed", error)

    def loaded_slots(self) -> dict[int, str | None]:
        """What the four slots hold - `{slot: name}`, `None` for a slot
        measured empty, or `{}` for "no knowledge". Never raises: the
        slot display is a convenience, and a question it cannot answer
        is answered with "unbekannt", which is what `{}` makes the
        window say. The mapping from the server's per-slot findings to
        this dict is `_names_from` - the rules and the one assumption in
        them are documented there and in the module docstring.

        This starts nothing (Aufgabe 219): without a connected server
        the answer is `{}` at once, the same shape every other failure
        here already has. Up to 218 this call paid a cold start instead -
        and with a remembered port the window's startup refresh was the
        first need, so the server started with no user action at all
        (W1 of Aufgabe 217). That is the path the lock closes.
        """
        with self._lock:
            self.slots_unanswered = False
            if not self._connected():
                return {}
            self._order_number += 1
            order_id = f"p{self._order_number}"
            order = {"id": order_id, "op": "slots"}
            try:
                self._proc.stdin.write(
                    (json.dumps(order, ensure_ascii=True) + "\n")
                    .encode("utf-8"))
                self._proc.stdin.flush()
            except OSError:
                self._abandon()
                return {}
            try:
                answer = self._read_answer(order_id)
            except NmeError:
                return {}
        if not answer.get("ok"):
            if answer.get("fatal"):
                self._abandon()
            return {}
        entries = answer.get("slots")
        self.slots_unanswered = bool(entries) and isinstance(entries, list) and not any(
            isinstance(entry, dict) and entry.get("acks") for entry in entries)
        return _names_from(entries)

    def connect_server(self) -> ServerInfo:
        """Start the server if it is not running, and say what it found.

        **The public name for what `_ensure_server` has always done in
        private.** Until Aufgabe 218 the only way to start the server was
        to want something from it - a preview, or the slot names - and
        the connection was a side effect of the order. 129.9 turns that
        round: pressing connect is to be the deliberate act, and a
        deliberate act needs a method of its own to be wired to.

        `connect_server` and not `connect`, because that is what it
        connects: the pre-listen server, and only by consequence the
        instrument behind it. A press that goes green after this has been
        told that *this client's* server is ready - the honest claim, and
        the one that closes B1 of 217 (grey while the server was sending)
        rather than replacing it with a second one.

        Cheap when the server already runs: the stored `ServerInfo` comes
        back with no round trip and nothing is restarted. Raises the same
        exceptions the orders raise - `NmeUnreachable` for no port, a
        server that would not start, or one that reported a reason;
        `NmeTimeout` for a server that went quiet.
        """
        with self._lock:
            self._ensure_server()
            return self._info

    def ask_iam(self) -> ServerInfo:
        """Ask the running server whether the instrument still answers.

        The client half of the `iam` op (Aufgabe 218): eight bytes over
        the ports the server already holds, no patch, no slot touched.
        This is way (b2) of 217 - "wer ihr nicht traut, drueckt" - and
        the answer is about the same connection every transfer goes
        through, which the button's own `probe_iam` child never was.

        **A silent instrument comes back as an answer, not an
        exception**: `firmware` is then `None` and `heard` is 0. The
        server keeps that division deliberately (`_serve_iam`), and this
        side keeps it too, because "the G1 did not answer" is what the
        display exists to show. Exceptions stay for the cases where the
        conversation itself failed.

        **The stored info is left alone.** What comes back is this
        round's reading, and whether a fresh silence should overwrite
        what the `ready` line once said is a display decision, not this
        one's.

        Starts nothing, like every other order here since Aufgabe 219:
        the lock of 217's Abschnitt 2 is built, and asking a server that
        was never connected is `PreviewNotConnected`, not a start.
        """
        with self._lock:
            self._require_connected()
            self._order_number += 1
            order_id = f"p{self._order_number}"
            order = {"id": order_id, "op": "iam"}
            try:
                self._proc.stdin.write(
                    (json.dumps(order, ensure_ascii=True) + "\n")
                    .encode("utf-8"))
                self._proc.stdin.flush()
            except OSError as exc:
                self._abandon()
                raise NmeUnreachable(
                    f"the preview server is gone: {exc}") from exc
            answer = self._read_answer(order_id)

        if answer.get("ok"):
            return _server_info(answer)
        error = answer.get("error", "")
        if answer.get("fatal"):
            self._abandon()
            raise _lost_connection(answer)
        raise NmeRefused("iam_failed", error)

    def is_available(self) -> bool:
        # "Would a call succeed right now", not "make one succeed": this
        # must never start the server, and it makes no round trip. It
        # answers for the server - running and past its detection; a G1
        # switched off since then surfaces at the next order instead.
        return self._connected()

    def _connected(self) -> bool:
        proc = self._proc
        return proc is not None and proc.poll() is None and self._ready

    def _require_connected(self) -> None:
        """The guarantee of "ohne Verbindung kein Vorhoeren" (129.9).

        Called under the lock by every order. `PreviewNotConnected` and
        not the plain `NmeUnreachable`: the state has its own sentence,
        because the remedy - press the connect button - is not the cable
        advice the general one gives (C3 of Aufgabe 219).
        """
        if not self._connected():
            raise PreviewNotConnected(
                "no preview server is connected - connecting is the "
                "button's deliberate act since Auftrag 129.9")

    # --- lifetime -----------------------------------------------------

    def close(self) -> bool:
        """End the held server: EOF first, then the insisting ladder.

        True when the child is confirmed gone - including the ordinary
        case where none was running. False for the one child even
        `kill()` could not confirm away; since Aufgabe 219 the window's
        shutdown reads that verdict (`stop_and_wait`) and reports it
        rather than passing over it, the promise the two pools already
        keep.
        """
        with self._lock:
            proc, self._proc = self._proc, None
            reader, self._reader = self._reader, None
            self._ready = False
            self._info = None
            self._buffer.clear()
            # A deliberate end - a port change, a disconnect, the window
            # closing - drops what a given-up order owed (D1): after a port
            # change the next server stands on another interface, and the
            # packet must never go there (Abschnitt 126.6).
            self._owed_close = None
        # The reading thread goes with its child (Aufgabe 639): on every
        # way out of the ladder, once the child is gone.
        try:
            if proc is None or proc.poll() is not None:
                return True
            try:
                proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=END_GRACE_SECONDS)
                return True
            except subprocess.TimeoutExpired:
                pass
            proc.terminate()
            try:
                proc.wait(timeout=END_GRACE_SECONDS)
                return True
            except subprocess.TimeoutExpired:
                pass
            proc.kill()
            try:
                proc.wait(timeout=END_GRACE_SECONDS)
                return True
            except subprocess.TimeoutExpired:
                # Nothing left to try; the pipes are closed and the child
                # is the kernel's problem now.
                return False
        finally:
            _let_the_reader_go(reader)

    def stop_and_wait(self, limit_ms: int | None = None) -> bool:
        """End the held server and say whether it is confirmed gone.

        **The handle `ui/shutdown.py` calls** - the same name and shape
        the probe child's step had until Aufgabe 218, so the shutdown
        module keeps using its one method and its one report.

        `limit_ms` is the shared shutdown budget and is accepted for the
        contract's sake, not threaded into the ladder: `close()` spends
        at most three rungs of `END_GRACE_SECONDS` (6 s), under every
        budget the caller passes (`shutdown.LIMIT_MS` is 15 s), and the
        rungs are not shortened for a small remainder because a `kill()`
        confirmed late still beats one never confirmed. What a spent
        budget would lose is the confirmation, and that is exactly what
        the return value reports.

        One honest limit, named rather than hidden: `close()` takes the
        lock, so behind a *wedged* order this can wait for that order's
        own timeout first - the property the aboutToQuit path has had
        since Aufgabe 210. The window shuts the pools down first, so the
        ordinary close finds the lock free.
        """
        return self.close()

    def abort_order(self) -> bool:
        """End the child **without the lock**, while an order holds it.

        The road of Aufgabe 508 (B3): a request given up after fifteen
        seconds is still waiting inside `open_patch`, under the lock, and
        `close()` would wait behind it for up to `ANSWER_WAIT_SECONDS`.
        This ends the process and leaves everything else to the order's
        own thread: it reads the end of file, lets the child go
        (`_abandon`, which fires `on_gone`) and raises
        `NmeUnreachable("... ended mid-order")`. Nothing of the
        conversation's state is touched here, so the two threads never
        write the same field - the one field this writes since Aufgabe 521,
        `_owed_close`, no other thread writes while it runs (see `__init__`).

        `terminate()`, then `kill()` - never SIGTERM alone (133.7), and
        `kill()` is what reaches a child that has been stopped: a stopped
        process holds SIGTERM until it is continued. True when the child
        is confirmed gone, or none ran.

        **And the slot of the order is remembered** (Aufgabe 521, D1): a
        server ended mid-transfer may have left the G1 parked there - the
        server's own SIGTERM handler sends the closing packet when it gets
        to, but `kill()` two seconds later leaves it no chance. So the next
        server sends that slot's closing packet before anything else
        (`--close-first`, `_ensure_server`). Only for a `vorhoeren` order:
        an `iam` or `slots` round opens no transfer.
        """
        slot = self._order_slot
        if slot is not None:
            self._owed_close = slot
        proc = self._proc
        if proc is None or proc.poll() is not None:
            return True
        proc.terminate()
        try:
            proc.wait(timeout=END_GRACE_SECONDS)
            return True
        except subprocess.TimeoutExpired:
            pass
        proc.kill()
        try:
            proc.wait(timeout=END_GRACE_SECONDS)
            return True
        except subprocess.TimeoutExpired:
            return False

    # --- the child ----------------------------------------------------

    def _ensure_server(self) -> None:
        if self._proc is not None and self._proc.poll() is None and self._ready:
            return
        self._abandon()
        port = self._port_provider()
        if not port:
            # Deliberately not guessed (Auftrag Abschnitt 126.6): a
            # guessed port is a SysEx block at whichever device happened
            # to enumerate first.
            raise NmeUnreachable("no MIDI interface has been chosen yet")
        if self.on_cold_start is not None:
            self.on_cold_start()
        args = [sys.executable, "-m", "g1patchhamster.cli.vorhoer_diener",
                "--port", port]
        if weiche.frozen():
            # Frozen, `sys.executable` is this program and no interpreter:
            # `-m` would start the window again (Auftrag 173.4). The program
            # takes the server through its switch (Aufgabe 653, K2argF).
            args = [sys.executable, weiche.TOOL_MARK, "vorhoer_diener", "--port", port]
        if self._out_dir is not None:
            args += ["--out-dir", str(self._out_dir)]
        owed = self._owed_close
        if owed is not None:
            # Owed by an order `abort_order` ended (D1). Kept until a
            # server is ready: one that refuses before its detection may
            # not have sent it, and the next start tries again.
            args += ["--close-first", str(owed)]
        try:
            self._proc = self._spawn(args)
        except OSError as exc:
            raise NmeUnreachable(
                f"the preview server would not start: {exc}") from exc
        self._chunks_of_this_child()
        while True:
            line = self._read_json_line(self._ready_wait)
            if line is None:
                self._abandon()
                raise NmeUnreachable(
                    "the preview server ended before it was ready")
            if "notice" in line:
                continue
            if line.get("ready"):
                self._ready = True
                if owed is not None:
                    # The server sends it before its detection, so a ready
                    # server has sent it.
                    self._owed_close = None
                # Kept, not counted and dropped: the firmware and the
                # serial the detection heard live in this one line and
                # nowhere else (Aufgabe 218, W2 of 217).
                self._info = _server_info(line)
                if self.on_ready is not None:
                    self.on_ready(self._info)
                return
            self._abandon()
            reason = line.get("error") or "the preview server reported no reason"
            if line.get("sequencer_full") is True:
                # Its own type since Aufgabe 424 (E3): the one refusal whose
                # remedy is a restart and not a cable - see `MidiSystemFull`.
                raise MidiSystemFull(reason)
            if line.get("rtmidi_missing") is True:
                # Its own type since Aufgabe 588 (F-1 of Bericht 581): the
                # package is missing, not the G1 - see `MidiSupportMissing`.
                raise MidiSupportMissing(reason)
            if line.get("interface_missing") is True:
                # Its own type since Aufgabe 630 (628 F-2 (a)): the interface
                # is not in the list - see `MidiInterfaceMissing`.
                raise MidiInterfaceMissing(reason)
            raise NmeUnreachable(reason)

    def _read_answer(self, order_id: str) -> dict:
        while True:
            line = self._read_json_line(self._answer_wait)
            if line is None:
                self._abandon()
                raise NmeUnreachable(
                    "the preview server ended mid-order")
            if "notice" in line:
                continue
            if line.get("id") == order_id:
                return line
            # An answer to an order this client never made, or made in a
            # life it has already walked away from: skip it, the next
            # line is still coming.

    def _chunks_of_this_child(self) -> Queue:
        """The queue of the child in `_proc`, its reading thread started
        at the first need (Aufgabe 639).

        Ordinarily that is right after the spawn in `_ensure_server`. A
        child set into `_proc` from outside - the reading-contract tests
        of Aufgabe 302 do that, to see `None` themselves - gets its thread
        at its first read instead. A reader left over from another child
        is dropped here, never reused.
        """
        proc = self._proc
        reader = self._reader
        if reader is None or reader.proc is not proc:
            chunks = Queue()
            thread = Thread(target=_pump, args=(proc.stdout, chunks),
                            name=READER_THREAD_NAME, daemon=True)
            thread.start()
            reader = self._reader = _Reader(proc, chunks, thread)
        return reader.chunks

    def _read_json_line(self, wait: float) -> dict | None:
        """One protocol line, or `None` for EOF.

        Reads raw chunks and splits on newlines itself, deliberately: what
        is left of a chunk after its first line stays in `_buffer`, and the
        next call answers from there without waiting at all - three lines
        written at once cost one wait (Auftrag 189.1). Up to Aufgabe 638
        the chunks came from `select` and `os.read` here; since 639 the
        child's reading thread hands them over through its queue (`_pump`),
        because Windows refuses `select` on a pipe.

        **Every arriving chunk restarts the clock** - also one without a
        newline in it. Until Aufgabe 639 this said "every arriving line";
        measured it was always per chunk (Bericht 301, W5; guarded by V5,
        `test_today_a_drip_of_bytes_keeps_restarting_the_deadline`), and
        637 F-3 (a) decided to keep it so for now. `wait` bounds one
        silent stretch, not a whole conversation, and not one line.
        """
        chunks = self._chunks_of_this_child()
        while b"\n" not in self._buffer:
            try:
                chunk = chunks.get(timeout=wait)
            except Empty:
                # A server this quiet cannot be told apart from a wedged
                # one, and its next late line would answer the wrong
                # order. Walk away; the next press starts fresh.
                self._abandon()
                raise NmeTimeout("the preview server is not answering")
            if chunk == b"":
                # Put back: the end stays the end for the next read too,
                # as a closed pipe stayed readable under `select`.
                chunks.put(chunk)
                return None
            self._buffer.extend(chunk)
        raw, _, rest = bytes(self._buffer).partition(b"\n")
        self._buffer[:] = rest
        text = raw.decode("utf-8", errors="replace").strip()
        if not text:
            return {"notice": ""}
        try:
            return json.loads(text)
        except ValueError as exc:
            self._abandon()
            raise NmeRefused("invalid_response", text[:200]) from exc

    def _abandon(self) -> None:
        """Forget the child, ending it if it still runs.

        Used on every path that leaves the conversation in doubt - a
        timeout, a broken line, a fatal answer. The next order pays a
        fresh cold start rather than resuming a dialogue whose state
        this side no longer knows.
        """
        proc, self._proc = self._proc, None
        reader, self._reader = self._reader, None
        self._ready = False
        self._info = None
        self._buffer.clear()
        if proc is None:
            # Nothing was being talked to, so nothing was lost. Said
            # here because `_ensure_server` calls this on every cold
            # start, and a display told "gone" before it was ever told
            # "ready" would flicker for no event at all.
            return
        if self.on_gone is not None:
            self.on_gone()
        try:
            proc.stdin.close()
        except OSError:
            pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=END_GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    proc.wait(timeout=END_GRACE_SECONDS)
                except subprocess.TimeoutExpired:
                    pass
        # Ended - also by `abort_order` from another thread, before this
        # read the end of its file - so the reading thread is through.
        _let_the_reader_go(reader)
