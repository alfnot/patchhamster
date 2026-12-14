"""Which of the two known collections a folder holds, and where - what the
"Ordner" dialog says under the folder it was given (Aufgabe 429, Entscheid
D3 of 2026-10-10; Auftrag Abschnitt 207.4, Frage 4).

The answer the reading would give, asked before anything is read: every
folder that holds a patch file is put to `classify.collection_folder`, the
two rules the classification itself goes by - the name, then the inner
folders (Weg S, Aufgabe 428). **Only paths are looked at; no patch file is
opened.** A collection folder without a single patch file below it is not
found, as no file would be read as part of it either.

Qt-free, and in steps: a folder can be anything - 50681 files, or a home
directory picked by mistake - and the dialog has to stay usable while it is
walked. `CollectionSearch.step` goes on for a given time and comes back;
the dialog calls it from a timer (ui/root_dialog.py). No thread and no
index: nothing here competes with a read.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from g1patchhamster.index.classify import (
    CATEGORIES_ARCHIVE,
    SMITH_TONY_ROOT,
    collection_folder,
)

#: The two collections, in the order they are named.
COLLECTIONS = (CATEGORIES_ARCHIVE, SMITH_TONY_ROOT)


class CollectionSearch:
    """One walk over `folder`, taken in steps."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self._walk = os.walk(self.folder)
        self._found: dict[str, set[tuple[str, ...]]] = {}
        #: The whole folder is walked.
        self.done = False

    def step(self, seconds: float) -> bool:
        """Go on for about `seconds` - at least one folder, so every call
        gets further. Returns whether the walk is over."""
        end = time.monotonic() + seconds
        while not self.done:
            try:
                where, _folders, names = next(self._walk)
            except StopIteration:
                self.done = True
                break
            # The scanner's own test (parser/scan.iter_pch_files), so a
            # folder counts here exactly when a file of it would be read.
            patch = next((name for name in names
                          if Path(name).suffix.lower() == ".pch"), None)
            if patch is not None:
                # One file stands for its folder: the filename is never
                # part of what makes a collection (index/classify.py).
                rel_parts = (*Path(where).relative_to(self.folder).parts, patch)
                found = collection_folder(rel_parts)
                if found is not None:
                    collection, place = found
                    self._found.setdefault(collection, set()).add(place)
            if time.monotonic() >= end:
                break
        return self.done

    def found(self) -> tuple[tuple[str, tuple[tuple[str, ...], ...]], ...]:
        """What is found so far: each collection with the folders it sits
        in, relative to the folder walked - () for that folder itself.
        Collections in the order of COLLECTIONS, places sorted; a
        collection that is there twice has two places."""
        return tuple(
            (collection, tuple(sorted(self._found[collection])))
            for collection in COLLECTIONS if collection in self._found
        )


def find_collections(folder: Path) -> tuple[tuple[str, tuple[tuple[str, ...], ...]], ...]:
    """The whole walk at once - for a caller that can wait."""
    search = CollectionSearch(folder)
    while not search.step(1.0):
        pass
    return search.found()
