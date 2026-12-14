"""Arbeitspaket 1 CLI: scan the whole archive, report parse success/failure.

Runnable milestone per Vorschlag Abschnitt 6, Arbeitspaket 1: report
parse success/failure across all 50681 files. Read-only - never writes
into the archive (Auftrag Abschnitt 4).
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.index.roots import ARCHIVE_COLLECTIONS
from g1patchhamster.parser.scan import ParseResult, iter_pch_files, parse_patch_file

# Auftrag Abschnitt 1: archive root directory name ends in a space.
# Built with pathlib, not shell string concatenation, so that space needs
# no special handling here (Auftrag Abschnitt 5 Punkt 4).
# Eine Kopie weniger (Aufgabe 56). Hier stand derselbe Pfad ein zweites
# Mal - und zwei Kopien einer Konstante sind zwei Gelegenheiten, sie
# auseinanderlaufen zu lassen. `index/roots.py` sagt selbst, warum sie
# dort und nicht in einem CLI wohnt.
COLLECTIONS = list(ARCHIVE_COLLECTIONS)


def scan_collection(root: Path, limit: int | None = None) -> list[ParseResult]:
    results = []
    for i, path in enumerate(iter_pch_files(root)):
        if limit is not None and i >= limit:
            break
        results.append(parse_patch_file(path))
    return results


def summarize(all_results: dict[str, list[ParseResult]]) -> str:
    lines = []
    total = ok = fail = 0
    format_counts: Counter[str] = Counter()
    error_counts: Counter[str] = Counter()

    for collection, results in all_results.items():
        c_ok = sum(1 for r in results if r.ok)
        c_fail = len(results) - c_ok
        lines.append(f"{collection}: {len(results)} Dateien, {c_ok} ok, {c_fail} fehlgeschlagen")
        total += len(results)
        ok += c_ok
        fail += c_fail
        for r in results:
            if r.ok:
                format_counts[r.format_family or "?"] += 1
            else:
                # Group by the error's leading description, not the full
                # message (which includes per-file details like paths).
                reason = r.error.split(":")[0] if r.error else "unknown"
                error_counts[reason] += 1

    lines.append("")
    lines.append(f"Gesamt: {total} Dateien")
    lines.append(f"  ok:            {ok} ({100 * ok / total:.2f}%)" if total else "  ok: 0")
    lines.append(f"  fehlgeschlagen: {fail} ({100 * fail / total:.2f}%)" if total else "  fehlgeschlagen: 0")
    lines.append("")
    lines.append("Formatverteilung (nur ok):")
    for fmt, n in format_counts.most_common():
        lines.append(f"  {fmt}: {n} ({100 * n / ok:.2f}%)" if ok else f"  {fmt}: {n}")
    if error_counts:
        lines.append("")
        lines.append("Fehlerarten:")
        for reason, n in error_counts.most_common():
            lines.append(f"  {reason}: {n}")
    return "\n".join(lines)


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive-root",
        type=Path,
        default=None,
        help="Archive root directory (contains 011_patches/, 014_threads/, "
             "015_workshops/). Default: the configured archive location "
             "(see archivort.py); without one, this argument is required.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only scan the first N files per collection (for quick test runs)",
    )
    parser.add_argument(
        "--show-failures",
        type=int,
        default=0,
        metavar="N",
        help="Print the first N failing file paths with their error",
    )
    args = parser.parse_args(argv)

    # Since Aufgabe 320 the archive is a setting rather than a constant.
    # Resolved here, after parsing: the installation above has already read
    # it, and falling back to it keeps the command line the only other way
    # to say where the archive is.
    if args.archive_root is None:
        args.archive_root = installed.archive_root
    if args.archive_root is None:
        print("No archive root: pass --archive-root, or start "
              "g1patchhamster-gui once so the archive location is stored.",
              file=sys.stderr)
        return 2

    if not args.archive_root.is_dir():
        print(f"Archive root not found: {args.archive_root}", file=sys.stderr)
        return 1

    all_results: dict[str, list[ParseResult]] = {}
    t0 = time.monotonic()
    for collection in COLLECTIONS:
        root = args.archive_root / collection
        if not root.is_dir():
            print(f"Warnung: Sammlung fehlt: {root}", file=sys.stderr)
            continue
        all_results[collection] = scan_collection(root, limit=args.limit)
    elapsed = time.monotonic() - t0

    print(summarize(all_results))
    print(f"\nDauer: {elapsed:.1f}s")

    if args.show_failures:
        print(f"\nErste {args.show_failures} fehlgeschlagene Dateien:")
        shown = 0
        for results in all_results.values():
            for r in results:
                if not r.ok:
                    print(f"  {r.path}: {r.error}")
                    shown += 1
                    if shown >= args.show_failures:
                        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
