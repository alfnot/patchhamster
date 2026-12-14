"""Create a backup, check one, and restore it at the next start (Aufgabe 574).

**What a backup is** (E1, Auftrag 235.6; decisions of the Auftraggeber of
2026-10-29 on Bericht 573). ONE zip file, packed with DEFLATE level 6
(C12), with four members under fixed names (Setzung S1):

    begleitzettel.json              first, so a reader finds it unpacked
    g1patchhamster_index.sqlite     the whole index, a consistent copy
    g1patchhamster.conf             the settings, as an INI on every platform
    archivort.ini                   the archive location, when there is one

The note says when, by which program and index version and on which
computer the backup was made, and what it holds (Setzung S5). A backup
without it is refused (C11); so is one from a newer index version (C4).

**The copy of the index is `VACUUM INTO`** (S2): consistent beside another
writer, without free pages, 0.1-0.2 s for the 191 MB index (Bericht 573,
A2). It reads the index on a connection of its own, read-only and through
`livedata.guard_db` - not through `open_db`, which wants the write lock
on every open (B-6). A writer that holds the lock longer than
`BUSY_TIMEOUT_S` ends it with `IndexBusy` instead of a wait without end
(B-4).

**Writing never leaves something that looks like a backup.** The space is
checked first, the zip is written to `<name>.teil` and renamed only when it
is complete, and every scratch file - the copy of the index and its
`-journal` too (B-5) - is cleared on every way out.

**Restoring takes a start** (C2 (b)). `prepare_restore` checks the backup,
unpacks it into the data folder and marks it as pending; nothing in use is
touched. `restore_pending_at_start` runs in `cli/gui.py` before the index is
opened: it backs up the current state into `Sicherungen/` (C8, the last
three are kept), then exchanges the index, the settings and the archive
location. Each old file is copied aside before its new one is put in place,
and a journal records each step - an exchange that fails, or a start that
is killed in the middle of one, is rolled back, at once or on the next
start, and the old state is left as it was.

**What is not changed** (C3 (a)): paths. A backup from another computer
brings its read folders and its archive location as they were;
`check` reports which of them do not exist here. Only the ports are not
taken over from another computer (C9 (b), G-2: `COMPUTER_KEYS`).

Every write goes through `protection.guard_write`, and the real index and
settings through the guards in `livedata` as well. Nothing here talks to
the user: every case a person is told about has an exception or a result of
its own, and the sentences are the window's (Aufgabe 575).

Qt-free at import, like the rest of `index/`. The settings are the one part
that needs QSettings - an INI on Linux, a plist on macOS, the registry on
Windows -, and the functions that touch them import QtCore when called.
"""

from __future__ import annotations

import configparser
import errno
import itertools
import json
import os
import shutil
import socket
import sqlite3
import sys
import zipfile
import zlib
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.index.db import INDEX_VERSION, KIND_REJECTED, read_index_version
from g1patchhamster.index.location import INDEX_FILENAME, data_dir
from g1patchhamster.protection import guard_write

#: What the note calls itself; a zip whose note says anything else is not
#: one of ours.
KIND = "PatchHamster-Sicherung"

#: The version of the format of the zip itself - which members, which
#: fields in the note. Independent of `INDEX_VERSION`.
FORMAT = 1

NOTE_MEMBER = "begleitzettel.json"
INDEX_MEMBER = INDEX_FILENAME
SETTINGS_MEMBER = "g1patchhamster.conf"
ARCHIVE_MEMBER = archivort.FILENAME

#: The order of the members in the zip, note first (S1).
MEMBERS = (NOTE_MEMBER, INDEX_MEMBER, SETTINGS_MEMBER, ARCHIVE_MEMBER)

#: DEFLATE 6: 29.3 MB in 1.1 s from the real index; level 9 is larger and
#: slower, LZMA 18 MB in 28 s (Bericht 573, A2; C12).
COMPRESSLEVEL = 6

#: How long a copy waits for a writer that holds the lock - the 5 s that
#: `sqlite3.connect` waits by default anyway, now with an exception of its
#: own at the end (B-4).
BUSY_TIMEOUT_S = 5.0

#: The default file name, by the language of the interface (C1). The time
#: is added only when the name is taken.
NAME_STEM = {"de": "PatchHamster-Sicherung", "en": "PatchHamster-Backup"}
DEFAULT_NAME_LANGUAGE = "en"

#: Under the data folder: the automatic backups taken before a restore
#: (C8), and how many of them are kept.
AUTOMATIC_FOLDER = "Sicherungen"
KEEP_AUTOMATIC = 3

#: Under the data folder: a restore that waits for the next start.
PENDING_FOLDER = "Zurueckspielen"
#: Written last into PENDING_FOLDER; without it the folder is a leftover.
PENDING_MARKER = "vorgemerkt.json"
#: Written into PENDING_FOLDER while the exchange runs. Found on a start,
#: it means the last exchange did not finish, and it is rolled back.
EXCHANGE_JOURNAL = "tausch.json"
#: Where the exchange keeps the old files until it is done.
OLD_FOLDER = "alt"

#: The settings key that is not taken over from another computer (C9 (b)).
#: The same string as `ui.settings.KEY_MIDI_PORT`, which this Qt-free
#: module cannot import at module level.
MIDI_PORT_KEY = "midi/port"
#: The NME port, not taken over from another computer either (decision of
#: 2026-10-29 on Bericht 574, G-2 (a)), and the way of a preview that goes
#: with the two ports (decision F1 (a) of 2026-10-29): the strings of
#: `ui.settings.KEY_NME_PORT` and `KEY_PREVIEW_ROUTE`.
NME_PORT_KEY = "preview/nme_fixed_port"
PREVIEW_ROUTE_KEY = "preview/route"
#: Every key of this computer that a backup from another one leaves as it
#: is: the choice of the port dialog, whole.
COMPUTER_KEYS = (MIDI_PORT_KEY, NME_PORT_KEY, PREVIEW_ROUTE_KEY)

#: What a start leaves on stderr after a pending restore, one fixed English
#: line like `cli/gui.LOCKED_LOG_LINE`; the dialog is Aufgabe 575's.
RESTORED_LOG_LINE = "g1patchhamster: restored the backup of {created}; the state before it is in {automatic}"
NOT_RESTORED_LOG_LINE = "g1patchhamster: the pending backup was not restored ({reason}); nothing was changed"

#: The member size up to which an extracted file is written in one piece.
_CHUNK = 1 << 20

#: What reading a damaged member raises: a checksum that does not match
#: (BadZipFile), compressed data that does not decompress (zlib.error), a
#: member that ends early (EOFError).
_DAMAGED = (zipfile.BadZipFile, zlib.error, EOFError)


# --- what can go wrong, one class per case ------------------------------


class BackupError(Exception):
    """Every refusal of this module. `detail` is for a log or a report,
    not for the user - the window words each case itself (Aufgabe 575)."""

    def __init__(self, detail: str = ""):
        super().__init__(detail or type(self).__name__)
        self.detail = detail


class ReadingInProgress(BackupError):
    """The read folders are being read; neither creating nor restoring a
    backup is allowed then (Bericht 573, B5) - a copy would hold a state
    half-way through the run."""


class IndexBusy(BackupError):
    """Another connection held the index for longer than `BUSY_TIMEOUT_S`
    (Bericht 573, A2, F2b)."""


class NotEnoughSpace(BackupError):
    """Too little free space in `folder`; `needed` and `free` in bytes.
    Nothing incomplete was left behind (A6, F5)."""

    def __init__(self, folder: Path, needed: int, free: int, detail: str = ""):
        super().__init__(detail or f"{folder}: {needed} bytes needed, {free} free")
        self.folder = folder
        self.needed = needed
        self.free = free


class WriteFailed(BackupError):
    """Writing failed for a reason other than space (a folder that is not
    writable, an I/O error). Nothing incomplete was left behind."""


class NotABackup(BackupError):
    """Not a zip at all, or a zip that is none of ours (A6, F1a, F1b)."""


class BackupDamaged(BackupError):
    """Cut short, a checksum that no longer matches, a member missing, or
    an index that is no database (A6, F2a, F2b, F2c)."""


class NoteMissing(BackupError):
    """A zip with the index and the settings but no note (A6, F3; C11):
    without it there is no telling when and by which version it was made."""


class BackupFromNewerVersion(BackupError):
    """Made by a newer program, or holding a newer index (A6, F4; C4)."""

    def __init__(self, found_index: int, found_format: int, program: str):
        super().__init__(
            f"index version {found_index} (this program: {INDEX_VERSION}), "
            f"format {found_format} (this program: {FORMAT}), made by {program!r}")
        self.found_index = found_index
        self.found_format = found_format
        self.program = program


class NothingPending(BackupError):
    """There is no restore waiting for the next start."""


# --- the note -------------------------------------------------------------


@dataclass(frozen=True)
class Note:
    """The backup note (Setzung S5). The JSON keys are German, as the
    prototype of Bericht 573 wrote them; `_NOTE_KEYS` maps them."""

    created: str
    program: str
    index_version: int
    computer: str
    #: As the header counts them (C7): groups of byte-identical readable
    #: files.
    patches: int
    #: Rows in `files`, every copy and every unreadable file - the second
    #: count S5 asked for as "verschiedene", which under C7 would have been
    #: the same number as `patches`.
    files: int
    #: The entries of `manual_corrections` the user assigned - categories,
    #: tags and authors by hand; the rejections are counted apart since
    #: Aufgabe 596 (`rejected`).
    own_assignments: int
    own_categories: int
    read_folders: tuple[str, ...]
    format: int = FORMAT
    #: True for the backups `restore_pending_at_start` takes itself; only
    #: those are ever deleted (`KEEP_AUTOMATIC`).
    automatic: bool = False
    #: The automatic categories rejected by hand (Aufgabe 596; decision of
    #: 2026-10-31 on Bericht 595, F-10): the key "verworfene". A note of
    #: before has none and reads 0 - `from_json` passes keys it does not
    #: know by, so `FORMAT` stays 1.
    rejected: int = 0

    def created_at(self) -> datetime:
        return datetime.fromisoformat(self.created)

    def to_json(self) -> bytes:
        values = asdict(self)
        body = {"art": KIND}
        body.update({key: values[name] for name, key in _NOTE_KEYS.items()})
        body["leseordner"] = list(self.read_folders)
        return json.dumps(body, ensure_ascii=False, indent=1).encode("utf-8")

    @classmethod
    def from_json(cls, raw: bytes) -> Note:
        """Raises `NotABackup` for a note of another kind and
        `BackupDamaged` for one that cannot be read."""
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise BackupDamaged(f"note: {error}") from error
        if not isinstance(body, dict) or body.get("art") != KIND:
            raise NotABackup(f"note of kind {body.get('art') if isinstance(body, dict) else body!r}")
        try:
            values = {name: body[key] for name, key in _NOTE_KEYS.items() if key in body}
            values["read_folders"] = tuple(str(p) for p in body.get("leseordner", ()))
            for name in ("index_version", "format", "patches", "files",
                         "own_assignments", "own_categories", "rejected"):
                if name in values:
                    values[name] = int(values[name])
            values["automatic"] = bool(values.get("automatic", False))
            note = cls(**values)
            note.created_at()
        except (KeyError, TypeError, ValueError) as error:
            raise BackupDamaged(f"note: {error}") from error
        return note


_NOTE_KEYS = {
    "created": "erstellt",
    "program": "programm",
    "index_version": "index_fassung",
    "computer": "rechner",
    "patches": "patches",
    "files": "dateien",
    "own_assignments": "eigene_zuordnungen",
    "own_categories": "eigene_kategorien",
    "format": "format",
    "automatic": "automatisch",
    "rejected": "verworfene",
}


def program_version() -> str:
    """`0.1.0 (28c7509)`: the package version and, in a working copy, the
    commit that was running at the start (`buildinfo.current`)."""
    from g1patchhamster import buildinfo

    info = buildinfo.current()
    version = buildinfo._installed_version() or "?"
    return f"{version} ({info.commit})" if info.commit else version


def computer_name() -> str:
    return socket.gethostname()


def _count(index: Path) -> dict:
    """The numbers of the note, read off the copy (not the live index)."""
    conn = sqlite3.connect(f"file:{index}?mode=ro", uri=True)
    try:
        def one(sql: str) -> int:
            try:
                return conn.execute(sql).fetchone()[0]
            except sqlite3.OperationalError:
                # A table this index does not have yet (an index from
                # before Etappe H has no user_categories): none.
                return 0

        return {
            "patches": one("SELECT COUNT(DISTINCT raw_hash) FROM files WHERE ok = 1"),
            "files": one("SELECT COUNT(*) FROM files"),
            "own_assignments": one(
                f"SELECT COUNT(*) FROM manual_corrections WHERE kind != '{KIND_REJECTED}'"),
            "own_categories": one("SELECT COUNT(*) FROM user_categories"),
            "rejected": one(
                f"SELECT COUNT(*) FROM manual_corrections WHERE kind = '{KIND_REJECTED}'"),
        }
    finally:
        conn.close()


# --- where things are -----------------------------------------------------


@dataclass
class Places:
    """The three things a backup holds and the folder it works in.

    `settings` is a QSettings. `settings_by_key` says how it is carried:
    False where it is an INI file (Linux, and every IniFormat store), True
    where it is a plist or the registry (macOS, Windows), which are
    written key for key (C9 (b)). Tests set it to try the second way on
    Linux.
    """

    index: Path
    settings: object
    archive_location: Path
    data: Path
    settings_by_key: bool = field(default=False)

    @property
    def automatic_folder(self) -> Path:
        return self.data / AUTOMATIC_FOLDER

    @property
    def pending_folder(self) -> Path:
        return self.data / PENDING_FOLDER


def default_places(index: Path) -> Places:
    """The user's own: the index in use, the Qt settings of the program,
    `archivort.ini`, the platform's data folder."""
    from PySide6.QtCore import QSettings

    from g1patchhamster.ui.settings import APPLICATION, ORGANISATION

    store = QSettings(ORGANISATION, APPLICATION)
    return Places(index=Path(index), settings=store,
                  archive_location=archivort.location_file(), data=data_dir(),
                  settings_by_key=not _is_a_file(store))


def _is_a_file(store) -> bool:
    from PySide6.QtCore import QSettings

    if store.format() == QSettings.Format.IniFormat:
        return True
    return not (sys.platform == "darwin" or sys.platform.startswith("win"))


def suggested_name(folder: Path | str, language: str, now: datetime | None = None) -> Path:
    """`PatchHamster-Sicherung-2026-10-29.zip` in `folder`, or
    `PatchHamster-Backup-…` for the English interface (C1). When that is
    taken, the time `-HHMM` is added; when that is taken too, `-2`, `-3`
    and so on (Setzung)."""
    now = now or datetime.now()
    stem = f"{NAME_STEM.get(language, NAME_STEM[DEFAULT_NAME_LANGUAGE])}-{now:%Y-%m-%d}"
    folder = Path(folder)
    candidate = folder / f"{stem}.zip"
    if not candidate.exists():
        return candidate
    stem = f"{stem}-{now:%H%M}"
    candidate = folder / f"{stem}.zip"
    number = 2
    while candidate.exists():
        candidate = folder / f"{stem}-{number}.zip"
        number += 1
    return candidate


# --- the settings, as an INI ------------------------------------------------
#
# **QSettings keeps what it read of a file, per process, and does not always
# notice that the file was replaced** - measured in Aufgabe 574: a file
# exchanged behind its back by one of the same size, within the same
# millisecond, still read the old value, from the old instance and from a
# new one, with and without `sync()`. Two rules follow, and the functions
# below keep them:
#
# * an INI of a backup - a scratch copy, a probe, the staged settings - is
#   only ever opened under a name no QSettings in this process has seen
#   before (`_fresh_copy`);
# * the settings in use are never replaced as a file. They are written
#   through their own QSettings - `clear()`, every key, `sync()` -, which
#   keeps its view right and, for a file, writes it in one atomic step
#   (QSaveFile) like every other change of a setting.


#: Numbers the fresh copies of this process.
_fresh = itertools.count(1)


def _fresh_copy(ini: Path) -> Path:
    """A copy of `ini` beside it, under a name used once."""
    copy = guard_write(ini.with_name(f".{ini.name}.{os.getpid()}-{next(_fresh)}.ini"))
    shutil.copyfile(ini, copy)
    return copy


def _ini_keys(ini: Path) -> dict:
    """Every key and value of an INI file, read through a fresh copy."""
    from PySide6.QtCore import QSettings

    copy = _fresh_copy(ini)
    try:
        store = QSettings(str(copy), QSettings.Format.IniFormat)
        keys = {key: store.value(key) for key in store.allKeys()}
        del store
        return keys
    finally:
        _clear(copy)


def settings_as_ini(places: Places, into: Path) -> Path:
    """Write the settings as an INI file to `into` (a scratch path).

    A file store is synced and copied as it is; a plist or the registry is
    carried key for key into an IniFormat store (C9 (b)) - only its own
    keys, read with the fallbacks of the store off (Aufgabe 673)."""
    from PySide6.QtCore import QSettings

    store = places.settings
    store.sync()
    target = guard_write(into)
    _clear(target)
    if not places.settings_by_key:
        source = Path(store.fileName())
        if source.is_file():
            shutil.copyfile(source, target)
        else:
            target.write_bytes(b"")
        return target
    fresh = guard_write(target.with_name(f".{target.name}.{os.getpid()}-{next(_fresh)}.ini"))
    # **Fallbacks off for this read only** (Aufgabe 673, decision of
    # 2026-11-13 on Bericht 672, F-2 (a)). With them `allKeys()` on the Mac
    # also lists the global keys of the account and of the computer - 52 in
    # a fresh account, Bericht 672, C.3 - and every one went into the
    # backup. Back on afterwards: the program's own store keeps them, which
    # `migrate_legacy_settings` needs - without them it would copy those
    # global keys into the own domain on a start (Bericht 673).
    fallbacks = store.fallbacksEnabled()
    store.setFallbacksEnabled(False)
    try:
        ini = QSettings(str(fresh), QSettings.Format.IniFormat)
        for key in store.allKeys():
            ini.setValue(key, store.value(key))
        ini.sync()
        status = ini.status()
        del ini
        if status != QSettings.Status.NoError:
            raise WriteFailed(f"settings as INI: status {status}")
        if fresh.is_file():
            os.replace(fresh, target)
        else:
            target.write_bytes(b"")
    finally:
        store.setFallbacksEnabled(fallbacks)
        _clear(fresh)
    return target


def _read_folders_of(ini: Path) -> tuple[tuple[str, bool], ...]:
    """(path, read) of every entry of the folder list in an INI."""
    from PySide6.QtCore import QSettings

    from g1patchhamster.ui.settings import _read_roots

    copy = _fresh_copy(ini)
    try:
        store = QSettings(str(copy), QSettings.Format.IniFormat)
        folders = tuple((str(root.path), root.read) for root in _read_roots(store))
        del store
        return folders
    finally:
        _clear(copy)


def _put_settings(places: Places, ini: Path | None, override: dict | None = None) -> None:
    """Make the settings in use those of `ini`, key for key, through their
    own QSettings (see above). A key `ini` does not have is gone after;
    `ini` None leaves none. `override` keeps keys at the given value, an
    empty one leaves the key out.

    Only PatchHamster's own keys are taken (`ui.settings.is_own_key`,
    Aufgabe 673, decision of 2026-11-13 on Bericht 672, F-3 (a)); the rest
    is dropped without a word - the global keys of macOS that a backup made
    on the Mac before 673 carries (Bericht 672, C.5)."""
    from PySide6.QtCore import QSettings

    from g1patchhamster.ui.settings import is_own_key

    keys = _ini_keys(ini) if ini is not None else {}
    keys = {key: value for key, value in keys.items() if is_own_key(key)}
    for key, value in (override or {}).items():
        if value in (None, ""):
            keys.pop(key, None)
        else:
            keys[key] = value
    store = places.settings
    livedata.guard_settings_write(store.fileName())
    if not places.settings_by_key:
        guard_write(store.fileName())
    store.clear()
    for key, value in keys.items():
        store.setValue(key, value)
    store.sync()
    if store.status() != QSettings.Status.NoError:
        raise WriteFailed(f"settings: status {store.status()}")


# --- small helpers ----------------------------------------------------------


def _free(folder: Path) -> int:
    probe = folder
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return shutil.disk_usage(probe).free


def _need(folder: Path, needed: int) -> None:
    free = _free(folder)
    if free < needed:
        raise NotEnoughSpace(folder, needed, free)


def _clear(*paths: Path) -> None:
    """Remove scratch files and their SQLite companions, quietly."""
    for path in paths:
        for leftover in (path, path.with_name(path.name + "-journal")):
            if leftover.is_dir():
                shutil.rmtree(guard_write(leftover), ignore_errors=True)
            elif leftover.exists() or leftover.is_symlink():
                guard_write(leftover).unlink(missing_ok=True)


def _is_space(error: BaseException) -> bool:
    if isinstance(error, OSError):
        return error.errno in (errno.ENOSPC, errno.EFBIG, errno.EDQUOT)
    if isinstance(error, sqlite3.OperationalError):
        return "disk is full" in str(error)
    return False


def _fsync(path: Path) -> None:
    # On Windows os.fsync calls the MS _commit(), and FlushFileBuffers needs
    # a handle opened for writing: with "rb" it failed with EBADF, and
    # "Sicherung erstellen" never worked there (Auftrag 238.6, P1). "r+b"
    # opens for writing but creates nothing and truncates nothing. A mode
    # that writes goes through guard_write (tests/test_protection.py); every
    # caller has guarded this path already.
    with open(guard_write(path), "r+b") as handle:
        os.fsync(handle.fileno())


# --- creating ---------------------------------------------------------------


def copy_index(index: Path, into: Path, *, timeout: float = BUSY_TIMEOUT_S) -> Path:
    """A consistent copy of `index` at `into`, by `VACUUM INTO`.

    Read-only, on a connection of its own, guarded like `open_db` but
    without it (B-6). `IndexBusy` when a writer holds the lock past
    `timeout`; `NotEnoughSpace` or `WriteFailed` when the copy cannot be
    written. `into` and its `-journal` are gone after any failure."""
    livedata.guard_db(index)
    target = guard_write(into)
    _clear(target)
    try:
        conn = sqlite3.connect(f"file:{index}?mode=ro", uri=True, timeout=timeout)
        try:
            conn.execute("VACUUM INTO ?", (str(target),))
        finally:
            conn.close()
    except sqlite3.OperationalError as error:
        _clear(target)
        if str(error) == "database is locked":
            raise IndexBusy(f"{index}: {error}") from error
        if _is_space(error):
            raise NotEnoughSpace(target.parent, 0, _free(target.parent), str(error)) from error
        raise WriteFailed(f"copy of the index: {error}") from error
    except sqlite3.DatabaseError as error:
        _clear(target)
        raise WriteFailed(f"copy of the index: {error}") from error
    except BaseException:
        _clear(target)
        raise
    return target


def create(places: Places, target: Path | str, *, reading: bool,
           automatic: bool = False, now: datetime | None = None,
           timeout: float = BUSY_TIMEOUT_S) -> Note:
    """Write a backup of `places` to `target`. Returns its note.

    `reading` is the window's answer to "are the read folders being read
    now"; True refuses (`ReadingInProgress`). Keyword-only and without a
    default, so no caller can forget to ask.

    The copy of the index is made in the data folder, not next to the
    target - a stick or a cloud folder gets the finished zip and nothing
    else. Space is checked in both before anything is written: the size of
    the index in the data folder, a third of it beside the target (the zip
    of the real index is 15 % of it, Bericht 573, A2)."""
    if reading:
        raise ReadingInProgress("the read folders are being read")
    target = Path(target)
    # Before the copy: a target in a protected folder (the archive) is
    # refused with `WriteIntoProtectedFolder` before anything is written.
    guard_write(target.with_name(target.name + ".teil"))
    guard_write(target)
    index_size = places.index.stat().st_size if places.index.is_file() else 0
    scratch_index = places.data / f".{target.name}.index.teil"
    scratch_settings = places.data / f".{target.name}.conf.teil"
    part = target.with_name(target.name + ".teil")
    guard_write(places.data).mkdir(parents=True, exist_ok=True)
    zip_estimate = index_size // 3 + (1 << 20)
    try:
        same_device = places.data.stat().st_dev == _existing(target.parent).stat().st_dev
    except OSError:
        same_device = False
    if same_device:
        _need(places.data, index_size + zip_estimate)
    else:
        _need(places.data, index_size + (1 << 20))
        _need(target.parent, zip_estimate)
    try:
        copy = copy_index(places.index, scratch_index, timeout=timeout)
        settings = settings_as_ini(places, scratch_settings)
        note = Note(created=(now or datetime.now()).isoformat(timespec="seconds"),
                    program=program_version(), index_version=read_index_version(copy),
                    computer=computer_name(),
                    read_folders=tuple(p for p, read in _read_folders_of(settings) if read),
                    automatic=automatic, **_count(copy))
        written = guard_write(part)
        with zipfile.ZipFile(written, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=COMPRESSLEVEL) as archive:
            archive.writestr(NOTE_MEMBER, note.to_json())
            archive.write(copy, INDEX_MEMBER)
            archive.write(settings, SETTINGS_MEMBER)
            if places.archive_location.is_file():
                archive.write(places.archive_location, ARCHIVE_MEMBER)
        _fsync(written)
        os.replace(written, guard_write(target))
        return note
    except BackupError:
        raise
    except BaseException as error:
        if _is_space(error):
            raise NotEnoughSpace(target.parent, zip_estimate, _free(target.parent),
                                 str(error)) from error
        if isinstance(error, OSError):
            raise WriteFailed(str(error)) from error
        raise
    finally:
        _clear(part, scratch_index, scratch_settings)


def _existing(folder: Path) -> Path:
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    return folder


# --- checking ---------------------------------------------------------------


@dataclass(frozen=True)
class Checked:
    """What `check` found in a backup that may be restored."""

    path: Path
    note: Note
    #: The note names another computer than this one.
    other_computer: bool
    #: The read folders of the backup (read=True), and those of them that
    #: do not exist here (C3 (a)).
    read_folders: tuple[str, ...]
    missing_read_folders: tuple[str, ...]
    #: The archive location of the backup, None without one, and whether
    #: it does not exist here.
    archive_root: str | None
    archive_missing: bool
    has_archive_location: bool


def _open_zip(path: Path) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(path)
    except zipfile.BadZipFile as error:
        # A file that starts like a zip is a zip cut short or broken
        # (F2a); anything else is no zip at all (F1a).
        try:
            with open(path, "rb") as handle:
                head = handle.read(4)
        except OSError:
            head = b""
        if head == b"PK\x03\x04":
            raise BackupDamaged(f"{path.name}: {error}") from error
        raise NotABackup(f"{path.name}: {error}") from error
    except OSError as error:
        raise NotABackup(f"{path.name}: {error}") from error


def _extract(archive: zipfile.ZipFile, member: str, into: Path) -> Path:
    """One member, by its fixed name, to a path of ours - never
    `extractall`, so a member called `../x` is never written (F6)."""
    target = guard_write(into)
    try:
        with archive.open(member) as source, open(target, "wb") as sink:
            shutil.copyfileobj(source, sink, _CHUNK)
    except _DAMAGED as error:
        _clear(target)
        raise BackupDamaged(f"{member}: {error}") from error
    except BaseException as error:
        _clear(target)
        if _is_space(error):
            raise NotEnoughSpace(target.parent, 0, _free(target.parent), str(error)) from error
        raise
    return target


def _archive_root_of(raw: bytes) -> str | None:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(raw.decode("utf-8"))
        value = json.loads(parser.get(archivort.SECTION, archivort.KEY))
    except (UnicodeDecodeError, configparser.Error, ValueError) as error:
        raise BackupDamaged(f"{ARCHIVE_MEMBER}: {error}") from error
    return value if isinstance(value, str) and value else None


def check(path: Path | str, work: Path) -> Checked:
    """Everything that is checked before a backup is restored, changing
    nothing but scratch files in `work`, which are gone afterwards.

    The order is the one of the cases: no zip (F1a), cut short (F2a), no
    note but our members (F3) or none of ours at all (F1b), a newer
    version (F4), members missing, a checksum (F2b), the index itself
    (F2c) - its own `user_version` too, whatever the note says."""
    path = Path(path)
    probe_index = work / f".{path.name}.probe.sqlite"
    probe_settings = work / f".{path.name}.probe.conf"
    guard_write(work).mkdir(parents=True, exist_ok=True)
    with _open_zip(path) as archive:
        names = set(archive.namelist())
        if NOTE_MEMBER not in names:
            if INDEX_MEMBER in names and SETTINGS_MEMBER in names:
                raise NoteMissing(f"{path.name}: members {sorted(names)}")
            raise NotABackup(f"{path.name}: members {sorted(names)[:5]}")
        try:
            note = Note.from_json(archive.read(NOTE_MEMBER))
        except _DAMAGED as error:
            raise BackupDamaged(f"note: {error}") from error
        if note.index_version > INDEX_VERSION or note.format > FORMAT:
            raise BackupFromNewerVersion(note.index_version, note.format, note.program)
        if INDEX_MEMBER not in names or SETTINGS_MEMBER not in names:
            raise BackupDamaged(f"{path.name}: index or settings missing")
        try:
            broken = archive.testzip()
        except _DAMAGED as error:
            raise BackupDamaged(f"{path.name}: {error}") from error
        if broken is not None:
            raise BackupDamaged(f"checksum of {broken}")
        archive_raw = archive.read(ARCHIVE_MEMBER) if ARCHIVE_MEMBER in names else None
        try:
            _extract(archive, INDEX_MEMBER, probe_index)
            _extract(archive, SETTINGS_MEMBER, probe_settings)
            _check_index(probe_index)
            folders = _read_folders_of(probe_settings)
        finally:
            _clear(probe_index, probe_settings)
    root = _archive_root_of(archive_raw) if archive_raw is not None else None
    read = tuple(p for p, is_read in folders if is_read)
    return Checked(
        path=path, note=note, other_computer=note.computer != computer_name(),
        read_folders=read,
        missing_read_folders=tuple(p for p in read if not Path(p).is_dir()),
        archive_root=root,
        archive_missing=root is not None and not Path(root).is_dir(),
        has_archive_location=archive_raw is not None,
    )


def _check_index(index: Path) -> None:
    try:
        found = read_index_version(index)
        conn = sqlite3.connect(f"file:{index}?mode=ro", uri=True)
        try:
            verdict = conn.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            conn.close()
    except sqlite3.DatabaseError as error:
        raise BackupDamaged(f"index: {error}") from error
    if verdict != "ok":
        raise BackupDamaged(f"index: {verdict}")
    if found > INDEX_VERSION:
        raise BackupFromNewerVersion(found, FORMAT, "?")


# --- restoring: prepare now, exchange at the next start ---------------------


def prepare_restore(places: Places, backup: Path | str, *, reading: bool) -> Checked:
    """Check `backup` and unpack it into the pending folder; the next start
    exchanges it (C2 (b)). Changes nothing in use.

    A restore already pending is replaced. The marker is written last, so a
    folder without it - a prepare that was interrupted - is a leftover the
    next start clears away."""
    if reading:
        raise ReadingInProgress("the read folders are being read")
    backup = Path(backup)
    pending = places.pending_folder
    guard_write(places.data).mkdir(parents=True, exist_ok=True)
    checked = check(backup, places.data)
    # Only now: a backup that fails the check leaves a restore pending
    # before it as it was.
    _clear(pending)
    with _open_zip(backup) as archive:
        sizes = sum(info.file_size for info in archive.infolist() if info.filename in MEMBERS)
        _need(places.data, sizes + (1 << 20))
        try:
            guard_write(pending).mkdir()
            for member in MEMBERS:
                if member in archive.namelist():
                    _extract(archive, member, pending / member)
            marker = {
                "datei": str(backup),
                "vorgemerkt": datetime.now().isoformat(timespec="seconds"),
                "erstellt": checked.note.created,
            }
            scratch = guard_write(pending / f"{PENDING_MARKER}.teil")
            scratch.write_bytes(json.dumps(marker, ensure_ascii=False, indent=1).encode("utf-8"))
            os.replace(scratch, guard_write(pending / PENDING_MARKER))
        except BaseException as error:
            _clear(pending)
            if _is_space(error):
                raise NotEnoughSpace(places.data, sizes, _free(places.data), str(error)) from error
            if isinstance(error, OSError):
                raise WriteFailed(str(error)) from error
            raise
    return checked


def pending(places: Places) -> Note | None:
    """The note of the restore waiting for the next start, or None."""
    folder = places.pending_folder
    if not (folder / PENDING_MARKER).is_file() or (folder / EXCHANGE_JOURNAL).exists():
        return None
    try:
        return Note.from_json((folder / NOTE_MEMBER).read_bytes())
    except (OSError, BackupError):
        return None


def cancel_pending(places: Places) -> None:
    """Take back a pending restore. `NothingPending` when there is none."""
    if pending(places) is None:
        raise NothingPending(str(places.pending_folder))
    _clear(places.pending_folder)


@dataclass(frozen=True)
class StartRestore:
    """What `restore_pending_at_start` did, for the window of Aufgabe 575."""

    #: True: the backup is in place. False: the old state is.
    restored: bool
    #: The note of the backup that was (or was not) restored.
    note: Note | None = None
    #: The automatic backup of the state before, when one was taken.
    automatic: Path | None = None
    #: Why not, when not: the exception, or None.
    error: BaseException | None = None
    #: An exchange of an earlier start had not finished and was rolled back.
    rolled_back: bool = False
    #: The ports of this computer were kept (the backup is from another):
    #: the MIDI port, the NME port and the way of a preview (`COMPUTER_KEYS`).
    kept_midi_port: bool = False
    #: The pending restore is still pending (the index was busy, or space
    #: was short): the next start tries again.
    still_pending: bool = False


#: What the last call of `restore_pending_at_start` in this process gave,
#: for the window to show once it is built (Aufgabe 575).
last_start_restore: StartRestore | None = None


class _Exchange:
    """The exchange of the three targets, with the journal that lets a
    later start roll back one that did not finish.

    For every target: its old state is copied into `alt/` (or recorded as
    absent) and the journal is written; then the new file is put in place by
    a copy beside the target and `os.replace` - one atomic step per file.
    The settings are the exception: they are written through their own
    QSettings (`_put_settings`), whose `sync()` is the atomic step. The
    journal lists the targets in the order they were saved."""

    def __init__(self, places: Places, settings_override: dict | None = None):
        self.places = places
        #: Keys of the settings in use that the new settings do not
        #: overwrite (the ports of this computer, C9 (b), G-2).
        self.settings_override = settings_override or {}
        self.folder = places.pending_folder
        self.old = self.folder / OLD_FOLDER
        self.journal = self.folder / EXCHANGE_JOURNAL
        self.saved: list[dict] = []

    # The targets, by name in the journal.
    def target(self, name: str) -> Path:
        return {
            "index": self.places.index,
            "index-journal": self.places.index.with_name(self.places.index.name + "-journal"),
            "settings": Path(self.places.settings.fileName()),
            "archive": self.places.archive_location,
        }[name]

    def write_journal(self, finished: bool = False) -> None:
        scratch = guard_write(self.journal.with_name(EXCHANGE_JOURNAL + ".teil"))
        body = {"gesichert": self.saved, "fertig": finished}
        scratch.write_bytes(json.dumps(body, indent=1).encode("utf-8"))
        os.replace(scratch, guard_write(self.journal))

    def finished(self) -> bool:
        try:
            return bool(json.loads(self.journal.read_bytes()).get("fertig"))
        except (OSError, ValueError):
            return False

    def save(self, name: str) -> None:
        """Keep the old state of `name` in `alt/` before it is changed."""
        guard_write(self.old).mkdir(exist_ok=True)
        if name == "settings":
            _fsync(settings_as_ini(self.places, self.old / name))
            self.saved.append({"name": name, "da": True})
        else:
            source = self.target(name)
            present = source.is_file()
            if present:
                kept = guard_write(self.old / name)
                shutil.copyfile(source, kept)
                _fsync(kept)
            self.saved.append({"name": name, "da": present})
        self.write_journal()

    def put(self, name: str, source: Path | None) -> None:
        """`source` into target `name`; None removes the target."""
        if name == "settings":
            _put_settings(self.places, source, self.settings_override)
            return
        target = self.target(name)
        if name in ("index", "index-journal"):
            livedata.guard_db(self.places.index)
        else:
            livedata.guard_settings_write(target)
        if source is None:
            guard_write(target).unlink(missing_ok=True)
            return
        guard_write(target.parent).mkdir(parents=True, exist_ok=True)
        beside = guard_write(target.with_name(target.name + ".neu"))
        try:
            shutil.copyfile(source, beside)
            _fsync(beside)
            os.replace(beside, guard_write(target))
        except BaseException:
            _clear(beside)
            raise

    def roll_back(self) -> None:
        """Put every saved target back, last saved first."""
        if self.journal.is_file():
            self.saved = json.loads(self.journal.read_bytes())["gesichert"]
        for entry in reversed(self.saved):
            name = entry["name"]
            if name == "settings":
                # The old settings exactly, this computer's port included.
                self.settings_override = {}
            self.put(name, self.old / name if entry["da"] else None)


def restore_pending_at_start(places: Places, *, timeout: float = BUSY_TIMEOUT_S,
                             interrupt: Callable[[str], None] | None = None) -> StartRestore | None:
    """The exchange, called by `cli/gui.py` before the index is opened.

    None when nothing is pending. Otherwise, in this order:

    1. a journal left by an exchange that did not finish: roll it back and
       drop the pending restore - the old state is the one in place;
    2. a pending folder without its marker: an interrupted prepare, cleared;
    3. the staged index once more: present, no newer version;
    4. an automatic backup of the current state into `Sicherungen/`
       (C8), the last `KEEP_AUTOMATIC` kept. If the index is busy or space
       is short, nothing is exchanged and the restore stays pending;
    5. the ports of this computer stay when the backup is from another
       one (C9 (b), G-2: `COMPUTER_KEYS`);
    6. the exchange: index (its `-journal` aside), settings, archive
       location. Any failure rolls back what was put in place.

    `interrupt` is for the tests: called with the name of each target just
    before it is put in place, it may raise to stand for a start killed
    there.

    The caller installs the write guard again afterwards: the archive
    location may have changed (`archivort.install_protection`)."""
    global last_start_restore
    folder = places.pending_folder
    if not folder.exists():
        return None
    exchange = _Exchange(places)
    note = None
    try:
        note = Note.from_json((folder / NOTE_MEMBER).read_bytes())
    except (OSError, BackupError):
        pass
    if exchange.journal.exists() and exchange.finished():
        # Everything was in place; only clearing up did not happen.
        _clear(folder)
        result = StartRestore(restored=True, note=note)
        last_start_restore = result
        return result
    if exchange.journal.exists():
        exchange.roll_back()
        _clear(folder)
        result = StartRestore(restored=False, note=note, rolled_back=True,
                              error=WriteFailed("an earlier exchange did not finish"))
        last_start_restore = result
        return result
    if not (folder / PENDING_MARKER).is_file() or note is None:
        _clear(folder)
        return None
    staged = folder / INDEX_MEMBER
    try:
        found = read_index_version(staged)
        if found > INDEX_VERSION:
            raise BackupFromNewerVersion(found, FORMAT, note.program)
        if not (folder / SETTINGS_MEMBER).is_file():
            raise BackupDamaged("staged settings missing")
    except (sqlite3.DatabaseError, OSError, BackupError) as error:
        _clear(folder)
        if not isinstance(error, BackupError):
            error = BackupDamaged(f"staged index: {error}")
        result = StartRestore(restored=False, note=note, error=error)
        last_start_restore = result
        return result

    automatic = None
    if places.index.is_file():
        try:
            automatic = create_automatic(places, timeout=timeout)
        except (IndexBusy, NotEnoughSpace, WriteFailed) as error:
            result = StartRestore(restored=False, note=note, error=error, still_pending=True)
            last_start_restore = result
            return result

    kept_port = note.computer != computer_name()
    if kept_port:
        exchange.settings_override = {key: places.settings.value(key, "")
                                      for key in COMPUTER_KEYS}

    plan = [("index", staged), ("index-journal", None),
            ("settings", folder / SETTINGS_MEMBER)]
    if (folder / ARCHIVE_MEMBER).is_file():
        plan.append(("archive", folder / ARCHIVE_MEMBER))
    try:
        for name, _source in plan:
            exchange.save(name)
        for name, source in plan:
            if interrupt is not None:
                interrupt(name)
            exchange.put(name, source)
    except BaseException as error:
        exchange.roll_back()
        _clear(folder)
        if not isinstance(error, Exception):
            raise
        result = StartRestore(restored=False, note=note, automatic=automatic, error=error)
        last_start_restore = result
        return result
    exchange.write_journal(finished=True)
    _clear(folder)
    result = StartRestore(restored=True, note=note, automatic=automatic,
                          kept_midi_port=kept_port)
    last_start_restore = result
    return result


def create_automatic(places: Places, *, timeout: float = BUSY_TIMEOUT_S,
                     now: datetime | None = None) -> Path:
    """The backup of the current state before a restore (C8), in
    `Sicherungen/` under the data folder, named with date and time to the
    second. Afterwards only the newest `KEEP_AUTOMATIC` automatic backups
    remain there; a file that is not one of them is never deleted."""
    now = now or datetime.now()
    folder = guard_write(places.automatic_folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{NAME_STEM['de']}-{now:%Y-%m-%d-%H%M%S}.zip"
    number = 2
    while target.exists():
        target = folder / f"{NAME_STEM['de']}-{now:%Y-%m-%d-%H%M%S}-{number}.zip"
        number += 1
    create(places, target, reading=False, automatic=True, now=now, timeout=timeout)
    prune_automatic(places)
    return target


def automatic_backups(places: Places) -> list[tuple[Note, Path]]:
    """The automatic backups in `Sicherungen/`, oldest first. A file that
    cannot be read as one is left out - and so never deleted."""
    found = []
    folder = places.automatic_folder
    if not folder.is_dir():
        return found
    for path in sorted(folder.glob("*.zip")):
        try:
            with zipfile.ZipFile(path) as archive:
                note = Note.from_json(archive.read(NOTE_MEMBER))
        except (OSError, KeyError, zipfile.BadZipFile, BackupError):
            continue
        if note.automatic:
            found.append((note, path))
    # By the time in the note, then by the file's own: the note counts in
    # seconds, and two restores in one second are not impossible (tests).
    found.sort(key=lambda pair: (pair[0].created, pair[1].stat().st_mtime_ns, pair[1].name))
    return found


def prune_automatic(places: Places, keep: int = KEEP_AUTOMATIC) -> list[Path]:
    """Delete all but the newest `keep` automatic backups; returns what
    was deleted."""
    found = automatic_backups(places)
    gone = []
    for _note, path in found[:max(0, len(found) - keep)]:
        guard_write(path).unlink()
        gone.append(path)
    return gone


def restore_at_start(index: Path) -> StartRestore | None:
    """`restore_pending_at_start` for the user's own places, with the
    line on stderr. The one call `cli/gui.py` makes."""
    places = default_places(index)
    result = restore_pending_at_start(places)
    if result is None:
        return None
    if result.restored:
        print(RESTORED_LOG_LINE.format(created=result.note.created if result.note else "?",
                                       automatic=result.automatic or "-"),
              file=sys.stderr, flush=True)
    else:
        print(NOT_RESTORED_LOG_LINE.format(reason=type(result.error).__name__),
              file=sys.stderr, flush=True)
    return result
