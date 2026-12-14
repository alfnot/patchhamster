"""A filter section that can be folded away, without hiding what it does.

Folding a filter is only safe if the folded header still says that the
section is filtering. Auftrag 18.1 is the cautionary tale: hit counts that
nobody could predict, because it was not visible what was actually being
filtered. A collapsed "Quelle" that quietly excluded a collection would be
the same mistake with a nicer excuse, so `set_title` puts the state into
the header - "2 von 3".

Qt's own QGroupBox.setCheckable(True) is deliberately not used. There the
tick means "this group is active", and unticking hides the contents as a
side effect - so the control would read as "switch the filter off" while
actually meaning "fold it up". Two different statements on one checkbox is
exactly the ambiguity this class exists to avoid.

Since Aufgabe 443 the section stands in a box of its own, titled
"Quelle", beside the box of the three confidence levels (`PairRow`;
decision of 2026-10-12, E2). The box says what the section is, so the
header says only how much of it is chosen - "alle 3", "2 von 3" - and the
tick boxes open inside that box. In Aufgabe 440 the header shared a row
with "Duplikate ausblenden" in the other box, and opened, the collections
stood under that tick box as if they belonged to it.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QSizePolicy, QToolButton, QVBoxLayout, QWidget


class CollapsibleSection(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)

        self._header = QToolButton()
        self._header.setObjectName("collapsibleHeader")
        self._header.setCheckable(True)
        self._header.setChecked(False)
        self._header.setText(title)
        self._header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._header.setArrowType(Qt.ArrowType.RightArrow)
        self._header.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header.toggled.connect(self._on_toggled)

        self._body = QWidget()
        self._body.setVisible(False)
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(14, 2, 6, 4)
        self._body_layout.setSpacing(4)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._header)
        outer.addWidget(self._body)

    def add_widget(self, widget: QWidget) -> None:
        self._body_layout.addWidget(widget)

    def set_title(self, title: str) -> None:
        """What the header says - the state of what is folded below it.

        Called on every filter change, not once at build time - a header
        that still said "2 von 3" after the third box was ticked back on
        would be worse than no header at all.
        """
        self._header.setText(title)

    @property
    def is_expanded(self) -> bool:
        return self._header.isChecked()

    def set_expanded(self, expanded: bool) -> None:
        self._header.setChecked(expanded)

    def _on_toggled(self, expanded: bool) -> None:
        self._body.setVisible(expanded)
        self._header.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )


class _PairLayout(QLayout):
    """Lays two boxes out side by side, or one below the other while the
    width is too small for both - a function of the width alone, like the
    FlowLayout of the pills (ui/pills.py), with no state to lag behind.

    That matters: the panel stands in a scroll area whose bar comes and
    goes with the height this layout asks for, and takes 11 px of width
    when it comes. A first version held the two widths as stretch factors
    and set them after each resize; asked for its height at a width it
    did not have yet, it answered with the factors of the width before,
    and at the very width where the bar appears the two answers took
    turns without end (measured in Aufgabe 443 with
    tests/test_ui_widths.py: 10239 passes within one call).
    """

    def __init__(self, parent: QWidget, spacing: int, left_needs: Callable[[], int] | None):
        super().__init__(parent)
        self._items: list = []
        self._spacing = spacing
        self._left_needs = left_needs
        self.setContentsMargins(0, 0, 0, 0)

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
        return self._place(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._place(rect, apply=True)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        """As narrow as the wider of the two: stacked, it needs no more."""
        size = QSize()
        for index, item in enumerate(self._items):
            if not item.isEmpty():
                size = size.expandedTo(QSize(self._need(index), item.minimumSize().height()))
        return size

    def _need(self, index: int) -> int:
        if index == 0 and self._left_needs is not None:
            return self._left_needs()
        return self._items[index].minimumSize().width()

    def _widths(self, width: int) -> list[tuple[object, int]] | None:
        """Each box on show with the width it gets side by side, or None
        where they have to be stacked."""
        shown = [(item, self._need(index)) for index, item in enumerate(self._items)
                 if not item.isEmpty()]
        if len(shown) != 2:
            return None
        (first, first_need), (second, second_need) = shown
        room = width - self._spacing
        if first_need + second_need > room:
            return None
        # Half each - unless one needs more than its half.
        left = min(max(room // 2, first_need), room - second_need)
        return [(first, left), (second, room - left)]

    def stacked(self, width: int) -> bool:
        return self._widths(width) is None

    @staticmethod
    def _height(item, width: int) -> int:
        return item.heightForWidth(width) if item.hasHeightForWidth() else item.sizeHint().height()

    def _place(self, rect: QRect, apply: bool) -> int:
        beside = self._widths(rect.width())
        if beside is not None:
            # As high as the higher one, both: two boxes of one row.
            height = max(self._height(item, width) for item, width in beside)
            x = rect.x()
            for item, width in beside:
                if apply:
                    item.setGeometry(QRect(x, rect.y(), width, max(height, rect.height())))
                x += width + self._spacing
            return height
        y = rect.y()
        for item in self._items:
            if item.isEmpty():
                continue
            height = self._height(item, rect.width())
            if apply:
                item.setGeometry(QRect(rect.x(), y, rect.width(), height))
            y += height + self._spacing
        return max(0, y - self._spacing - rect.y())


class PairRow(QWidget):
    """Two boxes side by side - one below the other while the row is too
    narrow for both.

    Side by side each takes half of the row, unless one needs more than
    its half; then that one gets what it needs and the other the rest.
    Below 1600 px of window width the filter panel is some 310 px wide,
    and "Duplikate ausblenden" in the one box and an opened "Quelle" with
    a name like "Nord G1 Patches Sorted" in the other need about 430
    (measured in Aufgabe 443): squeezed into one row, the wording of the
    tick boxes would be cut off. So the two are stacked while the row
    has less than both need.

    What a box needs is its least width, or what `left_needs` answers
    for the left one. A box of pills has to be asked that way: a PillGrid
    wraps, and gives as its least width the one it happens to have
    (ui/pills.py).

    A widget around the layout for the reason PillGrid is one: a plain
    QWidget does not pass its layout's height-for-width upwards.
    """

    def __init__(self, left: QWidget, right: QWidget, spacing: int,
                 left_needs: Callable[[], int] | None = None, parent=None):
        super().__init__(parent)
        self._pair = _PairLayout(self, spacing, left_needs)
        self._pair.addWidget(left)
        self._pair.addWidget(right)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    @property
    def is_stacked(self) -> bool:
        return self._pair.stacked(self.width())

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._pair.heightForWidth(width)

    def sizeHint(self) -> QSize:
        width = self.width() or 280
        return QSize(width, self._pair.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:
        return QSize(self._pair.minimumSize().width(), self.sizeHint().height())

    def resizeEvent(self, event) -> None:
        # Another width, another height - see PillGrid.resizeEvent.
        super().resizeEvent(event)
        if event.oldSize().width() != event.size().width():
            self.updateGeometry()
