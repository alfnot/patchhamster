"""Four-step classification pipeline (Vorschlag Abschnitt 4, Arbeitspaket 4).

1. File itself lives in a presorted tree -> Oberkategorie from its own
   folder, confidence hoch, herkunft "vorsortiert (<tree>)".
2. Otherwise, normalized-hash match against a presorted file -> category
   carried over, Oberkategorie and Unterkategorie (Weg Wb, Etappe C,
   Aufgabe 391). hoch if both trees agree on the Oberkategorie, mittel if
   only one tree matched or the trees disagree. One row per distinct
   presorted folder found - Oberkategorie, Unterkategorie and the source's
   third level, which goes into a column of its own (B1, Auftrag 204.5 F4)
   so the row can find its Begriff.
2b. Otherwise, the same question asked of the reference table in the
   package (categorize/reference.py, Form S2 since Aufgabe 400). Only
   reached when step 2 found nothing, so it is invisible to anyone who
   owns the archive - and it is the whole classification for anyone who
   does not. One row per (Oberkategorie, Begriff, Feinbegriff) the table
   names, the Begriff in the column `unterkategorie`, the Feinbegriff in a
   column of its own (Auftrag 208.3, Frage 3; 209.2, Frage 4); no bare
   Oberkategorie beside one with a Begriff (rule S4 of Bericht 391). hoch
   if the table names one Oberkategorie and both collections, as in step
   2. The folder tags the table carries come along, with a herkunft of
   their own (provenance.REFERENCE_TAG; 208.3, Frage 4). A damaged table
   answers nothing and stops nothing (Aufgabe 401): the run goes on
   without it and its stats say why (`reference_damage`).
3. Otherwise, filename/module-signature heuristic -> confidence niedrig.
   No Unterkategorie, except from the ARP synthesizer rule (`Synth` >
   `ARP`, heuristic.py). The module signature comes from the Merkmale the
   index stored when it read the file, not from the file (Aufgabe 421,
   Befund B68): a folder with `rescan` off that is missing - an unplugged
   drive - is not read, its rows stay, and opening their files made every
   one of them "undetermined" while the stamp said the rules were applied.
   Only a row without stored Merkmale, from an index older than them, still
   has its file opened; one that cannot be opened keeps the automatic rows
   it had.
4. Files matching none of the above get no assignment at all (left
   undetermined, not force-guessed).

Reindexing (Vorschlag Abschnitt 4): re-running this deletes and rebuilds
every manual=0 row; manual=1 rows (Auftrag Abschnitt 11.1 user corrections)
are never touched by clear_automatic_assignments().

**Tags** (Auftrag Abschnitt 16) run alongside, on their own axis: a file can
carry tags while its category stays undetermined, and vice versa. They are
assigned in two passes, not one - names first, then carried across
normalized-hash twins exactly the way step 2 carries categories. Since
Aufgabe 384 the "names" of the first pass are two different things: a
presorted folder's tags come from the Begriffe table
(categorize/begriffe.py, keyed by tree, folder and third level), a
filename's from its words (tags.py).

That second pass was missing until 2026-08-08, and it was an omission
rather than a decision: tags reached only 10.5% of the archive (5336 files)
while the same hash equivalence had been carrying categories since
Arbeitspaket 4. Measured against the existing index, propagation adds 4097
files and 4973 assignments, taking coverage to 18.6%.
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from g1patchhamster.categorize.begriffe import folder_tags
from g1patchhamster.categorize.heuristic import (
    guess_from_features,
    guess_from_filename,
    guess_from_filename_with_unterkategorie,
    guess_from_module_signature,
)
from g1patchhamster.categorize.reference import (
    ReferenceEntry,
    ReferenceFormatError,
    load_table,
    table_checksum,
)
from g1patchhamster.categorize.tags import HERKUNFT_HASH, HERKUNFT_ORDNER, tags_for_file
from g1patchhamster.categorize.taxonomy import oberkategorie_for_tree_category
from g1patchhamster.index.build import Progress
from g1patchhamster.index.classify import unterkategorie_for
from g1patchhamster.index.db import (
    META_CLASSIFICATION_FORMAT,
    META_REFERENCE_TABLE,
    clear_automatic_assignments,
    clear_automatic_tags,
    insert_assignment,
    insert_tag,
    set_meta,
)
from g1patchhamster import provenance
from g1patchhamster.modules.extract import extract_modules
from g1patchhamster.modules.features import decode as decode_features
from g1patchhamster.modules.properties import compute_properties
from g1patchhamster.parser.scan import parse_patch_bytes, parse_patch_file

# Re-exported under the old names so the call sites below read as they
# did; the values are the English identifiers now (g1patchhamster/provenance.py).
HERKUNFT_HASH_BOTH = provenance.HASH_BOTH_TREES
HERKUNFT_HASH_ONE = provenance.HASH_ONE_TREE
HERKUNFT_HEURISTIK_NAME = provenance.HEURISTIC_FILENAME
HERKUNFT_HEURISTIK_MODUL = provenance.HEURISTIC_MODULES

#: Version of the rules an index was classified by. Every run stores it
#: (index/db.META_CLASSIFICATION_FORMAT), and the startup rescan
#: (ui/rescan.py) classifies once more when the stored value differs - the
#: files did not change, so nothing else would notice that the rules did.
#: Raise it with every change here or in heuristic.py, taxonomy.py,
#: tags.py or the tags of begriffe.py that gives an unchanged file other
#: rows. (Its Begriffe do not count: they are derived when rows load.)
#: "1" is the unstamped state before Aufgabe 380; "2": no Oberkategorie
#: Arp, the ARP synthesizer rule, the tag "arpeggio"; "3" (Aufgabe 384):
#: the tags of the first release - folder tags from the Begriffe table,
#: 24 + "arpeggio" (tags.py). Categories are unchanged by "3". "4"
#: (Aufgabe 391, Etappe C): step 2 carries the Unterkategorie and the
#: source's third level, one row per folder. Oberkategorien and tags are
#: unchanged by "4". "5" (Aufgabe 400): step 2b reads the table in Form
#: S2 and writes Begriff and Feinbegriff, one row per (Oberkategorie,
#: Begriff, Feinbegriff), and the table's folder tags. Steps 1, 2 and 3
#: are unchanged by "5". "6" (Aufgabe 442): the tag "soft-attack" at the
#: two folders `Synth/SynthLessAttack01` and `02` of begriffe.py, at their
#: twins and, through the table regenerated with it, at a step 2b file.
#: Categories and every other tag are unchanged by "6". A different table
#: without a change of rules is noticed by its own stamp
#: (index/db.META_REFERENCE_TABLE).
CLASSIFICATION_FORMAT = "6"


@dataclass
class FileRow:
    id: int
    path: str
    tree: str | None
    category: str | None
    ok: bool
    subcategory: str | None = None
    #: files.third_level (Aufgabe 383) - part of the key of a
    #: CategoriesArchive folder in the Begriffe table.
    third_level: str | None = None


def _herkunft_vorsortiert(tree: str) -> str:
    return provenance.presorted(tree)


def build_tree_classification(rows: list[FileRow]) -> dict[int, str]:
    """Step 1 result: file_id -> Oberkategorie, for files classified purely
    by their own presorted-tree location."""
    result = {}
    for row in rows:
        if row.tree is None:
            continue
        ober = oberkategorie_for_tree_category(row.tree, row.category)
        if ober is not None:
            result[row.id] = ober
    return result


#: One presorted folder a file's content was found in: tree,
#: Oberkategorie, Unterkategorie, third level - what a step 2 row carries.
Source = tuple[str, str, str | None, str | None]


def build_hash_index(rows: list[FileRow], hashes: dict[int, str], tree_classification: dict[int, str]) -> dict[str, set[Source]]:
    """normalized_hash -> set of (tree, oberkategorie, unterkategorie,
    third level) among tree-classified files - the folder as step 1 names
    it, and the third level as files.third_level holds it."""
    index: dict[str, set[Source]] = defaultdict(set)
    for row in rows:
        if row.id not in tree_classification:
            continue
        h = hashes[row.id]
        index[h].add((row.tree, tree_classification[row.id],
                      unterkategorie_for(row.tree, row.category, row.subcategory), row.third_level))
    return index


def carried_rows(sources: set[Source]) -> list[tuple[str, str | None, str | None]]:
    """The (oberkategorie, unterkategorie, third level) rows step 2 writes
    for one file, from the folders its twins sit in (Aufgabe 391).

    One row per distinct folder: twins in two folders give two rows, as
    twins under two Oberkategorien always did. A twin without an
    Unterkategorie adds a row only where no twin under the same
    Oberkategorie has one - a bare Oberkategorie says nothing the other row
    does not. Sorted, so a run writes them in the same order every time; a
    set's order changes from one process to the next, and the list sorts by
    the first category in row order."""
    named = {ober for _tree, ober, unter, _level in sources if unter}
    return sorted(
        {(ober, unter, level) for _tree, ober, unter, level in sources
         if unter or ober not in named},
        key=lambda row: (row[0], row[1] or "", row[2] or ""),
    )


# Same three levels categories use, so one ordering serves both axes.
_CONFIDENCE_RANK = {provenance.CONFIDENCE_LOW: 1, provenance.CONFIDENCE_MEDIUM: 2,
                    provenance.CONFIDENCE_HIGH: 3}


def build_tag_hash_index(
    rows: list[FileRow],
    hashes: dict[int, str | None],
    name_tags: dict[int, list[tuple[str, str, str]]],
) -> dict[str, dict[str, str]]:
    """normalized_hash -> {tag: strongest confidence seen for it}.

    Only the confidence is carried, not the herkunft: once a tag travels to
    a different file, "Ordnername (vorsortiert)" would be a lie about that
    file's own folder. What is true of it is that a byte-identical twin
    carried the tag, which is what HERKUNFT_HASH says.
    """
    index: dict[str, dict[str, str]] = defaultdict(dict)
    for row in rows:
        found = name_tags.get(row.id)
        digest = hashes.get(row.id)
        if not found or digest is None:
            continue
        bucket = index[digest]
        for tag, confidence, _herkunft in found:
            known = bucket.get(tag)
            if known is None or _CONFIDENCE_RANK[confidence] > _CONFIDENCE_RANK[known]:
                bucket[tag] = confidence
    return index


def resolve_tags(
    own: list[tuple[str, str, str]],
    from_hash: dict[str, str],
) -> list[tuple[str, str, str]]:
    """Merge a file's own name-derived tags with those of its hash twins.

    The stronger confidence wins wherever it comes from; on a tie the file's
    own evidence keeps the row, being the more direct statement. So a twin
    sitting in a folder called `PadSweepMellow` does upgrade a `mellow` this
    file had only guessed from its own filename - and a file whose own
    folder already said `mellow` is not rewritten to "Hash-Treffer" just
    because a twin says the same thing.

    Note `from_hash` includes this file's own contribution, since it shares
    the hash bucket. The tie rule is what makes that harmless.
    """
    merged: dict[str, tuple[str, str]] = {tag: (conf, herk) for tag, conf, herk in own}
    for tag, confidence in from_hash.items():
        current = merged.get(tag)
        if current is None or _CONFIDENCE_RANK[confidence] > _CONFIDENCE_RANK[current[0]]:
            merged[tag] = (confidence, HERKUNFT_HASH)
    return [(tag, conf, herk) for tag, (conf, herk) in sorted(merged.items())]


def reference_rows(entry: ReferenceEntry) -> tuple[str, list[tuple[str, str | None, str | None]]]:
    """The confidence and the (oberkategorie, Begriff, Feinbegriff) rows
    step 2b writes for one file, from its entry in the reference table.

    Confidence as in step 2: hoch when the table names one Oberkategorie
    and both collections, otherwise mittel - over every pair, bare ones
    included. Rows: one per (Oberkategorie, Begriff), and per Feinbegriff
    where the pair lists any (Auftrag 209.2, Frage 1: M-B); a pair without
    a Begriff adds a row only where no pair under the same Oberkategorie
    has one (rule S4 of Bericht 391, as carried_rows does for step 2;
    Auftrag 208.3, Frage 2). Sorted, for the reason carried_rows gives."""
    trees_seen = {mark for pair in entry.pairs for mark in pair.trees}
    obers_seen = {pair.oberkategorie for pair in entry.pairs}
    confidence = (
        provenance.CONFIDENCE_HIGH
        if len(obers_seen) == 1 and len(trees_seen) == 2
        else provenance.CONFIDENCE_MEDIUM
    )
    named = {pair.oberkategorie for pair in entry.pairs if pair.begriff}
    rows: set[tuple[str, str | None, str | None]] = set()
    for pair in entry.pairs:
        if pair.begriff or pair.oberkategorie not in named:
            rows |= ({(pair.oberkategorie, pair.begriff, fein) for fein in pair.feinbegriffe}
                     or {(pair.oberkategorie, pair.begriff, None)})
    return confidence, sorted(rows, key=lambda row: (row[0], row[1] or "", row[2] or ""))


def with_reference_tags(
    assigned: list[tuple[str, str, str]], table_tags: tuple[str, ...],
) -> list[tuple[str, str, str]]:
    """A step 2b file's own tags, with the folder tags its table entry
    carries (Auftrag 204.5 F7; 208.3, Frage 4).

    At the confidence of a folder tag (hoch), as a twin in a sorted tree
    would have carried it (HASH_TRANSFER takes the strongest confidence it
    saw); the herkunft says it came from the table. The rule of
    resolve_tags: the stronger confidence wins, on a tie the file's own
    evidence keeps the row - so a tag the file had only guessed from its
    name is upgraded, nothing else is touched."""
    merged = {tag: (conf, herk) for tag, conf, herk in assigned}
    for tag in table_tags:
        current = merged.get(tag)
        if current is None or _CONFIDENCE_RANK[provenance.CONFIDENCE_HIGH] > _CONFIDENCE_RANK[current[0]]:
            merged[tag] = (provenance.CONFIDENCE_HIGH, provenance.REFERENCE_TAG)
    return [(tag, conf, herk) for tag, (conf, herk) in sorted(merged.items())]


def previous_assignments(conn: sqlite3.Connection, file_ids: list[int]) -> dict[int, list[dict]]:
    """The automatic (manual=0) category rows of these files, as
    insert_assignment takes them - what a row keeps when step 3 cannot open
    its file (Aufgabe 421)."""
    kept: dict[int, list[dict]] = defaultdict(list)
    for start in range(0, len(file_ids), 500):
        chunk = file_ids[start:start + 500]
        for file_id, ober, unter, confidence, herkunft, level, fein in conn.execute(
            "SELECT file_id, oberkategorie, unterkategorie, confidence, herkunft, third_level, feinbegriff "
            f"FROM category_assignments WHERE manual = 0 AND file_id IN ({','.join('?' * len(chunk))}) "
            "ORDER BY id",
            chunk,
        ):
            kept[file_id].append({"oberkategorie": ober, "unterkategorie": unter, "confidence": confidence,
                                  "herkunft": herkunft, "third_level": level, "feinbegriff": fein})
    return kept


def run_pipeline(
    conn: sqlite3.Connection,
    progress: Callable[[int, int], None] | None = None,
) -> dict:
    """Populate category_assignments for every file. Returns stats dict.

    `progress(done, total)` counts the readable rows - the ones this
    classifies; the unreadable are skipped and not counted. At most
    index/build.PROGRESS_STEPS calls, none below PROGRESS_FLOOR rows, the
    same as the reading before it (Aufgabe 404; Bericht 402, G.1 Frage 3).
    """
    cur = conn.execute(
        "SELECT id, path, tree, category, ok, normalized_hash, subcategory, third_level, features FROM files"
    )
    db_rows = cur.fetchall()
    rows = [
        FileRow(id=r[0], path=r[1], tree=r[2], category=r[3], ok=bool(r[4]), subcategory=r[6],
                third_level=r[7])
        for r in db_rows
    ]
    hashes = {r[0]: r[5] for r in db_rows}
    # NULL: never measured, an index from before the column (db.SCHEMA).
    measured = {r[0]: decode_features(r[8]) for r in db_rows}

    tree_classification = build_tree_classification(rows)
    hash_index = build_hash_index(rows, hashes, tree_classification)

    # Tags, pass one: what each file's own folder and filename say. Done
    # before the main loop because pass two needs every file's result
    # before it can carry anything anywhere. The folder's tags are looked
    # up, not read off its name (Aufgabe 384, see begriffe.py).
    name_tags: dict[int, list[tuple[str, str, str]]] = {}
    for row in rows:
        if not row.ok:
            continue
        found = tags_for_file(
            folder_tags(row.tree, row.category, row.subcategory, row.third_level),
            Path(row.path).stem,
        )
        if found:
            name_tags[row.id] = found
    tag_hash_index = build_tag_hash_index(rows, hashes, name_tags)

    # Loaded once, outside the loop, from the package rather than per row
    # (Form S2 since Aufgabe 400). Its checksum goes into the index with
    # the rows it made (N3, index/db.META_REFERENCE_TABLE) - a damaged
    # table's too, so that it is classified without once and not at every
    # start (Aufgabe 401).
    #
    # Damaged - another format, broken gzip or JSON, entries out of shape
    # - stops nothing (Bericht 396, O7, as the Auftraggeber decided it:
    # Bericht 400, G.1 Frage 1, (b)). Step 2b then has nothing to answer
    # with, steps 1, 2 and the heuristic work as always, nothing is deleted
    # or rewritten, and the reason goes into the stats so that whoever
    # runs this can say so plainly: classifying without the table in
    # silence is still the thing to avoid (reference.load_table).
    try:
        reference, reference_damage = load_table(), None
    except ReferenceFormatError as broken:
        reference, reference_damage = {}, str(broken)
    reference_stamp = table_checksum()

    # The rows without Merkmale are the only ones step 3 still opens a file
    # for. Should it be gone - the folder missing - the row keeps what it
    # had rather than turning "undetermined": taken before they are cleared.
    # Usually none: every read since 2026-08-08 (Auftrag 18.3) stores them.
    unmeasured = [row.id for row in rows if row.ok and measured[row.id] is None]
    before = previous_assignments(conn, unmeasured)

    clear_automatic_assignments(conn)
    clear_automatic_tags(conn)

    stats = {"step1": 0, "step2_both": 0, "step2_one": 0, "step2_conflict_rows": 0,
              "step2b_reference": 0,
              "step3_filename": 0, "step3_module": 0, "undetermined": 0, "unparseable": 0,
              # Rows without Merkmale whose file could not be opened: they
              # kept their earlier rows (Aufgabe 421).
              "step3_kept": 0,
              "tags_folder": 0, "tags_filename": 0, "tags_hash": 0, "tags_reference": 0,
              "files_with_tags": 0,
              # None, or why the package's table was not used. Not a count:
              # the one entry here that says what happened rather than how
              # often.
              "reference_damage": reference_damage}

    _tag_stat = {HERKUNFT_ORDNER: "tags_folder", HERKUNFT_HASH: "tags_hash",
                 provenance.REFERENCE_TAG: "tags_reference"}

    counter = Progress(sum(1 for row in rows if row.ok), progress)
    for row in rows:
        if not row.ok:
            stats["unparseable"] += 1
            continue
        counter.tick()

        # Tags are independent of the category pipeline below: a file can
        # carry tags while its category stays undetermined, and vice versa.
        digest = hashes.get(row.id)
        assigned_tags = resolve_tags(
            name_tags.get(row.id, []),
            tag_hash_index.get(digest, {}) if digest is not None else {},
        )
        # The table's entry, where step 2b is the step that answers: no
        # own presorted folder, no twin in one. Looked up before the tags
        # are written, because its folder tags go with them.
        table_entry = (
            reference.get(digest)
            if row.id not in tree_classification and not hash_index.get(digest)
            else None
        )
        if table_entry is not None and not table_entry.pairs:
            table_entry = None
        if table_entry is not None:
            assigned_tags = with_reference_tags(assigned_tags, table_entry.tags)
        for tag, confidence, herkunft in assigned_tags:
            insert_tag(conn, file_id=row.id, tag=tag, confidence=confidence, herkunft=herkunft)
            stats[_tag_stat.get(herkunft, "tags_filename")] += 1
        if assigned_tags:
            stats["files_with_tags"] += 1

        if row.id in tree_classification:
            ober = tree_classification[row.id]
            insert_assignment(
                conn, file_id=row.id, oberkategorie=ober,
                unterkategorie=unterkategorie_for(row.tree, row.category, row.subcategory),
                confidence=provenance.CONFIDENCE_HIGH, herkunft=_herkunft_vorsortiert(row.tree),
            )
            stats["step1"] += 1
            continue

        hash_matches = hash_index.get(hashes[row.id])
        if hash_matches:
            trees_seen = {source[0] for source in hash_matches}
            obers_seen = {source[1] for source in hash_matches}
            # Confidence and herkunft are decided on the Oberkategorien, as
            # before Etappe C, and hold for every row of the file: twins in
            # two folders under one Oberkategorie are agreement on it, not
            # a conflict.
            if len(obers_seen) == 1 and len(trees_seen) == 2:
                confidence, herkunft = provenance.CONFIDENCE_HIGH, HERKUNFT_HASH_BOTH
            else:
                confidence, herkunft = provenance.CONFIDENCE_MEDIUM, HERKUNFT_HASH_ONE
            written = carried_rows(hash_matches)
            for ober, unter, level in written:
                insert_assignment(
                    conn, file_id=row.id, oberkategorie=ober, unterkategorie=unter,
                    confidence=confidence, herkunft=herkunft, third_level=level,
                )
            if herkunft == HERKUNFT_HASH_BOTH:
                stats["step2_both"] += 1
            elif len(obers_seen) == 1:
                stats["step2_one"] += 1
            else:
                stats["step2_conflict_rows"] += len(written)
            continue

        # Step 2b: the same question as step 2, asked of the reference
        # table in the package instead of the user's own files. Only
        # reached when step 2 found nothing, so a user who owns the archive
        # never notices it - their own copy answered first, and it is the
        # better answer because they can go and look at it.
        if table_entry is not None:
            # Same rule as step 2: both collections agreeing is the strong
            # case. The confidence carries that here rather than a second
            # herkunft value - "hoch · Referenztabelle" says it.
            confidence, written = reference_rows(table_entry)
            for ober, begriff, fein in written:
                insert_assignment(
                    conn, file_id=row.id, oberkategorie=ober, unterkategorie=begriff,
                    confidence=confidence, herkunft=provenance.HASH_REFERENCE,
                    feinbegriff=fein,
                )
            stats["step2b_reference"] += 1
            continue

        stem = Path(row.path).stem
        # The name can carry an Unterkategorie too, but only for the ARP
        # synthesizer rule (heuristic.py); every other guess has none.
        named = guess_from_filename_with_unterkategorie(stem)
        guess, unter = named if named is not None else (None, None)
        herkunft = HERKUNFT_HEURISTIK_NAME
        if guess is None and measured[row.id] is not None:
            guess = guess_from_features(measured[row.id])
            herkunft = HERKUNFT_HEURISTIK_MODUL
        elif guess is None:
            try:
                raw = Path(row.path).read_bytes()
            except OSError:
                for kept in before.get(row.id, ()):
                    insert_assignment(conn, file_id=row.id, **kept)
                stats["step3_kept"] += 1
                continue
            patch = extract_modules(parse_patch_bytes(Path(row.path), raw))
            guess = guess_from_module_signature(compute_properties(patch))
            herkunft = HERKUNFT_HEURISTIK_MODUL
        if guess is not None:
            insert_assignment(
                conn, file_id=row.id, oberkategorie=guess, unterkategorie=unter,
                confidence=provenance.CONFIDENCE_LOW, herkunft=herkunft,
            )
            stats["step3_filename" if herkunft == HERKUNFT_HEURISTIK_NAME else "step3_module"] += 1
        else:
            stats["undetermined"] += 1

    # In the same transaction as the rows it describes. Also when a file
    # could not be opened: step 3 did not need it, or the row kept its rows
    # (`step3_kept`) - a missing folder holds back no stamp (Aufgabe 421,
    # as for the structure vectors in ui/rescan.py).
    set_meta(conn, META_CLASSIFICATION_FORMAT, CLASSIFICATION_FORMAT)
    set_meta(conn, META_REFERENCE_TABLE, reference_stamp)
    conn.commit()
    return stats


def measure_heuristic_accuracy(conn: sqlite3.Connection) -> dict[str, tuple[int, int]]:
    """Auftrag Abschnitt 10, 'Der eigentliche Gewinn': apply the heuristic
    to the presorted files as if their category were unknown, compare
    against the tree-derived ground truth. Returns
    {oberkategorie: (hits, total)}."""
    cur = conn.execute("SELECT id, path, tree, category, ok FROM files WHERE tree IS NOT NULL AND ok = 1")
    rows = [FileRow(id=r[0], path=r[1], tree=r[2], category=r[3], ok=bool(r[4])) for r in cur.fetchall()]

    per_category: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # [hits, total]
    for row in rows:
        truth = oberkategorie_for_tree_category(row.tree, row.category)
        if truth is None:
            continue  # Auftrag 12.2 Eigenschaft-Ordner, no ground truth to measure against

        stem = Path(row.path).stem
        guess = guess_from_filename(stem)
        if guess is None:
            result = parse_patch_file(Path(row.path))
            patch = extract_modules(result)
            props = compute_properties(patch)
            guess = guess_from_module_signature(props)

        per_category[truth][1] += 1
        if guess == truth:
            per_category[truth][0] += 1

    return {cat: (hits, total) for cat, (hits, total) in per_category.items()}
