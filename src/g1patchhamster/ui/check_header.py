"""A table header whose first section carries a tick box.

Ticking 200 filtered rows one at a time is not a workflow, and the archive
has 50681 of them - so the header offers "all of these at once". **All of
*these*: the rows currently listed, never the whole archive.** That
distinction is the whole risk of the control, so it is said in three
places - the tooltip, the notice the window shows after a click, and the
count on the export button itself.

**Two states since Aufgabe 570** (decision B6 of 2026-10-28): a tick while
any patch is selected, listed or held outside the filter, and empty while
none is. A tick takes every selection away when clicked, an empty box ticks
the rows listed (`MainWindow._on_toggle_all_visible`). Up to 569 a third
state, a dash, said that some of the listed rows were ticked - and the box
was not told of a single tick at all, so it stood empty with three of ten
ticked (Bericht 570).

The box is painted rather than placed: QHeaderView has no widgets, and a
QCheckBox floated on top of a section would need repositioning on every
resize, sort and column move. Painting is what a header section does
anyway.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHeaderView, QStyle, QStyleOptionViewItem

from g1patchhamster.ui import theme

#: Fallback size, used only if the style declines to answer where a row's
#: tick box goes. The real geometry comes from `_box_for`.
BOX_SIZE = 14

#: Where the tick's three points sit inside a 14x14 box. Copied from
#: assets/check.svg so the header's tick is the same shape as the one the
#: stylesheet paints in the rows - two ticks of different shapes in one
#: column would read as two different meanings.
_TICK = ((3.2, 7.3), (5.8, 9.9), (10.8, 4.4))
_TICK_BOX = 14.0


class CheckHeader(QHeaderView):
    """Horizontal header with a tick box in one section: Checked or
    Unchecked."""

    #: True to tick every listed row, False to take every selection away.
    toggled_all = Signal(bool)

    def __init__(self, section: int, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._section = section
        self._state = Qt.CheckState.Unchecked
        self.setSectionsClickable(True)

    def set_state(self, state: Qt.CheckState) -> None:
        if state != self._state:
            self._state = state
            self.updateSection(self._section)

    @property
    def state(self) -> Qt.CheckState:
        return self._state

    # --- painting -----------------------------------------------------

    def _box_for(self, rect: QRect) -> QRectF:
        """Where to paint, asked of the style rather than guessed.

        The rows' tick boxes are placed by the style, not by us, and simply
        centring in the section put the header box 5px to the left of them
        and 2px smaller - visible as a broken vertical line, reported by the
        Auftraggeber. Asking `SE_ItemViewItemCheckIndicator` the same
        question the rows ask means the two cannot drift apart again when
        the theme, the style or the row height changes.

        Only the horizontal geometry is taken from the answer; the header is
        a different height than a row, so the box is centred vertically here.
        """
        option = QStyleOptionViewItem()
        option.rect = QRect(rect)
        option.features |= QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        view = self.parentWidget() or self
        placed = self.style().subElementRect(
            QStyle.SubElement.SE_ItemViewItemCheckIndicator, option, view
        )

        if placed.isEmpty():
            box = QRectF(0, 0, BOX_SIZE, BOX_SIZE)
            box.moveCenter(QRectF(rect).center())
            return box

        box = QRectF(placed)
        box.moveTop(rect.y() + (rect.height() - box.height()) / 2.0)
        return box

    def paintSection(self, painter: QPainter, rect: QRect, index: int) -> None:
        super().paintSection(painter, rect, index)
        if index != self._section:
            return

        box = self._box_for(rect)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        ticked = self._state != Qt.CheckState.Unchecked
        fill = theme.SELECTED if ticked else theme.CONTROL
        border = theme.SELECTED if ticked else theme.CHECK_BORDER
        painter.setBrush(QColor(fill))
        painter.setPen(QPen(QColor(border), 1))
        painter.drawRoundedRect(box.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)

        if ticked:
            # The tick is scaled with the box: the style decides the size
            # now, and a fixed 14px tick inside a 16px box would sit
            # noticeably off-centre.
            scale = box.width() / _TICK_BOX
            path = QPainterPath()
            path.moveTo(box.x() + _TICK[0][0] * scale, box.y() + _TICK[0][1] * scale)
            for x, y in _TICK[1:]:
                path.lineTo(box.x() + x * scale, box.y() + y * scale)
            pen = QPen(QColor("#FFFFFF"), 1.8)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

        painter.restore()

    # --- interaction --------------------------------------------------

    def mousePressEvent(self, event) -> None:
        # The left button only (Aufgabe 371): since the header has a context
        # menu ("Zurücksetzen auf Vorgabe"), a right click on this section
        # opens it - and must not also tick every visible row on the way.
        if (event.button() == Qt.MouseButton.LeftButton
                and self.logicalIndexAt(event.position().toPoint()) == self._section):
            # Anywhere in the section, not just the 14 painted pixels: the
            # section is only 28px wide and aiming at half of it with a
            # mouse is a needless test of accuracy.
            self.toggled_all.emit(self._state != Qt.CheckState.Checked)
            return
        super().mousePressEvent(event)
