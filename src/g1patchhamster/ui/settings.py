"""Where user settings live.

QSettings rather than a file of our own: it puts things where each platform
expects them - `~/.config/…` under Linux, a plist on macOS - which Auftrag
Abschnitt 4 asks for by treating both as equals, and which Arbeitspaket 10
would otherwise have to solve by hand.

This is the one place in `ui/` that is allowed to be Qt-bound without being
a widget. The Qt-free rule protects the *data* layer, so that loading,
filtering and classifying stay testable headless; a target folder is not
data about the archive.

**Nothing here touches the archive.** The only writable path a setting
names is the export target, and export copies into it (Auftrag Abschnitt 4:
the archive is read-only, always).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths

from g1patchhamster import archivort
from g1patchhamster.livedata import guard_settings, guard_settings_write
from g1patchhamster.index.roots import (
    ARCHIVE_COLLECTIONS,
    EXPORT_LABEL,
    OWN_COLLECTION,
    Root,
    build_initial_roots,
)

ORGANISATION = "g1patchhamster"
APPLICATION = "g1patchhamster"

#: What this was called before 2026-08-11, when the project was still
#: waiting for a name. Only ever read from - see `migrate_legacy_settings`.
LEGACY_ORGANISATION = "nmpatch"
LEGACY_APPLICATION = "nmpatch"

#: Keys are strings rather than an enum so a stored file stays readable and
#: hand-editable - a settings file nobody can read is a settings file
#: nobody can repair.
KEY_EXPORT_FOLDER = "export/folder"
#: Where the Auftraggeber's own patches live - saved there by NME after
#: editing at the G1, never by this app. Empty means "no second folder",
#: which is the starting state and a perfectly good one.
KEY_OWN_FOLDER = "library/own_folder"
#: Interface language, as an ISO code. Chosen by hand, never guessed from
#: the machine: the Auftraggeber asked for a conscious choice, and a
#: German system running an English interface for an English forum is
#: exactly the case that would be guessed wrong.
KEY_LANGUAGE = "interface/language"
#: Whether tooltips are shown (Aufgabe 757, decision of 2026-11-28 on the
#: HALT, F-1 (a) and F-4 (a)): **all of them**, Qt's own too. A truth value;
#: SHOW_TOOLTIPS_DEFAULT while nothing is stored. Applied by
#: `ui/tooltip_switch.py`, which only stops them from being shown - every
#: text stays set on its widget.
KEY_SHOW_TOOLTIPS = "interface/show_tooltips"
#: Which MIDI port the interface may talk to. **The whole name as the
#: backend reports it**, client and port number included
#: (`Midi Through:Midi Through Port-0 14:0`), because that is the string
#: `ports.choose` matches against - a shortened one stored here would be
#: a substring, and a substring can match two ports (Aufgabe 165).
#:
#: Empty means *nothing chosen*, which is the starting state and stays it
#: until somebody chooses. There is no default and no guess: Auftrag
#: Abschnitt 126.1 - exactly one interface on the machine is meant for
#: the editor, and the app never picks it.
KEY_MIDI_PORT = "midi/port"
#: Which way a preview takes (Aufgabe 509, W14): `midi` - the own SysEx
#: way over `KEY_MIDI_PORT` - or `nme`, through Animatek NME's bridge to
#: the NME port in `KEY_NME_PORT`. **Two keys of their own, not a word in
#: `KEY_MIDI_PORT`** (Bericht 505, B3): the pre-listen server resolves
#: that name as a substring (`ports.choose`), and a marker there would be
#: a chance of handing it to an interface after all. The remembered MIDI
#: port stays when NME is chosen. Absent means `midi`, the way there was.
KEY_PREVIEW_ROUTE = "preview/route"
#: The NME port (1-8) chosen in the port dialog, or 0: "Animatek NME"
#: without a port, which then is found from NME's events (Aufgabe 539).
#: **A key of its own since 539**: from 509 to 538 a port was required,
#: under `KEY_NME_PORT_UP_TO_538`, and the Auftraggeber decided that such
#: a port counts as "found" now (answer to F1 of 2026-10-25) - so the old
#: key is read no more, and nothing writes the file to say so.
KEY_NME_PORT = "preview/nme_fixed_port"
KEY_NME_PORT_UP_TO_538 = "preview/nme_port"
#: The two values of `KEY_PREVIEW_ROUTE`.
ROUTE_MIDI = "midi"
ROUTE_NME = "nme"
#: Which export target was used last, as the path was spelled in the
#: folder list. Read only to preselect a row in the target dialog, so a
#: value that is no longer in the list costs nothing: the dialog then
#: preselects nothing.
#:
#: A plain key rather than a flag on the list entry, like the language and
#: the port: it is one string, and the array exists for the list. Written
#: only after an export that actually copied something.
KEY_LAST_EXPORT_TARGET = "export/last_target"
#: The folder a backup was last saved to (Aufgabe 574, C1): the save
#: dialog of Aufgabe 575 opens there, a stick or a cloud folder once
#: chosen is remembered. A plain key like the one above.
KEY_BACKUP_FOLDER = "backup/folder"
#: The four widths a user can drag in the main window (Auftrag Abschnitt
#: 198.3 N12, Aufgabe 371): filter panel, detail panel, the Name and the
#: Autor column, in pixels. **Four plain numbers rather than
#: `QSplitter.saveState` / `QHeaderView.saveState`**, which Bericht 369
#: had suggested: those are binary blobs nobody can read or repair by
#: hand, and the header's would also bring back the resize *modes* it was
#: saved with - a later version that changed a column from Interactive to
#: Stretch would be overruled by a file written by the version before.
#: Absent means "follow the default" (`ui/widths.py`); all four are
#: written together and dropped together.
KEY_VIEW_PANEL_WIDTH = "view/filter_panel_width"
KEY_VIEW_DETAIL_WIDTH = "view/detail_width"
KEY_VIEW_NAME_WIDTH = "view/name_column_width"
KEY_VIEW_AUTHOR_WIDTH = "view/author_column_width"
VIEW_WIDTH_KEYS = (KEY_VIEW_PANEL_WIDTH, KEY_VIEW_DETAIL_WIDTH,
                   KEY_VIEW_NAME_WIDTH, KEY_VIEW_AUTHOR_WIDTH)
#: "Duplikate ausblenden", since Aufgabe 494 a setting of the dialog rather
#: than a tick box of the filter panel (decision of 2026-10-18 on Bericht
#: 493, F1 = V2). Kept over restarts; "Filter zurücksetzen" does not touch
#: it. Not one of VIEW_WIDTH_KEYS: forgetting the widths leaves it alone.
KEY_VIEW_HIDE_DUPLICATES = "view/hide_duplicates"
#: "2.10-Patches ausblenden" (Aufgabe 759; decisions of 2026-11-30 on the
#: HALT, F-1 (a) to F-3 (a)): whether the list leaves out every patch whose
#: column "Format" says 2.10 - the whole family, 2.00 and "2.10 Beta" too.
#: A setting of the dialog beside "Duplikate ausblenden" and kept like it
#: over restarts; "Filter zurücksetzen" does not touch it. A truth value;
#: HIDE_210_DEFAULT while nothing is stored. Not one of COMPUTER_KEYS: a
#: restore takes it over.
KEY_VIEW_HIDE_210 = "view/hide_210"
# "edit/last_oberkategorie" - the Oberkategorie of the last category given
# to one patch, on which "Selbst zuordnen" started (Aufgaben 561 and 563) -
# is neither read nor written since Aufgabe 570 (decision of 2026-10-29 on
# B11): the first drop-down starts on its placeholder, always. A file
# written before keeps the key; nothing takes it out.

#: The first part of every key PatchHamster writes (Aufgabe 673, decision
#: of 2026-11-13 on Bericht 672, F-3 (a)). A restore takes over only the
#: keys `is_own_key` accepts and drops the rest without a word: a backup
#: made on the Mac before Aufgabe 673 carries the global keys of macOS
#: (Bericht 672, C.5). **A KEY_ constant with a new first part needs it
#: here**, or a restore loses the key - the test
#: `tests/test_sicherung_eigene_schluessel_673.py` fails until it is.
#: `edit` is the part of "edit/last_oberkategorie" above, which older
#: files still hold.
OWN_KEY_GROUPS = ("backup", "edit", "export", "interface", "library", "midi",
                  "preview", "view")


def is_own_key(key: str) -> bool:
    """Whether `key` is one of PatchHamster's: its first part, up to the
    first `/`, is one of OWN_KEY_GROUPS."""
    return key.split("/", 1)[0] in OWN_KEY_GROUPS


#: "Duplikate ausblenden" starts **on**, since Auftrag 28 - the value of
#: KEY_VIEW_HIDE_DUPLICATES as long as nothing is stored.
#:
#: A deliberate reversal of Auftrag 16.4, which set it off on the argument
#: that a list silently omitting a third of the archive is not what
#: someone opening it expects. That argument was made at the desk; the
#: Auftraggeber then compared the two states on the real archive by eye,
#: and the off state loses. What it actually looks like is runs of
#: identical names one under the other - fifteen different patches, each
#: twice in a row - which reads as a display fault, not as a property of
#: the archive. The reasoning was sound and the picture disagreed.
#:
#: What made 16.4's worry moot: the header count is "X of Y patches", and
#: Y is `model.total_count`, the unfiltered row list. It says the archive's
#: real size whatever this filter does, so nothing is being concealed -
#: the number that would have revealed the omission is on screen already.
#:
#: **No longer so since Aufgabe 381:** X and Y count groups of
#: byte-identical files (Auftrag 202.2 (4)), so neither moves with this
#: toggle and the header no longer shows how many copies the list leaves
#: out. The ground is now the decision of 2026-09-25 that a group is one
#: patch; the copies are what the duplicate marker in the list is for.
#: **Since Aufgabe 494** the header, the pills and the column browser count
#: files while it is off (decision of 2026-10-18, F6 (b)) - so with it off
#: the header says how many files there are.
HIDE_DUPLICATES_DEFAULT = True

#: Tooltips start **on** (Aufgabe 757, F-4 (a)): nobody who does not switch
#: them off sees a change.
SHOW_TOOLTIPS_DEFAULT = True

#: "2.10-Patches ausblenden" starts **off** (Aufgabe 759, F-2 (a)): the list
#: changes for nobody who does not tick it.
HIDE_210_DEFAULT = False


def _stored_truth(value, default: bool) -> bool:
    """A stored truth value: a bool, or the text "true"/"false" that a
    plist or an INI hands back (on the Mac after the way of a backup,
    Bericht 672, C.6). Anything else - a hand-edited file - counts as
    nothing stored, and `default` is returned."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    return default


def default_export_folder() -> Path:
    """The platform's documents folder, or the home directory.

    Not the archive, and not the current working directory: an export
    default that lands next to the archive invites exactly the accident
    Auftrag Abschnitt 4 rules out.
    """
    documents = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.DocumentsLocation
    )
    return Path(documents) if documents else Path.home()


def migrate_legacy_settings(store: QSettings, legacy: QSettings | None = None) -> int:
    """Carry settings written under the old name across, once.

    Returns how many keys were taken over, so a caller - and a test - can
    tell "nothing to do" from "it ran". The store is injectable for the
    same reason it is on `Settings` itself: otherwise the suite would read
    the settings of whoever runs it.

    Three deliberate choices:

    * **Through QSettings, not by copying the file.** The old settings are
      an INI on Linux and a plist on macOS, and only QSettings knows which.
      A file copy would also be a write this package would have to guard
      (protection.py), for no gain.
    * **Nothing is overwritten.** A key already present under the new name
      wins - the migration is for the first start after the rename, and on
      any later one the new file is the truth.
    * **The old settings stay where they are.** Deleting them would make a
      half-finished migration unrecoverable, and 95 bytes are not worth
      that risk. They simply stop being read once the new file has the
      keys.
    """
    if legacy is None:
        legacy = QSettings(LEGACY_ORGANISATION, LEGACY_APPLICATION)
    taken = 0
    for key in legacy.allKeys():
        if store.contains(key):
            continue
        guard_settings_write(store.fileName())
        store.setValue(key, legacy.value(key))
        taken += 1
    if taken:
        store.sync()
    return taken


class Settings:
    """Reads and writes the user's settings.

    The QSettings instance is injectable so tests can hand in a throwaway
    INI file. Without that they would write into the real settings of
    whoever runs the suite, which is the kind of test that is only noticed
    once it has done damage.
    """

    def __init__(self, store: QSettings | None = None):
        if store is not None:
            self._store = store
            return
        # No store means the user's real configuration, and that is only
        # the application's to open. A tool that lands here has almost
        # certainly been copied out of cli/ - see livedata.py for the
        # afternoon that made this a mechanism rather than a comment.
        # Constructed before it is guarded, because the guard asks where
        # the file actually is; QSettings does not touch the disk until it
        # is read from or written to.
        store = QSettings(ORGANISATION, APPLICATION)
        guard_settings(store.fileName())
        self._store = store
        migrate_legacy_settings(self._store)
        migrate_to_root_list(self._store)

    @property
    def store(self) -> QSettings:
        return self._store

    # --- the folder list ----------------------------------------------

    def roots(self) -> tuple[Root, ...]:
        """Every listed folder, in the order the user put them in."""
        return _read_roots(self._store)

    def set_roots(self, roots: Sequence[Root]) -> None:
        _write_roots(self._store, roots)

    def _replace_role(self, folder: Path | None, *, label: str,
                      read: bool, write: bool) -> None:
        """Put exactly one entry with this label in the list, or take it out.

        The bridge the three accessors below stand on: they each speak for
        one entry, which is all the old fixed arrangement had. Order is
        preserved, and a replaced entry keeps its position rather than
        jumping to the end - the list is something a person reads.
        """
        kept = [root for root in self.roots() if root.label != label]
        if folder is None:
            self.set_roots(kept)
            return
        replacement = Root(path=Path(folder), label=label,
                           read=read, write=write)
        position = next(
            (i for i, root in enumerate(self.roots()) if root.label == label),
            len(kept),
        )
        kept.insert(min(position, len(kept)), replacement)
        self.set_roots(kept)

    # --- export -------------------------------------------------------

    def export_folder(self) -> Path | None:
        """Where an export goes, or `None` when no target was chosen.

        Read out of the list, not out of `KEY_EXPORT_FOLDER`: two stores
        for one fact drift, and the one that drifts silently is the one
        nothing reads.

        The old key is consulted only when the list is **entirely empty**,
        which means this store was never migrated - a settings file from
        before step 2, or one a test handed in directly. The distinction
        matters: a list that exists but holds no writable entry is a
        decision somebody made, and falling back there would resurrect a
        target they had removed.

        **No fallback to `default_export_folder()`** since Aufgabe 334
        (decision of the Auftraggeber, 2026-09-25): the documents folder
        is not an export target anybody chose, and writing there is the
        one thing the settings text about the folder list may not have to
        excuse. `None` is the answer, and `| None` is what makes every
        caller face it. `default_export_folder()` stays, as the starting
        folder of the folder chooser (Schritt 3).

        The list can hold more than one writable entry, and this returns
        the **first** of them. Which one an export uses is decided where
        the export is asked for, not here.
        """
        for root in self.roots():
            if root.write:
                return root.path
        if not self.roots():
            value = self._store.value(KEY_EXPORT_FOLDER, "", type=str)
            if value:
                return Path(value)
        return None

    def set_export_folder(self, folder: Path | str) -> None:
        self._replace_role(Path(folder), label=EXPORT_LABEL,
                           read=False, write=True)

    def last_export_target(self) -> Path | None:
        """The target the last export copied into, or `None` for none yet.

        Not checked against the folder list here: a path that has since
        been removed from it is not an error, and the only reader - the
        preselection of the target dialog - already answers that case by
        selecting nothing (`ui/export_target_dialog.py`, Suchtext
        ``A path that is not among the targets selects nothing``).
        """
        value = self._store.value(KEY_LAST_EXPORT_TARGET, "", type=str)
        return Path(value) if value else None

    def set_last_export_target(self, folder: Path | str) -> None:
        """Remember that target, written through at once.

        The same shape as `set_midi_port`: one plain key, `sync()` on the
        spot rather than at exit, so a crash in between cannot lose it
        silently.
        """
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_LAST_EXPORT_TARGET, str(folder))
        self._store.sync()

    # --- language -----------------------------------------------------

    def language(self) -> str:
        """The chosen interface language, or the default if none was.

        An unknown code - a hand-edited settings file, or one written by a
        later version that knows more languages - falls back rather than
        raising: an application that refuses to start because of one line
        in a config file is worse than one that starts in the default language.
        """
        from g1patchhamster.ui import texts

        code = self._store.value(KEY_LANGUAGE, "", type=str)
        return code if code in texts.LANGUAGES else texts.DEFAULT_LANGUAGE

    def set_language(self, code: str) -> None:
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_LANGUAGE, code)
        self._store.sync()

    # --- the widths in the main window ---------------------------------

    def view_widths(self):
        """The remembered widths as `ui.widths.Widths`, or None.

        None both when nothing was ever dragged and when what is stored
        cannot be used - a hand-edited file, a value from somewhere else,
        one outside the bounds (`widths.parse_stored`). Either way the
        window falls back to the default; a settings file must not be able
        to make the window unusable.
        """
        from g1patchhamster.ui import widths

        return widths.parse_stored(self._store.value(key) for key in VIEW_WIDTH_KEYS)

    def set_view_widths(self, value) -> None:
        guard_settings_write(self._store.fileName())
        for key, number in zip(VIEW_WIDTH_KEYS,
                               (value.panel, value.detail, value.name, value.author)):
            self._store.setValue(key, int(number))
        self._store.sync()

    def clear_view_widths(self) -> None:
        """Forget them - "Zurücksetzen auf Vorgabe"."""
        guard_settings_write(self._store.fileName())
        for key in VIEW_WIDTH_KEYS:
            self._store.remove(key)  # not-a-file-write: QSettings key, not a path
        self._store.sync()

    # --- "Duplikate ausblenden" -----------------------------------------

    def hide_duplicates(self) -> bool:
        """Whether the list shows one row per group of byte-identical
        files (Aufgabe 494, V-1). HIDE_DUPLICATES_DEFAULT while nothing is
        stored; a value that is no boolean - a hand-edited file - counts
        as nothing stored."""
        value = self._store.value(KEY_VIEW_HIDE_DUPLICATES, None)
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in ("true", "false"):
            return value.lower() == "true"
        return HIDE_DUPLICATES_DEFAULT

    def set_hide_duplicates(self, on: bool) -> None:
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_VIEW_HIDE_DUPLICATES, bool(on))
        self._store.sync()

    # --- "2.10-Patches ausblenden" --------------------------------------

    def hide_210(self) -> bool:
        """Whether the list leaves out the 2.10 patches (Aufgabe 759).
        HIDE_210_DEFAULT while nothing is stored; read like `show_tooltips`."""
        return _stored_truth(self._store.value(KEY_VIEW_HIDE_210, None),
                             HIDE_210_DEFAULT)

    def set_hide_210(self, on: bool) -> None:
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_VIEW_HIDE_210, bool(on))
        self._store.sync()

    # --- "Tooltips anzeigen" --------------------------------------------

    def show_tooltips(self) -> bool:
        """Whether tooltips are shown (Aufgabe 757). SHOW_TOOLTIPS_DEFAULT
        while nothing is stored; read like `hide_duplicates`."""
        return _stored_truth(self._store.value(KEY_SHOW_TOOLTIPS, None),
                             SHOW_TOOLTIPS_DEFAULT)

    def set_show_tooltips(self, on: bool) -> None:
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_SHOW_TOOLTIPS, bool(on))
        self._store.sync()

    # --- the MIDI port ------------------------------------------------

    def midi_port(self) -> str:
        """The remembered port name, or `""` for *none chosen*.

        Returned unchanged - not stripped, not shortened. What is stored
        is what the backend said (`KEY_MIDI_PORT`), and anything done to
        it here would be done to one half of a comparison whose other half
        is untouched.

        No default, unlike the export folder: a guessed port is a SysEx
        block at whichever device happened to enumerate first (Auftrag
        Abschnitt 126.6).
        """
        return self._store.value(KEY_MIDI_PORT, "", type=str)

    def set_midi_port(self, name: str) -> None:
        """Remember that port, or `""` to forget the choice.

        A plain key rather than an entry in the roots array, like the
        language and for the same reason: it is one string, and the array
        exists for a list.

        No migration of its own is needed and none is added:
        `migrate_legacy_settings` walks `legacy.allKeys()` and carries
        across whatever it finds, so a settings file written under the old
        `nmpatch` name that already had this key would be taken over by
        the code that is there. Nothing under that name ever wrote one -
        it predates the port entirely - which is why this is a note rather
        than a mechanism.
        """
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_MIDI_PORT, name)
        self._store.sync()

    # --- the way of a preview (Aufgabe 509) ----------------------------

    def preview_route(self) -> str:
        """`ROUTE_NME` if NME was chosen in the port dialog, else
        `ROUTE_MIDI` - also for anything a hand-edited file holds."""
        value = self._store.value(KEY_PREVIEW_ROUTE, ROUTE_MIDI, type=str)
        return ROUTE_NME if value == ROUTE_NME else ROUTE_MIDI

    def nme_port(self) -> int:
        """The NME port chosen in the dialog, 1-8, or 0 for none - the
        port is then found (Aufgabe 539)."""
        try:
            port = int(self._store.value(KEY_NME_PORT, 0))
        except (TypeError, ValueError):
            return 0
        return port if 1 <= port <= 8 else 0

    def set_preview_route(self, route: str, nme_port: int = 0) -> None:
        """Remember the way, and with `ROUTE_NME` its port - 0 for none
        (Aufgabe 539). Written by the
        port dialog's `Apply` and by nothing else (`set_midi_port` has a
        second caller since Aufgabe 521, `cli/gui.port_for_connect`, for a
        renumbered interface)."""
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_PREVIEW_ROUTE,
                             ROUTE_NME if route == ROUTE_NME else ROUTE_MIDI)
        if route == ROUTE_NME:
            self._store.setValue(KEY_NME_PORT, int(nme_port))
        self._store.sync()

    # --- own patches --------------------------------------------------

    def own_folder(self) -> Path | None:
        """The first folder that is read and re-read by the window, or None.

        Until Aufgabe 306 this said "unprotected", which then meant exactly
        that: not the archive, re-read at startup. Under β every read folder
        is protected, and the half of the old meaning this bridge was about
        lives on as `rescan` - so that is what it asks now.

        A bridge, and it will not survive the list: with N roots there is
        no such thing as *the* own folder. It stays for as long as the
        callers still ask that question - main_window's startup read and
        the settings dialog - and goes when they move over (steps 6 and 8).

        No default, unlike the export folder: guessing a folder to read
        patches from would either find nothing or find something the
        Auftraggeber never meant to index.
        """
        for root in self.roots():
            if root.read and root.rescan:
                return root.path
        if not self.roots():
            value = self._store.value(KEY_OWN_FOLDER, "", type=str)
            if value:
                return Path(value)
        return None

    def set_own_folder(self, folder: Path | str | None) -> None:
        self._replace_role(None if folder is None else Path(folder),
                           label=OWN_COLLECTION, read=True, write=False)

    # --- backups (Aufgabe 574) -----------------------------------------

    def backup_folder(self) -> Path:
        """Where the save dialog of a backup opens: the folder last saved
        to while it still exists, otherwise the documents folder (C1)."""
        value = self._store.value(KEY_BACKUP_FOLDER, "", type=str)
        if value and Path(value).is_dir():
            return Path(value)
        return default_export_folder()

    def set_backup_folder(self, folder: Path | str) -> None:
        """Remember that folder, written through at once like
        `set_last_export_target`."""
        guard_settings_write(self._store.fileName())
        self._store.setValue(KEY_BACKUP_FOLDER, str(folder))
        self._store.sync()

    def has_export_folder(self) -> bool:
        """Whether a target was actually chosen, as opposed to inheriting
        the default. The export dialog uses this to decide whether to ask."""
        if not self.roots():
            return bool(self._store.value(KEY_EXPORT_FOLDER, "", type=str))
        return any(root.write for root in self.roots())


# --- the folder list (Auftrag Abschnitt 24, Schritt 2) ----------------

#: The list, stored as a QSettings array so the INI stays readable and
#: hand-repairable - the same reason the keys above are strings.
KEY_ROOTS = "library/roots"


def _stored_depth(value: int, label: str) -> int | None:
    """What a stored `author_depth` means, including "it was not stored".

    Anything below zero is the marker for an entry written before the key
    existed; it takes the default for its label. Zero is treated as none:
    there is no level zero, and a settings file edited by hand should not
    be able to produce one.
    """
    if value > 0:
        return value
    if value == 0:
        return None
    return 1 if label == ARCHIVE_COLLECTIONS[0] else None


def _read_roots(store: QSettings) -> tuple[Root, ...]:
    found: list[Root] = []
    count = store.beginReadArray(KEY_ROOTS)
    try:
        for i in range(count):
            store.setArrayIndex(i)
            path = store.value("path", "", type=str)
            if not path:
                continue
            label = store.value("label", "", type=str) or Path(path).name
            depth = store.value("author_depth", -1, type=int)
            # `protected` is no longer a setting (β, Aufgabe 306) - it is
            # `not write`. The stored key is still read, for exactly two
            # things an entry written before β needs, and both keep what
            # that entry meant then:
            #
            # * `write` only where it was not protected. Before β a protected
            #   entry was never an export target whatever `write` said
            #   (`writable_roots`); without this, a file claiming both would
            #   become one now.
            # * `rescan`, when the key is missing, from the old coupling: a
            #   protected folder was never re-read. This is what keeps the
            #   archive entries from being walked on every start - and from
            #   being read in full on the first one, when no fingerprint is
            #   stored for them yet (Auftrag 24.11: minutes).
            #
            # Self-healing, like author_depth below: the next write stores
            # both outright, and `protected` as the derived value.
            was_protected = store.value("protected", False, type=bool)
            found.append(Root(
                path=Path(path),
                label=label,
                read=store.value("read", True, type=bool),
                write=store.value("write", False, type=bool) and not was_protected,
                rescan=store.value("rescan", not was_protected, type=bool),
                # -1 stands for "this entry predates author_depth", which
                # every list written between step 2 and step 5 does. Such an
                # entry falls back to what `build_initial_roots` would have
                # given it, so the archive keeps its 42533 authors instead
                # of losing them to a key that did not exist yet. Measured:
                # without this the real index came back with zero authors.
                # Self-healing - the next write stores the value outright.
                author_depth=_stored_depth(depth, label),
            ))
    finally:
        store.endArray()
    return tuple(found)


def _write_roots(store: QSettings, roots: Sequence[Root]) -> None:
    # remove() before the write, and the reason is not the one it looks
    # like. Measured: `beginWriteArray` with an explicit size already
    # truncates for the *reader* - it writes `size=1` and nothing beyond it
    # is returned, with or without this line. What it does not do is clean
    # the file: without the remove, `roots\2\...` and `roots\3\...` stay
    # on disk as dead lines under a `size=1`. This project asks for a
    # settings file a person can read and repair by hand, and dead entries
    # that a bumped `size` would resurrect are the opposite of that.
    # **Der Trichter** (Aufgabe 64): set_roots, set_export_folder,
    # set_own_folder und migrate_to_root_list enden alle hier, also steht
    # die Schranke hier und nicht viermal davor.
    guard_settings_write(store.fileName())
    store.remove(KEY_ROOTS)  # not-a-file-write: QSettings key, not a path
    store.beginWriteArray(KEY_ROOTS, len(roots))
    try:
        for i, root in enumerate(roots):
            store.setArrayIndex(i)
            store.setValue("path", str(root.path))
            store.setValue("label", root.label)
            store.setValue("read", root.read)
            store.setValue("write", root.write)
            # Derived, written anyway: the file stays readable by hand, and
            # it is what the reader above takes `write` and `rescan` from
            # when an older program wrote the file.
            store.setValue("protected", root.protected)
            store.setValue("rescan", root.rescan)
            # -1 rather than an absent key: QSettings has no null, and a
            # written 0 would read back as "level zero" rather than "none".
            store.setValue("author_depth",
                           -1 if root.author_depth is None else root.author_depth)
    finally:
        store.endArray()
    store.sync()


def migrate_to_root_list(store: QSettings, archive_root: Path | None = None) -> int:
    """Turn the two fixed folder keys into a list, once. Returns the count.

    Runs on every open and does nothing once the list exists - the same
    shape as `migrate_legacy_settings` above, and for the same reason: a
    migration that only runs under a condition somebody has to remember is
    a migration that will be forgotten.

    **The old keys are left where they are.** Deleting them would make a
    half-finished migration unrecoverable, and they are three short
    strings. They simply stop being read once the list exists.

    The export folder is only carried across if the user actually chose one
    (`has_export_folder`). Migrating the *default* would turn a folder
    nobody picked into a listed entry, which then looks like a decision.
    """
    if _read_roots(store):
        return 0

    if archive_root is None:
        # Since Aufgabe 320 the archive is a setting of its own, read
        # Qt-free from `archivort.py`. A machine without one migrates the
        # two old keys and nothing else, which is what it should do: there
        # are no archive collections to build entries for.
        try:
            archive_root = archivort.read_archive_root()
        except archivort.BrokenArchiveLocation:
            # `install_protection` has already refused to install a floor
            # and said so. Building a list from a guess here would put the
            # user's folders in the index behind an unguarded program.
            archive_root = None
    own = store.value(KEY_OWN_FOLDER, "", type=str)
    export = store.value(KEY_EXPORT_FOLDER, "", type=str)
    roots = build_initial_roots(
        archive_root,
        Path(own) if own else None,
        Path(export) if export else None,
    )
    if roots:
        _write_roots(store, roots)
    return len(roots)
