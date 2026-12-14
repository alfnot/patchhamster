"""The settings window.

Deliberately small. Every setting is a question the program could not
answer by itself, and most of them it can - the theme is fixed, the preview
slot belongs in the header because it changes per search (Auftraggeber,
2026-08-09), and the archive path is a constant. What is left is where
exported files go, and where the Auftraggeber's own patches live.

Changes are written as they are made, not on closing: there is no "cancel"
here, so a dialog that only saved at the end would silently discard a
choice whenever it was closed with the window button.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from pathlib import Path
from typing import Protocol

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QMessageBox,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from g1patchhamster import buildinfo
from g1patchhamster.index.db import FolderCorrections
from g1patchhamster.index.roots import (
    MAX_ROOTS,
    FolderConflict,
    Root,
    check_own_folder,
    check_roots,
)
from g1patchhamster.protection import protected_root_for
from g1patchhamster.ui import texts, theme, wheel_guard
from g1patchhamster.ui.folder_list import RootEntry, RootListWidget
from g1patchhamster.ui.orphans import menu_path
from g1patchhamster.ui.rescan import read_folder_key
from g1patchhamster.ui.safe_answer import make_safe, quiet_return
from g1patchhamster.ui.root_dialog import RootDialog, bring_to_front, in_archive
from g1patchhamster.ui.settings import Settings
from g1patchhamster.ui.wrapping_hint import WrappingHint

#: How big the dialog opens. Not a minimum - it can be made
#: smaller, it just does not start that way.
DEFAULT_WIDTH = 680
DEFAULT_HEIGHT = 700


class OwnAssignments(Protocol):
    """What the question before a folder is removed asks about the
    categories and tags the user assigned in it, and how the tick in that
    question deletes them (Aufgabe 451). The window is this for its
    dialogs (`MainWindow.open_settings`): it knows the index, whether a
    read of the folders is writing it, and the undo history that a final
    deletion empties. A dialog built without one asks without numbers and
    offers no tick."""

    def deleting_blocked(self) -> bool:
        """A read of the folders runs: nothing can be deleted beside it."""

    def own_in_folder(self, root: Root) -> FolderCorrections | None:
        """What is assigned by the user in the folder; None: not known."""

    def delete_own_in_folder(self, root: Root) -> None:
        """Delete it for good - after the folder list is stored, before
        the read that follows begins."""


class SettingsDialog(QDialog):
    #: The chosen language code. Emitted rather than applied here: the
    #: switch rebuilds the main window, and a dialog rebuilding its own
    #: parent is the sort of thing that works until it does not.
    language_changed = Signal(str)

    #: "Duplikate ausblenden" was ticked or unticked (Aufgabe 494, V-1).
    #: Stored here as it is made, like every change of this dialog; the
    #: window only lets its list follow.
    hide_duplicates_changed = Signal(bool)

    #: "Tooltips anzeigen" was ticked or unticked (Aufgabe 757). Stored here
    #: as it is made; the window applies it (`ui/tooltip_switch.py`).
    tooltips_changed = Signal(bool)

    #: "2.10-Patches ausblenden" was ticked or unticked (Aufgabe 759). Stored
    #: here as it is made; the window only lets its list follow.
    hide_210_changed = Signal(bool)

    #: "Refresh now" was pressed. Emitted rather than done here for the
    #: same reason: the work runs in a worker thread and ends by replacing
    #: the main window's rows, which is not a dialog's business.
    refresh_requested = Signal()

    #: The folder list changed. The window follows it - the protection,
    #: since Aufgabe 414 the middle and the Merkmale box, and since Aufgabe
    #: 429 the rows: when the read folders of the list changed, it reads
    #: the new ones at once and takes out the rows of those no longer read
    #: (`MainWindow._read_what_changed`; from Aufgabe 414 to 428 no rows
    #: were read on it - that was "Refresh now" alone). The dialog does
    #: none of it, for the same reason as the two signals above.
    roots_changed = Signal()

    def __init__(self, settings: Settings, parent=None,
                 counts: dict[str, int] | None = None,
                 with_rows: Mapping[str, int] | None = None,
                 read: Collection[tuple[str, str]] = (),
                 own: OwnAssignments | None = None,
                 patches: Mapping[str, int] | None = None,
                 elsewhere: Mapping[str, int] | None = None):
        super().__init__(parent)
        self._settings = settings
        # The categories and tags the user assigned, for the question
        # before a folder is removed (`confirm_remove`). None: a dialog
        # without a window - the question then names no number and offers
        # no tick.
        self._own = own
        #: What the tick "also delete …" of the last question said -
        #: `confirm_remove` sets it, `remove_selected` reads it. On the
        #: dialog rather than in what `confirm_remove` returns, so that
        #: seam keeps its form: seven test files replace it by a function
        #: that answers yes or no (Bericht 449, Setzung S8).
        self.also_delete = False
        # How many patches each folder contributed, by label. Handed in
        # rather than counted here: the window already has the rows, and a
        # dialog that opened the index to count them would be slower and
        # would need a database connection it has no other use for.
        self._counts = dict(counts or {})
        # The same counted as patches - a group of byte-identical files is
        # one -, and how many of them have a duplicate in another read
        # folder, for the remove question while "Duplikate ausblenden" is on
        # (Aufgabe 500, Punkt 2 (a)). Empty: not known.
        self._patches = dict(patches or {})
        self._elsewhere = dict(elsewhere or {})
        # The rows each label has in the index, readable or not - handed in
        # by the window for the same reason (Aufgabe 415; the number since
        # Aufgabe 416, for a folder with unreadable files only). None: not
        # known, as for a dialog built without a window.
        self._with_rows = None if with_rows is None else dict(with_rows)
        # The read folders a run of the window has read, as
        # `read_folder_key` names them (Aufgabe 416): what tells "read, no
        # patches" from "not read yet". Empty: none known.
        self._read = frozenset(read)
        self.setWindowTitle(texts.SETTINGS_TITLE)
        self.setStyleSheet(theme.stylesheet())
        self.setMinimumWidth(460)
        # Opened larger than it strictly needs to be (Auftraggeber,
        # 2026-08-13). At its minimum the folder list clipped long paths
        # from the left and grew a scrollbar at five entries - both of
        # which hide the two things the list exists to show.
        #
        # Measured: the longest path in the Auftraggeber's own list needs
        # 382px, and 468px of dialog around it. DEFAULT_WIDTH is wider than
        # that on purpose - the next folder somebody adds is not obliged to
        # have a short name - and DEFAULT_HEIGHT shows eight rows of 42px
        # before anything scrolls.
        #
        # Both fit a 1366x768 screen with room to spare, which the main
        # window does not: Abschnitt 22 recorded its minimum at 1394px as
        # an open question, and this dialog deliberately does not add to it.
        #
        # **Higher where the folder list needs it** (Aufgabe 495, Punkt 6):
        # shown, it opens as much higher as the list lacks to show its
        # entries without a scroll bar (`_fit_list`) - in the font of the
        # Auftraggeber's desktop 7 px at five folders.
        self.resize(DEFAULT_WIDTH, DEFAULT_HEIGHT)
        self._fitted = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        # "Sprache" and "Liste" side by side (Aufgabe 494, V-2): one above
        # the other, "Liste" took the folder list the height of one and a
        # half entries, and the fifth folder of the Auftraggeber was out of
        # sight without scrolling (Bericht 493, B-5). Side by side the row
        # is as high as the higher of the two.
        top = QHBoxLayout()
        top.setSpacing(10)
        top.addWidget(self._build_language_group(), 1)
        top.addWidget(self._build_list_group(), 1)
        layout.addLayout(top)
        layout.addWidget(self._build_folders_group(), 1)

        close = QPushButton(texts.SETTINGS_CLOSE)
        close.clicked.connect(self.accept)
        self._close = close
        buttons = QHBoxLayout()
        # **In die vorhandene Knopfzeile, links gegenüber dem Knopf**
        # (Aufgabe 52). Der Dialog gilt ohnehin als überladen - das ist ein
        # eigener offener Punkt (Abschnitt 39) - und diese Zeile gibt es
        # schon, also kostet die Kennung **keine einzige Zeile Höhe**. Sie
        # sitzt damit an der unauffälligsten Stelle des Fensters, was ihr
        # entspricht: sie wird selten gebraucht, dann aber gezielt, und wer
        # sie sucht, sucht unten.
        self._build_info = self._build_label()
        buttons.addWidget(self._build_info)
        buttons.addStretch(1)
        buttons.addWidget(close)
        layout.addLayout(buttons)
        # Return opens nothing here (Aufgabe 496, decision 1 (c)): Qt made
        # "Hinzufügen…" the default, and a focused button took Return - on
        # "Entfernen" that asked the question before removing a folder.
        quiet_return(self)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            # After the layout has given the wrapped sentences their lines.
            QTimer.singleShot(0, self._fit_list)

    def _fit_list(self, tries: int = 3) -> None:
        """Open as much higher as the folder list lacks to show its entries
        - up to `folder_list.ROWS_IN_SIGHT` - without a scroll bar, within
        the screen (Aufgabe 495, Punkt 6). Once, when first shown: the
        dialog is not held there and can be made smaller, as before.

        Not through the list's least height: the layout of this dialog does
        not count the lines of its wrapped sentences fully into its own
        least height (the sizeHint finding of 2026-08-11, left open by the
        Auftraggeber), and a list asking for more was squeezed below it all
        the same - measured, Bericht 495. Here the list, whose stretch takes
        what the others leave, gets the pixels it lacks; the wrapped sentences
        take their new height an event later, so it measures again, at most
        `tries` times."""
        lacking = self._list.lacking() if self._list.isVisible() else 0
        if not lacking or tries <= 0:
            return
        height = self.height() + lacking
        screen = self.screen()
        if screen is not None:
            frame = self.frameGeometry().height() - self.height()
            height = min(height, max(self.height(), screen.availableGeometry().height() - frame))
        if height == self.height():
            return
        self.resize(self.width(), height)
        QTimer.singleShot(0, lambda: self._fit_list(tries - 1))

    def retranslate(self) -> None:
        """Every text of the dialog again, from the active language
        (Aufgabe 373, S2).

        Before this the dialog set its texts once, in the constructor, and a
        language chosen here reached the main window at once and this dialog
        only when it was opened again - except the folder list's rows, which
        are painted from the active language anyway. Set on the widgets
        that are there rather than by building the dialog anew: what is
        chosen in it - the selected folder, where the list is scrolled to,
        the language box itself - lives in those widgets and stays.

        Called by the window after the switch (`MainWindow.change_language`),
        not by the dialog after its `language_changed`: the switch is the
        window's, and so is the knowledge of which dialogs it has - a closed
        one included, whose "Ordner" sub-dialog can still be open.
        """
        self.setWindowTitle(texts.SETTINGS_TITLE)
        self._language_group.setTitle(texts.SETTINGS_LANGUAGE_GROUP)
        self._language_hint.setText(texts.SETTINGS_LANGUAGE_HINT)
        self._list_group.setTitle(texts.SETTINGS_LIST_GROUP)
        self._hide_duplicates.setText(texts.FILTER_HIDE_DUPLICATES)
        self._hide_duplicates_hint.setText(texts.SETTINGS_HIDE_DUPLICATES_HINT)
        self._show_tooltips.setText(texts.SETTINGS_SHOW_TOOLTIPS)
        self._hide_210.setText(texts.SETTINGS_HIDE_210)
        self._folders_group.setTitle(texts.SETTINGS_FOLDERS_GROUP)
        self._safety.setText(texts.SETTINGS_FOLDERS_SAFETY)
        self._empty.setText(texts.SETTINGS_FOLDERS_EMPTY)
        self._add.setText(texts.SETTINGS_FOLDERS_ADD)
        self._edit.setText(texts.SETTINGS_FOLDERS_EDIT)
        self._remove.setText(texts.SETTINGS_FOLDERS_REMOVE)
        self._refresh.setText(texts.SETTINGS_OWN_REFRESH)
        self._refresh.setToolTip(texts.SETTINGS_OWN_REFRESH_TOOLTIP)
        self._reference_note.setText(texts.SETTINGS_REFERENCE_TABLE_NOTE)
        # A refusal on show stays on show, in the new language; one already
        # gone is not brought back.
        if self._error_reason is not None:
            self._error.setText(_refusal(self._error_reason))
        self._build_info.setText(build_text())
        self._build_info.setToolTip(texts.SETTINGS_BUILD_TOOLTIP)
        self._close.setText(texts.SETTINGS_CLOSE)
        self._list.retranslate()
        # The box already shows the new language in the dialog the switch
        # was made in. Any other dialog still showed the old one - a second
        # one while the gear could open two (Aufgabe 373), now one closed
        # before, or one open during a switch that did not come through its
        # own box. Blocked, or setting it would ask for the switch a second
        # time.
        self._language_box.blockSignals(True)
        self._language_box.setCurrentIndex(texts.available().index(texts.language()))
        self._language_box.blockSignals(False)
        # The "Ordner" sub-dialogs are not modal, so one can be open during
        # the switch (Aufgabe 374, Z2). One at most since Aufgabe 375, O1;
        # the applied and cancelled ones are only hidden, and following
        # along costs them nothing.
        for sub in self.findChildren(
                RootDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            sub.retranslate()

    def bring_to_front(self) -> None:
        """Shown, on top and active - out of the minimised state too
        (Aufgabe 374, Z1). Only the minimised flag is taken off, so a
        dialog the user maximised stays maximised. Shared with the "Ordner"
        sub-dialog since Aufgabe 375, O1."""
        bring_to_front(self)

    def _build_label(self) -> QLabel:
        """Welcher Stand läuft - als Auskunft, nicht als Bedienelement.

        `mutedText` wie die übrigen Hinweise, damit sie nicht mit einer
        Beschriftung verwechselt wird. Markierbar, weil sie genau dann
        gebraucht wird, wenn sie in eine Fehlermeldung soll - ein eigener
        Kopierknopf wäre ein Bedienelement mehr in einem Dialog, der
        keines mehr verträgt.
        """
        label = QLabel(build_text())
        label.setObjectName("buildInfo")
        label.setToolTip(texts.SETTINGS_BUILD_TOOLTIP)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return label

    def _build_language_group(self) -> QGroupBox:
        """First in the dialog, because it changes everything below it.

        A drop-down rather than two radio buttons: it is the one control
        here that will grow if a third language ever arrives, and a list
        that grows is a list.
        """
        box = QGroupBox(texts.SETTINGS_LANGUAGE_GROUP)
        box.setObjectName("settingsGroup")
        self._language_group = box
        outer = QVBoxLayout(box)
        outer.setContentsMargins(10, 8, 10, 10)
        outer.setSpacing(6)

        hint = QLabel(texts.SETTINGS_LANGUAGE_HINT)
        hint.setObjectName("mutedText")
        hint.setWordWrap(True)
        self._language_hint = hint
        outer.addWidget(hint)

        row = QHBoxLayout()
        row.setSpacing(6)
        # The wheel only with the focus or the list open (Aufgabe 495, Punkt 9).
        self._language_box = wheel_guard.guard(QComboBox())
        self._language_box.setObjectName("languageChoice")
        for code in texts.available():
            # Each language named in itself: "Deutsch" is what a German
            # speaker looks for in a list, whatever language the dialog
            # around it happens to be in.
            self._language_box.addItem(texts.LANGUAGE_NAMES[code], userData=code)
        self._language_box.setCurrentIndex(texts.available().index(texts.language()))
        self._language_box.currentIndexChanged.connect(self._on_language_chosen)
        row.addWidget(self._language_box)
        row.addStretch(1)
        outer.addLayout(row)
        # "Tooltips anzeigen" (Aufgabe 757): whether tooltips are shown - all
        # of them, Qt's own too (decisions of 2026-11-28 on the HALT, F-1 (a)
        # and F-4 (a)). **Below the language, without a frame or a sentence
        # of its own** (answer of 2026-11-28 to the red tests, (b)): a frame
        # "Hilfe" across the width cost the dialog 85 px, and five folders
        # no longer stood in 680 x 700 (Bericht 757). Here it costs no height:
        # the row "Sprache | Liste" is as high as "Liste" anyway.
        self._show_tooltips = QCheckBox(texts.SETTINGS_SHOW_TOOLTIPS)
        self._show_tooltips.setObjectName("showTooltips")
        self._show_tooltips.setChecked(self._settings.show_tooltips())
        self._show_tooltips.toggled.connect(self._on_show_tooltips)
        outer.addWidget(self._show_tooltips)
        return box

    def _on_language_chosen(self, index: int) -> None:
        self.language_changed.emit(self._language_box.itemData(index))

    def _build_list_group(self) -> QGroupBox:
        """"Liste": whether the list shows a patch with byte-identical
        copies once - "Duplikate ausblenden", in the filter panel up to
        Aufgabe 493 (decision of 2026-10-18 on Bericht 493, F1 = V2;
        Aufgabe 494, V-1). The tick box first, the sentence below it says
        what it changes, as "Sprache" beside it does - there the sentence
        comes first, because it is about the drop-down's effect."""
        box = QGroupBox(texts.SETTINGS_LIST_GROUP)
        box.setObjectName("settingsGroup")
        self._list_group = box
        outer = QVBoxLayout(box)
        outer.setContentsMargins(10, 8, 10, 10)
        outer.setSpacing(6)
        self._hide_duplicates = QCheckBox(texts.FILTER_HIDE_DUPLICATES)
        self._hide_duplicates.setObjectName("hideDuplicates")
        self._hide_duplicates.setChecked(self._settings.hide_duplicates())
        self._hide_duplicates.toggled.connect(self._on_hide_duplicates)
        outer.addWidget(self._hide_duplicates)
        hint = QLabel(texts.SETTINGS_HIDE_DUPLICATES_HINT)
        hint.setObjectName("mutedText")
        hint.setWordWrap(True)
        self._hide_duplicates_hint = hint
        outer.addWidget(hint)
        # "2.10-Patches ausblenden" (Aufgabe 759, F-1 (a)): below the sentence
        # on duplicates, **without a sentence of its own** - with one the
        # dialog grew 31 px and a test of its size went red; so it costs no
        # height: the row "Sprache | Liste" is as high as "Sprache" anyway
        # (measured, halt-meldung 759, section 3).
        self._hide_210 = QCheckBox(texts.SETTINGS_HIDE_210)
        self._hide_210.setObjectName("hide210")
        self._hide_210.setChecked(self._settings.hide_210())
        self._hide_210.toggled.connect(self._on_hide_210)
        outer.addWidget(self._hide_210)
        outer.addStretch(1)
        return box

    def _on_hide_duplicates(self, on: bool) -> None:
        self._settings.set_hide_duplicates(on)
        self.hide_duplicates_changed.emit(on)

    def _on_hide_210(self, on: bool) -> None:
        self._settings.set_hide_210(on)
        self.hide_210_changed.emit(on)

    def _on_show_tooltips(self, on: bool) -> None:
        self._settings.set_show_tooltips(on)
        self.tooltips_changed.emit(on)

    def _build_folders_group(self) -> QGroupBox:
        """The list that replaced the two fixed fields.

        One group instead of "Export" and "Eigene Patches": those were two
        groups because there were exactly two folders, and the split stopped
        describing anything the moment there could be five.
        """
        box = QGroupBox(texts.SETTINGS_FOLDERS_GROUP)
        box.setObjectName("settingsGroup")
        self._folders_group = box
        outer = QVBoxLayout(box)
        outer.setContentsMargins(10, 8, 10, 10)
        outer.setSpacing(6)

        # One paragraph since Aufgabe 334, where two stood: what the list
        # is for and what is written into it are one thought, and the
        # decided wording (A2, 2026-09-25) says both in five sentences.
        # Deliberately no "never overwrites": that holds only once every
        # write goes through the single write path - until then `copy_plan`
        # can still overwrite in a race (Bericht 305, C.4).
        # `WrappingHint` rather than `QLabel`: five sentences are more
        # lines than the two paragraphs were, and the plain label got four
        # lines of room for five.
        safety = WrappingHint(texts.SETTINGS_FOLDERS_SAFETY)
        safety.setObjectName("mutedText")
        self._safety = safety
        outer.addWidget(safety)

        self._list = RootListWidget()
        self._list.currentRowChanged.connect(lambda _row: self._sync_buttons())
        self._list.itemDoubleClicked.connect(lambda _item: self.edit_selected())
        outer.addWidget(self._list, 1)

        # Where the list would be if it had nothing in it. Not an error:
        # somebody who has just installed this owns no archive and has done
        # nothing wrong (Auftrag 24, Schritt 7).
        self._empty = QLabel(texts.SETTINGS_FOLDERS_EMPTY)
        self._empty.setObjectName("mutedText")
        self._empty.setWordWrap(True)
        outer.addWidget(self._empty)

        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        self._add = QPushButton(texts.SETTINGS_FOLDERS_ADD)
        self._add.setObjectName("addFolder")
        # lambda, not the bound method: `clicked` passes the button's
        # `checked` flag as the first argument, which arrived here as the
        # folder and died in Path(False). The button was silent about it.
        self._add.clicked.connect(lambda: self.add_folder())
        buttons.addWidget(self._add)
        self._edit = QPushButton(texts.SETTINGS_FOLDERS_EDIT)
        self._edit.setObjectName("editFolder")
        self._edit.clicked.connect(lambda: self.edit_selected())
        buttons.addWidget(self._edit)
        self._remove = QPushButton(texts.SETTINGS_FOLDERS_REMOVE)
        self._remove.setObjectName("removeFolder")
        self._remove.clicked.connect(lambda: self.remove_selected())
        buttons.addWidget(self._remove)
        buttons.addStretch(1)
        outer.addLayout(buttons)

        # Set apart from the three above, and deliberately so. Those change
        # a setting; this one starts actual work - reading the folders and
        # reclassifying (Auftrag 19.1). The distinction used to be carried
        # by putting it on its own row, left-aligned where the group's
        # content begins rather than in the button column on the right, and
        # that reasoning survives the list unchanged.
        outer.addSpacing(6)
        refresh_row = QHBoxLayout()
        refresh_row.setSpacing(6)
        self._refresh = QPushButton(texts.SETTINGS_OWN_REFRESH)
        self._refresh.setObjectName("refreshFolders")
        self._refresh.setToolTip(texts.SETTINGS_OWN_REFRESH_TOOLTIP)
        self._refresh.clicked.connect(self.refresh_requested.emit)
        refresh_row.addWidget(self._refresh)
        refresh_row.addStretch(1)
        outer.addLayout(refresh_row)

        # The reference table, and whose sorting it carries (Auftrag 208.3,
        # Frage 11, Teile 1 and 2: the source, without thanks; Aufgabe 401).
        # Here because it answers a question this list raises - why a patch
        # in none of the folders above has a category that came from a
        # collection - and below it, muted like the paragraph at the top,
        # because it explains and asks for nothing. `WrappingHint` for the
        # reason given there.
        reference_note = WrappingHint(texts.SETTINGS_REFERENCE_TABLE_NOTE)
        reference_note.setObjectName("mutedText")
        self._reference_note = reference_note
        outer.addWidget(reference_note)

        self._error = QLabel()
        self._error.setObjectName("errorText")
        self._error.setWordWrap(True)
        self._error.setVisible(False)
        # The reason behind the text on show, so a language switch can say
        # it again in the new language (`retranslate`).
        self._error_reason: str | None = None
        outer.addWidget(self._error)

        self._show_roots()
        return box

    # --- the folder list ------------------------------------------------

    def _show_roots(self) -> None:
        roots = self._settings.roots()
        rows = self._with_rows or {}
        self._list.show_entries([
            RootEntry(root=root, count=self._counts.get(root.label),
                      rows=rows.get(root.label),
                      was_read=read_folder_key(root) in self._read)
            for root in roots
        ])
        self._list.setVisible(bool(roots))
        self._empty.setVisible(not roots)
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        chosen = self._list.selected_entry() is not None
        self._edit.setEnabled(chosen)
        self._remove.setEnabled(chosen)
        # Nothing to add to once the list is full. Said by the disabled
        # button plus the hint above it, which names the limit before
        # anybody reaches it.
        self._add.setEnabled(len(self._settings.roots()) < MAX_ROOTS)
        # Nothing to re-read when nothing is read. The archive is indexed
        # by the command-line tool, so this stays about the folders the
        # window itself can refresh - `rescan`, not `protected`, since β
        # made every read folder protected (Aufgabe 306). And about a read
        # folder without a single row in the index, `rescan` or not: the
        # run reads it (`unread` in ui/rescan.py), and the invitation in the
        # window's middle says this button does (Aufgabe 415; Bericht 414,
        # G.1 Frage 3, "a"). Not known without the window's rows: then
        # `rescan` alone, as before.
        with_rows = self._with_rows
        self._refresh.setEnabled(any(
            root.read and (root.rescan
                           or (with_rows is not None and root.label not in with_rows))
            for root in self._settings.roots()
        ))

    def set_folder_state(self, counts: Mapping[str, int], with_rows: Mapping[str, int],
                         read: Collection[tuple[str, str]],
                         patches: Mapping[str, int] | None = None,
                         elsewhere: Mapping[str, int] | None = None) -> None:
        """A run of the window ended: what the index holds now and which
        folders are read. The button follows (Aufgabe 415), and since
        Aufgabe 416 the list too, at once and in an open dialog - until then
        its counts stayed those of the opening (Bericht 415, B53 and G.1
        Frage 1, "a"). The selected entry and the scroll position stay."""
        self._counts = dict(counts)
        self._patches = dict(patches or {})
        self._elsewhere = dict(elsewhere or {})
        self._with_rows = dict(with_rows)
        self._read = frozenset(read)
        self._show_roots_kept()

    def add_folder(self, folder: Path | None = None) -> RootDialog:
        """Open the sub-dialog, and return it so a test can fill it in.

        **show(), not exec().** Modal would wait for a click nobody is
        there to give in a headless run - the trap QMenu.exec and the
        missing-index QMessageBox both fell into before. Returning it is
        for the tests; SHOWING it is for the user, and the first version of
        this method did only the former. Both buttons then did nothing at
        all: no dialog, no message, nothing.

        **One at a time** (Aufgabe 375, O1), like the settings dialog since
        Aufgabe 374: a sub-dialog still open is brought to the front and returned
        instead, with what is typed in it - `folder` is then not set, for
        the same reason. Each click used to open one of its own, and two of
        them could each take the same folder or edit the same entry
        (Bericht 374, C.3).
        """
        open_one = self._open_sub()
        if open_one is not None:
            open_one.bring_to_front()
            return open_one
        dialog = RootDialog(list(self._settings.roots()), parent=self,
                            roots=self._settings.roots)
        if folder is not None:
            dialog.set_path(Path(folder))
        dialog.accepted.connect(lambda: self._store(list(self._settings.roots())
                                                    + [dialog.root()]))
        dialog.show()
        return dialog

    def edit_selected(self) -> RootDialog | None:
        """Open the sub-dialog for the selected entry - or bring the one
        still open to the front, whatever it was opened for (`add_folder`).
        """
        entry = self._list.selected_entry()
        if entry is None:
            return None
        open_one = self._open_sub()
        if open_one is not None:
            open_one.bring_to_front()
            return open_one
        others = [r for r in self._settings.roots() if r.label != entry.root.label]
        # `roots`: what Apply checks against is the list at that moment,
        # not this one - the entry may be gone or changed by then, and the
        # sub-dialog then says so instead of closing (Aufgabe 375, O2).
        # `replace` below relies on that check to find the entry.
        dialog = RootDialog(others, root=entry.root, parent=self,
                            roots=self._settings.roots)

        def replace() -> None:
            kept = list(self._settings.roots())
            position = next(i for i, r in enumerate(kept) if r.label == entry.root.label)
            kept[position] = dialog.root()
            self._store(kept)

        dialog.accepted.connect(replace)
        dialog.show()
        return dialog

    def _open_sub(self) -> RootDialog | None:
        """The "Ordner" sub-dialog on show, if there is one (Aufgabe 375, O1).

        Looked for under every settings dialog of the same window, not only
        under this one: closing a settings dialog only hides it, and its
        sub-dialog stays open and still applies (Bericht 374, C.3 (d)). The
        next one the window opens would otherwise open a second beside it.
        "Open" is `isVisible()`, as for the settings dialog: an applied or
        cancelled sub-dialog is only hidden, and stays a child.
        """
        for dialog in self._dialogs_of_window():
            for sub in dialog.findChildren(
                    RootDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
                if sub.isVisible():
                    return sub
        return None

    def _dialogs_of_window(self) -> list[SettingsDialog]:
        """Every settings dialog of the same window, this one and the
        closed ones included - or this one alone, without a window."""
        owner = self.parentWidget()
        return ([self] if owner is None else owner.findChildren(
            SettingsDialog, options=Qt.FindChildOption.FindDirectChildrenOnly))

    def _show_roots_kept(self) -> None:
        """The list anew from the settings, with the selected entry and the
        scroll position kept while that entry is still there (Aufgabe 376,
        T2) - for a change this dialog did not make.

        The entry is found again by its name; one that is gone, or renamed,
        leaves the row as `show_entries` keeps it.
        """
        chosen = self._list.selected_entry()
        scrolled = self._list.verticalScrollBar().value()
        self._show_roots()
        if chosen is not None:
            for row, entry in enumerate(self._list.entries()):
                if entry.root.label == chosen.root.label:
                    self._list.setCurrentRow(row)
                    break
        self._list.verticalScrollBar().setValue(scrolled)

    def confirm_remove(self, entry: RootEntry) -> bool:
        """Ask before removing. Overridden in tests, which cannot click.

        **Modal, and that is the point.** This dialog family avoids modal
        boxes because they hang a headless run - but a confirmation that
        does not stop and wait is not a confirmation. So the modality stays
        and the seam moves: tests replace this method instead of clicking
        through a box nobody is there to answer.

        Every entry gets the same sentence, with the number of patches at
        stake (since Aufgabe 500; up to then only the archive entry had the
        number, and a longer sentence). The archive is the case this was
        built for: its entry was removed with one click and no question on
        2026-08-12, and with both other buttons broken there was no way back
        through the interface at all.

        **Both questions say what the user assigned in the folder, and
        offer to delete it along with the entry** (Aufgabe 451; decisions
        of 2026-10-13/14 on Bericht 449, Teil E, Fragen 5 to 9) - see
        `remove_question`. What the tick said is left in `also_delete`;
        the answer stays yes or no.
        """
        box, remove, tick = self.remove_question(entry)
        box.exec()
        agreed = box.clickedButton() is remove
        self.also_delete = agreed and tick is not None and tick.isChecked()
        return agreed

    def remove_question(
            self, entry: RootEntry) -> tuple[QMessageBox, QPushButton, QCheckBox | None]:
        """(the question as a modal box, its button that says yes, its tick
        - None where it offers none). Not run here.

        **One wording for every read folder, the original archive too**
        (decision of 2026-10-20 on the Sichtprüfung of 499, Punkt 3): the
        second paragraph says how many patches PatchHamster no longer lists
        - with "Duplikate ausblenden" on the groups that lie in this folder
        only, and how many stay listed through a duplicate elsewhere (the
        answer of the Auftraggeber in the session); off the files, and the
        word "Dateien" then (Punkt 2 (a), the rule of Aufgabe 495;
        `listed_sentence`). Only the symbol still tells the archive apart.

        The third paragraph is `own_paragraph`: how many different
        categories, tags and authors the user assigned in the folder, how
        many byte-identical copies in other folders carry the same - and
        that the tick below deletes all of it for good, the copies
        included (Frage 6 (b)). **The tick is there only where something
        is assigned and can be deleted**: not in a folder without any, not
        while a read of the folders runs, not without a window.

        **The tick starts empty, and Return is Cancel also once it is
        set** (Bericht 449, Setzung S7): the keyboard is then at the tick,
        and Return still goes to the default button. Whoever wants the
        entry gone has to click "Entfernen". **Return on the tick itself is
        Cancel too** (Aufgabe 498, K-1): on the real screen it ticked the
        box and left the question open, where a Tab had put the focus;
        `make_safe` takes Return there - which is why the tick is set
        before it is called. Space and a click tick it."""
        # The archive itself, not "protected": under β every read folder
        # is protected, and this sentence is about the original archive
        # (Aufgabe 306, F2).
        archive = in_archive(entry.root.path)
        blocked = self._own is not None and self._own.deleting_blocked()
        # Not asked while a read runs: the index is being written, and
        # opening it would wait for that.
        own = None if self._own is None or blocked else self._own.own_in_folder(entry.root)
        paragraph = own_paragraph(own, blocked=blocked)
        label = entry.root.label
        if self._settings.hide_duplicates():
            listed = listed_sentence(self._patches.get(label), files=False,
                                     elsewhere=self._elsewhere.get(label, 0))
        else:
            listed = listed_sentence(entry.count, files=True)
        text = texts.REMOVE_CONFIRM_TEXT.format(label=label, listed=listed, own=paragraph)

        box = QMessageBox(self)
        box.setObjectName("removeFolderQuestion")
        box.setWindowTitle(texts.REMOVE_CONFIRM_TITLE)
        box.setText(text)
        box.setIcon(QMessageBox.Icon.Warning if archive
                    else QMessageBox.Icon.Question)
        tick = None
        if own is not None and own.entries:
            # An author is never said to be on a copy (Aufgabe 465, B5 of
            # Bericht 464): it holds for its file alone. Removed categories
            # are named in the tick with authors (Aufgabe 597, E4 of
            # 2026-10-31); the one without them is the tick of before 597
            # with removed categories too (Aufgabe 598, F-5 of 2026-10-31).
            tick = QCheckBox(texts.REMOVE_CONFIRM_ALSO_COPIES_AUTHORS if own.copies and own.authors
                             else texts.REMOVE_CONFIRM_ALSO_COPIES if own.copies
                             else texts.REMOVE_CONFIRM_ALSO)
            tick.setObjectName("removeAlsoOwn")
            box.setCheckBox(tick)
        remove = box.addButton(texts.REMOVE_CONFIRM_YES,
                               QMessageBox.ButtonRole.DestructiveRole)
        cancel = box.addButton(texts.REMOVE_CONFIRM_NO,
                               QMessageBox.ButtonRole.RejectRole)
        # Cancel is what Return and Escape do: the destructive answer should
        # never be the one a stray keypress gives - also where the keyboard
        # or a press of the mouse put the focus elsewhere, the tick included
        # (`make_safe`, Aufgaben 496 and 498).
        make_safe(box, cancel)
        return box, remove, tick

    def remove_selected(self) -> bool:
        """Take the selected folder out of the list, after asking.

        The folder itself is never touched - this removes a line from a
        settings file. Its rows leave the index in the run the window
        starts on `roots_changed` (since Aufgabe 429; until then at the
        next start), as those of a folder whose "read" was taken away.

        Returns whether the list actually changed. It used to return True
        the moment the confirmation was answered, discarding what `_store`
        said - and `_store` can refuse, because it validates the *whole*
        remaining list: take one folder out while another has meanwhile
        vanished from disk, and the removal is rejected with "Diesen Ordner
        gibt es nicht" beside the list. The caller was then told the
        opposite of what the user saw. Noticed 2026-08-13 while a badly
        built test fixture triggered exactly that path.
        """
        entry = self._list.selected_entry()
        if entry is None:
            return False
        self.also_delete = False
        if not self.confirm_remove(entry):
            return False
        # The tick of the question (Aufgabe 451): what the user assigned in
        # the folder goes with the entry - once the list is stored, and
        # before the window starts its read (`_store`).
        also, self.also_delete = self.also_delete, False
        own = self._own
        return self._store(
            [r for r in self._settings.roots() if r.label != entry.root.label],
            then=(lambda: own.delete_own_in_folder(entry.root))
            if also and own is not None else None)

    def _store(self, roots: list[Root], then: Callable[[], None] | None = None) -> bool:
        """Check the list, store it, show it and tell the window.

        `then` runs **after the list is stored and before `roots_changed`**
        - where the tick of the remove question deletes (Bericht 449,
        Setzung S6): a list that is refused deletes nothing, and the read
        the window starts on the signal finds the deletion done. That read
        opens the index, and an entry deleted while the folder's files
        still carried its rows would be adopted again at that very open
        had the rows not gone with it (`delete_corrections_in_folder`)."""
        try:
            check_roots(roots)
        except FolderConflict as refused:
            self._error_reason = refused.reason
            self._error.setText(_refusal(refused.reason))
            self._error.setVisible(True)
            return False
        self._settings.set_roots(roots)
        self._error_reason = None
        self._error.setVisible(False)
        self._show_roots()
        # The others of the window show the list anew too (Aufgabe 376,
        # T2). This dialog may be a closed one whose "Ordner" sub-dialog
        # applied while the next was open, and that one showed the list as
        # it was until it was opened again (Bericht 375, D.5, N1).
        for other in self._dialogs_of_window():
            if other is not self:
                other._show_roots_kept()
        try:
            if then is not None:
                then()
        finally:
            # Whatever became of `then`: the list is stored, and the
            # window has to follow it.
            self.roots_changed.emit()
        return True


def listed_sentence(count: int | None, *, files: bool, elsewhere: int = 0) -> str:
    """The sentence of the remove question that says what PatchHamster no
    longer lists (Aufgabe 500, Punkt 2 (a)).

    * `files`, "Duplikate ausblenden" off: the `count` files of the folder,
      the rule of Aufgabe 495 - every file is a row of its own, and every
      one goes.
    * on: `count` patches, the groups of the folder's rows, of which
      `elsewhere` have a duplicate in another read folder. Those stay
      listed, so the sentence names the patches that lie in this folder
      only and says how many stay (the answer of the Auftraggeber in the
      session of 2026-10-20: at "011_patches" 33’037 patches, 29’425 of
      them with a duplicate elsewhere). Without such a duplicate the
      sentence of Punkt 3, word for word; where every one has one, that
      they all stay.

    Without a number where it is not known (a dialog without a window, a
    folder not read) or 0."""
    if not count:
        return texts.REMOVE_CONFIRM_LISTED_UNCOUNTED
    if files:
        return (texts.REMOVE_CONFIRM_LISTED_FILES_ONE if count == 1
                else texts.REMOVE_CONFIRM_LISTED_FILES.format(n=texts.grouped(count)))
    if not elsewhere:
        return (texts.REMOVE_CONFIRM_LISTED_ONE if count == 1
                else texts.REMOVE_CONFIRM_LISTED.format(n=texts.grouped(count)))
    here = count - elsewhere
    if not here:
        return (texts.REMOVE_CONFIRM_LISTED_ALL_KEPT_ONE if count == 1
                else texts.REMOVE_CONFIRM_LISTED_ALL_KEPT.format(n=texts.grouped(count)))
    kept = (texts.REMOVE_CONFIRM_KEPT_ELSEWHERE_ONE if elsewhere == 1
            else texts.REMOVE_CONFIRM_KEPT_ELSEWHERE.format(kept=texts.grouped(elsewhere)))
    return (texts.REMOVE_CONFIRM_LISTED_ONLY_HERE_ONE.format(kept=kept) if here == 1
            else texts.REMOVE_CONFIRM_LISTED_ONLY_HERE.format(n=texts.grouped(here), kept=kept))


def own_paragraph(own: FolderCorrections | None, *, blocked: bool = False) -> str:
    """What the remove question says about what the user assigned in the
    folder (`SettingsDialog.remove_question`), in the active language, with
    the empty line before it - '' where nothing is assigned (Aufgabe 452,
    A.4):

    * something is assigned: **different** categories, tags and authors
      counted apart - two tags on twenty files are "2 Tags" (since Aufgabe
      500, Punkt 2 (b); up to then the assignments were counted, "20
      Tags") -, that it is not deleted and where it can be deleted later -
      the tick below says that it can be deleted with the entry. **The
      authors are counted with the others**, "2 Tags und 1 Autor" (Aufgabe
      599; decision F-2 of 2026-10-31 on Bericht 598): from Aufgabe 465
      (B5 of Bericht 464) to 598 they stood after them, "dazu 1 Autor nur
      hier";
    * **no duplicates** (Aufgabe 598; decision F-2 of 2026-10-31 on
      Bericht 597): up to 597 the sentence said how many byte-identical
      copies elsewhere carry the same, "…, auch an 3 Duplikaten" - counted
      over every entry of the folder, the removed categories' too (BF-1 of
      597). Now the sentence reads the same with and without duplicates;
      the tick still tells them apart;
    * rejections of automatic categories (Aufgabe 596; decision of
      2026-10-31 on Bericht 595, F-5), counted as categories: alone, a
      sentence of their own; beside what was assigned, **one sentence**
      with it, "Hier gibt es …" (Aufgabe 599, F-4; `_mixed`), with two or
      three kinds by hand in brackets since Aufgabe 604 (E2), "Hier gibt es
      selbst Zugeordnetes (1 Kategorie und 2 Tags) und 3 entfernte
      Kategorien." In 598 "Hier sind 2 Kategorien selbst zugeordnet und 3
      entfernt." The tick deletes them along;
    * nothing is assigned: nothing - no sentence and no tick (A.4 (a));
    * `blocked`, a read of the folders runs: that it is not deleted, and
      that deleting it along goes once the read is done;
    * not known (`own` None): that it is not deleted.
    """
    if blocked:
        return "\n\n" + texts.REMOVE_CONFIRM_OWN_BUSY
    if own is None:
        return "\n\n" + texts.REMOVE_CONFIRM_OWN_KEPT
    if not own.entries:
        return ""
    categories, tags, authors = own.distinct_categories, own.distinct_tags, own.distinct_authors
    rejected = own.distinct_rejected
    where = menu_path()
    if rejected and not categories + tags + authors:
        key = ("REMOVE_CONFIRM_OWN_REJECTED_ONE" if rejected == 1
               else "REMOVE_CONFIRM_OWN_REJECTED")
        return "\n\n" + getattr(texts, key).format(what=texts.counted(rejected, 0), where=where)
    if rejected:
        return "\n\n" + texts.REMOVE_CONFIRM_OWN_ALSO_REJECTED.format(
            what=_mixed(categories, tags, authors, rejected), where=where)
    if categories + tags + authors == 1:
        key = ("REMOVE_CONFIRM_OWN_ONE_TAG" if tags
               else "REMOVE_CONFIRM_OWN_ONE_AUTHOR" if authors
               else "REMOVE_CONFIRM_OWN_ONE_CATEGORY")
    else:
        key = "REMOVE_CONFIRM_OWN"
    return "\n\n" + getattr(texts, key).format(
        what=texts.counted(categories, tags, authors), where=where)


def _mixed(categories: int, tags: int, authors: int, rejected: int, *,
           nominative: bool = False) -> str:
    """What was assigned and the removed categories of a folder together,
    in words - for the sentence "Hier gibt es …" of `own_paragraph` (Aufgabe
    599; decision F-4 of 2026-10-31 on Bericht 598) and, `nominative`, for
    the notice after the tick (`deleted_notice`; Aufgabe 604, decision E5 of
    2026-11-01 on Bericht 599, BF-2):

    * **two or three kinds by hand: in brackets**, "selbst Zugeordnetes (1
      Kategorie und 2 Tags) und 3 entfernte Kategorien" (Aufgabe 604,
      decision E2 on Bericht 599, F-2 (b)). From 599 to 603 every part with
      its words, "1 selbst zugeordnete Kategorie, 2 selbst zugeordnete Tags
      und 3 entfernte Kategorien";
    * categories alone by hand: the word once, in the number of the last
      part (E4) - "1 selbst zugeordnete und 3 entfernte Kategorien", "2
      selbst zugeordnete und 1 entfernte Kategorie";
    * tags or authors alone by hand: their part and the removed ones, "2
      selbst zugeordnete Tags und 1 entfernte Kategorie". After "gibt es" a
      single one is "1 selbst zugeordneten Tag", in the notice
      (`nominative`) "1 selbst zugeordneter Tag"."""
    removed = texts.counted(0, 0, 0, rejected)
    if sum(1 for count in (categories, tags, authors) if count) > 1:
        return texts.REMOVE_CONFIRM_MIXED_OWN.format(
            own=texts.counted(categories, tags, authors), removed=removed)
    if categories:
        return texts.REMOVE_CONFIRM_MIXED_SHARED.format(own=texts.grouped(categories),
                                                        removed=removed)
    if tags:
        one = "REMOVE_ALSO_DELETED_TAG_ONE" if nominative else "REMOVE_CONFIRM_MIXED_TAG_ONE"
        part = (getattr(texts, one) if tags == 1
                else texts.REMOVE_CONFIRM_MIXED_TAGS.format(count=texts.grouped(tags)))
    else:
        one = "REMOVE_ALSO_DELETED_AUTHOR_ONE" if nominative else "REMOVE_CONFIRM_MIXED_AUTHOR_ONE"
        part = (getattr(texts, one) if authors == 1
                else texts.REMOVE_CONFIRM_MIXED_AUTHORS.format(count=texts.grouped(authors)))
    return texts.joined([part, removed])


def deleted_notice(label: str, gone: FolderCorrections) -> str:
    """The notice after the tick deleted what was assigned in the folder
    `label` (`MainWindow.delete_own_in_folder`), in the active language.

    **Counted as the question before counted it** (`own_paragraph`):
    different categories, tags, authors and removed categories - a tag on
    two files is "1 Tag" (Aufgabe 604; decision E1 of 2026-11-01 on Bericht
    599, F-1 and BF-1). From Aufgabe 452 to 603 the entries, "2 Tags".
    **Beside removed categories what was assigned is named** as in the
    question (`_mixed`; E5, BF-2 of 599), "1 selbst zugeordnete und 2
    entfernte Kategorien"; up to 603 "1 Kategorie und 2 entfernte
    Kategorien". Without duplicates and without "nur hier" since Aufgabe
    599 (F-3 of Bericht 598)."""
    categories, tags, authors = gone.distinct_categories, gone.distinct_tags, gone.distinct_authors
    rejected = gone.distinct_rejected
    what = (_mixed(categories, tags, authors, rejected, nominative=True)
            if rejected and categories + tags + authors
            else texts.counted(categories, tags, authors, rejected))
    return texts.REMOVE_ALSO_DELETED.format(label=label, what=what)


def _refusal(reason: str) -> str:
    """The sentence for a refused folder list, in the active language."""
    return texts.SETTINGS_ROOT_REFUSED.get(reason, reason).format(max=MAX_ROOTS)


def build_text() -> str:
    """Which build is running, in the active language (`_build_label`).
    The window "Über PatchHamster" says it in the same words (ui/about.py;
    Aufgabe 450)."""
    info = buildinfo.current()
    if info.commit and info.date and info.modified:
        return texts.SETTINGS_BUILD_MODIFIED.format(commit=info.commit, date=info.date)
    if info.commit and info.date:
        return texts.SETTINGS_BUILD.format(commit=info.commit, date=info.date)
    if info.commit:
        # Hash da, Änderungsstand nicht feststellbar. Ausdrücklich
        # gesagt statt als „unverändert" durchgewinkt.
        return texts.SETTINGS_BUILD_UNSURE.format(commit=info.commit)
    if info.version:
        return texts.SETTINGS_BUILD_INSTALLED.format(version=info.version)
    return texts.SETTINGS_BUILD_UNKNOWN
