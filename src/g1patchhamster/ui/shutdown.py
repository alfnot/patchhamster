"""The ordered end: what has to stop before the window may go away.

**Until Aufgabe 163 there was none** (Aufgabe 162, measured): `closeEvent`,
`aboutToQuit`, `atexit` and `setQuitOnLastWindowClosed` gave zero hits over
`src/`, `tests/` and `tools/`, with a counter-check - ten `def ...Event`
methods exist in `ui/`, so the search does find Qt event handlers, it just
found none of these. There was no line anywhere that tidied up on the way
out.

**What that cost.** `RescanController` hands its work to
`QThreadPool.globalInstance()`, which nothing in the project waits for. The
window is destroyed when `main()` returns and its local `window` falls; the
worker is then still running and emits into a dead C++ object. On a good day
PySide6 prints "Signal source has been deleted"; on a bad day the process
takes a segmentation fault, reproduced three times out of three on
2026-08-12. `RescanController._emit` guards every emit with `isValid(self)`
for exactly this - **a fuse against the missing end, not an end.**

---

## The census, and what actually needs doing

Taken from the measured table in Aufgabe 162 (`doku/messung-aufgabe162`),
re-counted against the sources for this module. Most of it needs nothing,
and that is worth writing down: otherwise the next reader has to redo the
census to find out that four of the seven entries are already fine.

| What | Lives how long | Done here |
|---|---|---|
| `_RescanTask` in the **global** pool | the process | **waited for** - the only one with no other backstop |
| `PreviewController._pool` (`_PreviewJob`, `_SlotsJob`, and since Aufgabe 219 the connect/end jobs) | the window | **waited for**, explicitly |
| TCP to NME | one call, inside a `with` | nothing - a socket only exists inside a running job, so the pool wait covers it |
| Database connections | one operation, `conn.close()` | nothing - the window holds none (no `self._conn`); the rescan worker's own connection closes in its `finally`, inside the job we wait for |
| `QTimer.singleShot(0, ...)` | one pass of the event loop, at show time | nothing - it has long since fired by the time anything closes |
| Own `threading.Thread` | one per server child, from its start to its end | nothing of its own - **since Aufgabe 639 there is one in this process**: `SysExClient`'s reading thread (`sysex-client-reader`), a daemon blocked in `os.read` on the child's stdout, which ends when the child ends. The connect step below ends the child, and `close()` then joins the thread for up to `END_GRACE_SECONDS`; a child even `kill()` could not confirm away leaves its thread running, and the interpreter's exit does not wait for a daemon. (Until 638 this row said there were none, counting `threading.` in all of `src/` - already wrong as a count since 509 and 549, whose two threads run in the server child and in a test stand-in, not here) |
| the pre-listen server (`SysExClient`'s child, Auftrag 129) | connect press to disconnect/close | **ended and waited for**, last - see below. Until Aufgabe 218 this row was `ConnectButton._process`, the `probe_iam` child of one press; Aufgabe 219 removed that child, and the connect step now ends the server through `SysExClient.stop_and_wait` |
| MIDI ports | - | nothing - **none is opened**: the three `ui/` files that import from `g1patchhamster.midi` take a data type and a comparison, and `MainWindow._output_ports` lists names without opening one. The four ALSA clients of a check belong to the child process |

**The last row was wrong before Aufgabe 171 and is corrected here.** It
used to say `ui/` imported nothing from `g1patchhamster.midi`; that stopped
being true when Aufgabe 165 and 166 added `ui/port_dialog.py` and
`ui/port_choice.py`, both of which import from it. The claim that mattered
- that nothing here opens a port - was right the whole time, so what was
repaired is the reason and not the verdict. Counted 2026-08-31: three files
under `ui/` import from `g1patchhamster.midi` (`port_dialog.py`,
`port_choice.py`, `main_window.py`).

**What Aufgabe 171 did change about it:** `MainWindow._output_ports` now
creates an `rtmidi.MidiOut` when the user opens the port dialog, and
Aufgabe 167 measured that the ALSA client appears with that object rather
than with `open_port`. So this interface does cost a client now - one per
opening of the dialog, out of 64, and never without a press. It still opens
no port, which is why the row's verdict has not moved.

## Why the child process goes last

The rule the order follows is the one below: whoever has no other net gets
the budget first. The server child has the strongest nets of the three:
its own orphan guard (EOF on stdin ends it - the ordinary case, exit 0),
and behind that the client's insisting ladder, terminate() then kill()
(Auftrag Abschnitt 133.7: never SIGTERM alone; terminate() reached a
wedged child in 2.4 ms when it was measured). And going last means the
pool waits have already run, so the server sits between orders and the
EOF reaches it there rather than mid-transfer.

**And an exhausted budget still ends it.** `SysExClient.stop_and_wait`
walks the whole ladder whatever `limit_ms` says - its three rungs cost at
most 6 s, under every budget this module passes - because a kill confirmed
late still beats one never confirmed. What the return value carries is
the confirmation, which is the promise the two pools also keep: what
would not stop is reported, not passed over.

> **The old wording of this section is history worth a line:** until
> Aufgabe 218 the child here was `probe_iam` under a `QProcess`, whose
> destructor *kills* (measured 2026-08-31,
> `doku/messung-aufgabe171/qprocess-destruktor.py`, three ways, three
> 30 s children, none survived). Aufgabe 219 removed that child with the
> button's own probe mechanics; the measurements stand in the Berichte,
> the code they measured is gone.

## Why the preview pool is waited for even though Qt already waits

`PreviewController._pool` is a `QThreadPool(self)`, a child of a child of
the window, so its destructor runs when the window is destroyed and blocks
until the job is done. Measured in Aufgabe 162 (1450 ms of a 1500 ms job)
and again in Aufgabe 163 with a job that holds the GIL (1810-1830 ms of an
1850 ms job), three runs out of three each time.

That wait is real, but it happens **after `app.exec()` has returned, with
no window left on screen and no limit on it at all**. Waiting here moves the
same wait to the one moment when there is still something to say about it.

## The limit: 15 seconds, shared

`LIMIT_MS` is one budget for the whole shutdown, not one per step: two steps
of 15 s each would be a 30 s ceiling, which is not a ceiling.

**Why not less.** The longest legitimate wait in the program is a job
talking to NME, and `hardware/nme.py` gives itself `TIMEOUT_SECONDS = 10.0`.
A limit under ten seconds would fire on a job that is behaving exactly as
designed and call it stuck.

**Why this number.** It is the one the test suite already uses for the same
judgement - `tests/conftest.py`, `WORKER_GRACE_MS`, where the docstring
records that the longest any test actually waits is 0.31 s and that fifteen
seconds "is not a budget for slow work, it is the line past which a worker
is hung". One number for one question beats two that drift apart.

It is a ceiling, not a cost: with both pools idle - which is every ordinary
close - `waitForDone(...)` returns at once and the window shuts instantly.

## What the limit does NOT promise (Aufgabe 163, Teil B, measured)

**`waitForDone(N)` bounds its return value. It does not bound the clock.**

PySide6 releases the GIL on the way into the C++ call and takes it back
before returning to Python. If the worker is holding the GIL, the C++
timeout expires on time but the call cannot return. Measured with a job
doing one long `math.factorial`: `waitForDone(500)` came back after
1816-1840 ms, three runs out of three, and the counter-check with a job of
the same length that releases the GIL came back at 500.1 ms. Details and
raw output in `doku/messung-aufgabe163`.

For today's jobs this does not bite - `os.walk`, `hashlib`, `socket` and the
classification pipeline all give the GIL up constantly, and the connect/end
jobs of Aufgabe 219 sit in `select` and `subprocess` waits, which do too.
The warning stays because the deadlock it points at is measured and near:
Abschnitt 123.6 (Aufgabe 155) has `MidiIn.close_port()` deadlocking
precisely when the reader callback needs the GIL that the main thread is
holding - one reason the MIDI ports live in the server process, never in
this one. Nothing in this module rescues that case, and it must not be
mistaken for something that does.
"""

from __future__ import annotations

import time

from PySide6.QtCore import QThreadPool

#: One budget for the whole shutdown, in milliseconds. See the module
#: docstring for why fifteen seconds and why it is shared.
LIMIT_MS = 15_000

#: What did not stop, as stable identifiers rather than sentences: the
#: caller decides how to word them, and a test asserting on them does not
#: have to know which language is active.
RESCAN = "rescan"
PREVIEW = "preview"
CONNECT = "connect"


def wait_for_background_work(preview, limit_ms: int | None = None,
                             connect=None) -> tuple[str, ...]:
    """Wait for the background work, and report what would not stop.

    `preview` is the window's `PreviewController` or `None` - the window is
    fully usable without one, and tests build it that way. `connect` is
    whatever holds the pre-listen server - since Aufgabe 219 the
    `SysExClient` itself, until 218 the `ConnectButton` with its probe
    child - or `None`, and is used through `stop_and_wait(limit_ms)`
    alone: one method, one report, whichever object stands behind it.

    **A third parameter rather than a register.** The two pools arrive by
    two different routes already - the global one is fetched here, the
    preview one is handed in - and a register that both could sign into
    would be a third route on top of the two, for three entries. It would
    also have to be emptied somewhere, and "somewhere" during shutdown is
    how the entry that mattered goes missing. Handed in, like `preview`,
    the caller and this function cannot disagree about what exists.

    Nothing is imported from `hardware` (or, before 219, `connect_button`)
    for it: the parameter is used through one method, and importing the
    holder here would put its whole world into a module that today needs
    `QThreadPool` and nothing else.

    The order is deliberate and is the same rule three times: whoever has no
    other net gets the budget first. An unfinished rescan is the one that
    has actually crashed this program. An unfinished preview job still has
    Qt's own destructor waiting for it later. The server child has the
    strongest nets of the three - the orphan guard and the client's own
    ladder, see the module docstring - and its step still does its whole
    work with a budget of zero.
    """
    budget = LIMIT_MS if limit_ms is None else limit_ms
    started = time.monotonic()

    def remaining() -> int:
        """What is left of the budget, never negative.

        Zero is a meaningful argument, not a failure: `waitForDone(0)`
        still returns True for a pool that is already idle, so a step that
        inherits an exhausted budget is reported as unfinished only if it
        really has something running.
        """
        spent = (time.monotonic() - started) * 1000
        return max(0, int(budget - spent))

    unfinished: list[str] = []

    # Guarded like `tests/conftest.py` does it: the global instance is
    # documented to exist, but it is fetched rather than assumed, and a
    # None here would otherwise turn tidying up into an AttributeError at
    # the worst possible moment.
    pool = QThreadPool.globalInstance()
    if pool is not None and not pool.waitForDone(remaining()):
        unfinished.append(RESCAN)

    if preview is not None and not preview.wait_for_idle(remaining()):
        unfinished.append(PREVIEW)

    # `remaining()` and not a deadline of the step's own: this is one
    # budget for the whole shutdown, and a step that helped itself to a
    # fresh fifteen seconds would make the ceiling thirty.
    if connect is not None and not connect.stop_and_wait(remaining()):
        unfinished.append(CONNECT)

    return tuple(unfinished)
