"""Clickable filter pills and the flow layout that wraps them.

Qt ships no flow layout, so FlowLayout below is the well-known
QLayout-subclass pattern: lay items left to right, wrap when the row is
full, and report the resulting height via heightForWidth().

PillButton is painted by hand rather than styled with QSS. Two reasons:

1. **The selected state must not be carried by colour alone.** Everything
   else in this UI follows that rule - tag chips differ from category
   chips by shape first, colour second - and a filter pill that only turns
   red would fail for colour-blind users. **A chosen pill looks as a
   chosen row of the column browser does** (decision of the Auftraggeber
   of 2026-10-20 on the check images of Aufgabe 500, Punkt 4): the dark red
   ground of the current row of the list, `SELECTED_ROW`, and a bar of 3 px
   in `SELECTED` at its left edge - the bar is the mark that is not a
   colour (Auftrag 198.3 N3; for the browser accepted by the Auftraggeber
   on 2026-10-20). No checkmark: up to Aufgabe 499 one was drawn on a
   filled `SELECTED` pill with white type.
2. **Its width must not change when toggled.** Nothing appears on
   selection that would widen the pill and reflow the whole grid under the
   cursor: the bar lies on the pill's own edge. Up to Aufgabe 499 the room
   of the checkmark, 14 px, was reserved permanently and left empty when
   unselected; it went with the checkmark (G3b of the check images).

The red of the bar is the theme's `SELECTED` - oklch(0.58 0.143 27), the
same hue as the oklch(0.5 0.13 27) originally specified, lifted in
lightness so it still reads against a dark panel. See `theme.py` for the
measurements behind that. It means "selected" and nothing else anywhere in
the application - list chips stay grey (category) and blue (tag), and the
gold accent is for titles and actions. Computed with
`theme.contrast_ratio` (Bericht 500, p4-kontraste): the type 8.41:1 on the
ground, the bar 2.29:1 on it - as in the browser.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QLayout, QSizePolicy, QWidget

from g1patchhamster.ui import theme

#: The bar at the left edge of a chosen pill.
ACCENT = QColor(theme.SELECTED)
# Hover brightens the *ring*, not the fill, of a chosen pill - as it did
# while the fill was SELECTED and had no room to move (theme.py explains).
ACCENT_RING = QColor(theme.SELECTED_RING)
#: The ground of a chosen pill: that of a chosen row of the column browser
#: (ui/browser.py), the current row of the list.
CHOSEN_FILL = QColor(theme.SELECTED_ROW)

IDLE_FILL = QColor(theme.CONTROL)
IDLE_HOVER = QColor(theme.CONTROL_HOVER)
IDLE_BORDER = QColor(theme.BORDER_HI)
IDLE_TEXT = QColor(theme.TEXT)
#: The wording of a pill at 0 that is not chosen (`PillButton.set_muted`):
#: the colour the column browser sets its rows at 0 in. 5.04:1 on the
#: idle fill (measured, Aufgabe 442); on the hover fill it would be
#: 4.34:1, so a pill under the mouse is set in the usual colour.
MUTED_TEXT = QColor(theme.TEXT_MUTED)

PILL_HEIGHT = 22
#: The light rounding of the tag chips in the list's column "Kategorien"
#: (ui/delegates.py, TAG_RADIUS), not a capsule - which would be half the
#: height, 11 (decision of 2026-10-11, Aufgabe 436). The size of a pill
#: does not depend on it.
PILL_RADIUS = 3
PILL_PADDING_X = 8
#: The bar of a chosen pill, as wide as that of a chosen row of the
#: browser (ui/browser.py, BAR). It lies inside the padding.
BAR = 3


def widest_rendering(text: str, metrics) -> str:
    """The same text with every digit swapped for the widest one.

    Reserving width from the number itself would assume digits are equally
    wide, which holds in most fonts and is not promised by any. Swapping
    them makes the reservation true whatever font the platform hands us,
    and keeps the thousands separators exactly where the real number puts
    them.
    """
    widest = max("0123456789", key=metrics.horizontalAdvance)
    return "".join(widest if character.isdigit() else character for character in text)


class PillButton(QAbstractButton):
    def __init__(self, label: str, value: str, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setText(label)
        self.value = value
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        #: Width held free regardless of the current wording - see reserve_for.
        self._reserved = 0
        self._muted = False

    @property
    def muted(self) -> bool:
        return self._muted

    def set_muted(self, muted: bool) -> None:
        """Set the wording back, as the column browser does with a row at
        0 (Auftrag Abschnitt 217.3 (4)): there is nothing to find behind
        this pill just now. Chosen it looks like any chosen one, and its
        size does not change. For the tag pills, which stand there for
        the whole vocabulary whether or not a patch carries the tag
        (Aufgabe 442).

        **A pill at 0 cannot be chosen** (decision P4 of 2026-10-13,
        Aufgabe 448; up to then it could be clicked, and listed nothing):
        muted and not chosen, it is switched off - no click, no key and
        no stop of the Tab key reaches it. **One that is chosen stays a
        pill whatever its number**: chosen and fallen to 0 through
        another choice it can be unchosen, or there would be no way out
        of that state. It is switched on again the moment its number is
        above 0. How it looks at 0 is as before; only the brighter fill
        under the mouse and the hand are gone, which said "click me".

        Called with every number that is written, also where the number
        stays what it was: whether the pill is chosen may have changed
        since."""
        if muted != self._muted:
            self._muted = muted
            self.update()
        available = self.isChecked() or not muted
        if available != self.isEnabled():
            self.setEnabled(available)
            if available:
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
            self.update()

    def reserve_for(self, text: str) -> None:
        """Hold width for the widest wording this pill will ever show.

        The live counters rewrite the number on every filter click, and
        without this the pill resizes with it: 11 of the 12 category pills
        changed width on a single click (Effect 106->83px), and the whole
        grid reflowed under the cursor. That is the same defect point 2 of
        the module docstring keeps away, arriving through the label instead
        of the state.

        The text is drawn left-aligned, so the wording never moves - only
        the number's right edge sits further in when the count is smaller.
        """
        self._reserved = self.fontMetrics().horizontalAdvance(text)
        self.updateGeometry()

    def sizeHint(self) -> QSize:
        width = max(self.fontMetrics().horizontalAdvance(self.text()), self._reserved)
        return QSize(width + 2 * PILL_PADDING_X, PILL_HEIGHT)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Not while it is switched off (`set_muted`): it does not answer.
        hovered = self.underMouse() and self.isEnabled()
        if self.isChecked():
            # As a chosen row of the column browser (point 1 above).
            fill = CHOSEN_FILL
            border = ACCENT_RING if hovered else CHOSEN_FILL
            text_colour = IDLE_TEXT
        else:
            fill = IDLE_HOVER if hovered else IDLE_FILL
            border = IDLE_BORDER
            text_colour = MUTED_TEXT if self._muted and not hovered else IDLE_TEXT

        rect = self.rect().adjusted(0, 0, -1, -1)
        painter.setPen(QPen(border))
        painter.setBrush(fill)
        painter.drawRoundedRect(rect, PILL_RADIUS, PILL_RADIUS)

        if self.isChecked():
            # The bar at the left edge, inside the rounding of the pill.
            outline = QPainterPath()
            outline.addRoundedRect(QRectF(rect), PILL_RADIUS, PILL_RADIUS)
            painter.save()
            painter.setClipPath(outline)
            painter.fillRect(QRectF(0, 0, BAR, self.height()), ACCENT)
            painter.restore()

        text_rect = QRect(PILL_PADDING_X, 0, self.width() - 2 * PILL_PADDING_X, self.height())
        painter.setPen(QPen(text_colour))
        painter.drawText(
            text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.text()
        )

    def enterEvent(self, event):  # repaint for hover
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)


class FlowLayout(QLayout):
    def __init__(self, parent=None, margin: int = 0, spacing: int = 6):
        super().__init__(parent)
        self._items: list = []
        self._spacing = spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._layout(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._layout(rect, apply=True)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        return size + QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

    def _layout(self, rect: QRect, apply: bool) -> int:
        margins = self.contentsMargins()
        effective = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x, y, row_height = effective.x(), effective.y(), 0

        for item in self._items:
            hint = item.sizeHint()
            if x > effective.x() and x + hint.width() > effective.right():
                x = effective.x()
                y += row_height + self._spacing
                row_height = 0
            if apply:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self._spacing
            row_height = max(row_height, hint.height())

        return y + row_height - rect.y() + margins.bottom()


class PillGrid(QWidget):
    """Container that actually grows to fit its wrapped pills.

    A plain QWidget does not pass its layout's heightForWidth() upwards, so
    the enclosing QGroupBox sized itself to something smaller than the
    content and simply clipped the last row of pills - caught on a
    screenshot, invisible in the tests. Declaring heightForWidth on both the
    size policy and the widget is what makes the group box grow."""

    def __init__(self, spacing: int = 6, parent=None):
        super().__init__(parent)
        self._flow = FlowLayout(self, margin=0, spacing=spacing)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def add_pill(self, pill: PillButton) -> None:
        self._flow.addWidget(pill)

    def take_pill(self, pill: PillButton) -> None:
        """The counterpart of `add_pill`: the pill leaves the grid and is
        disposed of, and the grid asks for its new height - a row of
        pills may have gone with it (Aufgabe 450).

        `hide()` first, as in `detail._empty` (and in the filter line up to Aufgabe 498):
        `addWidget` shows a widget later, through a queued call, and a
        pill added and taken away again before that call ran came up as a
        window of its own and took the keyboard from the main window
        (measured, Aufgabe 450 - the next Strg+Z went nowhere). The
        queued call leaves alone what was hidden explicitly."""
        self._flow.removeWidget(pill)
        pill.hide()
        pill.setParent(None)
        pill.deleteLater()
        self.updateGeometry()

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._flow.heightForWidth(width)

    def sizeHint(self) -> QSize:
        width = self.width() or 280
        return QSize(width, self._flow.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def resizeEvent(self, event) -> None:
        """Ask for a new height whenever the width changes.

        The other half of the fix described above, and without it the
        first half is worse than useless. `sizeHint` answers for
        `self.width()`, and at build time that is Qt's default 640 rather
        than the ~240 this panel actually gives it: twelve category pills
        fit three rows at 640 and need six at 240, so the group box
        reserved three rows and clipped the rest. What the Auftraggeber
        saw on 2026-08-13 was six categories and six tags where there are
        twelve and fifteen.

        It healed itself on the first filter click, which is what made it
        look like a loading problem rather than a layout one: any later
        relayout re-ran `sizeHint` with the real width and the box grew.
        Now the real width announces itself the moment it arrives.

        Guarded on the width alone. Height changes are the *result* of
        this call, and reacting to them would be a loop.
        """
        super().resizeEvent(event)
        if event.oldSize().width() != event.size().width():
            self.updateGeometry()
