"""A tick box whose wording wraps where the width is too small for it.

Made for the toggle under the column browser (Aufgabe 490): since decision
(18) of 2026-10-17 it reads "Ohne Wahl alle Patches zeigen (auch die ohne
Kategorie)", and "where the text does not fit the width, it wraps; it is
shortened only after asking". A `QCheckBox` never wraps: it asks for its
whole wording on one line as its least width, and the filter panel - 320 px
at its narrowest - would have grown for it.
"""

from __future__ import annotations

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QCheckBox, QSizePolicy, QStyle, QStyleOptionButton, QStylePainter


class WrappingCheckBox(QCheckBox):
    """A `QCheckBox` that paints its wording on as many lines as its width
    needs, breaking between words.

    **The size it asks for does not depend on how it is wrapped now** - a
    function of the width alone (`heightForWidth`), as the flow of the pill
    grids is (ui/pills.py): set as wrapped text, a new line would change
    the hint, the layout would give another width, and the two could rock.
    Its wish is the wording on one line; its least width is that of its
    longest word.

    `text()` is the whole wording, as written: the breaks exist only where
    it is painted. A click anywhere on it - on the second line too - ticks
    it, as one on the one line of a `QCheckBox` does."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        # Preferred upwards too: a QCheckBox is Fixed there, and a layout
        # holds a Fixed widget to the height of its hint - one line,
        # whatever `heightForWidth` says (measured, Aufgabe 490).
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        policy.setHorizontalPolicy(QSizePolicy.Policy.Preferred)
        policy.setVerticalPolicy(QSizePolicy.Policy.Preferred)
        self.setSizePolicy(policy)

    # --- the lines -----------------------------------------------------------

    def _chrome(self) -> int:
        """The width that is not wording: box, gap, margins - what the one
        line asks for beyond its text."""
        return super().sizeHint().width() - self.fontMetrics().horizontalAdvance(self.text())

    def lines(self, width: int) -> list[str]:
        """The wording broken for `width`: as many words on each line as fit
        in the room beside the box; a word longer than the room stands alone
        on its line."""
        room = width - self._chrome()
        metrics = self.fontMetrics()
        lines: list[str] = []
        for word in self.text().split(" "):
            if lines and metrics.horizontalAdvance(f"{lines[-1]} {word}") <= room:
                lines[-1] = f"{lines[-1]} {word}"
            else:
                lines.append(word)
        return lines or [""]

    # --- size ----------------------------------------------------------------

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        one = super().sizeHint().height()
        metrics = self.fontMetrics()
        return one + (len(self.lines(width)) - 1) * metrics.lineSpacing()

    def minimumSizeHint(self) -> QSize:
        """As narrow as its longest word, as low as one line: the height
        for the width it gets comes from `heightForWidth`. The height at
        its least width - a word on each line - stood here first, and the
        filter panel asked a hundred pixels more than its content needed
        (the interim run of Aufgabe 490)."""
        metrics = self.fontMetrics()
        widest = max((metrics.horizontalAdvance(word) for word in self.text().split(" ")), default=0)
        return QSize(self._chrome() + widest, super().sizeHint().height())

    # --- drawing and clicking -------------------------------------------------

    def paintEvent(self, _event) -> None:
        painter = QStylePainter(self)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = "\n".join(self.lines(self.width()))
        painter.drawControl(QStyle.ControlElement.CE_CheckBox, option)

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)
