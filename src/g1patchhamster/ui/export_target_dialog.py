"""Asking which of the export targets the copies should go into.

Built and laid out after `port_dialog.py`, which is the other dialog that
shows a handed-in list and asks for one row out of it: same margins and
spacing, the same Cancel-then-confirm button row, the same `objectName`s
so the tests can find the parts, and the same rule that the choice hangs
on the *selection* rather than on the current row.

**It asks and nothing else.** Targets and preselection are handed in, the
chosen entry is handed back; this dialog copies no file, reads no
settings and stores nothing. What happens after a target is chosen is
Schritt 2's (Bauvorlage in Bericht 332).

**One row may be preselected here**, unlike in `port_dialog.py`: the
Auftraggeber decided on 2026-09-25 that the last used target opens
selected, and that a preselection which is no longer in the list leaves
the dialog with nothing selected and the confirm button disabled. Which
target was last used is not this dialog's business either - it arrives as
the `preselected` argument.

**Selection, not current row.** A `QListWidget` that is given focus makes
its first row current on its own, with nothing selected and nobody having
clicked - measured for Aufgabe 165, written down in `port_dialog.py`,
Suchtext ``sets its current row to 0 on its own``. Reading the selection
is what keeps that from looking like a choice here too, and it is why the
opening focus goes to the list only when a row really is preselected.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from PySide6.QtCore import QModelIndex, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
)

from g1patchhamster.index.roots import Root
from g1patchhamster.ui import texts, theme

#: How many rows fit before the list starts scrolling. Chosen so that the
#: window stays a window with a long list; there is no decision behind the
#: number itself.
VISIBLE_ROWS = 5

#: Where the `Root` of a row is kept, so that the answer is the entry that
#: was handed in rather than the text that was drawn from it.
TARGET_ROLE = Qt.ItemDataRole.UserRole + 1

PADDING_X = 10
PADDING_Y = 6
GAP = 2


def row_lines(target: Root) -> tuple[str, str]:
    """The two lines a row shows: the name, and the path under it.

    One place rather than two, because the delegate paints these and the
    item carries the same pair as its text - that is what Qt's keyboard
    search and the accessibility tree read. Built apart so that a test
    reads what is drawn and not a second string beside it.
    """
    return target.label, str(target.path)


def _fonts() -> tuple[QFont, QFont]:
    """Name and path, after `folder_list.py`: the same two-line row.

    Qt's own list item draws one string in one font, and two lines in one
    font is what the first render of this dialog showed - four lines of
    equal weight for two entries, with nothing saying where one row ended
    and the next began.
    """
    name = QFont()
    name.setBold(True)
    path = QFont()
    path.setPointSizeF(max(6.0, path.pointSizeF() - 1))
    return name, path


class TargetDelegate(QStyledItemDelegate):
    """One export target per row: the name, and the path under it."""

    def sizeHint(self, option, index) -> QSize:
        name, path = _fonts()
        height = (QFontMetrics(name).height() + GAP + QFontMetrics(path).height()
                  + 2 * PADDING_Y)
        # Width 0 rather than the option's - see `folder_list.py`, Suchtext
        # ``Width 0, not option.rect.width()``: the option's width put a
        # horizontal scrollbar under the list.
        return QSize(0, height)

    def paint(self, painter: QPainter, option, index: QModelIndex) -> None:
        target: Root = index.data(TARGET_ROLE)
        if target is None:  # pragma: no cover - only if the model is empty
            return super().paint(painter, option, index)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if selected:
            painter.fillRect(option.rect, QColor(theme.SELECTED_ROW))

        name_text, path_text = row_lines(target)
        name_font, path_font = _fonts()
        name_metrics, path_metrics = QFontMetrics(name_font), QFontMetrics(path_font)
        x = option.rect.x() + PADDING_X
        y = option.rect.y() + PADDING_Y
        width = max(0, option.rect.right() - PADDING_X - x)

        painter.setFont(name_font)
        painter.setPen(QColor(theme.SELECTED_ROW_TEXT if selected else theme.TEXT))
        painter.drawText(
            QRect(x, y, width, name_metrics.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            name_metrics.elidedText(name_text, Qt.TextElideMode.ElideRight, width),
        )

        # Elided from the left, like the folder list: the end of a path
        # says which folder it is, the beginning says which disk, and when
        # only one fits it is the end that identifies it.
        painter.setFont(path_font)
        painter.setPen(QColor(theme.TEXT_DIM))
        painter.drawText(
            QRect(x, y + name_metrics.height() + GAP, width, path_metrics.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            path_metrics.elidedText(path_text, Qt.TextElideMode.ElideLeft,
                                    width),
        )
        painter.restore()


class ExportTargetDialog(QDialog):
    """Ask which export target, and hand the answer back.

    `targets` is the list of export targets to offer, in the order they
    should appear; `preselected` is the path of the one to open selected,
    or `None`. A path that is not among the targets selects nothing - the
    decision of 2026-09-25, and the case that arises when a remembered
    target has since been removed from the folder list.
    """

    def __init__(self, targets: Sequence[Root],
                 preselected: Path | str | None = None, parent=None):
        super().__init__(parent)
        self._targets = tuple(targets)
        self._choice: Root | None = None
        self.setWindowTitle(texts.EXPORT_TARGET_TITLE)
        self.setStyleSheet(theme.stylesheet())
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        self._hint = QLabel(texts.EXPORT_TARGET_HINT)
        self._hint.setObjectName("mutedText")
        self._hint.setWordWrap(True)
        layout.addWidget(self._hint)

        self._list = QListWidget()
        self._list.setObjectName("exportTargetList")
        self._list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self._list.setItemDelegate(TargetDelegate(self._list))
        self._list.setUniformItemSizes(True)
        # Nothing here scrolls sideways: both lines elide, so a horizontal
        # bar could only ever hide something.
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for target in self._targets:
            # Name over path. The name is what the folder list calls this
            # entry and two entries may well carry the same one; the path
            # is what tells them apart, so a row showing only one of them
            # could not always be told from its neighbour.
            item = QListWidgetItem()
            item.setData(TARGET_ROLE, target)
            item.setText("\n".join(row_lines(target)))
            self._list.addItem(item)
        self._list.itemSelectionChanged.connect(self._sync_buttons)
        layout.addWidget(self._list, 1)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton(texts.EXPORT_TARGET_CANCEL)
        cancel.setObjectName("exportTargetCancel")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self._ok = QPushButton(texts.EXPORT_TARGET_OK)
        self._ok.setObjectName("exportTargetOk")
        self._ok.clicked.connect(self.accept)
        buttons.addWidget(self._ok)
        layout.addLayout(buttons)

        row = self._row_of(preselected)
        if row is None:
            # Nothing preselected, so the focus stays off the list: a
            # focused list would make its first row current, and a
            # highlighted first row is what a preselection looks like.
            cancel.setFocus()
        else:
            self._list.setCurrentRow(row)
            self._list.setFocus()
        self._size_list()
        self._sync_buttons()

    # --- the list ------------------------------------------------------

    def _row_of(self, preselected: Path | str | None) -> int | None:
        """Which row carries `preselected`, or `None` for none of them.

        Compared as `Path`, which settles separators and a trailing one;
        nothing is resolved against the disk, so a symlink and its target
        are two different entries here. The paths being compared both come
        from the folder list, where they are stored as they were entered.
        """
        if preselected is None:
            return None
        wanted = Path(preselected)
        for row, target in enumerate(self._targets):
            if Path(target.path) == wanted:
                return row
        return None

    def _size_list(self) -> None:
        """Whole rows, and at most `VISIBLE_ROWS` of them.

        Fixed rather than capped: a maximum alone left the height to the
        layout, which gave the list four rows and the top of a fifth -
        measured on the check image with eight targets, where the fifth
        path was cut off halfway. A height of whole rows also keeps the
        window small when there are only two.
        """
        if not self._targets:
            return
        rows = min(len(self._targets), VISIBLE_ROWS)
        height = self._list.sizeHintForRow(0) * rows + 2 * self._list.frameWidth()
        self._list.setFixedHeight(height)

    def _sync_buttons(self, *_args: object) -> None:
        self._ok.setEnabled(self.selected() is not None)

    def select(self, index: int) -> None:
        """Pick row `index` - also the way a test picks one."""
        self._list.setCurrentRow(index)

    def selected(self) -> Root | None:
        """The target the list has selected right now, or `None`.

        Selection, not current row - see the module docstring. This is
        what the confirm button follows; what the caller reads afterwards
        is `choice()`, which is empty until the dialog was confirmed.
        """
        rows = [index.row() for index in self._list.selectedIndexes()]
        if len(rows) != 1:
            return None
        return self._targets[rows[0]]

    # --- the result ----------------------------------------------------

    def choice(self) -> Root | None:
        """The confirmed target, or `None` if the dialog was not confirmed.

        Separate from `selected()` on purpose: a cancelled dialog may well
        have had a row selected, and reading the selection afterwards
        would turn a cancel into a choice.
        """
        return self._choice

    def accept(self) -> None:
        """Keep the chosen target, then close."""
        target = self.selected()
        if target is None:
            # Reachable only if something called `accept` directly; the
            # button is disabled without a selection.
            return
        self._choice = target
        super().accept()

    def reject(self) -> None:
        """Close and hand nothing back.

        Explicit, although `QDialog.reject` would do it: `_choice` is set
        nowhere but in `accept`, and this override is where a reader looks
        to check that.
        """
        super().reject()
