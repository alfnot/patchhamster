"""The user's own categories in the window (Etappe I, Bau I2, Aufgabe 490).

The decisions of the Auftraggeber of 2026-10-17 on Bericht 488, by their
numbers: an own category is made in the second drop-down of the detail
panel - "+ Neue eigene Kategorie…", made and assigned to the patch at once
(P-c) - and in a window "Eigene Kategorien…" under "Bearbeiten" (P-b);
renamed and deleted there (the menu of its row on the right of the column
browser, U-a, is gone since Aufgabe 496: the decision of 2026-10-18 lifted
U-a); the question before deleting in the words of Bericht 488, C3 (3).
Each of the three is one step of Rückgängig (4). A name is
taken by the rules of (14) - `ui/edits.user_category_name` -, and one that
is refused is said in the window of the field, which stays open.

What is in here builds and words; it writes nothing. The window reads the
index, asks through its `_exec_dialog` seam, writes through `ui/edits.py`
and keeps the step (`MainWindow.create_user_category`,
`rename_user_category`, `delete_user_category`), for the reason
`OrphansDialog` gives for its signals.

**The question before deleting counts what goes** (`db.UserCategoryCount`):
the patches - a group of byte-identical copies is one -, the files with
the copies, and the assignments without a patch (decision (6) (b) (i)),
which go too and which the wording of C3 does not name: a sentence of its
own says so, only where there are any. An own category with no patch is
asked about as well, with a sentence that says it holds none.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster.index.db import UserCategoryCount
from g1patchhamster.ui import edits, texts, theme, undo
from g1patchhamster.ui.safe_answer import make_safe, quiet_return
from g1patchhamster.ui.wrapping_hint import WrappingHint

#: How wide the window of a name is at least: "Name der neuen eigenen
#: Kategorie:" and a refusal fit without wrapping at the usual font.
NAME_WIDTH = 380


# --- a name -------------------------------------------------------------------


def refusal(error: edits.NameRefused, names: Sequence[str]) -> str:
    """What the window of the field says about a name refused by decision
    (14). "Schon vorhanden" names the own category that has it - written
    as it is on the list, which may differ in its case from what was
    typed."""
    if isinstance(error, edits.NameTaken):
        folded = str(error).casefold()
        taken = next((name for name in names if name.casefold() == folded), str(error))
        return texts.USER_CATEGORY_TAKEN.format(name=taken)
    if isinstance(error, edits.NameWithSeparator):
        return texts.USER_CATEGORY_SEPARATOR
    return texts.USER_CATEGORY_EMPTY


class NameDialog(QDialog):
    """A field for a name, with a button that says what happens and
    "Abbrechen". Modal; the window runs it through `_exec_dialog`.

    **A refused name keeps it open** (Aufgabentext 490, e)): the button
    checks the name (`check` - `edits.user_category_name` against the list
    of the index) and, where it is refused, says why below the field and
    waits; what was typed stays, to be mended. Taken, `name` is the name
    as it is stored - the blanks at its edges gone."""

    def __init__(self, parent: QWidget | None, *, title: str, label: str, yes: str,
                 check: Callable[[str], str], names: Sequence[str], text: str = "",
                 hint: str = ""):
        super().__init__(parent)
        self.setObjectName("userCategoryName")
        self.setStyleSheet(theme.stylesheet())
        self.setWindowTitle(title)
        self.setModal(True)
        self._check = check
        self._names = tuple(names)
        #: The name as stored, once the button took it; None until then.
        self.name: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)
        self.label = QLabel(label)
        self.label.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.label)
        self.field = QLineEdit(text)
        self.field.setObjectName("userCategoryField")
        self.field.selectAll()
        layout.addWidget(self.field)
        #: Below the field: why the name was refused. Empty and hidden until
        #: one is.
        self.message = WrappingHint("")
        self.message.setObjectName("errorText")
        self.message.setVisible(False)
        layout.addWidget(self.message)
        if hint:
            note = WrappingHint(hint)
            note.setObjectName("mutedText")
            layout.addWidget(note)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.yes = QPushButton(yes)
        self.yes.setObjectName("userCategoryYes")
        self.yes.setDefault(True)
        self.yes.clicked.connect(self.take)
        self.no = QPushButton(texts.USER_CATEGORY_CANCEL)
        self.no.clicked.connect(self.reject)
        buttons.addWidget(self.yes)
        buttons.addWidget(self.no)
        layout.addLayout(buttons)
        self.setMinimumWidth(NAME_WIDTH)
        # Typing mends a refusal: the sentence goes until the next try.
        self.field.textEdited.connect(lambda _text: self.message.setVisible(False))
        self.field.setFocus()

    def take(self) -> None:
        """The button: the name, if it may be taken, and the window closes
        with it; otherwise the reason, and the window stays."""
        try:
            self.name = self._check(self.field.text())
        except edits.NameRefused as error:
            self.message.setText(refusal(error, self._names))
            self.message.setVisible(True)
            self.field.setFocus()
            return
        self.accept()


# --- the question before deleting ------------------------------------------------


def question(name: str, count: UserCategoryCount, menu: str) -> tuple[str, str]:
    """(the question, the lines below it) before the own category `name`
    is deleted. The question and the sentence on the patches in the words
    of Bericht 488, C3 (decision (3)); one patch, one file and none have a
    form of their own. Where assignments without a patch go too (decision
    (6) (b) (i)), a sentence says how many and where their list is
    (`menu`, "Bearbeiten › Zuordnungen ohne Patch…"). Last, how to undo."""
    if count.groups == 0:
        patches = texts.USER_CATEGORY_DELETE_EMPTY
    elif count.groups == 1 and count.files == 1:
        patches = texts.USER_CATEGORY_DELETE_PATCHES_ONE_FILE
    elif count.groups == 1:
        patches = texts.USER_CATEGORY_DELETE_PATCHES_ONE.format(files=texts.grouped(count.files))
    else:
        patches = texts.USER_CATEGORY_DELETE_PATCHES.format(
            patches=texts.grouped(count.groups), files=texts.grouped(count.files))
    lines = [patches]
    if count.loose == 1:
        lines.append(texts.USER_CATEGORY_DELETE_LOOSE_ONE.format(menu=menu))
    elif count.loose:
        lines.append(texts.USER_CATEGORY_DELETE_LOOSE.format(count=texts.grouped(count.loose),
                                                             menu=menu))
    lines.append(texts.USER_CATEGORY_DELETE_UNDO)
    return texts.USER_CATEGORY_DELETE_ASK.format(name=name), " ".join(lines)


def delete_box(parent: QWidget | None, name: str, count: UserCategoryCount,
               menu: str) -> tuple[QMessageBox, QPushButton]:
    """(the question as a modal box, its button that deletes). Not run
    here: the caller does that and reads `clickedButton()`. "Abbrechen"
    is the default (C3), and Return answers it whatever had the focus
    (`make_safe`, Aufgabe 496): a stray Return deletes nothing."""
    box = QMessageBox(parent)
    box.setObjectName("userCategoryDeleteQuestion")
    box.setWindowTitle(texts.USER_CATEGORY_DELETE_TITLE)
    box.setIcon(QMessageBox.Icon.Question)
    lead, below = question(name, count, menu)
    box.setText(lead)
    box.setInformativeText(below)
    yes = box.addButton(texts.USER_CATEGORY_DELETE_YES, QMessageBox.ButtonRole.DestructiveRole)
    no = box.addButton(texts.USER_CATEGORY_CANCEL, QMessageBox.ButtonRole.RejectRole)
    make_safe(box, no)
    return box, yes


# --- the notice strip ------------------------------------------------------------


def notice(step: undo.Step, *, done: bool) -> str:
    """The notice for a step that changed the list of own categories, when
    made (`done` False) or undone. `step.begriff` is the name - after
    renaming, the new one, and `step.other` the old one. Making one from
    the detail panel assigns it as well (P-c): its `files` are the files
    it reached, and the notice names them; made in the window "Eigene
    Kategorien" it reached none. Deleting one names, after the files, the
    assignments whose file is no longer found that went with it, where
    there were any (`step.loose`; Aufgabe 491, S-6).

    **The patches first** where it was made for the ticked patches, made or
    undone (`_created_for_checked`; Aufgabe 567, and undone since Aufgabe
    570, B12), and where it was made at one patch (`_created_for_row`;
    Aufgabe 570, B13). Undone at one patch it still counts files."""
    name, files = step.begriff, step.files
    if step.change == undo.CREATED and step.checked and step.patches:
        return _created_for_checked(step, done=done)
    if step.change == undo.CREATED and not done and files and step.name:
        return _created_for_row(step)
    if step.change == undo.RENAMED:
        key = "USER_CATEGORY_UNDONE_RENAMED" if done else "USER_CATEGORY_RENAMED"
        return getattr(texts, key).format(name=name, before=step.other)
    if step.change == undo.CREATED:
        key = "USER_CATEGORY_UNDONE_CREATED" if done else "USER_CATEGORY_CREATED"
        # Made with files, it is told above - at the ticked patches or at
        # the one on show (B13). Up to 569 here "… und an 2 Dateien
        # zugeordnet (mit den Duplikaten)." (USER_CATEGORY_CREATED_ASSIGNED,
        # gone): a step made with files but without a patch's name - which
        # the window does not build - says only that it was made, rather
        # than ask for a wording that is no more (Bericht 570, D-1).
        if files and done:
            key += "_ASSIGNED_ONE" if files == 1 else "_ASSIGNED"
    else:
        key = "USER_CATEGORY_UNDONE_DELETED" if done else "USER_CATEGORY_DELETED"
        if files > 1:
            key += "_MANY"
        elif files == 1:
            key += "_ONE"
    text = getattr(texts, key).format(name=name, count=texts.grouped(files))
    if step.change == undo.DELETED and not done and step.loose:
        # Its assignments whose file is no longer found went too (decision
        # (6) (b) (i)); the question named them, and so does the notice
        # (Aufgabe 491, S-6).
        loose = (texts.USER_CATEGORY_DELETED_LOOSE_ONE if step.loose == 1
                 else texts.USER_CATEGORY_DELETED_LOOSE.format(count=texts.grouped(step.loose)))
        text = f"{text} {loose}"
    return text


def _created_for_checked(step: undo.Step, *, done: bool = False) -> str:
    """Made for the ticked patches (decision E-4, Aufgabe 566): **the patches
    first, the files after** (decision on G-1 of Bericht 566, F-2; Aufgabe
    567) - as the notices of "Selbst zuordnen" count them
    (`MainWindow._made_sentences`): "Eigene Kategorie „Pads“ angelegt und
    den 3 ausgewählten Patches zugeordnet – mit ihren Duplikaten 6 Dateien."
    Files where the list counts them ("Duplikate ausblenden" off); the tail
    only where more files changed than that.

    **Undone too** (`done`; decision B12 of 2026-10-28 on F-1 of Bericht
    567, Aufgabe 570): "Rückgängig: eigene Kategorie „Pads“ wieder
    entfernt, auch bei den 3 ausgewählten Patches – mit ihren Duplikaten 6
    Dateien." Up to 569 "…, auch an 6 Dateien." (USER_CATEGORY_UNDONE_*)."""
    count = step.patches
    stem = "USER_CATEGORY_UNDONE_CREATED_CHECKED" if done else "USER_CATEGORY_CREATED_CHECKED"
    key = stem + ("_FILE" if step.in_files else "") + ("_ONE" if count == 1 else "")
    text = getattr(texts, key).format(name=step.begriff, count=texts.grouped(count))
    return text + _files_tail(step, count) + "."


def _created_for_row(step: undo.Step) -> str:
    """Made at one patch, from the second drop-down of the detail panel
    without ticks (decision B13 of 2026-10-28 on F-2 of Bericht 567, Aufgabe
    570): **the patch first, by its name, the files after** - "Eigene
    Kategorie „R“ angelegt und dem Patch „P“ zugeordnet – mit seinem
    Duplikat 2 Dateien." -, as `_created_for_checked` and the notices of
    "Selbst zuordnen" for one patch (EDIT_MADE_ROW_*). "der Datei" while the
    list counts files. Up to 569 "… angelegt und an 2 Dateien zugeordnet
    (mit den Duplikaten)." (USER_CATEGORY_CREATED_ASSIGNED*)."""
    key = "USER_CATEGORY_CREATED_ROW" + ("_FILE" if step.in_files else "")
    text = getattr(texts, key).format(name=step.begriff, patch=step.name)
    return text + _files_tail(step, 1) + "."


def _files_tail(step: undo.Step, count: int) -> str:
    """" – mit ihren Duplikaten 6 Dateien" after `count` patches, or "" where
    no more files changed than that (EDIT_MADE_TAIL_*)."""
    if step.files <= count:
        return ""
    if count > 1:
        tail = texts.EDIT_MADE_TAIL_MANY
    elif step.files == 2:
        tail = texts.EDIT_MADE_TAIL_FILE_ONE if step.in_files else texts.EDIT_MADE_TAIL_PATCH_ONE
    else:
        tail = texts.EDIT_MADE_TAIL_FILE if step.in_files else texts.EDIT_MADE_TAIL_PATCH
    return tail.format(files=texts.grouped(step.files))


# --- the window "Eigene Kategorien…" ---------------------------------------------


class UserCategoriesDialog(QDialog):
    """The window "Eigene Kategorien…" of the menu "Bearbeiten" (P-b): the
    own categories by name (decision (15)), each with the number of its
    patches, and "Neu…", "Umbenennen…", "Löschen…", "Schliessen". The one
    place that always works - also with no patch at hand, and for one that
    holds none: here a new user makes a first own category without a patch.

    **Not modal, shown with `show()` and one at a time**, like the list
    "Zuordnungen ohne Patch" and for its reason (`OrphansDialog`). It asks
    for nothing and writes nothing itself: the buttons say what was asked
    for, the window asks and writes and then shows the list anew
    (`show_list`). While a read of the folders runs, the three buttons are
    grey and a sentence says why (`set_busy`).

    **Return opens nothing here** (decision 1 (c) of 2026-10-18, Aufgabe
    496; `quiet_return`): until then "Neu…" was the default Qt chose, and
    Return asked for a new own category (B2) - and on a button that had
    the focus Return pressed it."""

    #: "Neu…" was pressed.
    new_requested = Signal()
    #: "Umbenennen…" or "Löschen…", with the name chosen in the list.
    rename_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("userCategoriesDialog")
        self.setStyleSheet(theme.stylesheet())
        self.resize(420, 360)
        self._entries: list[tuple[str, int]] = []
        self._busy = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        self._intro = WrappingHint("")
        self._intro.setObjectName("mutedText")
        layout.addWidget(self._intro)
        self._list = QListWidget()
        self._list.setObjectName("userCategoriesList")
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._list.itemSelectionChanged.connect(self._sync)
        self._list.itemDoubleClicked.connect(lambda _item: self._ask(self.rename_requested))
        layout.addWidget(self._list, 1)
        self._empty = QLabel()
        self._empty.setObjectName("mutedText")
        layout.addWidget(self._empty)
        self._busy_hint = WrappingHint("")
        self._busy_hint.setObjectName("mutedText")
        self._busy_hint.setVisible(False)
        layout.addWidget(self._busy_hint)

        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        self.new = QPushButton()
        self.new.setObjectName("userCategoriesNew")
        self.new.clicked.connect(lambda: self.new_requested.emit())
        self.rename = QPushButton()
        self.rename.setObjectName("userCategoriesRename")
        self.rename.clicked.connect(lambda: self._ask(self.rename_requested))
        self.delete = QPushButton()
        self.delete.setObjectName("userCategoriesDelete")
        self.delete.clicked.connect(lambda: self._ask(self.delete_requested))
        self.close_button = QPushButton()
        self.close_button.clicked.connect(self.accept)
        for button in (self.new, self.rename, self.delete):
            buttons.addWidget(button)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)
        quiet_return(self)
        self.retranslate()

    # --- what it shows ---------------------------------------------------------

    def show_list(self, entries: Sequence[tuple[str, int]] | None, *, busy: bool,
                  chosen: str | None = None) -> None:
        """The list anew: (name, patches) in the order to show - by name.
        `entries` None: the index could not be read just now; what is on
        show stays. `chosen` is chosen afterwards where it is listed -
        one just made or renamed -, else the one chosen before stays."""
        self._busy = busy
        if entries is not None:
            keep = chosen if chosen is not None else self.chosen()
            self._entries = list(entries)
            self._list.blockSignals(True)
            self._list.clear()
            for name, patches in self._entries:
                item = QListWidgetItem(f"{name} ({texts.grouped(patches)})")
                item.setData(Qt.ItemDataRole.UserRole, name)
                self._list.addItem(item)
                if name == keep:
                    item.setSelected(True)
                    self._list.setCurrentItem(item)
            self._list.blockSignals(False)
        self._sync()

    def set_busy(self, busy: bool) -> None:
        """A read of the folders began or ended; the list stays."""
        self._busy = busy
        self._sync()

    def names(self) -> list[str]:
        return [name for name, _patches in self._entries]

    def rows(self) -> list[str]:
        """The rows as they read, top to bottom."""
        return [self._list.item(i).text() for i in range(self._list.count())]

    def chosen(self) -> str | None:
        items = self._list.selectedItems()
        return items[0].data(Qt.ItemDataRole.UserRole) if items else None

    def choose(self, name: str) -> None:
        """Choose the row of `name`, as a click does."""
        for i in range(self._list.count()):
            item = self._list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == name:
                self._list.setCurrentItem(item)
                item.setSelected(True)
                return

    def retranslate(self) -> None:
        """Every text again, from the active language - called by the
        window after a switch. The rows keep their names; their numbers
        are written in the new language's way."""
        self.setWindowTitle(texts.USER_CATEGORIES_TITLE)
        self._intro.setText(texts.USER_CATEGORIES_INTRO)
        self._empty.setText(texts.USER_CATEGORIES_EMPTY)
        self._busy_hint.setText(texts.USER_CATEGORIES_BUSY)
        self.new.setText(texts.USER_CATEGORIES_NEW)
        self.rename.setText(texts.USER_CATEGORIES_RENAME)
        self.delete.setText(texts.USER_CATEGORIES_DELETE)
        self.close_button.setText(texts.SETTINGS_CLOSE)
        self.show_list(self._entries, busy=self._busy)

    # --- inside ----------------------------------------------------------------

    def _ask(self, signal) -> None:
        name = self.chosen()
        if name is not None and not self._busy:
            signal.emit(name)

    def _sync(self) -> None:
        self._empty.setVisible(not self._entries)
        self._busy_hint.setVisible(self._busy)
        self.new.setEnabled(not self._busy)
        chosen = self.chosen() is not None
        self.rename.setEnabled(chosen and not self._busy)
        self.delete.setEnabled(chosen and not self._busy)
