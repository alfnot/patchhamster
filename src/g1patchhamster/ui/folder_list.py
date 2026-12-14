"""The list of folders in the settings dialog.

Two lines per entry, because a path alone does not tell you what a folder
is *for* and a name alone does not tell you where it is:

    Eigene Patches        34 Patches   [lesen] [Exportziel]
    ~/Musik/G1

The count is the most useful thing on the row. It answers "did I pick the
right folder" without closing the dialog and counting rows in the list
behind it - which is what this replaced.

A delegate rather than item widgets, for the two fonts: Qt's own list item
draws one string in one font, and the muted path under the name is what
makes the row scannable. Not for virtualisation - there are at most 20 of
these (roots.MAX_ROOTS), and that limit exists for quite different reasons.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QModelIndex, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate

from g1patchhamster.index.roots import Root
from g1patchhamster.ui import texts, theme

ROOT_ROLE = Qt.ItemDataRole.UserRole + 1

PADDING_X = 10
PADDING_Y = 6
GAP = 2
#: Up to how many entries the settings dialog opens high enough to show
#: without scrolling, whatever the font (`RootListWidget.lacking`; Aufgabe
#: 495, Punkt 6, a Setzung): the five folders of the Auftraggeber and one
#: more.
ROWS_IN_SIGHT = 6
#: Room left below the last of them, so that its path does not sit on the
#: frame of the list (Aufgabe 495, Punkt 6; a Setzung).
ROOM_BELOW = 8
BADGE_PADDING = 5
BADGE_GAP = 4
BADGE_RADIUS = 3


@dataclass(frozen=True)
class RootEntry:
    """A root plus what the index knows about it."""

    root: Root
    #: Readable rows of the folder - what the count says (Bericht 402, G.1
    #: Frage 8). None: none, or not known.
    count: int | None = None
    #: Rows of the folder in the index, readable or not (Aufgabe 416). None
    #: or 0: none, or not known.
    rows: int | None = None
    #: A run of the window has read the folder (`MainWindow._folders_read`,
    #: Aufgabe 413) - what the invitation in the middle goes by too.
    was_read: bool = False

    def badges(self) -> tuple[str, ...]:
        found = []
        if self.root.read:
            found.append(texts.SETTINGS_ROLE_READ)
        if self.root.write:
            found.append(texts.SETTINGS_ROLE_WRITE)
        # No "protected" badge (Aufgabe 306, Z1): under β it is what every
        # entry without "export target" is, and a badge on nearly every row
        # says nothing.
        return tuple(found)

    def count_text(self) -> str:
        """What stands right of the name. "Not read yet" only where it is
        true (Aufgabe 416; Bericht 415, G.1 Frage 1, "a"): until then it
        stood for every entry without a readable row - a folder read and
        empty, one with unreadable files only, a plain export target."""
        if self.count:
            if self.count == 1:
                return texts.SETTINGS_FOLDERS_COUNT_ONE
            return texts.SETTINGS_FOLDERS_COUNT.format(count=texts.grouped(self.count))
        if self.rows:
            # Rows, none readable: all of them, as the middle counts them.
            if self.rows == 1:
                return texts.SETTINGS_FOLDERS_COUNT_UNREADABLE_ONE
            return texts.SETTINGS_FOLDERS_COUNT_UNREADABLE.format(count=texts.grouped(self.rows))
        if not self.root.read:
            # Nothing is read from it; the badge says what it is.
            return ""
        if self.was_read:
            return texts.SETTINGS_FOLDERS_COUNT_READ_EMPTY
        return texts.SETTINGS_FOLDERS_COUNT_UNKNOWN


def _fonts() -> tuple[QFont, QFont]:
    name = QFont()
    name.setBold(True)
    path = QFont()
    path.setPointSizeF(max(6.0, path.pointSizeF() - 1))
    return name, path


class RootDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index) -> QSize:
        name, path = _fonts()
        height = (QFontMetrics(name).height() + GAP + QFontMetrics(path).height()
                  + 2 * PADDING_Y)
        # Width 0, not option.rect.width(). Returning the option's width
        # made the item as wide as the widest rect the view had ever asked
        # about, which pushed a horizontal scrollbar under the list and cut
        # the badges off the right-hand end - visible in the first render.
        # Zero means "no preference"; the row then gets the viewport.
        return QSize(0, height)

    def paint(self, painter: QPainter, option, index: QModelIndex) -> None:
        entry: RootEntry = index.data(ROOT_ROLE)
        if entry is None:  # pragma: no cover - only if the model is empty
            return super().paint(painter, option, index)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if selected:
            painter.fillRect(option.rect, QColor(theme.SELECTED_ROW))

        name_font, path_font = _fonts()
        name_metrics, path_metrics = QFontMetrics(name_font), QFontMetrics(path_font)
        x = option.rect.x() + PADDING_X
        y = option.rect.y() + PADDING_Y
        right = option.rect.right() - PADDING_X

        # Badges first, from the right, so the name below knows where to
        # stop rather than being drawn over.
        badge_left = right
        painter.setFont(path_font)
        for text in reversed(entry.badges()):
            width = path_metrics.horizontalAdvance(text) + 2 * BADGE_PADDING
            box = QRect(badge_left - width, y, width, path_metrics.height())
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.CHIP_FILL))
            painter.drawRoundedRect(box, BADGE_RADIUS, BADGE_RADIUS)
            painter.setPen(QColor(theme.CHIP_TEXT))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)
            badge_left = box.x() - BADGE_GAP

        count = entry.count_text()
        count_width = path_metrics.horizontalAdvance(count)
        painter.setPen(QColor(theme.TEXT_MUTED))
        painter.drawText(
            QRect(badge_left - count_width - BADGE_GAP, y, count_width,
                  path_metrics.height()),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, count,
        )
        name_right = badge_left - count_width - 2 * BADGE_GAP

        painter.setFont(name_font)
        painter.setPen(QColor(theme.SELECTED_ROW_TEXT if selected else theme.TEXT))
        painter.drawText(
            QRect(x, y, max(0, name_right - x), name_metrics.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            name_metrics.elidedText(entry.root.label, Qt.TextElideMode.ElideRight,
                                    max(0, name_right - x)),
        )

        # The path, elided from the left: the end of a path says which
        # folder it is, the beginning says which disk, and when only one
        # fits it is the end that identifies it.
        painter.setFont(path_font)
        painter.setPen(QColor(theme.TEXT_DIM))
        path_y = y + name_metrics.height() + GAP
        painter.drawText(
            QRect(x, path_y, right - x, path_metrics.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            path_metrics.elidedText(str(entry.root.path),
                                    Qt.TextElideMode.ElideLeft, right - x),
        )
        painter.restore()


def role_hint(read: bool, write: bool, rescan: bool) -> str | None:
    """What an entry with these ticks is told about its exports, or None.

    One rule for the "Ordner" sub-dialog and the tooltip here, so the two
    cannot disagree. Only "read" and "export target" together bring the
    exports back into the list - a folder that is not read is never read,
    "checked at every start" or not (Bericht 376, B.3; W1, accepted). And
    only with "checked at every start" too do they come back at the next
    start; without it, only while the folder has never been read
    (Bericht 376, D.3) - a hint of its own since Aufgabe 377, U2.
    """
    if not (read and write):
        return None
    return texts.SETTINGS_ROLE_DUPLICATES if rescan else texts.SETTINGS_ROLE_NOT_CHECKED


def _tooltip(entry: RootEntry) -> str | None:
    # A tooltip rather than a second line: it applies to two of twenty
    # entries at most, and a line nobody needs would push the rest of the
    # list out of view.
    return role_hint(entry.root.read, entry.root.write, entry.root.rescan)


class RootListWidget(QListWidget):
    """The folder list. Knows nothing about settings - it is handed entries
    and hands back the roots, so the dialog stays the only place that
    stores anything."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("rootList")
        self.setItemDelegate(RootDelegate(self))
        self.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.setUniformItemSizes(True)
        # Nothing here scrolls sideways: every part of a row either elides
        # (the name, the path) or sits against the right edge (count,
        # badges), so a horizontal bar could only ever hide something.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWordWrap(False)

    def show_entries(self, entries: list[RootEntry]) -> None:
        remembered = self.currentRow()
        self.clear()
        for entry in entries:
            item = QListWidgetItem()
            item.setData(ROOT_ROLE, entry)
            tip = _tooltip(entry)
            if tip:
                item.setToolTip(tip)
            self.addItem(item)
        if entries:
            self.setCurrentRow(min(max(remembered, 0), len(entries) - 1))

    def lacking(self) -> int:
        """How many pixels the list lacks to show its entries, up to
        `ROWS_IN_SIGHT`, without a scroll bar and with `ROOM_BELOW` under
        the last - 0 where they fit. The settings dialog opens that much
        higher (`SettingsDialog._fit_list`; Aufgabe 495, Punkt 6)."""
        shown = min(self.count(), ROWS_IN_SIGHT)
        if not shown:
            return 0
        needed = sum(self.sizeHintForRow(row) for row in range(shown)) + ROOM_BELOW
        return max(0, needed - self.viewport().height())

    def retranslate(self) -> None:
        """Put the items' tooltips into the active language (Aufgabe 373,
        S2).

        The rows need nothing: `RootDelegate.paint` reads badges and count
        from the active language every time it draws. The tooltip is the one
        text stored on the item, and it kept the language the list was
        filled in. Set on the items that are there rather than through
        `show_entries`, which clears the list - and with it where the list
        was scrolled to.
        """
        for row in range(self.count()):
            item = self.item(row)
            tip = _tooltip(item.data(ROOT_ROLE))
            if tip:
                item.setToolTip(tip)
        self.viewport().update()

    def entries(self) -> list[RootEntry]:
        return [self.item(i).data(ROOT_ROLE) for i in range(self.count())]

    def roots(self) -> list[Root]:
        return [entry.root for entry in self.entries()]

    def selected_entry(self) -> RootEntry | None:
        item = self.currentItem()
        return None if item is None else item.data(ROOT_ROLE)
