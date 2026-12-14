"""Arbeitspaket 2 CLI: build the SQLite index and run the Schritt-2b
regression check (Auftrag Abschnitt 10, Vorschlag Abschnitt 6 Paket 2).

With no argument it reads the archive this project was built for. Given
folders, it reads those - **by the same route** the settings folder list
takes (Aufgabe 57).

    g1patchhamster-index                        # the archive, as before
    g1patchhamster-index ~/Music/G1             # any folder
    g1patchhamster-index ~/a ~/b                # several
    g1patchhamster-index ~/a --label mine       # own collection name

**One core, two sources of folders.** Both routes end in `index_roots`;
they differ only in where the `Root` entries come from - here the command
line, there the settings. A second indexing path would not merely be
redundant, it is the kind of duplication that drifts apart: until Aufgabe
57 this tool knew the archive's three collection folders and nothing
else, and reported "0 files" for everything else, while the interface had
long been reading arbitrary folders.

**What this tool deliberately cannot do:** add to the folder list. That
lives in the Qt settings, and this CLI stays Qt-free (a test insists).
The list therefore remains the sole owner of what may stay in the index -
the interface clears out every collection not in it, at startup once a
folder there is read (Bericht 516, B-2). Hence the note printed after a
run with named folders.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.index.build import build_index, index_roots
from g1patchhamster.index.db import open_db
from g1patchhamster.index.location import default_db_path
from g1patchhamster.index.regression import compute_metrics, format_report
from g1patchhamster.index.roots import Root

LABEL_NEEDS_ONE_FOLDER = "--label goes with exactly one folder."


def roots_from(folders: list[Path], label: str | None) -> list[Root] | str:
    """The named folders as `Root` entries, or a plain-text complaint.

    The collection name is the folder's own name. `--label` overrides it,
    but only for a single folder: one name for several would merge them
    into one collection, which is more likely a slip than a wish.
    """
    if label is not None and len(folders) != 1:
        return LABEL_NEEDS_ONE_FOLDER

    roots: list[Root] = []
    for folder in folders:
        folder = folder.expanduser()
        if not folder.is_dir():
            return f"Folder not found: {folder}"
        # Resolved so that "." and "~/x/.." yield a usable name, and so
        # that two spellings of the same folder collide visibly below.
        folder = folder.resolve()
        roots.append(Root(path=folder, label=label or folder.name))

    labels = [root.label for root in roots]
    clashing = sorted({name for name in labels if labels.count(name) > 1})
    if clashing:
        return ("Two folders would share a collection name: "
                + ", ".join(clashing)
                + "\nGive one its own name with --label, one folder per run.")
    return roots


def main(argv: list[str] | None = None) -> int:
    # First thing in every entry point: this process IS the
    # application, so it may open the user's real index and settings.
    # Anything that does not say this is refused - see livedata.py.
    livedata.unlock(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    installed = archivort.install_protection()
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("folders", nargs="*", type=Path, metavar="FOLDER",
                        help="Folders holding .pch files. None: the archive.")
    parser.add_argument("--label", default=None,
                        help="Collection name for the named folder "
                             "(default: the folder's own name)")
    parser.add_argument("--archive-root", type=Path, default=None,
                        help="Archive root, for the call without folders. "
                             "Default: the configured archive location "
                             "(see archivort.py)")
    parser.add_argument("--db-path", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=None, help="Files per collection, for quick runs")
    args = parser.parse_args(argv)
    # Resolved here rather than as an argparse default: the default
    # depends on whether an index already exists in the old place,
    # and argparse would settle that at import time.
    if args.db_path is None:
        args.db_path = default_db_path()

    roots: list[Root] | None = None
    if args.folders:
        built = roots_from(args.folders, args.label)
        if isinstance(built, str):
            print(built, file=sys.stderr)
            return 1
        roots = built
    elif args.label is not None:
        print(LABEL_NEEDS_ONE_FOLDER, file=sys.stderr)
        return 1
    else:
        # Since Aufgabe 320 the archive is a setting rather than a
        # constant. Only resolved on the branch that needs it: a call with
        # named folders says where to index and must keep working on a
        # machine that has no archive at all.
        if args.archive_root is None:
            args.archive_root = installed.archive_root
        if args.archive_root is None:
            print("No archive root: pass --archive-root or a folder, or "
                  "start g1patchhamster-gui once so the archive location "
                  "is stored.", file=sys.stderr)
            return 2
        if not args.archive_root.is_dir():
            print(f"Archive root not found: {args.archive_root}",
                  file=sys.stderr)
            return 1

    conn = open_db(args.db_path)
    if roots is None:
        elapsed = build_index(conn, args.archive_root, limit=args.limit)
        counts = None
    else:
        started = time.monotonic()
        counts = index_roots(conn, roots, limit=args.limit)
        elapsed = time.monotonic() - started

    total = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    ok = conn.execute("SELECT COUNT(*) FROM files WHERE ok = 1").fetchone()[0]
    print(f"Index built: {total} files ({ok} ok) in {elapsed:.1f}s -> {args.db_path}")

    if counts is not None:
        print()
        for root in roots:
            found = counts.get(root.label, 0)
            if found:
                print(f"  {root.label}: {found} files from {root.path}")
            else:
                # **Not a silent zero** (Aufgabe 57). That silence was the
                # whole point: "Index built: 0 files" reads as though the
                # patches were broken.
                print(f"  {root.label}: no .pch files in {root.path}")
        print()
        # Not "at startup" alone (Bericht 516, B-2): with an empty list the
        # interface starts no run and clears nothing (ui/rescan.py, `start`);
        # the first read folder there, or a change to the read ones, does.
        print("Note: the interface clears out every collection that is not in its")
        print("folder list - at startup once a folder there is read, and whenever")
        print("the read folders change. As long as the list stays empty, nothing")
        print("is cleared out. To keep what was just read, add the folder")
        print("there as well (menu Edit -> Settings… -> Folders -> Add…).")

    print()
    print(format_report(compute_metrics(conn)))

    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
