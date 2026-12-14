"""The notice strip above the list (Aufgabe 536; the Auftraggeber's
decisions of 2026-10-23 and 2026-10-24 on Bericht 527, F-5 to F-8 and
F-10).

**Above the list, as wide as the middle column** (F-5 (b)): it moves with
the column when the dividers are dragged. Up to Aufgabe 535 it spanned
all three columns under the header.

**Four kinds** (Bericht 527, C3), each with its ground, its colour and a
sign before the sentence (B2, variant a):

    failure   ⚠  PREVIEW_RED on FAILED_FILL     (5.51:1)
    success   ✓  PREVIEW_GREEN on READY_FILL    (5.95:1)
    hint      ⓘ  TEXT on RAISED                 (10.29:1)
    progress  ⓘ  TEXT on RAISED

No new colour: the fills and the two signal colours are the connect
button's and the light's (`connect_button`), the rest `theme`'s. **Gold
is left to the buttons of the strip.** Up to 535 every notice was gold on
RAISED, a failure as well as a success (Bericht 527, B-2).

**One strip, the last notice wins** (F-7 (a)) - **except over a
failure**: a failure stands until its cross is pressed, through filter
changes too, and only a new failure takes its place (F-6 (b)). A hint and
a success go with the next notice or the next filter change, as they
always did; progress goes at the end of what it reports, which says so
itself. No timer. Since the Auftraggeber's answer of 2026-10-24 during
Aufgabe 536 a failure also goes when what it reports has been overcome -
a connection that stands, a patch that arrived (`take_back`, by topic).

**The sentence wraps** (answer to H2 of Aufgabe 536): one line is 32 px,
as before; a sentence too long for the column takes further lines rather
than being cut. Measured before the build, in the desktop's font, 106 of
162 German sentences did not fit one line at the smallest window (Bericht
536, A4).

**At most one button, and the cross** (B6): the button names what a press
does - `Rückgängig`, `Verbinden`, `Noch einmal senden`, `Anschluss
wählen…` - and the strip only says which (`action_requested`); the window
does it. Neither is a default, and Return and Enter press neither
(`safe_answer.quiet_buttons`, Aufgabe 496). Tab reaches both; a click
does not take the focus (as connect and Export since Aufgabe 534).

Still a QLabel, so the text is the label's and every older reader of
`text()` reads what it always read; the sign, the button and the cross
are placed by hand (`NoticeStrip` up to 535 says why: a layout on the
label made the strip 49 px high for every message).
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QLabel, QPushButton

from g1patchhamster.ui import connect_button, texts, theme
from g1patchhamster.ui.safe_answer import quiet_buttons

#: The kinds (Bericht 527, C3: F, H, E, P).
FAILURE = "failure"
HINT = "hint"
SUCCESS = "success"
PROGRESS = "progress"
KINDS = (FAILURE, HINT, SUCCESS, PROGRESS)

#: What the button of a notice does - the window's to carry out (B6).
UNDO = "undo"
CONNECT = "connect"
SEND_AGAIN = "send_again"
CHOOSE_PORT = "choose_port"
TO_LIST = "to_list"

#: What a notice is about, where a later success overcomes it: a failure
#: goes when a success of the same topic is said (`say`), or - where the
#: success says no sentence of its own - when the window takes it back
#: (`take_back`). The Auftraggeber's answers of 2026-10-24 during Aufgabe
#: 536: a connection that stands, a patch that arrived; and a hand-made
#: change, a similarity search, a deletion, a read, an export or an opened
#: folder that worked after one of its kind was refused.
CONNECTION = "connection"
SENDING = "sending"
EDITING = "editing"
SIMILAR = "similar"
DELETING = "deleting"
READING = "reading"
EXPORT = "export"
FOLDER = "folder"

#: The sign before the sentence. Progress wears the hint's (a setting of
#: Aufgabe 536: B2 allowed one of its own, none was wanted).
SIGNS = {FAILURE: "⚠", SUCCESS: "✓", HINT: "ⓘ", PROGRESS: "ⓘ"}

#: Ground and colour of sign and text.
COLOURS = {
    FAILURE: (connect_button.FAILED_FILL, connect_button.PREVIEW_RED),
    SUCCESS: (connect_button.READY_FILL, connect_button.PREVIEW_GREEN),
    HINT: (theme.RAISED, theme.TEXT),
    PROGRESS: (theme.RAISED, theme.TEXT),
}


def strip_stylesheet(name: str, kind: str, left: int, right: int) -> str:
    """The strip's own rule: its ground and colour by `kind`, and the room
    the sign takes on the `left` and the button and the cross on the
    `right` - as padding, so the label wraps its text inside it.

    >>> "#3A2422" in strip_stylesheet("similarBanner", FAILURE, 34, 14)
    True
    """
    ground, colour = COLOURS[kind]
    return (f"QLabel#{name} {{ color: {colour}; background: {ground}; "
            f"border-bottom: 1px solid {theme.BORDER}; "
            f"padding: {NoticeStrip.PADDING_Y}px {right}px "
            f"{NoticeStrip.PADDING_Y}px {left}px; }}")


class NoticeStrip(QLabel):
    """One notice: a sign, the sentence, perhaps a button, perhaps the
    cross. See the module docstring."""

    #: Gap between the parts, and between the last and the right edge.
    MARGIN = 8
    #: The padding the strip had up to Aufgabe 535 (`theme.py`).
    PADDING_X = 14
    PADDING_Y = 7
    #: Side of the cross.
    CLOSE_PX = 24

    #: The button was pressed: carry out this action (`UNDO`, `CONNECT`,
    #: ...).
    action_requested = Signal(str)

    def __init__(self, parent=None, name: str = "similarBanner"):
        super().__init__(parent)
        self.setObjectName(name)
        self.setWordWrap(True)
        # Qt's own vertical centring, not AlignTop: with word wrap AlignTop
        # made a line 38 px high instead of 32 (measured, Aufgabe 536).
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.button = QPushButton(self)
        self.button.setObjectName("noticeButton")
        self.button.setVisible(False)
        self.close_button = QPushButton("×", self)
        self.close_button.setObjectName("noticeClose")
        self.close_button.setFixedSize(self.CLOSE_PX, self.CLOSE_PX)
        self.close_button.setVisible(False)
        for button in (self.button, self.close_button):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        quiet_buttons(self.button, self.close_button)
        self.button.clicked.connect(self._on_button)
        self.close_button.clicked.connect(self.dismiss)
        self._kind = HINT
        self._closable = False
        self._action: str | None = None
        self._topic: str | None = None
        self._sheet = ""
        self.retranslate()
        self._restyle()

    # --- what it shows --------------------------------------------------

    @property
    def kind(self) -> str:
        return self._kind

    @property
    def action(self) -> str | None:
        """What the button does, or None without a button."""
        return self._action

    @property
    def topic(self) -> str | None:
        return self._topic

    @property
    def closable(self) -> bool:
        return self._closable

    def is_showing(self) -> bool:
        """A notice is on the strip (shown, and with a text)."""
        return not self.isHidden() and bool(self.text())

    def say(self, text: str, kind: str = HINT, *, closable: bool = True,
            action: str | None = None, button_text: str = "",
            topic: str | None = None) -> bool:
        """Show `text` as a notice of `kind` - unless a failure is on show
        and this is none, nor a success of the failure's `topic`: then
        nothing changes, and the answer is False."""
        if (kind != FAILURE and self._kind == FAILURE and self.is_showing()
                and not (kind == SUCCESS and topic is not None and topic == self._topic)):
            return False
        super().setText(text)
        self._kind = kind
        self._closable = closable
        self._action = action
        self._topic = topic
        if action is not None:
            self.button.setText(button_text)
            self.button.adjustSize()
        self.button.setEnabled(True)
        self.button.setVisible(action is not None)
        self.close_button.setVisible(closable)
        self._restyle()
        self._place_buttons()
        self.setVisible(True)
        return True

    def offer(self, text: str, button_text: str, action: str = UNDO,
              topic: str | None = EDITING) -> None:
        """A success with its button beside it - "Rückgängig" after a
        hand-made change (Auftrag Abschnitt 196, Etappe 2)."""
        self.say(text, SUCCESS, action=action, button_text=button_text, topic=topic)

    def setText(self, text: str) -> None:
        """A plain hint without button or cross - what every writer did up
        to Aufgabe 535, and what a test still may. The window's writers go
        through `say`."""
        super().setText(text)
        self._kind = HINT
        self._closable = False
        self._action = self._topic = None
        self.button.setVisible(False)
        self.close_button.setVisible(False)
        self._restyle()

    def dismiss(self) -> None:
        """The cross: the notice goes, whatever its kind."""
        self.setText("")
        self.setVisible(False)

    def filter_changed(self) -> None:
        """The filter changed: a hint or a success goes, as every notice
        did up to 535; a failure stays, and progress goes at its end."""
        if self._kind in (HINT, SUCCESS):
            self.setVisible(False)

    def take_back(self, topic: str) -> None:
        """What a notice about `topic` reported has been overcome - the
        connection stands, a patch arrived: it goes, failure or not."""
        if self._topic == topic and self.is_showing():
            self.dismiss()

    def set_action_enabled(self, enabled: bool) -> None:
        """The button's action can be carried out now, or not (B6:
        "Noch einmal senden" is locked while a patch is on its way)."""
        self.button.setEnabled(enabled)

    def state(self) -> dict:
        """What is on show, for a strip that takes this one's place."""
        return {"text": self.text(), "kind": self._kind, "closable": self._closable,
                "action": self._action, "button_text": self.button.text(),
                "topic": self._topic, "showing": self.is_showing()}

    def restore(self, state: dict) -> None:
        if state.get("showing"):
            self.say(state["text"], state["kind"], closable=state["closable"],
                     action=state["action"], button_text=state["button_text"],
                     topic=state["topic"])

    def retranslate(self) -> None:
        self.close_button.setToolTip(texts.NOTICE_CLOSE)

    # --- drawing --------------------------------------------------------

    def _left(self) -> int:
        return self.PADDING_X + self.fontMetrics().horizontalAdvance(SIGNS[self._kind]) + self.MARGIN

    def _right(self) -> int:
        """The room right of the text: the button and the cross with a
        `MARGIN` on each side of each, as `_place_buttons` sets them."""
        parts = []
        if self._action is not None:
            parts.append(self.button.sizeHint().width())
        if self._closable:
            parts.append(self.CLOSE_PX)
        if not parts:
            return self.PADDING_X
        return sum(parts) + self.MARGIN * (len(parts) + 1)

    def _restyle(self) -> None:
        sheet = strip_stylesheet(self.objectName(), self._kind, self._left(), self._right())
        if sheet != self._sheet:
            self._sheet = sheet
            self.setStyleSheet(sheet)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # Again here and when shown: the button learns its size from the
        # window's style sheet only once the strip is inside the window.
        self._restyle()
        self._place_buttons()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._restyle()
        self._place_buttons()

    def _place_buttons(self) -> None:
        # setGeometry rather than move(): `move` is a file operation to the
        # write guard's name check (tests/test_protection.py).
        x = self.width() - self.MARGIN
        if self._closable:
            x -= self.CLOSE_PX
            self.close_button.setGeometry(x, max(0, (self.height() - self.CLOSE_PX) // 2),
                                          self.CLOSE_PX, self.CLOSE_PX)
            x -= self.MARGIN
        if self._action is not None:
            size = self.button.sizeHint()
            x -= size.width()
            self.button.setGeometry(x, max(0, (self.height() - size.height()) // 2),
                                    size.width(), size.height())

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self.text():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colour = QColor(COLOURS[self._kind][1])
        metrics = self.fontMetrics()
        sign = SIGNS[self._kind]
        # The first line of the text, which the label centres vertically.
        room = self.contentsRect()
        block = metrics.boundingRect(0, 0, room.width(), 100_000,
                                     int(Qt.TextFlag.TextWordWrap), self.text()).height()
        top = room.top() + max(0, (room.height() - block) // 2)
        if metrics.inFont(sign):
            painter.setFont(self.font())
            painter.setPen(colour)
            painter.drawText(QPointF(self.PADDING_X, top + metrics.ascent()), sign)
        else:
            # Painted where the font has no such sign (a setting of
            # Aufgabe 536, B2): a triangle, a tick or a ring, the size of
            # a capital letter, on the first line.
            side = metrics.capHeight() + 2
            box = QRectF(self.PADDING_X, top + metrics.ascent() - side + 1, side, side)
            paint_sign(painter, box, self._kind, colour)
        painter.end()

    def _on_button(self) -> None:
        if self._action is not None:
            self.action_requested.emit(self._action)


def paint_sign(painter: QPainter, box: QRectF, kind: str, colour: QColor) -> None:
    """The sign of `kind` drawn into `box`, for a font without the glyph."""
    pen = QPen(colour, max(1.0, box.width() / 8))
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if kind == FAILURE:
        path = QPainterPath(QPointF(box.center().x(), box.top()))
        path.lineTo(box.bottomRight())
        path.lineTo(box.bottomLeft())
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(box.center().x(), box.top() + box.height() * 0.35),
                         QPointF(box.center().x(), box.top() + box.height() * 0.7))
    elif kind == SUCCESS:
        painter.drawPolyline([QPointF(box.left(), box.top() + box.height() * 0.55),
                              QPointF(box.left() + box.width() * 0.4, box.bottom()),
                              QPointF(box.right(), box.top())])
    else:
        painter.drawEllipse(box)
        painter.drawLine(QPointF(box.center().x(), box.top() + box.height() * 0.45),
                         QPointF(box.center().x(), box.top() + box.height() * 0.8))
        painter.drawPoint(QPointF(box.center().x(), box.top() + box.height() * 0.25))
