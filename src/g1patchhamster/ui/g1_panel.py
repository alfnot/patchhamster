"""The G1 panel in the header: a display and the four slots (Aufgabe 528).

It stands where the label "Anhör-Slot" and the slot list stood up to
Aufgabe 527 - the Auftraggeber's draft a of 2026-10-23 (Bericht 527, E1,
and the answers to E2): the display, then the slot buttons A B C D with a
lamp above each, then the connect button, which since then says only what
a press does (`connect_button`).

**Two lines, in the colours of the G1's LCD** (F-1 (a), F-2 (b)):

    D EnhancDX          the preview slot and what it holds
    mioXC · NM v3.03    connected: the interface and the firmware
    mioXC · G1-Mods v3.09  the same with the OS of G1-Mods (since 592)
    NME 3 · NM v3.03    through NME, port 3, with the OS NME names (750)
    Animatek NME · Port 3  the same while NME names none
    sucht …             a connect is running
    trennt …            a disconnect is running (since Aufgabe 529, B2)
    mioXC · getrennt    an interface chosen, and no connection (529, B1)
    nicht verbunden     no interface chosen

**Since Aufgabe 553** (F6 (a), Auftraggeber 2026-10-26, Bericht 552
B.4) the faces without a connection say which:

    kein Port           no interface chosen
    mioXC               chosen, never connected
    mioXC · getrennt    deliberately disconnected
    mioXC · Fehler      red: a connect failed, or the line was lost

Line 1 says what `slot_caption` says, the slot's name or one of its three
words (`unbekannt`, `leer`, `frei`). Line 2 follows the language of the
program; the interface and the firmware are the button's face
(`connect_button.face_for`), which is English in both languages.

**The panel holds nothing.** The slot and the names are the controller's
(`PreviewController.slot`, `.slot_names`), the connection the button's
(`state`, `port`, `firmware`). The header is built again on every
language switch and after the own patches are read, and what the panel
shows is read afresh each time (`display_lines`) - the lesson of Aufgabe
171 for the connect button, which outlives the rebuilds for the same
reason.

**One lamp lights: the slot chosen in this program** (F-4 (a)). The slot
chosen at the G1 itself is not read (Bericht 527, D2, B-10). The buttons
take a choice without a device too (F-3 (a)); it reaches the controller
as the list's did, and it is not remembered - after every start D is
chosen, as before.

**Since Aufgabe 529** (Auftraggeber 2026-10-23, B4 to B7): the display 40
px high with lines closer than the font's own spacing, the lamp green and
9 px, the buttons 28 x 24 px with a neutral frame and a green one on the
chosen button, and the buttons ending on the display's bottom edge.

**Since Aufgabe 530** (Auftraggeber 2026-10-23, B1, B5, B6): 24 characters
a line, a lighter frame on the buttons not chosen (`theme.SLOT_BORDER`),
and **a display that dims**: lit while something happens - a connect, a
disconnect, a patch on its way, a slot chosen, a connect that failed - and
dimmed `DIM_AFTER_MS` after the last of them, and from the start
(`G1Display.wake`, `set_busy`). The window says what happens; the display
keeps the one timer.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontDatabase, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster.slots import SLOT_NAMES
from g1patchhamster.ui import connect_button, texts, theme
from g1patchhamster.ui.preview import slot_caption

#: How many characters a line of the display holds: **24 since Aufgabe
#: 530** (B5, Auftraggeber 2026-10-23), so that line 2 keeps more of an
#: interface's name before its firmware (`AudioBox 181… · NM v3.03`) and
#: NME's name before its port and `getrennt`. Line 1 needs no more than 19:
#: a letter, a space and a name of 16 characters, `NAME_LIMIT`, with the
#: mark a name of exactly 16 characters wears (`preview.NAME_CUT_MARK`, E5
#: of 2026-09-14) - which is what made it 19 in Aufgabe 528 (C2), where
#: the Auftraggeber's setting was 18.
DISPLAY_CHARS = 24

#: What goes behind a line cut at `DISPLAY_CHARS`. Line 1 never needs it
#: with the names the G1 answers; line 2 does for a long interface
#: (`AudioBox 1818 VSL · NM v3.03`) and for NME's face.
DISPLAY_CUT_MARK = "…"

#: What separates the parts of line 2 - the interface from its firmware,
#: NME from its port, a name from `getrennt` - as on the button's faces
#: (`connect_button`, Aufgabe 473, E1).
DISPLAY_PART_SEPARATOR = " · "

#: The display's height, frame included (Aufgabe 529, B6; 48 px up to 528).
DISPLAY_HEIGHT_PX = 40

#: The sizes of the type tried, in points, the first one whose two lines
#: fit (Aufgabe 529, B6: "zuerst 11 pt und engere Zeilen; reicht das
#: nicht für zwei ganze Zeilen, 10 pt"). 11 was the size of 528, from
#: Bericht 527 E1. The font is the system's monospace
#: (`QFontDatabase.FixedFont`), no font file of our own, so which size
#: fits is decided where the font is known - in `G1Display`.
DISPLAY_POINTS = (11, 10)

#: What the lines are measured against: every character the display can
#: show - printable ASCII, the G1's own names and every word of the
#: program's in line 1 and 2 - and the cut mark and the separator. A line
#: is whole when the ink of all of them fits (`G1Display`).
DISPLAY_PROBE = "".join(chr(code) for code in range(0x20, 0x7F)) + "…·"

#: Rows of ground between the two lines' ink.
DISPLAY_LINE_GAP_PX = 2

#: The frame and the space beside the text, in pixels; the width of the
#: widget is worked out from these and the font, so the two cannot
#: disagree.
DISPLAY_FRAME_PX = 2
DISPLAY_PAD_X = 6

#: The lamp above a slot button: its diameter, and the gap below it
#: (Aufgabe 529, B4; 6 px with a gap of 3 up to 528).
LAMP_PX = 9
LAMP_GAP_PX = 3

#: A slot button (Aufgabe 529, B5; 34 x 29 px from its text up to 528).
SLOT_BUTTON_WIDTH_PX = 28
SLOT_BUTTON_HEIGHT_PX = 24

#: The gap between two slot buttons.
SLOT_GAP_PX = 4

#: How long the display stays lit after the last thing it had to say
#: (Aufgabe 530, B6: "10 Sekunden nach dem letzten dieser Ereignisse").
#: The default of every display; a test sets its own on the one display it
#: drives (`G1Display.set_dim_after`) rather than wait ten seconds.
DIM_AFTER_MS = 10_000


def fit(line: str, chars: int = DISPLAY_CHARS) -> str:
    """One line as the display can hold it: whole, or cut at the end with
    a mark - line 1 (S-3 of Bericht 528). Line 2 is `fit_parts`'s.

    >>> fit("D EnhancDX")
    'D EnhancDX'
    >>> fit("AudioBox 1818 VSL · NM v3.03")
    'AudioBox 1818 VSL · NM…'
    >>> len(fit("x" * 40))
    24
    """
    if len(line) <= chars:
        return line
    return line[:chars - 1].rstrip() + DISPLAY_CUT_MARK


def fit_parts(line: str, chars: int = DISPLAY_CHARS) -> str:
    """Line 2 as the display can hold it: **only the part before the first
    ` · ` is cut**, what follows it stays whole (Aufgabe 529, B3).

    >>> fit_parts("mioXC · NM v3.03")
    'mioXC · NM v3.03'
    >>> fit_parts("AudioBox 1818 VSL · NM v3.03")
    'AudioBox 181… · NM v3.03'
    >>> fit_parts("AudioBox 1818 VSL · G1-Mods v3.09")
    'AudioBo… · G1-Mods v3.09'
    >>> fit_parts("G1 Emu · G1-Mods v3.09")
    'G1 Emu · G1-Mods v3.09'
    >>> fit_parts("Animatek NME · Port 2")
    'Animatek NME · Port 2'
    >>> fit_parts("Animatek NME · Port 2 · getrennt")
    'Ani… · Port 2 · getrennt'
    >>> fit_parts("Animatek NME · Port 1234 · getrennt")
    'Port 1234 · getrennt'

    The firmware, NME's port and `getrennt`/`offline` are what the line
    is there to say; the name before them is what the reader recognises
    from its first letters. Up to Aufgabe 528 the line was cut at the
    end like line 1 (`fit`), and `Animatek NME · Por…` lost the port
    (Befund B-4 of Bericht 528). **When not even one letter and the mark
    fit before the rest**, the name goes and the rest stands alone (a
    setting of Aufgabe 529). At 19 characters NME's way reached that,
    grey: name, port and `getrennt` are 32 characters. At 24 (Aufgabe
    530, B5) only a port of four digits does. A line without the
    separator is cut like line 1.
    """
    if len(line) <= chars:
        return line
    head, separator, tail = line.partition(DISPLAY_PART_SEPARATOR)
    if not separator:
        return fit(line, chars)
    room = chars - len(separator) - len(tail)
    if room < 2:
        return fit(tail, chars)
    return head[:room - 1].rstrip() + DISPLAY_CUT_MARK + separator + tail


def display_lines(slot: int, slots, state: str, port: str,
                  firmware: str | None,
                  disconnecting: bool = False,
                  sending: str | None = None, step: int = 0) -> tuple[str, str]:
    """The two lines of the display, given everything they show.

    >>> display_lines(3, {3: "EnhancDX"}, connect_button.CONNECTED,
    ...               "mioXC:mioXC MIDI 1 16:0", "3.03")
    ('D EnhancDX', 'mioXC · NM v3.03')

    `slot` is the preview slot (0-3), `slots` the answer about the names
    (`PreviewController.slot_names`), the rest the connect button's.
    Line 2:

    * green: the face (`face_for`), the interface and the firmware;
    * `checking…`: `sucht …` for a connect, `trennt …` for a disconnect
      (`disconnecting`; Aufgabe 529, B2 - up to 528 `sucht …` for both);
      with the step of the connect where the window knows it (`step` 1 or
      2: `sucht … (1/2)`, `liest Namen … (2/2)`; Aufgabe 536, B4 - up to
      535 the two steps stood in the notice strip);
    * every other face with an interface chosen: its name, without a
      firmware - the name is the face's (`face_for`), so the emulator
      reads `G1 Emu` and NME's way its name and port -, and since
      Aufgabe 553 (F6 (a)) after it what is the case: nothing when it
      was never connected (`mioXC`), `getrennt` after a disconnect
      (`mioXC · getrennt`), `Fehler` on red (`mioXC · Fehler`). From
      Aufgabe 529 (B1) to 552 `getrennt` on all three;
    * no interface chosen: `kein Port` (`nicht verbunden` up to 552);
    * `sending`, where the window gives one: what happens to the patch sent
      to this slot - `sendet …`, `angekommen` and the like (Aufgabe 536,
      B4) - in place of the connection. The window decides when
      (`MainWindow._send_word`); this only shows it.

    >>> display_lines(3, {3: "EnhancDX"}, connect_button.CONNECTED,
    ...               "AudioBox 1818 VSL:AudioBox 1818 VSL MIDI 1 28:0", "3.09")
    ('D EnhancDX', 'AudioBo… · G1-Mods v3.09')
    >>> display_lines(3, {3: "Contrasts"}, connect_button.CONNECTED,
    ...               "mioXC:mioXC MIDI 1 16:0", "3.03", sending="sendet …")
    ('D Contrasts', 'sendet …')

    Line 2 is cut before its first ` · ` only (`fit_parts`, B3), line 1
    at the end (`fit`). A plain function, like `slot_caption` and
    `caption_for`: what the display says can be read without a display.
    """
    first = slot_caption(slot, SLOT_NAMES[slot], slots)
    if sending:
        second = sending
    elif state == connect_button.CONNECTED:
        second = connect_button.face_for(port, firmware)
    elif state == connect_button.CHECKING:
        second = (texts.G1_DISPLAY_DISCONNECTING if disconnecting
                  else texts.G1_DISPLAY_STEP_FIND if step == 1
                  else texts.G1_DISPLAY_STEP_NAMES if step == 2
                  else texts.G1_DISPLAY_SEARCHING)
    else:
        name = connect_button.face_for(port) if port else ""
        if not name:
            second = texts.G1_DISPLAY_NO_PORT
        elif state == connect_button.NOT_CONNECTED:
            second = texts.G1_DISPLAY_FAILED.format(name=name)
        elif state == connect_button.DISCONNECTED:
            second = texts.G1_DISPLAY_OFFLINE.format(name=name)
        else:
            second = name
    return fit(first), fit_parts(second)


def display_stylesheet(lit: bool = True) -> str:
    """The LCD's colours (F-2 (b)), keyed on the object name like the
    connect button's own rule. Here and not in `theme.stylesheet()`: the
    frame and the padding are numbers the size below is worked out from.
    Dimmed (`lit=False`) the ground and the type are the LCD's without its
    backlight (Aufgabe 530, B6); the frame stays.
    """
    ground = theme.LCD_GROUND if lit else theme.LCD_GROUND_DIM
    return (
        f"QLabel#g1Display {{"
        f" background: {ground};"
        f" color: {text_colour(lit)};"
        f" border: {DISPLAY_FRAME_PX}px solid {theme.LCD_FRAME};"
        f" border-radius: 3px;"
        f" padding: 0px {DISPLAY_PAD_X}px;"
        f"}}"
    )


def text_colour(lit: bool) -> str:
    """The type of the display, lit or dimmed."""
    return theme.LCD_TEXT if lit else theme.LCD_TEXT_DIM


def slot_button_stylesheet() -> str:
    """The frame of a slot button (Aufgabe 529, B5): neutral, and green in
    the lamp's colour on the chosen one. The neutral one is
    `theme.SLOT_BORDER` since Aufgabe 530 (B1: 3.20:1 on the header, where
    `BORDER_HI` made 1.56:1).

    Set on each button, so it wins over the window's rules whatever their
    specificity - which is why the states are said again here: the
    window's `:pressed`, `:focus` and `:disabled` frames would otherwise
    lose to this rule, as `#exportButton` lost them once (`theme.py`).
    **The gold focus frame comes after the green one**: a chosen button
    with the keyboard on it shows the focus, its lamp still says which
    slot is chosen. Without padding: the window's 12 px either side would
    leave 2 px of the 28 for the letter. Up to Aufgabe 528 this rule stood
    in `theme.py` with the export button's red ring (`SELECTED_RING`); the
    green is `connect_button.READY`, which lives there and not in the
    palette.
    """
    return (
        f"QPushButton#slotButton {{"
        f" border-color: {theme.SLOT_BORDER}; padding: 0px;"
        f"}}"
        f"QPushButton#slotButton:checked {{"
        f" border-color: {connect_button.READY};"
        f"}}"
        f"QPushButton#slotButton:pressed {{"
        f" border-color: {theme.SELECTED_ROW};"
        f"}}"
        f"QPushButton#slotButton:focus {{"
        f" border-color: {theme.ACCENT};"
        f"}}"
        f"QPushButton#slotButton:disabled {{"
        f" border-color: {theme.BORDER};"
        f"}}"
    )


class G1Display(QLabel):
    """Two lines of `DISPLAY_CHARS` characters, in the LCD's colours.

    Its size is fixed and does not follow the text: a display that grew
    with a name would push the slot buttons and the connect button about
    at every answer.

    **The lines are set closer than the font sets them** (Aufgabe 529,
    B6): 40 px leave 36 inside the frame, and two lines at the font's own
    spacing take 40 at 11 pt (measured offscreen, Bericht 529). So the
    two lines are drawn here, one below the other at the height of their
    ink - every character of `DISPLAY_PROBE` - and `DISPLAY_LINE_GAP_PX`
    apart, at the first size of `DISPLAY_POINTS` for which both fit. The
    text is still the label's (`setText`), so a screen reader reads it as
    before; only the painting of it is this class's.

    **Lit or dimmed** (Aufgabe 530, B6). It starts dimmed. `wake` lights
    it and dims it `DIM_AFTER_MS` later; `set_busy(True)` lights it and
    holds it lit - a connect, a disconnect, a patch on its way - and
    `set_busy(False)` is the outcome, which wakes it again. **One timer**,
    single-shot and started anew by every `wake`; `stop` ends it, for the
    window's close and for a display a rebuild replaces. `lit_changed`
    says when it turns lit or dimmed (Aufgabe 536): line 2 says what
    became of a sent patch only while it is lit.
    """

    lit_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("g1Display")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self._lit = False
        self._busy = False
        self._dim_timer = QTimer(self)
        self._dim_timer.setSingleShot(True)
        self._dim_timer.setInterval(DIM_AFTER_MS)
        self._dim_timer.timeout.connect(self._dim)
        inside = DISPLAY_HEIGHT_PX - DISPLAY_FRAME_PX * 2
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        for points in DISPLAY_POINTS:
            font.setPointSizeF(points)
            metrics = QFontMetrics(font)
            ink = metrics.tightBoundingRect(DISPLAY_PROBE)
            if ink.height() * 2 + DISPLAY_LINE_GAP_PX <= inside:
                break
        self.setFont(font)
        self.setStyleSheet(display_stylesheet(self._lit))
        self.setFixedSize(
            metrics.horizontalAdvance("0" * DISPLAY_CHARS)
            + DISPLAY_FRAME_PX * 2 + DISPLAY_PAD_X * 2,
            DISPLAY_HEIGHT_PX)
        # The two lines' ink centred in the space inside the frame; what
        # is left over goes above the first and below the second.
        spare = max(0, inside - ink.height() * 2 - DISPLAY_LINE_GAP_PX)
        first = DISPLAY_FRAME_PX + spare // 2 - ink.top()
        self._baselines = (first, first + ink.height() + DISPLAY_LINE_GAP_PX)
        self._ink = ink
        self._lines = ("", "")

    def show_lines(self, first: str, second: str) -> None:
        self._lines = (first, second)
        self.setText(first + "\n" + second)

    def lines(self) -> tuple[str, str]:
        """What the two lines say now."""
        return self._lines

    def line_baselines(self) -> tuple[int, int]:
        """Where the two lines stand, in pixels from the top."""
        return self._baselines

    def line_ink_rects(self) -> tuple[QRect, QRect]:
        """The room the ink of `DISPLAY_PROBE` takes on each line."""
        left = DISPLAY_FRAME_PX + DISPLAY_PAD_X
        return tuple(QRect(left, baseline + self._ink.top(),
                           self.width() - 2 * left, self._ink.height())
                     for baseline in self._baselines)

    # --- lit or dimmed (Aufgabe 530, B6) --------------------------------

    def is_lit(self) -> bool:
        return self._lit

    def is_busy(self) -> bool:
        return self._busy

    def dim_timer(self) -> QTimer:
        """The one timer that dims the display - for a test to look at."""
        return self._dim_timer

    def set_dim_after(self, milliseconds: int) -> None:
        """How long it stays lit after the last event; `DIM_AFTER_MS`
        unless a test wants less."""
        self._dim_timer.setInterval(milliseconds)

    def wake(self) -> None:
        """Something happened: lit, and dimmed after `DIM_AFTER_MS` -
        counted from now, so a second event in the meantime keeps it lit
        for longer. While busy the timer does not run."""
        self._light(True)
        if self._busy:
            self._dim_timer.stop()
        else:
            self._dim_timer.start()

    def set_busy(self, busy: bool) -> None:
        """Work is under way (`True`): lit for as long as it runs. Its end
        (`False` after `True`) is an event of its own - the outcome - and
        wakes the display; `False` on a display that was not busy changes
        nothing."""
        if busy == self._busy:
            if busy:
                self._light(True)
            return
        self._busy = busy
        self.wake()

    def stop(self) -> None:
        """No dimming any more: the window closes, or a rebuild put a new
        display in this one's place."""
        self._dim_timer.stop()

    def _dim(self) -> None:
        if not self._busy:
            self._light(False)

    def _light(self, lit: bool) -> None:
        if lit != self._lit:
            self._lit = lit
            self.setStyleSheet(display_stylesheet(lit))
            self.update()
            self.lit_changed.emit(lit)

    def paintEvent(self, event) -> None:
        # The frame and the ground come from the style sheet, painted
        # before this runs; QFrame's own event draws nothing else, where
        # QLabel's would lay the text out at the font's line spacing.
        QFrame.paintEvent(self, event)
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(QColor(text_colour(self._lit)))
        for line, baseline in zip(self._lines, self._baselines):
            painter.drawText(QPoint(DISPLAY_FRAME_PX + DISPLAY_PAD_X, baseline),
                             line)
        painter.end()


class SlotLamp(QWidget):
    """The lamp above a slot button: lit, or dark.

    Lit in the connect button's green, `connect_button.READY` (Aufgabe
    529, B4; 4.73:1 on the header's RAISED, measured in Bericht 529).
    From 528 to 529 it was lit in `theme.SELECTED_RING`, the lighter red
    of "selected". Dark in `theme.BORDER_HI`, a lamp that is there and
    off.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(LAMP_PX, LAMP_PX)
        self._lit = False

    def set_lit(self, lit: bool) -> None:
        if lit != self._lit:
            self._lit = lit
            self.update()

    def is_lit(self) -> bool:
        return self._lit

    def colour(self) -> str:
        """The colour it is painted in now."""
        return connect_button.READY if self._lit else theme.BORDER_HI

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.colour()))
        painter.drawEllipse(0, 0, LAMP_PX, LAMP_PX)
        painter.end()


class SlotButtons(QWidget):
    """A B C D, each with its lamp above it.

    The buttons are checkable, so the choice is a state a screen reader
    can say, and each carries its own name (`Anhör-Slot A`) and the
    tooltip the slot list had. **The controller decides which one is
    chosen**: a press only asks (`chosen`), and `set_current` paints the
    answer - also on the button pressed a second time, which Qt would
    otherwise leave unchecked.

    **As high as the display, the buttons at the bottom** (Aufgabe 529,
    B7): the header centres both, so the buttons end where the display
    ends, and the lamps stand in the room above them. Up to 528 the row
    took the header's height and stood the buttons on its middle.
    """

    #: A press on a slot button, with the slot (0-3).
    chosen = Signal(int)

    def __init__(self, slot: int, parent=None):
        super().__init__(parent)
        self.setFixedHeight(DISPLAY_HEIGHT_PX)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(SLOT_GAP_PX)
        self._lamps: list[SlotLamp] = []
        self._buttons: list[QPushButton] = []
        for index, name in enumerate(SLOT_NAMES):
            column = QVBoxLayout()
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            column.addStretch(1)
            lamp = SlotLamp()
            column.addWidget(lamp, 0, Qt.AlignmentFlag.AlignHCenter)
            column.addSpacing(LAMP_GAP_PX)
            button = QPushButton(name)
            button.setObjectName("slotButton")
            button.setCheckable(True)
            button.setFixedSize(SLOT_BUTTON_WIDTH_PX, SLOT_BUTTON_HEIGHT_PX)
            # Tab only (Aufgabe 531, B2): a click would take the focus and
            # paint the gold frame over the green one of the chosen button.
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            button.setStyleSheet(slot_button_stylesheet())
            button.setAccessibleName(f"{texts.PREVIEW_SLOT_LABEL} {name}")
            button.setToolTip(texts.PREVIEW_SLOT_TOOLTIP)
            button.clicked.connect(
                lambda _checked=False, index=index: self._on_clicked(index))
            column.addWidget(button)
            row.addLayout(column)
            self._lamps.append(lamp)
            self._buttons.append(button)
        self._current = -1
        self.set_current(slot)

    def buttons(self) -> list[QPushButton]:
        return list(self._buttons)

    def lamps(self) -> list[SlotLamp]:
        return list(self._lamps)

    def current(self) -> int:
        return self._current

    def set_current(self, slot: int) -> None:
        """Light `slot`'s lamp and check its button; every other one off."""
        self._current = slot
        for index, (lamp, button) in enumerate(zip(self._lamps,
                                                   self._buttons)):
            lamp.set_lit(index == slot)
            button.setChecked(index == slot)

    def _on_clicked(self, index: int) -> None:
        self.chosen.emit(index)
        # Painted again whatever the answer: a press on the chosen button
        # has unchecked it, and a controller that did not change sends
        # nothing back.
        self.set_current(self._current)
