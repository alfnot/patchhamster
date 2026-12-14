"""The windows of a backup (Aufgabe 575): "Sicherung erstellen…" and
"Sicherung zurückspielen…" in the menu "Datei", the questions and messages
on the way, the message at the start after a restore, and the one at a
start that finds an index of a newer program version.

**The work is `index/backup.py`'s** (Aufgabe 574); this module asks and
says. Every case the core tells apart - one exception or one result each,
E1 to E23 of Bericht 574, Teil E - has a wording of its own here
(`texts`, keys `BACKUP_*`).

**The wordings are the Auftraggeber's of 2026-10-29** (after the HALT of
Aufgabe 575): one statement, one or two sentences, nothing technical - no
versions, no counts, no computer names. That the ports of this computer
stay when a backup comes from another one (G-2, `backup.COMPUTER_KEYS`) is
behaviour and not said: whoever restores a backup knows where it comes
from.

**Every dialog goes through `ask`** - the window's `_exec_dialog`, or
`exec` itself at a start without a window (E23). A test answers it there,
and the guard of the suite catches a question nobody answers
(tests/conftest.py, Aufgabe 570). The file dialogs are QFileDialog
objects and not the static functions for the same reason.

**Enter never destroys** (Auftrag 225; `safe_answer.make_safe`): in the
question before a restore is scheduled and in the view of a scheduled one,
"Abbrechen" is the default and the escape button.

**Restoring takes a start** (decision C2 (b) of 2026-10-29): the question
says so, `restore` schedules and returns `PREPARED`, and the caller quits.
Nothing in use is changed before the next start (`backup.prepare_restore`).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QMessageBox,
    QPushButton,
    QWidget,
)

from g1patchhamster.index import backup, db
from g1patchhamster.protection import WriteIntoProtectedFolder
from g1patchhamster.ui import texts
from g1patchhamster.ui.safe_answer import make_safe

#: What `ask` is: show the dialog modally and return its result code.
Ask = Callable[[QDialog], int]

#: What `restore` returns: a backup is scheduled, and the caller quits
#: (C2 (b)); a scheduled one was taken back (E16).
PREPARED = "prepared"
UNMARKED = "unmarked"

ACCEPTED = QDialog.DialogCode.Accepted.value


# --- small pieces of wording ------------------------------------------------


def size_text(n: int) -> str:
    """29344890 -> "29,3 MB" (German) or "29.3 MB"; below a megabyte in
    whole kilobytes, rounded up - "0,0 MB" would read as nothing."""
    if n < 1_000_000:
        return texts.BACKUP_SIZE_KB.format(kb=texts.grouped(-(-n // 1000)))
    mb = f"{n / 1_000_000:.1f}".replace(".", texts.BACKUP_DECIMAL_SEPARATOR)
    return texts.BACKUP_SIZE.format(mb=mb)


def date_text(iso: str) -> str:
    """The time in a note, "29.10.2026, 13:05" or "2026-10-29, 13:05"."""
    return datetime.fromisoformat(iso).strftime(texts.BACKUP_DATE)


def folder_lines(folders: Sequence[str]) -> str:
    return "\n".join(texts.BACKUP_FOLDER_LINE.format(folder=folder) for folder in folders)


def _missing_part(key: str, missing: Sequence[str], total: int) -> str:
    """The read folders that do not exist here; `key` + "_ONE" where the
    backup has one read folder only (Aufgabe 576; GZ-1 of Bericht 575)."""
    wording = getattr(texts, key + "_ONE" if total == 1 else key)
    return wording.format(missing=len(missing), total=total, folders=folder_lines(missing))


def _system_said(error: BaseException) -> str:
    return texts.BACKUP_SYSTEM_SAID.format(detail=getattr(error, "detail", "") or error)


@contextmanager
def _waiting():
    """The wait cursor while the core works in the window's thread: about
    a second to create or check the real index (Bericht 574, D)."""
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        yield
    finally:
        QApplication.restoreOverrideCursor()


def message(parent: QWidget | None, icon: QMessageBox.Icon, title: str, text: str,
            info: str = "", *, name: str) -> QMessageBox:
    """A message with one answer, Qt's own Ok (translated with the rest of
    Qt's dialogs, tests/test_qt_language.py). `name` is its objectName -
    the case it words, for the tests and the pictures."""
    box = QMessageBox(icon, title, text, QMessageBox.StandardButton.Ok, parent)
    box.setObjectName(name)
    if info:
        box.setInformativeText(info)
    return box


# --- the file dialogs --------------------------------------------------------


def save_dialog(parent: QWidget | None, proposal: Path) -> QFileDialog:
    """Where to save: in the remembered folder, the name the core proposes
    (C1). Qt asks itself before an existing file is replaced."""
    dialog = QFileDialog(parent, texts.BACKUP_CREATE_TITLE, str(proposal.parent),
                         texts.BACKUP_FILTER)
    dialog.setObjectName("backupSave")
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    dialog.setFileMode(QFileDialog.FileMode.AnyFile)
    dialog.setDefaultSuffix("zip")
    dialog.selectFile(proposal.name)
    return dialog


def open_dialog(parent: QWidget | None, folder: Path) -> QFileDialog:
    dialog = QFileDialog(parent, texts.BACKUP_RESTORE_TITLE, str(folder), texts.BACKUP_FILTER)
    dialog.setObjectName("backupOpen")
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    return dialog


def _chosen(dialog: QFileDialog, ask: Ask) -> Path | None:
    if ask(dialog) != ACCEPTED:
        return None
    files = dialog.selectedFiles()
    return Path(files[0]) if files else None


# --- creating (E1 to E6) ----------------------------------------------------


def created_box(parent, path: Path, size: int, with_archive: bool) -> QMessageBox:
    """E1: where and how large; what it holds, the archive location only
    where there is one (Setzung)."""
    info = (texts.BACKUP_CREATED_INFO if with_archive else texts.BACKUP_CREATED_INFO_NO_ARCHIVE)
    return message(parent, QMessageBox.Icon.Information, texts.BACKUP_CREATED_TITLE,
                   texts.BACKUP_CREATED_TEXT.format(size=size_text(size)),
                   info.format(path=path), name="backupCreated")


def create_error_box(parent, error: BaseException) -> QMessageBox:
    """E2 to E6, and any other refusal of `backup.create` as E5."""
    warning, title = QMessageBox.Icon.Warning, texts.BACKUP_CREATE_TITLE
    if isinstance(error, backup.ReadingInProgress):
        return message(parent, QMessageBox.Icon.Information, title,
                       texts.BACKUP_READING_TIP, name="backupCreateReading")
    if isinstance(error, backup.IndexBusy):
        return message(parent, warning, title, texts.BACKUP_CREATE_BUSY,
                       texts.BACKUP_TRY_LATER, name="backupCreateBusy")
    if isinstance(error, backup.NotEnoughSpace):
        # `needed` is 0 where the space ran out only while writing.
        text = (texts.BACKUP_CREATE_SPACE.format(folder=error.folder,
                                                 needed=size_text(error.needed),
                                                 free=size_text(error.free))
                if error.needed else texts.BACKUP_CREATE_SPACE_RAN_OUT)
        return message(parent, warning, title, text, name="backupCreateSpace")
    if isinstance(error, WriteIntoProtectedFolder):
        return message(parent, warning, title, texts.BACKUP_CREATE_PROTECTED,
                       texts.BACKUP_CREATE_PROTECTED_INFO, name="backupCreateProtected")
    return message(parent, warning, title, texts.BACKUP_CREATE_FAILED, _system_said(error),
                   name="backupCreateFailed")


def create(parent, places: backup.Places, settings, *, reading: Callable[[], bool],
           ask: Ask) -> Path | None:
    """"Sicherung erstellen…": the save dialog, the backup, the message.
    Returns the backup, or None where none was made.

    `reading` is asked when the backup begins, not when the menu was
    opened: the run may have begun while the dialog was open (E2). The
    folder is remembered once the backup is there (C1)."""
    proposal = backup.suggested_name(settings.backup_folder(), texts.language())
    target = _chosen(save_dialog(parent, proposal), ask)
    if target is None:
        return None
    try:
        with _waiting():
            backup.create(places, target, reading=reading())
    except (backup.BackupError, WriteIntoProtectedFolder, OSError) as error:
        # OSError: what the core lets through before its own refusals - a
        # data folder it cannot create, say. Said as E5, not left to stderr.
        ask(create_error_box(parent, error))
        return None
    settings.set_backup_folder(target.parent)
    ask(created_box(parent, target, target.stat().st_size, places.archive_location.is_file()))
    return target


# --- checking and scheduling (E7 to E16) --------------------------------------


def restore_error_box(parent, error: BaseException, path: Path) -> QMessageBox:
    """E7 to E12, from `check` or `prepare_restore`; a backup without its
    note is said as damaged (E9 = E8); any other refusal as E11a."""
    warning, title, name = QMessageBox.Icon.Warning, texts.BACKUP_RESTORE_TITLE, path.name
    if isinstance(error, backup.ReadingInProgress):
        return message(parent, QMessageBox.Icon.Information, title,
                       texts.BACKUP_READING_TIP, name="backupRestoreReading")
    if isinstance(error, backup.NotABackup):
        return message(parent, warning, title, texts.BACKUP_NOT_A_BACKUP.format(name=name),
                       name="backupNotABackup")
    if isinstance(error, (backup.BackupDamaged, backup.NoteMissing)):
        return message(parent, warning, title, texts.BACKUP_DAMAGED.format(name=name),
                       name="backupDamaged")
    if isinstance(error, backup.BackupFromNewerVersion):
        return message(parent, warning, title, texts.BACKUP_NEWER.format(name=name),
                       texts.BACKUP_NEWER_INFO, name="backupNewer")
    if isinstance(error, backup.NotEnoughSpace):
        return message(parent, warning, title,
                       texts.BACKUP_RESTORE_SPACE.format(needed=size_text(error.needed),
                                                         free=size_text(error.free)),
                       name="backupRestoreSpace")
    return message(parent, warning, title, texts.BACKUP_RESTORE_FAILED, _system_said(error),
                   name="backupRestoreFailed")


def confirm_box(parent, checked: backup.Checked) -> tuple[QMessageBox, QPushButton]:
    """E13: what it replaces, that the current state is backed up and that
    PatchHamster quits (C2 (b)); the read folders that do not exist here,
    where there are such (C3 (a)). Cancel is the default (Auftrag 225)."""
    info = (texts.BACKUP_CONFIRM_INFO if checked.has_archive_location
            else texts.BACKUP_CONFIRM_INFO_NO_ARCHIVE)
    if checked.missing_read_folders:
        info += "\n\n" + _missing_part("BACKUP_CONFIRM_MISSING",
                                       checked.missing_read_folders, len(checked.read_folders))
    box = QMessageBox(QMessageBox.Icon.Question, texts.BACKUP_RESTORE_TITLE,
                      texts.BACKUP_CONFIRM_TEXT.format(date=date_text(checked.note.created)),
                      QMessageBox.StandardButton.NoButton, parent)
    box.setObjectName("backupConfirm")
    box.setInformativeText(info)
    yes = box.addButton(texts.BACKUP_CONFIRM_YES, QMessageBox.ButtonRole.AcceptRole)
    cancel = box.addButton(texts.BACKUP_CONFIRM_NO, QMessageBox.ButtonRole.RejectRole)
    box.setEscapeButton(cancel)
    make_safe(box, cancel)
    return box, yes


def prepared_box(parent) -> QMessageBox:
    """E15: scheduled for the next start, and PatchHamster quits once this
    is confirmed - its one button, Return and Esc alike (C2 (b))."""
    box = QMessageBox(QMessageBox.Icon.Information, texts.BACKUP_PREPARED_TITLE,
                      texts.BACKUP_PREPARED_TEXT, QMessageBox.StandardButton.NoButton, parent)
    box.setObjectName("backupPrepared")
    box.setInformativeText(texts.BACKUP_PREPARED_INFO)
    quit_button = box.addButton(texts.BACKUP_PREPARED_QUIT, QMessageBox.ButtonRole.AcceptRole)
    box.setEscapeButton(quit_button)
    # The one button is the safe one: what is scheduled is done already.
    make_safe(box, quit_button)
    return box


def pending_box(parent, note: backup.Note) -> tuple[QMessageBox, QPushButton, QPushButton]:
    """E16 (Setzung): a scheduled backup is shown first, with the ways to
    take it back or to choose another. Cancel is the default."""
    box = QMessageBox(QMessageBox.Icon.Question, texts.BACKUP_PREPARED_TITLE,
                      texts.BACKUP_PENDING_TEXT.format(date=date_text(note.created)),
                      QMessageBox.StandardButton.NoButton, parent)
    box.setObjectName("backupPending")
    unmark = box.addButton(texts.BACKUP_PENDING_UNMARK, QMessageBox.ButtonRole.DestructiveRole)
    other = box.addButton(texts.BACKUP_PENDING_OTHER, QMessageBox.ButtonRole.AcceptRole)
    cancel = box.addButton(texts.BACKUP_CONFIRM_NO, QMessageBox.ButtonRole.RejectRole)
    box.setEscapeButton(cancel)
    make_safe(box, cancel)
    return box, unmark, other


def restore(parent, places: backup.Places, settings, *, reading: Callable[[], bool],
            ask: Ask) -> str | None:
    """"Sicherung zurückspielen…". Returns `PREPARED` once a backup is
    scheduled and confirmed - the caller quits then (C2 (b)) -, `UNMARKED`
    when a scheduled one was taken back, None otherwise.

    The backup is checked before the question, for what it shows (E13),
    and once more when it is scheduled (Bericht 574, S12); `reading` is
    asked there, after the question, which waits for a person (E12)."""
    scheduled = backup.pending(places)
    if scheduled is not None:
        box, unmark, other = pending_box(parent, scheduled)
        ask(box)
        if box.clickedButton() is unmark:
            try:
                backup.cancel_pending(places)
            except backup.NothingPending:
                # Gone meanwhile: nothing is scheduled either way.
                pass
            return UNMARKED
        if box.clickedButton() is not other:
            return None
    path = _chosen(open_dialog(parent, settings.backup_folder()), ask)
    if path is None:
        return None
    try:
        with _waiting():
            checked = backup.check(path, places.data)
    except (backup.BackupError, OSError) as error:
        # OSError: a data folder that cannot be written, for the probe; said
        # as E11a, not left to stderr.
        ask(restore_error_box(parent, error, path))
        return None
    box, yes = confirm_box(parent, checked)
    ask(box)
    if box.clickedButton() is not yes:
        return None
    try:
        with _waiting():
            backup.prepare_restore(places, path, reading=reading())
    except (backup.BackupError, OSError) as error:
        ask(restore_error_box(parent, error, path))
        return None
    ask(prepared_box(parent))
    return PREPARED


# --- at the start (E17 to E23) ----------------------------------------------


def _dated(dated: str, undated: str, note: backup.Note | None) -> str:
    """"Sicherung vom {date} …", or "Die vorgemerkte Sicherung …" where the
    note could not be read."""
    return dated.format(date=date_text(note.created)) if note is not None else undated


def start_box(parent, result: backup.StartRestore, *, missing: Sequence[str], total: int,
              archive_missing: str | None, automatic_folder: Path) -> QMessageBox:
    """What the start did with a scheduled backup (E17 to E22).

    After a restore it names the read folders that do not exist here and
    an archive location that does not (C3 (a)); with read folders missing
    its one button opens the settings, and the caller opens them. E18 -
    the ports of this computer kept - is not said."""
    note = result.note
    warning, title = QMessageBox.Icon.Warning, texts.BACKUP_NOT_RESTORED_TITLE
    if result.restored:
        parts = [texts.BACKUP_RESTORED_BEFORE.format(folder=automatic_folder)]
        if missing:
            parts.append(_missing_part("BACKUP_RESTORED_MISSING", missing, total))
        if archive_missing:
            parts.append(texts.BACKUP_ARCHIVE_MISSING.format(folder=archive_missing))
        box = QMessageBox(QMessageBox.Icon.Information, texts.BACKUP_RESTORED_TITLE,
                          _dated(texts.BACKUP_RESTORED_TEXT, texts.BACKUP_RESTORED_TEXT_UNDATED,
                                 note),
                          QMessageBox.StandardButton.NoButton, parent)
        box.setObjectName("backupRestored")
        box.setInformativeText("\n\n".join(parts))
        if missing:
            only = box.addButton(texts.BACKUP_RESTORED_SETTINGS, QMessageBox.ButtonRole.AcceptRole)
            box.setEscapeButton(only)
            # The one button opens the settings and writes nothing.
            make_safe(box, only)
        else:
            box.setStandardButtons(QMessageBox.StandardButton.Ok)
        return box
    error = result.error
    if result.still_pending:
        if isinstance(error, backup.IndexBusy):
            why = texts.BACKUP_STILL_PENDING_BUSY
        elif isinstance(error, backup.NotEnoughSpace):
            why = texts.BACKUP_STILL_PENDING_SPACE.format(folder=error.folder)
        else:
            why = _system_said(error)
        return message(parent, warning, title,
                       _dated(texts.BACKUP_STILL_PENDING_TEXT,
                              texts.BACKUP_STILL_PENDING_TEXT_UNDATED, note),
                       f"{why} {texts.BACKUP_STILL_PENDING_AGAIN}", name="backupStillPending")
    if result.rolled_back:
        return message(parent, warning, title, texts.BACKUP_ROLLED_BACK_TEXT,
                       texts.BACKUP_AS_BEFORE, name="backupRolledBack")
    if isinstance(error, (backup.BackupDamaged, backup.BackupFromNewerVersion)):
        text = (texts.BACKUP_STAGED_NEWER if isinstance(error, backup.BackupFromNewerVersion)
                else texts.BACKUP_STAGED_DAMAGED)
        return message(parent, warning, title, text, texts.BACKUP_AS_BEFORE,
                       name="backupStagedBad")
    return message(parent, warning, title,
                   _dated(texts.BACKUP_EXCHANGE_FAILED_TEXT,
                          texts.BACKUP_EXCHANGE_FAILED_TEXT_UNDATED, note),
                   f"{texts.BACKUP_AS_BEFORE} {_system_said(error)}",
                   name="backupExchangeFailed")


def too_new_box(error: db.IndexTooNew) -> tuple[QMessageBox, QPushButton, QPushButton]:
    """E23 (Befund B-d of Bericht 574): the start found an index of a newer
    program version. No window behind it; "Beenden" is the default. The
    versions and the path go to stderr only (`cli/gui.TOO_NEW_LOG_LINE`)."""
    box = QMessageBox(QMessageBox.Icon.Warning, texts.WINDOW_TITLE, texts.START_INDEX_TOO_NEW,
                      QMessageBox.StandardButton.NoButton)
    box.setObjectName("startIndexTooNew")
    box.setInformativeText(texts.START_INDEX_TOO_NEW_INFO)
    restore_button = box.addButton(texts.MENU_BACKUP_RESTORE, QMessageBox.ButtonRole.ActionRole)
    quit_button = box.addButton(texts.MENU_QUIT, QMessageBox.ButtonRole.RejectRole)
    box.setEscapeButton(quit_button)
    make_safe(box, quit_button)
    return box, restore_button, quit_button


def too_new(error: db.IndexTooNew, places: backup.Places, settings, *, ask: Ask) -> str | None:
    """E23 at the start: say it, and offer the one way out this program
    has - scheduling a backup that fits it (decision F2 (a); restored at
    the next start, before the index is opened). Returns what `restore`
    returned, or None where the user just quit. Nothing is written
    otherwise."""
    box, restore_button, _quit = too_new_box(error)
    ask(box)
    if box.clickedButton() is not restore_button:
        return None
    return restore(None, places, settings, reading=lambda: False, ask=ask)
