"""SQLite schema for the file index (Vorschlag Abschnitt 6, Arbeitspaket 2)
and the category-assignment table (Auftrag Abschnitt 11.1, Arbeitspaket 4).

Separate data store, never touches the archive (Auftrag Abschnitt 4).
"""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from g1patchhamster import provenance
from g1patchhamster.categorize.begriffe import MYPATCHES, shown_entry
from g1patchhamster.livedata import guard_db
from g1patchhamster.protection import guard_write

_SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    collection TEXT NOT NULL,
    tree TEXT,
    category TEXT,
    subcategory TEXT,
    -- CategoriesArchive only: the folder below the subcategory, NULL
    -- where there is none (index/classify.third_level). Its own column
    -- rather than folded into subcategory, which the category rows are
    -- made from and which therefore keeps meaning the second level.
    third_level TEXT,
    ok INTEGER NOT NULL,
    format_family TEXT,
    error TEXT,
    raw_hash TEXT NOT NULL,
    normalized_hash TEXT NOT NULL,
    -- Structural fingerprint for similarity search: module-class and
    -- cable-class histogram as JSON (modules/similarity.py). Stored rather
    -- than computed on demand because a similarity query has to score all
    -- 50681 patches, unlike the list's fingerprint strip which only needs
    -- the visible rows. Measured: 27 MB for the whole archive, 0.3 s to
    -- load and parse, against 4-31 s to recompute depending on cache.
    structure_vector TEXT,
    -- Filterable Merkmale (Auftrag 18.3), comma-joined keys. Stored for
    -- the same reason as structure_vector: a filter has to judge all 50681
    -- rows, so it cannot parse on demand. Empty string means "measured,
    -- none apply"; NULL means "never measured" (an older index).
    features TEXT,
    -- Distinct module names, lower-cased and comma-joined, for `modul:`
    -- searches. Stored because a search has to judge all 50681 rows.
    -- Measured: 117 characters per patch, about 5.6 MB for the archive.
    module_names TEXT
);
CREATE INDEX IF NOT EXISTS idx_files_raw_hash ON files(raw_hash);
CREATE INDEX IF NOT EXISTS idx_files_norm_hash ON files(normalized_hash);
CREATE INDEX IF NOT EXISTS idx_files_tree ON files(tree, category);

-- Auftrag 11.1: a patch has *n* category assignments, not one. Herkunft is
-- mandatory (not decoration) - a tree-membership label and a filename
-- guess must never look equally reliable in the UI. The pipeline deletes and
-- regenerates all manual=0 rows and never touches manual=1 rows (Vorschlag
-- Abschnitt 4, "Reindexierung und manuelle Korrekturen"). The manual=1 rows
-- are not where a correction lives, though: they are derived from
-- manual_corrections below, go with their file when it vanishes, and are
-- put back by attach_corrections at the end of every read.
CREATE TABLE IF NOT EXISTS category_assignments (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES files(id),
    oberkategorie TEXT NOT NULL,
    unterkategorie TEXT,
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    herkunft TEXT NOT NULL,
    manual INTEGER NOT NULL DEFAULT 0,
    -- Step 2 only (Etappe C, Aufgabe 391): the third level of the
    -- presorted file the row was carried from, NULL where it had none.
    -- A carried row's Begriff depends on it, and the file the row sits on
    -- has a third level of its own, or none. Every other row leaves it
    -- NULL: step 1 finds its Begriff by files.third_level.
    third_level TEXT,
    -- Step 2b (Aufgabe 400; Auftrag 209.2, Frage 4): the Feinbegriff
    -- the reference table gave the row, NULL where it gave none. Step 1
    -- and step 2 rows leave it NULL - theirs is derived from the folder
    -- when rows load (categorize/begriffe.feinbegriff_for), like the
    -- Begriff. A column of its own rather than third_level, so that one
    -- column does not mean two things depending on the herkunft. A row
    -- made by hand (manual=1) stores its own here as well, and its Begriff
    -- in unterkategorie (Aufgabe 444).
    feinbegriff TEXT
);
CREATE INDEX IF NOT EXISTS idx_assignments_file ON category_assignments(file_id);
CREATE INDEX IF NOT EXISTS idx_assignments_ober ON category_assignments(oberkategorie);

-- Tags: flat sonic-character markers, orthogonal to the category hierarchy
-- (decided 2026-08-07). Deliberately its own table rather than a column on
-- category_assignments: a tag has neither an Oberkategorie nor an
-- Unterkategorie, so it would leave both NOT NULL columns meaningless.
-- Confidence and Herkunft are carried for the same reason as Auftrag 11.1
-- gives for categories - a tag read off a curated folder name is stronger
-- evidence than one guessed from a filename, and the UI must be able to
-- show that difference. The pipeline replaces only manual=0 rows; the
-- manual=1 rows are derived, as for categories.
CREATE TABLE IF NOT EXISTS tag_assignments (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES files(id),
    tag TEXT NOT NULL,
    confidence TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    herkunft TEXT NOT NULL,
    manual INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_tags_file ON tag_assignments(file_id);
CREATE INDEX IF NOT EXISTS idx_tags_tag ON tag_assignments(tag);

-- The manual corrections themselves: the table `manual_corrections`, in
-- _CORRECTIONS_TABLE below - a statement of its own because an index of
-- an older form is rebuilt into it (_migrate_corrections).

{corrections}

-- The user's own categories (Etappe I, Aufgabe 489; decision (5) of
-- 2026-10-17 on Bericht 488, M-b): the Begriffe of the Oberkategorie
-- MyPatches ("Eigene Kategorien"), each once, also those no patch carries
-- yet - an empty one cannot live in manual_corrections, whose entries are
-- assignments. The assignments themselves stand in manual_corrections like
-- every category by hand: kind 'category', value 'MyPatches', the name as
-- unterkategorie. Both are written together, in one transaction
-- (add_user_category, rename_user_category, delete_user_category). A table
-- of its own and no migration: CREATE TABLE IF NOT EXISTS gives an older
-- index an empty one at its next open. Its name does not begin with
-- "manual_corrections" - tests/test_manual_corrections.py counts the
-- tables that do (Bericht 488, B13). Unique by the name as written; that
-- two names may not differ in their case alone (decision (14)) is
-- ui/edits.user_category_name's to see to - SQLite's NOCASE folds ASCII
-- only.
CREATE TABLE IF NOT EXISTS user_categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    created TEXT NOT NULL
);

-- Small facts about the index itself, not about any file in it. Currently
-- one: the fingerprint of the own-patches folder as it was when last
-- read, so a start can tell in ~2 ms whether re-reading is needed at all.
-- Kept here rather than in the user settings on purpose - it describes
-- this index, so deleting the index has to forget it too, or the next
-- start would decide "unchanged" against a table that no longer holds
-- those rows.
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

#: The manual corrections themselves (Auftrag Abschnitt 196, Weg W2). One
#: entry per kind, value, Unterkategorie, Feinbegriff and path: a correction
#: that holds for three byte-identical copies has three entries, and from
#: then on they are independent (Entscheid 10). Deliberately no file_id - a
#: file id is handed out again when its file vanishes, and a table that
#: knows no ids cannot pass a correction to whoever inherits one (the fault
#: behind fd15dd8). A correction is found by its path first and by raw_hash
#: second (Entscheid 1 and 2); an entry that finds neither stays, "ohne
#: Datei" (Entscheid 3).
#:
#: **For a category `value` is the Oberkategorie, `unterkategorie` the
#: Begriff and `feinbegriff` the step below it** (Etappe H, Aufgabe 444;
#: decisions of 2026-10-11 on Bericht 438, Fragen 1 and 8) - the words of
#: categorize/begriffe.VOCABULARY, not a folder name. Both are '' for
#: "none", never NULL (Entscheid 15): SQLite counts two NULLs as different
#: under UNIQUE, so NULL would let INSERT OR IGNORE write the same
#: correction twice. The derived category row gets NULL back. A tag leaves
#: both ''.
#:
#: **kind 'author' is an author set by hand** (Etappe H4, Aufgabe 464;
#: decisions of 2026-10-11 on Bericht 438, Frage 4, and of 2026-10-15):
#: `value` is the name, both other columns ''. It holds for its one file
#: and is found **by its path alone** - never by raw_hash, never at a copy
#: or a twin. At most one per path (`set_author`); the UNIQUE rule alone
#: would let two names stand at one path.
#:
#: **kind 'rejected' is an automatic category rejected by hand** (Aufgabe
#: 596; decision (c) of 2026-10-31 on Bericht 594, F-2, and the decisions on
#: Bericht 595, F-1 to F-3): `value`, `unterkategorie` and `feinbegriff` are
#: the entry as the list shows it - Oberkategorie, Begriff, Feinbegriff, ''
#: for none, as for a category -, whatever step of the pipeline brought it
#: (K1). It is found like a category, by path and by content, and holds
#: for every byte-identical copy (D1); no row is derived from it - the
#: automatic rows stay as the pipeline writes them, and the rows of the list
#: leave the rejected ones out (`ui/data.settle`).
#:
#: The table had neither the column `feinbegriff` nor the kind 'author'
#: until Aufgabe 444, nor the kind 'rejected' until Aufgabe 596;
#: `_migrate_corrections` rebuilds an older one.
_CORRECTIONS_TABLE = """CREATE TABLE IF NOT EXISTS manual_corrections (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('category', 'tag', 'author', 'rejected')),
    value TEXT NOT NULL,
    unterkategorie TEXT NOT NULL DEFAULT '',
    feinbegriff TEXT NOT NULL DEFAULT '',
    path TEXT NOT NULL,
    raw_hash TEXT NOT NULL,
    created TEXT NOT NULL,
    UNIQUE (kind, value, unterkategorie, feinbegriff, path)
)"""
_CORRECTIONS_INDEXES = (
    "CREATE INDEX IF NOT EXISTS idx_corrections_hash ON manual_corrections(raw_hash)",
    "CREATE INDEX IF NOT EXISTS idx_corrections_path ON manual_corrections(path)",
)

SCHEMA = _SCHEMA.format(
    corrections=";\n".join((_CORRECTIONS_TABLE, *_CORRECTIONS_INDEXES)) + ";")


#: The version of the form of the index, kept in `PRAGMA user_version`
#: (Aufgabe 574, decision C10 (a) of 2026-10-29 on Bericht 573). Up to 573
#: the index had none - every index of then reads 0 - and an older program
#: opened a newer index without a word (Bericht 573, A3, B-2). **Every
#: future change in `_migrate` counts this up by one**; `open_db` refuses
#: an index with a higher number than this, and gives one with a lower
#: number this number once its migration has gone through.
#:
#: 1 since Aufgabe 574; **2 since Aufgabe 596**: `manual_corrections` takes
#: the kind 'rejected' (`_migrate_corrections`). An older program must not
#: open such an index - it would show every rejected category again and,
#: writing, lose nothing but understand nothing (Bericht 595, A2).
INDEX_VERSION = 2


class IndexTooNew(Exception):
    """The index was written by a newer program (`found` > `INDEX_VERSION`).

    Raised by `open_db` before anything is written to it: an older program
    would sort the derived rows by its older rules and leave entries of a
    kind it does not know lying unseen (Bericht 573, A3)."""

    def __init__(self, path: Path, found: int):
        super().__init__(f"{path}: index version {found}, this program reads up to {INDEX_VERSION}")
        self.path = Path(path)
        self.found = found


def read_index_version(db_path: Path) -> int:
    """`PRAGMA user_version` of an index, read-only, writing nothing."""
    guard_db(db_path)
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def open_db(db_path: Path) -> sqlite3.Connection:
    # Two guards, two different questions. This one asks "may anything at
    # all be written here" and keeps the index out of the archive. The
    # other asks "is the caller the application", and keeps a scratch tool
    # away from the one index the user actually works with - the 2026-08-12
    # incident, see livedata.py. A tool passing its own tmp path never
    # notices it.
    guard_db(db_path)
    # Guarded like every other write in this package, though the path comes
    # from index/location.py and lands in the user's data directory: an
    # index built inside the archive would add files to it, which is the
    # thing Auftrag Abschnitt 4 rules out however well-meant the file is.
    guard_write(db_path.parent).mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    # **Before the schema**: `executescript` and `_migrate` would already
    # write to an index this program does not know (C10 (a)).
    found = conn.execute("PRAGMA user_version").fetchone()[0]
    if found > INDEX_VERSION:
        conn.close()
        raise IndexTooNew(db_path, found)
    conn.executescript(SCHEMA)
    _migrate(conn)
    # After the migration and only then: an open interrupted half-way keeps
    # the old number, and the next one does the whole job again.
    if found < INDEX_VERSION:
        conn.execute(f"PRAGMA user_version = {INDEX_VERSION}")
        conn.commit()
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    """CREATE TABLE IF NOT EXISTS does not add columns to a table that
    already exists, so an index built before the subcategory fix would
    otherwise fail on the next write. ALTER TABLE rather than recreating
    the table: file ids are referenced by category_assignments, including
    any manual=1 rows, which must survive (Auftrag 11.1)."""
    existing = {row[1] for row in conn.execute("PRAGMA table_info(files)")}
    added = False
    if "subcategory" not in existing:
        conn.execute("ALTER TABLE files ADD COLUMN subcategory TEXT")
        added = True
    if "module_names" not in existing:
        conn.execute("ALTER TABLE files ADD COLUMN module_names TEXT")
        added = True
    if "features" not in existing:
        conn.execute("ALTER TABLE files ADD COLUMN features TEXT")
        added = True
    if "structure_vector" not in existing:
        # An index built before this column exists keeps working: the
        # column is NULL everywhere and the similarity search reports that
        # it needs a reindex rather than silently returning nothing.
        conn.execute("ALTER TABLE files ADD COLUMN structure_vector TEXT")
        added = True
    if "third_level" not in existing:
        # NULL everywhere until the startup rescan fills it in from the
        # stored paths (META_THIRD_LEVEL_FORMAT below) - no file is read.
        conn.execute("ALTER TABLE files ADD COLUMN third_level TEXT")
        added = True
    assignment_columns = {row[1] for row in conn.execute("PRAGMA table_info(category_assignments)")}
    if "third_level" not in assignment_columns:
        # NULL everywhere, which is what every row of an index classified
        # before Aufgabe 391 means: no carried row had a third level. The
        # classification stamp (pipeline.CLASSIFICATION_FORMAT) sends the
        # start back to work, and step 2 fills it in.
        conn.execute("ALTER TABLE category_assignments ADD COLUMN third_level TEXT")
        added = True
    if "feinbegriff" not in assignment_columns:
        # NULL everywhere, which is what every row of an index classified
        # before Aufgabe 400 means: no step 2b row had one. The stamps
        # (pipeline.CLASSIFICATION_FORMAT, META_REFERENCE_TABLE) send the
        # start back to work, and step 2b fills it in.
        conn.execute("ALTER TABLE category_assignments ADD COLUMN feinbegriff TEXT")
        added = True
    if added:
        conn.commit()
    _migrate_provenance(conn)
    _migrate_renamed_provenance(conn)
    _migrate_corrections(conn)
    _adopt_manual_rows(conn)


def _migrate_corrections(conn: sqlite3.Connection) -> None:
    """Rebuild `manual_corrections` once, if it is of the form before
    Aufgabe 444 - no column `feinbegriff`, a CHECK that knows no 'author', a
    UNIQUE rule without the Feinbegriff - or of the form before Aufgabe 596,
    a CHECK that knows no 'rejected' (index version 1). Both go in one
    rebuild: an index of before 444 becomes one of today at once.

    **A new table and a copy, not ALTER TABLE**: SQLite can add a column but
    can change neither a CHECK nor a UNIQUE rule (the same reason as in
    `_migrate_provenance`). Every entry is carried over column for column,
    **with its id and its `created`** - the undo history puts entries back
    under their ids (`_restore`) - and gets '' as its Feinbegriff: no entry
    of the old form could name one. (A table that has the column and only
    lacks the kind keeps what the column holds.)

    **One transaction.** An open that is interrupted leaves the old table as
    it was, and the next open does the whole job. The assignment tables are
    not written (Bericht 351, Risiko R4: `test_vorgabe_beta` compares them
    column for column across an open).

    Detected from the stored schema, like `_migrate_provenance`, so an empty
    table of the old form is rebuilt too - and a table of the new form is
    left alone: a second open does nothing here.
    """
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'manual_corrections'"
    ).fetchone()
    if row is None:
        return
    columns = {info[1] for info in conn.execute("PRAGMA table_info(manual_corrections)")}
    if "feinbegriff" in columns and "'rejected'" in (row[0] or ""):
        return
    feinbegriff = "feinbegriff" if "feinbegriff" in columns else "''"
    # DDL does not open a transaction by itself; without BEGIN each of the
    # statements below would stand alone.
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("ALTER TABLE manual_corrections RENAME TO manual_corrections_legacy")
        conn.execute(_CORRECTIONS_TABLE)
        conn.execute(
            "INSERT INTO manual_corrections "
            "(id, kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            f"SELECT id, kind, value, unterkategorie, {feinbegriff}, path, raw_hash, created "
            "FROM manual_corrections_legacy ORDER BY id")
        # The two indexes went to the renamed table and go with it.
        conn.execute("DROP TABLE manual_corrections_legacy")
        for statement in _CORRECTIONS_INDEXES:
            conn.execute(statement)
    except BaseException:
        conn.rollback()
        raise
    conn.commit()


#: The two statements of the adoption, one per assignment table. Kept as
#: data so the order is visible in one place: categories, then tags.
_ADOPT_STATEMENTS = (
    """INSERT OR IGNORE INTO manual_corrections
           (kind, value, unterkategorie, feinbegriff, path, raw_hash, created)
       SELECT 'category', a.oberkategorie, COALESCE(a.unterkategorie, ''),
              COALESCE(a.feinbegriff, ''), f.path, f.raw_hash, ?
       FROM category_assignments a JOIN files f ON f.id = a.file_id
       WHERE a.manual = 1""",
    """INSERT OR IGNORE INTO manual_corrections
           (kind, value, unterkategorie, feinbegriff, path, raw_hash, created)
       SELECT 'tag', t.tag, '', '', f.path, f.raw_hash, ?
       FROM tag_assignments t JOIN files f ON f.id = t.file_id
       WHERE t.manual = 1""",
)


def _adopt_manual_rows(conn: sqlite3.Connection) -> None:
    """Copy every manual=1 row that has no entry yet into manual_corrections.

    **On every open, without a marker** (Bericht 351, Vorschlag Abschnitt
    B.4). It only copies: it deletes nothing and writes neither assignment
    table, and INSERT OR IGNORE against the UNIQUE rule makes a second run
    do nothing. Without a marker it also adopts rows that some other writer
    added - an older version of the program on the same index, or a test
    inserting manual=1 by hand. With a marker those would be deleted as
    baseless at the next attach_corrections.

    **At open and not at the end of a read**, because a read calls
    drop_vanished before it attaches: the rows of a file that vanished
    while the program was closed would be gone before anyone copied them.

    One transaction for both statements. An interrupted adoption leaves
    the table as it was, and the next open does the whole job - nothing can
    be lost, because the source rows are never touched.
    """
    now = _now()
    with conn:
        for statement in _ADOPT_STATEMENTS:
            conn.execute(statement, (now,))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


#: Both assignment tables carry the same two columns and the same CHECK.
_ASSIGNMENT_TABLES = ("category_assignments", "tag_assignments")


#: Herkunft identifiers that were renamed after indexes had already stored
#: them. Old -> new, applied on every open.
#:
#: `presorted_smith_tony` is here because it named the wrong person. The
#: archive folder is `CategoriesArchive_Smith_Tony`, the man is Tony Smyth
#: - his own document in that folder says so - and this project read the
#: folder name as a name for months. The folder keeps its spelling; the
#: person gets his.
RENAMED_PROVENANCE = {
    "presorted_smith_tony": provenance.PRESORTED_TONY_SMYTH,
}


def _migrate_renamed_provenance(conn: sqlite3.Connection) -> None:
    """Carry stored Herkunft values across a rename.

    A plain UPDATE, unlike `_migrate_provenance` below: `herkunft` carries
    no CHECK constraint, so there is nothing here that would force a table
    rebuild. Both assignment tables are covered even though only categories
    can hold this particular value - the next rename might not be so tidy,
    and looking in both costs nothing.

    Manual rows are updated too. A hand-made assignment stores `manual` as
    its Herkunft and is therefore untouched by this, but a rename of some
    other value must not skip them: the rule protecting manual rows is
    "the pipeline never rewrites them", not "their stored words are frozen".
    """
    changed = 0
    for table in _ASSIGNMENT_TABLES:
        for old, new in RENAMED_PROVENANCE.items():
            cur = conn.execute(
                f"UPDATE {table} SET herkunft = ? WHERE herkunft = ?", (new, old)
            )
            changed += cur.rowcount
    if changed:
        conn.commit()


def _migrate_provenance(conn: sqlite3.Connection) -> None:
    """Translate German confidence and Herkunft values to identifiers.

    Auftrag Abschnitt 4 asks for English internal identifiers, and these
    two were the only places that ignored it - which stayed invisible
    until the interface had to speak English as well (see
    g1patchhamster/provenance.py).

    **The tables are rebuilt, not updated in place.** The confidence
    column carries a CHECK constraint naming the German words, and SQLite
    cannot alter a constraint - the only way is a new table and a copy.
    Row ids are carried across unchanged: the whole point of the id
    stability fix was that assignments keep pointing at the right patch.

    Detected from the stored schema rather than from the rows, so an empty
    index created by an older version is migrated too. Doing nothing when
    there is nothing to do is what makes this safe to call on every open.
    """
    for table in _ASSIGNMENT_TABLES:
        row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
        ).fetchone()
        if row is None or "'hoch'" not in (row[0] or ""):
            continue
        _rebuild_assignment_table(conn, table)
    conn.commit()


def _rebuild_assignment_table(conn: sqlite3.Connection, table: str) -> None:
    columns = [info[1] for info in conn.execute(f"PRAGMA table_info({table})")]
    old_rows = conn.execute(
        f"SELECT {', '.join(columns)} FROM {table}"
    ).fetchall()

    conn.execute(f"ALTER TABLE {table} RENAME TO {table}_legacy")
    # The CREATE statements live in SCHEMA and already name the new
    # values; running the whole script recreates this table and leaves
    # every other one alone (CREATE TABLE IF NOT EXISTS).
    conn.executescript(SCHEMA)

    confidence_at = columns.index("confidence")
    herkunft_at = columns.index("herkunft")
    translated = []
    for values in old_rows:
        values = list(values)
        values[confidence_at] = provenance.LEGACY_CONFIDENCE.get(
            values[confidence_at], values[confidence_at]
        )
        values[herkunft_at] = provenance.LEGACY_PROVENANCE.get(
            values[herkunft_at], values[herkunft_at]
        )
        translated.append(values)

    placeholders = ", ".join("?" * len(columns))
    conn.executemany(
        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})", translated
    )
    conn.execute(f"DROP TABLE {table}_legacy")


def upsert_file(conn: sqlite3.Connection, **fields) -> None:
    """Insert a file, or update the one already recorded under that path.

    **The row id must survive a re-read**, because the assignment tables
    point at it by id. Deleting and re-inserting looked equivalent and is
    not: SQLite hands out the lowest free rowid, so after a rebuild the ids
    slide by one for every file that appeared or vanished ahead of them,
    and a manual tag silently follows the id onto a different patch.
    Measured on a three-file folder: a hand-set tag moved from Pad.pch to
    Bass.pch when one file was added before them.

    Keeping the id keeps every assignment of a re-read file on that file,
    automatic or derived. It does not by itself make Auftrag Abschnitt 2's
    promise - manual corrections are permanent - true: a file that vanishes
    loses its row and its assignments. That promise rests on
    manual_corrections, which knows no ids (see attach_corrections).
    """
    columns = (
        "path", "collection", "tree", "category", "subcategory", "third_level",
        "ok", "format_family", "error", "raw_hash", "normalized_hash",
        "structure_vector", "features", "module_names",
    )
    values = [fields.get(name) for name in columns]
    values[columns.index("ok")] = int(fields["ok"])
    assignments = ", ".join(f"{name} = excluded.{name}" for name in columns if name != "path")
    conn.execute(
        f"""INSERT INTO files ({", ".join(columns)})
            VALUES ({", ".join("?" * len(columns))})
            ON CONFLICT(path) DO UPDATE SET {assignments}""",
        values,
    )


def drop_unlisted_collections(conn: sqlite3.Connection, labels: Iterable[str]) -> int:
    """Remove every row whose collection is no longer a listed folder.

    `drop_vanished` answers a different question - which files of a folder
    we just walked have disappeared - and it can only answer it for a
    folder somebody walked. A root that was taken OUT of the list is never
    walked again, so its rows sat in the index forever: reported by the
    Auftraggeber on 2026-08-12 after removing the archive entry and finding
    the count still at 50697.

    Takes the labels of EVERY configured root that is read, not of the
    ones being re-read. The rescan deliberately skips folders with `rescan`
    off (the archive takes minutes), and cleaning by the re-read subset
    would delete the archive's 50681 rows on every startup. Since Aufgabe
    429 an entry without "read" is not among them: its rows go like those
    of a folder taken out of the list (Entscheid D1 of 2026-10-10).

    Assignments go with the files, explicitly, for the same reason as in
    `drop_vanished`: SQLite enforces no foreign keys here. That includes the
    manual=1 rows, which are only derived: the corrections themselves stay
    in manual_corrections and come back when the folder is listed - or
    read - again (Auftrag Abschnitt 196, Entscheid 7).
    """
    keep = list(labels)
    # With no label to keep every row goes - the last read folder was
    # taken out or unticked (Aufgabe 429). Asked without a condition then:
    # `NOT IN (NULL)`, which the empty list used to fall back to, is never
    # true in SQL, and nothing was dropped at all. No caller came here
    # with an empty list until Aufgabe 429 - no run began without a folder
    # to read (ui/rescan.py, `start`).
    where = f"WHERE collection NOT IN ({','.join('?' * len(keep))})" if keep else ""
    gone = [row[0] for row in conn.execute(f"SELECT id FROM files {where}", keep)]
    if not gone:
        return 0
    for table in ("category_assignments", "tag_assignments"):
        conn.executemany(f"DELETE FROM {table} WHERE file_id = ?",
                         ((file_id,) for file_id in gone))
    conn.executemany("DELETE FROM files WHERE id = ?",
                     ((file_id,) for file_id in gone))
    return len(gone)


def rows_per_collection(conn: sqlite3.Connection) -> dict[str, int]:
    """How many rows each collection currently has in the index.

    Needed to tell "this folder has been read and is genuinely empty" from
    "this folder has never been read". The rescan uses it to notice a
    listed collection with nothing behind it - see ui/rescan.py, and the
    incident on 2026-08-14 that made that distinction matter.
    """
    return {
        label: count
        for label, count in conn.execute(
            "SELECT collection, COUNT(*) FROM files GROUP BY collection"
        )
    }


def drop_vanished(
    conn: sqlite3.Connection, collection: str, present: Iterable[str]
) -> int:
    """Remove rows of `collection` whose file is no longer on disk.

    Their assignments go too, and explicitly: the schema declares
    REFERENCES but SQLite enforces foreign keys only under a PRAGMA that
    is off here (verified: `PRAGMA foreign_keys` reads 0), so nothing
    would carry them away by itself. Left behind, they are orphans waiting
    for their id to be handed out again.

    The manual=1 rows go as well. They are derived; the correction itself
    stays in manual_corrections, "ohne Datei" until its path or its content
    turns up again (Auftrag Abschnitt 196, Entscheid 3).
    """
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS present_paths (path TEXT PRIMARY KEY)")
    conn.execute("DELETE FROM present_paths")
    conn.executemany(
        "INSERT OR IGNORE INTO present_paths (path) VALUES (?)", ((p,) for p in present)
    )
    gone = [
        row[0]
        for row in conn.execute(
            "SELECT id FROM files WHERE collection = ? "
            "AND path NOT IN (SELECT path FROM present_paths)",
            (collection,),
        )
    ]
    for table in ("category_assignments", "tag_assignments"):
        conn.executemany(
            f"DELETE FROM {table} WHERE file_id = ?", ((file_id,) for file_id in gone)
        )
    conn.executemany("DELETE FROM files WHERE id = ?", ((file_id,) for file_id in gone))
    return len(gone)


def insert_file(
    conn: sqlite3.Connection,
    *,
    path: str,
    collection: str,
    tree: str | None,
    category: str | None,
    ok: bool,
    format_family: str | None,
    error: str | None,
    raw_hash: str,
    normalized_hash: str,
    subcategory: str | None = None,
    third_level: str | None = None,
    structure_vector: str | None = None,
    features: str | None = None,
    module_names: str | None = None,
) -> None:
    conn.execute(
        """INSERT INTO files
           (path, collection, tree, category, subcategory, third_level, ok, format_family,
            error, raw_hash, normalized_hash, structure_vector, features, module_names)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (path, collection, tree, category, subcategory, third_level, int(ok), format_family,
         error, raw_hash, normalized_hash, structure_vector, features, module_names),
    )


def clear_automatic_assignments(conn: sqlite3.Connection) -> None:
    """Reindexing hook (Vorschlag Abschnitt 4): only manual=0 rows are
    ever replaced. Not yet exercised by a real reindex flow (Arbeitspaket 4
    always starts from an empty table), but the deletion is scoped
    correctly from the start rather than added later under time pressure."""
    conn.execute("DELETE FROM category_assignments WHERE manual = 0")


def clear_automatic_tags(conn: sqlite3.Connection) -> None:
    """Same contract as clear_automatic_assignments: manual=1 rows survive
    the pipeline untouched (Auftrag 11.1, applied to tags by analogy)."""
    conn.execute("DELETE FROM tag_assignments WHERE manual = 0")


def insert_tag(
    conn: sqlite3.Connection,
    *,
    file_id: int,
    tag: str,
    confidence: str,
    herkunft: str,
    manual: bool = False,
) -> None:
    conn.execute(
        """INSERT INTO tag_assignments (file_id, tag, confidence, herkunft, manual)
           VALUES (?, ?, ?, ?, ?)""",
        (file_id, tag, confidence, herkunft, int(manual)),
    )


def insert_assignment(
    conn: sqlite3.Connection,
    *,
    file_id: int,
    oberkategorie: str,
    unterkategorie: str | None,
    confidence: str,
    herkunft: str,
    manual: bool = False,
    third_level: str | None = None,
    feinbegriff: str | None = None,
) -> None:
    conn.execute(
        """INSERT INTO category_assignments
           (file_id, oberkategorie, unterkategorie, confidence, herkunft, manual, third_level,
            feinbegriff)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (file_id, oberkategorie, unterkategorie, confidence, herkunft, int(manual), third_level,
         feinbegriff),
    )


# --- manual corrections (Auftrag Abschnitt 196, Etappe 1) ---------------

KIND_CATEGORY = "category"
KIND_TAG = "tag"
#: An author set by hand (Etappe H4, Aufgabe 464). The table allows the
#: kind since Aufgabe 444. It has rules of its own: found by its path only,
#: never at a copy, no derived row - the list rows read it straight from
#: this table (`ui/data.load_rows`). Written by `set_author`,
#: `remove_author`, `set_authors` and `remove_authors`, put back by
#: `restore_corrections` from an `AuthorState`.
KIND_AUTHOR = "author"

#: An automatic category rejected by hand (Aufgabe 596; `_CORRECTIONS_TABLE`).
#: Found like a category - by path, then by content, at every copy - but
#: with no row to derive: `attach_corrections` hangs it on its files and
#: the rows of the list leave the automatic assignments it names out
#: (`ui/data.settle`). Written by `add_rejection` and `remove_rejection`,
#: put back by `restore_corrections` from a `CorrectionState` of its kind.
KIND_REJECTED = "rejected"

#: The kinds that have an assignment table to derive rows into - the ones
#: the functions for categories and tags may name.
_ATTACHED_KINDS = (KIND_CATEGORY, KIND_TAG)

#: The kinds `attach_corrections` hangs on files by path and by content
#: (rules R1 and R2): those with derived rows and the rejections.
_CONTENT_KINDS = (*_ATTACHED_KINDS, KIND_REJECTED)

#: Every kind - what the list "ohne Datei" (L4) shows and deletes and what
#: the tick of a removed folder deletes (the rejections since Aufgabe 596,
#: decision of 2026-10-31 on Bericht 595, F-5).
_ALL_KINDS = (KIND_CATEGORY, KIND_TAG, KIND_AUTHOR, KIND_REJECTED)


#: The derived rows of one category by hand, for a WHERE: Oberkategorie,
#: Begriff and Feinbegriff as the entry has them ('' for none, where the row
#: has NULL).
_SAME_CATEGORY = ("manual = 1 AND oberkategorie = ? AND COALESCE(unterkategorie, '') = ? "
                  "AND COALESCE(feinbegriff, '') = ?")


def attach_corrections(conn: sqlite3.Connection) -> dict[str, int]:
    """Hang every manual correction on the files it belongs to.

    Called by `index_roots` at the end of every read, before its commit,
    so the start, "Jetzt aktualisieren" and the CLI all pass through here.
    Nothing is committed here; a failed read discards this with the rest.

    Three rules, in this order (Bericht 351, Vorschlag Abschnitt B.2):

    **R1 path.** A file at the stored path carries the correction. If its
    raw_hash differs, the stored one is brought up to date (Entscheid 8) -
    also when a different file now lies there: the code cannot tell
    "edited in place" from "replaced", and that is accepted (Fall (n),
    Entscheid 11). R1 runs for every entry first; only then is it settled
    which content each entry stands for.

    **R2 content.** Every file with the entry's raw_hash carries it too -
    raw, never normalized (Entscheid 2) - with an entry of its own
    (Entscheid 10). If nothing lies at the stored path any more, the entry
    moves to that file instead: it was renamed or moved (Entscheid 1).

    **R3 otherwise** the entry stays, "ohne Datei" (Entscheid 3).

    Then the derived manual=1 rows are brought in line - **changes, not a
    rebuild**. Missing rows are added, rows without an entry are deleted,
    every other row keeps its id. `load_rows` reads categories ORDER BY id
    and the list sorts by the first one, so a rebuild would push a
    correction behind the automatic rows (Bericht 351, Risiko R2). Deleting
    rows without an entry is also what stops an orphan: a row left on a
    file id that was handed out again has no entry at the new file's path.

    A correction is one (kind, value, Unterkategorie, Feinbegriff): two
    categories by hand that differ in the Begriff or in the Feinbegriff
    alone are two corrections, each with its entries and its derived rows
    (Aufgabe 444).

    **An entry of kind 'author' knows R1 alone** (Etappe H4, Aufgabe 464;
    decisions of 2026-10-15, E6, and of 2026-10-11 on Bericht 438, Frage 4
    (4)): a file at its path carries it, and the stored raw_hash is brought
    up to date as for any entry - saved back at the same place it stays
    (Entscheid 8). **R2 never sees it**: it does not move to a file of the
    same content when its own is renamed or moved, it does not come back
    with a content that turns up somewhere else, and no copy gets one.
    There is no row to derive; the list reads it from this table.

    **An entry of kind 'rejected' knows R1, R2 and R3 like a category**
    (Aufgabe 596, decision D1 of 2026-10-31 on Bericht 595, F-3): a copy
    that turns up gets its own entry, a moved file takes it along. **No row
    is derived from it**; the rows of the list read it from this table
    (`rejections_by_path`).
    """
    stats = {"R1 Hash nachgefuehrt": 0, "R2 umgezogen": 0, "R2 Kopie": 0,
             "abgeleitet angelegt": 0, "abgeleitet geloescht": 0}
    for entry_id, path, digest in conn.execute(
            "SELECT id, path, raw_hash FROM manual_corrections WHERE kind = ? ORDER BY id",
            (KIND_AUTHOR,)).fetchall():
        found = conn.execute("SELECT raw_hash FROM files WHERE path = ?", (path,)).fetchone()
        if found is not None and found[0] != digest:
            conn.execute("UPDATE manual_corrections SET raw_hash = ? WHERE id = ?",
                         (found[0], entry_id))
            stats["R1 Hash nachgefuehrt"] += 1
    entry_id, entry_kind, entry_value, entry_sub, entry_fein, entry_path, entry_hash = range(7)
    entries = [
        list(row) for row in conn.execute(
            "SELECT id, kind, value, unterkategorie, feinbegriff, path, raw_hash "
            f"FROM manual_corrections WHERE kind IN ({_marks(_CONTENT_KINDS)}) ORDER BY id",
            _CONTENT_KINDS)
    ]

    # R1 - for every entry before any R2, see the docstring.
    file_at: dict[str, int] = {}
    for entry in entries:
        found = conn.execute(
            "SELECT id, raw_hash FROM files WHERE path = ?", (entry[entry_path],)).fetchone()
        if found is None:
            continue
        file_at[entry[entry_path]] = found[0]
        if found[1] != entry[entry_hash]:
            conn.execute("UPDATE manual_corrections SET raw_hash = ? WHERE id = ?",
                         (found[1], entry[entry_id]))
            entry[entry_hash] = found[1]
            stats["R1 Hash nachgefuehrt"] += 1

    # R2 - per correction (kind, value, Unterkategorie, Feinbegriff), per
    # content.
    groups: dict[tuple[str, str, str, str], list[list]] = {}
    for entry in entries:
        groups.setdefault((entry[entry_kind], entry[entry_value], entry[entry_sub],
                           entry[entry_fein]), []).append(entry)
    copies: dict[str, list[tuple[int, str]]] = {}
    now = _now()
    for (kind, value, sub, fein), members in groups.items():
        paths = {entry[entry_path] for entry in members}
        for digest in dict.fromkeys(entry[entry_hash] for entry in members):
            if not digest:
                continue
            if digest not in copies:
                copies[digest] = conn.execute(
                    "SELECT id, path FROM files WHERE raw_hash = ? ORDER BY path",
                    (digest,)).fetchall()
            for file_id, path in copies[digest]:
                if path in paths:
                    continue
                movable = next((entry for entry in members
                                if entry[entry_hash] == digest
                                and entry[entry_path] not in file_at), None)
                if movable is not None:
                    conn.execute("UPDATE manual_corrections SET path = ? WHERE id = ?",
                                 (path, movable[entry_id]))
                    paths.discard(movable[entry_path])
                    movable[entry_path] = path
                    stats["R2 umgezogen"] += 1
                else:
                    cur = conn.execute(
                        "INSERT INTO manual_corrections "
                        "(kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (kind, value, sub, fein, path, digest, now))
                    added = [cur.lastrowid, kind, value, sub, fein, path, digest]
                    members.append(added)
                    entries.append(added)
                    stats["R2 Kopie"] += 1
                paths.add(path)
                file_at[path] = file_id

    # The derived rows. R3 needs no step: an entry without a file simply
    # has no row to derive - nor has a rejection.
    needed = dict.fromkeys(
        (entry[entry_kind], file_at[entry[entry_path]], entry[entry_value], entry[entry_sub],
         entry[entry_fein])
        for entry in entries
        if entry[entry_path] in file_at and entry[entry_kind] in _ATTACHED_KINDS
    )
    existing = [
        (row_id, (KIND_CATEGORY, file_id, value, sub, fein))
        for row_id, file_id, value, sub, fein in conn.execute(
            "SELECT id, file_id, oberkategorie, COALESCE(unterkategorie, ''), "
            "COALESCE(feinbegriff, '') FROM category_assignments WHERE manual = 1")
    ] + [
        (row_id, (KIND_TAG, file_id, value, "", ""))
        for row_id, file_id, value in conn.execute(
            "SELECT id, file_id, tag FROM tag_assignments WHERE manual = 1")
    ]
    present = {key for _, key in existing}
    for row_id, key in existing:
        if key not in needed:
            table = "category_assignments" if key[0] == KIND_CATEGORY else "tag_assignments"
            conn.execute(f"DELETE FROM {table} WHERE id = ?", (row_id,))
            stats["abgeleitet geloescht"] += 1
    for kind, file_id, value, sub, fein in needed:
        if (kind, file_id, value, sub, fein) not in present:
            _insert_derived(conn, kind, file_id, value, sub, fein)
            stats["abgeleitet angelegt"] += 1
    return stats


def _insert_derived(conn: sqlite3.Connection, kind: str, file_id: int,
                    value: str, sub: str, fein: str) -> None:
    """One manual=1 row, in the form `ui/edits.py` has always written. For
    a category the Begriff goes into the column `unterkategorie` and the
    Feinbegriff into `feinbegriff`, NULL where the entry has ''."""
    if kind == KIND_CATEGORY:
        insert_assignment(
            conn, file_id=file_id, oberkategorie=value, unterkategorie=sub or None,
            confidence=provenance.CONFIDENCE_HIGH, herkunft=provenance.MANUAL, manual=True,
            feinbegriff=fein or None,
        )
    elif kind == KIND_TAG:
        insert_tag(conn, file_id=file_id, tag=value,
                   confidence=provenance.CONFIDENCE_HIGH, herkunft=provenance.MANUAL,
                   manual=True)
    else:
        raise ValueError(f"no row is derived for kind {kind!r}")


def _copies_of(conn: sqlite3.Connection, file_id: int, path: str,
               raw_hash: str) -> list[tuple[int, str, str]]:
    """The file itself and every byte-identical copy: (id, path, raw_hash).

    The stored path and hash win over the ones handed in, which come from a
    list row and can be older than the index. A file the index does not
    know is taken as it was handed in, alone."""
    found = conn.execute(
        "SELECT id, path, raw_hash FROM files WHERE id = ?", (file_id,)).fetchone()
    own = tuple(found) if found is not None else (file_id, path, raw_hash)
    if not own[2]:
        return [own]
    others = conn.execute(
        "SELECT id, path, raw_hash FROM files WHERE raw_hash = ? AND id != ? ORDER BY path",
        (own[2], own[0])).fetchall()
    return [own, *(tuple(other) for other in others)]


def _attached(kind: str) -> None:
    """Only a category or a tag is a correction with rows to derive and
    with copies; an author (KIND_AUTHOR) has functions of its own
    (`set_author` and the ones after it) - handed to the functions for
    categories and tags it would reach the copies, which it must not
    (Bericht 462, B4)."""
    if kind not in _ATTACHED_KINDS:
        raise ValueError(f"no correction of kind {kind!r} can be made here")


def add_correction(conn: sqlite3.Connection, *, kind: str, value: str,
                   file_id: int, path: str, raw_hash: str,
                   unterkategorie: str = "", feinbegriff: str = "") -> int:
    """Record a hand-made correction on a file and on every byte-identical
    copy of it (Entscheid 2), in one transaction. Returns how many files
    carry it.

    `unterkategorie` and `feinbegriff` are the Begriff and the Feinbegriff
    of a category, '' for none as in the table. Whether they are words of
    the vocabulary is `ui/edits.add_category`'s business - this module does
    not know the vocabulary.

    An entry per copy, not one for the group (Entscheid 10). A copy that
    already carries the correction by hand keeps its row as it is."""
    _attached(kind)
    targets = _copies_of(conn, file_id, path, raw_hash)
    now = _now()
    with conn:
        for target_id, target_path, target_hash in targets:
            conn.execute(
                "INSERT OR IGNORE INTO manual_corrections "
                "(kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (kind, value, unterkategorie, feinbegriff, target_path, target_hash, now))
            if not _has_derived(conn, kind, target_id, value, unterkategorie, feinbegriff):
                _insert_derived(conn, kind, target_id, value, unterkategorie, feinbegriff)
    return len(targets)


def remove_correction(conn: sqlite3.Connection, *, kind: str, value: str,
                      file_id: int, path: str, raw_hash: str,
                      unterkategorie: str = "", feinbegriff: str = "") -> int:
    """Take a hand-made correction back from a file and every byte-identical
    copy (Entscheid 12), in one transaction. Returns how many files that
    covers.

    Removes the entries by path **and** by content: an entry "ohne Datei"
    with the same raw_hash would otherwise move back onto a copy at the
    next read, and the correction would return by itself.

    **Exactly the one correction** (kind, value, Unterkategorie,
    Feinbegriff). Up to Aufgabe 444 every Unterkategorie of a category went
    - `×` named the Oberkategorie only; since several categories by hand
    may stand in one Oberkategorie (Bericht 438, Frage 8 (b)), it takes the
    one it stands beside."""
    _attached(kind)
    targets = _copies_of(conn, file_id, path, raw_hash)
    paths = [target[1] for target in targets]
    hashes = [digest for digest in dict.fromkeys([raw_hash, *(t[2] for t in targets)])
              if digest]
    with conn:
        conn.execute(
            f"DELETE FROM manual_corrections WHERE kind = ? AND value = ? "
            f"AND unterkategorie = ? AND feinbegriff = ? "
            f"AND (path IN ({_marks(paths)}) OR raw_hash IN ({_marks(hashes)}))",
            (kind, value, unterkategorie, feinbegriff, *paths, *hashes))
        for target_id, _, _ in targets:
            if kind == KIND_CATEGORY:
                conn.execute(
                    f"DELETE FROM category_assignments WHERE file_id = ? AND {_SAME_CATEGORY}",
                    (target_id, value, unterkategorie, feinbegriff))
            else:
                conn.execute(
                    "DELETE FROM tag_assignments WHERE file_id = ? AND tag = ? AND manual = 1",
                    (target_id, value))
    return len(targets)


# --- an automatic category rejected by hand (Aufgabe 596) -----------------
#
# Decision (c) of 2026-10-31 on Bericht 594, F-2, and the decisions on
# Bericht 595: the entry as the list shows it (K1), on the file and on every
# byte-identical copy (D1), as `add_correction` and `remove_correction` do
# for a category by hand - but no row is derived, and none deleted: the
# automatic rows stay what the pipeline writes.


def add_rejection(conn: sqlite3.Connection, *, value: str, file_id: int, path: str,
                  raw_hash: str, unterkategorie: str = "", feinbegriff: str = "") -> int:
    """Reject the automatic category (`value`, `unterkategorie`,
    `feinbegriff`) - Oberkategorie, Begriff and Feinbegriff as shown, ''
    for none - on a file and on every byte-identical copy, in one
    transaction. Returns how many files that covers.

    An entry per copy (Entscheid 10). A copy that carries no such
    assignment gets its entry too: the rejection rests there until one
    comes in (Bericht 595, A5)."""
    targets = _copies_of(conn, file_id, path, raw_hash)
    now = _now()
    with conn:
        conn.executemany(
            "INSERT OR IGNORE INTO manual_corrections "
            "(kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(KIND_REJECTED, value, unterkategorie, feinbegriff, target_path, target_hash, now)
             for _id, target_path, target_hash in targets])
    return len(targets)


def remove_rejection(conn: sqlite3.Connection, *, value: str, file_id: int, path: str,
                     raw_hash: str, unterkategorie: str = "", feinbegriff: str = "") -> int:
    """Let a rejected category count again, on a file and on every
    byte-identical copy, in one transaction - the entries by path **and**
    by content, for the reason `remove_correction` gives. Returns how many
    files that covers."""
    targets = _copies_of(conn, file_id, path, raw_hash)
    paths = [target[1] for target in targets]
    hashes = [digest for digest in dict.fromkeys([raw_hash, *(t[2] for t in targets)])
              if digest]
    with conn:
        _delete_entries(conn, (KIND_REJECTED, value, unterkategorie, feinbegriff), paths, hashes)
    return len(targets)


def rejections_by_path(conn: sqlite3.Connection, paths: Iterable[str] | None = None,
                       ) -> dict[str, frozenset[tuple[str, str | None, str | None]]]:
    """The rejected entries at each path - (Oberkategorie, Begriff,
    Feinbegriff), None for none, as `ui/data.Assignment` names them - of
    every path, or of `paths`. What the rows of the list leave out. By path
    alone: `attach_corrections` has given every file with the content an
    entry of its own. Reads only."""
    found: dict[str, set] = {}
    sql = ("SELECT path, value, unterkategorie, feinbegriff FROM manual_corrections "
           "WHERE kind = ?")
    if paths is None:
        chunks: Iterable[Sequence] = [()]
    else:
        chunks = list(in_lists(list(dict.fromkeys(paths))))
    for chunk in chunks:
        query = sql if paths is None else sql + f" AND path IN ({_marks(chunk)})"
        for path, value, sub, fein in conn.execute(query, (KIND_REJECTED, *chunk)):
            found.setdefault(path, set()).add((value, sub or None, fein or None))
    return {path: frozenset(entries) for path, entries in found.items()}


# --- several corrections in one transaction (Aufgabe 600) -----------------
#
# The frame at the cell of the categories writes what Enter takes - a
# category by hand taken back, an automatic one removed, one added - in one
# transaction (decision F-7 of 2026-10-31 on Bericht 594, E3 of Aufgabe
# 600). Each function above is one transaction of its own and commits at
# the end of its `with conn:`; they stay as they are, the `×` on the right
# goes through them one at a time. `one_transaction` hands them a
# connection whose `with` commits nothing, and commits once at the end.


class _Held:
    """`conn` inside `one_transaction`: what the functions of this module
    do with it goes to `conn`, but their `with conn:` neither commits nor
    rolls back - the transaction is `one_transaction`'s. A `commit` or a
    `rollback` of its own is refused: a part that tried one would end the
    transaction half way (Bericht 600, A2)."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def __getattr__(self, name: str):
        return getattr(self._conn, name)

    def __enter__(self) -> _Held:
        return self

    def __exit__(self, *_exc) -> bool:
        return False

    def commit(self) -> None:
        raise RuntimeError("no commit inside one_transaction")

    def rollback(self) -> None:
        raise RuntimeError("no rollback inside one_transaction")


@contextmanager
def one_transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """One transaction for several changes - `BEGIN IMMEDIATE`, as in
    `_migrate_corrections` - and a connection for them that the functions
    of this module write through as through `conn` (`_Held`). Committed
    once the block ends; anything raised in it, or by the commit - a lock
    from outside (`sqlite3.OperationalError`) -, rolls back all of it: then
    **nothing** of the block is written (Aufgabe 600, E10)."""
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield _Held(conn)
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


# --- an author set by hand (Etappe H4, Aufgabe 464) ----------------------
#
# Unlike a category or a tag it holds for its one file and is found by the
# path alone (`attach_corrections`), so none of these looks at a copy. One
# per path: setting a name takes away the one that stood there, in the same
# transaction (Bericht 462, B7).


def _stored_path(conn: sqlite3.Connection, file_id: int, path: str) -> str:
    """The path the index stores for the file, else the one handed in -
    the row it comes from may be older than the index (as `_copies_of`)."""
    found = conn.execute("SELECT path FROM files WHERE id = ?", (file_id,)).fetchone()
    return found[0] if found is not None else path


def set_author(conn: sqlite3.Connection, *, file_id: int, path: str, value: str) -> None:
    """Set `value` as the author by hand of the one file, in place of the
    one that stood there - one transaction. `value` as it is to be stored;
    what a typed name becomes is `ui/edits.author_value`'s business."""
    if not value:
        raise ValueError("leerer Autor")
    path = _stored_path(conn, file_id, path)
    found = conn.execute("SELECT raw_hash FROM files WHERE path = ?", (path,)).fetchone()
    digest = found[0] if found is not None else ""
    with conn:
        conn.execute("DELETE FROM manual_corrections WHERE kind = ? AND path = ?",
                     (KIND_AUTHOR, path))
        conn.execute(
            "INSERT INTO manual_corrections "
            "(kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, '', '', ?, ?, ?)", (KIND_AUTHOR, value, path, digest, _now()))


def remove_author(conn: sqlite3.Connection, *, file_id: int, path: str) -> None:
    """Take the author by hand away from the one file. One statement."""
    with conn:
        conn.execute("DELETE FROM manual_corrections WHERE kind = ? AND path = ?",
                     (KIND_AUTHOR, _stored_path(conn, file_id, path)))


def authors_by_hand(conn: sqlite3.Connection,
                    paths: Iterable[str] | None = None) -> dict[str, str]:
    """path -> the author set by hand there; of every path, or of these."""
    if paths is None:
        return dict(conn.execute(
            "SELECT path, value FROM manual_corrections WHERE kind = ?", (KIND_AUTHOR,)))
    found: dict[str, str] = {}
    for chunk in in_lists(list(dict.fromkeys(paths))):
        found.update(conn.execute(
            f"SELECT path, value FROM manual_corrections WHERE kind = ? "
            f"AND path IN ({_marks(chunk)})", (KIND_AUTHOR, *chunk)))
    return found


def paths_of(conn: sqlite3.Connection, file_ids: Iterable[int]) -> list[tuple[int, str]]:
    """(id, path) of these files, by path - no copies."""
    found: list[tuple[int, str]] = []
    for chunk in in_lists(list(dict.fromkeys(file_ids))):
        found.extend(conn.execute(
            f"SELECT id, path FROM files WHERE id IN ({_marks(chunk)})", chunk))
    return sorted(found, key=lambda item: item[1])


def set_authors(conn: sqlite3.Connection, *, value: str,
                file_ids: Iterable[int]) -> set[int]:
    """`set_author` for the patches of a folder: each of these files and no
    copy - one transaction. Returns the ids of the files whose author by
    hand changed: a file that already carries `value` is left as it is."""
    if not value:
        raise ValueError("leerer Autor")
    targets = paths_of(conn, file_ids)
    now = _now()
    changed: set[int] = set()
    with conn:
        standing = authors_by_hand(conn, [path for _id, path in targets])
        for file_id, path in targets:
            if standing.get(path) == value:
                continue
            conn.execute("DELETE FROM manual_corrections WHERE kind = ? AND path = ?",
                         (KIND_AUTHOR, path))
            conn.execute(
                "INSERT INTO manual_corrections "
                "(kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
                "SELECT ?, ?, '', '', path, raw_hash, ? FROM files WHERE id = ?",
                (KIND_AUTHOR, value, now, file_id))
            changed.add(file_id)
    return changed


def remove_authors(conn: sqlite3.Connection, *, value: str,
                   file_ids: Iterable[int]) -> set[int]:
    """Take the author by hand `value` away from each of these files that
    carries it - not another name, no copy. One transaction. Returns the
    ids of the files that lost it."""
    targets = paths_of(conn, file_ids)
    changed: set[int] = set()
    with conn:
        standing = authors_by_hand(conn, [path for _id, path in targets])
        for file_id, path in targets:
            if standing.get(path) != value:
                continue
            conn.execute("DELETE FROM manual_corrections WHERE kind = ? AND path = ?",
                         (KIND_AUTHOR, path))
            changed.add(file_id)
    return changed


# --- many files at once (Etappe H3, Aufgabe 446) -------------------------

#: How many values one `IN (...)` takes below. A folder reaches thousands of
#: files, and SQLite bounds the variables of one statement - 250000 in the
#: build measured in Aufgabe 446, 32766 and 999 in older ones. A list is
#: worked through in pieces of this size, each a statement of its own, all
#: of them within the caller's one transaction.
IN_LIST_SIZE = 500


def in_lists(values: Sequence) -> Iterable[Sequence]:
    """`values` in pieces of at most `IN_LIST_SIZE`, for `IN (...)`."""
    values = list(values)
    for start in range(0, len(values), IN_LIST_SIZE):
        yield values[start:start + IN_LIST_SIZE]


def readable_ids(conn: sqlite3.Connection, file_ids: Iterable[int]) -> list[int]:
    """The ids among `file_ids` of the readable files the index holds
    (`ok = 1`), by path - the ticked patches of the list as the index knows
    them at this moment (Aufgabe 491, M1). An id the index has lost since
    the list was read is passed by, as `_reach` passes it by."""
    found: list[tuple[str, int]] = []
    for chunk in in_lists(list(dict.fromkeys(file_ids))):
        found.extend((path, file_id) for file_id, path in conn.execute(
            f"SELECT id, path FROM files WHERE ok = 1 AND id IN ({_marks(chunk)})", chunk))
    return [file_id for _path, file_id in sorted(found)]


def _reach(conn: sqlite3.Connection, file_ids: Iterable[int]) -> list[tuple[int, str, str]]:
    """These files and every byte-identical copy of one of them: (id, path,
    raw_hash), by path - what `_copies_of` is for one file. An id the index
    does not know is passed by."""
    found: dict[int, tuple[int, str, str]] = {}
    for chunk in in_lists(list(dict.fromkeys(file_ids))):
        for row in conn.execute(
                f"SELECT id, path, raw_hash FROM files WHERE id IN ({_marks(chunk)})", chunk):
            found[row[0]] = tuple(row)
    for chunk in in_lists(list(dict.fromkeys(row[2] for row in found.values() if row[2]))):
        for row in conn.execute(
                f"SELECT id, path, raw_hash FROM files WHERE raw_hash IN ({_marks(chunk)})",
                chunk):
            found.setdefault(row[0], tuple(row))
    return sorted(found.values(), key=lambda target: target[1])


def _hand_rows(conn: sqlite3.Connection, kind: str, file_ids: Iterable[int], value: str,
               sub: str, fein: str) -> list[tuple]:
    """The manual=1 rows of one correction on these files: (id, file_id,
    confidence, herkunft), by id.

    **Found by the file, not by the Oberkategorie.** A statement that names
    both `file_id` and `oberkategorie` is answered through
    `idx_assignments_ober` - every row of the Oberkategorie is looked at,
    17065 for Synth in the index measured, to find the one on the file
    (Bericht 438, D.2, "Woran es liegt"). Asked for each file of a folder
    that took 283 s for 7361 files. Here the statement names the files and
    `manual` alone, which leaves `idx_assignments_file`; which correction a
    row belongs to is told apart afterwards."""
    _attached(kind)
    rows: list[tuple] = []
    for chunk in in_lists(list(file_ids)):
        if kind == KIND_CATEGORY:
            rows.extend(
                row[:4] for row in conn.execute(
                    "SELECT id, file_id, confidence, herkunft, oberkategorie, "
                    "COALESCE(unterkategorie, ''), COALESCE(feinbegriff, '') "
                    f"FROM category_assignments WHERE manual = 1 AND file_id IN ({_marks(chunk)})",
                    chunk)
                if tuple(row[4:]) == (value, sub, fein))
        else:
            rows.extend(
                row[:4] for row in conn.execute(
                    "SELECT id, file_id, confidence, herkunft, tag "
                    f"FROM tag_assignments WHERE manual = 1 AND file_id IN ({_marks(chunk)})",
                    chunk)
                if row[4] == value)
    return sorted(tuple(row) for row in rows)


def automatic_in_force(conn: sqlite3.Connection, *, oberkategorie: str,
                       file_ids: Iterable[int]) -> int:
    """How many automatic assignments of `oberkategorie` count today on
    these files and on every byte-identical copy of one of them - the ones
    a category by hand in that Oberkategorie would hide there (Auftrag
    Abschnitt 202.2 (14)). What the question before a category is set for
    a whole folder names (decision N12 of 2026-10-13, Aufgabe 447). Reads
    only.

    A file that already carries a category by hand in the Oberkategorie
    adds nothing: its automatic ones are hidden already
    (`ui/data.by_precedence`).

    Found by the file like `_hand_rows`, and for its reason: a statement
    that names the Oberkategorie is answered through `idx_assignments_ober`.

    **A rejected one does not count** (Aufgabe 596, BF-7 of Bericht 595):
    it counts nowhere, so a category by hand hides nothing there. Which
    automatic row a rejection names is told by the entry the list shows
    (`begriffe.shown_entry`), as `ui/data.settle` tells it. The
    Oberkategorie asked about is still matched against the stored one, as
    before - 564 rows stored as "MultiSounds" and shown as "Pad" are not
    counted under "Pad" (BF-7, left as it was).
    """
    automatic: dict[int, int] = {}
    by_hand: set[int] = set()
    targets = _reach(conn, file_ids)
    path_of = {target[0]: target[1] for target in targets}
    rejected = rejections_by_path(conn, path_of.values())
    level_of: dict[int, str | None] = {}
    if rejected:
        for chunk in in_lists(list(path_of)):
            level_of.update(conn.execute(
                f"SELECT id, third_level FROM files WHERE id IN ({_marks(chunk)})", chunk))
    for chunk in in_lists(list(path_of)):
        for file_id, manual, name, sub, herkunft, carried, fein in conn.execute(
                "SELECT file_id, manual, oberkategorie, unterkategorie, herkunft, third_level, "
                f"feinbegriff FROM category_assignments WHERE file_id IN ({_marks(chunk)})",
                chunk):
            if name != oberkategorie:
                continue
            if manual:
                by_hand.add(file_id)
            elif shown_entry(name, sub, herkunft, False, carried, fein, level_of.get(file_id)) \
                    not in rejected.get(path_of[file_id], ()):
                automatic[file_id] = automatic.get(file_id, 0) + 1
    return sum(count for file_id, count in automatic.items() if file_id not in by_hand)


_OF_CORRECTION ="kind = ? AND value = ? AND unterkategorie = ? AND feinbegriff = ?"


def _entries(conn: sqlite3.Connection, correction: tuple[str, str, str, str],
             paths: Sequence[str], hashes: Sequence[str]) -> list[tuple]:
    """The entries of one correction within a reach - by path or by content,
    the ones "ohne Datei" included: (id, path, raw_hash, created), by id."""
    found: dict[int, tuple] = {}
    for column, values in (("path", paths), ("raw_hash", hashes)):
        for chunk in in_lists(values):
            for row in conn.execute(
                    f"SELECT id, path, raw_hash, created FROM manual_corrections "
                    f"WHERE {_OF_CORRECTION} AND {column} IN ({_marks(chunk)})",
                    (*correction, *chunk)):
                found[row[0]] = tuple(row)
    return [found[entry_id] for entry_id in sorted(found)]


def _delete_entries(conn: sqlite3.Connection, correction: tuple[str, str, str, str],
                    paths: Sequence[str], hashes: Sequence[str]) -> None:
    for column, values in (("path", paths), ("raw_hash", hashes)):
        for chunk in in_lists(values):
            conn.execute(
                f"DELETE FROM manual_corrections WHERE {_OF_CORRECTION} "
                f"AND {column} IN ({_marks(chunk)})", (*correction, *chunk))


def _delete_rows(conn: sqlite3.Connection, kind: str, row_ids: Sequence[int]) -> None:
    _attached(kind)
    table = "category_assignments" if kind == KIND_CATEGORY else "tag_assignments"
    for chunk in in_lists(row_ids):
        conn.execute(f"DELETE FROM {table} WHERE id IN ({_marks(chunk)})", chunk)


def add_corrections(conn: sqlite3.Connection, *, kind: str, value: str,
                    file_ids: Iterable[int], unterkategorie: str = "",
                    feinbegriff: str = "") -> set[int]:
    """`add_correction` for many files at once - the patches of a folder
    (Etappe H3, Aufgabe 446): on each of them and on every byte-identical
    copy (Entscheid 2), **in one transaction**. Returns the ids of the
    files that carry the correction by hand now and did not before.

    An entry per file, as for one file (Entscheid 10) - nothing here is a
    rule of the folder: a file that comes into it later gets nothing
    (decision of 2026-10-11 on Bericht 438, Frage 2 (3) (a)). A file that
    already carries the correction by hand keeps its row as it is."""
    _attached(kind)
    now = _now()
    gained: set[int] = set()
    with conn:
        targets = _reach(conn, file_ids)
        carrying = {row[1] for row in _hand_rows(
            conn, kind, [target[0] for target in targets], value, unterkategorie, feinbegriff)}
        conn.executemany(
            "INSERT OR IGNORE INTO manual_corrections "
            "(kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(kind, value, unterkategorie, feinbegriff, path, digest, now)
             for _file_id, path, digest in targets])
        for target_id, _path, _digest in targets:
            if target_id not in carrying:
                _insert_derived(conn, kind, target_id, value, unterkategorie, feinbegriff)
                gained.add(target_id)
    return gained


def remove_corrections(conn: sqlite3.Connection, *, kind: str, value: str,
                       file_ids: Iterable[int], unterkategorie: str = "",
                       feinbegriff: str = "") -> set[int]:
    """`remove_correction` for many files at once: exactly the one
    correction, from each of them and from every byte-identical copy, the
    entries by path **and** by content - **in one transaction**. Returns
    the ids of the files that carried it by hand and no longer do."""
    _attached(kind)
    correction = (kind, value, unterkategorie, feinbegriff)
    with conn:
        targets = _reach(conn, file_ids)
        _delete_entries(conn, correction, [target[1] for target in targets],
                        list(dict.fromkeys(target[2] for target in targets if target[2])))
        rows = _hand_rows(conn, kind, [target[0] for target in targets], value,
                          unterkategorie, feinbegriff)
        _delete_rows(conn, kind, [row[0] for row in rows])
    return {row[1] for row in rows}


# --- undo (Auftrag Abschnitt 196, Entscheid 4, Etappe 2) -----------------


@dataclass(frozen=True)
class CorrectionState:
    """One correction as it stood just before a hand-made change, within
    the change's reach - enough to put it back exactly.

    The correction is (kind, value, Unterkategorie, Feinbegriff), as
    `add_correction` and `remove_correction` take it. The reach is what
    those two touch: the file and its byte-identical copies, by path and by
    raw_hash. `entries` are the rows of `manual_corrections` in that reach,
    the ones "ohne Datei" included - `remove_correction` takes those too
    (Bericht 353, T17). `derived` are the manual=1 rows on the files of the
    reach, with the path each file had, so a row is only put back on the
    file it was taken from. Ids are kept: the list reads categories ORDER
    BY id, and a row put back under a new id would move behind the
    automatic ones.
    """

    kind: str
    value: str
    paths: tuple[str, ...]
    hashes: tuple[str, ...]
    #: How many files the change covers - what `add_correction` and
    #: `remove_correction` return, and the number the notice names.
    files: int
    #: (id, path, raw_hash, created)
    entries: tuple[tuple, ...]
    #: (id, file_id, path, confidence, herkunft)
    derived: tuple[tuple, ...]
    #: Begriff and Feinbegriff of a category, '' for none as in the table
    #: (Aufgabe 444). A tag leaves both ''.
    unterkategorie: str = ""
    feinbegriff: str = ""


@dataclass(frozen=True)
class AuthorState:
    """The authors by hand at some paths as they stood just before a change
    to them (Etappe H4, Aufgabe 464) - what `restore_corrections` puts back.

    Its own kind of state rather than a `CorrectionState`: one of those is
    one correction (kind, value, ...) and reaches the copies; an author is
    whatever name stands at a path, and the change of it may replace one
    name by another. So the entries carry their names, and the reach is
    the paths and nothing else."""

    paths: tuple[str, ...]
    #: (id, value, path, raw_hash, created)
    entries: tuple[tuple, ...]
    kind: str = KIND_AUTHOR

    @property
    def files(self) -> int:
        """How many files the change covers - its paths."""
        return len(self.paths)


def author_state(conn: sqlite3.Connection, paths: Iterable[str]) -> AuthorState:
    """Read the authors by hand at these paths. Reads only."""
    paths = tuple(dict.fromkeys(paths))
    entries: list[tuple] = []
    for chunk in in_lists(list(paths)):
        entries.extend(conn.execute(
            f"SELECT id, value, path, raw_hash, created FROM manual_corrections "
            f"WHERE kind = ? AND path IN ({_marks(chunk)})", (KIND_AUTHOR, *chunk)))
    return AuthorState(paths=paths, entries=tuple(sorted(map(tuple, entries))))


def author_state_of(conn: sqlite3.Connection, *, file_id: int, path: str) -> AuthorState:
    """`author_state` of the one file a change at one patch reaches."""
    return author_state(conn, [_stored_path(conn, file_id, path)])


def _restore_author(conn: sqlite3.Connection, state: AuthorState) -> set[int]:
    """Put the authors by hand at the state's paths back as they were. The
    ids of the files at those paths come back - their rows may change."""
    files: set[int] = set()
    for chunk in in_lists(list(state.paths)):
        conn.execute(f"DELETE FROM manual_corrections WHERE kind = ? "
                     f"AND path IN ({_marks(chunk)})", (KIND_AUTHOR, *chunk))
        files |= {file_id for (file_id,) in conn.execute(
            f"SELECT id FROM files WHERE path IN ({_marks(chunk)})", chunk)}
    for entry_id, value, path, digest, created in state.entries:
        conn.execute(
            "INSERT OR IGNORE INTO manual_corrections "
            "(id, kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, ?, '', '', ?, ?, ?)",
            (_free_id(conn, "manual_corrections", entry_id), KIND_AUTHOR, value, path,
             digest, created))
    return files


def _marks(values: Sequence) -> str:
    """Placeholders for `IN (...)`; `NULL` for none, which matches nothing."""
    return ",".join("?" * len(values)) or "NULL"


def correction_state(conn: sqlite3.Connection, *, kind: str, value: str,
                     file_id: int, path: str, raw_hash: str,
                     unterkategorie: str = "", feinbegriff: str = "") -> CorrectionState:
    """Read the state a change to this correction is about to alter.

    Called with the arguments `add_correction` or `remove_correction` will
    get, on the same connection, right before them. Reads only. A category
    or a tag only - an author has `author_state_of` (Bericht 462, B4) -,
    or a rejection (Aufgabe 596): the arguments of `add_rejection` and
    `remove_rejection`, and no derived rows."""
    if kind != KIND_REJECTED:
        _attached(kind)
    targets = _copies_of(conn, file_id, path, raw_hash)
    paths = tuple(dict.fromkeys(target[1] for target in targets))
    hashes = tuple(digest for digest in
                   dict.fromkeys([raw_hash, *(target[2] for target in targets)]) if digest)
    entries = conn.execute(
        f"SELECT id, path, raw_hash, created FROM manual_corrections "
        f"WHERE kind = ? AND value = ? AND unterkategorie = ? AND feinbegriff = ? "
        f"AND (path IN ({_marks(paths)}) OR raw_hash IN ({_marks(hashes)})) ORDER BY id",
        (kind, value, unterkategorie, feinbegriff, *paths, *hashes)).fetchall()
    ids = [target[0] for target in targets]
    if kind == KIND_REJECTED:
        return CorrectionState(kind=kind, value=value, paths=paths, hashes=hashes,
                               files=len(targets), entries=tuple(map(tuple, entries)),
                               derived=(), unterkategorie=unterkategorie,
                               feinbegriff=feinbegriff)
    if kind == KIND_CATEGORY:
        sql = ("SELECT a.id, a.file_id, f.path, a.confidence, a.herkunft "
               "FROM category_assignments a JOIN files f ON f.id = a.file_id "
               "WHERE a.manual = 1 AND a.oberkategorie = ? "
               "AND COALESCE(a.unterkategorie, '') = ? AND COALESCE(a.feinbegriff, '') = ? ")
        correction = (value, unterkategorie, feinbegriff)
    else:
        sql = ("SELECT t.id, t.file_id, f.path, t.confidence, t.herkunft "
               "FROM tag_assignments t JOIN files f ON f.id = t.file_id "
               "WHERE t.manual = 1 AND t.tag = ? ")
        correction = (value,)
    derived = conn.execute(
        sql + f"AND f.id IN ({_marks(ids)}) ORDER BY 1", (*correction, *ids)).fetchall()
    return CorrectionState(kind=kind, value=value, paths=paths, hashes=hashes,
                           files=len(targets), entries=tuple(map(tuple, entries)),
                           derived=tuple(map(tuple, derived)),
                           unterkategorie=unterkategorie, feinbegriff=feinbegriff)


def corrections_state(conn: sqlite3.Connection, *, kind: str, value: str,
                      file_ids: Iterable[int], unterkategorie: str = "",
                      feinbegriff: str = "") -> CorrectionState:
    """`correction_state` for many files at once: **one** state for what
    `add_corrections` or `remove_corrections` with these arguments is about
    to alter - the files, their byte-identical copies, every entry and
    every derived row of the correction among them. Reads only.

    One state and not one for each file: undoing the change of a folder is
    then one pass of `_restore`, and the state says what the question
    before the change has to name - `files` is the files and their copies
    together, `derived` the files that carry the correction by hand."""
    _attached(kind)
    targets = _reach(conn, file_ids)
    paths = tuple(target[1] for target in targets)
    hashes = tuple(dict.fromkeys(target[2] for target in targets if target[2]))
    path_of = {target[0]: target[1] for target in targets}
    derived = tuple(
        (row_id, file_id, path_of[file_id], confidence, herkunft)
        for row_id, file_id, confidence, herkunft in _hand_rows(
            conn, kind, list(path_of), value, unterkategorie, feinbegriff))
    entries = _entries(conn, (kind, value, unterkategorie, feinbegriff), paths, hashes)
    return CorrectionState(kind=kind, value=value, paths=paths, hashes=hashes,
                           files=len(targets), entries=tuple(entries), derived=derived,
                           unterkategorie=unterkategorie, feinbegriff=feinbegriff)


def restore_corrections(conn: sqlite3.Connection,
                        states: Sequence[CorrectionState]) -> set[int]:
    """Put corrections back as `correction_state` found them, in one
    transaction. Returns the ids of the files whose rows may have changed.

    Several states for one step are allowed and restored last first. A
    change to the patches of a whole folder is **one** state with many
    files (`corrections_state`, Etappe H3); the lists of such a state are
    worked through in pieces (`in_lists`), and the rows by hand on its
    files are found by the file (`_hand_rows`).

    **A read may lie between the change and this call** ("Jetzt
    aktualisieren"): a file renamed, moved, edited in place, a new copy
    found, one gone. So nothing here trusts a file id or a path from then.
    Within the reach - the paths from then, and the contents from then -
    every entry of the correction is replaced by the entries from then,
    and every derived row of it by the rows from then, a row only where its
    file still lies at the same path. Then `attach_corrections` runs, the
    same rules as at the end of every read: an entry whose file has moved
    finds it by content, a new copy gets its entry, an entry without a file
    stays "ohne Datei". So Rückgängig ends where a read after it would
    end, and the list is right at once rather than at the next read.

    `attach_corrections` looks at the whole table, not only this reach.
    Anything it changes elsewhere is what the next read would change
    anyway; outside a read it finds nothing to do (Bericht 353, C.5).

    **An `AuthorState` puts back the authors by hand at its paths** and
    nothing else (Etappe H4, Aufgabe 464): by the path, as they are found.

    **A `UserCategoryState` puts back an own category** - its row on the
    list, every entry and every derived row of its name (Etappe I, Aufgabe
    489; `_restore_user_category`).

    **A `CorrectionState` of a rejection puts back its entries** within the
    reach, like that of a category, and no row (Aufgabe 596;
    `_restore_rejection`)."""
    touched: set[int] = set()
    with conn:
        for state in reversed(states):
            if isinstance(state, AuthorState):
                touched |= _restore_author(conn, state)
            elif isinstance(state, UserCategoryState):
                touched |= _restore_user_category(conn, state)
            elif state.kind == KIND_REJECTED:
                touched |= _restore_rejection(conn, state)
            else:
                touched |= _restore(conn, state)
        attach_corrections(conn)
    return touched


def _restore(conn: sqlite3.Connection, state: CorrectionState) -> set[int]:
    # Named, not "anything but a category": handed an author, the branch
    # for tags below would write it into tag_assignments (Bericht 462, B4).
    _attached(state.kind)
    _delete_entries(conn, (state.kind, state.value, state.unterkategorie, state.feinbegriff),
                    state.paths, state.hashes)
    files: set[int] = set()
    for column, values in (("path", state.paths), ("raw_hash", state.hashes)):
        for chunk in in_lists(values):
            files |= {file_id for (file_id,) in conn.execute(
                f"SELECT id FROM files WHERE {column} IN ({_marks(chunk)})", chunk)}
    files |= {row[1] for row in state.derived}
    table = "category_assignments" if state.kind == KIND_CATEGORY else "tag_assignments"
    _delete_rows(conn, state.kind, [row[0] for row in _hand_rows(
        conn, state.kind, sorted(files), state.value, state.unterkategorie,
        state.feinbegriff)])
    for entry_id, path, digest, created in state.entries:
        conn.execute(
            "INSERT OR IGNORE INTO manual_corrections "
            "(id, kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (_free_id(conn, "manual_corrections", entry_id), state.kind, state.value,
             state.unterkategorie, state.feinbegriff, path, digest, created))
    for row_id, file_id, path, confidence, herkunft in state.derived:
        if conn.execute("SELECT 1 FROM files WHERE id = ? AND path = ?",
                        (file_id, path)).fetchone() is None:
            continue
        row_id = _free_id(conn, table, row_id)
        if state.kind == KIND_CATEGORY:
            conn.execute(
                "INSERT INTO category_assignments (id, file_id, oberkategorie, "
                "unterkategorie, confidence, herkunft, manual, feinbegriff) "
                "VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
                (row_id, file_id, state.value, state.unterkategorie or None, confidence,
                 herkunft, state.feinbegriff or None))
        else:
            conn.execute(
                "INSERT INTO tag_assignments (id, file_id, tag, confidence, herkunft, manual) "
                "VALUES (?, ?, ?, ?, ?, 1)", (row_id, file_id, state.value, confidence, herkunft))
    return files


def _restore_rejection(conn: sqlite3.Connection, state: CorrectionState) -> set[int]:
    """Put the entries of one rejection within the state's reach back as
    they were - those from then in place of those now. The ids of the files
    of the reach come back: their rows may change, an automatic assignment
    counting again or no longer."""
    correction = (state.kind, state.value, state.unterkategorie, state.feinbegriff)
    _delete_entries(conn, correction, state.paths, state.hashes)
    files: set[int] = set()
    for column, values in (("path", state.paths), ("raw_hash", state.hashes)):
        for chunk in in_lists(values):
            files |= {file_id for (file_id,) in conn.execute(
                f"SELECT id FROM files WHERE {column} IN ({_marks(chunk)})", chunk)}
    for entry_id, path, digest, created in state.entries:
        conn.execute(
            "INSERT OR IGNORE INTO manual_corrections "
            "(id, kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (_free_id(conn, "manual_corrections", entry_id), *correction, path, digest, created))
    return files


def _free_id(conn: sqlite3.Connection, table: str, row_id: int) -> int | None:
    """`row_id` if nobody has taken it since, else None - a new one."""
    taken = conn.execute(f"SELECT 1 FROM {table} WHERE id = ?", (row_id,)).fetchone()
    return None if taken else row_id


def _has_derived(conn: sqlite3.Connection, kind: str, file_id: int, value: str,
                 sub: str, fein: str) -> bool:
    if kind == KIND_CATEGORY:
        return conn.execute(
            f"SELECT 1 FROM category_assignments WHERE file_id = ? AND {_SAME_CATEGORY}",
            (file_id, value, sub, fein)).fetchone() is not None
    return conn.execute(
        "SELECT 1 FROM tag_assignments WHERE file_id = ? AND tag = ? AND manual = 1",
        (file_id, value)).fetchone() is not None


# --- deleted for good (Auftrag Abschnitt 196, Etappe 4; Aufgabe 451) -----
#
# The two ways a correction leaves `manual_corrections` without a step of
# the undo history: the list of the corrections "ohne Datei" (L4, Entscheid
# 5) and the tick in the question before a read folder is taken out of the
# list (decisions of 2026-10-13/14 on Bericht 449, Teil E). Neither can be
# undone (Entscheid 19) - the window empties its history after either,
# because a step from before would put a deleted entry back (`_restore`
# cannot know that one of its entries was deleted for good since; Bericht
# 449, B.5, Fälle (u1) and (u2)).
#
# Both take every kind, an author by hand too (Etappe H4, Aufgabe 464) - but
# an author only at its own path: it has no copies to reach -, and a
# rejection too, at every copy like a category but with no row (Aufgabe
# 596; decision of 2026-10-31 on Bericht 595, F-5).
#
# **One transaction each, begun before the first reading** (BEGIN
# IMMEDIATE, as in `_migrate_corrections`): what is deleted is decided from
# what the index holds at that moment, and no read of the folders can come
# in between the deciding and the deleting.


@dataclass(frozen=True)
class LooseCorrection:
    """One entry "ohne Datei": a correction - a category, a tag or an
    author by hand, or a rejection (Aufgabe 596) - at whose stored path the
    index holds no file (rule R3 of `attach_corrections`)."""

    id: int
    kind: str
    value: str
    unterkategorie: str
    feinbegriff: str
    path: str
    created: str
    #: A file of the index holds the content the entry stands for - there is
    #: still a copy (Entscheid 20). Every row of `files` with the entry's
    #: raw_hash counts, as R2 counts them (Bericht 449, Setzung S9). Never
    #: for an author: a copy does not carry it, and the file does not get
    #: it back from one (E4, E6).
    copy_in_index: bool = False


#: An entry without a file, for a WHERE over `manual_corrections c`; takes
#: `_ALL_KINDS`.
_WITHOUT_FILE = (f"c.kind IN ({_marks(_ALL_KINDS)}) "
                 "AND NOT EXISTS (SELECT 1 FROM files f WHERE f.path = c.path)")


def corrections_without_file(conn: sqlite3.Connection) -> list[LooseCorrection]:
    """Every entry "ohne Datei", by id. Reads only.

    What the code has always meant by it: no row in `files` at the stored
    path, by what the index holds - not by what lies on the disk. An entry
    on the stale row of a folder that is missing and not re-read at a start
    is therefore not among them (Bericht 449, Fall (b'), Setzung S10)."""
    return [
        LooseCorrection(*row[:7], copy_in_index=bool(row[7]))
        for row in conn.execute(
            "SELECT c.id, c.kind, c.value, c.unterkategorie, c.feinbegriff, c.path, c.created, "
            "c.kind != ? AND c.raw_hash != '' "
            "AND EXISTS (SELECT 1 FROM files f WHERE f.raw_hash = c.raw_hash) "
            f"FROM manual_corrections c WHERE {_WITHOUT_FILE} ORDER BY c.id",
            (KIND_AUTHOR, *_ALL_KINDS))
    ]


def delete_corrections_without_file(
        conn: sqlite3.Connection, entries: Iterable[LooseCorrection]) -> tuple[int, int]:
    """Delete these entries for good, **as far as each is still the entry
    it was and still without a file**. Returns (entries deleted, paths they
    stood at). One transaction.

    Looked at again here and not trusted from the list they were chosen in
    (Bericht 449, B.5, S5): a read may have brought a file back since, and
    its correction hangs on it again - that entry stays. And an entry is
    told by more than its id: an id is handed out again, and a list shown
    before a read from outside could name with it what is another entry by
    now.

    No derived row is touched: an entry without a file has none. An entry
    of a byte-identical copy that has its file stays as well - the content
    comes back to its assignment through that copy, should the file return
    (Entscheid 20)."""
    wanted = {entry.id: entry for entry in entries}
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        gone: list[tuple[int, str]] = []
        for chunk in in_lists(sorted(wanted)):
            for row in conn.execute(
                    "SELECT c.id, c.kind, c.value, c.unterkategorie, c.feinbegriff, c.path "
                    f"FROM manual_corrections c WHERE c.id IN ({_marks(chunk)}) "
                    f"AND {_WITHOUT_FILE}", (*chunk, *_ALL_KINDS)):
                entry = wanted[row[0]]
                if tuple(row[1:]) == (entry.kind, entry.value, entry.unterkategorie,
                                      entry.feinbegriff, entry.path):
                    gone.append((row[0], row[5]))
        for chunk in in_lists([entry_id for entry_id, _path in gone]):
            conn.execute(f"DELETE FROM manual_corrections WHERE id IN ({_marks(chunk)})", chunk)
    except BaseException:
        conn.rollback()
        raise
    conn.commit()
    return len(gone), len({path for _entry_id, path in gone})


@dataclass(frozen=True)
class FolderCorrections:
    """The corrections of a folder and what goes with them when they are
    deleted for good - what the question before a read folder is taken out
    of the list names, and what the deletion reports."""

    #: Entries whose path lies in the folder or below it, the ones "ohne
    #: Datei" included.
    entries: int = 0
    #: The paths in the folder those stand at.
    files: int = 0
    #: Entries of the same corrections at byte-identical copies elsewhere.
    copy_entries: int = 0
    #: The paths elsewhere those stand at.
    copies: int = 0
    #: The entries in the folder by kind - what the question and the notice
    #: name (Aufgabe 452: categories and tags counted apart; Aufgabe 464:
    #: the authors by hand apart as well). Counted from what `_folder_reach`
    #: read anyway, and left out of `==`: they say nothing that `entries`
    #: does not, only how it splits.
    categories: int = field(default=0, compare=False)
    tags: int = field(default=0, compare=False)
    authors: int = field(default=0, compare=False)
    #: The rejections apart (Aufgabe 596, F-5 of Bericht 595).
    rejected: int = field(default=0, compare=False)
    #: How many different categories, tags and authors those are - two
    #: tags on twenty files are 2, not 20: what the remove question names
    #: (decision of 2026-10-20 on the Sichtprüfung of 499, Punkt 2 (b);
    #: Aufgabe 500). A category is its Oberkategorie, Begriff and
    #: Feinbegriff together, as an entry holds it.
    distinct_categories: int = field(default=0, compare=False)
    distinct_tags: int = field(default=0, compare=False)
    distinct_authors: int = field(default=0, compare=False)
    distinct_rejected: int = field(default=0, compare=False)

    @property
    def total(self) -> int:
        return self.entries + self.copy_entries


def _folder_reach(conn: sqlite3.Connection, folder: str) -> list[tuple]:
    """What deleting the corrections of `folder` reaches, one tuple per
    correction: ((kind, value, Unterkategorie, Feinbegriff), the entries in
    the folder, the entries elsewhere, the contents they stand for). An
    entry is (id, path, raw_hash).

    **In the folder is every entry whose path lies in it or below it** -
    the read folder is the whole tree, unlike "Alle 19 im Ordner …
    auswählen" in the list, which takes the files directly in a folder (up
    to Aufgabe 568 "Allen zuordnen…", `files_in_folder`). The path decides,
    so an entry that is "ohne Datei" already is among them.

    **Elsewhere is the same correction at every byte-identical copy**, as
    `×` at a patch reaches it (Entscheid 12; decision of 2026-10-14 on
    Bericht 449, Frage 6 (b)): the entries with the content of one in the
    folder, and those at the path of a file with that content. The content
    of an entry is the hash it stores and that of the file at its path.
    Left where they are, a copy would hand the correction back the moment
    the folder is listed again (rule R2; Bericht 449, Fall (r2)).

    **An author by hand reaches nothing elsewhere** (Etappe H4, Aufgabe 464;
    X4 of the task): it holds for its file alone and no copy hands it back,
    so its tuple has no entries elsewhere and no contents."""
    if not folder:
        return []
    prefix = folder if folder.endswith(os.sep) else folder + os.sep
    upper = prefix[:-1] + chr(ord(prefix[-1]) + 1)
    inside: dict[tuple[str, str, str, str], list[tuple]] = {}
    for entry_id, kind, value, sub, fein, path, digest in conn.execute(
            "SELECT id, kind, value, unterkategorie, feinbegriff, path, raw_hash "
            f"FROM manual_corrections WHERE kind IN ({_marks(_ALL_KINDS)}) "
            "AND path >= ? AND path < ? ORDER BY id", (*_ALL_KINDS, prefix, upper)):
        inside.setdefault((kind, value, sub, fein), []).append((entry_id, path, digest))
    stored: dict[str, str] = {}
    for chunk in in_lists(list(dict.fromkeys(
            entry[1] for entries in inside.values() for entry in entries))):
        stored.update(conn.execute(
            f"SELECT path, raw_hash FROM files WHERE path IN ({_marks(chunk)})", chunk))
    reach = []
    for correction, entries in inside.items():
        if correction[0] == KIND_AUTHOR:
            reach.append((correction, entries, [], []))
            continue
        hashes = list(dict.fromkeys(
            digest for _entry_id, path, own in entries
            for digest in (own, stored.get(path, "")) if digest))
        at_copies: list[str] = []
        for chunk in in_lists(hashes):
            at_copies.extend(path for (path,) in conn.execute(
                f"SELECT path FROM files WHERE raw_hash IN ({_marks(chunk)})", chunk))
        own_ids = {entry[0] for entry in entries}
        elsewhere = [entry[:3] for entry in _entries(conn, correction, at_copies, hashes)
                     if entry[0] not in own_ids]
        reach.append((correction, entries, elsewhere, hashes))
    return reach


def _counted(reach: Sequence[tuple]) -> FolderCorrections:
    inside = [entry for _c, entries, _e, _h in reach for entry in entries]
    elsewhere = [entry for _c, _i, entries, _h in reach for entry in entries]
    by_kind = {kind: sum(len(entries) for correction, entries, _e, _h in reach
                         if correction[0] == kind) for kind in _ALL_KINDS}
    # One tuple of `reach` per correction - per different category, tag or
    # author in the folder.
    distinct = {kind: sum(1 for correction, _i, _e, _h in reach if correction[0] == kind)
                for kind in _ALL_KINDS}
    return FolderCorrections(
        entries=len(inside), files=len({entry[1] for entry in inside}),
        copy_entries=len(elsewhere), copies=len({entry[1] for entry in elsewhere}),
        categories=by_kind[KIND_CATEGORY], tags=by_kind[KIND_TAG],
        authors=by_kind[KIND_AUTHOR], rejected=by_kind[KIND_REJECTED],
        distinct_categories=distinct[KIND_CATEGORY], distinct_tags=distinct[KIND_TAG],
        distinct_authors=distinct[KIND_AUTHOR], distinct_rejected=distinct[KIND_REJECTED])


def corrections_in_folder(conn: sqlite3.Connection, folder: str) -> FolderCorrections:
    """What `delete_corrections_in_folder` would take now. Reads only."""
    return _counted(_folder_reach(conn, folder))


def delete_corrections_in_folder(
        conn: sqlite3.Connection, folder: str) -> tuple[FolderCorrections, set[int]]:
    """Delete for good every correction whose path lies in `folder` or
    below it, and the same category or tag at every byte-identical copy
    elsewhere (`_folder_reach`) - an author by hand only where it stands.
    Returns what went, and the ids of the files that lost a row by hand or
    their author by hand. One transaction.

    **The derived rows go in the same transaction**, on every file one of
    the entries stood at and on every file with one of their contents.
    Deleting the entries alone would not last while the files of the folder
    are still in the index: the next `open_db` adopts every manual=1 row
    without an entry as a new one (`_adopt_manual_rows`; Bericht 449, B4,
    Fall (r1)) - and every read begins with an `open_db`.

    Counted here, not taken from the question that was answered before: the
    index may hold something else by now, and the notice names what really
    went (Bericht 449, G4).

    Only rows with manual = 1 are deleted (`_hand_rows`); the automatic
    ones of the same files stay, and those of the folder go with its files
    in the read that follows (`drop_unlisted_collections`), as ever."""
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        reach = _folder_reach(conn, folder)
        touched: set[int] = set()
        for correction, inside, elsewhere, hashes in reach:
            kind, value, sub, fein = correction
            if kind == KIND_AUTHOR:
                # No row to delete; the files at its paths are the ones whose
                # list rows change.
                for chunk in in_lists([entry[1] for entry in inside]):
                    touched |= {file_id for (file_id,) in conn.execute(
                        f"SELECT id FROM files WHERE path IN ({_marks(chunk)})", chunk)}
                for chunk in in_lists([entry[0] for entry in inside]):
                    conn.execute(
                        f"DELETE FROM manual_corrections WHERE id IN ({_marks(chunk)})", chunk)
                continue
            files: set[int] = set()
            for column, values in (
                    ("path", list(dict.fromkeys(e[1] for e in (*inside, *elsewhere)))),
                    ("raw_hash", hashes)):
                for chunk in in_lists(values):
                    files |= {file_id for (file_id,) in conn.execute(
                        f"SELECT id FROM files WHERE {column} IN ({_marks(chunk)})", chunk)}
            if kind == KIND_REJECTED:
                # No row to delete; on these files what it named counts
                # again (Aufgabe 596).
                touched |= files
                for chunk in in_lists([entry[0] for entry in (*inside, *elsewhere)]):
                    conn.execute(
                        f"DELETE FROM manual_corrections WHERE id IN ({_marks(chunk)})", chunk)
                continue
            rows = _hand_rows(conn, kind, sorted(files), value, sub, fein)
            _delete_rows(conn, kind, [row[0] for row in rows])
            touched |= {row[1] for row in rows}
            for chunk in in_lists([entry[0] for entry in (*inside, *elsewhere)]):
                conn.execute(
                    f"DELETE FROM manual_corrections WHERE id IN ({_marks(chunk)})", chunk)
    except BaseException:
        conn.rollback()
        raise
    conn.commit()
    return _counted(reach), touched


# --- the user's own categories (Etappe I, Aufgabe 489) -------------------
#
# The list is `user_categories`, the assignments are entries of
# `manual_corrections` - (kind 'category', value MYPATCHES, the name as
# unterkategorie, feinbegriff '': no Feinbegriffe below an own category,
# decision (16) of 2026-10-17 on Bericht 488) - with their derived rows in
# `category_assignments`. Creating, renaming and deleting change the list
# and the assignments together, **one transaction each** (decision (5)):
# the index never holds a name without its assignments or assignments
# under a name the list does not have. Assigning one to a patch is
# `add_correction`, as for any category (decision (6) (a)).
#
# Which names are taken - empty, already there whatever the case, with the
# separator "›" - is `ui/edits.user_category_name`'s business (decision
# (14)); this module only refuses a name the list holds as written (UNIQUE).


#: The entries and the derived rows of one own category, for a WHERE:
#: (kind, value, name) and (Oberkategorie, name). The derived row of a
#: category by hand holds its Begriff in `unterkategorie` (`_insert_derived`).
_OWN_ENTRY = "kind = ? AND value = ? AND unterkategorie = ? AND feinbegriff = ''"
_OWN_ROW = "manual = 1 AND oberkategorie = ? AND unterkategorie = ?"
_OWN_ROW_A = "a.manual = 1 AND a.oberkategorie = ? AND a.unterkategorie = ?"


def user_categories(conn: sqlite3.Connection) -> list[str]:
    """The user's own categories, in the order they were made. Reads
    only. The order they are shown in is the vocabulary's
    (`Vocabulary.with_user_categories`: by name)."""
    return [name for (name,) in conn.execute("SELECT name FROM user_categories ORDER BY id")]


@dataclass(frozen=True)
class UserCategoryCount:
    """What an own category holds - what the question before it is
    deleted names, and what the deletion reports (decisions (3) and (6)
    (b) of 2026-10-17 on Bericht 488)."""

    #: The patches it is assigned to: the contents (raw_hash) of the files
    #: that carry it - a group of byte-identical copies is one patch
    #: (Auftrag Abschnitt 202.2 (4)).
    groups: int = 0
    #: The files that carry it, the byte-identical copies included.
    files: int = 0
    #: Its entries "ohne Datei" - assignments whose file the index no
    #: longer holds (`corrections_without_file`). Deleted with it.
    loose: int = 0


def user_category_count(conn: sqlite3.Connection, name: str) -> UserCategoryCount:
    """What deleting the own category `name` would take now. Reads only.

    Counted over every file of the index that carries it, readable or not
    - what the deletion takes."""
    files, groups = conn.execute(
        "SELECT COUNT(DISTINCT a.file_id), COUNT(DISTINCT f.raw_hash) "
        "FROM category_assignments a JOIN files f ON f.id = a.file_id "
        f"WHERE {_OWN_ROW_A}", (MYPATCHES, name)).fetchone()
    (loose,) = conn.execute(
        f"SELECT COUNT(*) FROM manual_corrections c WHERE {_OWN_ENTRY} "
        "AND NOT EXISTS (SELECT 1 FROM files f WHERE f.path = c.path)",
        (KIND_CATEGORY, MYPATCHES, name)).fetchone()
    return UserCategoryCount(groups=groups, files=files, loose=loose)


def add_user_category(conn: sqlite3.Connection, name: str) -> None:
    """Put `name` on the list of own categories - empty: no patch carries
    it yet. One transaction. `sqlite3.IntegrityError` where the list holds
    it as written; that it is a name that may be taken is the caller's to
    see to (`ui/edits.create_user_category`)."""
    with conn:
        conn.execute("INSERT INTO user_categories (name, created) VALUES (?, ?)",
                     (name, _now()))


def rename_user_category(conn: sqlite3.Connection, old: str, new: str) -> set[int]:
    """Give the own category `old` the name `new`: its row on the list,
    every entry - those "ohne Datei" too - and every derived row, in one
    transaction. Returns the ids of the files whose rows changed. Ids and
    `created` stay. `KeyError` where the list has no `old`; nothing is
    written then."""
    with conn:
        if conn.execute("UPDATE user_categories SET name = ? WHERE name = ?",
                        (new, old)).rowcount != 1:
            raise KeyError(old)
        conn.execute(f"UPDATE manual_corrections SET unterkategorie = ? WHERE {_OWN_ENTRY}",
                     (new, KIND_CATEGORY, MYPATCHES, old))
        touched = {file_id for (file_id,) in conn.execute(
            f"SELECT file_id FROM category_assignments WHERE {_OWN_ROW}", (MYPATCHES, old))}
        conn.execute(f"UPDATE category_assignments SET unterkategorie = ? WHERE {_OWN_ROW}",
                     (new, MYPATCHES, old))
    return touched


def delete_user_category(conn: sqlite3.Connection,
                         name: str) -> tuple[UserCategoryCount, set[int]]:
    """Delete the own category `name`: its row on the list, every entry -
    **those "ohne Datei" included** (decision (6) (b) (i) of 2026-10-17 on
    Bericht 488: a patch that came back would otherwise bring back a
    category that is gone) - and every derived row. Returns what went and
    the ids of the files whose rows changed. `KeyError` where the list has
    no `name`; nothing is written then.

    **One transaction, begun before the counting** (BEGIN IMMEDIATE, as in
    `delete_corrections_in_folder`): what is reported is what went, and no
    read of the folders comes in between. The other categories of the
    patches stay - automatic ones and those made by hand alike."""
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        if conn.execute("SELECT 1 FROM user_categories WHERE name = ?", (name,)).fetchone() is None:
            raise KeyError(name)
        counted = user_category_count(conn, name)
        touched = {file_id for (file_id,) in conn.execute(
            f"SELECT file_id FROM category_assignments WHERE {_OWN_ROW}", (MYPATCHES, name))}
        conn.execute(f"DELETE FROM category_assignments WHERE {_OWN_ROW}", (MYPATCHES, name))
        conn.execute(f"DELETE FROM manual_corrections WHERE {_OWN_ENTRY}",
                     (KIND_CATEGORY, MYPATCHES, name))
        conn.execute("DELETE FROM user_categories WHERE name = ?", (name,))
    except BaseException:
        conn.rollback()
        raise
    conn.commit()
    return counted, touched


@dataclass(frozen=True)
class UserCategoryState:
    """An own category as it stood just before a change to the list -
    creating, renaming, deleting (decision (4) of 2026-10-17 on Bericht
    488, R-a) - and what `restore_corrections` puts back.

    The reach is **every** entry and every derived row of the name,
    wherever they are: deleting and renaming take them all. `row` is None
    where the list did not have the name - undoing its creation takes it
    away again. Renaming is two states, of the old name and of the new
    one; restored last first, the new one goes and the old one comes back
    with its ids."""

    name: str
    #: (id, name, created) of the list, or None.
    row: tuple | None
    #: (id, path, raw_hash, created)
    entries: tuple[tuple, ...]
    #: (id, file_id, path, confidence, herkunft)
    derived: tuple[tuple, ...]
    kind: str = KIND_CATEGORY

    @property
    def files(self) -> int:
        """How many files carried it."""
        return len({row[1] for row in self.derived})


def user_category_state(conn: sqlite3.Connection, name: str) -> UserCategoryState:
    """Read the own category `name` as it stands. Reads only."""
    row = conn.execute("SELECT id, name, created FROM user_categories WHERE name = ?",
                       (name,)).fetchone()
    entries = conn.execute(
        f"SELECT id, path, raw_hash, created FROM manual_corrections WHERE {_OWN_ENTRY} "
        "ORDER BY id", (KIND_CATEGORY, MYPATCHES, name)).fetchall()
    derived = conn.execute(
        "SELECT a.id, a.file_id, f.path, a.confidence, a.herkunft "
        "FROM category_assignments a JOIN files f ON f.id = a.file_id "
        f"WHERE {_OWN_ROW_A} ORDER BY a.id",
        (MYPATCHES, name)).fetchall()
    return UserCategoryState(name=name, row=tuple(row) if row is not None else None,
                             entries=tuple(map(tuple, entries)), derived=tuple(map(tuple, derived)))


def _restore_user_category(conn: sqlite3.Connection, state: UserCategoryState) -> set[int]:
    """Put the own category `state.name` back as it stood: the row of the
    list, every entry and every derived row - the ones there now go first.
    A derived row only where its file still lies at the same path, as in
    `_restore`; `attach_corrections` after it does the rest. The ids of the
    files whose rows may have changed come back."""
    files = {file_id for (file_id,) in conn.execute(
        f"SELECT file_id FROM category_assignments WHERE {_OWN_ROW}", (MYPATCHES, state.name))}
    conn.execute(f"DELETE FROM category_assignments WHERE {_OWN_ROW}", (MYPATCHES, state.name))
    conn.execute(f"DELETE FROM manual_corrections WHERE {_OWN_ENTRY}",
                 (KIND_CATEGORY, MYPATCHES, state.name))
    conn.execute("DELETE FROM user_categories WHERE name = ?", (state.name,))
    if state.row is not None:
        row_id, name, created = state.row
        conn.execute("INSERT INTO user_categories (id, name, created) VALUES (?, ?, ?)",
                     (_free_id(conn, "user_categories", row_id), name, created))
    for entry_id, path, digest, created in state.entries:
        conn.execute(
            "INSERT OR IGNORE INTO manual_corrections "
            "(id, kind, value, unterkategorie, feinbegriff, path, raw_hash, created) "
            "VALUES (?, ?, ?, ?, '', ?, ?, ?)",
            (_free_id(conn, "manual_corrections", entry_id), KIND_CATEGORY, MYPATCHES,
             state.name, path, digest, created))
    for row_id, file_id, path, confidence, herkunft in state.derived:
        if conn.execute("SELECT 1 FROM files WHERE id = ? AND path = ?",
                        (file_id, path)).fetchone() is None:
            continue
        conn.execute(
            "INSERT INTO category_assignments (id, file_id, oberkategorie, unterkategorie, "
            "confidence, herkunft, manual, feinbegriff) VALUES (?, ?, ?, ?, ?, ?, 1, NULL)",
            (_free_id(conn, "category_assignments", row_id), file_id, MYPATCHES, state.name,
             confidence, herkunft))
        files.add(file_id)
    return files


def get_meta(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


#: Fingerprint of the own-patches folder at the time it was last read.
META_OWN_FINGERPRINT = "own_folder_fingerprint"

#: Which `modules.similarity.VECTOR_FORMAT` the stored structure vectors
#: were built with. Absent in an index built before 2026-08-15, which is
#: read as "not the current one" and is correct - those vectors are the
#: unstamped version 1.
META_VECTOR_FORMAT = "structure_vector_format"

#: Which `categorize.pipeline.CLASSIFICATION_FORMAT` the automatic
#: category and tag rows were made with. Written by every pipeline run.
#: Absent in an index classified before Aufgabe 380, which is read as "not
#: the current one" - those rows still carry the Oberkategorie Arp.
META_CLASSIFICATION_FORMAT = "classification_format"

#: The sha256 of the reference table the automatic rows were made with
#: (categorize/reference.table_checksum; "" when the package carries
#: none). Written by every pipeline run, next to the classification stamp.
#: N3 of Auftrag 204.5 F5 (decided again for Form S2 in 208.3, Frage 8):
#: step 2b stores Begriff and Feinbegriff from the table on its rows, so a
#: different table - a new release, or the table regenerated after a
#: change to begriffe.py - must classify once more, though no file and no
#: rule changed. Absent in an index from before Aufgabe 400, which is read
#: as "" and differs as soon as the package carries a table.
META_REFERENCE_TABLE = "reference_table"

#: Which `index.build.THIRD_LEVEL_FORMAT` the column `files.third_level`
#: was filled by. Absent in an index from before Aufgabe 383, whose column
#: is NULL everywhere; the startup rescan then derives it once from the
#: stored paths (index/build.adopt_third_level).
META_THIRD_LEVEL_FORMAT = "third_level_format"

#: Which `index.build.TREE_FORMAT` the columns tree, category, subcategory
#: and third_level were derived by. Absent in an index from before Aufgabe
#: 386, which knew the two collections only as the first folder below a
#: read folder; the startup rescan then derives the four again from the
#: stored paths (index/build.adopt_trees) - no file is read.
META_TREE_FORMAT = "tree_format"
