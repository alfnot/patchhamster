"""Where the archive is, as a setting rather than a constant.

**Qt-free on purpose, and that is the whole reason this file exists
instead of a key in `ui/settings.py`.** Eleven of the twelve entry points
in `pyproject.toml` do not import PySide6 today, and two tests insist on
it for the indexer (`tests/test_index_location.py`, search
`the indexer pulled in Qt`; `tests/test_texts.py`, search
`test_the_indexer_still_does_not_need_qt`) - a decision the Auftraggeber
took on 2026-08-10 and Auftrag Abschnitt 8 records. Since every entry
point has to install the write guard now, and installing it means reading
where the archive is, that read has to be possible without Qt.

`QSettings` cannot do it: it is an INI only on Linux, a plist on macOS and
the registry on Windows. A tool reading it Qt-free would find nothing on
two of the three platforms and, under the fail-closed rule in
`protection.py`, refuse every write. So the archive location lives in its
own small INI file, in the same format everywhere, read and written with
`configparser`.

**The value is a JSON string, not a bare path.** `configparser` strips
whitespace off a value as it reads it, and a folder name is allowed to end
in a space - `/home/you/Documents/Patches Archive /archive` is a perfectly
ordinary path, and the folder in the middle of it really is called
`Patches Archive `, trailing space included. A bare value ending in such a
folder comes back one character short, `is_dir()` then says False, and the
program would install an empty floor and say nothing. Measured in Aufgabe
320 on a real archive arranged exactly that way, not supposed. Quoting the
value costs one pair of quotes in a file a person can still read and
repair, and it is lossless for every path tried: trailing and leading
spaces, umlauts, `%`, newlines, tabs, quotes and backslashes.

The example above is invented, and that is deliberate (Aufgabe 322): since
Schritt 2 of Posten A1 no file under `src/` names the Auftraggeber's own
archive. `test_t4_the_fixed_path_appears_nowhere_in_the_package` counts
that, so an example carrying the real name would turn it red.
"""

from __future__ import annotations

import configparser
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from g1patchhamster import livedata, protection
from g1patchhamster.protection import guard_write

APPLICATION = "g1patchhamster"

#: The file, next to the Qt settings on Linux and deliberately not the
#: same file. A name of its own rather than a section in theirs: this one
#: has to be readable by a program that never loads Qt.
FILENAME = "archivort.ini"

SECTION = "archiv"
KEY = "root"


class BrokenArchiveLocation(Exception):
    """The file is there and cannot be understood.

    Carries the file and the reason rather than a finished sentence: this
    module is Qt-free and stays out of the German texts (Auftrag Abschnitt
    4). `message()` builds the English sentence the entry points print,
    because otherwise each of the twelve would write its own.
    """

    def __init__(self, path: Path, reason: str):
        super().__init__(f"{path}: {reason}")
        self.path = path
        self.reason = reason

    def message(self) -> str:
        return (
            f"The archive location file at {self.path} cannot be read:\n"
            f"  {self.reason}\n"
            "\n"
            "Nothing was written, and this program refuses every write "
            "until the file is fixed or removed.\n"
            "\n"
            "The file has to look like this - the path in double quotes:\n"
            f"  [{SECTION}]\n"
            f'  {KEY} = "/home/you/Documents/Patches Archive/archive"\n'
            "\n"
            "On Windows write the path with forward slashes, or with "
            "doubled backslashes:\n"
            f'  {KEY} = "C:/Users/You/Patches/archive"\n'
            f'  {KEY} = "C:\\\\Users\\\\You\\\\Patches\\\\archive"\n'
            "\n"
            "Deleting the file is also a valid answer: the program then "
            "protects only the folders your list marks."
        )


def _config_dir_for(application: str) -> Path:
    """The platform's per-user *config* folder, without asking Qt.

    The same shape as `index/location.py`'s `_data_dir_for`, and for the
    same reason - asking QStandardPaths is what would drag PySide6 in.
    Two deliberate differences from that function, because this is
    configuration rather than data:

    * Linux reads `XDG_CONFIG_HOME` and falls back to `~/.config`, which
      is where Qt puts its own settings file. The two end up side by side.
    * Windows reads `APPDATA` (roaming) rather than `LOCALAPPDATA`. A
      folder path is configuration and should follow the user to another
      machine; the 78 MB index deliberately does not.

    macOS gets `~/Library/Application Support/<app>`, exactly as
    `index/location.py` chose. macOS has no XDG-style split between data
    and config, and `~/Library/Preferences` belongs to NSUserDefaults by
    Apple's convention - a hand-written INI there would be in the wrong
    place and would look like a plist that failed to parse.
    """
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / application
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA")
        return (Path(base) if base else Path.home() / "AppData" / "Roaming") / application
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / application


def config_dir() -> Path:
    """The folder the archive location file lives in.

    A function, not a constant: it reads the environment, and a constant
    built at import time would be fixed to whatever the environment looked
    like when the module was first imported. `tests/conftest.py` replaces
    this function to keep the suite off the real file.
    """
    return _config_dir_for(APPLICATION)


def location_file() -> Path:
    return config_dir() / FILENAME


def read_archive_root() -> Path | None:
    """The configured archive root, or None when none is configured.

    Raises `BrokenArchiveLocation` when the file exists but cannot be
    understood. That is not the same as "no archive": a missing file means
    the user has none, a broken file means we do not know, and the caller
    must treat the two differently (Aufgabe 320, E4).
    """
    path = location_file()
    if not path.is_file():
        return None

    parser = configparser.ConfigParser(interpolation=None)
    try:
        with path.open(encoding="utf-8") as handle:
            parser.read_file(handle)
    except (OSError, UnicodeDecodeError) as error:
        raise BrokenArchiveLocation(path, f"{type(error).__name__}: {error}") from error
    except configparser.Error as error:
        raise BrokenArchiveLocation(path, f"not a valid INI file: {error}") from error

    if not parser.has_option(SECTION, KEY):
        # A file without the key is as good as no file: removing the entry
        # is the documented way to say "no archive here".
        return None

    raw = parser.get(SECTION, KEY)
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise BrokenArchiveLocation(
            path, f"the value of `{KEY}` is not a quoted string: {raw!r} ({error})"
        ) from error
    if not isinstance(value, str):
        raise BrokenArchiveLocation(
            path, f"the value of `{KEY}` is not a string but {type(value).__name__}"
        )
    if not value:
        return None
    return Path(value)


def write_archive_root(root: Path | str) -> Path:
    """Store the archive root. Returns the file it wrote.

    Atomic: a throwaway file in the same folder, then `os.replace`. A
    half-written file here would raise on the next start and, under the
    fail-closed rule, leave a program that refuses every write - the cost
    of a crash mid-write is higher here than usual.

    **Three guarded paths, not one folder.** `guard_write` is asked about
    the folder before `mkdir`, about the throwaway file before it is
    opened, and about the destination before `os.replace` - and each write
    uses the value the guard returned. Guarding the folder alone would be
    the very gap `164.11` describes: checking one path and writing
    another.

    Also goes through `livedata.guard_settings_write`, the same funnel the
    Qt settings use (`ui/settings.py`, search `Der Trichter`). This file is
    as much the user's real configuration as that one is.
    """
    path = location_file()
    livedata.guard_settings_write(path)

    folder = guard_write(path.parent)
    folder.mkdir(parents=True, exist_ok=True)

    parser = configparser.ConfigParser(interpolation=None)
    # ensure_ascii=False so an umlaut stays an umlaut in a file meant to be
    # read by a person; the file is UTF-8 either way.
    parser[SECTION] = {KEY: json.dumps(str(root), ensure_ascii=False)}

    # Not `NamedTemporaryFile`: its name would be unpredictable, and the
    # failure path below has to be able to clear it away.
    scratch = guard_write(path.with_name(path.name + ".neu"))
    target = guard_write(path)
    try:
        with scratch.open("w", encoding="utf-8") as handle:
            parser.write(handle)
        os.replace(scratch, target)
    except BaseException:
        scratch.unlink(missing_ok=True)
        raise
    return target


@dataclass(frozen=True)
class Installation:
    """What `install_protection` did, so a caller can report it.

    A result rather than an exception for the one case a program can carry
    on with: a broken file - nothing installed, every write refused. That
    leaves the program usable and it has to be visible.

    **There used to be a second case, `handover_error`, and it is gone**
    (Aufgabe 322). Until Schritt 2 of Posten A1 `install_protection` also
    wrote the setting, once, out of a constant compiled into the program,
    and that write could fail while the floor stood. Nothing here writes
    any more, so a field for a failure that cannot happen would be a
    promise nobody keeps. `write_archive_root` still exists and still
    raises - it is simply not called from here.
    """

    installed: bool
    archive_root: Path | None
    #: Set when the location file exists and cannot be understood.
    broken: BrokenArchiveLocation | None = None

    def message(self) -> str | None:
        """The sentence to show a person, or None when all is well."""
        if self.broken is not None:
            return self.broken.message()
        return None


def install_protection(*, report: bool = True) -> Installation:
    """Read the setting and install the floor. Writes nothing.

    **The one function all twelve entry points call**, and the only place
    that knows how to find the setting. Not in `protection.py`: that one
    answers "may I write here" and must not also decide where to look for
    the answer.

    Two steps, and there is no third one any more:

    1. read the file;
    2. install the floor - from the key, or empty when there is no key.

    **The handover is gone, and with it every write from here** (Aufgabe
    322, Schritt 2 von Posten A1). Aufgabe 320 left a constant in
    `index/roots.py` holding the Auftraggeber's archive path, and this
    function wrote it into the setting once, on the first start that found
    the setting missing. On 2026-09-23 the Auftraggeber confirmed that his
    `archivort.ini` is in place and names the right folder, which was the
    one condition the handover existed for. So the constant fell, and the
    file is now the **only** source of the archive location.

    What that costs, plainly: **a machine whose `archivort.ini` is missing
    or empty protects nothing beyond what its folder list marks.** There
    is no fixed path left to fall back on. That is the intended state for
    everybody who is not the Auftraggeber (Aufgabe 56) and it is now the
    state for him too if he removes the file. Measured as "Lage
    archivort.ini fehlt" in Bericht 322, B.7: 0 of the 7 probes.

    Because nothing is written here, `livedata.writes_allowed()` is not
    asked any more either - the question of Aufgabe 321 has no subject
    left. `cli/gui.py` still grants the permission before calling this,
    for the Qt settings it writes afterwards.

    A broken file installs **nothing**: we do not know what to protect,
    and under the fail-closed rule that means no writing at all. A missing
    file installs an **empty** floor, which still counts as installed -
    that machine has no archive configured, and its folder list is the
    whole answer.
    """
    try:
        configured = read_archive_root()
    except BrokenArchiveLocation as broken:
        # Not merely "do not install": take back any floor a previous call
        # left. We have just learned that we do not know where the archive
        # is, and that has to be at least as careful as never having asked.
        protection.clear_floor()
        result = Installation(installed=False, archive_root=None, broken=broken)
        if report:
            print(result.message(), file=sys.stderr)
        return result

    protection.set_always_protected((configured,) if configured else ())
    return Installation(installed=True, archive_root=configured)
