"""The connect button: a mirror of the pre-listen client, and its trigger.

**Since Aufgabe 219 this widget runs nothing itself.** Up to Aufgabe 218
a press started `probe_iam` in a `QProcess` of its own - an independent
witness that answered a question the window was not asking: it probed a
*fresh* connection while every patch travels over the *client's*. The
Auftraggeber saw the consequence at the device (Auftrag Abschnitt 129.9):
the button stayed grey while the server was audibly sending, because
button and server were two processes that did not know each other.

The decision of 2026-09-06 (E1, way (b) of 129.9): **the button mirrors
the client.** `SysExClient` announces its three moments - cold start,
ready, gone - and the window hands them to this widget through queued
signals. Green now means "*this* client has a ready server", which is
the claim a user acts on when they press play. The price, named in the
Bericht of Aufgabe 217: the button stops being an independent witness -
it believes the client.

What left with the child process: the `QProcess`, both deadlines
(`KILL_AFTER_MS`, `TERMINATE_GRACE_MS`), `PROBE_ARGUMENTS`, the
throwaway `--out-dir`, the marker-reading rule and the three endings
(`state_for`, `ending_for`, `ProbeReport`), and `stop_and_wait` - the
shutdown step now ends the *server* instead (`ui/shutdown.py`).
`cli/probe_iam.py` itself stays untouched as the terminal measuring
tool; nothing in the running window calls it any more.

## Since Aufgabe 528: four words, and the interface in the display

The Auftraggeber decided on 2026-10-23 (Bericht 527, F-9 (a)) that the
button says only what a press does or what went wrong, and that the
interface and the firmware stand in line 2 of the G1 display beside it
(`ui/g1_panel.py`):

    grey    connect          nothing chosen, chosen and never checked,
                             or deliberately disconnected
    grey    checking…        a connect or disconnect runs
    green   connected        connected; a press frees the line, as before
                             (`disconnect` from 528 to 529)
    red     not connected    a connect failed, the slot names did not
                             come, or the server was lost mid-life

The words stay English (2026-08-30). `face_for` builds what the display
shows on green - `mioXC · NM v3.03`, `G1 Emu · NM v3.03`, `Animatek NME ·
Port 2` - by the rules that built the green caption up to 527, and since
Aufgabe 592 `mioXC · G1-Mods v3.09` for the OS of G1-Mods (`MODS_FIRMWARE`),
and since Aufgabe 750 `NME 3 · NM v3.03` when NME names the OS of its port
(`NME_GREEN_NAME`); the grey faces name
no interface any more. **Green is a request now**, like grey: the rule of
Auftrag Abschnitt 126.2, "the caption is a statement of state", holds
for red alone, and the display carries the state. The width stays that
of the widest caption (`sizeHint`), so the display and the slot buttons
before the button do not move when it changes.

**Since Aufgabe 530 green says `connected` again** (B4, Auftraggeber
2026-10-23; it changes F-9 (a) for green alone): from 528 to 529 it said
`disconnect`, what a press does. A press still frees the line, and the
tooltip on green says so (`MainWindow._show_connect_tooltip`). So green
is a statement of state once more, as red is.

**Since Aufgabe 534 the two waiting greys say `disconnected`** (P1,
Auftraggeber 2026-10-24): up to 533 they said `connect`, what a press
does. Now every face but `checking…` is a statement of state, and the
tooltip on both greys says what a press does - "Klicken zum Verbinden"
(`MainWindow._show_connect_tooltip`), as on green "Klicken zum Trennen".
Since 534:

    grey    disconnected     nothing chosen, chosen and never checked,
                             or deliberately disconnected
    grey    checking…        a connect or disconnect runs
    green   connected        connected; a press frees the line
    red     not connected    a connect failed, the slot names did not
                             come, or the server was lost mid-life

**Since Aufgabe 553 a blue `connect` wherever a press connects** (V2 of
Bericht 552, F1 (a) and F2 (a), Auftraggeber 2026-10-26): chosen and never
connected, and deliberately disconnected, look alike - a press does the
same on both - and grey `disconnected` is left to the one face where a
press opens the port dialog. That replaces 534 P1 and E3 of 2026-09-06
("disconnected is grey") for those two; the history stays in line 2 of
the display (`mioXC` against `mioXC · getrennt`). Since 553:

    grey    disconnected     nothing chosen; a press opens the dialog
    blue    connect          chosen and never connected, or deliberately
                             disconnected; a press connects
    grey    checking…        a connect or disconnect runs
    green   connected        connected; a press frees the line
    red     not connected    a connect failed, the slot names did not
                             come, or the server was lost mid-life

The five states stay: the face is read off the state *and* the port
(`look_for`), because "chosen and never connected" and "nothing chosen"
are one state, `NO_PORT`, told apart by the port alone - as they always
were for the press (`_on_clicked`).

## Since Aufgabe 554: grey after a disconnect, and the arrow

**After a deliberate disconnect the button is grey `disconnected` again**
(V1 of Bericht 552, B.1, for that one face; the Auftraggeber after the
device run of 2026-10-26). Blue `connect` stays for a port chosen or
remembered and never connected - a face of its own now, `CHOSEN`. A press
on grey after a disconnect still connects (a port is chosen), and the
tooltip says so, as on blue. Since 554:

    grey    disconnected     nothing chosen; a press opens the dialog
    blue    connect          chosen and never connected; a press connects
    grey    checking…        a connect or disconnect runs
    green   connected        connected; a press frees the line
    grey    disconnected     deliberately disconnected; a press connects
    red     not connected    a connect failed, the slot names did not
                             come, or the server was lost mid-life

**An arrow ▾ at the right of the button** (way a of Aufgabentext 554): a
click area of its own, painted in the face's colour behind a thin line,
that asks for the port dialog (`port_requested`) - in every face but
`checking…`. A first user did not see that the port is chosen here: up to
553 only the right click opened the dialog, and only red's tooltip named
it. The right click stays (the window's), the rest of the button does what
it did. From the keyboard **F4 and Alt+Down**, the keys `QComboBox` opens
its list with: the arrow is part of this one widget and gets no tab stop of
its own, as Qt's own split button (`QToolButton`, `MenuButtonPopup`) gives
its arrow none - and that one has no key for it at all (measured,
`doku/messung-aufgabe554/b-tasten-rohausgabe.txt`).

The sections below are the history of the captions up to Aufgabe 527.

## Five states, of which three are grey

The Auftraggeber decided on 2026-08-30 on three colours and few states
(Auftrag Abschnitt 127.1), on 2026-09-06 added one row (E3), on
2026-10-09 rewrote the captions (Aufgabe 422, B.1), and later the same
day gave red its own word back and green the interface (Aufgabe 424,
E9 and E11), and in the evening the greys a small `connect` and the
interface too (Aufgabe 427, P3); on 2026-10-16 the parts of a face got
the middle dot and `checking…` its ellipsis (Aufgabe 473, E1 and E2).
Up to Aufgabe 527:

    grey    connect                        nothing chosen
    grey    connect · mioXC                chosen and never checked
    grey    checking…                      a connect or disconnect runs
    green   connected · mioXC · NM v3.03   both checks carry: the
                                           interface by its short name
                                           (`interface_name`), and the
                                           *measured* firmware, written
                                           as the G1 writes it: V3.03
    green   connected · G1 Emu             the same, over the port of
                                           the G1-Emu emulator
    red     not connected                  a connect failed, the slot
                                           names did not come, or the
                                           server was lost mid-life
    grey    connect · mioXC                deliberately disconnected (E3)

**The parts of a face are separated by ` · `** (Aufgabe 473, E1,
Auftraggeber 2026-10-16) - the middle dot U+00B7 with a space on either
side, the separator `PREVIEW_SLOT_FREE` used beside the slot box up to
Aufgabe 527, and line 2 of the display uses since 528 - and
the grey that waits for an answer ends in the ellipsis U+2026 (E2). Up
to Aufgabe 472 the parts stood behind ` - ` and the grey said
`checking...`.

**The two greys that wait for a press say `connect`** (Aufgabe 422,
small since 427), in both languages - the button names what a press is
for - **and with an interface chosen they name it** (`connect ·
mioXC`, Aufgabe 427, P3; `connect · G1 Emu` over the emulator), cut by
green's rule. **Red says `not connected` again since Aufgabe 424**
(E11): from 422 to 423 it said `Connect` too, and only the colour told
red from grey. The rule of Auftrag Abschnitt 126.2, "the caption is a
statement of state, never a request", holds for green and red; for the
greys the Auftraggeber chose the request (2026-10-09). Up to Aufgabe
421 the grey face named the chosen interface (Aufgabe 179, E3), `MIDI`
stood where none was chosen (Aufgabe 250), and disconnected read
`disconnected`; from 422 to 426 every grey said `Connect` and named
nothing.

**Green means both checks carried** (E1 of Aufgabe 250): the detection,
and the four slot names the same press reads. The names are what proves
the line carries in both directions, so their absence is red and not a
quieter shade of green (E2; `ui/preview._ConnectJob` holds the rule).

`disconnected` is grey and not a fourth colour, by the Auftraggeber's
reasoning: technically, disconnected *is* never-connected - no server,
no pre-listen, no ALSA clients held - and only the history differs,
which is what the caption carries.

**The green caption carries the measured firmware** (E1/B2; W3 of
Aufgabe 217 found the old "v3.3" to be a constant in the source). When
the detection heard no `IAm` - the server can be ready on the idle
stream alone - the firmware is `None` and the face says
`connected · mioXC`, with no stand-in number: `None`, never 0, never an
invented version (the rule `detect.IAmAnswer` states).

**And since Aufgabe 424 it names the interface** (E9): which of the
interfaces on the machine the G1 hangs off is the one thing a green
button could not tell until then - on 2026-10-09 the mioXC, the Uno and
the AudioBox were all plugged in. "Nord Modular" became "NM" in the
same decision, to keep the face short.

## The press (E2, Variante A)

    blue: with a port, disconnected ->  connect_requested
    green                           ->  disconnect_requested
    red                             ->  nothing here: the window's own
                                        `clicked` slot decides - it
                                        calls `reconnect()` when the
                                        remembered interface is there,
                                        and opens the port dialog when
                                        it is not (Aufgabe 427, P1)
    checking, or no port            ->  nothing

**Red asks for nothing by itself since Aufgabe 260** (Auftraggeber,
2026-09-16): up to Aufgabe 426 a left click on the failed face always
opened the interface dialog. **Since Aufgabe 427** (P1, Auftraggeber
2026-10-09) the window first looks whether the remembered interface is
on the machine: if it is, the click connects again (`reconnect`), and
only if it is missing does the dialog open. The look needs the port
list, and this widget reads none (below), so red stays a refusal *here*
and the window's branch decides. The right-click way did not move; the
caption, `not connected` at the time of 260, was `Connect` from Aufgabe
422 to 423 and is `not connected` again since 424.

The widget only *asks*; the window queues the actual work on the
preview worker thread and calls `show_checking()` when it takes the
request. Disconnecting must not run here: `SysExClient.close()` takes
the client's lock and can hang behind a running transfer for up to 30 s
plus the ending ladder - on the GUI thread that would be the frozen
window `ui/preview.py` exists to prevent.

A press on green *disconnects* rather than re-checking: the state is
mirrored continuously, so a "check again" press has nothing left to
find out, and the Auftraggeber wants a way to free the line before
switching to NME - ALSA does not lock (Aufgabe 167), two programs may
send at once, and a running server holds its clients of the 64 until
its process ends.

## What this widget does not do

It reads no settings and opens no dialog: the name is handed in with
`set_port`, and without a name the state is grey (both unchanged from
Aufgabe 170/171). It opens no MIDI port and starts no process - the
four ALSA clients belong to the server, which is the client's child.

## The colours, and the rule they sit next to

Unchanged from Aufgabe 170, measured there with `theme.contrast_ratio`
and `theme.oklab_distance`: the green `READY` is the one colour this
file adds to the palette (oklch(0.70 0.14 149)); the red is
`theme.SELECTED` itself and the grey is `theme.UNDETERMINED_TEXT`. The
constants live here and not in `theme.py` because moving that rule is
the Auftraggeber's decision and not this task's. Up to Aufgabe 552
`disconnected` painted exactly like the other greys - E3 made it the same
state of the world with a different history; since 553 it is blue
(`CONNECT_BLUE`, beside `READY` by the same rule), and so is a chosen
port never connected.

**From Aufgabe 422 to 423 three states shared one caption** (`Connect`),
so grey and red were told apart by colour alone - the dot, the fill and
the border - which gave up, for red, the rule `pills.py` states for
colour-blind readers (text before colour). Since Aufgabe 424 (E11) red
says `not connected` and the rule holds for it again; only the two
greys that both wait for a press - never checked, and disconnected -
share a caption (`connect`, with the interface when one is chosen,
since Aufgabe 427), and they are the same state of the world (E3).
"""

from __future__ import annotations

import re

from PySide6.QtCore import QEvent, QPointF, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QPushButton, QToolTip

from g1patchhamster.modules import catalog
from g1patchhamster.ui import theme

# --- the states -------------------------------------------------------

#: Nothing chosen, or chosen and never connected. **One state for both**,
#: by the Auftraggeber's decision of 2026-08-30 - see the caption.
NO_PORT = "no-port"

#: A connect or disconnect is in flight. The button takes no second
#: press in this state.
CHECKING = "checking"

#: The client reported a ready server. Nothing else reaches this.
CONNECTED = "connected"

#: A connect failed, or a server this side was talking to was lost.
NOT_CONNECTED = "not-connected"

#: Deliberately disconnected (E3, 2026-09-06). Technically the same
#: world as `NO_PORT`-with-a-name - no server, nothing held - and the
#: caption carries the one difference, the history.
DISCONNECTED = "disconnected"

#: The five, so a caller can check against the set rather than against
#: five string literals - as `port_choice.CASES` does for its own four.
STATES = (NO_PORT, CHECKING, CONNECTED, NOT_CONNECTED, DISCONNECTED)

#: A port chosen or remembered and never connected (Aufgabe 554): not a
#: state - it is `NO_PORT` with a port - but a face of its own, blue
#: `connect`, since `DISCONNECTED` went back to grey. In Aufgabe 553 it
#: wore `DISCONNECTED`'s face, which was blue then.
CHOSEN = "chosen"

#: Every face the button can wear (`look_for`): the five states and
#: `CHOSEN`. The captions and the colours are keyed by face.
LOOKS = STATES + (CHOSEN,)

#: **English in both languages, by the Auftraggeber's decision of
#: 2026-08-30, confirmed for the new captions on 2026-10-09** (Aufgabe
#: 422, B.1), and therefore not in `texts_de`/`texts_en`: those two
#: tables carry one string per language, and putting the same English
#: word in both would be a forgotten translation by the measure
#: `test_texts.py` applies. The tooltip beside it *is* translated and
#: lives in the tables (`CONNECT_BUTTON_TOOLTIP_*`, Aufgabe 422, B.2).
#:
#: **One word per state since Aufgabe 528** (F-9 (a), Auftraggeber
#: 2026-10-23): no interface and no firmware on the button any more - they
#: are line 2 of the display (`face_for`).
#:
#: `connect` for the states that wait for a press: nothing chosen, chosen
#: and never checked (both `NO_PORT`), and disconnected - **small since
#: Aufgabe 427** (P3, Auftraggeber 2026-10-09; `Connect` from 422 to 426).
#: From 427 to 527 a chosen interface stood behind it (`connect · mioXC`).
#: Red says `not connected` (Aufgabe 424, E11; `Connect` from 422 to 423).
#: Green says `connected` since Aufgabe 530 (B4), and a press on it frees
#: the line as before; from 528 to 529 `disconnect`, what its press does,
#: in `DISCONNECT_WORD`, which went with it; up to 527 `connected · mioXC
#: · NM v3.03`.
#:
#: **`disconnected` since Aufgabe 534** (P1, Auftraggeber 2026-10-24) for
#: the states that wait for a press - what the grey of E3 said up to 421 -
#: in `DISCONNECTED_WORD`; from 427 to 533 `connect`, in `CONNECT_WORD`,
#: which went with it.
#:
#: **Since Aufgabe 553 `connect` again, in blue, wherever a press connects**
#: (V2 of Bericht 552, F1 (a), Auftraggeber 2026-10-26): chosen and never
#: connected, and disconnected. `disconnected` stays for nothing chosen.
#:
#: **Since Aufgabe 554 `disconnected` again after a deliberate disconnect**
#: (V1 of Bericht 552 for that face): `connect` is left to a port chosen
#: and never connected, the face `CHOSEN`. The table is keyed by face
#: (`look_for`); in 553 `DISCONNECTED` carried the `connect` both shared.
DISCONNECTED_WORD = "disconnected"
CONNECT_WORD = "connect"

CAPTIONS = {
    NO_PORT: DISCONNECTED_WORD,
    CHECKING: "checking…",
    CONNECTED: "connected",
    NOT_CONNECTED: "not connected",
    DISCONNECTED: DISCONNECTED_WORD,
    CHOSEN: CONNECT_WORD,
}

#: Line 2 of the display on green, with the interface and the firmware the
#: detection heard: `mioXC · NM v3.03` - the green caption of Aufgabe 424
#: (E9) without its `connected · `, which the display does not need. "NM"
#: for the "Nord Modular" of 2026-08-30, to keep the face short; the number
#: behind the v is the instrument's own answer (W3 of Aufgabe 217).
FACE_WITH_FIRMWARE = "{name} · NM v{firmware}"

#: The firmware without an interface name. Not reached from the window,
#: which connects only with a port set; here so that an empty name never
#: produces ` · NM v3.03`.
FACE_FIRMWARE_ONLY = "NM v{firmware}"

#: The firmware the OS of G1-Mods answers with in its `IAm` (Aufgabe 592).
#: **Defined in `modules/catalog.py` since Aufgabe 747** (F-3 (a)), where the
#: way through NME reads it as well (S7) - the one place stays one place;
#: here it is only imported. The way through NME still shows no firmware
#: (747 F-4 (b): its own task after the device run).
MODS_FIRMWARE = catalog.MODS_FIRMWARE

#: Line 2 on green for that OS - `mioXC · G1-Mods v3.09`, `G1 Emu ·
#: G1-Mods v3.09` - and the same without a name: "G1-Mods" in place of
#: "NM", the number behind the v still the instrument's own answer. Cut
#: like the others in the display: the name before the first ` · `, the
#: version whole (`g1_panel.fit_parts`).
FACE_MODS_WITH_FIRMWARE = "{name} · G1-Mods v{firmware}"
FACE_MODS_FIRMWARE_ONLY = "G1-Mods v{firmware}"

#: What `interface_name` takes off the front and the back of an ALSA
#: client name (Aufgabe 424, E9, the Auftraggeber's list). Exact and
#: case-sensitive, as ALSA writes them: `USB Uno MIDI Interface` -> `Uno`,
#: `Scarlett 2i4 USB` -> `Scarlett 2i4`.
NAME_PREFIXES = ("USB ",)
NAME_SUFFIXES = (" MIDI Interface", " USB")

#: Longest short name shown whole (E9: "erst ab mehr als 20 Zeichen
#: kürzen"). A longer one keeps its first `NAME_LIMIT - 1` characters and
#: gets `NAME_CUT_MARK`, so it is never longer than this.
NAME_LIMIT = 20
NAME_CUT_MARK = "…"

#: How the faces name the G1-Emu emulator, in place of an interface (Aufgabe
#: 422, B.1): the emulator answers like the G1 it runs - `IAm` with the
#: firmware of its ROM, 3.03 in the measurement of 2026-09-22, 3.09 with the
#: G1-Mods OS on 2026-10-31 (Bericht 592, A) - so the answer cannot tell the
#: two apart; the port name can (`is_emulator_port`). Up to Aufgabe 527 the
#: captions `connected · G1 Emu` and, grey, `connect · G1 Emu` (427, A.2).
#: **Since Aufgabe 592 with the firmware behind it** on green, like an
#: interface (`G1 Emu · NM v3.03`); from 422 to 591 without.
EMULATOR_NAME = "G1 Emu"

#: What the G1-Emu emulator puts into the name of every MIDI port it
#: creates (its source, `~/src/G1-Emu`, read for Aufgabe 422): the ALSA
#: client `G1-Emu` of the standalone (`app/g1run.cpp`, `alsamidi.h`) -
#: measured as `G1-Emu:PC Port 128:0` and `G1-Emu:MIDI 128:1` on
#: 2026-09-22 (`doku/messung-g1emu-2026-09-22/`) -, and the port name
#: `G1-Emu PC Port` of the plugin's virtual port (`app/jucemidi.h`) in the
#: ALSA client `JUCE` of the host - measured in Bitwig as `JUCE:G1-Emu PC
#: Port 128:2` out and `…128:1` in on 2026-11-01 (Bericht 603, A1). A
#: second plugin instance names its port `G1-Emu 2 PC Port`
#: (`app/plugin/Processor.cpp`, `pcPortClient`, the front part of the port
#: name, not a client), so presumably `JUCE:G1-Emu 2 PC Port 128:N` -
#: not measured. Up to Aufgabe 604 this comment took `G1-Emu 2` for a
#: client and cited Bericht 414, B52 for the measurement (Bericht 603,
#: BF-2 and W-1).
EMULATOR_MARK = "G1-Emu"

#: How the faces name the way through Animatek NME (Aufgabe 509, B2): its
#: name and the NME port, `Animatek NME · Port 2` - in line 2 of the
#: display since Aufgabe 528, on the button behind `connect · ` and
#: `connected · ` up to 527. "Port" in both languages, as NME's MIDI Setup
#: says it (Bericht 505, D). The window hands this in through `set_port`
#: like an interface name (`nme_port_name`); no ALSA port is called so.
#: **Without a port since Aufgabe 539** when none was chosen: the port is
#: found from NME's events, and the display adds the one found (F3).
NME_NAME = "Animatek NME"
NME_FACE = NME_NAME + " · Port {port}"

#: **The green face with an OS since Aufgabe 750** (answer of the
#: Auftraggeber to HALT 750, F-3 (c), 2026-11-28): the short name and the
#: port, `NME 3`, before the firmware as an interface's name stands before
#: it - `NME 3 · NM v3.03`, `NME 3 · G1-Mods v3.09`, whole at 24 characters
#: (`g1_panel.DISPLAY_CHARS`; `Animatek NME · Port 3 · G1-Mods v3.09` would
#: have lost the name to the cut). **Only there:** grey, red and green
#: without a version keep `Animatek NME · Port 3`.
NME_GREEN_NAME = "NME {port}"


def nme_port_name(port: int) -> str:
    """What the button is given for NME port `port` - or for none, 0.

    >>> nme_port_name(2)
    'Animatek NME · Port 2'
    >>> nme_port_name(0)
    'Animatek NME'
    """
    return NME_FACE.format(port=port) if port else NME_NAME


def is_nme_port(port: str) -> bool:
    """Whether the button's port is the way through NME.

    >>> is_nme_port(nme_port_name(2))
    True
    >>> is_nme_port(nme_port_name(0))
    True
    >>> is_nme_port("mioXC:mioXC MIDI 1 16:0")
    False
    """
    return port == NME_NAME or port.startswith(NME_NAME + " · ")


def nme_port_number(port: str) -> int:
    """The NME port a face of `nme_port_name` names, or 0 (Aufgabe 750).

    >>> nme_port_number(nme_port_name(3))
    3
    >>> nme_port_number(nme_port_name(0))
    0
    >>> nme_port_number("mioXC:mioXC MIDI 1 16:0")
    0
    """
    prefix = NME_FACE.format(port="")
    number = port[len(prefix):] if port.startswith(prefix) else ""
    return int(number) if number.isdigit() else 0


def is_emulator_port(port: str) -> bool:
    """Whether a port name belongs to the G1-Emu emulator.

    >>> is_emulator_port("G1-Emu:PC Port 128:0")
    True
    >>> is_emulator_port("USB Uno MIDI Interface:USB Uno MIDI Interface MIDI 1 20:0")
    False
    >>> is_emulator_port("")
    False

    **Why the name is enough to be sure.** A G1 has no USB of its own: a
    computer reaches it only through a MIDI interface, and the port name
    is that interface's (`USB Uno MIDI Interface`, `mioXC`, ...). The name
    `G1-Emu` is written by the emulator itself into the ALSA client or
    the virtual port it opens, so a port carrying it leads to the
    emulator and never to an instrument. The one way to be wrong is an
    interface somebody has renamed to `G1-Emu` - outside of what this
    program can or should guard against. Case-sensitive, as the
    emulator writes it.
    """
    return EMULATOR_MARK in port


#: The ` 16:0` that RtMidi puts behind every ALSA port name - client and
#: port number, written by `MidiOutAlsa::getPortName` after a space.
_NUMBERS = re.compile(r"\s+\d+:\d+$")


def client_name(port: str) -> str:
    """The ALSA client half of a port name as RtMidi writes it.

    >>> client_name("mioXC:mioXC MIDI 1 16:0")
    'mioXC'
    >>> client_name("USB Uno MIDI Interface:USB Uno MIDI Interface MIDI 1 20:0")
    'USB Uno MIDI Interface'
    >>> client_name("Uno")
    'Uno'

    The name is `<client>:<port> <client number>:<port number>` - the
    shape of every name `ports.output_ports` hands out on Linux, and so of
    every name the button is given (`set_port`, from the port dialog or
    the remembered one). The numbers come off the end, and the client is
    what stands before the first colon. **A client name with a colon of
    its own would be cut at it**: nothing on this machine is called so,
    and ALSA has no other separator to go by. A name without a colon -
    a test's `Uno` - is its own client.
    """
    return _NUMBERS.sub("", port.strip()).partition(":")[0].strip()


def interface_name(port: str) -> str:
    """The interface as the green face named it (Aufgabe 424, E9), and as
    line 2 of the display names it since Aufgabe 528 (`face_for`).

    >>> interface_name("mioXC:mioXC MIDI 1 16:0")
    'mioXC'
    >>> interface_name("USB Uno MIDI Interface:USB Uno MIDI Interface MIDI 1 20:0")
    'Uno'
    >>> interface_name("Scarlett 2i4 USB:Scarlett 2i4 USB MIDI 1 24:0")
    'Scarlett 2i4'
    >>> interface_name("AudioBox 1818 VSL:AudioBox 1818 VSL MIDI 1 28:0")
    'AudioBox 1818 VSL'

    The ALSA client name (`client_name`) with `NAME_PREFIXES` taken off
    the front and `NAME_SUFFIXES` off the back, as long as any of them
    still fits and something is left behind - so `USB Uno MIDI Interface`
    loses both ends. Then, **only above `NAME_LIMIT` characters**, cut to
    `NAME_LIMIT - 1` with `NAME_CUT_MARK` behind, the cut's trailing space
    dropped first: `Focusrite Scarlett 18i20 USB` reads `Focusrite
    Scarlett…`. The rule for the cut is a proposal (Bericht 424, F.2).

    A plain function, like `caption_for`: what the face will say can be
    read without a display.
    """
    name = client_name(port)
    shortened = True
    while shortened:
        shortened = False
        for prefix in NAME_PREFIXES:
            if name.startswith(prefix) and len(name) > len(prefix):
                name, shortened = name[len(prefix):].strip(), True
        for suffix in NAME_SUFFIXES:
            if name.endswith(suffix) and len(name) > len(suffix):
                name, shortened = name[:-len(suffix)].strip(), True
    if len(name) > NAME_LIMIT:
        name = name[:NAME_LIMIT - 1].rstrip() + NAME_CUT_MARK
    return name


def look_for(state: str, port: str = "") -> str:
    """The face the button wears, one of `LOOKS` (Aufgabe 553; 554).

    >>> look_for(NO_PORT)
    'no-port'
    >>> look_for(NO_PORT, "mioXC:mioXC MIDI 1 16:0")
    'chosen'
    >>> look_for(DISCONNECTED, "mioXC:mioXC MIDI 1 16:0")
    'disconnected'
    >>> look_for(DISCONNECTED)
    'no-port'
    >>> look_for(CONNECTED, "mioXC:mioXC MIDI 1 16:0")
    'connected'

    `NO_PORT` with a port chosen - chosen and never connected - wears
    `CHOSEN`, blue `connect`. `DISCONNECTED` with a port wears its own
    face, grey `disconnected` since Aufgabe 554 (in 553 it shared blue
    `connect` with `CHOSEN`). Without a port both look like `NO_PORT`,
    grey `disconnected`: a press connects nothing there (`_on_clicked`),
    and the window opens the dialog - the window disconnects only a port
    it connected, so a `DISCONNECTED` without one is a widget's case
    alone. Every other state wears its own face. The port is read for
    *whether* one is chosen, never for its name (F-9 (a) of 527).
    """
    if not port.strip() and state in (NO_PORT, DISCONNECTED):
        return NO_PORT
    if state == NO_PORT:
        return CHOSEN
    return state


def caption_for(state: str, port: str = "") -> str:
    """What the face reads in one state, with `port` chosen or none.

    >>> caption_for(NO_PORT)
    'disconnected'
    >>> caption_for(NO_PORT, "mioXC:mioXC MIDI 1 16:0")
    'connect'
    >>> caption_for(DISCONNECTED, "mioXC:mioXC MIDI 1 16:0")
    'disconnected'
    >>> caption_for(CONNECTED)
    'connected'
    >>> caption_for(NOT_CONNECTED)
    'not connected'

    **Since Aufgabe 528 no state reads the port's name or the firmware**
    (F-9 (a)): they are `face_for`'s, for the display. Up to 527 green
    named the interface and the firmware (since 424, E9) and the two
    waiting greys the interface (since 427, P3), and this function took
    the port and the firmware to build them. **Since Aufgabe 553 it takes
    the port again, for whether one is chosen** (`look_for`).

    A plain function for the same reason it always was: what the button
    decides can be read without a display.
    """
    return CAPTIONS[look_for(state, port)]


def face_for(port: str, firmware: str | None = None) -> str:
    """What line 2 of the display says on green (Aufgabe 528, F-1 (a)).

    >>> face_for("mioXC:mioXC MIDI 1 16:0", firmware="3.03")
    'mioXC · NM v3.03'
    >>> face_for("mioXC:mioXC MIDI 1 16:0")
    'mioXC'
    >>> face_for("USB Uno MIDI Interface:USB Uno MIDI 1 16:0", "3.03")
    'Uno · NM v3.03'
    >>> face_for("G1-Emu:PC Port 128:0", firmware="3.03")
    'G1 Emu · NM v3.03'
    >>> face_for("G1-Emu:PC Port 128:0")
    'G1 Emu'
    >>> face_for(nme_port_name(2))
    'Animatek NME · Port 2'

    The OS of G1-Mods (`MODS_FIRMWARE`, Aufgabe 592) - over an interface,
    over the emulator, and without a name:

    >>> face_for("mioXC:mioXC MIDI 1 16:0", firmware="3.09")
    'mioXC · G1-Mods v3.09'
    >>> face_for("G1-Emu:PC Port 128:0", firmware="3.09")
    'G1 Emu · G1-Mods v3.09'
    >>> face_for("", firmware="3.09")
    'G1-Mods v3.09'

    The way through NME with the OS NME names for its port (Aufgabe 750,
    F-3 (c); up to 749 `Animatek NME · Port 2` whatever the firmware) - and
    without a port never a version:

    >>> face_for(nme_port_name(2), firmware="3.09")
    'NME 2 · G1-Mods v3.09'
    >>> face_for(nme_port_name(3), firmware="3.03")
    'NME 3 · NM v3.03'
    >>> face_for(nme_port_name(0), firmware="3.03")
    'Animatek NME'

    A long name stays whole here; the display cuts it before the version
    (`g1_panel.fit_parts`, 24 characters):

    >>> face_for("AudioBox 1818 VSL:AudioBox 1818 VSL MIDI 1 28:0", "3.09")
    'AudioBox 1818 VSL · G1-Mods v3.09'

    The rules of the green caption up to Aufgabe 527, without its
    `connected · `: the interface by its short name (`interface_name`,
    since 424, E9) and the firmware the detection heard. A missing
    firmware shortens the face rather than inventing a number - `None`,
    never 0, never a written-down "v3.3" (W3 of 217). **"G1-Mods" in
    place of "NM" for the firmware `MODS_FIRMWARE`** (Aufgabe 592), and
    for that one number only: a 3.10 would read `NM v3.10`. The emulator's
    face carries the firmware like an interface's since Aufgabe 592; from
    422 to 591 it carried none (the name says what answers). **The way
    through NME names itself whole** (Aufgabe 509, B2): name and port,
    uncut - NME is not the instrument. **Since Aufgabe 750 with the OS NME
    names for that port** (`NmeClient.synth_os`, read by the window): then
    `NME_GREEN_NAME` and the firmware by the rules above, `NME 3 · NM
    v3.03`; without a port or without a firmware as before. Up to 749
    without a firmware always.

    Plain English in both languages, like the captions: what is shown is
    the name of a device and a version, not a word of the program.
    """
    if is_nme_port(port):
        number = nme_port_number(port)
        if not (number and firmware):
            return port
        name = NME_GREEN_NAME.format(port=number)
    elif is_emulator_port(port):
        name = EMULATOR_NAME
    else:
        name = interface_name(port)
    mods = firmware == MODS_FIRMWARE
    if name and firmware:
        return (FACE_MODS_WITH_FIRMWARE if mods else FACE_WITH_FIRMWARE).format(
            name=name, firmware=firmware)
    if name:
        return name
    if firmware:
        return (FACE_MODS_FIRMWARE_ONLY if mods else FACE_FIRMWARE_ONLY).format(
            firmware=firmware)
    return ""


# --- the colours ------------------------------------------------------

#: The one colour this file adds to the palette; see the module
#: docstring for why it is here and not in `theme.py`, and for the
#: measurements. oklch(0.70 0.14 149), hue 144 degrees - which is as far
#: from both reserved signals as anything in this window gets.
READY = "#4CAF74"

#: The tinted fills. They are quiet on purpose: the dot carries the
#: colour, and a fully green button would be the loudest thing in a
#: window whose signals are a gold accent and a red selection.
READY_FILL = "#1E3529"
FAILED_FILL = "#3A2422"

#: The light at the headphones (Aufgabe 508): yellow while a patch is on
#: its way, green once it arrived, red when it did not - the field behind
#: the dark sign of variant V3 (`delegates.NameFingerprintDelegate`). Here
#: beside `READY` by the rule of this module's docstring: they are signal
#: colours outside the four hues of `theme.py`, and moving that rule is
#: the Auftraggeber's decision. Values as the Auftraggeber set them for the
#: visual check (2026-10-21), not yet final; the contrasts are measured in
#: Bericht 508. Not `READY` itself and not `theme.SELECTED`: on the marked
#: row `SELECTED_ROW` the selection red has 2.29:1 (Bericht 505, C).
PREVIEW_YELLOW = "#D7C56E"
PREVIEW_GREEN = "#7CBD89"
PREVIEW_RED = "#E6857E"

#: The blue of `connect` (Aufgabe 553, K1b of Bericht 552, F2 (a),
#: Auftraggeber 2026-10-26): dot and border, and the fill. Here beside
#: `READY` by the rule of this module's docstring, as the decision says.
#: The values are those of the tag chips today, `theme.TAG_TEXT` and
#: `theme.TAG_FILL`, written out so that a change of the chips does not
#: repaint the button. Measured in Bericht 552 (B.2): the border 7.03:1 on
#: the header bar `RAISED`, OKLab 0.192 / 0.187 / 0.298 from the grey,
#: green and red dots, 0.209 from the focus ring's `ACCENT`.
CONNECT_BLUE = "#9CC4E4"
CONNECT_FILL = "#2F485F"

#: What each face paints - by face (`look_for`). The red is
#: `theme.SELECTED` and not a colour of its own; the grey is
#: `theme.UNDETERMINED_TEXT`, which already means "nothing has been
#: determined here" for the category chips. **Blue is `CHOSEN`'s since
#: Aufgabe 554**, a port chosen and never connected; `DISCONNECTED` is grey
#: again, as up to 552 (E3: no fourth colour, the caption carries the
#: history - and since 528 line 2 of the display, `· getrennt`). In 553
#: `DISCONNECTED` was blue and a chosen port wore its face.
DOT_COLOURS = {
    NO_PORT: theme.UNDETERMINED_TEXT,
    CHECKING: theme.UNDETERMINED_TEXT,
    CONNECTED: READY,
    NOT_CONNECTED: theme.SELECTED,
    DISCONNECTED: theme.UNDETERMINED_TEXT,
    CHOSEN: CONNECT_BLUE,
}
FILL_COLOURS = {
    NO_PORT: theme.CONTROL,
    CHECKING: theme.CONTROL,
    CONNECTED: READY_FILL,
    NOT_CONNECTED: FAILED_FILL,
    DISCONNECTED: theme.CONTROL,
    CHOSEN: CONNECT_FILL,
}
BORDER_COLOURS = {
    NO_PORT: theme.BORDER_HI,
    CHECKING: theme.BORDER_HI,
    CONNECTED: READY,
    NOT_CONNECTED: theme.SELECTED,
    DISCONNECTED: theme.BORDER_HI,
    CHOSEN: CONNECT_BLUE,
}

#: Side of the square the dot is drawn into, in device-independent
#: pixels. Qt scales the icon down to the button's icon size if that is
#: smaller, so this is a ceiling and not a promise.
DOT_PX = 10

#: The arrow's click area at the right of the button, inside the border, in
#: device-independent pixels (Aufgabe 554): the thin line at its left edge
#: and the arrow centred in what is left.
ARROW_AREA_PX = 18

#: The arrow itself, ▾ drawn as a filled triangle rather than as the
#: character: the same shape in every font, and its colour exactly the
#: face's (no text antialiasing over a glyph from a fallback font).
ARROW_WIDTH_PX = 8
ARROW_HEIGHT_PX = 4

#: The gap between the caption's room and the arrow's line. The caption's
#: room ends `ARROW_AREA_PX + ARROW_GAP_PX` before the border
#: (`stylesheet`, `padding-right`); up to 553 the padding there was 12 px,
#: so the button grows by 14 px.
ARROW_GAP_PX = 8

#: The line between the button and the arrow ends this far from the top
#: and the bottom of the area.
ARROW_LINE_INSET_PX = 6


def _dot(colour: str) -> QIcon:
    """A filled circle in that colour, as an icon.

    An icon rather than a `paintEvent`: the button is otherwise an
    ordinary styled `QPushButton`, and hand-painting it would mean
    re-implementing the hover, focus and pressed states that the
    stylesheet gives for nothing.
    """
    pixmap = QPixmap(DOT_PX, DOT_PX)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(colour))
    painter.drawEllipse(0, 0, DOT_PX, DOT_PX)
    painter.end()
    return QIcon(pixmap)


def stylesheet(state: str) -> str:
    """The QSS for one state, keyed on the object name.

    Keyed on `#connectButton` so that a window-wide stylesheet cannot
    reach past it, and so that the rule is visibly about this one widget.
    The padding on the right leaves the arrow its area (Aufgabe 554; 12 px
    up to 553, like the left), so that the arrow never sits on the caption.
    """
    right = ARROW_AREA_PX + ARROW_GAP_PX
    return (
        f"QPushButton#connectButton {{"
        f" background: {FILL_COLOURS[state]};"
        f" border: 1px solid {BORDER_COLOURS[state]};"
        f" border-radius: 4px;"
        f" padding: 6px {right}px 6px 12px;"
        f" color: {theme.TEXT};"
        f" text-align: left;"
        f"}}"
    )


class ConnectButton(QPushButton):
    """A mirror of the pre-listen client, and the trigger for it.

    The port name is handed in (`set_port`); nothing is read from
    settings and no dialog is opened. The window drives the display
    through the four `show_*` methods and listens to the two request
    signals - the widget itself runs nothing (module docstring, E1).
    """

    #: The state changed. Carries one of `STATES`.
    state_changed = Signal(str)

    #: A press asked for a connection (grey with a port, disconnected,
    #: or - through the window's `reconnect()` - red with the remembered
    #: interface on the machine, Aufgabe 427). The window queues the work
    #: and answers with `show_checking()` when it takes the request.
    connect_requested = Signal()

    #: A press on green asked for the line to be freed (E2/E4).
    disconnect_requested = Signal()

    #: The face was painted again - a state, a port or a firmware may have
    #: changed (Aufgabe 528). `state_changed` comes only with a new state;
    #: the display beside the button shows the port and the firmware too,
    #: and a firmware arrives on a green that stays green.
    face_changed = Signal()

    #: A click on the arrow, or F4 / Alt+Down, asked for the port dialog
    #: (Aufgabe 554) - in every face but `checking…`. The window opens the
    #: dialog of the right click; this widget opens none.
    port_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("connectButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # Tab only (Aufgabe 534, P3), like the slot buttons since 531: a
        # click would take the focus away from where the keyboard was.
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

        self._port = ""
        self._state = ""
        self._firmware: str | None = None
        #: True between `show_checking()` and the next settled state.
        #: The press refusal reads this, not `_state`: the two are set
        #: together today, and a busy flag of its own keeps "no second
        #: press" true even if a later change lets the face say
        #: something else while work is in flight.
        self._busy = False
        #: True between `show_disconnecting()` and the next settled state:
        #: the display says `trennt …` then, where a connect says `sucht …`
        #: (Aufgabe 529, B2). The face is `checking…` for both.
        self._disconnecting = False
        #: What the arrow's tooltip says, handed in like the button's own
        #: (`set_arrow_tooltip`): the texts are the window's.
        self._arrow_tip = ""
        #: True between a left press on the arrow and its release.
        self._arrow_down = False

        self.clicked.connect(self._on_clicked)
        self._show(NO_PORT)

    # --- what it knows -------------------------------------------------

    def state(self) -> str:
        """One of `STATES`."""
        return self._state

    def port(self) -> str:
        """The name handed in, stripped. Empty means none."""
        return self._port

    def firmware(self) -> str | None:
        """What the display says on green, or `None` - never a stand-in."""
        return self._firmware

    def is_busy(self) -> bool:
        """A connect or disconnect is in flight; presses are refused."""
        return self._busy

    def is_disconnecting(self) -> bool:
        """The work in flight is a disconnect (`show_disconnecting`)."""
        return self._disconnecting

    def look(self) -> str:
        """The face on show, one of `LOOKS` (`look_for`, Aufgabe 553)."""
        return look_for(self._state, self._port)

    def arrow_rect(self) -> QRect:
        """The arrow's click area: the right `ARROW_AREA_PX` inside the
        border, the whole height inside it (Aufgabe 554)."""
        return QRect(self.width() - 1 - ARROW_AREA_PX, 1,
                     ARROW_AREA_PX, max(0, self.height() - 2))

    def arrow_tooltip(self) -> str:
        """What the arrow's tooltip says when it takes a click."""
        return self._arrow_tip

    def set_arrow_tooltip(self, text: str) -> None:
        """The arrow's tooltip, from the window's texts (Aufgabe 554)."""
        self._arrow_tip = text

    def tooltip_at(self, where) -> str:
        """The tooltip for a point on the button: over the arrow its own,
        "Port wählen", elsewhere the face's (`toolTip()`). **While
        `checking…` the arrow says what the button says** - "Bitte warten
        …" -, since it takes no click then either."""
        if (self.arrow_rect().contains(where) and not self._busy
                and self._arrow_tip):
            return self._arrow_tip
        return self.toolTip()

    # --- what it is told -----------------------------------------------

    def set_port(self, name: str | None) -> None:
        """The port to ask for. From outside, always (the window wires it).

        A new name puts the button back to grey and drops the firmware:
        what a previous port answered says nothing about this one, and a
        green button naming an interface that is no longer chosen is the
        kind of stale truth that gets acted on.

        `self._port` keeps the **full** name, unshortened: it is what is
        matched against a port list and written back to QSettings. Since
        Aufgabe 528 only the display shows it, in the short form
        (`face_for`); the button says `connect` with a name and
        `disconnected` without one since Aufgabe 553 (`look_for`;
        `disconnected` either way from 534 to 552, `connect` from 528 to
        533).
        From Aufgabe 427 to 527 the grey this method paints named the
        interface too (P3: `connect · mioXC`), from 422 to 426 no name at
        all (`Connect`), up to 421 the client name (179).

        **This also clears `_busy`.** Up to Aufgabe 218 a run in flight
        was left alone here, because the run was this widget's own child
        under the old name. The work now lives on the preview worker,
        and a result that belongs to a superseded port is dropped by the
        controller's generation guard (`ui/preview.py`) before it can
        repaint this face - so holding the button hostage to it would
        protect nothing and freeze the display instead.
        """
        self._port = (name or "").strip()
        self._firmware = None
        self._busy = False
        self._disconnecting = False
        self._show(NO_PORT)

    def show_checking(self) -> None:
        """The window took a request; nothing settles until a `show_*`.

        Called by the window and not by the press itself: a press only
        *asks* (see `_on_clicked`), and a widget that painted
        `checking…` for a request nobody took would sit on that
        caption forever - the exact hang this shape avoids.
        """
        self._busy = True
        self._disconnecting = False
        self._show(CHECKING)

    def show_disconnecting(self) -> None:
        """The window took a disconnect; the face is `checking…` as for a
        connect, and the display says `trennt …` (Aufgabe 529, B2: up to
        528 a disconnect showed `show_checking()` and the display `sucht
        …`). A disconnect can wait behind a running transfer for up to
        30 s (`MainWindow._on_disconnect_requested`)."""
        self._busy = True
        self._disconnecting = True
        self._show(CHECKING)

    def show_connected(self, firmware: str | None) -> None:
        """The client's server is ready. `firmware` as the detection
        heard it, or `None` - the face then names the interface and no
        invented number (B2; `None`, never 0)."""
        self._busy = False
        self._disconnecting = False
        self._firmware = firmware
        self._show(CONNECTED)

    def show_not_connected(self) -> None:
        """A connect failed, or the server was lost mid-life."""
        self._busy = False
        self._disconnecting = False
        self._firmware = None
        self._show(NOT_CONNECTED)

    def show_disconnected(self) -> None:
        """A deliberate disconnect finished (E3). Only that: the window
        start and a port change stay with what `set_port` does (B4)."""
        self._busy = False
        self._disconnecting = False
        self._firmware = None
        self._show(DISCONNECTED)

    # --- the press -----------------------------------------------------

    def _on_clicked(self) -> None:
        """Ask for the one thing the current state makes sensible.

        Four refusals, all silent and all deliberate:

        * **while work is in flight** - "the button takes no second
          press while it is checking", unchanged in meaning since
          Aufgabe 170; two requests racing each other is what it
          prevents.
        * **without a port** - the window's own `clicked` slot opens
          the port dialog for exactly this case; a request here would
          race the dialog.
        * **on red** - the window decides (Aufgabe 260; since 427, P1):
          it connects again through `reconnect()` when the remembered
          interface is on the machine, and opens the dialog when it is
          missing. Which of the two needs the port list, and this
          widget reads no settings and lists no ports (module
          docstring) - so red is a refusal *here* and a branch
          *there*, and a request from here as well would be a second
          request racing the window's.
        * **in a window that took no request** - not a branch here but
          a property of the shape: this method only emits, so an
          unwired button changes nothing on a press.

        **Red refuses, `disconnected` does not.** The Auftraggeber
        decided about red alone; a press on grey-with-a-history goes on
        asking for a connection, which is what a user who disconnected
        on purpose means by pressing again (B5 of Aufgabe 260).
        """
        if self._busy or not self._port or self._state == NOT_CONNECTED:
            return
        if self._state == CONNECTED:
            self.disconnect_requested.emit()
        else:
            self.connect_requested.emit()

    def reconnect(self) -> None:
        """Red, and the window found the remembered interface: ask again.

        **The window's half of the click on red** (Aufgabe 427, P1,
        Auftraggeber 2026-10-09): `_on_clicked` refuses red, the window's
        own `clicked` slot looks for the interface, and when it is there
        this emits the one `connect_requested` of the press - the same
        signal a grey press emits, so the work takes the one road
        (`MainWindow._on_connect_requested`: `checking…`, then the
        worker).

        Only on red, idle and with a port; anywhere else nothing. The
        guard is here and not in the caller because it is the same
        "no second press" `_on_clicked` keeps: the press's two receivers
        run one after the other (`doku/messung-aufgabe260/
        a3_maustasten.txt`), and whichever order they run in, one press
        asks at most once.
        """
        if self._busy or not self._port or self._state != NOT_CONNECTED:
            return
        self.connect_requested.emit()

    # --- the arrow (Aufgabe 554) ---------------------------------------

    def _ask_for_port(self) -> None:
        """Ask for the port dialog - not while work is in flight, the same
        "no second press" `_on_clicked` keeps: a port chosen during a
        connect would race it."""
        if self._busy:
            return
        self.port_requested.emit()

    def hitButton(self, pos) -> bool:
        """The arrow is not the button: a press there arms no `clicked`,
        so it neither connects nor disconnects."""
        return super().hitButton(pos) and not self.arrow_rect().contains(pos)

    def mousePressEvent(self, event) -> None:
        # A left press on the arrow is taken here; `QAbstractButton` would
        # ignore it (`hitButton`) and hand it on to the header.
        if (event.button() == Qt.MouseButton.LeftButton
                and self.arrow_rect().contains(event.position().toPoint())):
            self._arrow_down = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        # Asked on the release, and only if it is still over the arrow - as
        # a button takes a click, so a press dragged away is no request.
        if self._arrow_down and event.button() == Qt.MouseButton.LeftButton:
            self._arrow_down = False
            event.accept()
            if self.arrow_rect().contains(event.position().toPoint()):
                self._ask_for_port()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        """F4 and Alt+Down ask for the port dialog, the keys `QComboBox`
        opens its list with (module docstring); Space stays the button's."""
        key, modifiers = event.key(), event.modifiers()
        plain = Qt.KeyboardModifier.NoModifier
        if ((key == Qt.Key.Key_F4 and modifiers == plain)
                or (key == Qt.Key.Key_Down
                    and modifiers == Qt.KeyboardModifier.AltModifier)):
            event.accept()
            self._ask_for_port()
            return
        super().keyPressEvent(event)

    def event(self, event) -> bool:
        """The tooltip, two of them on one widget: over the arrow and over
        the rest (`tooltip_at`). Each shown with its own area, so that
        moving from one to the other puts up the other's."""
        if event.type() == QEvent.Type.ToolTip:
            where = event.pos()
            text = self.tooltip_at(where)
            arrow = self.arrow_rect()
            area = (arrow if arrow.contains(where)
                    else self.rect().adjusted(0, 0, -arrow.width() - 1, 0))
            if text:
                QToolTip.showText(event.globalPos(), text, self, area)
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)

    # --- what it looks like --------------------------------------------

    def _show(self, state: str) -> None:
        # `face_changed` makes the display read `self._port` and
        # `self._firmware` (since Aufgabe 528; `caption_for` read them up to
        # 527), so every caller must have set those fields *before* getting
        # here - which `set_port` and the `show_*` methods do, in that order
        # and deliberately.
        look = look_for(state, self._port)
        self.setText(CAPTIONS[look])
        self.setStyleSheet(stylesheet(look))
        self.setIcon(_dot(DOT_COLOURS[look]))
        changed = state != self._state
        self._state = state
        if changed:
            self.state_changed.emit(state)
        self.face_changed.emit()

    def paintEvent(self, event) -> None:
        """The button as the style paints it, then the arrow (Aufgabe 554):
        a thin line in the border's colour, and ▾ in the dot's - the
        colours of the face. In the padding the style sheet leaves it, so
        nothing of the caption is under it."""
        super().paintEvent(event)
        look = self.look()
        area = self.arrow_rect()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(BORDER_COLOURS[look]), 1))
        x = area.left() + 0.5
        painter.drawLine(QPointF(x, area.top() + ARROW_LINE_INSET_PX),
                         QPointF(x, area.bottom() + 1 - ARROW_LINE_INSET_PX))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(DOT_COLOURS[look]))
        middle_x = area.left() + 1 + (area.width() - 1) / 2
        middle_y = area.top() + area.height() / 2
        half = ARROW_WIDTH_PX / 2
        top = middle_y - ARROW_HEIGHT_PX / 2
        painter.drawPolygon(QPolygonF([QPointF(middle_x - half, top),
                                       QPointF(middle_x + half, top),
                                       QPointF(middle_x, top + ARROW_HEIGHT_PX)]))
        painter.end()

    def sizeHint(self) -> QSize:
        """As wide as the widest caption, whatever the face says now.

        **Since Aufgabe 528**: the display and the slot buttons stand
        before the button, and a button that grew from `connect` to `not
        connected` would push them 35 px to the left at every change. The
        width differs between the captions by their text alone - dot,
        padding and frame are the same in every state -, so the hint for
        the present text is widened by the difference to the widest. Text
        measured as `QPushButton` measures it (`QFontMetrics.size` with
        `TextShowMnemonic`): `horizontalAdvance` differs from it by a
        pixel for some captions, and the button then moved by one.
        """
        hint = super().sizeHint()
        metrics = self.fontMetrics()

        def width(text: str) -> int:
            return metrics.size(Qt.TextFlag.TextShowMnemonic, text).width()

        widest = max(width(caption) for caption in CAPTIONS.values())
        return QSize(hint.width() - width(self.text()) + widest,
                     hint.height())
