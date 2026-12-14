"""Previewing a patch on the G1, without freezing the window.

The socket call is fast when it works - 79 ms measured at the device - and
slow exactly when something is wrong: an unreachable NME runs into a ten
second timeout. Doing that on the drawing thread would freeze the window
for ten seconds and then say "NME is not running", which is the worst
possible way to deliver that particular message.

So the call runs on a worker thread and the answer comes back as a signal.
`PreviewController` owns that arrangement and is the only place in the ui
package that knows a `PreviewTarget` exists.

**Only one patch is ever sent, and a click while one is on its way sends
nothing** (Aufgabe 508; Auftraggeber 2026-10-20). Up to Aufgabe 507 this
docstring said "the controller keeps no queue … a second request
replaces the pending result" - and it was wrong: the pool below has one
thread, `QThreadPool.start` queues, and three quick clicks sent three
patches, one after the other (Bericht 505, B2, measured). Only the
*answers* of the earlier ones were dropped. Now the lock of
`ui/preview_state.py` turns the second click away before anything is
queued, and the light at the headphones says what the one request is
doing: yellow, green, red.

A stale answer is still dropped by generation number rather than by
cancelling the thread, because a call that has reached the server cannot
be taken back. **What can be ended is the server itself**: a request
without an outcome after fifteen seconds is given up, the server is ended
(`SysExClient.abort_order`), and the window connects again by itself
before the lock is freed (decisions of 2026-10-21).

**Two ways since Aufgabe 509** (W14): the own MIDI path (`SysExClient`)
and Animatek NME's bridge (`NmeClient`), chosen in the port dialog. They
exclude each other (B7): the controller holds one target at a time, and
`set_target` swaps it after the window has ended the old one's server.
The lock and the light are the same for both; on the NME way nothing can
be ended from outside, so after fifteen seconds the lock waits for the
request's own end (`_give_up`, as built in 508).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot

from g1patchhamster.hardware.nme import (
    DEFAULT_PREVIEW_SLOT,
    MidiInterfaceMissing,
    MidiSupportMissing,
    MidiSystemFull,
    ModsNotOnSynth,
    NmeBusy,
    NmeError,
    NmeManySynths,
    NmeNoSynth,
    NmePortForgotten,
    NmePortOff,
    NmeRefused,
    NmeSilent,
    NmeTimeout,
    NmeUnreachable,
    NotForThisRoute,
    PatchFileMissing,
    PreviewNotConnected,
    PreviewTarget,
    UnplayablePatch,
)
from g1patchhamster.midi.ports import uses_supriya
from g1patchhamster.sysex.slotnamen import NAME_LIMIT
from g1patchhamster.ui import preview_state, texts
from g1patchhamster.ui.preview_state import PreviewLights, reason_text

#: What goes behind a name that arrived at exactly `NAME_LIMIT`
#: characters (E5, Auftraggeber 2026-09-14). The G1 answers the name cut
#: to 16 - `GXGlocks_origina` for a file called `GXGlocks_original.pch`
#: (130.5, measured) - and at exactly 16 nobody can tell a name that is
#: that long from one that was cut. The mark says precisely that, and
#: **the condition is the length of the received name**, never a guess
#: about the real one: `EnhancDX` is eight characters and stays bare.
NAME_CUT_MARK = "…"


def slot_caption(index: int, slot_name: str, slots) -> str:
    """What line 1 of the G1 display reads for a slot, given the whole
    answer - since Aufgabe 528, where up to 527 it was the entry of the
    slot box (`A · EnhancDX`; the display has no middle dot, F-1 (a)).

    Four readings, and the answer decides which by *how* the slot
    appears in it - which is why this takes the dict and not one value:
    "absent from an answer that decided other slots" and "absent from an
    answer that decided nothing" are different findings.

    >>> slot_caption(0, "A", {0: "EnhancDX"})
    'A EnhancDX'
    >>> slot_caption(1, "B", {0: "EnhancDX", 1: None})
    'B leer'
    >>> slot_caption(1, "B", {0: "EnhancDX"})
    'B frei'
    >>> slot_caption(1, "B", {})
    'B unbekannt'

    * **a name** - the slot holds that patch. At exactly `NAME_LIMIT`
      characters `NAME_CUT_MARK` follows it (E5).
    * **`None`** - the slot was measured empty: it acknowledged with the
      empty signature and named nothing (`sysex_client._names_from`,
      where the assumption in that reading is written down). `leer`.
    * **absent from a non-empty answer** - the older, weaker reading
      that only `NmeClient` still produces: NME's `loadedSlots` names
      the taken slots and says nothing about the rest, so absence there
      means "not taken". `frei`. `SysExClient` never lands here since
      Aufgabe 250 - it decides every slot or none.
    * **absent from `{}`** - nothing was found out. `unbekannt`, never
      `frei`: a slot at the G1 is practically never free (123.10), and a
      false "frei" is the overwrite this display exists to prevent.

    A plain function, testable without a widget - the same reason
    `connect_button.caption_for` is one.
    """
    held = slots.get(index)
    if held:
        if len(held) == NAME_LIMIT:
            held = held + NAME_CUT_MARK
        return texts.PREVIEW_SLOT_TAKEN.format(slot=slot_name, name=held)
    if index in slots:
        return texts.PREVIEW_SLOT_EMPTY.format(slot=slot_name)
    if slots:
        return texts.PREVIEW_SLOT_FREE.format(slot=slot_name)
    return texts.PREVIEW_SLOT_UNKNOWN.format(slot=slot_name)


#: The reason an unreachable G1 gives, for stderr (Aufgabe 422, B.3). Up to
#: Aufgabe 421 it was appended to the banner (`Grund: {message}`, since
#: Aufgabe 222); the Auftraggeber took it out of the banner on 2026-10-09
#: - it is English and technical (`IAm`, `sender=1`,
#: `g1patchhamster-unstick`). The program keeps no log (Auftrag Abschnitt
#: 176.4, X1), so one fixed English line on stderr is where it stays
#: readable, as for the damaged reference table (`DAMAGE_LOG_LINE`).
UNREACHABLE_LOG_LINE = "g1patchhamster: no connection to the G1: {reason}"

#: What the server said when a transfer failed, for stderr (Aufgabe 457).
#: Up to Aufgabe 456 the banner showed it behind `PREVIEW_REFUSED`
#: (`{message}`): English, technical, and naming NME in seven of eight
#: cases measured - every refusal of the G1 and every missing answer
#: (Bericht 456, B.2). The Auftraggeber took it out of the window on
#: 2026-10-14 (Bericht 456, Frage 4 (a)), by the rule of 2026-10-09 for
#: the reason of a missing connection: one fixed English line on stderr.
REFUSED_LOG_LINE = "g1patchhamster: the transfer to the G1 failed ({code}): {message}"

#: A patch with G1-Mods modules not sent through NME (Aufgabe 747, S7;
#: F-5 (a) of HALT 747): the port, the OS NME named for it ("not named"
#: when none), and the modules - for stderr, as the two lines above; the
#: banner says only one of two sentences.
MODS_NOT_SENT_LOG_LINE = ("g1patchhamster: not sent through NME to port {port} "
                          "(OS {os}): G1-Mods modules {modules}")


def no_names_message(info, target=None) -> str:
    """The banner beside red when the connect found no slot names.

    **Two sentences since Aufgabe 534** (P4, Auftraggeber 2026-10-24).
    A server that is ready without a firmware heard the G1's idle stream
    and no `IAm` (`ServerInfo`, "None, never a stand-in"); when the slot
    round then got not one ACK either (`SysExClient.slots_unanswered`),
    the G1 can be heard but answered nothing - which points at the line
    *to* the G1, its PC IN, rather than at a G1 that needs a restart (a
    Folgerung of Bericht 534, C1, not a measurement). Every other case
    keeps `PREVIEW_NO_SLOT_NAMES`: a G1 that answered its `IAm`, one that
    acknowledged a slot request, and a target that says neither.

    >>> from g1patchhamster.hardware.sysex_client import ServerInfo
    >>> class Round:
    ...     slots_unanswered = True
    >>> heard = ServerInfo("p", "p", heard=3)
    >>> no_names_message(heard, Round()) == texts.PREVIEW_HEARD_NO_ANSWER
    True
    >>> no_names_message(ServerInfo("p", "p", heard=1, firmware="3.03"), Round()) == texts.PREVIEW_NO_SLOT_NAMES
    True
    >>> no_names_message(heard, None) == texts.PREVIEW_NO_SLOT_NAMES
    True
    """
    return no_names_said(info, target)[1]


def no_names_said(info, target=None) -> tuple[str, str]:
    """`no_names_message`, with the name of its text first (`said_for`)."""
    if (getattr(target, "slots_unanswered", False) and getattr(info, "heard", 0)
            and getattr(info, "firmware", None) is None):
        return "PREVIEW_HEARD_NO_ANSWER", texts.PREVIEW_HEARD_NO_ANSWER
    return "PREVIEW_NO_SLOT_NAMES", texts.PREVIEW_NO_SLOT_NAMES


def ports_text(ports) -> str:
    """NME's ports as a sentence says them (Aufgabe 539).

    >>> texts.set_language("de")
    >>> ports_text((2, 3)), ports_text((1, 2, 5)), ports_text((4,))
    ('2 und 3', '1, 2 und 5', '4')
    >>> texts.set_language("en")
    >>> ports_text((2, 3))
    '2 and 3'
    >>> texts.set_language("de")
    """
    names = [str(port) for port in ports]
    if len(names) < 2:
        return "".join(names)
    return texts.PREVIEW_NME_PORTS_JOIN.format(rest=", ".join(names[:-1]), last=names[-1])


def message_for(error: NmeError) -> str:
    """One sentence per failure state, in the user's language
    (`said_for`, without its key)."""
    return said_for(error)[1]


def said_for(error: NmeError) -> tuple[str, str]:
    """One sentence per failure state, in the user's language - and the
    name of its text (`"PREVIEW_UNREACHABLE"`), or "" for the raw text of
    an error nobody named. The key is what the window reads the kind of
    the notice and its button from (Aufgabe 536, B2 and B6), so that it
    never has to tell sentences apart by their words.

    The whole point of keeping the error types apart in hardware/nme.py:
    "Verbindung fehlgeschlagen" would cover all of them and help with none.

    `PreviewNotConnected` before its parent, or the sharper case would
    drown in the general one: "not connected yet - the button starts the
    connection" is advice, "check cables and port" is a different one.
    """
    if isinstance(error, PreviewNotConnected):
        return "PREVIEW_NOT_CONNECTED", texts.PREVIEW_NOT_CONNECTED
    # The way through Animatek NME (Aufgabe 509; Bericht 505, D2). Before
    # `NmeUnreachable`, whose subclass the silent bridge is: "not running,
    # or the bridge is off" is its advice, not the G1's cable.
    if isinstance(error, NmeSilent):
        print(UNREACHABLE_LOG_LINE.format(reason=str(error)),
              file=sys.stderr, flush=True)
        return "PREVIEW_NME_SILENT", texts.PREVIEW_NME_SILENT
    if isinstance(error, NmePortOff):
        return "PREVIEW_NME_PORT_OFF", texts.PREVIEW_NME_PORT_OFF.format(port=error.port)
    # The port found from NME's events (Aufgabe 539): none, several, or
    # no longer known; `PREVIEW_NME_PORT_UNKNOWN` went with the check on
    # NME's focus.
    if isinstance(error, NmeNoSynth):
        return "PREVIEW_NME_NO_SYNTH", texts.PREVIEW_NME_NO_SYNTH
    if isinstance(error, NmeManySynths):
        return "PREVIEW_NME_MANY_SYNTHS", texts.PREVIEW_NME_MANY_SYNTHS.format(
            ports=ports_text(error.ports))
    if isinstance(error, NmePortForgotten):
        return "PREVIEW_NME_PORT_FORGOTTEN", texts.PREVIEW_NME_PORT_FORGOTTEN
    if isinstance(error, NmeBusy):
        return "PREVIEW_NME_BUSY", texts.PREVIEW_NME_BUSY
    if isinstance(error, NotForThisRoute):
        return "PREVIEW_210_VIA_NME", texts.PREVIEW_210_VIA_NME
    if isinstance(error, ModsNotOnSynth):
        # S7 (Aufgabe 747): nothing went to NME. Which OS NME named, and
        # for which modules, on stderr (F-5 (a)); the banner one of two
        # sentences (F-2 (a)) - an OS named that is not G1-Mods', or none.
        print(MODS_NOT_SENT_LOG_LINE.format(
                  port=error.port, os=error.os_version or "not named",
                  modules=", ".join(error.modules)),
              file=sys.stderr, flush=True)
        if error.os_version is None:
            return "PREVIEW_NME_MODS_UNKNOWN_OS", texts.PREVIEW_NME_MODS_UNKNOWN_OS
        return "PREVIEW_NME_MODS_NO_OS", texts.PREVIEW_NME_MODS_NO_OS
    if isinstance(error, NmeUnreachable):
        # **The reason goes to stderr since Aufgabe 422** (B.3). From
        # Aufgabe 222 to 421 it stood in the banner: the server says why -
        # "the ALSA sequencer would not open", "no MIDI interface has
        # been chosen yet" - and on an exhausted ALSA sequencer the advice
        # alone asks for the very press that takes the next of the 64
        # slots (`doku/messung-aufgabe221/`, C4). The Auftraggeber chose
        # the plain sentence for the banner all the same; the reason is
        # not lost, it is on stderr.
        #
        # `str(error)` and not an attribute: `NmeUnreachable` carries
        # its text the way every exception does, unlike `NmeRefused`,
        # which has a `code` to keep apart from its prose.
        print(UNREACHABLE_LOG_LINE.format(reason=str(error)),
              file=sys.stderr, flush=True)
        if isinstance(error, MidiSystemFull):
            # Aufgabe 424, E3: no ALSA client left. The cable advice would
            # ask for the press that fails again; the banner says to
            # restart. The stderr line above stays, as for every
            # unreachable G1.
            return "PREVIEW_ALSA_FULL", texts.PREVIEW_ALSA_FULL
        if isinstance(error, MidiSupportMissing):
            # Aufgabe 588 (F-1 of Bericht 581): python-rtmidi is missing.
            # "Is it switched on?" would blame the G1 for a package; the
            # banner asks for the package. The stderr line above stays.
            # On the Mac and under Windows that package is supriya-midi, and
            # the sentence does not name it (Aufgabe 621, 618 F-3 (a)).
            if uses_supriya():
                return "PREVIEW_NO_SUPRIYA", texts.PREVIEW_NO_SUPRIYA
            return "PREVIEW_NO_RTMIDI", texts.PREVIEW_NO_RTMIDI
        if isinstance(error, MidiInterfaceMissing):
            # Aufgabe 630 (628 F-2 (a)): the interface is not in the list.
            # "Otherwise restart the G1" would blame a G1 that is running. The
            # stderr line above stays. The green of a pulled cable stays too
            # (E5): this sentence comes with the next click.
            return "PREVIEW_INTERFACE_MISSING", texts.PREVIEW_INTERFACE_MISSING
        return "PREVIEW_UNREACHABLE", texts.PREVIEW_UNREACHABLE
    if isinstance(error, NmeTimeout):
        return "PREVIEW_TIMEOUT", texts.PREVIEW_TIMEOUT
    if isinstance(error, PatchFileMissing):
        return "PREVIEW_FILE_MISSING", texts.PREVIEW_FILE_MISSING
    if isinstance(error, UnplayablePatch):
        return "PREVIEW_UNPLAYABLE", texts.PREVIEW_UNPLAYABLE
    if (isinstance(error, NmeRefused)
            and getattr(error, "failure", None) == preview_state.UNKNOWN_MODULE):
        # **The cause is in the patch, not in the line** (Aufgabe 510, B6):
        # a module the catalog cannot describe, refused by the server
        # before anything was sent and named in its additive `failure`
        # field. Up to 509 this was `PREVIEW_REFUSED` below - "check the
        # connection" for a patch that no connection will ever carry. The
        # server's words go to stderr as for every refusal.
        print(REFUSED_LOG_LINE.format(code=error.code, message=error.message),
              file=sys.stderr, flush=True)
        # Since Aufgabe 591 (S5): every refused module is a G1-Mods one
        # (`sysex_client.ModsModules`, read by attribute so that this
        # module keeps knowing no client class). Mixed, the sentence below.
        if getattr(error, "g1mods", False):
            return "PREVIEW_MODS_MODULE", texts.PREVIEW_MODS_MODULE
        return "PREVIEW_UNKNOWN_MODULE", texts.PREVIEW_UNKNOWN_MODULE
    if (isinstance(error, NmeRefused)
            and getattr(error, "failure", None) == preview_state.VALUE_OUT_OF_RANGE):
        # **The same, for a stored value** (Aufgabe 512, B4): the server
        # found one the format or the catalog has no room for and sent
        # nothing. "Damaged" in the window; which value, on stderr only.
        print(REFUSED_LOG_LINE.format(code=error.code, message=error.message),
              file=sys.stderr, flush=True)
        return "PREVIEW_DAMAGED", texts.PREVIEW_DAMAGED
    if isinstance(error, NmeRefused):
        # **One sentence, whatever the G1 did** (Aufgabe 457, B.1). The
        # server reports a refusal and a missing answer alike - `ok` false
        # and the prose of `midi/ack.py` in `error` (`cli/vorhoer_diener.py`,
        # `upload stopped`) -, and the client makes both
        # `NmeRefused("open_patch_failed", …)` (`hardware/sysex_client.py`).
        # Telling them apart here would mean reading that English prose;
        # a sentence for each needs the protocol to say which it was.
        print(REFUSED_LOG_LINE.format(code=error.code, message=error.message),
              file=sys.stderr, flush=True)
        return "PREVIEW_REFUSED", texts.PREVIEW_REFUSED
    return "", str(error)


def connect_said_for(error: NmeError) -> tuple[str, str]:
    """`said_for`, for an error that ended a connect.

    >>> connect_said_for(NmeTimeout("quiet"))[0]
    'PREVIEW_CONNECT_TIMEOUT'
    >>> connect_said_for(NmeUnreachable("gone"))[0]
    'PREVIEW_UNREACHABLE'

    **The time limit has a sentence of its own since Aufgabe 553** (F8
    (a), Auftraggeber 2026-10-26; Bericht 552, A.4 and B.4): "Die
    Verbindung zum G1 ist abgebrochen." told of a connection that never
    stood - the server was silent for `READY_WAIT_SECONDS` while it
    started (547 B3). `PREVIEW_TIMEOUT` stays for sending. Every other
    error says what `said_for` says. NME's connect turns its time limit
    into `NmeSilent` itself (`NmeClient.connect_server`), so this sentence
    is the MIDI way's.
    """
    if isinstance(error, NmeTimeout):
        return "PREVIEW_CONNECT_TIMEOUT", texts.PREVIEW_CONNECT_TIMEOUT
    return said_for(error)


def reason_for(error: Exception) -> str | None:
    """Why a request turned red, for the light (Aufgabe 508, B2).

    * the G1 refused a packet, or did not answer one - named by the
      server (`sysex_client.UploadStopped.failure`, read by attribute so
      that this module keeps knowing no client class);
    * the connection was lost: the server is gone or went quiet
      (`NmeUnreachable`, `NmeTimeout`);
    * a module the catalog cannot describe (Aufgabe 510, B6) - named by
      the server too, before anything was sent: `UNKNOWN_MODULE`, whose
      tooltip says "not sent" - `MODS_MODULE` since Aufgabe 592 when every
      one of them is of the G1-Mods layer;
    * a stored value the format has no room for (Aufgabe 512, B4):
      `VALUE_OUT_OF_RANGE`, "not sent" as well;
    * anything else - a file that is gone, a patch that cannot be read,
      a refusal the server gives no name - has no reason to show:
      `None`, and the window says the sentence `message_for` has for it.

    `PreviewNotConnected` before its parent `NmeUnreachable`, as in
    `message_for`: nothing was lost there, nothing was ever connected.
    The same for NME's bridge silent before anything was sent (Aufgabe
    509); silent while a sent patch was watched, the connection was lost.
    An NME upload that lost its synth says so in `failure`.
    """
    if isinstance(error, PreviewNotConnected):
        return None
    if isinstance(error, ModsNotOnSynth):
        # Aufgabe 747 (S7, F-2 (a)): a reason of its own for each of the
        # two sentences, so that the tooltip says the banner's.
        return (preview_state.MODS_UNKNOWN_OS if error.os_version is None
                else preview_state.MODS_NO_OS)
    if isinstance(error, NmeSilent) and not error.after_sending:
        return None
    if isinstance(error, (NmeUnreachable, NmeTimeout)):
        return preview_state.CONNECTION_LOST
    failure = getattr(error, "failure", None)
    if isinstance(error, NmeRefused) and failure == "rejected":
        return preview_state.REFUSED
    if isinstance(error, NmeRefused) and failure == "no_ack":
        return preview_state.NO_ANSWER
    if isinstance(error, NmeRefused) and failure == "connection_lost":
        return preview_state.CONNECTION_LOST
    if isinstance(error, NmeRefused) and failure == preview_state.UNKNOWN_MODULE:
        # Every refused module a G1-Mods one: the reason of its own, so that
        # the tooltip says the banner's sentence (Aufgabe 592, BF-5 of 591;
        # the same attribute `said_for` reads).
        if getattr(error, "g1mods", False):
            return preview_state.MODS_MODULE
        return preview_state.UNKNOWN_MODULE
    if isinstance(error, NmeRefused) and failure == preview_state.VALUE_OUT_OF_RANGE:
        return preview_state.VALUE_OUT_OF_RANGE
    return None


class _PreviewJob(QRunnable):
    def __init__(self, target: PreviewTarget, path: Path, slot: int,
                 generation: int, signals: "_JobSignals"):
        super().__init__()
        self._target = target
        self._path = path
        self._slot = slot
        self._generation = generation
        self._signals = signals

    @Slot()
    def run(self) -> None:
        try:
            name = self._target.open_patch(self._path, self._slot)
        except NmeError as error:
            key, message = said_for(error)
            self._signals.failed.emit(self._generation, message,
                                      reason_for(error), key)
        except Exception as error:  # never let a worker thread die silently
            self._signals.failed.emit(self._generation, str(error), None, "")
        else:
            self._signals.loaded.emit(self._generation, name)
        finally:
            # Whatever the generation: a request given up at fifteen
            # seconds frees the lock only once its job has really ended,
            # on a target that cannot be ended from outside (Aufgabe 508).
            self._signals.job_done.emit(self._generation)


class _AbortJob(QRunnable):
    """End the server of a given-up request, beside the pool it blocks.

    On a pool of its own: the preview pool's one thread is the one
    waiting inside `open_patch`, so a job queued there would run only
    after the very wait it is meant to end (Aufgabe 508, B3).
    """

    def __init__(self, target, signals: "_JobSignals"):
        super().__init__()
        self._target = target
        self._signals = signals

    @Slot()
    def run(self) -> None:
        gone = False
        try:
            gone = bool(self._target.abort_order())
        finally:
            self._signals.aborted.emit(gone)


class _SlotsJob(QRunnable):
    """Ask the target which slots hold what, off the drawing thread.

    Same reason the preview itself runs in a worker: an unreachable
    target takes seconds to say so, and finding that out while building
    the window would freeze it before it ever appeared.

    Carries the server generation it was queued under (Aufgabe 219): an
    answer that was asked over a connection the user has since ended or
    replaced is a stale truth about the *old* port, and it must not
    overwrite the "unbekannt" reset the port change painted. Found by
    the port-change test, not foreseen - the answer used to land
    unguarded.
    """

    def __init__(self, target: PreviewTarget, generation: int,
                 signals: "_JobSignals"):
        super().__init__()
        self._target = target
        self._generation = generation
        self._signals = signals

    @Slot()
    def run(self) -> None:
        try:
            slots = self._target.loaded_slots()
        except (NmeError, Exception):
            return  # the slot display simply stays as it was
        self._signals.slots_known.emit(self._generation, slots)


class _ConnectJob(QRunnable):
    """Start the pre-listen server **and read the four slot names**.

    The deliberate act of Auftrag 129.9: the connect press pays the
    process start and the one-time detection (3 to 9.6 s measured), and
    those seconds must not belong to the GUI thread. Success needs no
    signal of its own beyond the mirror in most lives - `on_ready` fires
    inside `connect_server` - but a server that already runs answers
    from its stored info *without* firing `on_ready`, so the job reports
    its result as well and the controller drops the duplicate.

    **Since Aufgabe 250 one press pays for both checks** (E1,
    Auftraggeber 2026-09-14): the detection, and the eight requests that
    earn the four slot names (`RequestPatch` for the pid, `GetPatch
    Header` for the name - 128.13, 130.5). Both on this thread, one
    after the other, for the reason the whole module exists: the second
    half is the slower and less reliable one, and the two terminated
    runs of 2026-09-14 are what it must not freeze the window over
    (B.5).

    **No names, no green** (E2). The names are the evidence that the
    line carries in *both* directions; without them the detection alone
    can look healthy over a connection that is not (126.5), so the
    button falls to red with the standing `not connected` face. That
    makes a wrongly built reader expensive - it would report red over a
    working G1 - which is why the schwankende ACK count of 130.5 is the
    first thing the reader below it has to tolerate rather than explain.
    **Since Aufgabe 424 (E4) that red also ends the server**, so the next
    press begins with the detection instead of asking the same server.

    **And it says why** (B.6). The one thing this job may not do is what
    `_SlotsJob` does: swallow. A visible state change hangs on the
    answer, and an error dropped in silence would be indistinguishable
    from a G1 that simply said nothing - so every ending here emits,
    and the sentence lands in the banner next to the red button.

    **And it says where it is** (Aufgabe 427, P5): `reading_names`
    between the two halves, which the controller turns into the second
    of the two steps the banner shows - `(1/2)` is the request's own
    (`PreviewController.connect_server`). No time and no countdown: up to
    426 a cold start announced "a few seconds", and the Auftraggeber
    waited up to 30.
    """

    def __init__(self, target, generation: int, signals: "_JobSignals"):
        super().__init__()
        self._target = target
        self._generation = generation
        self._signals = signals

    @Slot()
    def run(self) -> None:
        try:
            info = self._target.connect_server()
        except NmeError as error:
            key, message = connect_said_for(error)
            self._signals.connect_failed.emit(self._generation, message, key)
            return
        except Exception as error:  # never let a worker thread die silently
            self._signals.connect_failed.emit(self._generation, str(error), "")
            return

        # **No names on a way that reads none** (Aufgabe 509): NME's slot
        # names are its editor's (Auftrag 129.1, kept by X1), so on that
        # way the answer of the bridge is the whole connect, and the slot
        # box keeps saying "unbekannt".
        if not getattr(self._target, "reads_slot_names", True):
            self._signals.connected.emit(self._generation, info)
            return

        # Step two of two (Aufgabe 427, P5): the server stands, the names
        # are next. Between the two calls and nowhere else, so the
        # sentence is true from the moment it shows; it crosses with this
        # job's generation like every other answer of the connect life.
        self._signals.reading_names.emit(self._generation)
        try:
            slots = self._target.loaded_slots()
        except NmeError as error:
            # `loaded_slots` promises never to raise, and the clients
            # keep that promise. Caught all the same: a target that
            # broke the promise would otherwise kill this worker
            # thread, and a connect that ends in no signal at all
            # leaves the button on `checking…` forever.
            key, message = connect_said_for(error)
            self._signals.connect_failed.emit(self._generation, message, key)
            return
        except Exception as error:
            self._signals.connect_failed.emit(self._generation, str(error), "")
            return

        if not slots:
            # **The server goes with the red** (Aufgabe 424, E4). Up to
            # 423 it lived on, counted as ready, and the next press was
            # answered out of `_ensure_server` by this same server - one
            # that had lost its subscriptions to an unplugged interface
            # never heard the G1 again, until the program was restarted
            # (Bericht 423, B1; at the device B-b of 424). Ended here, the
            # next press starts a new one and pays the detection.
            # `close()` and not `_abandon()`: it is the target's public
            # end, and it fires no `on_gone` - the red comes from the
            # signal below, once - and in `finally`, because a connect
            # that ends in no signal leaves the button on `checking…`.
            try:
                close = getattr(self._target, "close", None)
                if close is not None:
                    close()
            finally:
                key, message = no_names_said(info, self._target)
                self._signals.connect_failed.emit(self._generation, message, key)
            return
        # The names first, the colour second: by the time the button
        # goes green the box beside it already says what the press found
        # out, which is the whole of the Auftraggeber's second complaint
        # of 2026-09-14 ("sonst muss ich zum G1 zurueck um zu schauen,
        # welcher Slot frei ist").
        self._signals.slots_known.emit(self._generation, slots)
        self._signals.connected.emit(self._generation, info)


class _EndServerJob(QRunnable):
    """End the held server, off the drawing thread.

    `close()` takes the client's lock and can hang behind a running
    transfer for up to 30 s plus the ending ladder (217, Vorschlag
    Abschnitt 3) - on the GUI thread that would be the frozen window
    this module's docstring is about. Two callers, one flag: the
    deliberate disconnect announces itself (`announce=True`), the port
    change does not (B4: after a port change the button stays with what
    `set_port` painted, not with `disconnected`).
    """

    def __init__(self, target, generation: int, signals: "_JobSignals",
                 announce: bool):
        super().__init__()
        self._target = target
        self._generation = generation
        self._signals = signals
        self._announce = announce

    @Slot()
    def run(self) -> None:
        try:
            self._target.close()
        finally:
            if self._announce:
                self._signals.disconnected.emit(self._generation)


class _JobSignals(QObject):
    loaded = Signal(int, str)
    # The sentence, and the reason for the light (`reason_for`; None or
    # one of `preview_state.REASONS` - object for the None).
    failed = Signal(int, str, object, str)
    # Every preview job, once, whatever its ending (Aufgabe 508).
    job_done = Signal(int)
    # `_AbortJob` is through: whether the server is confirmed gone.
    aborted = Signal(bool)
    # The connect life, as the jobs report it. The int is the server
    # generation - the same staleness device the preview uses, because a
    # connect finishing after the user changed ports is exactly a stale
    # answer and must not repaint the button (see PreviewController).
    connected = Signal(int, object)
    connect_failed = Signal(int, str, str)
    disconnected = Signal(int)
    # The connect job is past `connect_server()` and asks for the slot
    # names now (Aufgabe 427, P5) - step two of the banner's two.
    reading_names = Signal(int)
    # The mirror: the client's own `on_ready`/`on_gone` hooks, crossing
    # from the worker thread queued, the one safe road from that thread
    # to the window. No generation - the hooks fire on the target, which
    # knows none; the controller gates them on whether a connect life is
    # current. **Up to Aufgabe 426 a third one, `cold_start`**, carried
    # the client's `on_cold_start` across the same way and put the
    # cold-start sentence on the banner; since 427 the request says step
    # one itself (`PreviewController.connect_server`), and the hook is
    # left unwired.
    server_ready = Signal(object)
    server_gone = Signal()
    # object, not dict: PySide6 marshals signal arguments through C++
    # and a Python dict has no C++ counterpart - it fails at runtime
    # with "Cannot copy-convert (dict) to C++" and the payload never
    # arrives. Caught on a screenshot against the real NME; the tests
    # missed it because they called the slot directly.
    # The int is the server generation the job was queued under - see
    # `_SlotsJob` for the staleness it filters.
    slots_known = Signal(int, object)


class PreviewController(QObject):
    """Start a preview, hear about the outcome later.

    `started`, `loaded` and `failed` are what the window listens to; the
    generation number never leaves this class. Since Aufgabe 508 also
    `light_changed`, after which the window reads `lights` - the one
    light at the headphones and the lock - and `reconnecting`.
    """

    started = Signal(str)      # patch name being sent
    loaded = Signal(str)       # patch name NME reports
    failed = Signal(str)       # ready-made German sentence
    notice = Signal(str)       # a ready-made sentence worth showing in between
    # The connect life (Aufgabe 219). `connected` carries the client's
    # ServerInfo - as object, for the same C++ marshalling reason as
    # `slots_known` below. `connection_gone` is the mirror's half: a held
    # server was lost without anybody pressing anything (a fatal answer
    # mid-transfer, a timeout) - the window paints red for it, where the
    # answered `disconnected` of a deliberate press paints grey.
    connected = Signal(object)
    connect_failed = Signal(str)   # ready-made sentence, like `failed`
    disconnected = Signal()
    connection_gone = Signal()
    # object, not dict: PySide6 marshals signal arguments through C++
    # and a Python dict has no C++ counterpart - it fails at runtime
    # with "Cannot copy-convert (dict) to C++" and the payload never
    # arrives. Caught on a screenshot against the real NME; the tests
    # missed it because they called the slot directly.
    slots_known = Signal(object) # slot index -> patch name, for the header
    # The light at the headphones or the lock changed (Aufgabe 508): the
    # window reads `lights` and hands it to the delegate. No payload - the
    # one light is the controller's, and a copy in a signal could overtake
    # the next change.
    light_changed = Signal()
    # A given-up request is being ended and the server started again
    # (Aufgabe 508, B3): the window shows `checking…`, as for a press.
    reconnecting = Signal()
    # The preview slot changed (Aufgabe 528, C1): the slot buttons and the
    # display follow the controller, not the other way round. Up to 527
    # the only such signal was the slot list's own `currentIndexChanged`.
    slot_changed = Signal(int)

    #: How often a yellow light looks at the clock. A tick rather than one
    #: timer per deadline, so that a test can move a false clock and the
    #: real timer finds it (`ui/preview_state.py` decides, this only asks).
    TICK_MS = 200

    def __init__(self, target: PreviewTarget, slot: int = DEFAULT_PREVIEW_SLOT, parent=None,
                 *, clock=time.monotonic):
        super().__init__(parent)
        self._target = target
        self._slot = slot
        # What the slots hold, as the last `slots_known` said (Aufgabe 528,
        # C1) - the one place the names are kept. Up to 527 they lived
        # only in the entries of the slot list, which the header threw away
        # with every rebuild. Kept by `_keep_slot_names`, connected first
        # below, so every emission of `slots_known` is stored before the
        # window hears it - a job's answer and `forget_slot_names` alike.
        self._slot_names: dict = {}
        # The name of the text the last `failed` or `connect_failed`
        # carried (`said_for`; Aufgabe 536): set before either is emitted,
        # on the GUI thread, so the window reads it in its slot. "" for
        # the raw text of an error nobody named.
        self.failure = ""
        self._generation = 0
        self._pool = QThreadPool(self)
        # One at a time: NME processes one call anyway, and a pool that
        # sent four at once would only decide the order at random. **One
        # thread is not a lock** (Bericht 505, B2): the pool queues what
        # it cannot run - the lock is `self._lights`, asked before anything
        # reaches the pool.
        self._pool.setMaxThreadCount(1)
        # The light and the lock (Aufgabe 508), and the clock they move
        # by - a parameter so a test can be fifteen seconds late at once.
        self._lights = PreviewLights()
        self._clock = clock
        self._ticker = QTimer(self)
        self._ticker.setInterval(self.TICK_MS)
        self._ticker.timeout.connect(self._on_tick)
        # Ending a given-up request (B3): its own pool, since the preview
        # pool's thread is the one that waits (`_AbortJob`). The
        # generation of the given-up job, while it is being ended; and
        # whether the window should connect again once the server is gone
        # - a disconnect or a port change in between says no.
        self._abort_pool = QThreadPool(self)
        self._abort_pool.setMaxThreadCount(1)
        self._given_up: int | None = None
        self._reconnect_wanted = False
        # The server generation of the window's own connect after a
        # given-up request: its step sentences stay off the banner, which
        # keeps the red sentence of the request (Aufgabe 508).
        self._quiet_connect: int | None = None
        # The staleness guard of the connect life, same device as
        # `_generation` above: bumped by every connect, disconnect and
        # port-change end, and a job's result is dropped unless it still
        # carries the current number. What it prevents is measured in
        # kind, not invented: a connect that finishes after the user has
        # already switched ports would paint a green button for the old
        # port's server - the stale truth 129.9 exists to end.
        self._server_generation = 0
        # Whether the *mirror* is welcome: True while the last deliberate
        # act was a connect. The hooks fire on the target, which knows no
        # generation - this flag is the controller-side gate that keeps a
        # late `ready` of a superseded life off the button.
        self._server_welcome = False
        # How many connect jobs have not yet reported (Aufgabe 250, E1).
        # The mirror's `on_ready` fires *inside* `connect_server()`, so
        # it would otherwise announce a connection while the same job is
        # still asking for the slot names - a green button before the
        # second check, which is exactly what E1 forbids. While this is
        # non-zero the job alone decides the colour; both counters are
        # touched on the GUI thread only (`connect_server` is called
        # there, and the two slots below are queued onto it), so no lock
        # is needed for it.
        self._connect_pending = 0
        self.slots_known.connect(self._keep_slot_names)
        self._signals = _JobSignals(self)
        self._signals.loaded.connect(self._on_loaded)
        self._signals.failed.connect(self._on_failed)
        self._signals.job_done.connect(self._on_job_done)
        self._signals.aborted.connect(self._on_aborted)
        self._signals.slots_known.connect(self._on_slots_answer)
        self._signals.connected.connect(self._on_connect_done)
        self._signals.connect_failed.connect(self._on_connect_failed)
        self._signals.disconnected.connect(self._on_disconnected)
        self._signals.reading_names.connect(self._on_reading_names)
        self._signals.server_ready.connect(self._on_server_ready)
        self._signals.server_gone.connect(self._on_server_gone)
        # **The cold-start hook is not wired since Aufgabe 427** (P5).
        # Up to 426 `target.on_cold_start` crossed over queued and put the
        # cold-start sentence on the banner - only on a cold start, with
        # a time, and with no generation: a hook of a connect the user had
        # since cut short by a port change would have painted a step that
        # nothing takes back. Step one is now the request's own
        # (`connect_server`, at once and for every connect), which is the
        # visibility 129.3 asks for, from the earlier moment. The client
        # keeps its hook (`SysExClient.on_cold_start`); nothing here sets
        # it.
        #
        # The other two moments of the same life (Aufgabe 218 laid them
        # ready, 219 wires them): `on_ready` and `on_gone` cross over a
        # queued road. `hasattr` - the fake NME has no such hooks and no
        # server to mirror; the socket client has `on_gone` alone since
        # Aufgabe 509 (its bridge falling silent during an order).
        self._wire(target)

    def _wire(self, target) -> None:
        if hasattr(target, "on_ready"):
            target.on_ready = self._signals.server_ready.emit
        if hasattr(target, "on_gone"):
            target.on_gone = self._signals.server_gone.emit

    @property
    def target(self):
        """The way previews take now (Aufgabe 509)."""
        return self._target

    def set_target(self, target) -> None:
        """Take the other way (Aufgabe 509, B7: the two exclude each other).

        The window ends the old way's server first (`end_server`, queued
        on the pool before this), so on the MIDI way the server goes and
        nothing of it is left behind NME. Here: the old target's hooks
        are taken off - a late `on_gone` of the old way must not paint
        the new one's button -, the new one's put on, and every answer
        still under way belongs to the old way and is dropped by both
        generations. The light and the lock go, as with a port change.
        """
        if target is self._target:
            return
        old = self._target
        if hasattr(old, "on_ready"):
            old.on_ready = None
        if hasattr(old, "on_gone"):
            old.on_gone = None
        self._target = target
        self._wire(target)
        self._generation += 1
        self._server_generation += 1
        self._server_welcome = False
        self._forget_lights()

    @property
    def slot(self) -> int:
        return self._slot

    def set_slot(self, slot: int) -> None:
        """Choose the preview slot; `slot_changed` if it is a new one.

        **Not remembered** (Auftraggeber, 2026-10-23, beside F-3 (a)):
        after every start the slot is `DEFAULT_PREVIEW_SLOT`, D, as it
        always was."""
        if slot == self._slot:
            return
        self._slot = slot
        self.slot_changed.emit(slot)

    @property
    def slot_names(self) -> dict:
        """What the slots hold, as the last `slots_known` said - a copy.
        Empty means nothing is known (`slot_caption`: `unbekannt`)."""
        return dict(self._slot_names)

    def forget_slot_names(self) -> None:
        """Nothing is known about the slots any more: a disconnect, another
        port, the other way (Aufgabe 528, C1). Said through `slots_known`
        with an empty answer, as the window did itself up to 527."""
        self.slots_known.emit({})

    @Slot(object)
    def _keep_slot_names(self, slots) -> None:
        self._slot_names = dict(slots)

    @property
    def lights(self) -> PreviewLights:
        """The one light and the lock - read, never changed, outside."""
        return self._lights

    def preview(self, path: Path, name: str, key=None) -> bool:
        """Send one patch - **unless one is on its way** (Aufgabe 508,
        B1): then nothing is sent, nothing is queued, the banner keeps
        what it says, and the answer is False.

        `key` names the row for the light (the window passes
        `PatchRow.file_id`); without one the path stands for it.
        """
        if key is None:
            key = str(path)
        if not self._lights.start(key, name, self._slot, self._clock()):
            return False
        self._generation += 1
        self.started.emit(name)
        self._light_moved()
        self._pool.start(_PreviewJob(self._target, Path(path), self._slot,
                                     self._generation, self._signals))
        return True

    def refresh_slots(self) -> None:
        """Ask what is loaded where. Answers via `slots_known`, or not at
        all if the target cannot be reached - a slot display that cannot
        be refreshed is not worth an error message. An answer whose
        connection has since been ended or replaced is dropped
        (`_SlotsJob` says why). Not at all on a way that reads no slot
        names (Aufgabe 509, `_ConnectJob`)."""
        if not getattr(self._target, "reads_slot_names", True):
            return
        self._pool.start(_SlotsJob(self._target, self._server_generation,
                                   self._signals))

    def connect_server(self) -> None:
        """Start the server and read the slot names, deliberately (129.9,
        and E1 of Aufgabe 250). Answers later via `connected` - preceded
        by `slots_known` - or via `connect_failed`.

        **The wait is announced in two steps since Aufgabe 427** (P5,
        Auftraggeber 2026-10-09): `(1/2)` here, at once and for every
        connect - a warm server too, not only a cold start - and `(2/2)`
        when the job reaches the slot names (`reading_names`). Up to 426
        only the target's cold-start hook announced anything, with a time
        ("a few seconds the first time") the Auftraggeber saw run to 30 s;
        that hook is no longer wired (see `__init__`).
        """
        self._server_generation += 1
        self._server_welcome = True
        self._connect_pending += 1
        # A press while a given-up request is being ended (Aufgabe 508):
        # this connect takes the place of the window's own, and says its
        # steps like every press.
        self._reconnect_wanted = False
        self._quiet_connect = None
        # The two steps are the G1's (`Der G1 wird gesucht…`); asking NME's
        # bridge is one step, a millisecond long, and says none (509).
        if getattr(self._target, "reads_slot_names", True):
            self.notice.emit(texts.PREVIEW_STEP_FIND)
        self._pool.start(_ConnectJob(self._target, self._server_generation,
                                     self._signals))

    def disconnect_server(self) -> None:
        """Free the line, deliberately (E2/E4). Answers via
        `disconnected`. Queued behind whatever runs: the pool is
        single-threaded, so a transfer in flight finishes first and the
        `close()` finds the client between orders."""
        self._server_generation += 1
        self._server_welcome = False
        self._forget_lights()
        self._pool.start(_EndServerJob(self._target, self._server_generation,
                                       self._signals, announce=True))

    def end_server(self) -> None:
        """End the server for a port change (D1 of Aufgabe 219): same
        work as `disconnect_server`, no announcement - after a port
        change the button shows what `set_port` painted, not
        `disconnected` (B4)."""
        self._server_generation += 1
        self._server_welcome = False
        self._forget_lights()
        self._pool.start(_EndServerJob(self._target, self._server_generation,
                                       self._signals, announce=False))

    def wait_for_idle(self, milliseconds: int = 15000) -> bool:
        """Only for tests and shutdown - a running job holds a socket.

        Both pools since Aufgabe 508, the ending of a given-up request
        too; the budget is shared, not spent twice."""
        # The 15000 is the same number as `shutdown.LIMIT_MS`; whether it
        # was taken from there or arose on its own is unmeasured.
        deadline = time.monotonic() + milliseconds / 1000.0
        if not self._abort_pool.waitForDone(milliseconds):
            return False
        left = max(0, int((deadline - time.monotonic()) * 1000))
        return self._pool.waitForDone(left)

    # --- the light ------------------------------------------------------

    def _light_moved(self) -> None:
        """One place that keeps the ticker in step with the lock and tells
        the window. The ticker runs exactly while a light is yellow."""
        light = self._lights.light
        yellow = light is not None and light.state in preview_state.YELLOW
        if yellow and not self._ticker.isActive():
            self._ticker.start()
        elif not yellow:
            self._ticker.stop()
        self.light_changed.emit()

    def _forget_lights(self) -> None:
        """A disconnect or a port change: no light, no lock, and no
        connect of the window's own after a given-up request. The answer
        of a job still running still reaches the banner, as before 508 -
        it is the truth about that patch - but no light any more."""
        self._given_up = None
        self._reconnect_wanted = False
        self._quiet_connect = None
        self._lights.clear()
        self._light_moved()

    @Slot()
    def _on_tick(self) -> None:
        light = self._lights.light
        moved = self._lights.tick(self._clock())
        if moved == preview_state.UNCONFIRMED:
            self.notice.emit(texts.PREVIEW_UNCONFIRMED.format(name=light.name))
            self._light_moved()
        elif moved == preview_state.FAILED:
            self._give_up(light.name)

    def _give_up(self, name: str) -> None:
        """Fifteen seconds without an outcome (B2, B3): red with its
        reason, the answer of the job no longer wanted, and the request
        ended - the lock stays until that is done.

        On a target that can be ended from outside (`abort_order`, the
        MIDI path) the server is ended, and once it is gone the window
        connects again by itself (`_on_aborted`). On one that cannot -
        the fake, the socket client - the lock waits for the job's own
        end (`_on_job_done`)."""
        self._given_up = self._generation
        self._generation += 1
        # "Not confirmed", not "did not arrive" (Aufgabe 510, B3): what was
        # given up here may still arrive - measured on NME's way in 509.
        self.failure = "PREVIEW_NOT_CONFIRMED"
        self.failed.emit(texts.PREVIEW_NOT_CONFIRMED.format(name=name))
        self._light_moved()
        if hasattr(self._target, "abort_order"):
            self._reconnect_wanted = True
            # Mute the mirror for the ending: the server is about to go on
            # purpose, and a red button between now and the new connect
            # would only flicker (`_on_server_gone`).
            self._server_welcome = False
            self.reconnecting.emit()
            self._abort_pool.start(_AbortJob(self._target, self._signals))

    @Slot(int)
    def _on_job_done(self, generation: int) -> None:
        if (self._given_up == generation and self._lights.ending
                and not hasattr(self._target, "abort_order")):
            self._given_up = None
            self._lights.ended()
            self._light_moved()

    @Slot(bool)
    def _on_aborted(self, gone: bool) -> None:
        """The server of a given-up request is ended (or could not be
        confirmed gone - then the connect below finds out). Connect again,
        quietly: the banner keeps the red sentence; the button says
        `checking…` and then what the connect found."""
        if not gone:
            print("g1patchhamster: the preview server could not be "
                  "confirmed gone after a given-up request",
                  file=sys.stderr, flush=True)
        if not self._reconnect_wanted:
            return
        self._server_generation += 1
        self._server_welcome = True
        self._connect_pending += 1
        self._quiet_connect = self._server_generation
        self._pool.start(_ConnectJob(self._target, self._server_generation,
                                     self._signals))

    def _reconnect_answered(self) -> None:
        """A connect of the current life has answered - green or red -
        while a given-up request was being ended on a target that can be
        ended: now the lock is free (B3). Usually the window's own connect
        from `_on_aborted`; a press of the button in between answers just
        as well."""
        if not self._lights.ending or not hasattr(self._target, "abort_order"):
            return
        self._quiet_connect = None
        self._given_up = None
        self._reconnect_wanted = False
        self._lights.ended()
        self._light_moved()

    @Slot(int, str)
    def _on_loaded(self, generation: int, name: str) -> None:
        if generation == self._generation:
            self._lights.arrived()
            self.loaded.emit(name)
            self._light_moved()
            # A load is the one moment we know NME is reachable and that
            # the slots just changed - the cheapest time to look.
            self.refresh_slots()

    @Slot(int, str, object, str)
    def _on_failed(self, generation: int, message: str, reason, key: str) -> None:
        if generation != self._generation:
            return
        light = self._lights.light
        if (reason in (preview_state.REFUSED, preview_state.NO_ANSWER)
                and light is not None):
            # The G1 took part, and the server said how it ended: the
            # banner names it (Bericht 505, D3). Every other failure keeps
            # the sentence `message_for` gave - for a lost connection it
            # is the one that names the remedy beside the red button.
            message = texts.PREVIEW_NOT_ARRIVED_REASON.format(
                name=light.name, reason=reason_text(reason))
            key = "PREVIEW_NOT_ARRIVED_REASON"
        self._lights.failed(reason)
        self.failure = key
        self.failed.emit(message)
        self._light_moved()

    # --- the connect life ----------------------------------------------

    @Slot(int, object)
    def _on_connect_done(self, generation: int, info) -> None:
        # Decremented before the generation check and on both endings:
        # every started job reports exactly once, and a counter that
        # only came down on the *current* generation would stick above
        # zero after a port change and mute the mirror for good.
        self._connect_pending = max(0, self._connect_pending - 1)
        if generation == self._server_generation:
            self.connected.emit(info)
            self._reconnect_answered()

    @Slot(int, str, str)
    def _on_connect_failed(self, generation: int, message: str, key: str) -> None:
        self._connect_pending = max(0, self._connect_pending - 1)
        if generation == self._server_generation:
            self.failure = key
            self.connect_failed.emit(message)
            self._reconnect_answered()

    @Slot(int)
    def _on_disconnected(self, generation: int) -> None:
        if generation == self._server_generation:
            self.disconnected.emit()

    @Slot(int)
    def _on_reading_names(self, generation: int) -> None:
        # Step two (Aufgabe 427, P5), guarded like every answer of the
        # connect life: a job of a superseded life says nothing. Nor does
        # the window's own connect after a given-up request (Aufgabe 508):
        # the banner keeps the red sentence of that request.
        if generation == self._server_generation and generation != self._quiet_connect:
            self.notice.emit(texts.PREVIEW_STEP_NAMES)

    @Slot(int, object)
    def _on_slots_answer(self, generation: int, slots) -> None:
        if generation == self._server_generation:
            self.slots_known.emit(slots)

    @Slot(object)
    def _on_server_ready(self, info) -> None:
        # The mirror and the connect job both report an ordinary connect
        # (`_ConnectJob` says why both exist). **Since Aufgabe 250 the
        # job wins while it runs** (E1): `on_ready` fires inside
        # `connect_server()`, so this arrives while the same job is
        # still asking for the slot names, and letting it through would
        # paint green before the second check - the very thing E1
        # forbids. The mirror keeps the life it was built for, a `ready`
        # that belongs to no connect job of ours.
        if self._server_welcome and not self._connect_pending:
            self.connected.emit(info)

    @Slot()
    def _on_server_gone(self) -> None:
        # Not while the window ends a given-up request and connects again
        # (Aufgabe 508): that server goes on purpose, and its `on_gone`
        # (fired by the order's own thread) may arrive after `aborted` -
        # the two come from different threads. The connect that follows
        # paints the button either way.
        if self._server_welcome and self._quiet_connect is None:
            self.connection_gone.emit()
