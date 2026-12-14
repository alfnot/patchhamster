"""Chip rendering for the category column.

Auftrag 14.1: every category of a patch is shown, as chips side by side.
Auftrag 14.2: a patch without any category must be visually distinct from
a patch in some catch-all category - here: a dashed, unfilled outline with
muted italic text, versus solid filled chips for real categories.

Real categories deliberately share one chip colour instead of getting one
colour each. With twelve Oberkategorien, per-category colours would compete
with the determined/undetermined contrast that Auftrag 14.2 actually asks
for, and would imply a grouping the data does not carry. The category name
is already written in the chip.

**Tags** (added 2026-08-07) share this column, drawn after the category
chips, and differ from them in three independent ways so the two never
blur together: square corners instead of a pill, a blue tint instead of
grey, and a leading "#". Shape alone carries the distinction, so it also
works in greyscale and for colour-blind viewers.

Tags are *filled*, not outlined, on purpose. This column already uses
"filled = present, hollow = absent" - the undetermined marker is the hollow
one. An outlined tag would put a present property into the visual language
of absence, which is exactly what Auftrag 14.2 is trying to keep apart.

**An own category** ("Live-Set", Etappe I) is a category and keeps the
pill and the fill, for the same reason - but a muted turquoise tint and a
ring half again as thick tell it from the fixed ones at a glance (Aufgabe
491, S-3; the colour since Aufgabe 495, Punkt 7, `theme.OWN_CHIP_FILL`). No sign before its name: the
Auftraggeber asked for none.

**A pencil button at the right of the cell** (Aufgabe 611; decisions E1 to
E4 of 2026-11-01 and H-1 to H-9 on its HALT): while the pointer is over the
cell of a patch, an 18 x 18 button with a pencil stands at its right end; a
click on the button - pressed and released on it - opens the frame of that
row, the way of the double click and F2 (`edit_requested`, hung by the
window on `PatchTableView.assign_requested`). Its room is always kept free
(P1): the chips end `EDIT_BUTTON_ROOM` earlier, hovered or not, so nothing
jumps. Gold like the headphones, never red: in the red row a red button
would vanish (Bericht 611, A2).
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QModelIndex, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QAbstractItemView, QStyle, QStyledItemDelegate,
                               QStyleOptionViewItem, QToolTip)

from g1patchhamster.ui import connect_button, fingerprint, preview_state, texts, theme
from g1patchhamster.ui.model import (
    CHIPS_ROLE,
    COL_CATEGORIES,
    COPIES_ROLE,
    FINGERPRINT_ROLE,
    OWN_CHIPS_ROLE,
    ROW_ROLE,
    TAGS_ROLE,
    UNDETERMINED_ROLE,
)

CHIP_HEIGHT = 18
CHIP_RADIUS = 9
CHIP_PADDING_X = 6
CHIP_SPACING = 4
ROW_MARGIN_X = 4
#: The pencil button at the right of the cell of the categories (Aufgabe
#: 611, H-1 (a) of 2026-11-01): as high as a chip, and square - the size K2
#: of Bericht 611. The click takes the button itself (H-3 (a)).
EDIT_BUTTON_SIZE = CHIP_HEIGHT
#: Kept free at the right of every cell of the categories for it, with the
#: gap before it (P1, H-5 (a)): the chips end there, hovered or not.
EDIT_BUTTON_ROOM = EDIT_BUTTON_SIZE + 4

CHIP_FILL = QColor(theme.CHIP_FILL)
CHIP_TEXT = QColor(theme.CHIP_TEXT)
CHIP_BORDER = QColor(theme.CHIP_BORDER)

OWN_CHIP_FILL = QColor(theme.OWN_CHIP_FILL)
OWN_CHIP_TEXT = QColor(theme.OWN_CHIP_TEXT)
OWN_CHIP_BORDER = QColor(theme.OWN_CHIP_BORDER)
#: The ring of an own category's chip, against the 1 px of the others.
OWN_CHIP_BORDER_WIDTH = 1.5

UNDETERMINED_BORDER = QColor(theme.UNDETERMINED_BORDER)
UNDETERMINED_TEXT = QColor(theme.UNDETERMINED_TEXT)

OVERFLOW_TEXT = QColor(theme.OVERFLOW_TEXT)

TAG_RADIUS = 3
TAG_PADDING_X = 6
TAG_FILL = QColor(theme.TAG_FILL)
TAG_BORDER = QColor(theme.TAG_BORDER)
TAG_TEXT = QColor(theme.TAG_TEXT)
TAG_PREFIX = "#"

# Fingerprint strip: tall enough to read as a band, short enough to leave
# the row's alternating background visible above and below it.
STRIP_HEIGHT = 14

# The per-row preview button. Drawn, never a widget: 50681 rows would mean
# 50681 widgets, which is the exact problem QAbstractTableModel was chosen
# to avoid (see ui/model.py). Painting plus hit-testing in editorEvent
# costs nothing per row.
#
# **Headphones, not a play triangle** (Auftraggeber, 2026-08-09). A
# triangle is the generic "play" glyph and reads just as easily as
# "expand this row". An ear would be unambiguous but does not survive the
# size: rendered at the real 20x26 px it collapses into a blob, because an
# ear is carried by its inner whorl and that needs more pixels than a table
# row has. A speaker survives the size but means "volume" almost
# everywhere else. Headphones say "listen to this" and nothing else, and
# they are built from a plain arc and two rounded blocks, which stay
# legible small.
PREVIEW_BUTTON_WIDTH = 20
#: Width held free at the right of the name column for the duplicate mark.
DUPLICATE_MARK_WIDTH = 11
PREVIEW_BAND_RADIUS = 5.0
PREVIEW_CUP_WIDTH = 2.6
PREVIEW_CUP_HEIGHT = 4.5
#: The pen of the lines of a drawn glyph: the band of the headphones, and
#: the waves of the speaker before "Audio-Ausgang" in the detail panel
#: (`draw_speaker`, Aufgabe 474) - one width, so the two read as one family.
GLYPH_STROKE_WIDTH = 1.4

# The light at the headphones (Aufgabe 508, variant V3 of Bericht 505):
# a field in place of the headphones, 16 x 16 px with 4 px corners, and a
# dark sign in it drawn with a heavier pen than the glyphs - at this size
# the sign carries the state where the colour cannot (greyscale, colour
# blindness; Bericht 505, C). Geometry as in 505's `c_pruefbilder.py`.
PREVIEW_LIGHT_FIELD = 16.0
PREVIEW_LIGHT_RADIUS = 4.0
PREVIEW_SIGN_STROKE_WIDTH = 2.0
PREVIEW_LIGHT_COLOURS = {
    preview_state.SENDING: connect_button.PREVIEW_YELLOW,
    preview_state.UNCONFIRMED: connect_button.PREVIEW_YELLOW,
    preview_state.ARRIVED: connect_button.PREVIEW_GREEN,
    preview_state.FAILED: connect_button.PREVIEW_RED,
}

# The speaker, in parts of its height (Aufgabe 474, E3): a block for the
# magnet, a cone that widens to the full height, and two waves in front of
# it. Filled body, stroked waves - as the headphones are filled cups and a
# stroked band.
SPEAKER_BLOCK_WIDTH = 0.3
SPEAKER_BLOCK_HEIGHT = 0.4
SPEAKER_CONE_END = 0.62
SPEAKER_WAVES = (0.3, 0.62)
#: In pixels, not in parts of the height: how far the waves' centre stands
#: in front of the cone, so the inner wave does not touch it.
SPEAKER_WAVE_GAP = 0.9


class CategoryChipDelegate(QStyledItemDelegate):
    """Draws the column, and names what "+N" stands for.

    **The tooltip** (Auftrag Abschnitt 202.2 (16), Aufgabe 371): over a
    cell that shows "+N", the pointer gets the chips hidden behind it -
    categories and tags, in the order of the column - and nothing else;
    the file path it once carried below is gone from every cell (Aufgabe
    372). Over every other cell `helpEvent` hands it to Qt, and the model
    has no tooltip there. Which chips are hidden is worked out by the same
    walk that paints them (`_walk`), so the two cannot disagree.

    **The pencil button** (Aufgabe 611): drawn, never a widget, like the
    headphones - only in the row under the pointer, and only at a patch
    (not at the line "… weitere angewählt", where nothing opens). The same
    in every row, clicked, ticked or held (H-6 (a)), and beside an open
    frame too (H-7 (a)). Over the button its tooltip, over the rest of the
    cell the one of "+N" as before.
    """

    #: A click on the pencil button - pressed and released on the button
    #: of one row (H-4 (a)): the index of the cell of the categories.
    edit_requested = Signal(QModelIndex)

    def __init__(self, parent=None):
        super().__init__(parent)
        #: The row the pointer is over, -1 for none; whether it is over the
        #: button itself; and the row whose button was pressed, until the
        #: release - one of each, as `NameFingerprintDelegate._hover_row`.
        self._hover_row = -1
        self._over_button = False
        self._pressed_row = -1

    def edit_button_rect(self, option_rect) -> QRectF:
        """Where the button sits in a cell: at the right, inside the row
        margin, in the middle of the height. One place for painting,
        tooltip and click."""
        right = option_rect.right() - ROW_MARGIN_X
        return QRectF(right - EDIT_BUTTON_SIZE + 1,
                      option_rect.y() + (option_rect.height() - EDIT_BUTTON_SIZE) / 2,
                      EDIT_BUTTON_SIZE, EDIT_BUTTON_SIZE)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        # Selection/hover background first, so chips sit on top of it.
        self.initStyleOption(option, index)
        style = option.widget.style() if option.widget else None
        if style is not None:
            option.text = ""
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, option, painter, option.widget)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._walk(painter, option, index)
        painter.restore()
        if index.row() == self._hover_row and index.data(ROW_ROLE) is not None:
            self._draw_edit_button(
                painter, self.edit_button_rect(option.rect),
                selected=bool(option.state & QStyle.StateFlag.State_Selected),
                over=self._over_button,
                pressed=self._over_button and self._pressed_row == index.row())

    def _draw_edit_button(self, painter: QPainter, box: QRectF, *, selected: bool,
                          over: bool, pressed: bool) -> None:
        """The pencil, and around it the button while the pointer is on it.

        Gold, like the headphones (H-2 (a); `_draw_preview_button`): over
        the cell the pencil alone, in the muted text colour - in the row
        clicked in its text colour -; on the button a gold ring round a
        raised field and a gold pencil; pressed the field gold and the
        pencil dark. Not the red of the buttons of the window: pressed, a
        button there takes the colour of the row clicked, and a press
        always clicks the row - it would not show (Bericht 611, A2)."""
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        field = box.adjusted(0.5, 0.5, -0.5, -0.5)
        if pressed:
            painter.setPen(QPen(QColor(theme.ACCENT), 1))
            painter.setBrush(QColor(theme.ACCENT))
            painter.drawRoundedRect(field, 3, 3)
            colour = QColor(theme.BASE)
        elif over:
            painter.setPen(QPen(QColor(theme.ACCENT), 1))
            painter.setBrush(QColor(theme.CONTROL_HOVER))
            painter.drawRoundedRect(field, 3, 3)
            colour = QColor(theme.ACCENT)
        else:
            colour = QColor(theme.SELECTED_ROW_TEXT if selected else theme.TEXT_MUTED)
        # A slanted pencil, its point at the lower left: a point, a shaft
        # and the end, drawn along x and turned by 45 degrees - 16 px over
        # the diagonal, the pencil of Bericht 610 at 1.25.
        painter.translate(box.center())
        painter.rotate(-45)
        painter.scale(1.25, 1.25)
        half = 1.8
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawPolygon(QPolygonF([QPointF(-6.5, 0.0), QPointF(-3.6, -half),
                                       QPointF(-3.6, half)]))
        painter.drawRect(QRectF(-2.8, -half, 7.0, 2 * half))
        painter.drawRect(QRectF(5.0, -half, 1.5, 2 * half))
        painter.restore()

    def editorEvent(self, event, model, option, index) -> bool:
        """Qt's place for mouse events inside a cell (H-4 (a)). A press on
        the button remembers the row and returns False, so the view clicks
        the row as it always did; the release on the button of the same
        row is the click - `edit_requested`. Dragged out of the button, or
        into it, nothing opens. The right button does nothing."""
        kind = event.type()
        if kind not in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            return False
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        inside = (index.data(ROW_ROLE) is not None
                  and self.edit_button_rect(option.rect).contains(event.position()))
        if kind == QEvent.Type.MouseButtonPress:
            self._pressed_row = index.row() if inside else -1
            self._repaint(option.widget)
            return False
        pressed, self._pressed_row = self._pressed_row, -1
        self._repaint(option.widget)
        if inside and pressed == index.row():
            self.edit_requested.emit(index.siblingAtColumn(COL_CATEGORIES))
            return True
        return False

    @staticmethod
    def _repaint(view) -> None:
        if isinstance(view, QAbstractItemView):
            view.viewport().update()

    def eventFilter(self, watched, event) -> bool:
        """Where the pointer is: over which row of this column, and whether
        over the button. Installed on the view's viewport by the window,
        like `NameFingerprintDelegate.eventFilter` - `editorEvent` hears
        neither the pointer leaving the column nor leaving the list.
        Swallows nothing.

        **A release forgets the press** unless it is on the cell pressed
        (H-B5 of Bericht 611): dragged into another row, the release never
        reaches `editorEvent` of the row pressed, and the press would stay
        remembered. A new press starts afresh; `editorEvent` sees it after
        this filter."""
        kind = event.type()
        view = watched.parent()
        if not isinstance(view, QAbstractItemView):
            return False
        hover, over = self._hover_row, self._over_button
        changed = False
        if kind in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress,
                    QEvent.Type.MouseButtonRelease):
            point = event.position()
            index = view.indexAt(point.toPoint())
            ours = (index.isValid() and view.itemDelegateForIndex(index) is self
                    and index.data(ROW_ROLE) is not None)
            hover = index.row() if ours else -1
            over = ours and self.edit_button_rect(view.visualRect(index)).contains(point)
            if kind == QEvent.Type.MouseButtonPress and self._pressed_row != -1:
                self._pressed_row = -1
                changed = True
            if (kind == QEvent.Type.MouseButtonRelease and self._pressed_row != -1
                    and not (ours and index.row() == self._pressed_row)):
                self._pressed_row = -1
                changed = True
        elif kind == QEvent.Type.Leave:
            hover, over = -1, False
            if self._pressed_row != -1:
                self._pressed_row = -1
                changed = True
        if (hover, over) != (self._hover_row, self._over_button) or changed:
            self._hover_row, self._over_button = hover, over
            watched.update()
        return False

    def hidden_chips(self, option: QStyleOptionViewItem, index) -> list[str]:
        """The labels "+N" stands for in this cell, as drawn; empty when
        everything fits."""
        option = QStyleOptionViewItem(option)
        self.initStyleOption(option, index)
        return self._walk(None, option, index)

    def helpEvent(self, event, view, option, index) -> bool:
        if (event is not None and event.type() == QEvent.Type.ToolTip
                and index.row() == self._hover_row and index.data(ROW_ROLE) is not None
                and self.edit_button_rect(option.rect).contains(QPointF(event.pos()))):
            # Over the button (H-9 (a), Bericht 611, A5: the frame edits the
            # categories, not the tags the cell shows too).
            QToolTip.showText(event.globalPos(), texts.CATEGORIES_EDIT_TOOLTIP, view,
                              self.edit_button_rect(option.rect).toRect())
            return True
        if event is not None and event.type() == QEvent.Type.ToolTip:
            hidden = self.hidden_chips(option, index)
            if hidden:
                QToolTip.showText(
                    event.globalPos(),
                    texts.CATEGORIES_HIDDEN_TOOLTIP.format(chips=", ".join(hidden)),
                    view, option.rect)
                return True
        return super().helpEvent(event, view, option, index)

    def _walk(self, painter, option, index) -> list[str]:
        """Lay the chips out left to right; draw them if `painter` is given.

        Returns the labels that did not fit and went into "+N". With no
        painter nothing is drawn - the tooltip's question is answered by
        exactly the arithmetic the picture was made with.
        """
        # The words, not the keys: an own category stands by its name
        # (`model.chip_labels`; decision (12), Aufgabe 490).
        categories: tuple[str, ...] = index.data(CHIPS_ROLE) or ()
        own: tuple[bool, ...] = index.data(OWN_CHIPS_ROLE) or ()
        undetermined: bool = bool(index.data(UNDETERMINED_ROLE))
        tags: tuple[str, ...] = index.data(TAGS_ROLE) or ()

        font = QFont(option.font)
        font.setPointSizeF(max(7.0, option.font.pointSizeF() - 1))
        if painter is not None:
            painter.setFont(font)
        metrics = QFontMetrics(font)

        rect = option.rect
        y = rect.y() + (rect.height() - CHIP_HEIGHT) / 2
        x = rect.x() + ROW_MARGIN_X
        # The room of the pencil button is always kept (P1, Aufgabe 611).
        limit = rect.right() - ROW_MARGIN_X - EDIT_BUTTON_ROOM

        hidden: list[str] = []
        if undetermined:
            # No room even for the marker: then no "+N" is drawn either,
            # and so nothing is reported hidden - no "+N", no tooltip.
            x = self._draw_undetermined(painter, metrics, x, y, limit)
        else:
            x = self._draw_chips(painter, metrics, x, y, limit, categories, tags, hidden, own)

        if x is not None and tags:
            self._draw_tags(painter, metrics, x, y, limit, tags, hidden)
        return hidden

    def _draw_chips(self, painter, metrics, x, y, limit, categories, tags, hidden, own=()):
        """Returns the new x, or None if the row already overflowed - in
        which case `hidden` has every label from this chip on. `own` says
        for each label whether it is an own category."""
        pending_tags = len(tags)
        for i, label in enumerate(categories):
            width = metrics.horizontalAdvance(label) + 2 * CHIP_PADDING_X
            # Anything still to draw after this chip needs room for a "+N".
            remaining = len(categories) - i - 1 + pending_tags
            overflow_width = (
                metrics.horizontalAdvance(f"+{remaining}") + CHIP_SPACING if remaining else 0
            )

            if x + width + overflow_width > limit:
                hidden.extend(categories[i:])
                hidden.extend(TAG_PREFIX + tag for tag in tags)
                if painter is not None:
                    self._draw_overflow(painter, x, y, limit, len(categories) - i + pending_tags)
                return None

            if painter is None:
                x += width + CHIP_SPACING
                continue
            chip = QRectF(x, y, width, CHIP_HEIGHT)
            if i < len(own) and own[i]:
                ring = QPen(OWN_CHIP_BORDER)
                ring.setWidthF(OWN_CHIP_BORDER_WIDTH)
                painter.setPen(ring)
                painter.setBrush(OWN_CHIP_FILL)
                # Inside the chip's box, as the thinner ring of the others.
                inset = (OWN_CHIP_BORDER_WIDTH - 1) / 2
                painter.drawRoundedRect(chip.adjusted(inset, inset, -inset, -inset),
                                        CHIP_RADIUS - inset, CHIP_RADIUS - inset)
                painter.setPen(QPen(OWN_CHIP_TEXT))
            else:
                painter.setPen(QPen(CHIP_BORDER))
                painter.setBrush(CHIP_FILL)
                painter.drawRoundedRect(chip, CHIP_RADIUS, CHIP_RADIUS)
                painter.setPen(QPen(CHIP_TEXT))
            painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, label)
            x += width + CHIP_SPACING
        return x

    def _draw_tags(self, painter, metrics, x, y, limit, tags, hidden):
        if painter is not None:
            font = painter.font()
            font.setItalic(False)
            painter.setFont(font)
        for i, tag in enumerate(tags):
            label = TAG_PREFIX + tag
            width = metrics.horizontalAdvance(label) + 2 * TAG_PADDING_X
            remaining = len(tags) - i - 1
            overflow_width = (
                metrics.horizontalAdvance(f"+{remaining}") + CHIP_SPACING if remaining else 0
            )

            if x + width + overflow_width > limit:
                hidden.extend(TAG_PREFIX + rest for rest in tags[i:])
                if painter is not None:
                    self._draw_overflow(painter, x, y, limit, len(tags) - i)
                return

            if painter is None:
                x += width + CHIP_SPACING
                continue
            chip = QRectF(x, y, width, CHIP_HEIGHT)
            painter.setPen(QPen(TAG_BORDER))
            painter.setBrush(TAG_FILL)
            painter.drawRoundedRect(chip, TAG_RADIUS, TAG_RADIUS)
            painter.setPen(QPen(TAG_TEXT))
            painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, label)
            x += width + CHIP_SPACING

    def _draw_overflow(self, painter, x, y, limit, count):
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(OVERFLOW_TEXT))
        painter.drawText(
            QRectF(x, y, max(0.0, limit - x), CHIP_HEIGHT),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"+{count}",
        )

    def _draw_undetermined(self, painter: QPainter | None, metrics: QFontMetrics, x: float, y: float, limit: float):
        label = texts.UNDETERMINED_LABEL
        width = min(metrics.horizontalAdvance(label) + 2 * CHIP_PADDING_X, max(0.0, limit - x))
        if width <= 0:
            return None
        if painter is None:
            return x + width + CHIP_SPACING
        chip = QRectF(x, y, width, CHIP_HEIGHT)

        pen = QPen(UNDETERMINED_BORDER)
        pen.setStyle(Qt.PenStyle.DashLine)
        pen.setWidthF(1.0)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(chip, CHIP_RADIUS, CHIP_RADIUS)

        font = painter.font()
        font.setItalic(True)
        painter.setFont(font)
        painter.setPen(QPen(UNDETERMINED_TEXT))
        painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, label)
        font.setItalic(False)  # tags drawn after this must not inherit italics
        painter.setFont(font)
        return x + width + CHIP_SPACING

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        return QSize(120, CHIP_HEIGHT + 8)


class NameFingerprintDelegate(QStyledItemDelegate):
    """The patch name, its module fingerprint, and a preview button.

    Auftrag 17.2: one segment per module, coloured by module class, so the
    inner structure of a patch is visible without reading anything. The
    band order is fixed (modules.classes.CLASS_ORDER) rather than sorted by
    size - a band has to keep its place from row to row, or two strips
    cannot be compared, and the fixed position is also the second,
    non-colour channel the palette needs (see ui/theme.py).

    Rows whose file does not parse get no strip rather than a wrong one.

    The preview button - a pair of headphones - sits between the strip and
    the name, as asked. It is painted rather than placed: one widget per
    row would be 50681 widgets.
    Clicks are resolved in `editorEvent`, which is where Qt offers mouse
    events for a cell, and `preview_requested` carries the row out.

    Selecting a row deliberately does *not* load anything - that is what
    this button is for. Selection shows the detail panel and nothing else
    (Auftraggeber, 2026-08-09).
    """

    #: Emitted with the PatchRow whose button was clicked.
    preview_requested = Signal(object)

    STRIP_MARGIN_X = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        #: Row index the pointer is over, for the hover highlight. -1 for
        #: none. Kept here rather than per row: only one can be hovered.
        self._hover_row = -1
        #: Whether the G1 connection is green (Aufgabe 219, C2): without
        #: it no row is playable, however well it parses - "ohne
        #: Verbindung kein Vorhoeren" (129.9). False until the window
        #: says otherwise, which is the safe direction: a dimmed button
        #: on a live connection costs a glance, an inviting button on a
        #: dead one costs a click and an error sentence.
        self._connected = False
        #: Whether the button is checking - then the dimmed headphones say
        #: nothing in their tooltip; "not connected" would be wrong.
        self._checking = False
        #: The controller's one light (`preview_state.Light`) and its lock
        #: (Aufgabe 508), told by the window like `_connected`. While
        #: locked, every headphone is dimmed and takes no click.
        self._light = None
        self._locked = False
        #: Where the pointer was last seen on the viewport, and whether the
        #: light that has just come still shows under the pointer resting
        #: on it - until it moves away from `_held_at` (Aufgabe 526, B1).
        self._pointer_at = None
        self._held = False
        self._held_at = None
        #: Whether previews go through Animatek NME (Aufgabe 509): then a
        #: 2.10 row is locked in the grey of "not playable", says why in
        #: its tooltip, and a click on it only asks the window for the
        #: sentence (B7) - nothing is sent.
        self._nme_route = False
        #: Whether the list hides duplicates (Aufgabe 611, D4 of Aufgabe
        #: 610 and E4): then every row stands for its group, and no row
        #: carries the duplicate mark. Told by the window like
        #: `set_connected`; False until then, the mark as before.
        self._hide_duplicates = False

    def set_nme_route(self, on: bool) -> None:
        """Told by the window on every change of the way and every
        rebuild, like `set_connected`. The courtesy; the guarantee is
        `NmeClient`'s own refusal of 2.10."""
        self._nme_route = bool(on)

    def set_hide_duplicates(self, on: bool) -> None:
        """Told by the window on every rebuild and every switch of
        "Duplikate ausblenden" (Aufgabe 611, D4; Bericht 610, B-9)."""
        self._hide_duplicates = bool(on)

    def _not_this_way(self, row) -> bool:
        """A 2.10 row while previews go through NME (Aufgabe 509, B7)."""
        return bool(self._nme_route and row is not None
                    and row.format_family == "2.10")

    def set_connected(self, connected: bool, checking: bool = False) -> None:
        """Told by the window on every connect-state change; this is the
        courtesy - the guarantee is the client's own raise."""
        self._connected = bool(connected)
        self._checking = bool(checking)

    def set_preview_light(self, light, locked: bool) -> None:
        """Told by the window whenever the controller's light or lock
        moves, and on every rebuild - a fresh delegate starts from the
        controller's truth, as with `set_connected`. The courtesy again:
        the guarantee is the controller's own refusal
        (`PreviewController.preview`).

        A green or red that has just come shows even under the pointer
        resting on the headphones, until the pointer first moves; from then
        on the gold headphones again (Aufgabe 526, B1: Bericht 525, F-1
        (b)). Only a new light starts that - the same light told again on a
        rebuild or a change of the lock does not."""
        if light != self._light:
            self._held = bool(light is not None and light.state in (
                preview_state.ARRIVED, preview_state.FAILED))
            self._held_at = self._pointer_at
        self._light = light
        self._locked = bool(locked)

    def _pointer_seen(self, point) -> bool:
        """The pointer at `point` on the viewport. True when that ends the
        hold of a light that has just come: the pointer has moved. A move
        to the place it already is - which Qt may send without a hand on
        the mouse - does not."""
        ended = self._held and point != self._held_at
        if ended:
            self._held = False
        self._pointer_at = point
        return ended

    def _light_state(self, row) -> str:
        light = self._light
        if row is None or light is None or light.key != row.file_id:
            return preview_state.FREE
        return light.state

    def _clickable(self, row) -> bool:
        return bool(row is not None and row.ok and self._connected
                    and not self._locked and not self._not_this_way(row))

    def can_preview(self, row) -> bool:
        """Whether a click on `row`'s headphones would send it now - asked
        by "Noch einmal senden" in the notice strip, which takes the same
        way (Aufgabe 536, B6)."""
        return self._clickable(row)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        self.initStyleOption(option, index)
        style = option.widget.style() if option.widget else None
        text = option.text
        if style is not None:
            option.text = ""
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, option, painter, option.widget)

        counts = index.data(FINGERPRINT_ROLE) or ()
        row = index.data(ROW_ROLE)
        rect = option.rect
        x = rect.x() + ROW_MARGIN_X

        painter.save()
        if counts:
            self._draw_strip(painter, counts, x, rect)
            x += fingerprint.STRIP_WIDTH + self.STRIP_MARGIN_X

        # The button keeps its place even for an unplayable patch, so the
        # names below each other still line up - it is drawn dimmed instead
        # of omitted. Dimmed as well while nothing is connected (C2), and
        # while another patch is on its way (Aufgabe 508, B1: the same
        # grey, the tooltip tells the three apart).
        playable = self._clickable(row)
        light = self._light_state(row)
        # The light that has just come is not hovered yet (Aufgabe 526, B1).
        held = self._held and light in (preview_state.ARRIVED, preview_state.FAILED)
        self._draw_preview_button(
            painter, QRectF(x, rect.y(), PREVIEW_BUTTON_WIDTH, rect.height()),
            playable=playable,
            hovered=(index.row() == self._hover_row and playable and not held),
            light=light,
        )
        x += PREVIEW_BUTTON_WIDTH + 4

        # The duplicate mark sits at the far right of the column, and the
        # name is elided to the space left over. Drawing it after the name
        # would put it on top of a long name; taking its width away first
        # means the two can never collide.
        # **Only while "Duplikate ausblenden" is off** (Aufgabe 611, D4 of
        # Aufgabe 610, E4): on, every row stands for its group, and the
        # name gets the mark's room. How many copies, the tooltip of the
        # name says either way (`DUPLICATE_TOOLTIP`).
        copies = index.data(COPIES_ROLE) or 1
        right = rect.right() - ROW_MARGIN_X
        if copies > 1 and not self._hide_duplicates:
            self._draw_duplicate_mark(
                painter,
                QRectF(right - DUPLICATE_MARK_WIDTH, rect.y(),
                       DUPLICATE_MARK_WIDTH, rect.height()),
            )
            right -= DUPLICATE_MARK_WIDTH + 4

        painter.setPen(QPen(option.palette.text().color()))
        painter.setFont(option.font)
        text_rect = QRectF(x, rect.y(), max(0.0, right - x), rect.height())
        metrics = QFontMetrics(option.font)
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            metrics.elidedText(text, Qt.TextElideMode.ElideRight, int(text_rect.width())),
        )
        painter.restore()

    def _draw_duplicate_mark(self, painter: QPainter, box: QRectF) -> None:
        """Two offset outlines - the ordinary "copy" shape.

        Nine rows in ten carry this mark (Bericht 610, A4, the asus index of
        2026-11-01: 60493 of 62716 rows listed with "Duplikate ausblenden"
        off - the only setting it is drawn in since Aufgabe 611; up to then
        also with it on, 20727 of 22950; "two thirds, 32938 of 50681 rows"
        stood here before), so it is drawn in the dim text colour and as
        outlines only. Anything
        louder would be a second fingerprint strip competing with the first,
        on most rows at once. It is never the sole carrier of the fact: the
        tooltip says how many copies there are, in words.
        """
        size = 7.0
        offset = 3.0
        top = box.y() + (box.height() - size - offset) / 2
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(theme.TEXT_DIM), 1))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.drawRect(QRectF(box.x() + offset, top, size, size))
        painter.drawRect(QRectF(box.x(), top + offset, size, size))

    def _draw_strip(self, painter: QPainter, counts, x: float, rect) -> None:
        # Square ends, no antialiasing: the bands are a few pixels wide and
        # rounded corners at that size just eat the colour they encode.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(Qt.PenStyle.NoPen)
        height = min(STRIP_HEIGHT, rect.height() - 6)
        y = rect.y() + (rect.height() - height) / 2
        for name, offset, width in fingerprint.bands(counts):
            painter.setBrush(QColor(theme.FINGERPRINT.get(name, theme.FINGERPRINT["unknown"])))
            painter.drawRect(QRectF(x + offset, y, width, height))

    def _draw_preview_button(self, painter, rect: QRectF, *, playable: bool,
                             hovered: bool, light: str = preview_state.FREE) -> None:
        """A pair of headphones: an arc for the band, two rounded blocks for
        the cups.

        Gold on hover, and it stayed gold when headings and buttons went red
        (Auftraggeber, 2026-08-11). This is the one affordance that lives
        *inside* a table row, and a row is the one thing that really is
        selected - a red glyph there would sit in a red fill and say the
        same word twice.

        **The light takes the headphones' place** (Aufgabe 508, variant V3
        of Bericht 505, Frage 4): a field in the colour, with a dark sign
        in it - three dots while yellow, a tick for green, a cross for red
        - so the state reads without colour too. Over green or red the
        pointer gets the gold headphones back, because a click there sends
        again (Frage 6 (a)). The red of the light is not the selection red
        the comment above keeps out of the row: it is lighter and carries
        a cross.
        """
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if light in preview_state.YELLOW or (
                light in (preview_state.ARRIVED, preview_state.FAILED)
                and not hovered):
            self._draw_light(painter, rect, light)
            return
        if not playable:
            colour = QColor(theme.UNDETERMINED_BORDER)
        elif hovered:
            colour = QColor(theme.ACCENT)
        else:
            colour = QColor(theme.TEXT_MUTED)

        cx = rect.x() + rect.width() / 2
        cy = rect.y() + rect.height() / 2
        r = PREVIEW_BAND_RADIUS

        # The band: an arc from about 20 to 160 degrees, so it ends where
        # the cups begin rather than running behind them.
        pen = QPen(colour)
        pen.setWidthF(GLYPH_STROKE_WIDTH)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), 20 * 16, 140 * 16)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        for left in (cx - r - 0.5, cx + r - PREVIEW_CUP_WIDTH + 0.5):
            painter.drawRoundedRect(
                QRectF(left, cy - 0.5, PREVIEW_CUP_WIDTH, PREVIEW_CUP_HEIGHT), 1.2, 1.2
            )

    def _draw_light(self, painter, rect: QRectF, light: str) -> None:
        """The field of variant V3 and its sign, centred on the button."""
        cx = rect.x() + rect.width() / 2
        cy = rect.y() + rect.height() / 2
        half = PREVIEW_LIGHT_FIELD / 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(PREVIEW_LIGHT_COLOURS[light]))
        painter.drawRoundedRect(QRectF(cx - half, cy - half, PREVIEW_LIGHT_FIELD,
                                       PREVIEW_LIGHT_FIELD),
                                PREVIEW_LIGHT_RADIUS, PREVIEW_LIGHT_RADIUS)
        dark = QColor(theme.BASE)
        pen = QPen(dark)
        pen.setWidthF(PREVIEW_SIGN_STROKE_WIDTH)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if light == preview_state.ARRIVED:
            painter.setPen(pen)
            painter.drawPolyline(QPolygonF([QPointF(cx - 4.0, cy + 0.2),
                                            QPointF(cx - 1.2, cy + 3.0),
                                            QPointF(cx + 4.2, cy - 3.4)]))
        elif light == preview_state.FAILED:
            painter.setPen(pen)
            painter.drawLine(QPointF(cx - 3.4, cy - 3.4), QPointF(cx + 3.4, cy + 3.4))
            painter.drawLine(QPointF(cx - 3.4, cy + 3.4), QPointF(cx + 3.4, cy - 3.4))
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(dark)
            for dx in (-4.2, 0.0, 4.2):
                painter.drawEllipse(QPointF(cx + dx, cy), 1.35, 1.35)

    def helpEvent(self, event, view, option, index) -> bool:
        """The tooltip over the headphones (Aufgabe 508; Bericht 505, D4):
        it says which of the dimmed greys this is, and what the light
        means. Over the rest of the cell the model's tooltip, as before."""
        if event is not None and event.type() == QEvent.Type.ToolTip:
            inside = self.preview_button_rect(
                option.rect, bool(index.data(FINGERPRINT_ROLE))).contains(QPointF(event.pos()))
            if inside:
                row = index.data(ROW_ROLE)
                tip = None
                if (self._not_this_way(row) and row.ok
                        and preview_state.FREE == self._light_state(row)):
                    tip = texts.PREVIEW_TIP_210_NME
                tip = tip or preview_state.tooltip_for(
                    self._light, row.file_id if row is not None else None,
                    playable=bool(row is not None and row.ok),
                    connected=self._connected, checking=self._checking,
                    locked=self._locked)
                if tip:
                    QToolTip.showText(event.globalPos(), tip, view,
                                      self.preview_button_rect(
                                          option.rect, bool(index.data(FINGERPRINT_ROLE))).toRect())
                    return True
        return super().helpEvent(event, view, option, index)

    def preview_button_rect(self, option_rect, has_strip: bool) -> QRectF:
        """Where the button sits inside a cell. One place, so painting and
        hit-testing can never drift apart."""
        x = option_rect.x() + ROW_MARGIN_X
        if has_strip:
            x += fingerprint.STRIP_WIDTH + self.STRIP_MARGIN_X
        return QRectF(x, option_rect.y(), PREVIEW_BUTTON_WIDTH, option_rect.height())

    def editorEvent(self, event, model, option, index) -> bool:
        """Qt's place for mouse events inside a cell.

        Returns True only when the button itself was hit, so a click
        anywhere else still selects the row as usual.
        """
        row = index.data(ROW_ROLE)
        inside = self.preview_button_rect(
            option.rect, bool(index.data(FINGERPRINT_ROLE))
        ).contains(QPointF(event.position()) if hasattr(event, "position") else event.pos())

        if event.type() == QEvent.Type.MouseMove:
            wanted = index.row() if inside else -1
            moved = self._pointer_seen(event.position().toPoint())
            if wanted != self._hover_row or moved:
                self._hover_row = wanted
                if option.widget is not None:
                    option.widget.viewport().update()
            return False

        if (event.type() == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.MouseButton.LeftButton
                and inside and self._clickable(row)):
            self.preview_requested.emit(row)
            return True
        # A 2.10 row on the NME way: locked, but a click earns the window's
        # sentence why (Aufgabe 509, B7) - the window sends nothing for it.
        if (event.type() == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.MouseButton.LeftButton
                and inside and self._not_this_way(row) and row.ok
                and self._connected and not self._locked):
            self.preview_requested.emit(row)
            return True
        return False

    def eventFilter(self, watched, event) -> bool:
        """The pointer left the list, or moved on in another column
        (Aufgabe 525, C2). Installed on the view's viewport by the window.

        `editorEvent` hears only the moves inside this delegate's own
        column. Up to Aufgabe 525 a pointer that left the headphones
        sideways - into the tick column, the author column - or out of the
        list kept its row "under the pointer", and over green or red that
        row drew the gold headphones (Frage 6 (a)) until the pointer came
        back to the column: the green showed only on hovering again
        (Auftrag 227.6, Befund 1; measured in
        `doku/messung-aufgabe525/c2_messung.py`). Swallows nothing.

        It also follows the pointer in every column, for the hold of a
        light that has just come (Aufgabe 526, B1): the first move ends
        it, wherever it is."""
        kind = event.type()
        if kind in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress,
                    QEvent.Type.MouseButtonRelease):
            if self._pointer_seen(event.position().toPoint()):
                watched.update()
        if self._hover_row != -1 and kind in (QEvent.Type.Leave, QEvent.Type.MouseMove):
            gone = kind == QEvent.Type.Leave
            view = watched.parent()
            if not gone and isinstance(view, QAbstractItemView):
                index = view.indexAt(event.position().toPoint())
                gone = view.itemDelegateForIndex(index) is not self
            if gone:
                self._hover_row = -1
                watched.update()
        return False

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        return QSize(fingerprint.STRIP_WIDTH + PREVIEW_BUTTON_WIDTH + 140, CHIP_HEIGHT + 8)


def speaker_width(height: float) -> float:
    """How wide `draw_speaker` draws at `height`, from its left edge to the
    outer edge of the outer wave's pen."""
    return (height * (SPEAKER_CONE_END + SPEAKER_WAVES[-1]) + SPEAKER_WAVE_GAP
            + GLYPH_STROKE_WIDTH / 2)


def draw_speaker(painter: QPainter, left: float, centre_y: float, height: float,
                 colour: QColor) -> None:
    """A small speaker, in front of "Audio-Ausgang" in the detail panel
    (Aufgabe 474, E3; Auftraggeber 2026-10-16).

    Drawn like the headphones of `NameFingerprintDelegate`, beside which
    it lives: no picture, no font glyph, the same pen for its lines
    (`GLYPH_STROKE_WIDTH`, round caps), antialiased. The comment on the
    headphones turned a speaker down for the preview button because it
    means "volume" or "sound out" - which is here just what is meant: where
    the patch sends its sound.

    `left` is where the block begins, `centre_y` the middle of the cone,
    `height` the cone's full height; the waves are as tall as the cone.
    The caller says how tall - the detail panel makes it as tall as the
    capitals of its font, and one pixel more above and below.
    """
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    block_right = left + SPEAKER_BLOCK_WIDTH * height
    block_half = SPEAKER_BLOCK_HEIGHT * height / 2
    cone_right = left + SPEAKER_CONE_END * height
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour)
    painter.drawPolygon(QPolygonF([
        QPointF(left, centre_y - block_half),
        QPointF(block_right, centre_y - block_half),
        QPointF(cone_right, centre_y - height / 2),
        QPointF(cone_right, centre_y + height / 2),
        QPointF(block_right, centre_y + block_half),
        QPointF(left, centre_y + block_half),
    ]))

    pen = QPen(colour)
    pen.setWidthF(GLYPH_STROKE_WIDTH)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    centre_x = cone_right + SPEAKER_WAVE_GAP
    for part in SPEAKER_WAVES:
        radius = part * height
        # From -45 to +45 degrees: the right-hand quarter of a circle.
        painter.drawArc(QRectF(centre_x - radius, centre_y - radius, radius * 2, radius * 2),
                        -45 * 16, 90 * 16)
    painter.restore()
