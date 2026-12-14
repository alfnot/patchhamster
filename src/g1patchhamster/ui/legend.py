"""Legend for the module fingerprint strip (Auftrag 17.2).

The strip encodes module classes as colour, and until now the only place
that said which colour meant what was a tooltip - which you have to know
exists before you can find it. A coloured band nobody can decode is
decoration, not information.

Utility deliberately keeps its entry although it is colourless on purpose
(43.4% of all modules, see modules/classes.py): a legend that skipped it
would leave the widest band of a typical strip unexplained.

**Seven entries since Aufgabe 542, in columns** (Entscheide des
Auftraggebers vom 2026-10-25, E2, E3 and the answer to H1, C). "unbekannt"
is gone: type 6 is the only type id the catalog does not resolve
(`classes.class_of`), and since Aufgabe 512 the strip leaves it out
(`fingerprint.class_counts_for`) - measured in Bericht 542 over the 291
files under tests/reference and doku: 38 hold a type 6, no strip draws a
band for it. Its colour and the class stay; only the legend no longer
names a band that is not drawn. Until then the eight entries wrapped like
text (`FlowLayout`), so no entry stood under another.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QLayout, QSizePolicy, QWidget

from g1patchhamster.modules.catalog import load_catalog
from g1patchhamster.modules.classes import (
    _BY_CATALOG_CATEGORY,
    _CLOCK_MODULE_NAMES,
    CLASS_ORDER,
    EFFECT,
    LFO,
    SEQUENCER,
    UNKNOWN,
    UTILITY,
    class_of,
)
from g1patchhamster.ui import texts, theme

SWATCH = 10
GAP = 5
SPACING = GAP + 3

#: The classes the legend names, in the order the bands are drawn.
LEGEND_CLASSES = tuple(name for name in CLASS_ORDER if name != UNKNOWN)

#: Four columns where they fit, else three (Antwort zu H1, C: 4 + 3, below
#: that 3 + 3 + 1). Two and one only so that no width ever overlaps.
COLUMN_CHOICES = (4, 3, 2, 1)

#: The classes whose name does not say which catalog groups they gather
#: (E4): they get a tooltip, the other three do not - theirs would repeat
#: the label (Aufgabe 422, B.4).
_EXPLAINED = (LFO, EFFECT, SEQUENCER, UTILITY)

#: The catalog spells its sequencer group "Seqencer" (see classes.py);
#: the tooltip shows the word (Antwort zu E4).
_GROUP_SHOWN = {"Seqencer": "Sequencer"}


def group_tooltip(class_name: str) -> str:
    """The catalog groups one class gathers, read from modules/classes.py.

    "LFO, Morph" for LFO/Mod, "Sequencer, Clock-Module" for
    Sequencer/Clock - the groups in the order `_BY_CATALOG_CATEGORY` lists
    them, then the clock modules if `class_of` puts them in this class.
    Which clock modules leave which group (ClkGen and ClkRndGen the LFO
    group, ClkDiv and ClkDivFix the Logic group) is left to classes.py and
    Bericht 542 (Antwort zu E4). Empty for the classes not in `_EXPLAINED`.

    The same in both languages but for the clock modules:

    >>> [group_tooltip(name) for name in LEGEND_CLASSES if name != SEQUENCER]
    ['', '', '', 'LFO, Morph', 'Audio', 'Logic, Mixer, In/Out, Control']
    """
    if class_name not in _EXPLAINED:
        return ""
    parts = [_GROUP_SHOWN.get(group, group)
             for group, name in _BY_CATALOG_CATEGORY.items() if name == class_name]
    clocks = {class_of(type_id) for type_id, module in load_catalog().items()
              if module.name in _CLOCK_MODULE_NAMES}
    if class_name in clocks:
        parts.append(texts.LEGEND_CLOCK_MODULES)
    return ", ".join(parts)


class _Entry(QWidget):
    """One swatch plus its label, painted rather than styled: a QLabel with
    a coloured pixmap would need one pixmap per entry per theme change."""

    def __init__(self, class_name: str, parent=None):
        super().__init__(parent)
        self._class_name = class_name
        self._colour = QColor(theme.FINGERPRINT.get(class_name, theme.FINGERPRINT["unknown"]))
        # No tooltip from Aufgabe 422 (B.4) to 541: it repeated the label
        # painted beside the swatch. Since Aufgabe 542 (E4) the four classes
        # that gather catalog groups say which.
        self._label = texts.MODULE_CLASS_LABELS.get(class_name, class_name)
        self.setToolTip(group_tooltip(class_name))

    def sizeHint(self) -> QSize:
        metrics = QFontMetrics(self.font())
        return QSize(SWATCH + GAP + metrics.horizontalAdvance(self._label), max(SWATCH, 14))

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._colour)
        top = (self.height() - SWATCH) // 2
        painter.drawRect(QRect(0, top, SWATCH, SWATCH))
        painter.setPen(QColor(theme.TEXT_MUTED))
        painter.drawText(
            QRect(SWATCH + GAP, 0, self.width() - SWATCH - GAP, self.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._label,
        )


def column_widths(widths: list[int], columns: int) -> list[int]:
    """Each column as wide as its widest entry, entries row by row.

    >>> column_widths([73, 46, 74, 71, 50, 117, 51], 4)
    [73, 117, 74, 71]
    >>> column_widths([73, 46, 74, 71, 50, 117, 51], 3)
    [73, 50, 117]
    """
    return [max(widths[column::columns]) for column in range(columns)]


def columns_for(widths: list[int], width: int, spacing: int = SPACING) -> int:
    """The most columns of `COLUMN_CHOICES` that fit into `width`.

    Measured at "Sans" 10 (Bericht 542): four need 359 px in German and
    354 px in English, three 256 and 253; the legend has 602 px at 1920
    and 350 (de) or 294 px (en) in the narrowest window.

    >>> columns_for([73, 46, 74, 71, 50, 117, 51], 602)
    4
    >>> columns_for([73, 46, 74, 71, 50, 117, 51], 350)
    3
    """
    for columns in COLUMN_CHOICES:
        if sum(column_widths(widths, columns)) + (columns - 1) * spacing <= width:
            return columns
    return 1


class _ColumnLayout(QLayout):
    """The entries row by row in columns, so that they stand under each
    other - a function of the width alone, like `FlowLayout`."""

    def __init__(self, parent=None, spacing: int = SPACING):
        super().__init__(parent)
        self._items: list = []
        self._spacing = spacing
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
        return self._layout(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._layout(rect, apply=True)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        """One column: the widest entry. From the hints - an entry has no
        minimum of its own, so `item.minimumSize()` is 0 x 0."""
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.sizeHint())
        return size

    def columns(self, width: int) -> int:
        return columns_for([item.sizeHint().width() for item in self._items], width,
                           self._spacing)

    def _layout(self, rect: QRect, apply: bool) -> int:
        if not self._items:
            return 0
        hints = [item.sizeHint() for item in self._items]
        columns = self.columns(rect.width())
        lefts, x = [], rect.x()
        for column_width in column_widths([hint.width() for hint in hints], columns):
            lefts.append(x)
            x += column_width + self._spacing
        row_height = max(hint.height() for hint in hints)
        rows = -(-len(self._items) // columns)
        if apply:
            for index, (item, hint) in enumerate(zip(self._items, hints)):
                row, column = divmod(index, columns)
                item.setGeometry(QRect(lefts[column], rect.y() + row * (row_height + self._spacing),
                                       hint.width(), row_height))
        return rows * row_height + (rows - 1) * self._spacing


class FingerprintLegend(QWidget):
    """The seven named module classes in CLASS_ORDER, in columns.

    Same order as the bands are drawn in, so reading the legend row by
    row is reading a strip left to right.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        columns = _ColumnLayout(self)
        for class_name in LEGEND_CLASSES:
            columns.addWidget(_Entry(class_name, self))
        self._flow = columns
        # Height for width on the policy as well as on the widget - the
        # same pair `PillGrid` needs, for the reason given there.
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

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

        **The defect of Auftrag Abschnitt 198.4, mended in Aufgabe 371.**
        `sizeHint` answers for the width the legend has, but nothing told
        the layout when that width changed, so the panel kept the height
        of the first width it was asked at: three rows at the 280 px it
        is built with, where a 640 px panel needs one. Measured on the old
        code with the panel at 640 px: 44 px reserved for nothing, and on
        a full panel that was 22 to 44 px of scrolling (Bericht 362, D.1).
        `PillGrid.resizeEvent` had been mended the same way for the same
        reason; the legend was missed.

        Guarded on the width alone: a height change is the result of this
        call, and reacting to it would be a loop.
        """
        super().resizeEvent(event)
        if event.oldSize().width() != event.size().width():
            self.updateGeometry()
