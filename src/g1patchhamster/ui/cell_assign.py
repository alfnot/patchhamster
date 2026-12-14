"""A category for a patch without one, at its cell in the list (Aufgabe
567, variant A of Bericht 564; decisions of 2026-10-28, F-1 and F-3 to F-6).

A double click on the cell "ohne Kategorie", or F2 at the row clicked
(`PatchTableView.assign_requested`), opens a frame **below that row** - so
the row stays readable, chosen and with its name -, and above it where the
list has no room below (decision of 2026-10-28 on the HALT of Aufgabe
567; in the prototype of Bericht 564 it lay over the cell). **Two
fields, as "Selbst zuordnen" on the right has them** - the Oberkategorie,
then the entry below it (`term_choices`) - and a foot that names the keys.
**Typed into, the second field searches every entry of every
Oberkategorie** ("Bass › Bass Carpet", `search_entries`): the hits stand in
a list below the fields, and a hit taken puts the first field on its
Oberkategorie and the second on its entry - the mixed form of a1 and a2
(F-3). The first field starts on its placeholder - since Aufgabe 570 (B11)
always; from 567 to 569 on the Oberkategorie remembered (Aufgaben 561 and
563) -; the focus starts in the second.

**It reaches the one row** (F-4), whatever is ticked; while anything is, a
line says so - "Gilt nur für diesen Patch. Für die 3 ausgewählten: rechts
unter „Selbst zuordnen“.", the heading on the right (`EDIT_HEADING`).

**"Eigene Kategorien" are searched too** ("Eigene Kategorien › …"; decision
of 2026-10-28 on the HALT of Aufgabe 567).

Enter takes the entry (`taken`), Esc closes the frame - with the hits open,
Enter takes the hit marked and Esc closes the hits first. The window writes
by the way of "Dem Patch zuordnen" (`MainWindow._on_category_added`): one
step, undone with Strg+Z. A click elsewhere, a scroll of the list or any
change of its rows closes the frame too, without writing. Enter at the list
itself still does nothing (Bezug 496; Bericht 564, A3).

**Since Aufgabe 600 at every patch** (S4 of Bericht 595, way RH of Bericht
594; decisions of 2026-10-31, E1 to E10 of Aufgabe 600). Above the two
fields "Heute:" and every category that counts at the row
(`detail.category_boxes`), as boxes that wrap (`pills.FlowLayout`), each
with `×` - by hand and automatic alike; the removed ones stand only on the
right (E5). Where there is one box, its Herkunft stands beside it, else in
its tooltip (Setzung S-2 of Bericht 594). **`×` marks**: the box is struck
through, and every other box that Enter takes away with it - two boxes of
one entry, a second place with the one it is made from -; a second `×`
takes the mark back. Nothing is written. **Enter writes all of it in one
step** (`changed`): what is marked - a category by hand taken back, an
automatic one removed - and the entry the fields name; with the fields
empty, what is marked alone (E4). Esc throws all of it away. With nothing
marked, Enter takes the entry as before (`taken`). A patch without a
category has no line "Heute:" and the foot of before (Setzung S-3 of
Bericht 600). **While anything is marked the foot says so** (Aufgabe 615, E1
and E2 of 2026-11-03): `CELL_FOOT_MARKED` in place of `CELL_FOOT_ALL`, until a
second `×` takes the last mark back.

**After an Enter that did nothing the foot says what is missing** (Aufgabe
617, way W-b, variant v1 of Bericht 616; F-1 (b) and the wordings of
2026-11-03): one of `CELL_HINT_*` in place of the foot, until the next change
at a field or a `×` (`_drop_hint`); then the foot that would stand without it.
Enter itself does what it did. Nothing filled, nothing to say (Setzung S-5 of
Bericht 616).

**The focus stays in the frame** at a click on `×`, on a box, on an empty
place or on the foot (E6; BF-5 of Bericht 595): `×` takes no focus - on
`xcb` Enter would press it -, the frame takes it at a click and hands it to
the second field (`setFocusProxy`). Up to Aufgabe 599 such a click gave the
focus to the list, and the frame closed (`_focus_moved`).

**A new own category from the frame** (Aufgabe 601, S5 of Bericht 595, way
(b) of Bericht 594; decisions E1 and E2 of 2026-10-31): with the first field
on "Eigene Kategorien" the second searches the own categories alone - up to
600 every Oberkategorie, and Enter took a hit where a new name was meant
(BF-5 of Bericht 594). A name with no entry and Enter close the frame and
ask for the new own category with that name (`create_requested`); the
window makes it and assigns it, with what is marked, in one step. A name
there in other letters is the entry it names, as before. Below the other
Oberkategorien nothing changed.

**While a run reads the folders `×` is grey** (Aufgabe 601, E4; F-3 of
Bericht 600), as on the right (`DetailPanel.set_busy`); Enter is refused
by the window."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QModelIndex, QRect, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame,
                               QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
                               QVBoxLayout, QWidget)

from g1patchhamster.categorize.begriffe import MYPATCHES, Term, Vocabulary
from g1patchhamster.ui import texts
from g1patchhamster.ui.data import Assignment, PatchRow, manual_entry, rejection_entry
from g1patchhamster.ui.detail import (CONFIDENCE_DOTS, Chip, Chooser, _chip_tooltip,
                                      _source_text, category_boxes, term_choices)
from g1patchhamster.ui.pills import FlowLayout
from g1patchhamster.ui.texts import grouped

#: The frame is at least this wide where the cell is narrower: two fields
#: of an Oberkategorie and an entry side by side.
MIN_WIDTH = 440

#: The list of hits shows this many rows and scrolls for the rest.
HIT_ROWS = 8


def search_entries(vocabulary: Vocabulary, first: str | None = None, *,
                   own: bool = True) -> list[tuple[str, str, Term]]:
    """What typing into the second field searches (F-3): (wording,
    Oberkategorie, entry) for every entry of every Oberkategorie - the
    entries `term_choices` offers below each, "ohne Begriff" too -, worded
    as a path, "Bass › Bass Carpet". The Oberkategorie the first field
    stands on comes first, the others in the order of the vocabulary.
    `own` False leaves out "Eigene Kategorien"; the frame searches them
    (decision of 2026-10-28)."""
    order = [name for name in vocabulary.oberkategorien if name == first]
    order += [name for name in vocabulary.oberkategorien if name != first]
    found: list[tuple[str, str, Term]] = []
    for oberkategorie in order:
        if oberkategorie == MYPATCHES and not own:
            continue
        label = texts.oberkategorie_label(oberkategorie)
        found.extend((f"{label}{texts.PATH_SEPARATOR}{wording}", oberkategorie, entry)
                     for wording, entry in term_choices(oberkategorie, vocabulary))
    return found


def _muted(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("mutedText")
    label.setWordWrap(True)
    return label


def mark_key(assignment: Assignment) -> tuple:
    """What Enter takes away for `×` at the box of `assignment` (Aufgabe
    600): a category by hand, its entry (`manual_entry`, as `×` on the right
    takes it back); an automatic one, the entry removed (`rejection_entry`:
    every automatic assignment that names it, a second place with the one it
    is made from). Boxes of one key are marked together."""
    if assignment.manual:
        return (True, *manual_entry(assignment))
    return (False, *rejection_entry(assignment))


class CellAssign(QFrame):
    """The frame at the cell of the categories of one patch - up to Aufgabe
    599 only of one without a category."""

    #: Enter with an entry named and nothing marked: (the row,
    #: Oberkategorie, Begriff, Feinbegriff), '' for none - as
    #: `DetailPanel.category_added`.
    taken = Signal(object, str, str, str)
    #: Enter with something marked (Aufgabe 600): (the row, the
    #: assignments marked - one for each `mark_key` -, the entry named as
    #: (Oberkategorie, Begriff, Feinbegriff) with None for none, or None).
    changed = Signal(object, object, object)
    #: Enter with the first field on "Eigene Kategorien" and a name below
    #: it that is none of them (Aufgabe 601, E1): (the row, the name as
    #: typed, the assignments marked - empty for none).
    create_requested = Signal(object, str, object)
    #: The frame closed; True where a key of its own closed it (Enter, Esc),
    #: so the list takes the focus back.
    finished = Signal(bool)

    def __init__(self, view: QAbstractItemView, row: PatchRow, cell: QModelIndex,
                 vocabulary: Vocabulary, ticked: int = 0,
                 *, own_in_search: bool = True, busy: bool = False):
        super().__init__(view.viewport())
        self.setObjectName("cellAssign")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.row = row
        self._view = view
        self._cell = cell
        self._vocabulary = vocabulary
        self._own = own_in_search
        self._by_key = False
        #: Below the row, or above it - settled once, at the first `_place`,
        #: so the frame does not jump when its hits open.
        self._below: bool | None = None
        #: Closed once already: a second close says nothing again.
        self._done = False
        #: The entries behind the rows of the second field.
        self._terms: list[Term] = []
        #: The boxes of "Heute:" with their assignments, and the keys
        #: marked (`mark_key`), in the order of the first click.
        self.boxes: list[tuple[Chip, Assignment]] = []
        self._marked: list[tuple] = []
        #: The `×` of the boxes, grey while a run reads (`set_busy`).
        self._crosses: list[QPushButton] = []
        #: What the foot says after an Enter that did nothing (`take`), or None.
        self._hint: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        current = self._current_line(row)
        if current is not None:
            layout.addWidget(current)
        fields = QHBoxLayout()
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setSpacing(4)
        self.first = Chooser("cellCategoryChooser")
        self.first.addItem(texts.EDIT_CATEGORY_PLACEHOLDER, userData=None)
        for name in vocabulary.oberkategorien:
            self.first.addItem(texts.oberkategorie_label(name), userData=name)
        self.second = Chooser("cellTermField")
        self.second.setEditable(True)
        self.second.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        # The hits below take the place of Qt's completion.
        self.second.setCompleter(None)
        self.second.lineEdit().setPlaceholderText(texts.CELL_TERM_PLACEHOLDER)
        fields.addWidget(self.first, 1)
        fields.addWidget(self.second, 1)
        layout.addLayout(fields)
        self.hits = QListWidget()
        self.hits.setObjectName("cellHits")
        self.hits.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hits.hide()
        layout.addWidget(self.hits)
        self._foot = _muted(self._foot_text())
        # CELL_HINT_NOT_LISTED says what was typed: "<b>x</b>" is no bold x.
        self._foot.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self._foot)
        if ticked:
            layout.addWidget(_muted(
                texts.CELL_ONLY_ROW_ONE.format(heading=texts.EDIT_HEADING) if ticked == 1
                else texts.CELL_ONLY_ROW.format(count=grouped(ticked),
                                                heading=texts.EDIT_HEADING)))

        self.first.setCurrentIndex(0)
        self._fill_terms()
        self.first.currentIndexChanged.connect(lambda _index: self._fill_terms())
        self.second.lineEdit().textEdited.connect(self._search)
        # An entry from the list of the second field: no `textEdited`, no
        # `_fill_terms` (B-6 of Bericht 616).
        self.second.currentTextChanged.connect(lambda _text: self._drop_hint())
        self.hits.itemClicked.connect(self._take_hit)
        # On the second field itself, not on its line: the editable drop-down
        # keeps the focus and hands a key on to its line past every filter
        # there - up to Aufgabe 572 Enter, Esc and the arrows never reached
        # the frame (measured at the real screen, Bericht 572, A2).
        for widget in (self.first, self.second, self.hits):
            widget.installEventFilter(self)
        # A click on a box, `×`, an empty place or the foot: the focus to
        # the frame and so to the second field, not to the list (E6).
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setFocusProxy(self.second)
        self.set_busy(busy)

        # Whatever moves the rows or the list closes the frame: it would
        # stand over another patch.
        view.verticalScrollBar().valueChanged.connect(self.close)
        view.horizontalScrollBar().valueChanged.connect(self.close)
        model = view.model()
        model.modelReset.connect(self.close)
        model.layoutChanged.connect(self.close)
        model.rowsRemoved.connect(self.close)
        QApplication.instance().focusChanged.connect(self._focus_moved)

        self._place()
        self.show()
        self.raise_()
        self.second.setFocus()

    # --- "Heute:" (Aufgabe 600) -----------------------------------------

    def _current_line(self, row: PatchRow) -> QWidget | None:
        """"Heute:" and a box with `×` for each category that counts at the
        row, wrapping; None where none counts."""
        found = category_boxes(row.assignments)
        if not found:
            return None
        line = QWidget()
        line.setObjectName("cellCurrent")
        flow = FlowLayout(line, spacing=6)
        heading = QLabel(texts.CELL_CURRENT)
        heading.setObjectName("mutedText")
        flow.addWidget(heading)
        for wording, _below, assignment in found:
            own = assignment.oberkategorie == MYPATCHES
            cross = QPushButton(texts.EDIT_REMOVE)
            cross.setObjectName("removeButton")
            cross.setToolTip(texts.CELL_MARK_TOOLTIP)
            # On `xcb` Enter presses the button with the focus (FORTSETZUNG,
            # Regel 2): Enter here is the frame's.
            cross.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            chip = Chip("ownChip" if own else "categoryChip", wording,
                        dots="" if own else CONFIDENCE_DOTS.get(assignment.confidence, ""),
                        tooltip=_chip_tooltip(assignment), remover=cross)
            cross.clicked.connect(lambda _checked=False, key=mark_key(assignment):
                                  self._mark(key))
            self.boxes.append((chip, assignment))
            self._crosses.append(cross)
            flow.addWidget(chip)
        if len(found) == 1:
            source = QLabel(_source_text(found[0][2]))
            source.setObjectName("mutedText")
            flow.addWidget(source)
        return line

    def _mark(self, key: tuple) -> None:
        """`×`: mark the key, or take its mark back; every box of it is
        struck through, or no longer. Nothing is written."""
        self._hint = None
        # Not `list.remove`: tests/test_protection.py takes every `remove`
        # for a write to the disk.
        self._marked = ([marked for marked in self._marked if marked != key]
                        if key in self._marked else [*self._marked, key])
        for chip, assignment in self.boxes:
            chip.set_struck(mark_key(assignment) in self._marked)
        self._foot.setText(self._foot_text())
        # The height is `_place`'s, not the layout's: a foot that wraps would
        # lose its second line (Bericht 615, S-1).
        self._place()

    def _foot_text(self) -> str:
        """What the keys do now: since Aufgabe 615 (E1) the foot of what is
        marked while anything is; since Aufgabe 617 the hint while there is
        one."""
        if self._hint:
            return self._hint
        if self._marked:
            return texts.CELL_FOOT_MARKED
        return texts.CELL_FOOT_ALL if self.boxes else texts.CELL_FOOT

    def _hint_text(self) -> str | None:
        """What is missing, for an Enter that did nothing (`take`); None where
        nothing is filled (S-5 of Bericht 616)."""
        first = self.first.currentData()
        typed = self.second.currentText().strip()
        if first is None:
            return texts.CELL_HINT_FIRST if typed else None
        if first == MYPATCHES:
            # A name there asks for a new own category; it never gets here.
            return texts.CELL_HINT_OWN
        if typed:
            return texts.CELL_HINT_NOT_LISTED.format(
                text=typed, ober=texts.oberkategorie_label(first))
        return texts.CELL_HINT_TERM_MARKED if self._marked else texts.CELL_HINT_TERM

    def _show_hint(self, hint: str | None) -> None:
        self._hint = hint
        self._foot.setText(self._foot_text())
        # As in `_mark`: a hint that wraps must not lose its second line.
        self._place()

    def _drop_hint(self) -> None:
        """A field or a `×` changed: the foot that stands without the hint."""
        if self._hint:
            self._show_hint(None)

    def set_busy(self, busy: bool) -> None:
        """While a run of the window reads the folders, `×` is grey (E4) -
        what is marked stays marked. Enter is refused by the window
        (`MainWindow._edit_frame`)."""
        for cross in self._crosses:
            cross.setEnabled(not busy)

    def marked(self) -> list[Assignment]:
        """The assignments marked, one for each key, in the order of the
        marks."""
        first = {}
        for _chip, assignment in self.boxes:
            first.setdefault(mark_key(assignment), assignment)
        return [first[key] for key in self._marked]

    def _fields_empty(self) -> bool:
        return self.first.currentData() is None and not self.second.currentText().strip()

    # --- the two fields ------------------------------------------------

    def _fill_terms(self, keep: Term | None = None) -> None:
        """The entries below the Oberkategorie of the first field, in the
        second; `keep` chosen where it is one of them, else the field
        empty, on its placeholder."""
        oberkategorie = self.first.currentData()
        self.second.blockSignals(True)
        self.second.clear()
        self._terms = []
        if oberkategorie is not None:
            for wording, entry in term_choices(oberkategorie, self._vocabulary):
                self.second.addItem(wording)
                self._terms.append(entry)
        self.second.setCurrentIndex(self._terms.index(keep) if keep in self._terms else -1)
        self.second.blockSignals(False)
        self._close_hits()
        self._drop_hint()

    def chosen(self) -> tuple[str, Term] | None:
        """(Oberkategorie, entry) the two fields name, or None: the first
        on its placeholder, or the text of the second no entry below it."""
        oberkategorie = self.first.currentData()
        text = self.second.currentText().strip().casefold()
        if oberkategorie is None or not text:
            return None
        for index, entry in enumerate(self._terms):
            if self.second.itemText(index).casefold() == text:
                return oberkategorie, entry
        return None

    # --- the hits ------------------------------------------------------

    def _search(self, text: str) -> None:
        """The hits for `text`: in every Oberkategorie (F-3) - **with the
        first field on "Eigene Kategorien" in the own categories alone**
        (Aufgabe 601, E1), so a new name is not taken for an entry of
        another one that holds it."""
        self._drop_hint()
        needle = text.strip().casefold()
        first = self.first.currentData()
        self.hits.clear()
        if needle:
            for wording, oberkategorie, entry in search_entries(
                    self._vocabulary, first, own=self._own):
                if first == MYPATCHES and oberkategorie != MYPATCHES:
                    continue
                if needle in wording.casefold():
                    item = QListWidgetItem(wording)
                    item.setData(Qt.ItemDataRole.UserRole, (oberkategorie, entry))
                    self.hits.addItem(item)
        if not self.hits.count():
            self._close_hits()
            return
        self.hits.setCurrentRow(0)
        rows = min(self.hits.count(), HIT_ROWS)
        self.hits.setFixedHeight(rows * self.hits.sizeHintForRow(0) + 2 * self.hits.frameWidth())
        self.hits.show()
        self._place()

    def _close_hits(self) -> None:
        if self.hits.isVisible():
            self.hits.hide()
            self._place()

    def _take_hit(self, item: QListWidgetItem | None) -> None:
        """A hit taken: the first field follows to its Oberkategorie, the
        second shows its entry (F-3). Nothing is written yet."""
        if item is None:
            return
        oberkategorie, entry = item.data(Qt.ItemDataRole.UserRole)
        self.first.blockSignals(True)
        self.first.setCurrentIndex(self.first.findData(oberkategorie))
        self.first.blockSignals(False)
        self._fill_terms(keep=entry)
        self.second.setFocus()

    # --- keys, focus, place --------------------------------------------

    def take(self) -> bool:
        """Enter: hand on what the two fields name and what is marked, and
        close. With something marked and the fields empty, what is marked
        alone (E4); with the fields naming no entry otherwise, nothing - the
        frame stays open, as it did before (Setzung S-4 of Bericht 600), and
        since Aufgabe 617 the foot says what is missing.
        **Below "Eigene Kategorien" a name that is none of them asks for a
        new own category by that name** (`create_requested`, Aufgabe 601,
        E1), with what is marked (E2)."""
        named = self.chosen()
        marked = self.marked()
        typed = self.second.currentText().strip()
        if named is None and self.first.currentData() == MYPATCHES and typed:
            self._by_key = True
            self.close()
            self.create_requested.emit(self.row, typed, tuple(marked))
            return True
        if named is None and not (marked and self._fields_empty()):
            self._show_hint(self._hint_text())
            return False
        # Closed first: the window then writes into a list without it.
        self._by_key = True
        self.close()
        if not marked:
            oberkategorie, entry = named
            self.taken.emit(self.row, oberkategorie, entry.begriff or "",
                            entry.feinbegriff or "")
        else:
            added = None if named is None else (named[0], named[1].begriff,
                                                named[1].feinbegriff)
            self.changed.emit(self.row, tuple(marked), added)
        return True

    def eventFilter(self, watched, event) -> bool:
        if event.type() != QEvent.Type.KeyPress:
            return False
        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.hits.isVisible():
                self._take_hit(self.hits.currentItem())
            else:
                self.take()
            return True
        if key == Qt.Key.Key_Escape:
            if self.hits.isVisible():
                self._close_hits()
            else:
                self._by_key = True
                self.close()
            return True
        if (key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab)
                and not event.modifiers() & (Qt.KeyboardModifier.ControlModifier
                                             | Qt.KeyboardModifier.AltModifier)):
            # Tab and Umschalt+Tab stay in the frame, from one field to the
            # other (Aufgabe 602, E1): up to 601 the second Tab left it - it
            # closed without writing, and the list moved its choice on to the
            # next patch (Bericht 601, BF-6). What is marked stays.
            (self.second if watched is self.first else self.first).setFocus()
            return True
        if (self.hits.isVisible() and watched is not self.hits
                and key in (Qt.Key.Key_Up, Qt.Key.Key_Down,
                            Qt.Key.Key_PageUp, Qt.Key.Key_PageDown)):
            QApplication.sendEvent(self.hits, QKeyEvent(event.type(), key, event.modifiers()))
            return True
        return False

    def _focus_moved(self, _old, new) -> None:
        """The focus gone elsewhere in the window closes the frame. Not the
        open list of a field: Qt shows it in a window of its own."""
        if new is None or new.window() is not self.window():
            return
        if new is self or self.isAncestorOf(new):
            return
        self.close()

    def _height(self, width: int) -> int:
        layout = self.layout()
        return (layout.totalHeightForWidth(width) if layout.hasHeightForWidth()
                else layout.totalSizeHint().height())

    def _place(self) -> None:
        """Below the row, from the left edge of its cell, as wide as the
        cell and at least `MIN_WIDTH`, inside the list. **Above the row where
        there is no room below** for the frame with its hits open (`HIT_ROWS`)
        and more above it; growing upwards then, its lower edge on the
        row's upper one."""
        viewport = self.parentWidget()
        cell: QRect = self._view.visualRect(self._cell)
        width = min(max(cell.width(), MIN_WIDTH), viewport.width())
        height = self._height(width)
        if self._below is None:
            hits = HIT_ROWS * (self.hits.fontMetrics().height() + 4) + 2 * self.hits.frameWidth()
            tallest = height + (0 if self.hits.isVisible() else hits)
            room_below = viewport.height() - cell.bottom() - 1
            self._below = room_below >= tallest or room_below >= cell.top()
        x = max(0, min(cell.left(), viewport.width() - width))
        y = cell.bottom() + 1 if self._below else cell.top() - height
        self.setGeometry(x, max(0, y), width, height)

    def closeEvent(self, event) -> None:
        super().closeEvent(event)
        if self._done:
            return
        self._done = True
        try:
            QApplication.instance().focusChanged.disconnect(self._focus_moved)
        except (RuntimeError, TypeError):
            pass
        self.finished.emit(self._by_key)
        self.deleteLater()
