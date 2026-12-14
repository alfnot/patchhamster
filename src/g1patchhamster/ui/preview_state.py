"""The light at the headphones, and the lock behind it - without Qt.

Decided by the Auftraggeber on 2026-10-20 and 2026-10-21 (Beraterchat;
Bericht 505, Teil E, as Aufgabe 508 amends it):

* **Only one patch is ever sent.** While a request is yellow, every
  other headphone is locked - the context menu too -, and a click on a
  locked one sends nothing. There is no queue behind the lock: up to
  Aufgabe 507 the single-threaded pool queued every click and sent them
  all, one after the other (Bericht 505, B2).
* **Yellow from the click on**; after `UNCONFIRMED_AFTER_S` without an
  outcome still yellow, but "not confirmed yet"; **green** when the server
  has every ACK; **red** with a reason when the G1 refused, did not
  answer, or the connection was lost; **red** after `GIVE_UP_AFTER_S`
  without an outcome.
* **Green stays on the patch last sent** until another one is sent.
  A click on green or red sends again.
* **After `GIVE_UP_AFTER_S` the running request is ended** - the server
  with it, as a disconnect ends it - and the lock is freed only once
  that is done (decision (a) of 2026-10-21). What "done" means is the
  controller's to say (`ui/preview.py`): since Aufgabe 508 the window
  connects again by itself and frees the lock when that connect has
  answered (Auftraggeber in the session, 2026-10-21).

A plain class with no clock of its own: every call that can move a
state in time takes `now`, so a test drives seven and fifteen seconds
in no time at all - the same reason `connect_button.caption_for` is a
plain function.
"""

from __future__ import annotations

from dataclasses import dataclass

from g1patchhamster.slots import SLOT_NAMES
from g1patchhamster.ui import texts

#: Seconds from the click after which a request still without an outcome
#: is shown as "not confirmed yet". Bericht 505, E3: 2.2 times the longest
#: transfer measured (3.17 s over NME, 2.84 s over PatchHamster's own
#: upload); a transfer that takes longer hangs at least once at a packet
#: for more than the 5 s ACK limit - and then "not confirmed" is true.
UNCONFIRMED_AFTER_S = 7.0

#: Seconds from the click after which the request is given up: red, and
#: the running request is ended (decision (a) of 2026-10-21). **Not**
#: `sysex_client.ANSWER_WAIT_SECONDS`: that one is the longest silence
#: per line and stays at 30 s; this one is the whole wait. Bericht 505
#: proposed 30 s here, in step with it; the Auftraggeber chose 15.
GIVE_UP_AFTER_S = 15.0

FREE = "free"
SENDING = "sending"
UNCONFIRMED = "unconfirmed"
ARRIVED = "arrived"
FAILED = "failed"

#: The two yellows. A request in one of them holds the lock.
YELLOW = (SENDING, UNCONFIRMED)

#: Why a request turned red, as far as it is known. `None` is a red whose
#: reason nobody can tell - the window says its general sentence then.
REFUSED = "refused"
NO_ANSWER = "no_answer"
CONNECTION_LOST = "connection_lost"
TIMED_OUT = "timed_out"
#: Not sent at all: the patch carries a module the catalog does not
#: describe, and the server refused it before the G1 took part (Aufgabe
#: 510, B6). Red like any request that did not work, but its words say
#: "not sent", never "did not arrive". Since Aufgabe 512 not the morph
#: module of a 2.10 patch - that one is sent without it.
UNKNOWN_MODULE = "unknown_module"
#: The same refusal when every refused module is one of the G1-Mods layer
#: (Aufgabe 592, BF-5 of Bericht 591): the server says `unknown_module`
#: with `"g1mods": true` (`sysex_client.ModsModules`), and the tooltip
#: says what the banner says, `PREVIEW_MODS_MODULE`. A mixed patch stays
#: `UNKNOWN_MODULE`.
MODS_MODULE = "mods_module"
#: Not sent at all either: the patch stores a value the format or the
#: catalog has no room for (Aufgabe 512, B4) - "damaged", in its words.
VALUE_OUT_OF_RANGE = "value_out_of_range"
#: Not sent through NME (Aufgabe 747, S7; F-2 (a) of HALT 747): the patch
#: has G1-Mods modules and NME named an OS for the target port that is not
#: the OS of G1-Mods (`MODS_NO_OS`), or named none (`MODS_UNKNOWN_OS`). The
#: tooltip of each says what the banner says.
MODS_NO_OS = "mods_no_os"
MODS_UNKNOWN_OS = "mods_unknown_os"
REASONS = (REFUSED, NO_ANSWER, CONNECTION_LOST, TIMED_OUT, UNKNOWN_MODULE,
           VALUE_OUT_OF_RANGE, MODS_MODULE, MODS_NO_OS, MODS_UNKNOWN_OS)


@dataclass(frozen=True)
class Light:
    """What one row shows: whose it is, which colour, and what for.

    `key` identifies the row (the window uses `PatchRow.file_id`, never
    the name - duplicates share a name). `slot` is the slot the request
    went to, kept here because the chosen slot may change while it runs
    (at the slot buttons; the slot box up to Aufgabe 527) and the green
    sentence must name the slot the patch is in, not the one chosen
    since.
    """

    key: object
    name: str
    slot: int
    state: str
    started: float
    reason: str | None = None


class PreviewLights:
    """At most one light, and whether it locks.

    `locked` is true while the light is yellow **and** while a given-up
    request is still being ended (`ending`): red is shown from the
    fifteenth second on, but the lock waits until the controller calls
    `ended()`.
    """

    def __init__(self) -> None:
        self._light: Light | None = None
        self._ending = False

    @property
    def light(self) -> Light | None:
        return self._light

    @property
    def ending(self) -> bool:
        return self._ending

    @property
    def locked(self) -> bool:
        return self._ending or (self._light is not None
                                and self._light.state in YELLOW)

    def state_of(self, key) -> str:
        light = self._light
        if light is None or light.key != key:
            return FREE
        return light.state

    def start(self, key, name: str, slot: int, now: float) -> bool:
        """A click. False - and nothing changes - while locked."""
        if self.locked:
            return False
        self._light = Light(key=key, name=name, slot=slot, state=SENDING,
                            started=now)
        return True

    def tick(self, now: float) -> str | None:
        """Move a yellow light on with the clock. Returns the new state
        when it changed (`UNCONFIRMED`, or `FAILED` with `TIMED_OUT`),
        else None. A `FAILED` from here sets `ending`: the caller ends
        the request and calls `ended()`."""
        light = self._light
        if light is None or light.state not in YELLOW:
            return None
        waited = now - light.started
        if waited >= GIVE_UP_AFTER_S:
            self._light = Light(light.key, light.name, light.slot, FAILED,
                                light.started, TIMED_OUT)
            self._ending = True
            return FAILED
        if waited >= UNCONFIRMED_AFTER_S and light.state == SENDING:
            self._light = Light(light.key, light.name, light.slot,
                                UNCONFIRMED, light.started)
            return UNCONFIRMED
        return None

    def arrived(self) -> bool:
        """The server has every ACK. Only a yellow light turns green: an
        answer after the fifteenth second belongs to a request already
        given up, and red stays."""
        light = self._light
        if light is None or light.state not in YELLOW:
            return False
        self._light = Light(light.key, light.name, light.slot, ARRIVED,
                            light.started)
        return True

    def failed(self, reason: str | None) -> bool:
        """The request ended without arriving; `reason` one of `REASONS`
        or None. Only a yellow light turns red, for the reason `arrived`
        gives."""
        light = self._light
        if light is None or light.state not in YELLOW:
            return False
        self._light = Light(light.key, light.name, light.slot, FAILED,
                            light.started, reason)
        return True

    def ended(self) -> None:
        """The given-up request is ended; the lock is free again. The red
        stays on its row."""
        self._ending = False

    def clear(self) -> None:
        """Back to no light at all: a disconnect, a port change - what
        the slots hold is then exactly what the window no longer knows."""
        self._light = None
        self._ending = False


def reason_text(reason: str | None) -> str:
    """The words for a reason that follow "did not arrive"; empty for
    none. `TIMED_OUT`, `UNKNOWN_MODULE`, `MODS_MODULE`, `MODS_NO_OS`,
    `MODS_UNKNOWN_OS` and `VALUE_OUT_OF_RANGE` have none: their red says
    "not confirmed" and "not sent" in sentences of their own (Aufgabe 510,
    B3 and B6; Aufgabe 512, B4; Aufgabe 592; Aufgabe 747)."""
    return {
        REFUSED: texts.REASON_REFUSED,
        NO_ANSWER: texts.REASON_NO_ANSWER,
        CONNECTION_LOST: texts.REASON_CONNECTION_LOST,
    }.get(reason, "")


def tooltip_for(light, key, *, playable: bool, connected: bool,
                checking: bool, locked: bool) -> str:
    """What the pointer reads over one row's headphones (Bericht 505, D4).

    `light` is the controller's one light (or None), `key` the row's;
    `playable` whether the row parses. Empty where nothing is said: an
    unreadable row (it never had a tooltip), and while the button checks
    - "not connected" would be wrong then, and the button says it.
    """
    state = FREE
    if light is not None and light.key == key:
        state = light.state
    if state == SENDING:
        return texts.PREVIEW_TIP_SENDING
    if state == UNCONFIRMED:
        return texts.PREVIEW_TIP_UNCONFIRMED
    if not playable:
        return ""
    if not connected:
        return "" if checking else texts.PREVIEW_TIP_OFFLINE
    if locked:
        # While a given-up request is being ended nothing is being sent,
        # and "another patch is being sent" would be false; the button
        # shows `checking…` then anyway (see above).
        yellow = light is not None and light.state in YELLOW
        return texts.PREVIEW_TIP_LOCKED if yellow else ""
    if state == ARRIVED:
        return texts.PREVIEW_TIP_ARRIVED.format(slot=SLOT_NAMES[light.slot])
    if state == FAILED and light.reason == TIMED_OUT:
        return texts.PREVIEW_TIP_NOT_CONFIRMED
    if state == FAILED and light.reason == UNKNOWN_MODULE:
        return texts.PREVIEW_TIP_UNKNOWN_MODULE
    if state == FAILED and light.reason == MODS_MODULE:
        # The banner's sentence, word for word (Aufgabe 592, BF-5 of 591).
        return texts.PREVIEW_MODS_MODULE
    if state == FAILED and light.reason == MODS_NO_OS:
        # The banner's sentence as well (Aufgabe 747, F-2 (a)).
        return texts.PREVIEW_NME_MODS_NO_OS
    if state == FAILED and light.reason == MODS_UNKNOWN_OS:
        return texts.PREVIEW_NME_MODS_UNKNOWN_OS
    if state == FAILED and light.reason == VALUE_OUT_OF_RANGE:
        # No "a click tries again": the same patch is refused again.
        return texts.PREVIEW_TIP_DAMAGED
    if state == FAILED:
        words = reason_text(light.reason)
        return texts.PREVIEW_TIP_FAILED.format(
            reason=f": {words}" if words else ".")
    return texts.PREVIEW_ACTION
