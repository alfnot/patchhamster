"""Adding or editing one folder in the list.

Separate from the settings dialog because the questions are different in
kind: the settings dialog asks "which folders", this one asks "what is
this folder for". Putting the roles inline in the list would have meant
four tick boxes on every row, and the list is something a person reads at
a glance.

It refuses rather than stores, like the rest of this dialog family: the
reason is shown beside the fields that produced it, never as a message box
on top of a dialog (which is both worse to read and the trap that hung
this test suite twice).
"""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster.index.classify import CATEGORIES_ARCHIVE, SMITH_TONY_ROOT
from g1patchhamster.index.collections_found import CollectionSearch
from g1patchhamster.index.roots import (
    INSIDE_ARCHIVE,
    MAX_ROOTS,
    FolderConflict,
    Root,
    check_new_label,
    check_not_listed,
    check_root,
    check_roots,
)
from g1patchhamster import protection
from g1patchhamster.ui import texts, theme
from g1patchhamster.ui.folder_list import role_hint
from g1patchhamster.ui.wrapping_hint import WrappingHint

#: Why Apply was refused although the fields are fine: the entry being
#: edited is no longer in the list as it was opened (Aufgabe 375, O2).
#: Gone - no entry has its name or its folder any more; changed - one
#: still has, but not as it was, and applying would overwrite that.
ENTRY_GONE = "entry_gone"
ENTRY_CHANGED = "entry_changed"

#: What the two collections are called in the line under the folder
#: (Aufgabe 429, D4) - names, the same in every language.
COLLECTION_NAMES = {CATEGORIES_ARCHIVE: "CategoriesArchive", SMITH_TONY_ROOT: "Tony Smyth"}

#: How long the search for the collections may hold the dialog at once
#: (Aufgabe 429, A.4): the first stretch when a folder is chosen, and each
#: one after it from the timer. Below what is felt as a wait - the whole
#: archive, 50681 files, takes 0.04 s once the system has its folders in
#: memory, and 0.5 s was measured when it had not (Bericht 429, A.4).
SEARCH_FIRST_S = 0.05
SEARCH_STEP_S = 0.01


class RootDialog(QDialog):
    """Ask for one folder's path, name and roles.

    `existing` is the rest of the list, so the checks that need to see the
    others - overlap, duplicate names, the count - can run here rather than
    after the dialog has closed and the user has stopped looking.

    `roots`, when given, is where the whole list is read from at the
    moment of Apply, and then it, not `existing`, is what is checked
    against (Aufgabe 375, O2). The list can change while this dialog is
    open - the entry removed beside it, or changed in a second sub-dialog -
    and a check against the list of the moment it opened let Apply close
    the dialog on a change that could no longer be made: refused behind
    it, or lost in silence (Bericht 374, C.3).
    """

    def __init__(self, existing: list[Root], root: Root | None = None, parent=None,
                 roots: Callable[[], Sequence[Root]] | None = None):
        super().__init__(parent)
        self._existing = list(existing)
        self._roots = roots
        self._editing = root
        self.setWindowTitle(texts.SETTINGS_ROOT_TITLE)
        self.setStyleSheet(theme.stylesheet())
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(6)
        self._path_label = QLabel(texts.SETTINGS_ROOT_PATH)
        row.addWidget(self._path_label)
        self._path = QLineEdit(str(root.path) if root else "")
        self._path.setObjectName("rootPath")
        # Read-only for the same reason the export field is: a hand-typed
        # path that does not exist would only fail later.
        self._path.setReadOnly(True)
        self._path.setCursorPosition(0)
        row.addWidget(self._path, 1)
        choose = QPushButton(texts.SETTINGS_CHOOSE)
        choose.setObjectName("chooseRootPath")
        choose.clicked.connect(self._choose)
        self._choose_button = choose
        row.addWidget(choose)
        layout.addLayout(row)

        # `WrappingHint` for each text that wraps (Aufgabe 375, O3): this
        # dialog is a window of its own and grows to its layout's minimum,
        # where a plain wrapped label counts as one line - the warning got
        # 26px of the 51px it needs (Bericht 374, C.4).
        #
        # Which of the two collections the folder holds (Aufgabe 429, D3):
        # under the row with the folder, for an entry being edited too.
        # Nothing to tick: the reading recognises them by itself, and this
        # says what it will find. Only while "read" is ticked (Aufgabe 430,
        # A1) - until then it stood there for an export target as well,
        # "the patches are categorised by name and content", where nothing
        # is read at all (Bericht 429, W3).
        self._collections = WrappingHint()
        self._collections.setObjectName("mutedText")
        self._collections.setVisible(False)
        layout.addWidget(self._collections)
        self._search: CollectionSearch | None = None
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(0)
        self._search_timer.timeout.connect(self._search_on)

        name_row = QHBoxLayout()
        name_row.setSpacing(6)
        self._label_label = QLabel(texts.SETTINGS_ROOT_LABEL)
        name_row.addWidget(self._label_label)
        self._label = QLineEdit(root.label if root else "")
        self._label.setObjectName("rootLabel")
        name_row.addWidget(self._label, 1)
        layout.addLayout(name_row)

        # **Nothing is ticked for a folder being added** (Aufgabe 429, D2;
        # Auftrag Abschnitt 207.4, Frage 3): what the folder is for is
        # chosen, not found ticked - until Aufgabe 429 "read" and "checked
        # at every start" came ticked, and Apply entered a folder nobody
        # had looked at a box for. An entry being edited opens as stored.
        self._read = QCheckBox(texts.SETTINGS_ROOT_READ)
        self._read.setObjectName("rootRead")
        self._read.setChecked(root.read if root else False)
        # Whether the entry was read when the dialog opened: only then is
        # there anything "read" taken away removes (`_read_off_hint`).
        self._was_read = bool(root and root.read)
        self._write = QCheckBox(texts.SETTINGS_ROOT_WRITE)
        self._write.setObjectName("rootWrite")
        self._write.setChecked(root.write if root else False)
        # No "read-only" box any more (β, Aufgabe 306): whatever is not an
        # export target is protected, so `_write` is the one switch. What
        # the old box also decided - whether the folder is re-read - is
        # this one now.
        self._rescan = QCheckBox(texts.SETTINGS_ROOT_RESCAN)
        self._rescan.setObjectName("rootRescan")
        # Ticked for a folder being added although "read" is not: the
        # first `_follow_read` below greys it out, unticks it and keeps the
        # tick - so it sets itself once "read" is ticked (D2).
        self._rescan.setChecked(root.rescan if root else True)
        # The tick "checked at every start" had while "read" was off and
        # it was greyed out (`_follow_read`), for when "read" comes back.
        self._rescan_kept = self._rescan.isChecked()
        # Before the loop, so the box is greyed out or back by the time
        # `_update_warning` reads it.
        self._read.toggled.connect(self._follow_read)
        # The line about the collections comes and goes with "read".
        self._read.toggled.connect(self._show_collections)
        # Under "read", the box it speaks of ("without this tick"): what
        # taking it away does to an entry that was read (D4).
        self._read_off_hint = WrappingHint(texts.SETTINGS_ROOT_READ_OFF_HINT)
        self._read_off_hint.setObjectName("mutedText")
        self._read_off_hint.setVisible(False)
        for box in (self._read, self._write, self._rescan):
            layout.addWidget(box)
            if box is self._read:
                layout.addWidget(self._read_off_hint)
            box.toggled.connect(self._update_warning)

        # Shown while the boxes are being ticked, not after the fact: the
        # consequence of read+write is surprising rather than wrong, and a
        # surprise is best delivered before the decision (Auftrag 24).
        # Which of two texts, if any, says `role_hint` (Aufgabe 377, U2).
        self._warning = WrappingHint(texts.SETTINGS_ROLE_DUPLICATES)
        self._warning.setObjectName("mutedText")
        layout.addWidget(self._warning)

        # While nothing is chosen - Apply is greyed out until then (D2).
        self._choose_role = WrappingHint(texts.SETTINGS_ROOT_CHOOSE_ROLE)
        self._choose_role.setObjectName("mutedText")
        layout.addWidget(self._choose_role)

        self._error = WrappingHint()
        self._error.setObjectName("errorText")
        self._error.setVisible(False)
        # The reason behind the text on show, so a language switch can say
        # it again in the new language (`retranslate`).
        self._error_reason: str | None = None
        layout.addWidget(self._error)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton(texts.SETTINGS_ROOT_CANCEL)
        cancel.setObjectName("rootCancel")
        cancel.clicked.connect(self.reject)
        self._cancel = cancel
        buttons.addWidget(cancel)
        self._ok = QPushButton(texts.SETTINGS_ROOT_OK)
        self._ok.setObjectName("rootOk")
        self._ok.clicked.connect(self.accept)
        buttons.addWidget(self._ok)
        layout.addLayout(buttons)

        # An entry being edited shows the same as one just chosen: an
        # archive folder offers no export box to tick and then be refused.
        if root is not None:
            self._follow_protection()
        self._follow_read()
        if root is not None and not root.read:
            # An entry stored without "read" is stored without "checked at
            # every start" as well (`root()`), whatever was meant: the tick
            # sets itself with "read" as for a folder being added, and not
            # for a folder of the archive (D2; proposed for this case).
            self._rescan_kept = self._rescan_kept or not in_archive(root.path)
        self._update_warning()
        if root is not None:
            self._search_collections()

    # --- the fields ----------------------------------------------------

    def _choose(self) -> None:  # pragma: no cover - QFileDialog is modal
        chosen = QFileDialog.getExistingDirectory(
            self, texts.SETTINGS_ROOT_TITLE,
            self._path.text() or str(Path.home()),
            QFileDialog.Option.ShowDirsOnly,
        )
        if chosen:
            self.set_path(Path(chosen))

    def set_path(self, folder: Path) -> None:
        """Also the way a test sets it - QFileDialog waits for a click
        nobody is there to give."""
        self._path.setText(str(folder))
        self._path.setCursorPosition(0)
        if not self._label.text():
            # A first suggestion, not a decision: the folder's own name is
            # what the user already calls it, and it is theirs to change.
            self._label.setText(folder.name)
        self._follow_protection(new=self._editing is None)
        self._search_collections()

    def _follow_protection(self, new: bool = False) -> None:
        """A folder inside the archive cannot be an export target, and the
        box says so.

        Added 2026-08-13 with the fix that lets the archive entry be added
        back at all. Re-adding it through this dialog produced an entry
        with protected unticked, because the box defaults to off - the
        folder came back, but not as the thing it had been. Nothing could
        write to it either way, since `ALWAYS_PROTECTED` holds the write
        guard whatever the list says; what was wrong was the list
        disagreeing with the guard, and a checkbox the user could untick on
        a folder where unticking means nothing.

        Since β (Aufgabe 306) the box that follows is "export here", and
        the question is "inside a protected folder *other than itself*".
        `PROTECTED_ROOTS` now holds every read folder of the list, this one
        included - asking it plainly would refuse to make any read folder
        an export target, which is the one thing editing an entry has to be
        able to do.

        A folder of the archive that is being *added* also starts with
        `rescan` off: re-adding the archive through this dialog must not
        turn it into something read in full at the next start (Auftrag
        24.11). Off as a starting value, not forced - the box stays usable.
        Any other folder being added starts with it on (Aufgabe 429, D2) -
        also one chosen after a folder of the archive, which until then
        kept that folder's "off": the tick belongs to the folder.
        """
        folder = Path(self._path.text())
        inside = protected_elsewhere(folder)
        if inside:
            self._write.setChecked(False)
        if new:
            self._set_rescan(not in_archive(folder))
        self._write.setEnabled(not inside)

    def _follow_read(self) -> None:
        """"Checked at every start" is greyed out while "read" is off
        (Aufgabe 377, U1): a folder that is not read is never read again
        either, so the tick would claim something the program does not do
        (Bericht 376, B.3).

        Built like the export box inside a protected folder
        (`_follow_protection`): unticked as well as disabled, so `root()`
        stores it off. A greyed-out tick that stays ticked would
        still say "checked at every start" - and the program's own export
        targets are stored that way too, `read` and `rescan` both off
        (`MainWindow`, "`rescan` without `read` would be a claim").

        Unlike the export box, the tick comes back when "read" does
        (proposed for acceptance): there the folder has changed and the
        old tick belongs to another one; here it is the same folder, and
        "read" off and on again would otherwise lose the choice in silence.

        A tooltip only while greyed out, to say why (Aufgabe 378, K1, the
        Auftraggeber's decision of 2026-10-04): the usable box has none.
        """
        reading = self._read.isChecked()
        if reading != self._rescan.isEnabledTo(self):
            if reading:
                self._rescan.setEnabled(True)
                self._rescan.setChecked(self._rescan_kept)
            else:
                self._rescan_kept = self._rescan.isChecked()
                self._rescan.setEnabled(False)
                self._rescan.setChecked(False)
        self._rescan.setToolTip("" if reading else texts.SETTINGS_ROOT_RESCAN_OFF_TOOLTIP)

    def _set_rescan(self, value: bool) -> None:
        """Tick or untick "checked at every start" - or, while it is greyed
        out, what it comes back as."""
        if self._rescan.isEnabledTo(self):
            self._rescan.setChecked(value)
        else:
            self._rescan_kept = value

    def set_roles(self, *, read: bool | None = None, write: bool | None = None,
                  rescan: bool | None = None) -> None:
        for box, value in ((self._read, read), (self._write, write)):
            if value is not None:
                box.setChecked(value)
        if rescan is not None:
            self._set_rescan(rescan)

    def set_label(self, text: str) -> None:
        self._label.setText(text)

    def _update_warning(self) -> None:
        """What the ticks bring with them: the hint about exports, the
        sentence about "read" taken away, and - while nothing is chosen -
        the request to choose, with Apply greyed out (Aufgabe 429, D2)."""
        hint = role_hint(self._read.isChecked(), self._write.isChecked(),
                         self._rescan.isChecked())
        if hint is not None:
            self._warning.setText(hint)
        self._warning.setVisible(hint is not None)
        self._read_off_hint.setVisible(self._was_read and not self._read.isChecked())
        chosen = self._read.isChecked() or self._write.isChecked()
        self._choose_role.setVisible(not chosen)
        # Greyed out, not only refused: `accept` still refuses with
        # `no_role`, for whoever gets there without the button.
        self._ok.setEnabled(chosen)
        self._fit_height()

    # --- the collections in the folder ----------------------------------

    def _search_collections(self) -> None:
        """Look for the two collections in the folder now chosen (D3).

        The first stretch at once: a folder of ordinary size is done in
        it, and its answer stands there with the folder. What is left goes
        on from the timer, a stretch at a time, so the dialog stays usable
        however big the folder is - and says meanwhile that it is looking.
        A folder that is not there says nothing: Apply does.

        Looked for whether or not "read" is ticked, so the answer is there
        when it is; shown only then (`collections_text`).
        """
        self._search_timer.stop()
        folder = Path(self._path.text())
        if not self._path.text() or not folder.is_dir():
            self._search = None
            self._show_collections()
            return
        self._search = CollectionSearch(folder)
        if not self._search.step(SEARCH_FIRST_S):
            self._search_timer.start()
        self._show_collections()

    def _search_on(self) -> None:
        if self._search is None or self._search.done:
            return
        if self._search.step(SEARCH_STEP_S):
            self._show_collections()
        else:
            self._search_timer.start()

    def finish_search(self) -> None:
        """The search to its end, at once - for a test, which has no event
        loop to wait in, and for nobody else."""
        self._search_timer.stop()
        if self._search is not None and not self._search.done:
            while not self._search.step(1.0):
                pass
            self._show_collections()

    def collections_text(self) -> str:
        """The line under the folder as it stands now, "" for none - and
        none without "read", also while the folder is still being walked
        (Aufgabe 430, A1): a folder that is not read has no patches to
        categorise."""
        if self._search is None or not self._read.isChecked():
            return ""
        if not self._search.done:
            return texts.SETTINGS_ROOT_COLLECTIONS_SEARCHING
        found = self._search.found()
        if not found:
            return texts.SETTINGS_ROOT_COLLECTIONS_NONE
        parts = []
        for collection, places in found:
            name = COLLECTION_NAMES[collection]
            # The folder itself is the collection, and nowhere else is one:
            # there is no place in it to name. Beside another place - the
            # folder a renamed collection, and one more copy by its name
            # further down - it is ".", so every place is said.
            if places == ((),):
                parts.append(texts.SETTINGS_ROOT_COLLECTION_HERE.format(name=name))
                continue
            parts.append(texts.SETTINGS_ROOT_COLLECTION_AT.format(
                name=name,
                places=", ".join(
                    texts.SETTINGS_ROOT_COLLECTION_PLACE.format(place=os.sep.join(place) or ".")
                    for place in places),
            ))
        return texts.SETTINGS_ROOT_COLLECTIONS.format(found=", ".join(parts))

    def _show_collections(self) -> None:
        text = self.collections_text()
        if text:
            self._collections.setText(text)
        self._collections.setVisible(bool(text))
        self._fit_height()

    def done(self, result: int) -> None:
        # Applied or cancelled: nothing is looked for any more. The dialog
        # is only hidden then (`SettingsDialog._open_sub`), and its timer
        # would go on walking a folder nobody asks about.
        self._search_timer.stop()
        super().done(result)

    def _fit_height(self) -> None:
        """As high as the fields and messages need at the present width -
        taller when a message appears, shorter again when it goes
        (Aufgabe 375, O3).

        Growing alone would come by itself: the message's `WrappingHint`
        raises the layout's minimum, and Qt raises the window's with it.
        Shrinking does not - a window keeps a height it has outgrown - so
        the height is set here, both ways, from the minimum. Only on show:
        before that Qt sizes the window itself when it opens, and a size
        set here would also fix its width at Qt's default.
        """
        if not self.isVisible():
            return
        # Lays the labels out at their width now, so a message that has
        # just appeared has set its minimum before the minimum is read.
        self.layout().activate()
        self.resize(self.width(), self.minimumSizeHint().height())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # Qt sized the window from the labels' hints, taken before any of
        # them had its width - with the line about the collections on show
        # from the start (an entry being edited), that was a line too many
        # where the text needs fewer at the real width (measured, Aufgabe
        # 429: 17 px in English). The width is Qt's by now; the height as
        # after every change. Not when the window system shows it again -
        # back from minimised, it is as it was.
        if not event.spontaneous():
            self._fit_height()

    # --- the result ----------------------------------------------------

    def root(self) -> Root:
        """What the fields currently say, whether or not it is acceptable."""
        return Root(
            path=Path(self._path.text()),
            label=self._label.text().strip(),
            read=self._read.isChecked(),
            # Derived, not merely read off the box: a folder in the archive
            # is never an export target whether or not the tick says so.
            # The box is disabled in that case (see `_follow_protection`),
            # and this is what makes the stored entry agree with it rather
            # than with whatever state the box was left in.
            write=(self._write.isChecked()
                   and not protected_elsewhere(Path(self._path.text()))),
            # Read off the box, unlike `write`: greyed out it is unticked
            # as well, and nothing ticks it then (`_follow_read`,
            # `_set_rescan`) - so without "read" this is off (Aufgabe 377, U1).
            rescan=self._rescan.isChecked(),
            author_depth=self._editing.author_depth if self._editing else None,
        )

    def accept(self) -> None:
        """Refuse rather than close, and say why beside the fields."""
        candidate = self.root()
        try:
            existing = self._rest_of_list()
        except FolderConflict as refused:
            self._refuse(refused.reason)
            return
        if not self._path.text():
            self._refuse("not_a_folder")
            return
        # A folder that is written to must not lie in a protected one. The
        # guard would refuse it at export time anyway (protection.py), but
        # that is the worst moment to learn that a setting made somewhere
        # else is wrong - the reason the old export field grew this check
        # on 2026-08-11, kept here now that every entry can be a target.
        if self._write.isChecked() and protected_elsewhere(candidate.path):
            self._refuse(INSIDE_ARCHIVE)
            return
        try:
            check_root(candidate)
            # Before the name: a folder the list already has comes with
            # its own name suggested (`set_path`), and was refused as a
            # name taken - or, renamed, as lying inside another one
            # (Aufgabe 376, T1).
            check_not_listed(candidate.path, existing)
            if self._editing is None or self._editing.label != candidate.label:
                # The path goes along: a reserved name is refused for a
                # stranger and allowed for the folder it was reserved for,
                # which is what makes removing the archive entry undoable.
                # The archive root as the guard currently holds it, read
                # at call time like `in_archive` does - since Aufgabe 320
                # it comes from a setting, and a value bound at import
                # time would be the wrong one.
                archive_root = (protection.ALWAYS_PROTECTED[0]
                                if protection.ALWAYS_PROTECTED else None)
                check_new_label(candidate.label, existing,
                                candidate.path, archive_root)
            check_roots(existing + [candidate])
        except FolderConflict as refused:
            self._refuse(refused.reason)
            return
        self._error_reason = None
        self._error.setVisible(False)
        super().accept()

    def _rest_of_list(self) -> list[Root]:
        """The other entries, as the list holds them now (Aufgabe 375, O2).

        Without `roots` the ones handed in when the dialog opened. Raises
        `FolderConflict` when the entry being edited is no longer what was
        opened: removed, renamed, or changed in a second sub-dialog.
        Applying would then replace what is no longer there - the slot
        behind Apply raised `StopIteration` looking for it, and the change
        was lost in silence (Bericht 374, C.3 (b), (c)).
        """
        if self._roots is None:
            return list(self._existing)
        current = list(self._roots())
        if self._editing is None:
            return current
        mine = [r for r in current if r.label == self._editing.label]
        if mine != [self._editing]:
            folder = Path(self._editing.path)
            still = any(Path(r.path) == folder for r in current)
            raise FolderConflict(ENTRY_CHANGED if mine or still else ENTRY_GONE, folder)
        return [r for r in current if r.label != self._editing.label]

    def _refuse(self, reason: str) -> None:
        self._error_reason = reason
        message = texts.SETTINGS_ROOT_REFUSED.get(reason, reason)
        self._error.setText(message.format(max=MAX_ROOTS))
        self._error.setVisible(True)
        self._fit_height()

    def bring_to_front(self) -> None:
        """Shown, on top and active (Aufgabe 375, O1) - see `bring_to_front`."""
        bring_to_front(self)

    # --- the language ----------------------------------------------------

    def retranslate(self) -> None:
        """Every text again, from the active language (Aufgabe 374, Z2).

        Called by `SettingsDialog.retranslate` for each of its sub-dialogs:
        this one is not modal, so it can be open while the language is
        switched in the dialog behind it, and it stayed in the old one -
        title and every text (Bericht 373, C.5). Set on the widgets that
        are there, as there: the path, the name and the ticks live in them
        and stay. A refusal on show is said again in the new language.
        """
        self.setWindowTitle(texts.SETTINGS_ROOT_TITLE)
        self._path_label.setText(texts.SETTINGS_ROOT_PATH)
        self._choose_button.setText(texts.SETTINGS_CHOOSE)
        self._label_label.setText(texts.SETTINGS_ROOT_LABEL)
        self._read.setText(texts.SETTINGS_ROOT_READ)
        self._read_off_hint.setText(texts.SETTINGS_ROOT_READ_OFF_HINT)
        self._choose_role.setText(texts.SETTINGS_ROOT_CHOOSE_ROLE)
        self._show_collections()
        self._write.setText(texts.SETTINGS_ROOT_WRITE)
        self._rescan.setText(texts.SETTINGS_ROOT_RESCAN)
        # Tooltip and hint as the ticks have them.
        self._follow_read()
        self._update_warning()
        if self._error_reason is not None:
            self._refuse(self._error_reason)
        self._cancel.setText(texts.SETTINGS_ROOT_CANCEL)
        self._ok.setText(texts.SETTINGS_ROOT_OK)
        # The same message is more lines in one language than in the other.
        self._fit_height()


def bring_to_front(window: QWidget) -> None:
    """Shown, on top and active - out of the minimised state too (Aufgabe
    374, Z1). Only the minimised flag is taken off, so a window the user
    maximised stays maximised. For the settings dialog and, since Aufgabe
    375, its "Ordner" sub-dialog."""
    window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()
    window.raise_()
    window.activateWindow()


def in_archive(folder: Path) -> bool:
    """Whether `folder` is the archive or lies in it - `ALWAYS_PROTECTED`
    alone, not the list's own protected folders (see `_follow_protection`).

    Read at call time rather than imported by name, so the value the
    guard holds is the value asked here.
    """
    resolved = Path(folder).resolve()
    for root in protection.ALWAYS_PROTECTED:
        root = Path(root).resolve()
        if resolved == root or root in resolved.parents:
            return True
    return False


def protected_elsewhere(folder: Path) -> bool:
    """Whether `folder` lies in a protected folder that is not itself.

    The rule for "may this be an export target". Since β the installed
    `PROTECTED_ROOTS` holds every read folder of the list, so the folder
    being edited is usually in it - as itself, which is no reason to
    refuse. Inside the archive, or inside another protected folder, is.
    """
    root = protection.protected_root_for(folder)
    if root is None:
        return False
    return in_archive(folder) or root != Path(folder).resolve()
