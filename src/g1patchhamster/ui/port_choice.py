"""Whether the remembered MIDI port is still there - and nothing else.

**This module opens nothing and sends nothing.** It takes a name that was
remembered and a list of ports that somebody else read, and says which of
four situations that is. The list is read with `ports.output_ports`, which
asks the backend for its names; no port is opened, so nothing reaches a
device (Aufgabe 165).

**The one negation this file exists for** (Auftrag Abschnitt 126.6): if
the remembered name matches no port, or more than one, **no other port is
taken** - not even when exactly one port exists on the machine. A SysEx
block at a stranger's synthesizer is the damage that rule stands against,
and nobody knows what that instrument does with it. In the code the rule
is that `PortCheck.port` is filled in on **one** branch of
`check_remembered_port` and is `None` on the other three.

## Where the names come from, and why not all of them

Three of the four are `outcomes.py`'s (Aufgabe 160), because Auftrag
Abschnitt 126.3 maps those very strings to the states of the button that
Aufgabe 166 builds, and two names for one condition is the drift that
file was written to end.

`port-ready` is **not** in that catalogue and is deliberately not added to
it: `outcomes.py` says of itself that it names "the cases the four command
line tools can end in", and no tool ends here - a resolved port is where
the interface *starts*. `outcomes.result_line` must go on refusing it, or
a marker could carry a name no reader of a tool's output has an entry for.

## Two stages, because the number belongs to the connection

The name that gets remembered is the whole one rtmidi reports, and its
last piece is a **connection** number and not a device: ALSA hands out
`14` and `16`, rtmidi appends them as ` 14:0` (measured in Aufgabe 166:
`doku/messung-aufgabe166/README.md`, Teil A1). Unplug the interface and
plug it back in and that number may be another one - and the user, who
picked *this interface* and not *this connection*, would have to choose
again.

So the full name is tried first and unchanged, and only when it matches
nothing is the same comparison made once more with the trailing numbers
cut off both sides. **Only when it matches nothing.** An ambiguous full
name does not reach the second stage: cutting a name shorter can only
make it match more, so a name that is already ambiguous stays ambiguous
and the answer is the same refusal either way.

`port-not-unique` is new for the same reason, and it is wider than either
of the catalogue's two: `outcomes.PORT_NAME_DUPLICATED` (two ports called
byte-identically the same) and `outcomes.PORT_NAME_AMBIGUOUS` (the name is
a substring of several) are two different instructions to the user, and
Aufgabe 165 was asked for **four** cases, not five. `matches` carries the
ports that produced the case, so a caller that wants the finer split has
what it needs without this module deciding it can make it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from g1patchhamster import outcomes
from g1patchhamster.midi.ports import (
    AmbiguousPortName,
    Port,
    PortNotFound,
    choose,
)

#: Nothing was ever chosen. The starting state of a fresh installation,
#: and the grey button of Abschnitt 126.2 - the state in which the app
#: cannot guess, because it has nothing to guess from.
NO_PORT_REMEMBERED = outcomes.PORT_UNNAMED

#: Exactly one port carries the remembered name. **The only case that
#: names a port.**
PORT_READY = "port-ready"

#: The remembered name matches nothing that is there now. Re-plug the
#: interface; see `outcomes.py` on why this is red and not yellow.
PORT_MISSING = outcomes.PORT_NOT_FOUND

#: More than one port matches - either byte-identically or as a
#: substring. Refused rather than resolved, exactly as `ports.choose`
#: refuses it.
PORT_NOT_UNIQUE = "port-not-unique"

#: The four, so a caller can check a case against the set rather than
#: against four string literals.
CASES = (NO_PORT_REMEMBERED, PORT_READY, PORT_MISSING, PORT_NOT_UNIQUE)


#: rtmidi's trailing ` <client>:<port>`.
#:
#: **Anchored at the end and nowhere else** - `MIDI 1` and `MIDI 10` end
#: in a number too, and an unanchored pattern would eat into the device
#: name. Measured in Aufgabe 166 over every port name that lies in this
#: tree as data: 33 names, and the three that a real `output_names()` ever
#: produced all carry this ending, while not one of the 28 that end
#: otherwise is something a backend returned - they are ALSA's client and
#: port names taken apart (`Midi Through`, `Timer`, `input`), or test
#: fixtures.
_CONNECTION_NUMBERS = re.compile(r" \d+:\d+$")


def device_name(name: str) -> str:
    """The port name without the connection numbers rtmidi put on it.

    >>> device_name("USB Uno MIDI Interface:USB Uno MIDI Interface MIDI 1 20:0")
    'USB Uno MIDI Interface:USB Uno MIDI Interface MIDI 1'
    >>> device_name("Uno MIDI 1")
    'Uno MIDI 1'
    >>> device_name("MIDI 10")
    'MIDI 10'

    A name without such an ending comes back unchanged, and that is the
    behaviour the second stage rests on: if the assumption about the
    format is ever wrong for some backend, the stage quietly degenerates
    into the exact comparison stage one already made, and answers
    `PORT_MISSING` as before. It cannot invent a match out of a name it
    did not understand.
    """
    return _CONNECTION_NUMBERS.sub("", name)


@dataclass(frozen=True)
class PortCheck:
    """One of `CASES`, and the ports that produced it.

    `port` is the resolved one and is `None` in every case but
    `PORT_READY` - that is where the negation of Abschnitt 126.6 lives, as
    a field that is simply not filled rather than as a check somebody has
    to remember to make.

    `renumbered` says that the port was found by the second stage, so the
    remembered name is out of date and `port.name` is the current one.
    **It is a field and not something the caller works out**, because the
    obvious way to work it out - `port.name != remembered` - is wrong: it
    is true for every abbreviation as well, and an abbreviation is a name
    the user typed and nobody should overwrite. Nothing is written here
    (this module never touches QSettings). The writing was meant for
    Aufgabe 167 and never built - no caller read this field up to Aufgabe
    520 (Bericht 423, W-7); since Aufgabe 521 `cli/gui.port_for_connect`
    reads it and writes the new name, right before a connect.
    """

    case: str
    port: Port | None = None
    matches: tuple[Port, ...] = ()
    renumbered: bool = False


def matching_ports(ports: tuple[Port, ...], wanted: str) -> tuple[Port, ...]:
    """The ports `choose` would have looked at, **for showing, not deciding**.

    The verdict is `choose`'s alone (see `check_remembered_port`); this is
    here so that a message can name the ports that collided. It mirrors
    `choose`'s two stages: a full-name match wins outright, and only when
    there is none does the substring stage apply.

    >>> a = Port(0, "Uno MIDI 1 20:0")
    >>> b = Port(1, "Uno MIDI 2 20:1")
    >>> [p.index for p in matching_ports((a, b), "Uno")]
    [0, 1]
    """
    exact = tuple(port for port in ports if port.name == wanted)
    if exact:
        return exact
    return tuple(port for port in ports if wanted in port.name)


def check_remembered_port(remembered: str,
                          ports: tuple[Port, ...]) -> PortCheck:
    """Which of the four situations the remembered name is in.

    >>> ports = (Port(0, "Midi Through:Midi Through Port-0 14:0"),)
    >>> check_remembered_port("", ports).case
    'port-unnamed'
    >>> check_remembered_port("Through", ports).case
    'port-ready'
    >>> check_remembered_port("Uno", ports).case
    'port-not-found'

    **The rule is `ports.choose`'s and is not restated here.** Calling it
    rather than re-deriving "exact wins, then substring, ambiguity
    refuses" is what keeps the interface and the four command line tools
    agreeing about what a name means; a second copy of the rule is a
    second copy that will drift. `ports.choose` is not touched by Aufgabe
    166 and keeps answering exactly what it always answered.

    What 166 adds is a **second stage after** it, and only after a
    `PortNotFound` from it: the same list once more, compared without the
    connection numbers (`_same_device`). A hit there is still
    `PORT_READY`, but with `renumbered` set, because the port that
    answered has a different full name than the one that was remembered.

    >>> moved = (Port(0, "Midi Through:Midi Through Port-0 15:0"),)
    >>> after = check_remembered_port("Midi Through:Midi Through Port-0 14:0",
    ...                               moved)
    >>> after.case, after.renumbered, after.port.name
    ('port-ready', True, 'Midi Through:Midi Through Port-0 15:0')

    The empty name is caught before `choose` sees it, because `choose`
    answers it with `PortNotFound` - correct for a tool that was given no
    `--port`, but here it would put "you have never chosen one" and "the
    one you chose is gone" into the same case, and those are different
    sentences to a user.

    Nothing is opened and nothing is sent: `ports` is a list of names the
    caller already has.
    """
    if not remembered or not remembered.strip():
        return PortCheck(NO_PORT_REMEMBERED)

    try:
        found = choose(ports, remembered)
    except AmbiguousPortName:
        # **No port is taken here** (Abschnitt 126.6). Not the first of the
        # matches, not the lowest index - and not the only port on the
        # machine either, which is the tempting one, because "there is
        # only one anyway" is exactly how a block ends up at a stranger's
        # instrument.
        return PortCheck(PORT_NOT_UNIQUE,
                         matches=matching_ports(ports, remembered))
    except PortNotFound:
        # **Stage two, and only from here.** The full name found nothing;
        # the same list is asked once more without the connection numbers.
        # `AmbiguousPortName` above does *not* come here - see the module
        # docstring.
        return _same_device(remembered, ports)

    return PortCheck(PORT_READY, port=found, matches=(found,))


def require_remembered_port(remembered: str,
                            ports: tuple[Port, ...]) -> PortCheck:
    """`check_remembered_port`, for a caller that must have a port or stop.

    **The one rule for every place that connects** (Aufgabe 521, B1): the
    start of the window, the click on red and the pre-listen server all
    resolve the remembered name through `check_remembered_port` - the
    whole name, then a substring as `ports.choose` takes it, then the
    same device under other connection numbers. Up to Aufgabe 520 only
    the start took the third step, and the server, which is where the
    bytes go, refused what the button had just shown as found (Bericht
    423, W-7; on 2026-10-22 `... 24:0` remembered, the mioXC on `28:0`).

    Returns the check when it names a port - `renumbered` tells the
    caller that the name it holds is out of date. Every other case
    raises, as `choose` does, and with `choose`'s own sentence where it
    has one:

    >>> moved = (Port(0, "mioXC MIDI 1 28:0"), Port(1, "Uno MIDI 1 24:0"))
    >>> require_remembered_port("mioXC MIDI 1 24:0", moved).port.name
    'mioXC MIDI 1 28:0'
    >>> require_remembered_port("Scarlett", moved)
    Traceback (most recent call last):
    ...
    g1patchhamster.midi.ports.PortNotFound: no port matches 'Scarlett'; available: 'mioXC MIDI 1 28:0', 'Uno MIDI 1 24:0'

    **No port is taken on a refusal** (Abschnitt 126.6) - the exception
    is the whole answer, there is no fallback behind it.
    """
    check = check_remembered_port(remembered, ports)
    if check.case == PORT_READY:
        return check
    if check.case == PORT_NOT_UNIQUE and check.matches \
            and all(remembered not in port.name for port in check.matches):
        # Ambiguous only in stage two: two ports of the same device, the
        # remembered numbers on neither. `choose` would call that "not
        # found", which hides the reason nothing was taken.
        listing = ", ".join(repr(port.name) for port in check.matches)
        raise AmbiguousPortName(
            f"{remembered!r} matches no port, and {len(check.matches)} ports "
            f"differ from it only in the connection numbers: {listing}")
    # Stage one refused, or nothing was remembered: `choose` says why in
    # its own words, and raises exactly what it raised inside the check.
    choose(ports, remembered)
    raise AssertionError(  # pragma: no cover - `choose` raised above
        f"{check.case} for {remembered!r} without a refusal from choose")


def _same_device(remembered: str, ports: tuple[Port, ...]) -> PortCheck:
    """Stage two: the same device, whatever it was plugged into.

    Equality of the shortened names, not substring. Stage one already did
    the substring search over the full names and found nothing, and a
    second, wider search is a second way to guess - which is the one thing
    this module does not do.

    >>> remembered = "Uno MIDI 1 20:0"
    >>> _same_device(remembered, (Port(0, "Uno MIDI 1 24:0"),)).case
    'port-ready'
    >>> _same_device(remembered, (Port(0, "Uno MIDI 1 24:0"),)).renumbered
    True
    """
    wanted = device_name(remembered)
    same = tuple(port for port in ports if device_name(port.name) == wanted)

    if len(same) == 1:
        # The one branch of stage two that names a port, and it says so:
        # `renumbered` is what tells a caller the stored name is stale.
        return PortCheck(PORT_READY, port=same[0], matches=same,
                         renumbered=True)
    if not same:
        # Same refusal as before stage two existed: `ports` may hold
        # exactly one entry and it is still not taken.
        return PortCheck(PORT_MISSING)
    # **The negation of Abschnitt 126.6, for stage two** - and this is the
    # place stage two makes reachable in the first place: two identical
    # interfaces differ only in their connection numbers, so cutting those
    # off is exactly what makes them collide. `port` stays unfilled. Not
    # the lowest number, not the first in the list, not "the one that fits
    # best" - there is no such thing here, they are the same name.
    return PortCheck(PORT_NOT_UNIQUE, matches=same)
