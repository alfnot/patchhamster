"""`supriya-midi` in the shape of the `rtmidi` module, for the Mac and Windows.

**What this file is** (Aufgabe 620; Auftrag 244.6, 244.7): an object that
stands in for the `rtmidi` module. `ports.rtmidi()` returns it on the Mac and
under Windows, and everything above that - `RtMidiBackend`, `_RtMidiOutput`,
`_RtMidiInput`, `backend_api`, every catcher in `cli/` - goes on calling
`MidiOut`, `MidiIn`, `API_*` and the handle methods without knowing. Linux
never reaches this file: it stays on `python-rtmidi`, and nothing here may be
imported there.

**The version is nailed down, and it has to be.** `supriya-midi` stays at
**26.10b4** as long as `supriya_midi.rtmidi_ext` is used (Auftrag 244.6): the
input below goes past the public `core.py` to that low-level module, which
says of itself "please use the higher-level classes", and two of the reasons
for this file are read from the C++ of exactly this version. Another version
needs a check of its own, at the G1. `pyproject.toml` holds the pin, in the
extras `midi` and `dev` (Aufgabe 622).

**Two kinds of handle, because a callback is a different risk on each** (R3,
Bericht 618, B1):

* **The output has a callback that only takes a note.** An output has no
  reader thread, so the callback runs in the calling thread, and it is needed:
  without one a failed send at `WARNING` level (the Mac's "error sending MIDI
  message to port") would go to `stderr` only and the send would look fine.
  It must not raise, see `_Note`. The handle raises after the return from C++.
* **The input has no Python callback at all.** RtMidi's reader thread would
  take the GIL for one, and `close_port` joins that thread with the GIL held:
  under ALSA an overrun falling into the close hung in 10 of 10 runs. It is the
  hang of Auftrag 233 once more, and why `_RtMidiInput` has polled since
  Aufgabe 549. `core.py` always installs its raising callback, so the input is
  built from `rtmidi_ext` directly. Without a callback, RtMidi throws above
  `WARNING` by itself, and that is what `_InputHandle` translates.

**R3 has been driven at the G1 on the Mac** (Bauschritt 4, Bericht 628, C.3):
202 closes without a hang, no false alarm in 609 sends, and every failed open
loud, on output and input. **Not shown:** a failed send that became loud (at the
pulled mioXC a send stayed silent, 3 of 3, so the output's callback has never
fired there), a close under a steady stream, an overrun into the close, an error
from the reader thread. Nothing under Windows. Whether that is enough for a
release is the Auftraggeber's to say (Auftrag 244.6).
"""

from __future__ import annotations

import threading

#: `RtMidiError` kinds that mean "that port is not there", which is what
#: `python-rtmidi` raises as `InvalidPortError`, a `ValueError`: the list moved
#: between looking and opening.
_PORT_KINDS = frozenset({"INVALID_PARAMETER", "INVALID_DEVICE",
                         "NO_DEVICES_FOUND"})


class MidiPortError(ValueError):
    """The port asked for is not there - `python-rtmidi`'s `InvalidPortError`."""


class MidiSystemError(OSError):
    """Anything else RtMidi reports - `python-rtmidi`'s `SystemError`."""


class MidiInputError(MidiPortError, MidiSystemError):
    """An input failed, and nobody can say how: **both kinds at once.**

    Without a callback RtMidi throws its error across the binding as a bare
    `RuntimeError`, and the kind is gone. Only the text is left, and a text is
    not something to decide by. A bad port number and a refused driver look the
    same from here, so this is caught wherever either would be: by
    `HeldPorts.open_input` (`ValueError`) and by the catchers with `OSError`.
    """


class _Note:
    """The error callback of an output: **writes down and never raises.**

    `MidiApi::error` in RtMidi (`RtMidi.cpp:1000` to `1007` in 26.10b4) sets
    `firstErrorOccurred_`, calls the callback, and only afterwards takes the
    flag back. A callback that raises jumps over that, and from then on every
    error of this handle is silent: measured, `open_port(9999)` raised once and
    then never again (Bericht 618, B-1), which on an output would be a second
    failed send that looks like a sent one. So nothing may leave here, not even
    the `KeyboardInterrupt` a signal could land in this very frame.

    **A separate object and not a method of the handle**, so that the C++ side
    holds no way back to the handle: a handle forgotten without `delete()` is
    then collected, and the binding has no leak to report at exit (B-11).

    Per thread, because the note belongs to the call that caused it. An output
    has no reader thread, so another thread should never get here; if one ever
    does, its note stays in its own slot and cannot be blamed on an unrelated
    send.
    """

    def __init__(self) -> None:
        self._local = threading.local()

    def __call__(self, kind, text, data=None) -> None:
        try:
            self._local.noted = (kind, text)
        except BaseException:  # noqa: BLE001, S110 - see the class docstring
            pass

    def clear(self) -> None:
        self._local.noted = None

    def take(self):
        """What was noted since `clear`, or `None`, and forget it."""
        noted = getattr(self._local, "noted", None)
        self._local.noted = None
        return noted


def _error_for(kind, text: str) -> Exception:
    """The exception a noted error becomes, with the kind's name in its text."""
    name = getattr(kind, "name", str(kind))
    wanted = MidiPortError if name in _PORT_KINDS else MidiSystemError
    return wanted(f"{name}: {text}")


class _Handle:
    """What both handles do alike. `_inner` is `None` once `delete` has run."""

    def __init__(self, inner) -> None:
        self._inner = inner

    def get_ports(self) -> list[str]:
        """The names, **and never an exception**, whatever was noted.

        A port leaving between `get_port_count` and `get_port_name` gives
        `WARNING` and an empty name on all three backends. Raising for it would
        reach `main_window._output_ports`, which catches `MidiUnavailable` and
        not `OSError`; a list one entry too long is healed by the next listing.
        Choosing is by name, and `""` is never chosen.
        """
        inner = self._inner
        return [inner.get_port_name(number)
                for number in range(inner.get_port_count())]

    def delete(self) -> None:
        """Give the client back **now**. Dropping the last reference is what
        frees the C++ object; `rtmidi_ext` has no `delete` of its own. After
        this, a stray call is an `AttributeError` on `None` and no longer the
        segmentation fault `python-rtmidi` warns of."""
        self._inner = None


class _OutputHandle(_Handle):
    """`supriya_midi.MidiOut`, with `_Note` for a callback."""

    def __init__(self, inner) -> None:
        super().__init__(inner)
        self._note = _Note()
        inner.set_error_callback(self._note)

    def _call(self, name: str, *args):
        self._note.clear()
        result = getattr(self._inner, name)(*args)
        noted = self._note.take()
        if noted is not None:
            raise _error_for(*noted)
        return result

    def open_port(self, index: int) -> None:
        try:
            self._call("open_port", index)
        except (MidiPortError, MidiSystemError):
            # `core.py` writes the number down as soon as C++ has returned,
            # and with a callback that does not raise it has returned: without
            # this, the next try on this handle would answer "Port already
            # opened." instead of saying what is wrong (found in Aufgabe 620;
            # `b1_rueckruf.py` in 618 reset the field by hand).
            self._inner.close_port()
            raise

    def send_message(self, message) -> None:
        self._call("send_message", message)

    def close_port(self) -> None:
        self._call("close_port")

    def delete(self) -> None:
        # `core.py` frees the C++ object in its `delete`, whoever still holds
        # the Python one - an exception's traceback does, on a failed open.
        inner = self._inner
        super().delete()
        if inner is not None:
            inner.delete()


class _InputHandle(_Handle):
    """`supriya_midi.rtmidi_ext.RtMidiIn`, with **no** Python callback."""

    def _call(self, name: str, *args):
        # **By name, and no bound method in a local**: the traceback of what
        # is raised here keeps this frame, and a bound method in it would keep
        # the C++ object, and with it the client, after `delete`.
        try:
            return getattr(self._inner, name)(*args)
        except RuntimeError as exc:
            raise MidiInputError(str(exc)) from exc

    def open_port(self, index: int) -> None:
        self._call("open_port", index)

    def close_port(self) -> None:
        self._call("close_port")

    def ignore_types(self, sysex: bool = True, timing: bool = True,
                     active_sense: bool = True) -> None:
        self._inner.ignore_types(sysex, timing, active_sense)

    def get_message(self):
        """`(message, delta)` as with `python-rtmidi`, `None` when nothing is
        queued: `rtmidi_ext` answers `([], 0.0)` for that, and `_RtMidiInput`
        would take it for a frame."""
        data = self._inner.get_message()
        return data if data[0] else None


class _StandIn:
    """What `RtMidiBackend` expects of an `rtmidi` module.

    **Not a module, and it says so here because nothing else will:** an object
    of this class is what `ports.rtmidi()` hands out on the Mac and under
    Windows, and `self._rtmidi` in `RtMidiBackend` is then this. The method
    names are the ones of `python-rtmidi`, on purpose.
    """

    def __init__(self, library, low_level) -> None:
        self._library = library
        self._low_level = low_level
        self.API_LINUX_ALSA = library.RtMidiAPI.LINUX_ALSA
        self.API_MACOSX_CORE = library.RtMidiAPI.MACOSX_CORE
        self.API_WINDOWS_MM = library.RtMidiAPI.WINDOWS_MM

    def MidiOut(self, api, name=None) -> _OutputHandle:  # noqa: N802 - as rtmidi
        if name is None:
            return _OutputHandle(self._library.MidiOut(api))
        return _OutputHandle(self._library.MidiOut(api, client_name=name))

    def MidiIn(self, api, name=None,  # noqa: N802 - as rtmidi
               queue_size_limit: int = 1024) -> _InputHandle:
        return _InputHandle(self._low_level.RtMidiIn(
            api, "RtMidi Input Client" if name is None else name,
            queue_size_limit))


def stand_in() -> _StandIn:
    """The stand-in; `ImportError` when `supriya-midi` is not there.

    **The import is here and not at module scope**, for the same reason as
    `ports.rtmidi()`: Python keeps no record of a failed import, so a package
    installed while the program runs is found at the next try (Bericht 581, A.1).
    """
    import supriya_midi
    from supriya_midi import rtmidi_ext

    return _StandIn(supriya_midi, rtmidi_ext)
