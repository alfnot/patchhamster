"""A stand-in for NME, so the application can be tested without hardware.

Implements the same `PreviewTarget` interface as `NmeClient`. Two jobs:

* let the GUI be exercised in tests and offscreen screenshots, where no G1
  and no editor exist;
* let every failure state be reproduced on demand. `NmeUnreachable` in
  particular is otherwise only reachable by asking someone to close NME,
  which is no way to test the one message users will see most often.
  `fail_with` covers the rest, including `NmeTimeout` - the state that
  matters most to the GUI, because it is the one that lasts ten seconds
  and must not freeze the window. `delay` makes a call slow without making
  it fail, which is what a non-blocking call has to be tested against.

It deliberately mimics NME's *measured* behaviour rather than sensible
behaviour - including the part that is not sensible: `accept_anything`
reproduces the finding that NME reports success for a file that is not a
patch at all. Without it, a test of the guard in NmeClient.open_patch would
be testing our own optimism.
"""

from __future__ import annotations

from pathlib import Path

from g1patchhamster.hardware.nme import (
    DEFAULT_PREVIEW_SLOT,
    NmeRefused,
    NmeUnreachable,
    PatchFileMissing,
    UnplayablePatch,
)
from g1patchhamster.slots import SLOT_NAMES


class FakeNme:
    def __init__(self, *, available: bool = True, slots: dict[int, str] | None = None,
                 accept_anything: bool = False, parse_check=None,
                 fail_with: Exception | None = None, delay: float = 0.0):
        self.available = available
        self.slots: dict[int, str] = dict(slots or {})
        self.accept_anything = accept_anything
        self._parse_check = parse_check
        #: Raised by every call that gets past the local guards. Lets a test
        #: drive NmeTimeout, which no amount of configuration of a real
        #: socket can produce reliably.
        self.fail_with = fail_with
        #: Seconds each call sleeps. Slow but successful - the case a
        #: non-blocking implementation has to survive.
        self.delay = delay
        #: Every open_patch that passed every check, for tests that care
        #: about what was *sent* rather than what came back. FakeNme has no
        #: wire, so this is the closest thing to one.
        self.calls: list[tuple[Path, int]] = []

    def open_patch(self, path: Path, slot: int = DEFAULT_PREVIEW_SLOT) -> str:
        if slot not in range(len(SLOT_NAMES)):
            raise NmeRefused("invalid_slot", f"slot must be 0-{len(SLOT_NAMES) - 1} (A-D)")
        if not Path(path).is_file():
            raise PatchFileMissing(str(path))
        if not self.accept_anything and not self._readable(path):
            raise UnplayablePatch(str(path))
        if not self.available:
            raise NmeUnreachable("FakeNme: cannot be reached")
        self._pause()
        if self.fail_with is not None:
            raise self.fail_with
        self.calls.append((Path(path), slot))
        name = Path(path).stem
        self.slots[slot] = name
        return name

    def loaded_slots(self) -> dict[int, str]:
        if not self.available:
            raise NmeUnreachable("FakeNme: cannot be reached")
        self._pause()
        if self.fail_with is not None:
            raise self.fail_with
        return dict(self.slots)

    def _pause(self) -> None:
        if self.delay:
            import time

            time.sleep(self.delay)

    def is_available(self) -> bool:
        return self.available

    def _readable(self, path: Path) -> bool:
        if self._parse_check is not None:
            return self._parse_check(path)
        from g1patchhamster.parser.scan import parse_patch_file

        return parse_patch_file(Path(path)).ok


class FakeNmeBridge:
    """A stand-in for Animatek NME's bridge itself, on a real socket
    (Aufgabe 509).

    `FakeNme` above stands in for the *client*, and the window tests of
    every way use it as their preview target. The NME way since Aufgabe
    509 lives inside `NmeClient` - the port check, the busy wait, the
    watch until green or red -, and a fake of the client would test only
    itself. This one is spoken to by the real `NmeClient`, over TCP on
    127.0.0.1, one JSON line per connection, one connection after the
    other: the shape measured at NME `2e7dd06` (Bericht 503, B2).

    What it mimics, read and measured there: `get_synth_status` speaks of
    the synth being edited only (`active_port`), `open_patch` with
    `activate` makes the target port the edited one, uploads only to a
    connected port and sets the slot LOCAL otherwise, turns a second
    request away while uploading with NME's own busy sentence, answers
    before the upload is through, and marks a failed upload as NME does -
    `uploading` false first, LOCAL and `upload_failed` a step later
    (`fail_lag`, one request). Slots are counted globally, `(port-1)*4+slot`.

    **Its event log since Aufgabe 539** is NME's at `331741a`
    (`McpEventLog`, `getEvents`): it opens with one `connection` event for
    every port that has a synth, as NME's start does; it is a ring of
    `capacity` events with `truncated` when a reader's mark fell out of
    it; `types` filters before `limit` counts, and `hasMore` with the last
    event given as `latestSeq` cuts a page short. Up to 538 it started
    empty, with neither ring nor pages.

    **`synthOsVersion` since Aufgabe 747** (S7; Setzung S-1 of HALT 747):
    as NME `v0.27.0` (`getSynthStatus`) it is in the state only while the
    edited port has a synth - `os_versions[port]`, "3.03" (Clavia's OS)
    for a port it does not name.

    Not a model of NME: no patch is read, nothing reaches a synth.
    """

    #: The OS a synth answers with unless `os_versions` names another.
    DEFAULT_OS = "3.03"

    def __init__(self, *, active_port: int = 1, connected=(1,),
                 upload_seconds: float = 0.2, outcome: str = "ok",
                 capacity: int = 512, os_versions: dict[int, str] | None = None):
        import socket
        import threading

        self.active_port = active_port
        self.connected: set[int] = set(connected)
        #: The OS each port's synth names (Aufgabe 747), by port.
        self.os_versions: dict[int, str] = dict(os_versions or {})
        #: How long an upload stays "uploading".
        self.upload_seconds = upload_seconds
        #: How the next uploads end: "ok", "timeout" (no ACK), "rejected".
        self.outcome = outcome
        #: Seconds "uploading" is true from now on, for a busy NME.
        self.busy_until = 0.0
        #: Answer every request with `ui_busy` while true.
        self.ui_busy = False
        #: Turn every `open_patch` away with this (code, message) - NME's
        #: file sentences share the busy one's code (Bericht 505, B7 d).
        self.refuse_open: tuple[str, str] | None = None
        #: Hold every answer until this event is set (a hung NME).
        self.hold = None
        #: Every request, as (method, params).
        self.requests: list[tuple[str, dict]] = []
        self.local: dict[int, bool] = {}
        self.names: dict[int, str] = {}
        self.events: list[dict] = []
        #: NME's ring holds 512 (`McpEventLog.h`, Bericht 538, M1.2).
        self.capacity = capacity
        self._seq = 0
        for port in sorted(self.connected):
            self._record("connection", -1, {"state": "connected",
                                            "message": "Connected: Nord Modular v3.3",
                                            "synth": port - 1})
        self._upload: tuple[int, float, str] | None = None
        self._failing: tuple[int, str] | None = None
        self._lock = threading.Lock()
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self.port = self._sock.getsockname()[1]
        self._closed = False
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    # --- what a test does to it ----------------------------------------

    def calls(self, method: str) -> list[dict]:
        with self._lock:
            return [params for name, params in self.requests if name == method]

    def end_upload(self) -> None:
        """End a running upload now, as arrived, and any busy spell."""
        import time

        with self._lock:
            self.busy_until = 0.0
            if self._upload is not None:
                slot, _end, _outcome = self._upload
                self._upload = (slot, time.monotonic(), "ok")

    def plug(self, port: int) -> None:
        """A synth at `port` connects to NME."""
        with self._lock:
            self.connected.add(port)
            self._record("connection", -1, {"state": "connected",
                                            "message": "Connected: Nord Modular v3.3",
                                            "synth": port - 1})

    def noise(self, count: int) -> None:
        """`count` events of another kind, as NME's `voice_count` - enough
        of them push the oldest out of the ring."""
        with self._lock:
            for _ in range(count):
                self._record("voice_count", -1, {"voices": 1})

    def drop(self, port: int) -> None:
        """The synth at `port` goes away from NME."""
        with self._lock:
            self.connected.discard(port)
            self._record("connection", -1, {"state": "disconnected",
                                            "message": "Disconnected",
                                            "synth": port - 1})

    def close(self) -> None:
        import socket

        self._closed = True
        if self.hold is not None:
            self.hold.set()
        # `shutdown` first: a bare `close()` in this thread does not end
        # the `accept()` blocking in the other one, and the listener would
        # go on answering (the trap `tests/test_hardware_nme.py` names).
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass
        self._thread.join(2)

    # --- the bridge -------------------------------------------------------

    def _serve(self) -> None:
        import json

        while not self._closed:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            with conn:
                try:
                    line = conn.makefile("r", encoding="utf-8").readline()
                except OSError:
                    continue
                if not line.strip():
                    continue
                request = json.loads(line)
                if self.hold is not None:
                    self.hold.wait()
                answer = self._answer(request.get("method", ""),
                                      request.get("params") or {})
                answer["id"] = request.get("id")
                try:
                    conn.sendall((json.dumps(answer) + "\n").encode("utf-8"))
                except OSError:
                    pass

    def _answer(self, method: str, params: dict) -> dict:
        with self._lock:
            self.requests.append((method, dict(params)))
            if self.ui_busy:
                return {"ok": False, "error": {"code": "ui_busy",
                                               "message": "editor did not respond in time"}}
            self._settle()
            if method == "get_synth_status":
                return {"ok": True, "result": self._status()}
            if method == "get_events":
                return {"ok": True, "result": self._events(params)}
            if method == "list_patches":
                return {"ok": True, "result": {"loadedSlots": [
                    {"slot": slot, "patchName": name} for slot, name in sorted(self.names.items())
                ]}}
            if method == "open_patch":
                return self._open(params)
            return {"ok": False, "error": {"code": "unknown_method", "message": method}}

    def _uploading(self) -> bool:
        import time

        return self._upload is not None or time.monotonic() < self.busy_until

    def _settle(self) -> None:
        """Move an upload on with the clock - and a failure in NME's two
        steps: this request sees `uploading` false, the next one LOCAL and
        the event."""
        import time

        if self._failing is not None:
            slot, reason = self._failing
            self._failing = None
            self.local[slot] = True
            self._record("upload_failed", slot, {"reason": reason})
        if self._upload is not None:
            slot, end, outcome = self._upload
            if time.monotonic() >= end:
                self._upload = None
                if outcome == "timeout":
                    self._failing = (slot, "Upload timeout at packet 1")
                elif outcome == "rejected":
                    self._failing = (slot, "Upload rejected by synth (code 5: x)")

    def _status(self) -> dict:
        port = self.active_port
        connected = port in self.connected
        os_version = {"synthOsVersion": self.os_versions.get(port, self.DEFAULT_OS)} \
            if connected else {}
        return {
            **os_version,
            "connection": "connected" if connected else "disconnected",
            "message": "Connected" if connected else "Disconnected",
            "port": port,
            "transfer": {"uploading": self._uploading(), "fetching": False,
                         "editQueueIdle": True},
            "slots": [{"slot": (port - 1) * 4 + local,
                       "local": self.local.get((port - 1) * 4 + local, True),
                       "patchName": self.names.get((port - 1) * 4 + local)}
                      for local in range(4)],
            "latestEventSeq": self._seq,
        }

    def _events(self, params: dict) -> dict:
        after = int(params.get("after", 0))
        types = params.get("types") or []
        limit = max(1, min(500, int(params.get("limit", 100))))
        truncated = bool(self.events) and after + 1 < self.events[0]["seq"]
        page: list[dict] = []
        for event in self.events:
            if event["seq"] <= after or (types and event["type"] not in types):
                continue
            if len(page) >= limit:
                return {"events": page, "latestSeq": page[-1]["seq"],
                        "truncated": truncated, "hasMore": True}
            page.append(event)
        return {"events": page, "latestSeq": self._seq,
                "truncated": truncated, "hasMore": False}

    def _open(self, params: dict) -> dict:
        import time

        port = int(params.get("port", self.active_port))
        if port not in range(1, 9):
            return {"ok": False, "error": {"code": "invalid_port", "message": "port must be 1-8"}}
        slot = (port - 1) * 4 + int(params.get("slot", 0))
        if self.refuse_open is not None:
            code, message = self.refuse_open
            return {"ok": False, "error": {"code": code, "message": message}}
        if self._uploading():
            return {"ok": False, "error": {
                "code": "open_patch_failed",
                "message": "A patch transfer is already in progress; retry when it completes"}}
        path = Path(str(params.get("path", "")))
        if not path.is_file():
            return {"ok": False, "error": {
                "code": "open_patch_failed", "message": f"Patch file does not exist: {path}"}}
        if params.get("activate", True):
            self.active_port = port
        self.names[slot] = path.stem
        if port in self.connected:
            self.local[slot] = False
            self._upload = (slot, time.monotonic() + self.upload_seconds, self.outcome)
        else:
            self.local[slot] = True
        return {"ok": True, "result": {"slot": slot, "patchName": path.stem,
                                       "path": str(path)}}

    def _record(self, kind: str, slot: int, data: dict) -> None:
        self._seq += 1
        self.events.append({"seq": self._seq, "type": kind, "slot": slot, "data": data})
        del self.events[:-self.capacity]
