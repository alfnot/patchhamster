"""Build the SQLite index by scanning the archive with the Arbeitspaket-1
parser and hashing each file (raw + normalized).

Two roots, not one. The archive holds three known collections and is
untouchable (Auftrag Abschnitt 4). The second root holds the
Auftraggeber's own patches, saved there by NME after editing at the G1 -
freely chosen, and read exactly the same way. This module never writes a
patch file; it only ever reads them and records what it found.
"""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from g1patchhamster.index.classify import third_level, tree_and_category
from g1patchhamster.index.db import (
    META_CLASSIFICATION_FORMAT,
    META_THIRD_LEVEL_FORMAT,
    META_TREE_FORMAT,
    attach_corrections,
    drop_vanished,
    set_meta,
    upsert_file,
)
from g1patchhamster.index.hashing import normalized_hash, raw_hash
from g1patchhamster.index.roots import (
    OWN_COLLECTION,
    Root,
    build_initial_roots,
)
from g1patchhamster.modules.extract import extract_modules
from g1patchhamster.modules.features import encode as encode_features
from g1patchhamster.modules.features import features_for
from g1patchhamster.modules.similarity import structure_vector
from g1patchhamster.parser.scan import iter_pch_files, parse_patch_bytes

#: A run smaller than this reports no progress at all.
#:
#: Measured 2026-08-14: indexing runs at about 3900 files/s on this
#: machine (49924 files in 12.7s), so 4000 files is roughly one second of
#: work. Below that a progress display would appear and vanish inside the
#: same blink, which reads as a glitch rather than as information - the
#: Auftraggeber asked for exactly that not to happen. jc_patches, at 16
#: files, never triggers it; the 36072-file folder that prompted this
#: does.
#:
#: Since Aufgabe 404 it is asked of the whole run, not of each folder:
#: the progress counts every file the run reads, across all folders
#: (Entscheid L2 of 2026-10-07), so a run of many small folders that
#: reaches the floor together reports too. The same floor holds for the
#: classification that follows (categorize/pipeline.run_pipeline), over
#: the readable rows. A setting, not a decision: Bericht 404, G.1.
PROGRESS_FLOOR = 4_000

#: At most this many updates per run, so a 50000-file walk emits 100
#: signals rather than 50000. One per percent is as fine as a percentage
#: display can show anyway.
PROGRESS_STEPS = 100


class Progress:
    """Counts one step of a run and reports it - at most PROGRESS_STEPS
    times, and not at all below PROGRESS_FLOOR.

    One counter for the reading of every folder of a run, and one for the
    classification, so a percentage means the same thing in both: done
    of the total the run announced before it began.
    """

    def __init__(self, total: int, report: Callable[[int, int], None] | None):
        self.total = total
        self.done = 0
        self._report = report if report is not None and total >= PROGRESS_FLOOR else None
        self._step = max(1, total // PROGRESS_STEPS)

    def tick(self) -> None:
        self.done += 1
        if self._report is not None and (self.done % self._step == 0 or self.done == self.total):
            self._report(self.done, self.total)


#: Version of the rules `files.third_level` was derived by. The startup
#: rescan derives the column again, from the stored paths alone, when the
#: stamp in the index (db.META_THIRD_LEVEL_FORMAT) differs. Raise it with
#: every change to what classify.third_level takes from below the
#: subcategory. Where the collection starts in the path is TREE_FORMAT's
#: business, and adopt_trees derives this column too.
#: "1": the folder below the subcategory in CategoriesArchive (Aufgabe 383).
THIRD_LEVEL_FORMAT = "1"

#: Version of the rules the columns tree, category, subcategory and
#: third_level were derived by - where in a path the two collections are
#: found. The startup rescan derives all four again, from the stored paths
#: alone, when the stamp in the index (db.META_TREE_FORMAT) differs. Raise
#: it with every change to how classify finds a collection.
#: "1": the first folder named like a collection, at any depth below the
#: read folder (Aufgabe 386). Unstamped before: the first folder only.
#: "2": where no folder is named like one, the first pair of a
#: collection's inner folders (Weg S, Aufgabe 428) - a collection folder
#: under another name. Measured on a copy of the Auftraggeber's index: 0
#: of 85996 rows move (Bericht 428, Teil D, L5).
TREE_FORMAT = "2"


def _index_root(
    conn: sqlite3.Connection,
    root: Path,
    collection: str,
    files: Sequence[Path],
    *,
    progress: Progress | None = None,
) -> int:
    """Read `files`, the .pch under `root`, into `collection`. Returns the count.

    One worker for every folder in the list, so a patch of one's own gets
    the same treatment as an archive one: same parser, same hashes, same
    Merkmale, same structural vector.

    **Presortedness is derived, not declared** (step 3). It used to be a
    flag the caller set for `011_patches` alone. `tree_and_category`
    already answers "none of my business" for any path with no folder
    named like one of the two sorted trees, so asking it about every file
    costs a few string comparisons and removes a parameter that only one
    caller could ever have set correctly.

    It also does the right thing in a case the flag could not: someone who
    copied `CategoriesArchive` into a folder of their own now gets those
    categories, because the folder names are what carry them - since
    Aufgabe 386 at any depth below the folder, not only directly in it,
    and since Aufgabe 428 under another name too, by its inner folders.
    """
    seen: list[str] = []
    count = 0
    for path in files:
        count += 1
        if progress is not None:
            progress.tick()

        raw = path.read_bytes()
        result = parse_patch_bytes(path, raw)

        rel_parts = path.relative_to(root).parts
        tree, category, subcategory = tree_and_category(rel_parts)

        # The file is already parsed here, so the structural vector costs
        # only the extraction on top - measured at 0.08 ms per file, about
        # 4 s across the archive, against an index build of ~11 s.
        patch = extract_modules(result) if result.ok else None
        vector = structure_vector(patch) if patch is not None else {}

        seen.append(str(path))
        upsert_file(
            conn,
            path=str(path),
            collection=collection,
            tree=tree,
            category=category,
            subcategory=subcategory,
            third_level=third_level(rel_parts),
            ok=result.ok,
            format_family=result.format_family,
            error=result.error,
            raw_hash=raw_hash(raw),
            normalized_hash=normalized_hash(result, raw),
            structure_vector=json.dumps(vector, separators=(",", ":")) if vector else None,
            # "" for a patch with no Merkmale, NULL only when nothing was
            # measured at all - see modules/features.encode.
            features=encode_features(features_for(patch)) if patch is not None else None,
            # Lower-cased here so the search never has to: it runs over
            # 50681 rows per keystroke, the index build runs once. The
            # G1-Mods layer's names too since Aufgabe 591, so that "random"
            # finds a patch with its Random module.
            module_names=(
                ", ".join(sorted({
                    (m.catalog or m.mods).name.lower()
                    for m in patch.modules if m.catalog or m.mods
                }))
                if patch is not None else None
            ),
        )
    # Updating in place rather than wiping first: the row ids have to
    # survive, or the manual assignments pointing at them move to other
    # patches (see db.upsert_file). Whatever is no longer on disk goes at
    # the end of the walk, once we know what is.
    drop_vanished(conn, collection, seen)
    return count


def index_roots(
    conn: sqlite3.Connection,
    roots: Sequence[Root],
    limit: int | None = None,
    progress: Callable[[str, int, int], None] | None = None,
) -> dict[str, int]:
    """Read every listed folder into its own collection. Returns the counts.

    `progress(label, done, total)` counts the whole run: `total` is every
    file of every folder about to be read, `done` how many of them are
    read so far, `label` the folder being read now (Aufgabe 404). Not
    called at all below PROGRESS_FLOOR files.

    The one entry point the list architecture needs, and it replaces the
    pair `build_index` plus `index_own_folder`: those were two functions
    only because there used to be exactly two roots.

    Entries that are not read are skipped - an export target holds copies,
    and indexing them would show every exported patch twice.

    **A folder that has gone missing empties its collection rather than
    raising.** An unplugged drive should leave the rest of the program
    working, and the rows come back when the folder does. That was already
    true of the second root; it is now true of every entry, including the
    archive. The manual corrections come back with them: they stay in
    `manual_corrections` while the folder is missing, and
    `attach_corrections` hangs them on the files again at the end of the
    read that finds it (Auftrag Abschnitt 196, Entscheid 3).
    """
    counts: dict[str, int] = {}
    # Every folder is listed before the first file is read, which is what
    # makes one percentage over the whole run possible (Aufgabe 404,
    # Entscheid L2): its total has to be known first. Materialised rather
    # than streamed - it costs one walk, not two: the walk was happening
    # anyway, folder by folder, and this only keeps its result and does it
    # earlier. Measured on the archive: 0.226s to collect 49924 paths (5.9
    # MB of path text) against 0.189s to walk without keeping them, inside
    # an index build of 12.7s; all three read folders of the Auftraggeber,
    # 85996 paths, 0.36s (Bericht 404, B.5).
    listed: list[tuple[Root, Path, list[Path]]] = []
    for root in roots:
        if not root.read:
            continue
        folder = Path(root.path)
        if not folder.is_dir():
            drop_vanished(conn, root.label, [])
            counts[root.label] = 0
            continue
        files = list(iter_pch_files(folder))
        listed.append((root, folder, files if limit is None else files[:limit]))
    current = [""]
    run = Progress(
        sum(len(files) for _root, _folder, files in listed),
        None if progress is None else (lambda done, total: progress(current[0], done, total)),
    )
    for root, folder, files in listed:
        current[0] = root.label
        counts[root.label] = _index_root(conn, folder, root.label, files, progress=run)
    # Last, once every folder is read and every vanished row is gone: a
    # correction may have to follow its file from one folder to another.
    # In the same transaction as the read, so a failed read changes no
    # correction either.
    attach_corrections(conn)
    conn.commit()
    return counts


def adopt_third_level(conn: sqlite3.Connection, roots: Sequence[Root]) -> int:
    """Fill `files.third_level` from the stored paths. Returns the rows changed.

    For an index from before the column (Aufgabe 383), once, at startup.
    **No patch file is opened and no folder is walked**: the path is in the
    index already, and the folder list says where each collection starts,
    which is all `third_level` needs. Re-reading would not do - the
    archive's entry has `rescan` off and is never walked at startup, and
    walking it means opening 49924 files for a value that is in their
    names.

    Every row is derived again, not only the empty ones: a raised
    THIRD_LEVEL_FORMAT has to reach rows that already hold a value. A row whose
    collection is not listed, or whose path does not lie under its
    folder, gets None: saying nothing beats guessing (as `author_from_path`
    does). Writes the stamp in the same transaction and commits.
    """
    starts = {root.label: Path(root.path) for root in roots}
    changed: list[tuple[str | None, int]] = []
    for file_id, path, collection, stored in conn.execute(
        "SELECT id, path, collection, third_level FROM files"
    ):
        level = None
        start = starts.get(collection)
        if start is not None:
            try:
                level = third_level(Path(path).relative_to(start).parts)
            except ValueError:
                level = None
        if level != stored:
            changed.append((level, file_id))
    conn.executemany("UPDATE files SET third_level = ? WHERE id = ?", changed)
    set_meta(conn, META_THIRD_LEVEL_FORMAT, THIRD_LEVEL_FORMAT)
    conn.commit()
    return len(changed)


def adopt_trees(conn: sqlite3.Connection, roots: Sequence[Root]) -> int:
    """Derive tree, category, subcategory and third_level again from the
    stored paths. Returns the rows changed.

    For an index from before Aufgabe 386, once, at startup: it found the
    collections only as the first folder below a read folder, and a file
    whose collection sits deeper has the four columns empty. And for one
    from before Aufgabe 428, which knew a collection only by its name: a
    file in a collection folder under another name has them empty. Same way as
    `adopt_third_level`: **no patch file is opened and no folder is
    walked** - the path and the folder list are all `tree_and_category`
    needs, and the archive's entry is never walked at startup anyway.

    The category and tag rows were made from the old values. So when any
    row changes, the classification stamp goes, in the same transaction:
    the startup rescan then sees an index "classified by other rules" and
    classifies it once more, exactly as for a raised CLASSIFICATION_FORMAT.
    When no row changes - the case of everyone whose collections sit
    directly in a read folder, 011_patches among them - the stamp stays and
    nothing heavy follows. Raising CLASSIFICATION_FORMAT instead would
    have sent every index through that run for nothing.

    Every row is derived again, as in `adopt_third_level`, and a row the
    folder list cannot place gets None in all four columns: saying nothing
    beats guessing. Writes the stamp in the same transaction and commits.
    """
    starts = {root.label: Path(root.path) for root in roots}
    changed: list[tuple[str | None, str | None, str | None, str | None, int]] = []
    for file_id, path, collection, *stored in conn.execute(
        "SELECT id, path, collection, tree, category, subcategory, third_level FROM files"
    ):
        derived: tuple[str | None, ...] = (None, None, None, None)
        start = starts.get(collection)
        if start is not None:
            try:
                rel_parts = Path(path).relative_to(start).parts
            except ValueError:
                pass
            else:
                derived = (*tree_and_category(rel_parts), third_level(rel_parts))
        if derived != tuple(stored):
            changed.append((*derived, file_id))
    conn.executemany(
        "UPDATE files SET tree = ?, category = ?, subcategory = ?, third_level = ? WHERE id = ?",
        changed,
    )
    if changed:
        conn.execute("DELETE FROM meta WHERE key = ?", (META_CLASSIFICATION_FORMAT,))
    set_meta(conn, META_TREE_FORMAT, TREE_FORMAT)
    conn.commit()
    return len(changed)


def build_index(conn: sqlite3.Connection, archive_root: Path, limit: int | None = None) -> float:
    """Populate the files table from the archive. Returns elapsed seconds.

    A thin wrapper now: it builds the archive's three entries and hands
    them to `index_roots`. Kept because `cli/build_index.py` speaks in
    terms of an archive root, and because that CLI must not import Qt -
    the folder list in the settings is out of its reach (there is a test).
    """
    t0 = time.monotonic()
    index_roots(conn, build_initial_roots(archive_root, None, None), limit=limit)
    return time.monotonic() - t0


def index_own_folder(conn: sqlite3.Connection, root: Path) -> int:
    """Read one folder into the own-patches collection. Returns the count.

    A bridge for `ui/rescan.py`, which still refreshes exactly one folder.
    It goes when the rescan learns about the list (step 8).
    """
    counts = index_roots(conn, [Root(path=Path(root), label=OWN_COLLECTION)])
    return counts.get(OWN_COLLECTION, 0)
