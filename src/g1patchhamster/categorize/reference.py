"""The presorted trees' verdicts, as a table that can travel without them.

Steps 1 and 2 of the pipeline both need the archive: the first because the
file sits in a sorted tree, the second because a *twin* of it does.
Measured on the current index, that is where 34870 of 39407 classified
files get their category - **88.5%**. Someone who does not own the archive
falls through to the filename heuristic, whose measured accuracy is 28.8%
and wildly uneven (Arp 96%, Effect 5%, MultiSounds 0% - measured while Arp
was still an Oberkategorie; since Aufgabe 380 it is `Synth` > `ARP`).

But step 2 never needed the archive's *files*. It needed the answer to one
question: has anyone sorted a patch with this content, and into what. That
answer is a table, and a table is small: 17877 distinct hashes over the
22102 presorted files, 731 kB gzipped.

Measured, not predicted. The index was copied, every presorted row deleted
from the copy to play a machine that never had the archive, and the
pipeline run twice over the remaining 28595 files:

    coverage        36.4%  ->  60.6%      (+6928 files)
    step 2b fired                 12800
    filename heuristic     9897  ->  4192
    undetermined          18184  -> 11256

The gain is larger than the net figure suggests. Of the 12800 files step
2b answered, 6928 had no category at all - and the other 5872 had a
filename guess, which is measured at 28.8% accuracy. Those were not
classified for the first time, they were classified *correctly* for the
first time.

For someone who owns the archive it does nothing whatsoever: run against
the full index, step 2b fires 0 times and the file count is unchanged at
39407. Their own copy answers first, and it is the better answer because
they can go and look at it.

**Shipped with the first release, in Form S2** (Auftrag Abschnitt 207.6,
208.3, 209; Aufgabe 400). E10 of 204.5 - the first release without a
table - was lifted on 2026-10-05. The table lies in the package again,
`src/g1patchhamster/data/categories_reference.json.gz`, and with it in
every built package and in the public offshoot (208.3, Frage 6: V1c of
Aufgabe 389 turned round for S2). The old table of format 1 - the
sorters' folder names - stays only in the private `referenztabelle/`.

**Form S2: this program's words, not the sorters' folder names.** Format
2, gzipped JSON in one line, keys sorted, gzip mtime 0 (write_table):

    {"attribution": ATTRIBUTION,
     "entries": {normalized_hash: [[pair, ...], [tag, ...]], ...},
     "format": 2,
     "vocabulary": vocabulary_stamp()}

    pair = [Oberkategorie, Begriff or null, marks, [Feinbegriff, ...]]

  normalized_hash  64 hex digits, uncut (Auftrag 204.5 F2) - the content
                   of a file in one of the two collections, in any read
                   folder of the index the table is built from
  Oberkategorie    taxonomy.py, from the folder the content was sorted
                   into; folders without one (BREATH CONTROLED, SPLIT -
                   Auftrag 12.2) give no pair, and a content found only
                   there gives no entry
  Begriff          begriffe.py, from the folder with its third level - the
                   third level goes into the Begriff when the table is
                   built (208.3, Frage 2: F4 (a)); null where the folder
                   names nothing finer
  marks            the collections the pair was found in: "C"
                   (CategoriesArchive), "T" (Tony Smyth) or "CT" - the
                   confidence rule of step 2b needs them (208.3, Frage 1:
                   "hoch" when one Oberkategorie and both trees). A mark
                   names no folder.
  Feinbegriffe     begriffe.py, sorted, the Feinbegriffe of the folders
                   the pair comes from; [] where none of them has one.
                   Only Feinbegriffe are listed: a pair from Pad01 (none)
                   and PadMellow ("Mellow") lists ["Mellow"] (Bericht 398,
                   F.0, Setzung S2; 209.2, Frage 1: M-B)
  tags             the folder tags (begriffe.folder_tags) of every folder
                   the content was sorted into, sorted (208.3, Frage 4)

One pair per (Oberkategorie, Begriff) - M2 (208.3, Frage 2: F3 (a)). A
bare pair (Begriff null) is kept beside one with a Begriff of the same
Oberkategorie: its marks still count for the confidence. Rule S4 of
Bericht 391 - no bare Oberkategorie beside one with a Begriff - is applied
by step 2b when it writes the rows, as in the prototype of Bericht 398
(code-FB2). Pairs sorted with null as "", entries sorted by key, so that
regenerating from the same index gives the same bytes. This is the shape
of the prototype S2-BTF (Bericht 398, F.3) - without its exclusion of
the 594 entries tied to Roland Kuit, which the Auftraggeber lifted on
2026-10-06 (209.3).

**N1 to N3** (Auftrag 204.5 F5; 208.3, Frage 8; 209.2, Fragen 6 and 8):
the Begriffe and Feinbegriffe of a step 2b row come from the table, those
of a step 1 or 2 row from begriffe.py when rows load - a change to
begriffe.py or taxonomy.py reaches the one at once and the other only
with a new table. **N1:** regenerate the table before every release and
after every change to begriffe.py or taxonomy.py, and compare. **N2:**
the header field `vocabulary` is `vocabulary_stamp()` of the code that
built it, a checksum over begriffe._ROWS (Feinbegriffe included) and the
two mappings of taxonomy.py; tests/test_reference.py compares it with the
code. **N3:** every classification stores `table_checksum()` in the index
(META_REFERENCE_TABLE), and the startup rescan classifies once more when
the package's table differs (ui/rescan.py).

**Attribution travels with the data**, in the file's own header rather
than only in this docstring, because the file is what is shipped. The
sorting is the work of Kristof Middendorf and Wout Blommers
(`CategoriesArchive`) and of Tony Smyth (`CategoriesArchive_Smith_Tony`,
whose folder name misspells him - see AUFTRAG.md). Neither collection
carries a licence; what the file holds is not their patches, their files
or their documents, nor their folder names, but SHA-256 digests, each
with this program's Oberkategorie, Begriff and Feinbegriffe for the
folders the content was sorted into, which collection it was, and the
tags of those folders. A digest reveals nothing about the file it came
from. The names are given as a source, plainly, without thanks
(Entscheid des Auftraggebers vom 2026-10-06, 208.3, Frage 11).

Qt-free, like the rest of `categorize/`.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sqlite3
import zlib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import NamedTuple

from g1patchhamster.categorize.begriffe import _ROWS, folder_entry
from g1patchhamster.categorize.taxonomy import (
    CATEGORIES_ARCHIVE_TO_OBERKATEGORIE,
    SMITH_TONY_TO_OBERKATEGORIE,
    oberkategorie_for_tree_category,
)
from g1patchhamster.index.classify import CATEGORIES_ARCHIVE
from g1patchhamster.protection import guard_write

#: Bumped when the file's shape changes, so an old table meets a clear
#: error instead of a KeyError three frames down. 2 since Aufgabe 400
#: (Form S2); 1 was the pairs (tree, folder name).
FORMAT_VERSION = 2

REFERENCE_FILENAME = "categories_reference.json.gz"

#: The wording the Auftraggeber chose (Bericht 400, G.1 Frage 2, (b);
#: Aufgabe 401): the English words for Oberkategorie, Begriff and
#: Feinbegriff, as a reader of the file who knows no German needs them.
ATTRIBUTION = (
    "Category assignments derived from two human-sorted collections in the "
    "Nord Modular patch archive: CategoriesArchive, made by Kristof "
    "Middendorf and edited by Wout Blommers; and the collection sorted by "
    "Tony Smyth. This table holds SHA-256 digests of normalised patch "
    "content. For each one it gives the category, sub-category and fine "
    "category of this program that the sorters' folders map to, which of "
    "the two collections they come from, and the tags of those folders. "
    "It contains no patch data, no file names and no folder names. "
    "Generated with g1patchhamster-reference."
)

#: The line on stderr when the package's table cannot be read (Aufgabe
#: 401). The program keeps no log (Auftrag Abschnitt 176.4, X1); this
#: line is what there is - visible in a terminal, and wherever the
#: desktop puts the output of a program started from its menu.
DAMAGE_LOG_LINE = "g1patchhamster: the reference table is damaged and is not used: {reason}"

#: The mark of each collection in a pair (the tree names of
#: index/classify.py). One letter each, so that a mark names no folder.
TREE_MARKS = {CATEGORIES_ARCHIVE: "C", "Smith_Tony": "T"}


class ReferencePair(NamedTuple):
    """One (Oberkategorie, Begriff) of an entry, as step 2b reads it."""
    oberkategorie: str
    begriff: str | None
    #: "C", "T" or "CT" - the collections the pair was found in.
    trees: str
    feinbegriffe: tuple[str, ...]


@dataclass(frozen=True)
class ReferenceEntry:
    """What the table says about one content."""
    pairs: frozenset[ReferencePair]
    tags: tuple[str, ...]


class ReferenceFormatError(Exception):
    """A reference table is not in a shape this version understands."""


def vocabulary_stamp() -> str:
    """N2: the sha256 over what a table's words are derived from.

    begriffe._ROWS - Oberkategorie, Begriff, Feinbegriff and tags of every
    folder - and the two mappings folder -> Oberkategorie of taxonomy.py,
    as canonical JSON; the rows sorted by their key, so that moving a row
    changes nothing and changing a word changes the stamp."""
    rows = sorted((list(row) for row in _ROWS), key=lambda row: (row[0], row[1], row[2]))
    payload = json.dumps(
        {"begriffe": rows,
         "categories_archive": CATEGORIES_ARCHIVE_TO_OBERKATEGORIE,
         "smith_tony": SMITH_TONY_TO_OBERKATEGORIE},
        separators=(",", ":"), sort_keys=True, ensure_ascii=True,
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def _sorted_pairs(pairs) -> list[list]:
    return sorted(pairs, key=lambda pair: (pair[0], pair[1] or "", pair[2], pair[3]))


def build_table(conn: sqlite3.Connection) -> dict:
    """Read an index and return the table, ready to be written.

    Takes a connection rather than a path so the caller decides which
    index - a test builds a three-row one, the maintenance run uses the
    real one. Reads the index only; no patch file is opened (Auftrag
    209.3: since the Kuit exclusion was lifted, the index is enough).
    """
    marks: dict[str, dict[tuple[str, str | None], set[str]]] = {}
    fine: dict[str, dict[tuple[str, str | None], set[str]]] = {}
    tags: dict[str, set[str]] = {}
    for digest, tree, category, subcategory, third_level in conn.execute(
        "SELECT normalized_hash, tree, category, subcategory, third_level FROM files "
        "WHERE tree IS NOT NULL AND category IS NOT NULL AND normalized_hash != ''"
    ):
        ober = oberkategorie_for_tree_category(tree, category)
        if ober is None:
            continue
        entry = folder_entry(tree, category, subcategory, third_level)
        pair = (ober, entry.begriff if entry is not None else None)
        marks.setdefault(digest, {}).setdefault(pair, set()).add(TREE_MARKS[tree])
        found = fine.setdefault(digest, {}).setdefault(pair, set())
        if entry is not None:
            if entry.feinbegriff:
                found.add(entry.feinbegriff)
            tags.setdefault(digest, set()).update(entry.tags)
    return {
        "format": FORMAT_VERSION,
        "attribution": ATTRIBUTION,
        "vocabulary": vocabulary_stamp(),
        # Sorted throughout so that regenerating from the same index gives
        # a byte-identical file - otherwise every rebuild is a diff, and
        # nobody can see whether the data actually changed.
        "entries": {
            digest: [
                _sorted_pairs([ober, begriff, "".join(sorted(trees)),
                               sorted(fine[digest][(ober, begriff)])]
                              for (ober, begriff), trees in pairs.items()),
                sorted(tags.get(digest, ())),
            ]
            for digest, pairs in sorted(marks.items())
        },
    }


def write_table(table: dict, path: Path) -> int:
    """Write `table` to `path` as gzipped JSON. Returns the byte count.

    `mtime=0` so two runs over identical data produce identical files. It
    is the default since Python 3.11 and this project requires 3.11, so
    the argument changes nothing today - it is here because the property
    is load-bearing and a default is somebody else's decision.

    Guarded like every other write in this package, though this one lands
    in the source tree: the path comes from a command line, and `--out`
    pointing into the archive is a typo away.
    """
    payload = json.dumps(table, separators=(",", ":"), sort_keys=True).encode("utf-8")
    blob = gzip.compress(payload, compresslevel=9, mtime=0)
    guard_write(path).write_bytes(blob)
    return len(blob)


def _parse(blob: bytes) -> dict[str, ReferenceEntry]:
    try:
        table = json.loads(gzip.decompress(blob))
    # EOFError is a file cut short, zlib.error a broken deflate stream -
    # neither is an OSError, and until Aufgabe 401 a table cut in half
    # escaped as a bare EOFError (measured: "Compressed file ended before
    # the end-of-stream marker was reached").
    except (OSError, ValueError, EOFError, zlib.error) as broken:
        raise ReferenceFormatError(str(broken)) from None
    if not isinstance(table, dict) or table.get("format") != FORMAT_VERSION:
        found = table.get("format") if isinstance(table, dict) else None
        raise ReferenceFormatError(
            f"reference table is format {found!r}, "
            f"this program reads {FORMAT_VERSION}"
        )
    try:
        return {
            digest: ReferenceEntry(
                pairs=frozenset(
                    ReferencePair(ober, begriff, trees, tuple(feinbegriffe))
                    for ober, begriff, trees, feinbegriffe in pairs
                ),
                tags=tuple(entry_tags),
            )
            for digest, (pairs, entry_tags) in table["entries"].items()
        }
    except (KeyError, TypeError, ValueError, AttributeError) as broken:
        raise ReferenceFormatError(f"reference table entries out of shape: {broken}") from None


def _packaged():
    return resources.files("g1patchhamster.data") / REFERENCE_FILENAME


def load_table(path: Path | None = None) -> dict[str, ReferenceEntry]:
    """The table in the package, or an empty one if it is not there.

    The package carries one since Aufgabe 400 (Auftrag 208.3, Frage 6).

    Missing is not an error: the program has to run from a source checkout
    that never generated it, and the pipeline simply loses step 2b then -
    exactly the position everyone was in before this existed.

    A *corrupt* table is a different matter and raises, because silently
    classifying nothing looks identical to a working program with an
    unlucky archive. So does a table of another format - a table of
    format 1 included (Bericht 396, B6). What the program does with the
    error is the caller's business: the pipeline goes on without the
    table (run_pipeline), the start says so (table_damage).
    """
    if path is not None:
        if not path.is_file():
            return {}
        return _parse(path.read_bytes())

    packaged = _packaged()
    if not packaged.is_file():
        return {}
    return _parse(packaged.read_bytes())


def table_damage(path: Path | None = None) -> str | None:
    """Why the package's table - or `path` - cannot be used, or None.

    None as well when there is no table: missing is no damage. Reads and
    parses the whole table, about 45 ms on the development machine
    (Aufgabe 401) - cheap enough for the worker of every start, which has
    to say so even when it classifies nothing (ui/rescan.py). What a run
    does with a damaged table is the pipeline's (run_pipeline: without it)."""
    try:
        load_table(path)
    except ReferenceFormatError as broken:
        return str(broken)
    return None


def table_checksum(path: Path | None = None) -> str:
    """N3: the sha256 of the table's bytes - the package's, or `path`'s -
    or "" when there is none. Over the bytes, not the parsed entries: it
    only has to tell one table from another, and it must not fail where
    load_table would - a damaged table gets a checksum like any other, so
    that it makes the start classify once and not at every start
    (Aufgabe 401)."""
    source = path if path is not None else _packaged()
    if not source.is_file():
        return ""
    return hashlib.sha256(source.read_bytes()).hexdigest()
