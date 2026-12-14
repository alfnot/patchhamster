"""Talking to Animatek NME's control socket.

Auftrag Abschnitt 3 requires the hardware conversation to sit behind an
interface of our own, so that a change on NME's side - or its absence -
touches one file rather than the whole application. `PreviewTarget` is that
interface; `NmeClient` is the real implementation and `FakeNme` (in
`fake.py`) the one the tests use.

**Protocol**, measured at the device on 2026-08-06 and 2026-08-09 rather
than read out of NME's sources (Auftrag Abschnitt 9 and 9.1): line-based
JSON over 127.0.0.1:51027, one fresh TCP connection per call, fields
`method` and `params`. A success answers `{"id", "ok": true, "result": …}`,
a failure `{"id", "ok": false, "error": {"code", "message"}}`.

**Three failure states, kept apart on purpose.** They lead to three
different sentences for the user, and lumping them into one "connection
failed" would hide the one that has actually happened twice during this
project: NME running with its bridge switched off.

* `NmeUnreachable` - nothing is listening. NME is not running, or the
  runtime switch "Enable MCP bridge" in its settings is off. The two are
  indistinguishable from out here, so the message names both.
* `NmeTimeout` - something is listening but does not answer. NME's own
  dispatch blocks on the JUCE message thread behind a watchdog, so a busy
  editor can do this.
* `NmeRefused` - NME answered and said no. Carries `code`, which is a
  stable identifier (`invalid_slot`, `open_patch_failed`) and is what
  callers should branch on; `message` is prose and may be reworded.

**`ok: true` does not mean the patch is any good.** Measured: NME accepts a
326-byte HTTP 404 error page saved as `.pch`, reports success, and loads it
into the slot - the device then shows "WaveSequence02" and falls silent.
NME validates the path, not the contents, so `open_patch` refuses anything
our own Arbeitspaket-1 parser cannot read.

**That guard re-parses the file rather than reading `files.ok` from the
index**, deliberately, for two reasons - and at a measured cost of 0.03 ms
against the 79 ms the socket round trip takes, i.e. 0.04% of a preview:

* `hardware/` would otherwise depend on `index/`, and the client would need
  a database connection it has no other use for. The dependency runs the
  other way round: the index knows about parsing, the socket does not.
* The stored answer can be older than the parser. This project has fixed
  the parser more than once (version detection, tokenizer), and an index
  built before such a fix would carry `ok = 0` for a file that reads fine
  today. Re-reading is the answer that is true now.

The index value is still worth using - one layer up. The list already holds
`PatchRow.ok`, so the GUI greys out "Vorhören" for a file it knows is
unreadable, and this guard is the last line rather than the first.

**Back as a way to preview since Aufgabe 509** (W14, decisions of
2026-10-20 and 2026-10-21; Bericht 503, D, and 505, F). From Aufgabe 210
to 508 this client was constructed nowhere. Now "Animatek NME" is an
entry of the port dialog, and with it chosen a 3.0 patch goes to NME
through `open_patch`, on the NME port the user chose (1-8). What the
decisions add, all of it measured or read at NME `2e7dd06` (Bericht
503, B3 to B5; 505, B7):

* **The port is found, not asked for** (Aufgabe 539, decision E1 of
  2026-10-25; Weg A of Bericht 538, D1). Up to 538 the patch went only
  to the port chosen in the dialog, and only while NME was editing it
  (`NmePortUnknown`, 505 F1 (c)) - the click in NME the Auftraggeber
  had to make first. NME's `get_synth_status` still speaks of the
  edited port alone (538 B13), but its event log records every port's
  `connection` (538 M1.1): read from 0 at the connect, followed on at
  every click (`_follow_ports`). One synth connected: that port. Several:
  `NmeManySynths`, unless one was chosen in the dialog. None: the port
  NME edits, if a synth is there; otherwise `NmePortForgotten` when the
  log has lost its beginning (`truncated`, a ring of 512 - 538 B14),
  else `NmeNoSynth`. A chosen port without a synth is `NmePortOff`.
  `activate` then moves NME's focus there (538 V4).
* **Busy is read off the state**, for at most `BUSY_WAIT_SECONDS`, then
  `NmeBusy`. `open_patch_failed` carries NME's busy sentences and its
  file sentences under one code; only the busy ones count as busy.
* **The answer `ok` is not the arrival.** `open_patch` answers before
  the upload is through (503 B3c), so the call watches the state: green
  once the slot is no longer uploading and not LOCAL, red on
  `upload_failed`, on a lost synth, or on a LOCAL slot. It waits
  `WATCH_SECONDS` at most - the fifteen seconds the window waits.
* **2.10 never goes this way** (`NotForThisRoute`): NME reads 2.10 wrong
  by measure (b) (Bericht 481, 502).
* **`connect_midi` is never called** (503 F9): which synth NME talks to
  is NME's own business.
* **A name with an umlaut goes as a copy** (Aufgabe 539, E3; Bericht 538,
  B5): NME names a 3.0 patch after its file and sends the name as UTF-8,
  which the G1-Emu shows as `Gl??ckchen`. So a file whose name is not
  plain ASCII is sent as a copy named by `nme_patch_name`, in a fresh
  folder of the system's temp folder, and the copy goes once the patch
  is green or red (`_send_named`).

**S7 since Aufgabe 747** (answer of the Auftraggeber to HALT 747, F-1 to
F-6, 2026-11-26): **a patch with a G1-Mods module goes to NME only when
NME says the target port's synth runs the OS of G1-Mods.** NME refuses
such an upload to any other OS itself (`ConnectionManager::startUpload`,
read at `v0.27.0`), but answers `open_patch` with success, leaves the slot
not LOCAL and tells no caller - no event, no field (Bericht 589, B3, BF-1;
HALT-Meldung 747, (b) and (d)): the watch would show green for a patch the
G1 never got. So before the copy and before `open_patch`, one question
`get_synth_status`, and only for a patch with such a module (`mods_of`,
one is enough, as NME's `firstModuleRefused`): it goes on only when the
answer speaks of the target port, says `connected`, and `synthOsVersion`
is `catalog.MODS_FIRMWARE`. **NME speaks of the port it edits only**
(`getSynthStatus`: "Everything above and below is about the synth being
edited"): about another port its OS is unknown, and unknown is refused as
well (F-1 (a)) - `ModsNotOnSynth` with `os_version` None. A patch without
such a module asks nothing more than before.

**The OS for the display since Aufgabe 750** (answer of the Auftraggeber
to HALT 750, F-1 (b), F-2 (a), 2026-11-28): `synth_os` holds the port this
client uses and the OS NME last named for it, `synthOsVersion` of a state
answer about exactly that port while connected. Taken from the answers
that are asked anyway - at the connect and at every send -, with no
question and no timer of its own. NME names the OS of the port it edits
only and reports no click on another port (no event; read at `v0.27.0`),
and it keeps a port's OS from the handshake until the port leaves
"connected" (`ConnectionManager.h`: "known on connecting and forgotten on
disconnecting"). So an answer about another port leaves the pair as it
was (F-2 (a)); it goes when NME says the port is not connected - in a
state answer or in a `connection` event after the last mark -, when the
patch goes to another port, and at a new connect. **Never a version NME
did not name for that port**; that NME's own word may be older than the
synth (Bericht 748, B-3) is NME's limit, and its own refusal follows the
same word.
"""

from __future__ import annotations

import json
import socket
import sys
import tempfile
import threading
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol, runtime_checkable

from g1patchhamster.modules.catalog import MODS_FIRMWARE
from g1patchhamster.protection import WriteIntoProtectedFolder, guard_write
from g1patchhamster.slots import SLOT_NAMES

HOST = "127.0.0.1"
PORT = 51027

#: Auftrag Abschnitt 9: slot D is the preview slot. NME takes 0-3 and
#: rejects anything else with `invalid_slot` - it does not silently clamp
#: (measured - a clamp could have overwritten a loaded slot).
#:
#: The `A-D` those numbers stand for used to be defined right here, and
#: Aufgabe 132 moved it to `g1patchhamster.slots`: the letters are the
#: instrument's, not this socket's, and the MIDI side needs them too
#: without needing a TCP client. Imported, not copied.
DEFAULT_PREVIEW_SLOT = 3

#: NME's own dispatch has a watchdog, and a busy editor can sit on a call.
#: Long enough not to trip over normal work, short enough that a caller can
#: wait for it off the drawing thread without the wait feeling broken.
TIMEOUT_SECONDS = 10.0

#: NME's ports, as its MIDI Setup numbers them (`port must be 1-8`,
#: measured in Bericht 503, B3b).
NME_PORTS = range(1, 9)

#: How long a click waits for a busy NME before it gives up (Aufgabe 509,
#: B6; Bericht 505, E3): the longest upload measured over NME took 3.17 s,
#: NME's own fetch after connecting about 3.1 s, its watchdog is 4 s.
BUSY_WAIT_SECONDS = 4.0

#: How long a sent patch is watched from the click on. The fifteen
#: seconds after which the window shows red (`ui/preview_state.py`,
#: `GIVE_UP_AFTER_S`; a test keeps the two equal): NME cannot be ended
#: from outside, so the window frees its lock when this call has ended
#: (Aufgabe 509, B7).
WATCH_SECONDS = 15.0

#: How often the state is asked while waiting. An answer takes 0.1 to
#: 1.3 ms (Bericht 503, B2).
POLL_SECONDS = 0.1

#: The longest a status question may take. NME's watchdog answers
#: `ui_busy` after 4 s (`McpBridgeServer.cpp`), so a question without any
#: answer after this long means NME is not answering at all.
STATUS_TIMEOUT_SECONDS = 5.0

#: How long the port dialog waits for the bridge before it says "not
#: answering" - on the drawing thread, so short. A bridge that answers
#: does so in about a millisecond.
PROBE_SECONDS = 1.0

#: The two sentences with which `open_patch_failed` means "busy"
#: (`MainComponent.cpp`, `replacePatchInSlot`, at `2e7dd06`; Bericht 505,
#: B7 d). Every other `open_patch_failed` is about the file.
BUSY_SENTENCES = (
    "A patch transfer is already in progress",
    "A structural edit is still waiting for acknowledgement",
)

#: The most events one `get_events` answer carries: NME clamps `limit`
#: to 1-500 (`McpRequestHandler::getEvents`, `jlimit(1, 500, …)`, read
#: at `331741a` for Aufgabe 539). With `types` NME filters before it
#: counts, so a page of 500 `connection` events is a page of those only.
EVENTS_PAGE = 500

#: What NME's `connection` event says of a port with a synth
#: (`MainComponent::onConnectionStatusChanged`); `connecting` and
#: `disconnected` are the other two, and neither counts as one.
CONNECTED = "connected"

#: The umlauts a G1 name spells out (Aufgabe 539, E3): ä ö ü Ä Ö Ü ß,
#: by their code points - `tests/test_texts.py` keeps every literal with
#: an umlaut out of `hardware/`, which speaks English. Every other
#: character outside ASCII becomes `NAME_STAND_IN`.
SPELLED_OUT = {chr(0xE4): "ae", chr(0xF6): "oe", chr(0xFC): "ue", chr(0xC4): "Ae",
               chr(0xD6): "Oe", chr(0xDC): "Ue", chr(0xDF): "ss"}
NAME_STAND_IN = "_"

#: The start of the temp folder a renamed copy lives in (Aufgabe 539, P4).
COPY_PREFIX = "g1patchhamster-nme-"

#: What could not be written or removed for a renamed copy, for stderr:
#: the program keeps no log (Auftrag 176.4), as for `UNREACHABLE_LOG_LINE`.
COPY_LOG_LINE = "g1patchhamster: the renamed copy for NME: {what}: {error}"


class NmeError(Exception):
    """Anything that stopped a call from succeeding."""


class NmeUnreachable(NmeError):
    """Nothing is listening on the control socket."""


class PreviewNotConnected(NmeUnreachable):
    """An order found no connected preview server (Auftrag 129.9).

    Since Aufgabe 219 the orders start no server of their own - only the
    connect button does - so "not connected yet" is a state a click can
    race into, and it deserves its own sentence pointing at the button
    rather than the cable advice of `PREVIEW_UNREACHABLE`.

    A subclass and not a sixth sibling, deliberately: every existing
    `except NmeUnreachable` keeps catching it, and the message table in
    `ui/preview.py` only has to look for the sharper type first.
    """


class MidiSystemFull(NmeUnreachable):
    """The server could not start: the ALSA sequencer had no client left.

    Aufgabe 424, E3. Raised by `SysExClient` when the server's `ready:
    false` line says `"sequencer_full": true` (`ports.SequencerFull` on
    the other side). A subclass for the reason `PreviewNotConnected` is
    one: everything that catches `NmeUnreachable` still does, and the
    message table only has to look for this one first - its sentence is
    "restart", where every other unreachable G1 gets the cable advice,
    and that advice would ask for the very press that fails again.
    """


class MidiSupportMissing(NmeUnreachable):
    """The server could not start: `python-rtmidi` is not installed.

    Aufgabe 588 (F-1 of Bericht 581), after the pattern of
    `MidiSystemFull`. Raised by `SysExClient` when the server's `ready:
    false` line says `"rtmidi_missing": true` (`ports.RtMidiMissing` on
    the other side). A subclass of `NmeUnreachable` for the same reason:
    every existing catch still holds, and the message table asks for the
    package instead of the G1 - "is it switched on?" is wrong advice for
    a package that is missing. Only the MIDI way raises it; the NME way
    talks over a socket and needs no `python-rtmidi`.
    """


class MidiInterfaceMissing(NmeUnreachable):
    """The MIDI interface is not in the list of ports.

    Aufgabe 630 (628 F-2 (a)), after the pattern of `MidiSystemFull`. Raised by
    `SysExClient` when a line of the server says `"interface_missing": true`:
    gone between two orders (`ports.InterfaceMissing`), or not there at the
    connect (`ports.PortNotFound`). A subclass of `NmeUnreachable` for the same
    reason: every existing catch still holds, and the message table names the
    interface instead of advising a restart of a G1 that is running. Only the
    MIDI way raises it; the NME way has no interface of its own to miss.
    """


class NmeTimeout(NmeError):
    """Something is listening but did not answer in time."""


class NmeRefused(NmeError):
    """NME answered and declined. `code` is the stable part."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class PatchFileMissing(NmeError):
    """The file is not there at all.

    Kept apart from UnplayablePatch because the two mean different things
    to a user and call for different actions: a missing file usually means
    the archive is not mounted, a broken one means this particular patch is
    not worth trying again. A test that expected "not playable" for a
    missing file is what surfaced the distinction.
    """


class UnplayablePatch(NmeError):
    """The file exists but our own parser cannot read it, so it is not sent.

    Not an NME error at all - it is caught before the socket is touched.
    Named as one because callers handle it in the same place.
    """


class NmeSilent(NmeUnreachable):
    """Animatek NME's bridge does not answer (Aufgabe 509, B3).

    Not running, or running with "Enable MCP bridge" off - from out here
    the two are the same refused connection (Bericht 503, B4), so the
    window's sentence names both. A subclass of `NmeUnreachable` so that
    every older `except` still catches it, and `message_for` only has to
    look for it first. `after_sending`: the bridge went quiet while a sent
    patch was being watched - then a connection was lost; before, there
    was none to lose.
    """

    def __init__(self, message: str, *, after_sending: bool = False):
        super().__init__(message)
        self.after_sending = after_sending


class NmePortOff(NmeError):
    """No synth is connected at the port chosen in the dialog - as NME's
    events tell it, or its state while it edits that port. Nothing is
    sent (Aufgabe 509, B4): NME would answer `ok` and keep the patch to
    itself (Bericht 503, B3d). Since Aufgabe 539 also the port NME edits,
    when the state says it lost its synth just before sending."""

    def __init__(self, port: int):
        super().__init__(f"no synth is connected to port {port} in NME")
        self.port = port


class NmeNoSynth(NmeError):
    """No port of NME has a synth: none by its events, and not the port
    it edits (Aufgabe 539, D2 of Bericht 538). Nothing is sent."""

    def __init__(self):
        super().__init__("NME has no synth connected")


class NmeManySynths(NmeError):
    """Several ports of NME have a synth, and none was chosen in the
    dialog (Aufgabe 539). Which one gets the patch is the user's."""

    def __init__(self, ports):
        self.ports = tuple(ports)
        super().__init__(f"NME has synths on ports {self.ports}")


class NmePortForgotten(NmeError):
    """NME's event log no longer reaches back to the `connection` of the
    port with the synth (`truncated`, a ring of 512 - Bericht 538, B14),
    and the port NME edits has none (Aufgabe 539, D1 "Rückfall"). The
    dialog then lists ports 1-8 to choose from."""

    def __init__(self):
        super().__init__("NME's events no longer tell which port has a synth")


class NmeBusy(NmeError):
    """NME was still transferring after `BUSY_WAIT_SECONDS`, or turned the
    request away as busy - nothing was sent (Aufgabe 509, B6)."""


class NotForThisRoute(NmeError):
    """A 2.10 patch, refused before the socket (Aufgabe 509, B7): only 3.0
    goes through NME. The window refuses it first, at the row; this is
    the guarantee - the index can be older than the parser."""


class ModsNotOnSynth(NmeError):
    """A patch with G1-Mods modules, refused before `open_patch` (Aufgabe
    747, S7): NME did not say that the target port's synth runs the OS of
    G1-Mods. Nothing went to NME.

    `os_version` is what NME named for that port (`synthOsVersion`, "3.03"
    for Clavia's OS), or None when NME named none - it edits another port.
    `modules` are the names of the G1-Mods modules, each once, in the
    patch's order. Not an `NmeRefused`: NME refused nothing (Setzung S-2 of
    HALT 747)."""

    def __init__(self, port: int, os_version: str | None, modules: tuple[str, ...]):
        said = f"OS {os_version}" if os_version else "no OS named"
        super().__init__(f"port {port}, {said}: G1-Mods modules {', '.join(modules)}")
        self.port = port
        self.os_version = os_version
        self.modules = tuple(modules)


class UploadFailed(NmeRefused):
    """NME sent the patch and it did not arrive (Aufgabe 509, B5).

    `failure` says how, in the words the window's light knows from the
    MIDI path (`sysex_client.UploadStopped`): `rejected`, `no_ack`, or
    `connection_lost` when the synth went away from NME during the
    upload; None when the slot simply stayed LOCAL with no reason given.
    """

    def __init__(self, failure: str | None, message: str):
        super().__init__("upload_failed", message)
        self.failure = failure


@dataclass(frozen=True)
class BridgeInfo:
    """What a connect to NME found (Aufgabe 509): the bridge answers.

    **Since Aufgabe 750** `firmware` is the OS NME names for the port this
    client uses (`synthOsVersion`, "3.03" or "3.09"), when NME edits that
    port and a synth is connected there; otherwise None - never a number
    NME did not name for that port. It is what NME heard at the synth's
    handshake and may be older than the synth (Bericht 748, B-3). Later
    sends renew it through `NmeClient.synth_os`, which the window reads.
    Up to Aufgabe 749 it was always None ("never a number NME may be wrong
    about"), and the display showed NME's name and port alone.
    """

    firmware: str | None = None


@dataclass(frozen=True)
class SynthPorts:
    """What NME says about its ports (Aufgabe 539): the last `connection`
    state of every port its events still hold, whether they lost their
    beginning (`gaps`), and - when asked - the port NME edits, if a synth
    is connected there (`active`, else 0)."""

    states: tuple[tuple[int, str], ...] = ()
    gaps: bool = False
    active: int = 0

    @property
    def connected(self) -> tuple[int, ...]:
        """The ports with a synth, by the events, in order."""
        return tuple(sorted(port for port, state in self.states if state == CONNECTED))

    def state_of(self, port: int) -> str | None:
        """The port's last state by the events, or None if they hold none."""
        return dict(self.states).get(port)

    @property
    def forgotten(self) -> bool:
        """The case of `NmePortForgotten`: no port known with a synth, the
        edited one without, and the events cut short."""
        return not self.connected and not self.active and self.gaps


def nme_patch_name(stem: str) -> str:
    """The name a file goes to NME under (Aufgabe 539, E3; Bericht 538, B5).

    >>> nme_patch_name("Glöckchen Prüfung ä")
    'Gloeckchen Pruefung ae'
    >>> nme_patch_name("ÄÖÜ Straße")
    'AeOeUe Strasse'
    >>> nme_patch_name("Café №5")
    'Caf_ _5'
    >>> nme_patch_name("GXGlocks_original")
    'GXGlocks_original'

    **NFC first**: a file name written by macOS keeps an `ä` as `a` and a
    combining mark, which would otherwise come out as `a_` (a setting of
    Aufgabe 539). Then the umlauts and `ß` spelled out, and every other
    character outside ASCII becomes `_`. ASCII stays as it is.
    """
    text = unicodedata.normalize("NFC", stem)
    return "".join(SPELLED_OUT.get(char, char if char.isascii() else NAME_STAND_IN)
                   for char in text)


@runtime_checkable
class PreviewTarget(Protocol):
    """What the rest of the application is allowed to know about hardware.

    Runtime-checkable so a test can assert that the real client and the
    fake have not drifted apart - a test double that quietly stops matching
    its interface is worse than no double at all.
    """

    def open_patch(self, path: Path, slot: int = DEFAULT_PREVIEW_SLOT) -> str:
        """Load a patch for previewing. Returns the patch name NME reports."""

    def loaded_slots(self) -> dict[int, str | None]:
        """slot index -> patch name, for every slot the answer decided.

        A slot measured *empty* is in the dict with `None` (E4 of
        Aufgabe 250); a slot the answer says nothing about is absent;
        `{}` is "nothing was found out". `SysExClient` fills all three;
        `NmeClient` and `FakeNme` only ever put names in, because NME's
        `loadedSlots` reply names the taken slots and says nothing about
        the rest - for them absence keeps its older reading, "free",
        which `ui/preview.slot_caption` still draws.
        """

    def is_available(self) -> bool:
        """True if a call would reach NME right now."""


class NmeClient:
    """`PreviewTarget` over Animatek NME's bridge.

    `port_provider` gives the NME port chosen in the dialog (1-8), or 0
    for none - then the port is found (Aufgabe 539) -, read at every
    `open_patch` from its own `Settings` on the worker thread, as the
    MIDI client reads its port (`cli/gui.py`). `family_of` gives a file's
    format family; both injectable for the reason `parse_check` is.
    `clock` and `sleep` let a test watch a transfer without waiting.
    `mods_of` gives the names of a file's G1-Mods modules (Aufgabe 747,
    S7), injectable for the same reason.

    **What the events said is kept here** (`_ports`, `_port_mark`):
    written on the preview worker only, whose pool has one thread, so the
    connect and the clicks never meet. `synth_port` is the port the last
    connect or send went to, for the display (Aufgabe 539, F3); the
    window reads it on its own thread, one int. `synth_os` (Aufgabe 750)
    is the port and the OS NME last named for it, one tuple written at
    once, so that the window never pairs one answer's port with another's
    version.

    **Reads no slot names** (`reads_slot_names`): Auftrag 129.1 keeps NME
    out of the slot names - its `loaded_slots` are the editor's, and they
    can be stale - and Aufgabe 509 left that as it was (X1). The window
    asks for none on this way.
    """

    reads_slot_names = False

    def __init__(self, host: str = HOST, port: int = PORT,
                 timeout: float = TIMEOUT_SECONDS, parse_check=None, *,
                 port_provider: Callable[[], int] | None = None,
                 family_of=None, clock=time.monotonic, sleep=time.sleep,
                 mods_of=None):
        self._host = host
        self._port = port
        self._timeout = timeout
        # Injected so this module does not have to import the parser, and
        # so tests can drive the "unplayable" branch without a real file.
        self._parse_check = parse_check or _default_parse_check
        self._family_of = family_of or _default_family
        self._mods_of = mods_of or _default_mods
        self._port_provider = port_provider
        self._clock = clock
        self._sleep = sleep
        #: Called when the bridge stops answering during an order - the
        #: window's mirror turns the button red, as for a lost server on
        #: the MIDI path (`ui/preview.py` wires it). None until wired.
        self.on_gone: Callable[[], None] | None = None
        #: NME's ports by its events, and how far they have been read;
        #: None until the first read (Aufgabe 539).
        self._ports = SynthPorts()
        self._port_mark: int | None = None
        #: The port the last connect or send went to, or None.
        self.synth_port: int | None = None
        #: (port, OS) as NME last named it for that port, or None
        #: (Aufgabe 750; `_note_os`, `_forget_os`).
        self.synth_os: tuple[int, str] | None = None
        #: Temp folders of copies whose send ran out of time: NME may
        #: still read them (Aufgabe 539, answer to F5). Removed at the
        #: next send or by `drop_copies` at the program's end - both
        #: threads, hence the lock.
        self._leftovers: list[Path] = []
        self._copies_lock = threading.Lock()

    # --- the interface ------------------------------------------------

    def open_patch(self, path: Path, slot: int = DEFAULT_PREVIEW_SLOT) -> str:
        """Send one patch through NME and **return once it arrived**.

        The guards before the socket first, as always; then the 2.10
        refusal, the port (`_find_port`, Aufgabe 539), for a patch with
        G1-Mods modules the OS of the target port (`_check_mods_os`,
        Aufgabe 747, S7), and the busy check (Aufgabe 509, B4, B6, B7);
        then `open_patch` with `port` and `activate`, and the watch
        (`_watch`, B5). Raises one of the module's errors on every other
        ending; `NmeTimeout` when nothing was decided within
        `WATCH_SECONDS`.
        """
        if slot not in range(len(SLOT_NAMES)):
            raise NmeRefused("invalid_slot", f"slot must be 0-{len(SLOT_NAMES) - 1} (A-D)")
        if not Path(path).is_file():
            raise PatchFileMissing(str(path))
        if not self._parse_check(path):
            raise UnplayablePatch(str(path))
        if self._family_of(path) == "2.10":
            raise NotForThisRoute(str(path))
        mods = self._mods_of(path)
        fixed = self._chosen_port()
        # Copies a send left behind when it ran out of time: by now a
        # request of NME's own has had its chance to read them (F5).
        self.drop_copies()
        try:
            port = self._find_port(fixed, self._clock() + BUSY_WAIT_SECONDS)
            if mods:
                self._check_mods_os(port, mods, self._clock() + BUSY_WAIT_SECONDS)
            return self._send_named(Path(path), slot, port)
        except NmeSilent:
            if self.on_gone is not None:
                self.on_gone()
            raise

    def loaded_slots(self) -> dict[int, str]:
        result = self._call("list_patches")
        return {
            entry["slot"]: entry.get("patchName", "")
            for entry in result.get("loadedSlots", [])
            if "slot" in entry
        }

    def is_available(self, timeout: float | None = None) -> bool:
        try:
            self._call("list_patches", timeout=timeout)
        except NmeError:
            return False
        return True

    # --- the connect life (Aufgabe 509) ---------------------------------

    def connect_server(self) -> BridgeInfo:
        """The connect button's question on this way: **does the bridge
        answer?** Nothing is started and nothing is sent; whether a synth
        is connected is asked at every click (B4), because the user can
        change it in NME at any time.

        **And what NME's events say about its ports, from the first one**
        (Aufgabe 539, P1): the clicks after it only read on from where
        this left off. A connect without a synth stays green - it is the
        bridge's answer, as since 509; the click says what is missing.

        **And the OS of the port found, when NME names it** (Aufgabe 750):
        from the same state answer, only when it speaks of that port
        (`BridgeInfo.firmware`, `synth_os`). A connect begins afresh."""
        try:
            status = self._call("get_synth_status", timeout=STATUS_TIMEOUT_SECONDS)
            states, mark, gaps = self._read_ports(0, timeout=STATUS_TIMEOUT_SECONDS)
        except NmeTimeout as error:
            raise NmeSilent(str(error)) from error
        except NmeRefused as error:
            if error.code == "ui_busy":
                raise NmeBusy("NME did not take the question in time") from error
            raise
        self._ports = SynthPorts(tuple(sorted(states.items())), gaps)
        self._port_mark = mark
        fixed = self._chosen_port()
        connected = self._ports.connected
        self.synth_port = fixed or (connected[0] if len(connected) == 1 else None)
        self.synth_os = None
        if self.synth_port:
            self._note_os(self.synth_port, status)
        return BridgeInfo(firmware=self.synth_os[1] if self.synth_os else None)

    def synth_ports(self, timeout: float | None = None) -> SynthPorts | None:
        """NME's ports for the port dialog, or None when the bridge does
        not answer (Aufgabe 539, P3). **Asked afresh and kept nowhere**:
        it runs on the drawing thread, beside a worker that may be using
        this client, and touches none of its state. One status question
        and the events from 0, `PROBE_SECONDS` each at most."""
        try:
            status = self._call("get_synth_status", timeout=timeout)
            states, _mark, gaps = self._read_ports(0, timeout=timeout)
        except NmeError:
            return None
        return SynthPorts(tuple(sorted(states.items())), gaps, _connected_active(status))

    def close(self) -> None:
        """Nothing is held between calls - one connection per call. The
        copies a timed-out send left stay (F5): NME may still read them;
        `drop_copies` removes them at the program's end. The OS known for
        the display goes with the connection (Aufgabe 750, F-2 (a))."""
        self.synth_os = None

    def drop_copies(self) -> None:
        """Remove the copies left by sends that ran out of time (Aufgabe
        539, F5): at the next send, and at the program's end."""
        with self._copies_lock:
            folders, self._leftovers = self._leftovers, []
        for folder in folders:
            _remove_copy(folder)

    # --- the way of one patch --------------------------------------------

    def _chosen_port(self) -> int:
        """The port chosen in the dialog, or 0 for none (Aufgabe 539)."""
        port = self._port_provider() if self._port_provider is not None else 0
        return port if port in NME_PORTS else 0

    def _find_port(self, fixed: int, busy_until: float) -> int:
        """The port this patch goes to (Aufgabe 539, P1; Bericht 538, D1).

        The events read on from the last mark first. A port chosen in the
        dialog is taken as it is - refused only when the events say it
        has no synth; when they know nothing of it the watch will tell.
        Otherwise the one port with a synth, or `NmeManySynths`; with
        none, the port NME edits if a synth is there (the fall-back of
        D1), else `NmePortForgotten` or `NmeNoSynth`.

        The OS known for another port than the one found goes (Aufgabe
        750): it is never carried over; the fall-back's state answer gives
        the OS of the port it picks.
        """
        self.synth_port = None
        ports = self._follow_ports(busy_until)
        if fixed:
            state = ports.state_of(fixed)
            if state is not None and state != CONNECTED:
                raise NmePortOff(fixed)
            self.synth_port = fixed
            self._keep_os_of(fixed)
            return fixed
        connected = ports.connected
        if len(connected) > 1:
            raise NmeManySynths(connected)
        if not connected:
            status = self._ask("get_synth_status", None, busy_until)
            active = _connected_active(status)
            if not active:
                raise NmePortForgotten() if ports.gaps else NmeNoSynth()
            connected = (active,)
            self._note_os(active, status)
        self.synth_port = connected[0]
        self._keep_os_of(connected[0])
        return connected[0]

    def _note_os(self, port: int, status: dict) -> None:
        """What a state answer says about the OS at `port` (Aufgabe 750).

        Only an answer about `port` counts: connected with a version, the
        pair; not connected, or connected without a version, none - nothing
        NME did not name. **An answer about another port changes nothing**
        (F-2 (a)): NME keeps each port's OS until the port leaves
        "connected", and a click in NME on another port says nothing about
        this one."""
        if int(status.get("port") or 0) != port:
            return
        version = status.get("synthOsVersion") if status.get("connection") == CONNECTED else None
        self.synth_os = (port, str(version)) if version else None

    def _forget_os(self, port: int) -> None:
        """NME said `port` is not connected, or a `connection` event named
        it after the last mark (a new handshake): its OS goes (Aufgabe 750)."""
        seen = self.synth_os
        if seen is not None and seen[0] == port:
            self.synth_os = None

    def _keep_os_of(self, port: int) -> None:
        """The patch goes to `port`: an OS known for any other port goes
        (Aufgabe 750)."""
        seen = self.synth_os
        if seen is not None and seen[0] != port:
            self.synth_os = None

    def _check_mods_os(self, port: int, mods: tuple[str, ...], busy_until: float) -> None:
        """S7 (Aufgabe 747): a patch with G1-Mods modules goes on only when
        NME says that the synth at `port` runs the OS of G1-Mods.

        One question; `ui_busy` waited out as for every question before
        sending. **About another port the answer says nothing** - NME
        speaks of the port it edits - so the OS is unknown, and unknown is
        refused (F-1 (a)). The target port edited but not connected is
        `NmePortOff`, as `_ready_status` would say it."""
        status = self._ask("get_synth_status", None, busy_until)
        # The same answer for the display (Aufgabe 750); the refusal below
        # reads the answer itself, not the pair.
        self._note_os(port, status)
        if int(status.get("port") or 0) != port:
            raise ModsNotOnSynth(port, None, mods)
        if status.get("connection") != CONNECTED:
            raise NmePortOff(port)
        version = status.get("synthOsVersion")
        if version != MODS_FIRMWARE:
            raise ModsNotOnSynth(port, str(version) if version else None, mods)

    def _follow_ports(self, busy_until: float) -> SynthPorts:
        """The events since the last read, folded into what was known.

        From 0 when nothing was read yet. **A cut-short read** (`truncated`
        after the mark) keeps what was known of the ports it holds nothing
        for, and marks the knowledge as having gaps (a setting of Aufgabe
        539: their changes may be among what fell out)."""
        first = self._port_mark is None
        while True:
            try:
                states, mark, gaps = self._read_ports(self._port_mark or 0)
                break
            except NmeTimeout as error:
                raise NmeSilent(str(error)) from error
            except NmeRefused as error:
                if error.code != "ui_busy":
                    raise
                if self._clock() >= busy_until:
                    raise NmeBusy(error.message) from error
                self._sleep(POLL_SECONDS)
        known = {} if first else dict(self._ports.states)
        known.update(states)
        if not first:
            # A port named by a `connection` event after the mark left
            # "connected" at least once since, or is connecting anew: NME
            # forgot its OS then, and so does the display (Aufgabe 750).
            for port in states:
                self._forget_os(port)
        self._ports = SynthPorts(tuple(sorted(known.items())),
                                 gaps or (not first and self._ports.gaps))
        self._port_mark = mark
        return self._ports

    def _read_ports(self, after: int, *, timeout: float | None = None
                    ) -> tuple[dict[int, str], int, bool]:
        """NME's `connection` events after `after`, page by page until
        `hasMore` is false: the last state of each port they name, the
        mark to read on from, and whether events after `after` fell out
        of NME's ring (`truncated`). `data.synth` counts from 0, ports
        from 1 (Bericht 538, M1.1)."""
        states: dict[int, str] = {}
        gaps = False
        mark = after
        while True:
            page = self._call("get_events", {
                "after": mark, "types": ["connection"], "limit": EVENTS_PAGE,
            }, timeout=timeout)
            gaps = gaps or bool(page.get("truncated"))
            for event in page.get("events", []):
                data = event.get("data") or {}
                try:
                    port = int(data.get("synth")) + 1
                except (TypeError, ValueError):
                    continue
                if port in NME_PORTS:
                    states[port] = str(data.get("state", ""))
            latest = int(page.get("latestSeq", mark) or mark)
            if not page.get("hasMore") or latest <= mark:
                return states, max(mark, latest), gaps
            mark = latest

    def _ask(self, method: str, params: dict | None, busy_until: float) -> dict:
        """One question before sending: NME's watchdog answer `ui_busy`
        is waited out until `busy_until`, then `NmeBusy`; no answer at
        all is a silent bridge."""
        while True:
            try:
                return self._call(method, params, timeout=STATUS_TIMEOUT_SECONDS)
            except NmeTimeout as error:
                raise NmeSilent(str(error)) from error
            except NmeRefused as error:
                if error.code != "ui_busy":
                    raise
                if self._clock() >= busy_until:
                    raise NmeBusy(error.message) from error
                self._sleep(POLL_SECONDS)

    def _send_named(self, path: Path, slot: int, port: int) -> str:
        """`_send`, with a copy under `nme_patch_name` when the file's name
        is not plain ASCII (Aufgabe 539, E3; P4).

        **The copy goes once the patch is green or red**; NME has read it
        long before, inside its `open_patch` (`loadPatchFileIntoSlot`).
        **After a timeout it stays** (the Auftraggeber's answer to F5):
        a request that timed out may still run in NME (Bericht 503, B4),
        so it is removed at the next send or at the program's end."""
        sent, folder = _renamed_copy(path)
        if folder is None:
            return self._send(sent, slot, port)
        try:
            name = self._send(sent, slot, port)
        except NmeTimeout:
            with self._copies_lock:
                self._leftovers.append(folder)
            raise
        except BaseException:
            _remove_copy(folder)
            raise
        _remove_copy(folder)
        return name

    def _send(self, path: Path, slot: int, port: int) -> str:
        started = self._clock()
        busy_until = started + BUSY_WAIT_SECONDS
        deadline = started + WATCH_SECONDS
        # The slot as NME counts it in every answer: one row of four per
        # port (`(port - 1) * 4 + slot`, Bericht 503, B3b).
        target = (port - 1) * len(SLOT_NAMES) + slot
        while True:
            status = self._ready_status(port, busy_until)
            after = self._event_mark(status)
            try:
                result = self._call("open_patch", {
                    # Absolute, as a plain JSON string: the archive path
                    # contains a space and needs no escaping of its own
                    # (measured).
                    "path": str(path.resolve()),
                    "slot": slot,
                    "port": port,
                    # Not what sends the patch: NME uploads with `false`
                    # as well (Bericht 503, W-4, measured). `activate`
                    # makes the slot - and with it the port - the one NME
                    # edits (505, B7 b), and only about that one does
                    # `get_synth_status` speak, which the watch needs.
                    "activate": True,
                })
            except NmeTimeout:
                # The request may still run later (Bericht 503, B4): watch
                # on, but believe an arrival only after an upload was seen.
                return self._watch(port, target, after, deadline, path.stem,
                                   answered=False)
            except NmeRefused as error:
                if not _is_busy(error):
                    raise
                if self._clock() >= busy_until:
                    raise NmeBusy(error.message) from error
                self._sleep(POLL_SECONDS)
                continue
            break
        if int(result.get("slot", target)) != target:
            raise NmeRefused("wrong_slot",
                             f"NME loaded slot {result.get('slot')}, not {target}")
        return self._watch(port, target, after, deadline,
                           result.get("patchName", ""), answered=True)

    def _ready_status(self, port: int, busy_until: float) -> dict:
        """The state before sending - or the reason why not, as an error.
        Waits while busy.

        **Only about the port NME edits does the state speak** (Bericht
        538, B13). Up to Aufgabe 538 another port was refused here
        (`NmePortUnknown`); since 539 it is sent to all the same, with
        `activate` (E1): whether it has a synth the events said
        (`_find_port`), and whether it is busy NME says itself - its
        `open_patch` checks the target slot's synth, not the edited one
        (`replacePatchInSlot`, `synthHub.isUploadingPatch(slot)`, read at
        `331741a`), and `_send` waits that answer out. On the edited
        port the state is the fresher word and is asked as before."""
        while True:
            status = self._ask("get_synth_status", None, busy_until)
            self._note_os(port, status)   # Aufgabe 750, for the display
            if int(status.get("port") or 0) != port:
                return status
            if status.get("connection") != CONNECTED:
                raise NmePortOff(port)
            transfer = status.get("transfer") or {}
            if not (transfer.get("uploading") or transfer.get("fetching")
                    or transfer.get("editQueueIdle") is False):
                return status
            if self._clock() >= busy_until:
                raise NmeBusy(f"NME is still transferring on port {port}")
            self._sleep(POLL_SECONDS)

    def _event_mark(self, status: dict) -> int:
        """Where NME's event log stands before sending: only what comes
        after it belongs to this patch."""
        mark = status.get("latestEventSeq")
        if mark is None:
            mark = self._call("get_events", {"after": 0, "limit": 1}).get("latestSeq", 0)
        return int(mark or 0)

    def _watch(self, port: int, target: int, after: int, deadline: float,
               name: str, *, answered: bool) -> str:
        """Until the patch has arrived, or it is known that it has not.

        **Green when the slot is no longer uploading and not LOCAL**
        (Aufgabe 509, B5). NME sets both inside `open_patch` already
        (`replacePatchInSlot`: `uploadPatch`, then `setSlotLocal`), so an
        answered call is followed by "uploading" until the last ACK.
        **Red** on `upload_failed` for the slot, on a synth lost from the
        port, on a LOCAL slot once the upload is over.

        **The state first, the events after it, in each round.** NME
        marks a failed upload in two steps - `uploading` false at once,
        LOCAL and `upload_failed` in a message posted behind it
        (`ConnectionManager::notifyUploadFailed`, `callAsync`). A state
        read between the two looks like an arrival; the events, asked
        only after that answer, are queued behind the posted message and
        carry the failure (*Folgerung* from NME's message loop: every
        bridge request runs on it, in order).

        A call that timed out (`answered` false) may have run or not; an
        arrival is believed only after an upload was seen.
        """
        saw_upload = answered
        while self._clock() < deadline:
            left = max(0.05, deadline - self._clock())
            try:
                status = self._call("get_synth_status",
                                    timeout=min(STATUS_TIMEOUT_SECONDS, left))
                events = self._call("get_events", {
                    "after": after, "types": ["upload_failed", "connection"],
                    "limit": 100,
                }, timeout=min(STATUS_TIMEOUT_SECONDS, left))
            except NmeSilent as error:
                raise NmeSilent(str(error), after_sending=True) from error
            except NmeTimeout:
                continue
            except NmeRefused as error:
                if error.code != "ui_busy":
                    raise
                self._sleep(POLL_SECONDS)
                continue
            after = int(events.get("latestSeq", after) or after)
            for event in events.get("events", []):
                data = event.get("data") or {}
                if event.get("type") == "upload_failed" and event.get("slot") == target:
                    reason = str(data.get("reason", ""))
                    raise UploadFailed(_failure_of(reason), reason)
                if (event.get("type") == "connection"
                        and data.get("synth") == port - 1
                        and data.get("state") != "connected"):
                    self._forget_os(port)   # Aufgabe 750
                    raise UploadFailed("connection_lost",
                                       f"port {port}: {data.get('message', '')}")
            # After `activate` the state speaks of this port: its OS for
            # the display, renewed at every send (Aufgabe 750, F-1 (b)).
            self._note_os(port, status)
            if int(status.get("port") or 0) == port:
                if status.get("connection") != "connected":
                    raise UploadFailed("connection_lost",
                                       f"port {port}: {status.get('message', '')}")
                if (status.get("transfer") or {}).get("uploading"):
                    saw_upload = True
                else:
                    entry = next((s for s in status.get("slots", [])
                                  if s.get("slot") == target), None)
                    if entry is not None and entry.get("local"):
                        if saw_upload:
                            raise UploadFailed(None, f"slot {target} is LOCAL")
                    elif entry is not None and saw_upload:
                        return name
            # Another port being edited in NME (the user clicked there):
            # the state says nothing about this one; the events still do.
            self._sleep(POLL_SECONDS)
        raise NmeTimeout(f"no outcome within {WATCH_SECONDS:g} s")

    # --- transport ----------------------------------------------------

    def _call(self, method: str, params: dict | None = None, *,
              timeout: float | None = None) -> dict:
        timeout = self._timeout if timeout is None else timeout
        request = json.dumps(
            {"id": 1, "method": method, "params": params or {}}, ensure_ascii=False
        )
        try:
            with socket.create_connection((self._host, self._port), timeout=timeout) as sock:
                sock.settimeout(timeout)
                sock.sendall((request + "\n").encode("utf-8"))
                line = sock.makefile("r", encoding="utf-8").readline()
        except socket.timeout as exc:
            raise NmeTimeout(f"{self._host}:{self._port} is not answering") from exc
        except OSError as exc:
            # ConnectionRefusedError is the common one, but a missing route
            # or a blocked port land here too and mean the same thing to a
            # caller: nobody is there. Since Aufgabe 509 said as
            # `NmeSilent`, the subclass the window has a sentence for.
            raise NmeSilent(f"{self._host}:{self._port} cannot be reached") from exc

        if not line.strip():
            raise NmeSilent("connection closed without a response")
        try:
            answer = json.loads(line)
        except ValueError as exc:
            raise NmeRefused("invalid_response", line.strip()[:200]) from exc

        if not answer.get("ok"):
            error = answer.get("error") or {}
            raise NmeRefused(
                error.get("code", "unknown_error"),
                error.get("message", ""),
            )
        return answer.get("result") or {}


def _is_busy(error: NmeRefused) -> bool:
    """`ui_busy` - NME did not begin the request within its 4 s, so it
    certainly did not run (Bericht 505, B7 d) - or one of NME's two busy
    sentences under `open_patch_failed`."""
    if error.code == "ui_busy":
        return True
    return (error.code == "open_patch_failed"
            and error.message.startswith(BUSY_SENTENCES))


def _failure_of(reason: str) -> str:
    """NME's reason for `upload_failed`, in the light's words: "Upload
    timeout at packet N" is a packet the synth did not acknowledge,
    "Upload rejected by synth (code …)" one it refused
    (`ConnectionManager.cpp` at `2e7dd06`)."""
    return "no_ack" if "timeout" in reason.lower() else "rejected"


def _connected_active(status: dict) -> int:
    """The port NME edits, if a synth is connected there, else 0."""
    port = int(status.get("port") or 0)
    return port if port in NME_PORTS and status.get("connection") == CONNECTED else 0


def _renamed_copy(path: Path) -> tuple[Path, Path | None]:
    """The file to send and the temp folder of its copy (Aufgabe 539, P4).

    A name that `nme_patch_name` leaves as it is goes as it is: `(path,
    None)`. Otherwise a fresh folder in the system's temp folder, and in
    it the original's bytes under the new name with `.pch`, every step
    through `guard_write` - the read folders and the archive are guarded
    there. **When the copy cannot be made**, the original goes, and the
    reason goes to stderr: the name then arrives as it did up to 538.
    """
    name = nme_patch_name(path.stem)
    if name == path.stem:
        return path, None
    folder = None
    try:
        base = guard_write(Path(tempfile.gettempdir()))
        folder = Path(tempfile.mkdtemp(prefix=COPY_PREFIX, dir=base))
        copy = guard_write(folder / (name + ".pch"))
        copy.write_bytes(path.read_bytes())
    except (OSError, WriteIntoProtectedFolder) as error:
        print(COPY_LOG_LINE.format(what=f"not made for {path.name}", error=error),
              file=sys.stderr, flush=True)
        if folder is not None:
            _remove_copy(folder)
        return path, None
    return copy, folder


def _remove_copy(folder: Path) -> None:
    """The temp folder of a copy, with what is in it. A failure goes to
    stderr and nowhere else - the patch has arrived or not by now."""
    try:
        for entry in folder.iterdir():
            guard_write(entry).unlink(missing_ok=True)
        guard_write(folder).rmdir()
    except (OSError, WriteIntoProtectedFolder) as error:
        print(COPY_LOG_LINE.format(what=f"not removed: {folder}", error=error),
              file=sys.stderr, flush=True)


def _default_parse_check(path: Path) -> bool:
    """Would our own Arbeitspaket-1 parser accept this file?

    Imported lazily: the transport above must stay usable in a context that
    has no parser, and this keeps hardware/ from depending on parser/ at
    import time.
    """
    from g1patchhamster.parser.scan import parse_patch_file

    return parse_patch_file(Path(path)).ok


def _default_family(path: Path) -> str | None:
    """The format family our own parser reads ("3.0", "2.10" or None).

    A second parse beside `_default_parse_check`, on purpose: the two are
    injected apart, and a parse costs 0.03 ms against a watch of hundreds
    (see the module docstring for the first one's price).
    """
    from g1patchhamster.parser.scan import parse_patch_file

    return parse_patch_file(Path(path)).format_family


def _default_mods(path: Path) -> tuple[str, ...]:
    """The names of the file's G1-Mods modules, each once, in the order
    of the patch (Aufgabe 747, S7); empty for none, for a file that does
    not read, and for every 2.10 file - the layer is read for 3.0 only
    (Auftrag 240.5). A third parse, for the reason given at
    `_default_family`; imported lazily like the two above."""
    from g1patchhamster.modules.extract import extract_modules
    from g1patchhamster.parser.scan import parse_patch_file

    names: list[str] = []
    for module in extract_modules(parse_patch_file(Path(path))).modules:
        if module.mods is not None and module.mods.name not in names:
            names.append(module.mods.name)
    return tuple(names)
