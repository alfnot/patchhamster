"""The column browser of the filter panel (Auftrag Abschnitt 198.3, Etappe E2).

Two lists side by side: on the left the Oberkategorien, on the right the
Begriffe of the one that is active, each with its Feinbegriffe as indented
rows below it, and above the right list a tab for every chosen
Oberkategorie (Variante K3, Aufgabe 499). It replaces the category pills; what
it filters and counts was built without a window in Aufgabe 433
(`Filter.terms`, `term_counts` in ui/data.py), and this module only shows
and collects it.

The decisions it follows (Auftraggeber, 2026-10-10, on Bericht 432 and 433;
the N numbers are those of Auftrag Abschnitt 198.3):

- **N2:** both lists are at least as high as the rows of the left one -
  H2, the rule up to Aufgabe 439 and the floor since - and beyond that
  take the height the panel has free; the right one scrolls in itself
  (decision of 2026-10-11 on Bericht 439, Frage 1 (c); Aufgabe 440). The
  height never follows the column on show. It follows the panel: what is
  free there stands in the browser and no longer below the last box, and
  when a box below opens or the notice strip comes, the browser gives the
  height and the panel does not scroll. Below the rows of the left list
  the rest stays empty.
- **N3:** several Oberkategorien may be chosen, AND-linked as the pills
  were. **Chosen is said by a dark red ground and a narrow bar at its left
  edge, with no tick and no bold type** (decision of the Auftraggeber of
  2026-10-19 on the check images of Aufgabe 499, V5: of four calmer grounds
  than the red of the prototype in Bericht 498, the dark one of the current
  row of the list - without the tick in the ground, which N3 and
  ui/pills.py, point 1 asked for, and never bold; the bar he added). Up to
  Aufgabe 498 a painted tick box said it, and bold type on a lighter row
  said which one was active. Since Aufgabe 500 the pills of the panel say
  chosen the same way (Punkt 4; ui/pills.py, point 1), and the bar is the
  second mark beside the colour that N3 asks for (accepted by the
  Auftraggeber on 2026-10-20).
- **K3, the tabs** (decisions of 2026-10-19, Aufgabe 499, V1 to V4): one
  tab above the right list for every chosen Oberkategorie that has rows
  there, in the order of the left list; the tab chosen is the active one,
  whose entries the right list shows. A tab has no cross: an Oberkategorie
  is unchosen at its row on the left. "ohne Kategorie" never has a tab,
  "Eigene Kategorien" only while there is an own category. The tab on show
  has a line below it, in normal type (V5). This replaces N4 - "the
  Oberkategorie clicked last among the chosen" -, though the state is kept
  as it was: `chosen` in the order of the clicks, and the active one is the
  last of them that has a tab. A click on a tab moves its Oberkategorie to
  the end, choosing one does too, and unchoosing the active one falls back
  to the one before it.
- **N5, N6:** the entries of a column are OR-linked, and every column ends
  with "ohne Begriff" - its last row, with nothing below it.
- **The Feinbegriffe below a Begriff** (Fragen 1 (a), 2 (a) and 3 (c)) are
  always on show, indented below it, each with a tick box of its own: an
  entry of the same OR-linked column. A chosen Begriff includes its
  Feinbegriffe (`carried_terms` in ui/data.py), so a tick at "Leslie"
  beside one at "Organ" changes nothing. Where the word is a tag as well
  the row's tooltip says so; both stay.
- **The Feinbegriffe below "ohne Begriff" are not shown** (W-e: decision
  of 2026-10-11 on Bericht 439, Frage 4 (1) (b); Aufgabe 442). They name
  a character of the sound - Bright, Mellow, Sweep - and that is what the
  tags are for: every one of the 28 places is found by a tag pill beside
  its Oberkategorie, 27 as measured in Bericht 439, B.1 and "Less Attack"
  by the tag "soft-attack" made for it (categorize/tags.py). Only the
  rows are gone: the Feinbegriffe stay in the table, on the assignments
  and in what `term_counts` counts, and a patch that carries one is
  listed under "ohne Begriff" as before - unless it carries a Begriff of
  the same Oberkategorie too, then under that (`carried_terms`).
- **N9** - the tick boxes painted here, the empty one in
  `theme.CHECK_BORDER` (Bericht 362, Teil E) - is gone with the boxes
  (Aufgabe 499). Their room stayed free until Aufgabe 500 took it out
  (decision of 2026-10-20 on the Sichtprüfung of 499, Punkt 1): the left
  list is narrower by it.
- **Side by side, never one over the other** (Aufgabe 500, Punkt 1): the
  right column is at least as wide as its widest tab beside the scroll
  buttons, and the panel never narrower than both columns need
  (`MainWindow._fit_panel_floor`). What does not fit in a row
  is cut with "…". Up to then the panel could be 300 px narrow, and the
  right column lay over the left list (Sichtprüfung of 499, 1215 x 745).
- **Everything is shown, also at 0** (Frage 4 (a)), muted. The left list is
  the same for every user, and so is the least height of the box.
- **A row at 0 cannot be chosen** (decision P4 of 2026-10-13, Aufgabe
  448): a click on an Oberkategorie, on the row "ohne Kategorie" or on an
  entry of the right list that stands at "(0)" does nothing - it would
  list nothing. **A row that is chosen stays a row whatever its number**:
  chosen and fallen to 0 through another choice - a word in the search
  box, a level of the Zuverlässigkeit, a read folder - it can be unchosen,
  or there would be no way out of that state. A row is open again the
  moment its number is above 0. What is muted is what a click does not
  reach (`_RowDelegate`: muted and not chosen); how a row at 0 looks is as
  before. The rule is for a click (`_on_left`, `_on_right`); `set_chosen`,
  `activate`, `set_term` and `set_only_undetermined` take what they are
  told, like `restore` - the window puts a state back through them.
- **Where a click lands** (K3, Aufgabe 499): on the left the whole row
  chooses and unchooses - one chosen becomes the active one -, a click on
  a tab makes its Oberkategorie active and unchooses nothing, and on the
  right the whole row is the choice. Unchoosing an Oberkategorie still
  drops the entries chosen below it (Frage 5). Up to Aufgabe 498 the tick
  box chose and the name made active (Frage 5 (a), 217.3 (5)).
- **A click on the right takes the place of the choice there** (decision
  of the Auftraggeber of 2026-10-23, Aufgabe 532): it chooses its entry
  alone, and the others chosen in the column go. **Strg+Klick adds** an
  entry or drops it, the others staying - what every click did up to
  then. A click on the one entry chosen drops it (Setzung of 532), as
  before. The entries stay OR-linked (N5); only a second one is no longer
  chosen by a plain click. Bericht 532: an entry chosen and scrolled out
  of the right list made a click on Guitar list 871 patches rather than
  73. Space does what a click does, Strg+Leertaste what Strg+Klick does.
- **The order** (decisions of the Auftraggeber of 2026-10-23, E1 and E2,
  Aufgabe 533; up to then Frage 7 (c) of 2026-10-10, by number): left the
  fixed one of the vocabulary - by the name shown, the group "Synth" first
  (`begriffe.OBERKATEGORIEN`); right the Begriffe by name, the
  Feinbegriffe below each by name, "ohne Begriff" last of all
  (`_column_order`). Settled by the words, not by any number, so a row
  never moves out from under the cursor.
- **The heading "Synth"** (E1, Aufgabe 533): the first row of the left
  list, above Bass, Lead, MultiSounds, Other and Pad, which stand indented
  below it (`begriffe.GROUPS`). It is no Oberkategorie: no number, no
  click, no key - the arrow keys, Pos1 and Bild auf pass over it
  (`_TickList.moveCursor`) - and it is never chosen or muted. "Other" is
  the key Synth (ui/texts, `oberkategorie_label`); the heading's word is
  `texts.group_label`.

- **"Eigene Kategorien", the twelfth row** (Etappe I, Aufgaben 489 and
  490; the decisions of 2026-10-17 on Bericht 488): MyPatches, the user's
  own categories, where the window's vocabulary has it
  (`ui/data.index_vocabulary`) - **the last row of the left list, below
  "ohne Kategorie" and a hairline** (decision (17) of 2026-10-17, after
  the Sichtprüfung of I1; it replaces 218.3 (14), the row before "ohne
  Kategorie", which Aufgabe 489 built). Its tooltip is the name it shows,
  not the key (9). On the right its entries stand **by name**, as the
  vocabulary lists them, not by number (15), with no "ohne Begriff" (10)
  and no Feinbegriffe (16); one made since the browser was built has its
  row at once (`set_vocabulary`; Bericht 488, B9). An own category at 0 is
  muted and takes no click, as every row at 0 (7). **A right click on an
  own category opens nothing** since Aufgabe 496: the decision of
  2026-10-18 lifted U-a, the menu with "Umbenennen…" and "Löschen…" that
  Aufgabe 490 built here. Both are in "Bearbeiten › Eigene Kategorien…".

- **N7, the hint** (Etappe F, Aufgabe 435; without a number since Aufgabe
  436): an Oberkategorie with entries chosen below it says so with a mark
  after its number - "Other (214) •" - whether it is the active one or
  not. The mark says that something is chosen there, not how much: a
  second number beside the number of patches was taken for one (decision
  of 2026-10-11). The 16 px the left list has held free since Aufgabe 434
  take it, so the list keeps its width. The other half of N7, the line
  with the whole filter under the browser, is gone since Aufgabe 499
  (decision V2 of 2026-10-19): the tabs name every chosen Oberkategorie.

- **N10, the row "ohne Kategorie"** (Etappe F, Aufgabe 435; 202.2 (6)):
  below the Oberkategorien of the sound, worded as the marker of the
  result list - since Aufgabe 490 directly below them and **without a
  hairline**, and "Eigene Kategorien" below it (decision (17); until then
  the last row, below a hairline). It lists the patches without any
  category and no others (`Filter.only_undetermined`); a click on it does
  what it did before. It is no Oberkategorie and must not look like one
  (Auftrag Abschnitt 14.2): set in italics, as "ohne Begriff" is on the
  right, never active and so never bold, and with nothing to show on the
  right - and no tab. **Verhalten A:** a
  click on it unchooses the Oberkategorien, and their entries go with
  them; a click on an Oberkategorie unchooses the row. Its whole row is
  the choice - there is no column to make active.

No search state (N8 is gone, Auftrag Abschnitt 204.4 E5).

Once the right list is scrolled, the indented rows have lost the row they
stand below (Bericht 432, C.1 (a)). Their tooltip names it: "Keys › Organ
› Leslie".

- **The keyboard** (decisions of the Auftraggeber of 2026-10-20, Aufgabe
  501; up to then the lists took no focus - decision V6 of 2026-10-19,
  Bericht 499, S-15 -, and Bericht 434 reported that step back from the
  pills, which take it): both lists take the focus. The arrow keys up and
  down, Pos1, Ende, Bild auf and ab move a mark from row to row and choose
  nothing - the filter stays, the list of patches is not loaded anew.
  **Space does at the marked row what a click does there**: chooses and
  unchooses, makes active what it chooses, takes nothing at "(0)", and
  "ohne Kategorie" and "Eigene Kategorien" as a click does. The arrow key
  right in the left list goes to the right one, left there back to the
  row of the active Oberkategorie. **Return and Enter do nothing** - also
  on the real screen, where Return presses what has the focus
  (ui/safe_answer.py). Tab goes left list, tabs, right list, and passes
  over the tabs and the right list while they are empty; at the tabs the
  arrow keys change the active one, as a QTabBar does by itself.
- **The mark** (Punkt 2): the row a shade lighter, with no line - on a
  chosen row as on any other (decision of the Auftraggeber of 2026-10-20 in
  the session, F1; the golden frame of Variante (a) was shown and not
  taken). Shown while the list has the focus and the keyboard brought it
  or moved it, not after a click of the mouse (`_TickList.marked`).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping

from PySide6.QtCore import QEvent, QItemSelectionModel, QLineF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionTab,
    QTabBar,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster.categorize.begriffe import (
    GROUPS,
    MYPATCHES,
    OHNE_BEGRIFF,
    VOCABULARY,
    Term,
    Vocabulary,
)
from g1patchhamster.categorize.tags import CONTROLLED_TAGS
from g1patchhamster.ui import texts, theme
from g1patchhamster.ui.data import (
    Filter,
    PatchRow,
    collect_categories,
    count_groups,
    group_counts,
    term_counts,
)
from g1patchhamster.ui.pills import widest_rendering
from g1patchhamster.ui.safe_answer import RETURN_KEYS

#: The painted row, left to right: margin, gap, text, margin. The bar of a
#: chosen row stands in the margin, and the wording a gap after it. Up to
#: Aufgabe 499 the room of the tick box, 12 px, stood between margin and
#: gap - kept empty after the box was gone, until Aufgabe 500 took it out
#: (G-4 of Bericht 499): the left list is narrower by it, and the panel
#: needs less to hold both columns side by side.
LEFT_MARGIN = 6
GAP = 6
RIGHT_MARGIN = 4
#: The ground of a chosen row: inset by this from the row's sides, rounded
#: like the pills (ui/pills.py, PILL_RADIUS).
GROUND_INSET = 2
GROUND_RADIUS = 3
#: The narrow bar at the left edge of a chosen row's ground (decision of
#: 2026-10-19 on the check images of Aufgabe 499).
BAR = 3
#: Between the tabs and the right list, and between the head and the left
#: list.
TAB_SPACING = 2
#: Per level below a Begriff (the Feinbegriffe).
INDENT = 16
#: Held free on the left for the hint "Other (214) •" (198.3 N7; Bericht
#: 432, D.2), so the column keeps its width when the hint comes.
HINT_RESERVE = 16
#: The hint behind the wording of a left row: something is chosen below
#: this Oberkategorie. A mark and no number (decision of 2026-10-11).
#: Painted as a disc and not set as the sign: the glyph is 4 px across at
#: the size of the list and was a speck on the check image (Aufgabe 436),
#: and a disc is as large beside the bold row as beside any other. Gap
#: and disc are 11 px - inside the 16 px held free.
HINT = "•"
HINT_GAP = 5
HINT_DOT = 6
#: Added to the font's height for one row: 19 px with the usual font, the
#: height the panel was measured with (Bericht 432, C.0).
ROW_EXTRA = 2
#: The mark of the keyboard: white laid over the row at this alpha (of
#: 255) - SUNKEN becomes #393C3F (1.41:1), SELECTED_ROW #704945 (1.37:1),
#: and TEXT keeps 8.84:1 and 6.13:1 on them (Aufgabe 501, Punkt 2).
MARK_LIGHTEN = 28

#: The row is chosen (the name is that of the tick box it had up to 498).
_TICKED = Qt.ItemDataRole.UserRole + 1
_MUTED = Qt.ItemDataRole.UserRole + 3
_LEVEL = Qt.ItemDataRole.UserRole + 4
_ITALIC = Qt.ItemDataRole.UserRole + 5
#: The hint behind the wording of a left row, as it is painted, or "".
_HINT = Qt.ItemDataRole.UserRole + 6
#: A hairline above the row: what follows is not one of the rows above.
_RULED = Qt.ItemDataRole.UserRole + 7
#: The Oberkategorie of a left row; None for the row "ohne Kategorie".
#: The rows of the left list are no longer the Oberkategorien in their
#: order with that row last (decision (17), Aufgabe 490).
_KEY = Qt.ItemDataRole.UserRole + 8

#: A heading of the left list (Aufgabe 533): no Oberkategorie.
_HEADING = Qt.ItemDataRole.UserRole + 9

#: Oberkategorie -> the group it stands in on the left (Aufgabe 533).
_GROUP_OF = {name: group for group, members in GROUPS for name in members}


def tags_named_by(feinbegriff: str) -> tuple[str, ...]:
    """The tags a Feinbegriff is also known as: its own word where that is
    a tag ("Bright" - bright), every part where it names several and each
    is one ("Analog / Phat" - analog, phat), otherwise none ("Slow Attack",
    "LFO / S&H / Tremolo"). 19 of the 24 Feinbegriffe have one (Bericht
    432, B.3); every folder of the table that gives such a Feinbegriff
    gives the tags too (tests/test_ui_browser.py keeps that)."""
    parts = tuple(part.strip().lower() for part in feinbegriff.split("/"))
    return parts if all(part in CONTROLLED_TAGS for part in parts) else ()


class _RowDelegate(QStyledItemDelegate):
    """Paints one row: chosen, its ground and the bar; then the wording
    with its number."""

    def paint(self, painter: QPainter, option, index) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect
        ticked = bool(index.data(_TICKED))
        ruled = bool(index.data(_RULED))
        level = index.data(_LEVEL) or 0
        if ticked:
            # Indented with the wording, so a chosen Feinbegriff reads as
            # one below its Begriff. A ruled row keeps its first two pixel
            # lines on the list's ground: the hairline in the first, a line
            # of ground below it - with a ground right below it the line
            # had 1.29:1 and was gone (Bericht 489, B-7; Aufgabe 491, S-4).
            top = rect.top() + (2 if ruled else 0) + 1
            ground = QRectF(rect.left() + GROUND_INSET + level * INDENT, top,
                            rect.width() - 2 * GROUND_INSET - level * INDENT,
                            rect.bottom() - top)
            # The ground of the current row of the list and a bar in the
            # red of chosen: both mean "selected" already (ui/theme.py).
            # SELECTED as a ground, the prototype of Bericht 498, was too
            # strong (V5). TEXT has 8.41:1 on it, ACCENT (the hint) 4.36:1;
            # the ground has 1.48:1 on the list - what tells a chosen row
            # in greyscale is the bar, a shape at the edge.
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.SELECTED_ROW))
            painter.drawRoundedRect(ground, GROUND_RADIUS, GROUND_RADIUS)
            painter.setBrush(QColor(theme.SELECTED))
            painter.drawRoundedRect(QRectF(ground.left(), ground.top(), BAR, ground.height()), 1, 1)
        if index.row() == self.parent().marked:
            # The mark of the keyboard (Aufgabe 501, Punkt 2): the row a
            # shade lighter, with no line - on the list's ground as on the
            # ground of a chosen row, in the shape of that ground (decision
            # of the Auftraggeber of 2026-10-20 in the session, F1, after
            # "ohne goldenen Rand" and "kein rand": the frame of 1 px in the
            # gold of the keyboard focus that Variante (a) asked for was
            # shown and not taken, nor grey, light or dotted ones).
            top = rect.top() + (2 if ruled else 0) + 1
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, MARK_LIGHTEN))
            painter.drawRoundedRect(QRectF(rect.left() + GROUND_INSET + level * INDENT, top,
                                           rect.width() - 2 * GROUND_INSET - level * INDENT,
                                           rect.bottom() - top),
                                    GROUND_RADIUS, GROUND_RADIUS)
        if ruled:
            # Through the middle of the row's first pixel line. TEXT_DIM,
            # 3.46:1 on the list's ground: in BORDER_HI (1.89:1) it was too
            # little to be seen in the real program (decision of the
            # Auftraggeber of 2026-10-18, Aufgabe 495, Punkt 8: of three
            # lines shown, L1 - lighter, one pixel as before; the
            # alternative of Setzung S-c, Aufgabe 491).
            painter.setPen(QPen(QColor(theme.TEXT_DIM)))
            painter.drawLine(QLineF(rect.left() + LEFT_MARGIN, rect.top() + 0.5,
                                    rect.right() - RIGHT_MARGIN + 1, rect.top() + 0.5))

        x = rect.left() + LEFT_MARGIN + level * INDENT
        # Never bold, chosen or not (V5).
        font = QFont(option.font)
        font.setItalic(bool(index.data(_ITALIC)))
        painter.setFont(font)
        muted = bool(index.data(_MUTED)) and not ticked
        painter.setPen(QPen(QColor(theme.TEXT_MUTED if muted else theme.TEXT)))
        left = x + GAP
        width = rect.right() - RIGHT_MARGIN - left + 1
        # The hint stands behind the wording and is never cut: what it
        # needs is taken from the wording - which does not need it, the
        # list holds `HINT_RESERVE` free for it (`ColumnBrowser._measure`).
        hint = bool(index.data(_HINT))
        metrics = QFontMetricsF(font)
        text_room = width + 1
        if hint:
            text_room = min(text_room, rect.right() + 1 - left - HINT_GAP - HINT_DOT)
        text = painter.fontMetrics().elidedText(
            index.data(Qt.ItemDataRole.DisplayRole), Qt.TextElideMode.ElideRight,
            max(0, text_room))
        painter.drawText(QRect(left, rect.top(), width + 1, rect.height()),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        if hint:
            start = left + math.ceil(metrics.horizontalAdvance(text)) + HINT_GAP
            # In the accent: it is not part of the wording, and beside the
            # number in brackets it must not read as one more of its signs.
            # It stands on the ground of a chosen row - only a chosen
            # Oberkategorie has entries chosen below it -: 4.36:1 there. A
            # pixel below the middle of the row, where the small letters are.
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.ACCENT))
            painter.drawEllipse(QRectF(start, rect.top() + (rect.height() - HINT_DOT + 1) // 2,
                                       HINT_DOT, HINT_DOT))
        painter.restore()

    def sizeHint(self, option, index) -> QSize:
        return QSize(40, max(17, option.fontMetrics.height() + ROW_EXTRA))


class _TickList(QListWidget):
    """A list of rows that are chosen by a click anywhere on them, or by
    Space on the marked row (Aufgabe 501). Says which row was chosen -
    what that means is the browser's business. Up to Aufgabe 498 it said
    whether the click hit the tick box too.

    **The keyboard** (decisions of the Auftraggeber of 2026-10-20, Aufgabe
    501, Punkt 1): the arrow keys up and down, Pos1, Ende, Bild auf and ab
    move the mark - the list's current row, as Qt moves it - and choose
    nothing; Space is a click on the marked row; Return and Enter do
    nothing; the arrow keys left and right are handed to the browser
    (`aside`). The mark is the row a shade lighter (Punkt 2), shown only
    while the list has the focus and the keyboard brought it: after a click
    of the mouse there is none until a key moves it (`marked`)."""

    #: The row clicked, or marked when Space was pressed - and whether Strg
    #: was held: to add the row to the choice rather than replace it
    #: (Aufgabe 532).
    row_clicked = Signal(int, bool)
    #: The arrow key left (-1) or right (+1) - to the other list.
    aside = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("browserColumn")
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        # The keyboard reaches the lists since Aufgabe 501 (Punkt 1); up to
        # then NoFocus (Bericht 499, S-15). A click takes the focus too, as
        # it does at the pills of the panel.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # No frame: the least height is rows times row height, and a frame
        # whose width the style decides would cut into the last row.
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setUniformItemSizes(True)
        self.setItemDelegate(_RowDelegate(self))
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        self._pressed = -1
        #: The keyboard brought the focus or moved the mark since the last
        #: press of the mouse here.
        self._by_keys = False

    @property
    def marked(self) -> int:
        """The row painted as marked, or -1: the current row while the
        list has the focus and the keyboard brought it there."""
        return self.currentRow() if self._by_keys and self.hasFocus() else -1

    def _keys(self, by_keys: bool) -> None:
        self._by_keys = by_keys
        self.viewport().update()

    def focusInEvent(self, event) -> None:
        # Tab, Shift+Tab, or the arrow key of the other list
        # (`ColumnBrowser._from_left`): the mark. The mouse: none. The
        # window coming back to the front, a menu closing: as it was.
        reason = event.reason()
        if reason == Qt.FocusReason.MouseFocusReason:
            self._by_keys = False
        elif reason in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
                        Qt.FocusReason.OtherFocusReason, Qt.FocusReason.ShortcutFocusReason):
            self._by_keys = True
        super().focusInEvent(event)
        self.viewport().update()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.viewport().update()

    def keyPressEvent(self, event) -> None:
        key = event.key()
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        plain = modifiers == Qt.KeyboardModifier.NoModifier
        if key in RETURN_KEYS:
            # Nothing, on every platform: on the real screen Return presses
            # what has the focus (ui/safe_answer.py), and the list would
            # hand it on as `activated` and to its parents.
            event.accept()
            return
        adding = modifiers == Qt.KeyboardModifier.ControlModifier
        if key == Qt.Key.Key_Space and (plain or adding):
            event.accept()
            self._keys(True)
            # Once per press, as a click: held down, it does not repeat.
            if not event.isAutoRepeat() and self.currentRow() >= 0:
                self.row_clicked.emit(self.currentRow(), adding)
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right) and plain:
            event.accept()
            self.aside.emit(1 if key == Qt.Key.Key_Right else -1)
            return
        self._keys(True)
        super().keyPressEvent(event)

    def moveCursor(self, action, modifiers):
        """Where a key moves the mark - never onto a heading (Aufgabe 533):
        Qt passes over a row that takes nothing for the arrow keys, but for
        Pos1 and Bild auf it names the heading at the top and then stays
        where it was (Bericht 533, H1 c). The next row that takes a choice
        below it then, or above it where there is none below."""
        index = super().moveCursor(action, modifiers)
        if not index.isValid() or self.item(index.row()).flags() & Qt.ItemFlag.ItemIsEnabled:
            return index
        rows = [*range(index.row() + 1, self.count()), *range(index.row() - 1, -1, -1)]
        for row in rows:
            if self.item(row).flags() & Qt.ItemFlag.ItemIsEnabled:
                return self.model().index(row, 0)
        return index

    def mousePressEvent(self, event) -> None:
        self._keys(False)
        self._pressed = self.row(self.itemAt(event.position().toPoint())) \
            if event.button() == Qt.MouseButton.LeftButton else -1
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        pressed, self._pressed = self._pressed, -1
        if event.button() == Qt.MouseButton.LeftButton and pressed >= 0:
            position = event.position().toPoint()
            item = self.itemAt(position)
            # A click is press and release on the same row, as on a button.
            if item is not None and self.row(item) == pressed:
                self.row_clicked.emit(pressed, bool(
                    event.modifiers() & Qt.KeyboardModifier.ControlModifier))
        super().mouseReleaseEvent(event)

    def set_empty_hint(self, text: str) -> None:
        """What the list says while it holds no row - "" for nothing
        (decision E-9 of 2026-10-28, Aufgabe 569; Bericht 568, C1)."""
        if text != self.empty_hint:
            self.empty_hint = text
            self.viewport().update()

    #: See `set_empty_hint`.
    empty_hint = ""

    def paintEvent(self, event) -> None:
        """The rows, and while there are none the hint: at the top, in
        the middle, in the muted colour of a heading - 5.97:1 on SURFACE."""
        super().paintEvent(event)
        if self.count() or not self.empty_hint:
            return
        painter = QPainter(self.viewport())
        painter.setPen(QPen(QColor(theme.TEXT_MUTED)))
        painter.drawText(self.viewport().rect().adjusted(10, 12, -10, -10),
                         int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
                             | Qt.TextFlag.TextWordWrap), self.empty_hint)
        painter.end()


class _Tabs(QTabBar):
    """The tabs above the right list. As high without a tab as with one:
    the right list must not move down at the first choice."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("browserTabs")
        self.setDocumentMode(True)
        self.setDrawBase(False)
        self.setExpanding(False)
        # More tabs than fit scroll, and no name is cut.
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.TextElideMode.ElideNone)

    def _tab_size(self, text: str) -> QSize:
        """How large a tab with this wording is, as `QTabBar.tabSizeHint`
        reckons it - also for a tab the bar does not have."""
        option = QStyleOptionTab()
        option.initFrom(self)
        option.shape = self.shape()
        option.text = text
        metrics = self.fontMetrics()
        across = self.style().pixelMetric(QStyle.PixelMetric.PM_TabBarTabHSpace, option, self)
        space = self.style().pixelMetric(QStyle.PixelMetric.PM_TabBarTabVSpace, option, self)
        contents = QSize(metrics.size(Qt.TextFlag.TextShowMnemonic, text).width() + across,
                         metrics.height() + space)
        return self.style().sizeFromContents(QStyle.ContentsType.CT_TabBarTab, option, contents,
                                             self)

    def _one_tab(self) -> int:
        """How high one tab is."""
        return self._tab_size("Xg").height()

    def least_width(self, labels) -> int:
        """The least width at which the widest of these tabs is on show
        whole beside the two scroll buttons (Aufgabe 500, Punkt 1): the
        tab on show is never cut, and more tabs than fit scroll."""
        buttons = 2 * self.style().pixelMetric(QStyle.PixelMetric.PM_TabBarScrollButtonWidth,
                                               None, self)
        return max((self._tab_size(label).width() for label in labels), default=0) + buttons

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        return QSize(hint.width(), max(hint.height(), self._one_tab()))

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        return QSize(hint.width(), max(hint.height(), self._one_tab()))


class _Head(QWidget):
    """The head above the left list, as high as the tabs above the right
    one, so the rows of both lists begin at the same height (Aufgabe 500,
    Punkt 6). Up to then the left list began at the top and the right one
    below its tabs - which read as an order of rank that is not there.

    **A hairline and no wording** (decision of the Auftraggeber of
    2026-10-20, Variante B2 of the check images; B1 had the word
    "Oberkategorie" in muted type): on the last pixel line of the tabs'
    line, in TEXT_DIM, as the one above "Eigene Kategorien" - not in the
    red of the tab on show, which means chosen."""

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setPen(QPen(QColor(theme.TEXT_DIM)))
        y = self.height() - 0.5
        painter.drawLine(QLineF(LEFT_MARGIN, y, self.width() - RIGHT_MARGIN, y))


def _column_order(terms: Iterable[Term]) -> tuple[Term, ...]:
    """The rows of one right-hand column: the Begriffe by name, below each
    its Feinbegriffe by name, then "ohne Begriff" - and nothing below that:
    the Feinbegriffe `terms` holds under "ohne Begriff" get no row (W-e,
    Aufgabe 442; the module docstring says why). By name with
    `str.casefold`, as the own categories and the drop-down of the detail
    panel sort (decision of 2026-10-23, E2, Aufgabe 533; up to then by
    number). Settled by the words alone, so the column is the same for
    every user and every filter."""
    terms = tuple(terms)
    heads = sorted({Term(term.begriff) for term in terms
                    if term.begriff is not None and term.feinbegriff is None},
                   key=lambda term: term.begriff.casefold())
    column: list[Term] = []
    for head in heads:
        column.append(head)
        column.extend(sorted(
            {Term(*term) for term in terms
             if term.begriff == head.begriff and term.feinbegriff is not None},
            key=lambda term: term.feinbegriff.casefold()))
    column.append(OHNE_BEGRIFF)
    return tuple(column)


class ColumnBrowser(QWidget):
    """Oberkategorien left, the entries of the active one right.

    The state is kept in values and handed out as values (`chosen`,
    `terms`, `state`), because the widget is rebuilt with the window at
    every language switch and every finished read (`restore`).
    """

    #: The filter changed: an Oberkategorie or an entry was chosen or dropped.
    changed = Signal()
    #: Only the column on show changed - the filter is what it was.
    active_changed = Signal()

    def __init__(self, rows: list[PatchRow], vocabulary: Vocabulary = VOCABULARY, parent=None):
        super().__init__(parent)
        self._vocabulary = vocabulary
        #: The chosen Oberkategorien in the order of the clicks; the last
        #: one is the active one (N4).
        self._chosen: list[str] = []
        self._terms: dict[str, set[Term]] = {}
        #: The row "ohne Kategorie" is chosen (N10). Then no Oberkategorie
        #: is: `_chosen` and `_terms` are empty.
        self._only_undetermined = False
        self._left_counts: Mapping[str, int] = {}
        self._right_counts: Mapping[Term, int] = {}
        self._undetermined_count = 0
        #: The Oberkategorie whose rows the right list holds.
        self._shown: str | None = None
        self._right_keys: list[Term] = []

        # The left column: a head as high as the tabs, and below it the
        # Oberkategorien (Aufgabe 500, Punkt 6).
        self._left_column = QWidget(self)
        # The right column: the tabs, and below them the entries of the
        # active Oberkategorie.
        self._right_column = QWidget(self)
        self._tabs = _Tabs(self._right_column)
        self._head = _Head(self._left_column)
        self._left = _TickList(self._left_column)
        self._right = _TickList(self._right_column)
        self._left.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._right.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._left.row_clicked.connect(self._on_left)
        self._right.row_clicked.connect(self._on_right)
        self._left.aside.connect(self._from_left)
        self._right.aside.connect(self._from_right)
        self._tabs.currentChanged.connect(self._on_tab)
        # Tab goes left list, tabs, right list (Aufgabe 501, Punkt 3) - the
        # tabs were made first and so stood first. What has nothing to show
        # takes no focus (`_refresh`): the tabs keep Qt's rule while there
        # are some.
        QWidget.setTabOrder(self._left, self._tabs)
        QWidget.setTabOrder(self._tabs, self._right)
        self._tabs_focus = self._tabs.focusPolicy()
        left = QVBoxLayout(self._left_column)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(TAB_SPACING)
        left.addWidget(self._head, 0)
        left.addWidget(self._left, 1)
        right = QVBoxLayout(self._right_column)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(TAB_SPACING)
        right.addWidget(self._tabs, 0)
        right.addWidget(self._right, 1)
        columns = QHBoxLayout(self)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(6)
        columns.addWidget(self._left_column, 0)
        columns.addWidget(self._right_column, 1)

        self._left_keys: list[str] = list(vocabulary.oberkategorien)
        self._labels: dict[str, str] = {}
        #: The row of each Oberkategorie in the left list.
        self._items: dict[str, QListWidgetItem] = {}
        self._order: dict[str, tuple[Term, ...]] = {}
        self._bound: Mapping[str, int] = {}
        self._undetermined_bound = 0
        #: The last row of the left list, made with the first rows taken.
        self._undetermined_item: QListWidgetItem | None = None
        #: The heading of each group, in the left list (`GROUPS`).
        self._heads: dict[str, QListWidgetItem] = {}
        self._take_rows(rows)
        self._refresh()

    # --- what the rows decide: rows outside the vocabulary, order, width ---

    def _take_rows(self, rows: list[PatchRow]) -> None:
        # An Oberkategorie the rows carry and the vocabulary does not have
        # follows after it rather than being left out: its patches would be
        # listed under a category nobody can filter by. None in an index of
        # today; an index of another version could bring one.
        for name, _count in collect_categories(rows):
            if name not in self._left_keys:
                self._left_keys.append(name)
        for name in self._left_keys:
            if name not in self._labels:
                self._labels[name] = texts.oberkategorie_label(name)
                item = QListWidgetItem(self._labels[name])
                item.setData(_KEY, name)
                # The key, where it differs from the name, says which of
                # the archive's folders the row stands for - "Archivordner:
                # Synth" under "Other" since Aufgabe 534 (P6; up to 533 the
                # bare key, which read as the heading's word, Bericht 533,
                # B-5). The own categories stand for none: a second name
                # for one row would only puzzle (decision (9), Bericht
                # 488, B6).
                if name == MYPATCHES or name == self._labels[name]:
                    item.setToolTip(self._labels[name])
                else:
                    item.setToolTip(texts.BROWSER_ARCHIVE_FOLDER.format(folder=name))
                if name == MYPATCHES:
                    # The last row, below "ohne Kategorie" and a hairline:
                    # what follows is not of the sound (decision (17)).
                    item.setData(_RULED, True)
                    self._left.addItem(item)
                else:
                    group = _GROUP_OF.get(name)
                    if group is not None:
                        # Below the heading of its group, indented as a
                        # Feinbegriff is on the right (E1, Aufgabe 533).
                        item.setData(_LEVEL, 1)
                        if group not in self._heads:
                            self._left.insertItem(self._sound_rows(), self._heading(group))
                    # Below the Oberkategorien of the sound that have their
                    # row by now - an Oberkategorie outside the vocabulary
                    # too, which is of the sound as well - and so above
                    # "ohne Kategorie" and "Eigene Kategorien".
                    self._left.insertItem(self._sound_rows(), item)
                self._items[name] = item
        if self._undetermined_item is None:
            # Directly below the Oberkategorien of the sound, in italics and
            # with no hairline (decision (17)).
            self._undetermined_item = QListWidgetItem(texts.UNDETERMINED_LABEL)
            self._undetermined_item.setData(_ITALIC, True)
            self._left.insertItem(self._sound_rows(), self._undetermined_item)
        # The largest number a row on the left can ever show: the groups
        # among all rows at every confidence. Any filter counts a part.
        self._bound = group_counts(rows).categories
        self._undetermined_bound = count_groups(row for row in rows if row.is_undetermined)
        if not self._order:
            # Counted for the entries outside the vocabulary, which follow
            # among the others by name; the numbers decide nothing.
            unfiltered = term_counts(rows, Filter(), self._vocabulary)
            self._order = {ober: _column_order(counts) for ober, counts in unfiltered.items()}
        self._order_own()
        for name in self._left_keys:
            self._order.setdefault(name, (OHNE_BEGRIFF,))
        self._measure()

    def _sound_rows(self) -> int:
        """How many rows of the left list are Oberkategorien of the sound
        and their headings: every one with a row but MyPatches."""
        return sum(1 for name in self._items if name != MYPATCHES) + len(self._heads)

    def _heading(self, group: str) -> QListWidgetItem:
        """The heading of a group (E1, Aufgabe 533): no Oberkategorie, no
        number, and no flags - a click does nothing (`_on_left`) and the keys
        pass over it (`_TickList.moveCursor`)."""
        heading = QListWidgetItem(texts.group_label(group))
        heading.setFlags(Qt.ItemFlag.NoItemFlags)
        heading.setData(_HEADING, True)
        self._heads[group] = heading
        return heading

    def _order_own(self) -> None:
        """The rows of the own categories: by name, as the vocabulary lists
        them (decision (15)) - not by number, so they are settled by the
        vocabulary alone and follow it whenever it changes."""
        if MYPATCHES in self._vocabulary.oberkategorien:
            self._order[MYPATCHES] = self._vocabulary.terms(MYPATCHES)

    def set_vocabulary(self, vocabulary: Vocabulary,
                       renamed: Mapping[str, str] | None = None) -> bool:
        """Take the vocabulary of the index anew - after an own category was
        made, renamed or deleted, or such a change undone: its rows on the
        right follow at once, by name, without a rebuild (Bericht 488, B9).
        An own category chosen below MyPatches stays chosen under its new
        name (`renamed`: old name -> new one) and is dropped once it is
        gone. Without a signal, as `restore`; returns whether the entries
        chosen changed - then the caller filters again."""
        before = self.terms
        self._vocabulary = vocabulary
        self._order_own()
        mine = self._terms.get(MYPATCHES)
        if mine:
            names = renamed or {}
            offered = self._order.get(MYPATCHES, ())
            self._terms[MYPATCHES] = {
                term for term in (Term(names.get(t.begriff, t.begriff), t.feinbegriff) for t in mine)
                if term in offered}
        if self.active == MYPATCHES:
            # Its rows anew, from the top (`_refresh`).
            self._shown = None
        self._measure()
        self._refresh()
        return self.terms != before

    def sync(self, rows: list[PatchRow]) -> None:
        """Take in what a correction by hand brought, without a rebuild:
        an Oberkategorie outside the vocabulary gets its row, and the width
        held for the numbers follows them. The order on the right stays."""
        self._take_rows(rows)
        self._refresh()

    def _measure(self) -> None:
        """Set the sizes of both columns: the left list as wide as its
        widest row can get - with the largest number it can show, in the
        type it is set in: no row is bold since Aufgabe 499, and up to
        Aufgabe 500 it was measured in bold all the same (G-4 of Bericht
        499) -; the right column at least as wide as its widest tab beside
        the scroll buttons (`_Tabs.least_width`; Aufgabe 500, Punkt 1), so
        the panel is never narrower than both side by side need and no
        column lies over the other; and both columns, the right one with
        its tabs, at least as high as the rows of the left list (H2, the
        floor). How high they are beyond that is the panel's to say (N2).
        What does not fit in the rows on the right is cut with "…"."""
        metrics = QFontMetricsF(self._left.font())
        need = max(
            (metrics.horizontalAdvance(widest_rendering(
                f"{self._labels[name]} ({texts.grouped(self._bound.get(name, 0))})", metrics))
             + (INDENT if name in _GROUP_OF else 0)
             for name in self._left_keys),
            default=0.0,
        )
        need = max([need, *(metrics.horizontalAdvance(heading.text())
                            for heading in self._heads.values())])
        # The row "ohne Kategorie" never has a hint: it is measured as it
        # is set, in italics, and may use the room held for the hints of
        # the others. With the Auftraggeber's index it needed 126 px of the
        # 134 they had (measured, Aufgabe 435); measured in the type they
        # are set in, it can be the widest row (Aufgabe 500).
        italic = QFont(self._left.font())
        italic.setItalic(True)
        slanted = QFontMetricsF(italic)
        own = slanted.horizontalAdvance(widest_rendering(
            f"{texts.UNDETERMINED_LABEL} ({texts.grouped(self._undetermined_bound)})", slanted))
        self._left.setFixedWidth(LEFT_MARGIN + GAP
                                 + max(math.ceil(need) + HINT_RESERVE, math.ceil(own))
                                 + RIGHT_MARGIN)
        # Every Oberkategorie that can have a tab, "Eigene Kategorien" too
        # while it has none: the width does not change at the first own
        # category.
        self._right_column.setMinimumWidth(
            self._tabs.least_width(self._labels[name] for name in self._left_keys))
        row_height = self._left.sizeHintForRow(0) if self._left.count() else 0
        height = max(1, self._left.count()) * max(row_height, 17)
        # The floor, and with it what the lists ask for: an item view
        # wishes for 192 px, less than the fourteen rows of the left list
        # (with the heading "Synth" since Aufgabe 533) are at their least. So the panel scrolls only when this floor no
        # longer fits, as it did while the height was fixed. Since Aufgabe
        # 500 both lists have it below a head as high as the tabs - the
        # head of the left list, the tabs of the right one -, and the
        # browser is that much higher at its least (Punkt 6, accepted by
        # the Auftraggeber). Up to then the right column held the tabs
        # within the floor, and its list was the rest (Setzung S-5, 499).
        tabs = self._tabs.sizeHint().height()
        self._head.setFixedHeight(tabs)
        self._left.setMinimumHeight(height)
        self._right.setMinimumHeight(height)
        self._right_column.setMinimumHeight(tabs + TAB_SPACING + height)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self._measure()

    # --- the state, in values --------------------------------------------

    @property
    def vocabulary(self) -> Vocabulary:
        return self._vocabulary

    @property
    def oberkategorien(self) -> tuple[str, ...]:
        """The Oberkategorien of the left list, top to bottom - without the
        row "ohne Kategorie", which stands between those of the sound and
        MyPatches (`left_row`)."""
        rows = (self._left.item(row) for row in range(self._left.count()))
        # The row "ohne Kategorie" and the headings have no key.
        return tuple(item.data(_KEY) for item in rows if item.data(_KEY) is not None)

    @property
    def chosen(self) -> tuple[str, ...]:
        """The chosen Oberkategorien, in the order they were clicked."""
        return tuple(self._chosen)

    @property
    def only_undetermined(self) -> bool:
        """The row "ohne Kategorie" is chosen - what
        `Filter.only_undetermined` takes."""
        return self._only_undetermined

    @property
    def active(self) -> str | None:
        """The Oberkategorie whose entries the right list shows - the one
        of the tab on show: the last of `chosen` that has a tab, or None."""
        for name in reversed(self._chosen):
            if self._has_tab(name):
                return name
        return None

    def _has_tab(self, oberkategorie: str) -> bool:
        """A chosen Oberkategorie has a tab while it has rows on the right
        (V4): every one of the sound has, at least "ohne Begriff"; "Eigene
        Kategorien" only while there is an own category."""
        return bool(self._order.get(oberkategorie))

    @property
    def tabs(self) -> tuple[str, ...]:
        """The Oberkategorien of the tabs, left to right: the chosen ones
        that have one, in the order of the left list."""
        return tuple(name for name in self.oberkategorien
                     if name in self._chosen and self._has_tab(name))

    @property
    def terms(self) -> dict[str, frozenset[Term]]:
        """Per chosen Oberkategorie the entries chosen below it - what
        `Filter.terms` takes. An Oberkategorie without one is left out."""
        return {ober: frozenset(self._terms[ober])
                for ober in self._chosen if self._terms.get(ober)}

    @property
    def entries(self) -> tuple[Term, ...]:
        """The rows of the right list, top to bottom."""
        return tuple(self._right_keys)

    def column(self, oberkategorie: str) -> tuple[Term, ...]:
        """The rows the right list shows for this Oberkategorie, top to
        bottom, whether it is the one on show or not."""
        return self._order.get(oberkategorie, ())

    def state(self) -> dict:
        return {"chosen": self.chosen, "terms": self.terms,
                "undetermined": self._only_undetermined}

    def restore(self, state: dict) -> None:
        """Put back what `state` gave, without a signal - the caller
        filters once when everything is restored. What this browser does
        not offer is dropped rather than kept as a choice nobody can see."""
        self._chosen = [ober for ober in state["chosen"] if ober in self._left_keys]
        self._terms = {
            ober: {term for term in chosen if term in self._order.get(ober, ())}
            for ober, chosen in state["terms"].items() if ober in self._chosen
        }
        # The row and an Oberkategorie are never chosen together; a state
        # that says both is read as the row.
        self._only_undetermined = bool(state.get("undetermined", False))
        if self._only_undetermined:
            self._chosen, self._terms = [], {}
        self._refresh()

    def reset(self) -> None:
        """Nothing chosen, nothing active. Without a signal, as `restore`."""
        self._chosen = []
        self._terms = {}
        self._only_undetermined = False
        self._refresh()

    # --- choosing ----------------------------------------------------------

    def set_chosen(self, oberkategorie: str, chosen: bool) -> None:
        """What a click on the left row does. Chosen, it is the active one
        (last of `chosen`)."""
        if oberkategorie not in self._left_keys or chosen == (oberkategorie in self._chosen):
            return
        if chosen:
            self._chosen.append(oberkategorie)
            # An Oberkategorie takes the place of the row "ohne Kategorie":
            # a patch without a category carries none, and both chosen
            # would list nothing.
            self._only_undetermined = False
        else:
            # Not `list.remove`: the guard test reads every `remove()` as
            # a file being deleted (tests/test_protection.py).
            self._chosen = [name for name in self._chosen if name != oberkategorie]
            # Its entries go with it (Frage 5): chosen again, it starts
            # without a choice that nothing on screen would name.
            self._terms.pop(oberkategorie, None)
        self._refresh()
        self.changed.emit()

    def activate(self, oberkategorie: str) -> None:
        """What a click on its tab does: the Oberkategorie becomes the
        active one - and chosen if it was not, which a click cannot ask
        for any more: only a chosen one has a tab."""
        if oberkategorie not in self._left_keys:
            return
        if oberkategorie not in self._chosen:
            self.set_chosen(oberkategorie, True)
        elif oberkategorie != self.active:
            self._chosen = [name for name in self._chosen if name != oberkategorie]
            self._chosen.append(oberkategorie)
            self._refresh()
            self.active_changed.emit()

    def set_term(self, oberkategorie: str, term: Term, chosen: bool) -> None:
        """Choose or drop one entry below a chosen Oberkategorie."""
        term = Term(*term)
        if oberkategorie not in self._chosen or term not in self._order.get(oberkategorie, ()):
            return
        mine = self._terms.setdefault(oberkategorie, set())
        if chosen == (term in mine):
            return
        (mine.add if chosen else mine.discard)(term)
        self._refresh()
        self.changed.emit()

    def choose_only(self, oberkategorie: str, term: Term) -> None:
        """Choose this entry alone below a chosen Oberkategorie: the others
        chosen there go - what a click on the right does (Aufgabe 532)."""
        term = Term(*term)
        if oberkategorie not in self._chosen or term not in self._order.get(oberkategorie, ()):
            return
        if self._terms.get(oberkategorie) == {term}:
            return
        self._terms[oberkategorie] = {term}
        self._refresh()
        self.changed.emit()

    def set_only_undetermined(self, chosen: bool) -> None:
        """What a click on the row "ohne Kategorie" does. Chosen, it
        unchooses every Oberkategorie (Verhalten A), and their entries go
        with them as they do at the tick box of an Oberkategorie."""
        if chosen == self._only_undetermined:
            return
        self._only_undetermined = chosen
        if chosen:
            self._chosen, self._terms = [], {}
        self._refresh()
        self.changed.emit()

    # --- what a click may choose (P4) ----------------------------------------

    def can_choose(self, oberkategorie: str) -> bool:
        """Whether a click reaches this row of the left list: not while it
        stands at 0 - unless it is chosen, then the click unchooses it."""
        return oberkategorie in self._chosen or self._left_counts.get(oberkategorie, 0) > 0

    def can_choose_undetermined(self) -> bool:
        """The same for the row "ohne Kategorie"."""
        return self._only_undetermined or self._undetermined_count > 0

    def can_choose_term(self, term: Term) -> bool:
        """The same for a row of the right list."""
        term = Term(*term)
        active = self.active
        return active is not None and (
            term in self._terms.get(active, ()) or self._right_counts.get(term, 0) > 0)

    def _on_left(self, row: int, _adding: bool = False) -> None:
        # Strg changes nothing here: the Oberkategorien are chosen one by
        # one, as ever.
        item = self._left.item(row)
        if item is self._undetermined_item:
            if self.can_choose_undetermined():
                self.set_only_undetermined(not self._only_undetermined)
            return
        # A heading has no key (Aufgabe 533): None is never chosen and has no
        # number, so the click chooses nothing.
        name = item.data(_KEY)
        if self.can_choose(name):
            self.set_chosen(name, name not in self._chosen)

    def _on_right(self, row: int, adding: bool = False) -> None:
        """A click takes the place of the choice in the column, Strg+Klick
        (`adding`) adds to it or drops from it (Aufgabe 532). A click on
        the one entry chosen drops it, so a click can undo a click."""
        active, term = self.active, self._right_keys[row]
        if active is None or not self.can_choose_term(term):
            return
        mine = self._terms.get(active, set())
        if adding or mine == {term}:
            self.set_term(active, term, term not in mine)
        else:
            self.choose_only(active, term)

    def _on_tab(self, index: int) -> None:
        """A tab was chosen - by a click or by the keyboard of the tab bar.
        Not while `_refresh` sets the tabs: it blocks the signal."""
        if index >= 0:
            self.activate(self._tabs.tabData(index))

    # --- the keyboard (Aufgabe 501) -------------------------------------------

    def _from_left(self, step: int) -> None:
        """The arrow key right in the left list: into the right one, on the
        row marked there last while the same column is on show, else on its
        first row. Nothing when the right list has no rows."""
        if step > 0 and self._right.count():
            if self._right.currentRow() < 0:
                self._right.setCurrentRow(0, QItemSelectionModel.SelectionFlag.NoUpdate)
            self._right.setFocus(Qt.FocusReason.OtherFocusReason)

    def _from_right(self, step: int) -> None:
        """The arrow key left in the right list: back into the left one, on
        the row of the active Oberkategorie."""
        if step < 0:
            active = self.active
            if active is not None:
                self._left.setCurrentRow(self.left_row(active),
                                         QItemSelectionModel.SelectionFlag.NoUpdate)
            self._left.setFocus(Qt.FocusReason.OtherFocusReason)

    def keyPressEvent(self, event) -> None:
        # Return and Enter that a part did not take - the tabs hand them on
        # - end here: they do nothing in the browser (Punkt 1).
        if event.key() in RETURN_KEYS:
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:
        # Let go as well, as in ui/safe_answer.py: neither half of the key
        # goes on to the parents - the lists hand it on to here.
        if event.key() in RETURN_KEYS:
            event.accept()
            return
        super().keyReleaseEvent(event)

    # --- showing -----------------------------------------------------------

    def set_counts(self, left: Mapping[str, int], right: Mapping[Term, int] | None,
                   undetermined: int = 0) -> None:
        """The numbers to show: per Oberkategorie on the left, per entry
        of the active one on the right (None while none is), and at the
        row "ohne Kategorie"."""
        self._left_counts = left
        self._right_counts = right or {}
        self._undetermined_count = undetermined
        self._refresh()

    def term_label(self, term: Term) -> str:
        if term.feinbegriff is not None:
            return term.feinbegriff
        return texts.BROWSER_NO_TERM if term.begriff is None else term.begriff

    def entry_tooltip(self, oberkategorie: str, term: Term) -> str:
        """What a Feinbegriff's row says under the mouse: where it stands -
        the row it belongs to may be scrolled away - and, where its word is
        a tag too, that tag (decision of 2026-10-10 on Bericht 432, Frage 3
        (c)). A Begriff has none: its row says all there is. The click
        hint below every row that takes a click is `_refresh`'s (Aufgabe
        534, P7)."""
        if term.feinbegriff is None:
            return ""
        lines = [texts.term_path(oberkategorie, term.begriff, term.feinbegriff)]
        tags = [f"#{tag}" for tag in tags_named_by(term.feinbegriff)]
        if len(tags) == 1:
            lines.append(texts.BROWSER_ALSO_TAG.format(tag=tags[0]))
        elif tags:
            lines.append(texts.BROWSER_ALSO_TAGS.format(tags=", ".join(tags[:-1]), last=tags[-1]))
        return "\n".join(lines)

    def _hint(self, oberkategorie: str) -> str:
        """The hint of a left row: the mark where an entry is chosen
        below the Oberkategorie (N7), or "". One entry or thirty, a
        Begriff or a Feinbegriff - the mark is the same. The delegate
        paints it as a disc (`HINT_DOT`)."""
        return HINT if self._terms.get(oberkategorie) else ""

    def _refresh(self) -> None:
        active = self.active
        for name in self._left_keys:
            item = self._items[name]
            count = self._left_counts.get(name, 0)
            text = f"{self._labels[name]} ({texts.grouped(count)})"
            item.setText(text)
            item.setData(_TICKED, name in self._chosen)
            item.setData(_MUTED, count == 0)
            item.setData(_HINT, self._hint(name))
        self._undetermined_item.setText(
            f"{texts.UNDETERMINED_LABEL} ({texts.grouped(self._undetermined_count)})")
        self._undetermined_item.setData(_TICKED, self._only_undetermined)
        self._undetermined_item.setData(_MUTED, self._undetermined_count == 0)
        self._refresh_tabs(active)

        if active != self._shown:
            # Another column: its rows, from the top.
            self._shown = active
            self._right.clear()
            self._right_keys = list(self._order.get(active, ())) if active is not None else []
            for term in self._right_keys:
                item = QListWidgetItem()
                item.setData(_LEVEL, 0 if term.feinbegriff is None else 1)
                item.setData(_ITALIC, term == OHNE_BEGRIFF)
                self._right.addItem(item)
            # Said, because the list does not do it: emptied and filled
            # again it keeps where it was scrolled to, and a column came up
            # in its middle after the one before it had been scrolled
            # (seen on a check image of Aufgabe 434).
            self._right.scrollToTop()
        ticked = self._terms.get(active, ()) if active is not None else ()
        for row, term in enumerate(self._right_keys):
            item = self._right.item(row)
            count = self._right_counts.get(term, 0)
            item.setText(f"{self.term_label(term)} ({texts.grouped(count)})")
            item.setData(_TICKED, term in ticked)
            item.setData(_MUTED, count == 0)
            # The click hint where a click lands (Aufgabe 534, P7): on the
            # rows and not on the tab, whose click makes a column active
            # and knows no Strg. Not on a row that takes no click - muted
            # and not chosen, as `can_choose_term` says.
            lines = [self.entry_tooltip(active, term)]
            if count > 0 or term in ticked:
                lines.append(texts.BROWSER_CLICK_HINT)
            item.setToolTip("\n".join(line for line in lines if line))
        # While nothing is chosen on the left, the empty right list says why
        # it is empty (E-9, Aufgabe 569); while "ohne Kategorie" is chosen,
        # that these patches have no category yet and how to give them one
        # (F-2 of 2026-10-28; Bericht 568, F-8) - the sentence for nothing
        # chosen would send one to choose what is chosen.
        self._right.set_empty_hint(texts.BROWSER_UNDETERMINED_HINT if self._only_undetermined
                                   else texts.BROWSER_TERMS_HINT if not self._chosen
                                   else "")
        # Tab passes over what is empty (Punkt 3): no tab chosen, no rows
        # on the right.
        self._tabs.setFocusPolicy(self._tabs_focus if self._tabs.count()
                                  else Qt.FocusPolicy.NoFocus)
        self._right.setFocusPolicy(Qt.FocusPolicy.StrongFocus if self._right.count()
                                   else Qt.FocusPolicy.NoFocus)

    def _refresh_tabs(self, active: str | None) -> None:
        """The tabs as `tabs` says, the active one on show - without the
        signal, which is for a tab chosen by hand."""
        self._tabs.blockSignals(True)
        try:
            wanted = self.tabs
            have = tuple(self._tabs.tabData(i) for i in range(self._tabs.count()))
            if wanted != have:
                while self._tabs.count():
                    self._tabs.removeTab(0)
                for name in wanted:
                    self._tabs.setTabData(self._tabs.addTab(self._labels[name]), name)
            if active is not None:
                self._tabs.setCurrentIndex(wanted.index(active))
        finally:
            self._tabs.blockSignals(False)

    # --- for whoever measures (tests, check images) --------------------------

    @property
    def tab_bar(self) -> QTabBar:
        return self._tabs

    @property
    def right_column(self) -> QWidget:
        """The tabs and the right list below them."""
        return self._right_column

    @property
    def left_column(self) -> QWidget:
        """The head and the left list below it."""
        return self._left_column

    @property
    def head(self) -> QWidget:
        return self._head

    @property
    def left_list(self) -> QListWidget:
        return self._left

    @property
    def right_list(self) -> QListWidget:
        return self._right

    def left_text(self, oberkategorie: str) -> str:
        return self._items[oberkategorie].text()

    def left_row(self, oberkategorie: str) -> int:
        """Where the row of this Oberkategorie stands in the left list."""
        return self._left.row(self._items[oberkategorie])

    @property
    def undetermined_row(self) -> int:
        """Where the row "ohne Kategorie" stands in the left list."""
        return self._left.row(self._undetermined_item)

    @property
    def undetermined_text(self) -> str:
        return self._undetermined_item.text()

    def left_hint(self, oberkategorie: str) -> str:
        """What stands behind `left_text`: `HINT` - painted as a disc -
        or ""."""
        return self._items[oberkategorie].data(_HINT) or ""

    def right_text(self, term: Term) -> str:
        return self._right.item(self._right_keys.index(Term(*term))).text()
