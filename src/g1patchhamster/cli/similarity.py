"""Measure whether structural similarity finds patches humans called alike.

Mirrors what g1patchhamster-categorize does for the classification heuristic: an
archive-wide measurement kept out of the unit tests, run on demand, with
the numbers printed rather than asserted.

The measurement is the point, not the feature. Structural similarity is
only worth wiring into the GUI if it beats a random draw by a clear margin
on the axis that matters - the character tags - so this reports lift for
three notions of "alike" at once, and for three feature sets, and lets the
weakest number speak.

Two exclusions are mandatory and are why this is not a self-flattering
measurement:

* **Byte-identical twins.** 45.7% of the non-presorted archive has one.
  Retrieving a copy of the query is not a finding.
* **Name relatives.** `ADDDreams01` and `ADDDreams02` are one author's
  consecutive saves. Retrieving them measures nothing about structure.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.categorize.taxonomy import oberkategorie_for_tree_category
from g1patchhamster.index.db import open_db
from g1patchhamster.index.location import default_db_path
from g1patchhamster.modules.extract import extract_modules
from g1patchhamster.modules.similarity import EDGE_PREFIX, MODULE_PREFIX, lift_at_k
from g1patchhamster.modules.similarity import structure_vector
from g1patchhamster.parser.scan import parse_patch_file



#: Below this, on the tag axis, the feature is not worth building (decided
#: before the measurement was run, so the threshold cannot drift to fit it).
TAG_LIFT_THRESHOLD = 2.0

NAME_PREFIX_LEN = 6


def _subset(vector: dict[str, float], prefix: str | None) -> dict[str, float]:
    """One half of the vector, renormalized. Used for the ablation - the
    question "does the cable graph earn its place" only has an answer if
    each half can be measured on its own."""
    if prefix is None:
        return vector
    part = {key: value for key, value in vector.items() if key.startswith(prefix)}
    length = sum(value * value for value in part.values()) ** 0.5
    return {key: value / length for key, value in part.items()} if length else {}


def load_patches(conn, sample: int, seed: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, path, tree, category, normalized_hash FROM files "
        "WHERE ok = 1 AND tree IS NOT NULL AND category IS NOT NULL"
    ).fetchall()
    tags: dict[int, set[str]] = {}
    for file_id, tag in conn.execute("SELECT file_id, tag FROM tag_assignments"):
        tags.setdefault(file_id, set()).add(tag)

    rng = random.Random(seed)
    if sample and sample < len(rows):
        rows = rng.sample(rows, sample)

    patches = []
    for file_id, path, tree, category, digest in rows:
        result = parse_patch_file(Path(path))
        if not result.ok:
            continue
        vector = structure_vector(extract_modules(result))
        if not vector:
            continue
        patches.append({
            "name": Path(path).stem,
            "folder": f"{tree}/{category}",
            "ober": oberkategorie_for_tree_category(tree, category),
            "tags": tags.get(file_id, set()),
            "hash": digest,
            "vector": vector,
        })
    return patches


RELEVANCE = {
    "gleicher Klangordner": lambda q, c: c["folder"] == q["folder"],
    "gleiche Oberkategorie": lambda q, c: bool(c["ober"]) and c["ober"] == q["ober"],
    "teilt einen Tag": lambda q, c: bool(c["tags"] & q["tags"]),
}

FEATURE_SETS = {
    "nur Module": MODULE_PREFIX,
    "nur Kanten": EDGE_PREFIX,
    "beides": None,
}


def measure(patches: list[dict], queries: list[int], relevant, prefix) -> tuple[float, float, int]:
    vectors = [_subset(p["vector"], prefix) for p in patches]
    precisions: list[float] = []
    baselines: list[float] = []
    for index in queries:
        query = patches[index]
        candidates = [
            (vectors[j], relevant(query, other))
            for j, other in enumerate(patches)
            if j != index
            and other["hash"] != query["hash"]
            and other["name"][:NAME_PREFIX_LEN].lower() != query["name"][:NAME_PREFIX_LEN].lower()
        ]
        outcome = lift_at_k(vectors[index], candidates)
        if outcome is None:
            continue
        precisions.append(outcome[0])
        baselines.append(outcome[1])
    if not precisions:
        return 0.0, 0.0, 0
    return (
        sum(precisions) / len(precisions) * 100,
        sum(baselines) / len(baselines) * 100,
        len(precisions),
    )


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
    parser.add_argument("--sample", type=int, default=12000,
                        help="patches in the candidate pool (0 = every pre-sorted one)")
    parser.add_argument("--queries", type=int, default=600)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args(argv)
    # Resolved here rather than as an argparse default: the default
    # depends on whether an index already exists in the old place,
    # and argparse would settle that at import time.
    if args.db_path is None:
        args.db_path = default_db_path()

    if not args.db_path.is_file():
        print(f"Index not found: {args.db_path} - run g1patchhamster-index first.",
              file=sys.stderr)
        return 1

    conn = open_db(args.db_path)
    started = time.perf_counter()
    patches = load_patches(conn, args.sample, args.seed)
    conn.close()
    print(f"{len(patches)} pre-sorted patches read in {time.perf_counter()-started:.1f}s, "
          f"davon mit Tag: {sum(1 for p in patches if p['tags'])}")

    rng = random.Random(args.seed + 1)
    all_queries = rng.sample(range(len(patches)), min(args.queries, len(patches)))
    tag_queries = [i for i in all_queries if patches[i]["tags"]]
    print(f"Abfragen: {len(all_queries)} allgemein, {len(tag_queries)} mit Tag\n")

    print(f"{'Relevanz':<24}{'Merkmale':<12}{'Praez.@10':>10}{'Grundrate':>11}{'Faktor':>8}{'n':>7}")
    tag_lift: dict[str, float] = {}
    for rel_name, relevant in RELEVANCE.items():
        queries = tag_queries if rel_name == "teilt einen Tag" else all_queries
        for feat_name, prefix in FEATURE_SETS.items():
            precision, baseline, count = measure(patches, queries, relevant, prefix)
            lift = precision / baseline if baseline else 0.0
            if rel_name == "teilt einen Tag":
                tag_lift[feat_name] = lift
            print(f"{rel_name:<24}{feat_name:<12}{precision:>9.1f}%{baseline:>10.1f}%"
                  f"{lift:>7.1f}x{count:>7}")
        print()

    best = max(tag_lift.values()) if tag_lift else 0.0
    verdict = "erreicht" if best >= TAG_LIFT_THRESHOLD else "VERFEHLT"
    print(f"Tag-Achse: bester Faktor {best:.1f}x gegen Schwelle "
          f"{TAG_LIFT_THRESHOLD:.1f}x - {verdict}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
