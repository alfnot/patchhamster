"""Arbeitspaket 4 CLI: run the classification pipeline and report the
per-category heuristic hit rate (Auftrag Abschnitt 10, Vorschlag
Abschnitt 6 Paket 4). Requires an index already built by g1patchhamster-index."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.categorize.pipeline import measure_heuristic_accuracy, run_pipeline
from g1patchhamster.categorize.reference import DAMAGE_LOG_LINE
from g1patchhamster.index.db import open_db
from g1patchhamster.index.location import default_db_path




def format_stats(stats: dict) -> str:
    lines = ["Klassifikations-Pipeline:", ""]
    lines.append(f"  Step 1 (pre-sorted):                    {stats['step1']:>6}")
    lines.append(f"  Step 2 (hash, both trees):              {stats['step2_both']:>6}")
    lines.append(f"  Step 2 (hash, one tree):                {stats['step2_one']:>6}")
    lines.append(f"  Step 2 (hash, conflicting rows):        {stats['step2_conflict_rows']:>6}")
    lines.append(f"  Step 3 (file-name heuristic):           {stats['step3_filename']:>6}")
    lines.append(f"  Step 3 (module-signature heuristic):    {stats['step3_module']:>6}")
    lines.append(f"  Uncategorised (no assignment possible): {stats['undetermined']:>6}")
    lines.append(f"  Nicht parsebar (Arbeitspaket 1):        {stats['unparseable']:>6}")
    lines.append("")
    lines.append("Tags (unabhaengig von der Kategorie):")
    lines.append(f"  aus Ordnernamen (Konfidenz hoch):       {stats['tags_folder']:>6}")
    lines.append(f"  aus Dateinamen (Konfidenz niedrig):     {stats['tags_filename']:>6}")
    lines.append(f"  per Hash uebertragen (Konfidenz geerbt):{stats['tags_hash']:>6}")
    lines.append(f"  Dateien mit mindestens einem Tag:       {stats['files_with_tags']:>6}")
    return "\n".join(lines)


def format_accuracy(accuracy: dict[str, tuple[int, int]]) -> str:
    lines = ["", "Heuristic hit rate per category (Auftrag Abschnitt 10,",
              "gemessen an den vorsortierten Dateien, deren Kategorie dafuer als",
              "treated as unknown):", ""]
    total_hits = total_n = 0
    for category, (hits, n) in sorted(accuracy.items(), key=lambda kv: -kv[1][1]):
        pct = 100 * hits / n if n else 0.0
        lines.append(f"  {category:<25s} {pct:5.1f}%  ({hits}/{n})")
        total_hits += hits
        total_n += n
    overall = 100 * total_hits / total_n if total_n else 0.0
    lines.append("")
    lines.append(f"  Gesamt: {overall:.1f}% ({total_hits}/{total_n}) - Einzelwerte oben massgeblich,")
    lines.append("  ein Gesamtwert allein verdeckt schwache Einzelkategorien (Auftrag 10).")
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
    archivort.install_protection()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-path", type=Path, default=None)
    args = parser.parse_args(argv)
    # Resolved here rather than as an argparse default: the default
    # depends on whether an index already exists in the old place,
    # and argparse would settle that at import time.
    if args.db_path is None:
        args.db_path = default_db_path()

    if not args.db_path.is_file():
        print(f"Index not found: {args.db_path} - run g1patchhamster-index first.", file=sys.stderr)
        return 1

    conn = open_db(args.db_path)

    t0 = time.monotonic()
    stats = run_pipeline(conn)
    elapsed_pipeline = time.monotonic() - t0
    # The run went on without a damaged table (Aufgabe 401); until then it
    # stopped here with a traceback. Said, not swallowed.
    if stats["reference_damage"] is not None:
        print(DAMAGE_LOG_LINE.format(reason=stats["reference_damage"]), file=sys.stderr)
    print(format_stats(stats))
    print(f"\nDauer Pipeline: {elapsed_pipeline:.1f}s")

    t0 = time.monotonic()
    accuracy = measure_heuristic_accuracy(conn)
    elapsed_measure = time.monotonic() - t0
    print(format_accuracy(accuracy))
    print(f"\nDauer Messung: {elapsed_measure:.1f}s")

    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
