"""Where the index file lives.

It sat at `index/nmpatch_index.sqlite` - a path relative to whatever
directory the program happened to be started from. That works while
everything is run out of the project folder and fails the moment it is
not: a packaged application has no working directory to speak of, so
Arbeitspaket 10 could not have shipped it as it stood.

**Qt-free on purpose.** `cli/build_index.py` and `cli/categorize.py` do
not import PySide6 today, and indexing 50681 files should not start by
loading a GUI toolkit. Implementing the platform conventions here rather
than calling QStandardPaths keeps that true - and since every caller,
GUI and CLI alike, asks this one function, they cannot disagree about
where the file is.

The paths follow the same conventions Qt does, with one deliberate
difference: QStandardPaths joins organisation and application, and both
are "g1patchhamster" here, so it offers
`~/.local/share/g1patchhamster/g1patchhamster`. One level is enough.

**The old name is still answered to.** The project was called `nmpatch`
until 2026-08-11 - a placeholder, as pyproject.toml said in as many words.
An index built under that name is 80 MB and 50681 files, and nothing about
it changed when the project got a name, so `default_db_path` keeps looking
in the old places. Nothing is moved: a rename is no reason to shift 80 MB
of someone else's data around behind their back, and a search costs three
`is_file()` calls.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APPLICATION = "g1patchhamster"
INDEX_FILENAME = "g1patchhamster_index.sqlite"

#: What this was called before 2026-08-11. Only ever read from.
LEGACY_APPLICATION = "nmpatch"
LEGACY_INDEX_FILENAME = "nmpatch_index.sqlite"

#: Where the index used to live, relative to the working directory. Still
#: honoured when a file is actually there - it is 78 MB and takes 11 s to
#: rebuild, and nobody should pay that for a change of address.
LEGACY_DB_PATH = Path("index") / LEGACY_INDEX_FILENAME


def _data_dir_for(application: str) -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / application
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA")
        return (Path(base) if base else Path.home() / "AppData" / "Local") / application
    # XDG, and the variable before the default - a user who moved their
    # data directory meant it.
    base = os.environ.get("XDG_DATA_HOME")
    return (Path(base) if base else Path.home() / ".local" / "share") / application


def data_dir() -> Path:
    """The platform's per-user data folder for this application.

    Data, not config: the index is large (191 MB on the Auftraggeber's
    machine, Bericht 573, A0), and settings go elsewhere (ui/settings.py).

    **The index is not a rebuildable cache any more** (Bericht 573, B-1,
    berichtigt in Aufgabe 574). Most of it is derived from the patch files
    and comes back with a new read, but since Etappe H and I it also holds
    the user's own work - the entries by hand (`manual_corrections`) and
    the own categories (`user_categories`) -, which nothing can rebuild.
    That is what `index/backup.py` is for. This folder holds its automatic
    backups (`Sicherungen/`) and a restore waiting for the next start.
    """
    return _data_dir_for(APPLICATION)


def legacy_db_paths() -> tuple[Path, ...]:
    """Every place an index may sit from before the rename, newest first.

    A function rather than a constant because `data_dir` reads the
    environment: a test that sets `XDG_DATA_HOME` has to be able to move
    this, and a tuple built at import time would have been fixed to
    whatever the environment looked like when the module was first
    imported.
    """
    return (
        # The project-relative path, which is where this machine's index
        # actually is - `default_db_path` has preferred it since the day
        # the platform path was introduced.
        LEGACY_DB_PATH,
        # And the platform path under the old name, for an installation
        # that had already moved on from the project folder.
        _data_dir_for(LEGACY_APPLICATION) / LEGACY_INDEX_FILENAME,
        # A folder that was renamed by hand but a file that was not.
        data_dir() / LEGACY_INDEX_FILENAME,
    )


def default_db_path() -> Path:
    """Where to look for the index when nobody said.

    An existing index wins wherever it sits, so neither an upgrade nor the
    rename changes anything for someone already running this. Only a fresh
    installation gets the platform path - and then it gets it from the
    first run, rather than writing 78 MB into whatever folder the launcher
    happened to pick.
    """
    current = data_dir() / INDEX_FILENAME
    if current.is_file():
        return current
    for legacy in legacy_db_paths():
        if legacy.is_file():
            return legacy
    return current
