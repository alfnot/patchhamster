"""The list "Zuordnungen ohne Patch" (Auftrag Abschnitt 196, L4; Aufgabe
451; Bericht 449, B.2 to B.5; "ohne Datei" until Aufgabe 465).

**An author set by hand is listed too** (Etappe H4, Aufgabe 464), in the
same row as the file's categories and tags, as "Autor „…“". It never has
the note "Es gibt noch eine Kopie": no copy carries it, and the file does
not get it back from one. **Where it stands beside a category or a tag that
has a copy**, the row has the note all the same, and its tooltip and the
question before the deletion say the copy of categories and tags alone
(Aufgabe 467, B-a and B-b of Bericht 466).

A category or a tag the user assigned stays when its file goes (Entscheid
3): the entry waits in `manual_corrections`, "ohne Datei", and hangs on the
file again when the path or the content comes back. This is where those
entries are shown and where they are deleted for good - the one place,
beside the tick in the question before a read folder is removed, where the
program deletes something the user assigned without a step to undo it
(Entscheid 19).

**One row per file**, with every category and tag it carried (decision of
2026-10-14 on Bericht 449, Frage 2 (a)) - a file with four assignments is
one row, and deleting takes all four.

**Why an entry stands without a file** is worked out here, from the folder
list and the disk - the index stores no reason. Six of them (Bericht 449,
B.2), in the order the list opens in, from "meant" to "may pass":

    d  no folder of the list holds the path
    a  the folder is listed, read, there and not empty - the file is gone
    e  the folder is listed, but no longer read
    b  the folder is listed and not found
    c  the folder is there and holds no patch
    g  the file is there, and the index does not hold it

(a) cannot be told from "deleted", "renamed and edited" or "moved out of
the list": all the program knows is that the file is not where it was.

**Nothing is chosen when the list opens, and every reason may be deleted**
(Frage 3 (a)). The question before the deletion counts by reason, and
Cancel is its default.

The rows and the question are put together without a window and are
testable so; `OrphansDialog` shows them and asks for nothing itself - the
window reads the index, asks the question and deletes
(`MainWindow.open_orphans`), for the reason `SettingsDialog` gives for its
signals.
"""

from __future__ import annotations

import html
import os
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePath

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster.index.db import (
    KIND_AUTHOR,
    KIND_CATEGORY,
    KIND_REJECTED,
    KIND_TAG,
    LooseCorrection,
)
from g1patchhamster.index.roots import Root
from g1patchhamster.parser.scan import iter_pch_files
from g1patchhamster.ui import texts, theme
from g1patchhamster.ui.safe_answer import make_safe, quiet_return
from g1patchhamster.ui.wrapping_hint import WrappingHint

#: The reasons in the order the list opens in (Bericht 449, Setzung S5).
REASON_ORDER = "daebcg"

_REASON_TEXTS = {
    "a": "ORPHANS_REASON_FILE",
    "b": "ORPHANS_REASON_FOLDER_MISSING",
    "c": "ORPHANS_REASON_FOLDER_EMPTY",
    "d": "ORPHANS_REASON_UNLISTED",
    "e": "ORPHANS_REASON_NOT_READ",
    "g": "ORPHANS_REASON_NOT_INDEXED",
}

#: How big the window opens - ten rows, and wide enough for the columns of
#: an ordinary list (Bericht 449, B.4, Möglichkeit D). Not a minimum, and
#: not a maximum either: a list whose columns need more opens wider
#: (`OrphansDialog._fit_width`).
DEFAULT_WIDTH = 1040
DEFAULT_HEIGHT = 500

#: What the window keeps free of its parent's width when it widens itself.
_BESIDE = 80

#: The columns: the tick, then the six of Bericht 449, B.4.
(COL_TICK, COL_NAME, COL_FOLDER, COL_ASSIGNED, COL_REASON, COL_NOTE,
 COL_SET) = range(7)

#: How wide the text of the note's tooltip runs before it breaks (Aufgabe
#: 468, A2: "at most about 600 px"); the tooltip adds its own margin.
NOTE_TOOLTIP_WIDTH = 560


def note_tooltip(text: str) -> str:
    """`text` as the tooltip of the note "Es gibt noch eine Kopie",
    broken into lines `NOTE_TOOLTIP_WIDTH` wide (Aufgabe 468, A2; B-a of
    Bericht 467). Qt shows a plain tooltip in one line however long - this
    one ran to some 1600 px on the Auftraggeber's screen. Rich text it
    breaks, but by a rule of its own that made these two 200 to 240 px
    narrow and tall (measured offscreen); a table of a fixed width breaks
    where it is told. The words are those of the language table, escaped.
    Only these two tooltips are set so - no other tooltip of the program."""
    return (f'<table width="{NOTE_TOOLTIP_WIDTH}" cellspacing="0" cellpadding="0"><tr><td>'
            f'{html.escape(text, quote=False)}</td></tr></table>')


@dataclass(frozen=True)
class Reason:
    """Why a file's entries stand without it: one of `REASON_ORDER`, and
    the name of the listed folder the sentence names ('' where it names
    none)."""

    code: str
    folder: str = ""

    def text(self) -> str:
        return getattr(texts, _REASON_TEXTS[self.code]).format(folder=self.folder)


@dataclass(frozen=True)
class OrphanRow:
    """One row of the list: a path and every entry without a file at it."""

    path: str
    #: Categories first, then tags, then the author, each by id - as the
    #: detail panel shows them.
    entries: tuple[LooseCorrection, ...]
    reason: Reason
    #: The listed folder that holds the path and the folders below it down
    #: to the file's ("Meine / Bass / Tief"); the parent folder by its path
    #: where no listed folder holds it.
    folder: str

    @property
    def name(self) -> str:
        """The file's name without its ending, as the list of patches
        names it."""
        return PurePath(self.path).stem

    @property
    def copy(self) -> bool:
        """A file of the index still holds the content (Entscheid 20)."""
        return any(entry.copy_in_index for entry in self.entries)

    def assigned(self) -> str:
        """What was assigned, in the words of the detail panel: a category
        by its path, by its Oberkategorie alone where it has no Begriff; a
        tag with its "#"; an author as "Autor „…“"."""
        return ", ".join(_shown(entry) for entry in self.entries)

    def assigned_on(self) -> str:
        """The day of the newest of them, here and not in UTC - when it was
        assigned, not when its file went: the index does not know that."""
        newest = max(entry.created for entry in self.entries)
        try:
            return datetime.fromisoformat(newest).astimezone().date().isoformat()
        except ValueError:
            return newest[:10]


#: The order of the kinds within a row, and the keys that name one. A
#: rejection last (Aufgabe 596; decision of 2026-10-31 on Bericht 595,
#: F-5).
_KIND_ORDER = (KIND_CATEGORY, KIND_TAG, KIND_AUTHOR, KIND_REJECTED)
_NAMES = {KIND_CATEGORY: ("NAME_CATEGORY", "NAME_CATEGORY_ARTICLE"),
          KIND_TAG: ("NAME_TAG", "NAME_TAG_ARTICLE"),
          KIND_AUTHOR: ("NAME_AUTHOR", "NAME_AUTHOR_ARTICLE"),
          KIND_REJECTED: ("NAME_REJECTED", "NAME_REJECTED_ARTICLE")}


def _shown(entry: LooseCorrection) -> str:
    """One assignment as the detail panel names it; an author by its name
    with the word for its kind - a bare name says nothing of what it is -,
    a rejection as "entfernt: Pad" (Aufgabe 596; the word since 597)."""
    if entry.kind == KIND_AUTHOR:
        return texts.NAME_AUTHOR.format(what=entry.value)
    if entry.kind == KIND_TAG:
        return f"#{entry.value}"
    if entry.kind == KIND_REJECTED:
        return texts.SHOWN_REJECTED.format(what=_category(entry))
    return _category(entry)


def _category(entry: LooseCorrection) -> str:
    """A category or a rejected one by its path, by its Oberkategorie
    alone where it has no Begriff."""
    if entry.unterkategorie:
        return texts.term_path(entry.value, entry.unterkategorie, entry.feinbegriff or None)
    return texts.oberkategorie_label(entry.value)


#: Up to how many assignments of one file a text names by name; above it,
#: it counts them (Aufgabe 452, A.2 - Setzung).
NAMED_AT_MOST = 3


def _counted(entries: Sequence[LooseCorrection]) -> str:
    kinds = Counter(entry.kind for entry in entries)
    return texts.counted(kinds[KIND_CATEGORY], kinds[KIND_TAG], kinds[KIND_AUTHOR],
                         kinds[KIND_REJECTED])


def _named(entries: Sequence[LooseCorrection], *, article: bool) -> str:
    """The assignments of one file by name, categories first: "den Tag
    „#mod“", "die Kategorie „Pad“ und den Tag „#mod“" (`article`, for the
    question) or "Tag „#mod“" (for the notice); an author "den Autor
    „…“"."""
    return texts.joined([
        getattr(texts, _NAMES[entry.kind][article]).format(
            what=entry.value if entry.kind == KIND_AUTHOR
            else _category(entry) if entry.kind == KIND_REJECTED else _shown(entry))
        for entry in entries])


def _what(rows: Sequence[OrphanRow], *, article: bool) -> str:
    """What a text says the rows hold: by name where it is one file with at
    most `NAMED_AT_MOST` assignments, counted apart otherwise."""
    entries = [entry for row in rows for entry in row.entries]
    if len(rows) == 1 and len(entries) <= NAMED_AT_MOST:
        return _named(entries, article=article)
    return _counted(entries)


def _first_up(text: str) -> str:
    return text[:1].upper() + text[1:]


def rows_from(entries: Sequence[LooseCorrection], roots: Sequence[Root]) -> list[OrphanRow]:
    """The rows of the list for these entries, in the order it opens in:
    by reason (`REASON_ORDER`), the rows with a copy last within one, then
    by folder and by name.

    **Asks the disk**, for the reasons (b), (c) and (g): whether a listed
    folder is there, whether it holds a patch, whether the file is there.
    Each folder is asked once; no file is opened."""
    grouped: dict[str, list[LooseCorrection]] = {}
    for entry in entries:
        grouped.setdefault(entry.path, []).append(entry)
    disk = _Disk()
    rows = []
    for path, group in grouped.items():
        root = next((root for root in roots
                     if PurePath(path).is_relative_to(PurePath(root.path))), None)
        rows.append(OrphanRow(
            path=path,
            entries=tuple(sorted(group, key=lambda entry: (
                _KIND_ORDER.index(entry.kind), entry.id))),
            reason=disk.reason(path, root),
            folder=_folder_text(path, root)))
    rows.sort(key=lambda row: (REASON_ORDER.index(row.reason.code), row.copy,
                               row.folder.casefold(), row.name.casefold(), row.path))
    return rows


def _folder_text(path: str, root: Root | None) -> str:
    parent = PurePath(path).parent
    if root is None:
        return str(parent)
    below = parent.relative_to(PurePath(root.path)).parts
    return " / ".join((root.label, *below))


class _Disk:
    """What the reasons ask of the disk, each listed folder once."""

    def __init__(self) -> None:
        self._there: dict[Path, bool] = {}
        self._patches: dict[Path, bool] = {}

    def reason(self, path: str, root: Root | None) -> Reason:
        if root is None:
            return Reason("d")
        if not root.read:
            return Reason("e", root.label)
        folder = Path(root.path)
        if folder not in self._there:
            self._there[folder] = folder.is_dir()
        if not self._there[folder]:
            return Reason("b", root.label)
        if os.path.exists(path):
            return Reason("g")
        if folder not in self._patches:
            self._patches[folder] = next(iter(iter_pch_files(folder)), None) is not None
        if not self._patches[folder]:
            return Reason("c", root.label)
        return Reason("a")


def menu_path() -> str:
    """Where the list is found, in the words of the menu bar: "Bearbeiten ›
    Zuordnungen ohne Patch…". Put together from the two entries, so the
    question that names the way cannot name one that is not there."""
    return texts.PATH_SEPARATOR.join(
        text.replace("&", "") for text in (texts.MENU_EDIT, texts.ORPHANS_MENU))


def count_text(rows: Sequence[OrphanRow]) -> str:
    """The line above the list: categories and tags counted apart, on how
    many patches - "1 Tag an 1 Patch, den PatchHamster nicht mehr findet."
    (Aufgabe 452, A.1 (a)); "Alles in Ordnung." without a row (A.1 (c))."""
    if not rows:
        return texts.ORPHANS_NONE
    what = _counted([entry for row in rows for entry in row.entries])
    if len(rows) == 1:
        return texts.ORPHANS_COUNT_ONE_FILE.format(what=what)
    return texts.ORPHANS_COUNT.format(what=what, files=texts.grouped(len(rows)))


def question(rows: Sequence[OrphanRow]) -> str:
    """The whole text of the question before `rows` are deleted for good
    (Aufgabe 452, A.2).

    One patch: its assignments by name - up to `NAMED_AT_MOST`, counted
    above that -, its name, the reason. Several: categories and tags
    counted apart, on how many patches, and **how many patches for each
    reason**: one line per sentence, so reasons with the same sentence are
    one line (d and e). Where a copy still carries what goes, a sentence
    says it keeps it (setting of the adviser) - categories and tags alone
    where an author goes with them (Aufgabe 467). Last: that it cannot be
    undone. The undo history is still emptied afterwards (Bericht 451, A.1
    (h)); the question no longer says so."""
    if len(rows) == 1:
        (row,) = rows
        text = texts.ORPHANS_DELETE_CONFIRM_ONE_FILE.format(
            what=_what(rows, article=True), name=row.name, reason=row.reason.text())
    else:
        by_sentence: dict[str, int] = {}
        first_at: dict[str, tuple] = {}
        for row in rows:
            sentence = row.reason.text()
            by_sentence[sentence] = by_sentence.get(sentence, 0) + 1
            first_at.setdefault(sentence, (REASON_ORDER.index(row.reason.code),
                                           row.reason.folder.casefold()))
        reasons = "\n".join(
            texts.ORPHANS_DELETE_REASON_LINE.format(count=texts.grouped(count), reason=sentence)
            for sentence, count in sorted(by_sentence.items(), key=lambda item: first_at[item[0]]))
        text = texts.ORPHANS_DELETE_CONFIRM.format(
            what=_what(rows, article=True), files=texts.grouped(len(rows)), reasons=reasons)
    if any(row.copy for row in rows):
        text += "\n\n" + _copies_keep(rows)
    return _first_up(text) + "\n\n" + texts.ORPHANS_DELETE_FINAL


def _with_author(entries: Sequence[LooseCorrection]) -> bool:
    return any(entry.kind == KIND_AUTHOR for entry in entries)


def _copies_keep(rows: Sequence[OrphanRow]) -> str:
    """"Kopien in anderen Ordnern behalten sie." - the pronoun for what is
    named: one tag, one category, or more. **With an author among the
    entries**, in the same row or in another, it says that the copies keep
    categories and tags and not the authors: an author hangs on no copy
    (Aufgabe 467)."""
    entries = [entry for row in rows for entry in row.entries]
    if _with_author(entries):
        return texts.ORPHANS_DELETE_COPIES_KEEP_AUTHORS
    if len(entries) == 1:
        return (texts.ORPHANS_DELETE_COPIES_KEEP_TAG if entries[0].kind == KIND_TAG
                else texts.ORPHANS_DELETE_COPIES_KEEP_CATEGORY)
    return texts.ORPHANS_DELETE_COPIES_KEEP


def deleted_text(rows: Sequence[OrphanRow]) -> str:
    """The notice once `rows` are deleted, all of them: "Tag „#mod“ von
    „(E)Motion Pad“ gelöscht." or "2 Kategorien und 3 Tags von 4 Patches
    gelöscht." (Aufgabe 452, A.3)."""
    if len(rows) == 1:
        text = texts.ORPHANS_DELETED_ONE_FILE.format(what=_what(rows, article=False),
                                                     name=rows[0].name)
    else:
        text = texts.ORPHANS_DELETED.format(what=_what(rows, article=False),
                                            files=texts.grouped(len(rows)))
    return _first_up(text)


def box(parent: QWidget | None, rows: Sequence[OrphanRow]) -> tuple[QMessageBox, QPushButton]:
    """(the question as a modal box, its button that says yes). Not run
    here: the caller does that and reads `clickedButton()`.

    "Abbrechen" is the default, as in `SettingsDialog.confirm_remove`: a
    stray Return must delete nothing (Bericht 449, Setzung S4) - whatever
    had the focus (`make_safe`, Aufgabe 496)."""
    dialog = QMessageBox(parent)
    dialog.setObjectName("orphansDeleteQuestion")
    dialog.setWindowTitle(texts.ORPHANS_DELETE_TITLE)
    dialog.setText(question(rows))
    dialog.setIcon(QMessageBox.Icon.Warning)
    yes = dialog.addButton(texts.ORPHANS_DELETE_YES, QMessageBox.ButtonRole.DestructiveRole)
    no = dialog.addButton(texts.ORPHANS_DELETE_NO, QMessageBox.ButtonRole.RejectRole)
    make_safe(dialog, no)
    return dialog, yes


class OrphansDialog(QDialog):
    """The window of the list. **Not modal, shown with `show()`** and one
    at a time (`MainWindow.open_orphans`), like the settings dialog and for
    its reason: a modal window waits for a click, and headless there is
    nobody to click it. The one modal thing about it is the question
    before a deletion, and that is the window's."""

    #: "Ausgewählte endgültig löschen…" was pressed, with the chosen rows.
    #: Emitted, not done here: the deletion writes the index, empties the
    #: undo history and says so in the window's notice strip.
    delete_requested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(theme.stylesheet())
        self.resize(DEFAULT_WIDTH, DEFAULT_HEIGHT)
        self._rows: list[OrphanRow] = []
        # None until the index was read once: the window opens while a
        # read of the folders runs, and then nothing is known yet.
        self._known = False
        self._busy = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self._count = QLabel()
        self._count.setObjectName("orphansCount")
        self._count.setWordWrap(True)
        layout.addWidget(self._count)

        self._intro = WrappingHint("")
        self._intro.setObjectName("mutedText")
        layout.addWidget(self._intro)

        table = QTableWidget(0, 7)
        table.setObjectName("orphansTable")
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(26)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        # **Every column as wide as its longest text**, set here and not by
        # the header (`_spread`); the room that is left goes to "Selbst
        # zugeordnet". A column that simply takes what the others leave was
        # the first form: one long path - a folder that is no longer listed
        # is named by its whole path - left it 72 px, and what is about to
        # be deleted for good read "Synth › M…" (measured, Aufgabe 451).
        # Nothing in this list is cut: the window widens for it
        # (`_fit_width`), and beyond that the table rolls sideways.
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        # The room for the columns changes with the window and with the
        # bar at the right edge.
        table.viewport().installEventFilter(self)
        self._spreading = False
        table.itemChanged.connect(self._on_item_changed)
        table.itemSelectionChanged.connect(self._sync)
        self._table = table
        layout.addWidget(table, 1)

        foot = QHBoxLayout()
        foot.setSpacing(6)
        self._select_reason = QPushButton()
        self._select_reason.setObjectName("orphansSelectReason")
        self._select_reason.clicked.connect(lambda: self.select_reason_of_current())
        foot.addWidget(self._select_reason)
        self._selected = QLabel()
        self._selected.setObjectName("mutedText")
        foot.addWidget(self._selected)
        foot.addStretch(1)
        self._delete = QPushButton()
        self._delete.setObjectName("orphansDelete")
        self._delete.clicked.connect(lambda: self.delete_requested.emit(self.selected()))
        foot.addWidget(self._delete)
        layout.addLayout(foot)

        # Why the button is grey while a read runs - said, not left to be
        # guessed (Bericht 449, Setzung S3).
        self._busy_hint = WrappingHint("")
        self._busy_hint.setObjectName("mutedText")
        self._busy_hint.setVisible(False)
        layout.addWidget(self._busy_hint)

        buttons = QHBoxLayout()
        self._close = QPushButton()
        self._close.clicked.connect(self.accept)
        buttons.addStretch(1)
        buttons.addWidget(self._close)
        layout.addLayout(buttons)
        # Return opens nothing in this window (Aufgabe 496, decision 1 (c)).
        quiet_return(self)

        self.retranslate()

    def eventFilter(self, watched, event) -> bool:
        if watched is self._table.viewport() and event.type() == QEvent.Type.Resize:
            self._spread()
        return super().eventFilter(watched, event)

    # --- what it shows ---------------------------------------------------

    def show_rows(self, rows: Sequence[OrphanRow] | None, *, busy: bool) -> None:
        """The list anew - what the index holds now. `rows` None: it could
        not be read (a read of the folders is writing it); what is on show
        stays. `busy`: such a read runs, and nothing can be deleted until
        it has ended.

        Nothing is chosen afterwards, whatever was: the rows are other
        rows now."""
        self._busy = busy
        if rows is not None:
            self._rows = list(rows)
            self._known = True
            self._fill()
            self._fit_width()
            self._spread()
        self._sync()

    def set_busy(self, busy: bool) -> None:
        """A read of the folders began or ended; the rows stay."""
        self._busy = busy
        self._sync()

    def rows(self) -> list[OrphanRow]:
        """The rows on show, in the order they were handed in."""
        return list(self._rows)

    def selected(self) -> list[OrphanRow]:
        """The rows whose box is ticked, from the top of the table down."""
        return [self._rows[tick.data(Qt.ItemDataRole.UserRole)]
                for tick in self._ticks() if tick.checkState() == Qt.CheckState.Checked]

    def select_reason_of_current(self) -> None:
        """"Alle mit diesem Grund wählen": tick every row that stands
        without its file for the reason the chosen row does - the same
        sentence, so two folders that are both not found are two reasons.

        **The chosen row is the one that is highlighted**, the one the user
        clicked - not the table's "current" cell, which Qt sets to the
        first row by itself when the table gets the keyboard: the button
        was awake then with nothing on show that "this reason" could mean
        (measured, Aufgabe 451)."""
        current = self._chosen()
        if current is None:
            return
        # By the sentence: since Aufgabe 452 "nicht mehr in der Liste" (d)
        # and "nicht mehr eingelesen" (e) read the same and are chosen
        # together (A.1 (d)).
        reason = self._rows[current.data(Qt.ItemDataRole.UserRole)].reason.text()
        self._table.blockSignals(True)
        for tick in self._ticks():
            if self._rows[tick.data(Qt.ItemDataRole.UserRole)].reason.text() == reason:
                tick.setCheckState(Qt.CheckState.Checked)
        self._table.blockSignals(False)
        self._sync()

    def retranslate(self) -> None:
        """Every text again, from the active language - called by the
        window after a switch (`MainWindow.change_language`). What is
        ticked stays ticked."""
        ticked = {self._rows[tick.data(Qt.ItemDataRole.UserRole)].path
                  for tick in self._ticks() if tick.checkState() == Qt.CheckState.Checked}
        self.setWindowTitle(texts.ORPHANS_TITLE)
        self._intro.setText(texts.ORPHANS_INTRO)
        self._table.setHorizontalHeaderLabels([
            "", texts.ORPHANS_COL_NAME, texts.ORPHANS_COL_FOLDER, texts.ORPHANS_COL_ASSIGNED,
            texts.ORPHANS_COL_REASON, texts.ORPHANS_COL_NOTE, texts.ORPHANS_COL_SET])
        self._select_reason.setText(texts.ORPHANS_SELECT_REASON)
        self._delete.setText(texts.ORPHANS_DELETE)
        self._busy_hint.setText(texts.ORPHANS_BUSY)
        self._close.setText(texts.SETTINGS_CLOSE)
        self._fill(ticked)
        self._fit_width()
        self._spread()
        self._sync()

    # --- inside ----------------------------------------------------------

    def _ticks(self) -> list[QTableWidgetItem]:
        return [self._table.item(position, COL_TICK)
                for position in range(self._table.rowCount())]

    def _chosen(self) -> QTableWidgetItem | None:
        """The tick item of the highlighted row, None without one."""
        chosen = self._table.selectionModel().selectedRows()
        return self._table.item(chosen[0].row(), COL_TICK) if chosen else None

    def _fit_width(self) -> None:
        """Widen the window until every column has room for its longest
        text - never beyond the window it belongs to (the screen, without
        one), and never narrower than it is: whoever dragged it wider
        keeps that. What still does not fit rolls sideways."""
        table = self._table
        margins = self.layout().contentsMargins()
        needed = (self._to_contents() + 2 * table.frameWidth() + margins.left()
                  + margins.right() + table.verticalScrollBar().sizeHint().width())
        owner = self.parentWidget()
        room = (owner.width() if owner is not None else self.screen().availableGeometry().width())
        wanted = min(needed, room - _BESIDE)
        if wanted > self.width():
            self.resize(wanted, self.height())

    def _to_contents(self) -> int:
        """Every column as wide as its longest text and its heading; the
        width of all of them together."""
        header = self._table.horizontalHeader()
        header.resizeSections(QHeaderView.ResizeMode.ResizeToContents)
        return header.length()

    def _spread(self) -> None:
        """The columns at their contents, and what the table has beyond
        that given to "Selbst zugeordnet" - the one column whose text can
        be long. With less room than the contents need, every column
        keeps its width and the table rolls sideways."""
        if self._spreading:
            return
        self._spreading = True
        try:
            spare = self._table.viewport().width() - self._to_contents()
            if spare > 0:
                header = self._table.horizontalHeader()
                header.resizeSection(COL_ASSIGNED, header.sectionSize(COL_ASSIGNED) + spare)
        finally:
            self._spreading = False

    def _fill(self, ticked: frozenset[str] | set[str] = frozenset()) -> None:
        """The table from `_rows`, in their order. Sorting is switched off
        while it is filled - a table that sorts moves a row the moment one
        of its cells is set - and on again without a column: the order of
        `rows_from` is none a single column gives, and a click on a header
        sorts by that column from then on."""
        table = self._table
        table.blockSignals(True)
        table.setSortingEnabled(False)
        table.clearContents()
        table.setRowCount(len(self._rows))
        for position, row in enumerate(self._rows):
            tick = QTableWidgetItem()
            tick.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
                          | Qt.ItemFlag.ItemIsSelectable)
            tick.setCheckState(Qt.CheckState.Checked if row.path in ticked
                               else Qt.CheckState.Unchecked)
            # Which row of `_rows` this is - the table may be sorted anew.
            tick.setData(Qt.ItemDataRole.UserRole, position)
            table.setItem(position, COL_TICK, tick)
            cells = {
                COL_NAME: row.name,
                COL_FOLDER: row.folder,
                COL_ASSIGNED: row.assigned(),
                COL_REASON: row.reason.text(),
                COL_NOTE: texts.ORPHANS_NOTE_COPY if row.copy else "",
                COL_SET: row.assigned_on(),
            }
            for column, text in cells.items():
                item = QTableWidgetItem(text)
                if column in (COL_NAME, COL_FOLDER):
                    item.setToolTip(row.path)
                elif column == COL_ASSIGNED:
                    item.setToolTip(text)
                elif column == COL_NOTE and row.copy:
                    # The copy carries the categories and tags of the row,
                    # never its author (Aufgabe 467). Broken into lines
                    # (Aufgabe 468).
                    item.setToolTip(note_tooltip(texts.ORPHANS_NOTE_COPY_TOOLTIP_AUTHOR
                                                 if _with_author(row.entries)
                                                 else texts.ORPHANS_NOTE_COPY_TOOLTIP))
                table.setItem(position, column, item)
        table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        table.setSortingEnabled(True)
        table.blockSignals(False)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() == COL_TICK:
            # A click on the box ticks it and highlights nothing by itself.
            # The row becomes the chosen one here, so "Alle mit diesem
            # Grund wählen" right after a tick means the reason of the row
            # just ticked.
            self._table.selectRow(item.row())
            self._sync()

    def _sync(self) -> None:
        """The line above, the count beside the button and the buttons,
        from what is on show and ticked."""
        self._count.setText(count_text(self._rows) if self._known else "")
        # "Alles in Ordnung." stands alone (Aufgabe 452, A.1 (c)).
        self._intro.setVisible(not (self._known and not self._rows))
        chosen = len(self.selected())
        self._selected.setText(texts.ORPHANS_SELECTED.format(
            count=texts.grouped(chosen), total=texts.grouped(len(self._rows))))
        self._selected.setVisible(bool(self._rows))
        self._select_reason.setEnabled(self._chosen() is not None)
        self._select_reason.setVisible(bool(self._rows))
        # Grey while a read of the folders runs: it holds the index until
        # it is done, and a deletion beside it would wait for it or fail
        # (Bericht 449, B.5, S7).
        self._delete.setEnabled(bool(chosen) and not self._busy)
        self._busy_hint.setVisible(self._busy)
