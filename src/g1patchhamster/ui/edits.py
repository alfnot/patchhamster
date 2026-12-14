"""Manual corrections: what the Auftraggeber decides after listening.

Auftrag Abschnitt 2 promises that manual corrections are permanent. For a
long time that rested on the `manual` flag on both assignment tables and
the rule that the pipeline only ever replaces `manual = 0` rows - which did
not hold: a file that vanished, was renamed, or left the folder list took
its corrections with it (Bericht 349, eleven ways). Since Auftrag Abschnitt
196, Etappe 1, a correction lives in its own table, `manual_corrections`,
found by path and then by content; the `manual = 1` rows are derived from
it (see `index/db.attach_corrections`).

**A correction holds for every byte-identical copy** (Entscheid 2): adding
one writes it to each copy, and `×` takes it back from each copy
(Entscheid 12). The functions keep their one-row signatures and return the
one row they were given; `mirror` brings the other copies' list rows up to
date. Undoing a change is `ui/undo.py` (Etappe 2).

**A category, a tag or an author can be set on the ticked patches of the
list, and taken back from them** (Aufgabe 491, M1, decision of 2026-10-17
that lifts Auftrag Abschnitt 196.6 Nr. 18 and 218.3 (8); the author since
Aufgabe 569, F-1): `checked_reach` reads what it would reach on them,
`change_folder` writes it in one transaction, as if it had been done at
each. **A whole folder is a selection since Aufgabe 569** (decision E-5 of
2026-10-28): "Alle 19 im Ordner … auswählen" ticks its patches, and this way
applies to them. Up to Aufgabe 568 a folder had a reach of its own
(`folder_reach`, Etappe H3, Aufgabe 446); `FolderReach` and `change_folder`
keep the name of that way, which they were made for.

Qt-free, like the rest of `ui/data.py`'s layer: a correction is a database
fact, not a widget event, and it is worth being able to test it as one.

**Confidence is "hoch" and Herkunft is "manuell".** A person who has heard
the patch is the best evidence this archive will ever have - better than a
curated folder name, which is why manual rows also outrank everything in
the confidence filter. Auftrag 11.1 requires the Herkunft precisely so that
this can be told apart from a guess, and "manuell" is the honest word.

**Tags may be free-form here.** The controlled vocabulary in
`categorize/tags.py` governs *automatic* tagging, so that filtering does not
splinter across three spellings of the same idea. Auftrag Abschnitt 2 lets
the user invent their own, and a person typing a word means it - decided by
the Auftraggeber on 2026-08-07.

**A category by hand names an entry of the vocabulary** (Etappe H, Aufgabe
444; Auftrag Abschnitt 198.3 N13): an Oberkategorie alone - "ohne Begriff"
-, a Begriff below it, or a Feinbegriff below a Begriff. Unlike a tag it is
not free-form: only what `categorize/begriffe.VOCABULARY` has is taken, and
a Feinbegriff only below a Begriff - the ones below "ohne Begriff" are a
sound character, set by hand as a tag (decision of 2026-10-11 on Bericht
438, Frage 1 (b)). Several by hand may stand in one Oberkategorie (Frage 8
(b)); only the same one twice is refused.

**A category by hand takes precedence within its Oberkategorie** (Auftrag
Abschnitt 202.2 (14)): in display and filter it replaces the automatic
assignments of the same Oberkategorie, which are hidden, not deleted -
deleting one would not last, the next reindex regenerates every `manual =
0` row by design. So confirming by hand what the heuristic found is no
longer refused: it is how a guess becomes a decision. `×` on the last one by
hand of an Oberkategorie brings the automatic ones back. Where that is
settled is `ui/data.settle` (by way of `by_precedence`); the functions here
hand every changed row through it.

**What this did NOT do up to Aufgabe 596:** take away a wrong automatic
assignment of *another* Oberkategorie. Where the heuristic says "Lead" and
the patch is a bass, "Bass" by hand comes in beside it and "Lead" stays
(Bericht 438, Grauzone). **Since Aufgabe 596 an automatic category can be
rejected** (decision (c) of 2026-10-31 on Bericht 594, F-2):
`reject_category` takes the one entry away from the file and every
byte-identical copy, the others stay, and the patch may become "ohne
Kategorie"; `unreject_category` lets it count again. Nothing automatic is
deleted - a rejection is an entry of its own (`index/db.KIND_REJECTED`),
and the rows leave out what it names (`ui/data.settle`). The `×` that
calls it stands at each automatic box on the right since Aufgabe 597 (S3 of
Bericht 595), "↶" at a removed one; the frame (S4) is a later step.

**An author can be set by hand too** (Etappe H4, Aufgabe 464; decisions of
2026-10-11 on Bericht 438, Frage 4, and of 2026-10-15): one per file, a
new one in place of the old, **for the one file only** - not for a
byte-identical copy, not for a twin -, and found by its path alone. So it
is not mirrored onto copies, and for the ticked patches it reaches the
ticked files and nothing else (`author_reach`; up to Aufgabe 568 the files
of a whole folder, `author_folder_reach`).
"""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass

from g1patchhamster import provenance
from g1patchhamster.categorize.tags import HERKUNFT_MANUELL
from g1patchhamster.index import db
from g1patchhamster.index.db import (
    KIND_AUTHOR,
    KIND_CATEGORY,
    KIND_TAG,
    AuthorState,
    CorrectionState,
    add_correction,
    add_corrections,
    add_rejection,
    authors_by_hand,
    author_state,
    automatic_in_force,
    corrections_state,
    remove_correction,
    remove_corrections,
    remove_rejection,
)
from g1patchhamster.categorize.begriffe import VOCABULARY, Vocabulary
from g1patchhamster.ui.data import (
    Assignment,
    Entry,
    PatchRow,
    TagAssignment,
    manual_entry,
    rejected_entries,
    rejection_entry,
    settle,
    with_author_by_hand,
)

CONFIDENCE_MANUAL = provenance.CONFIDENCE_HIGH


class AlreadyPresent(Exception):
    """The patch already carries this category, tag or author by hand.

    Not an error the user needs to fear, but adding a second identical row
    would make the detail panel repeat itself and the chip appear twice.
    For a category it is the same entry - Oberkategorie, Begriff and
    Feinbegriff - made by hand a second time; that an automatic assignment
    says the same is no obstacle (see the module docstring).
    """


class NotInVocabulary(ValueError):
    """The category is no entry a category by hand may name: not in the
    vocabulary, or a Feinbegriff without a Begriff."""


# --- categories -------------------------------------------------------


def add_category(conn: sqlite3.Connection, row: PatchRow, oberkategorie: str,
                 begriff: str | None = None, feinbegriff: str | None = None,
                 vocabulary: Vocabulary = VOCABULARY) -> PatchRow:
    """Record a hand-made category and return the updated row.

    The Oberkategorie alone is "ohne Begriff"; `begriff` and `feinbegriff`
    name an entry below it. The automatic assignments of the Oberkategorie
    are hidden on the row returned (`PatchRow.hidden`).

    A new PatchRow rather than a mutation: the dataclass is frozen, and the
    table model compares rows by identity when it swaps them in.
    """
    check_category(oberkategorie, begriff, feinbegriff, vocabulary)
    entry = (oberkategorie, begriff, feinbegriff)
    if any(a.manual and manual_entry(a) == entry for a in row.assignments):
        raise AlreadyPresent(oberkategorie)

    assignment = Assignment(
        oberkategorie=oberkategorie,
        unterkategorie=begriff,
        confidence=CONFIDENCE_MANUAL,
        herkunft=HERKUNFT_MANUELL,
        manual=True,
        begriff=begriff,
        feinbegriff=feinbegriff,
    )
    add_correction(conn, kind=KIND_CATEGORY, value=oberkategorie,
                   file_id=row.file_id, path=row.path, raw_hash=row.raw_hash,
                   unterkategorie=begriff or "", feinbegriff=feinbegriff or "")
    return _with_assignments(row, row.stored_assignments + (assignment,))


def check_category(oberkategorie: str, begriff: str | None, feinbegriff: str | None,
                   vocabulary: Vocabulary = VOCABULARY) -> None:
    """Raise `NotInVocabulary` unless this is an entry a category by hand
    may name. The one check both ways of making one go through - at one
    patch (`add_category`) and for the ticked patches (`checked_reach`)."""
    if (feinbegriff is not None and begriff is None) or not vocabulary.has(
            oberkategorie, begriff, feinbegriff):
        raise NotInVocabulary((oberkategorie, begriff, feinbegriff))


def remove_category(conn: sqlite3.Connection, row: PatchRow, oberkategorie: str,
                    begriff: str | None = None, feinbegriff: str | None = None) -> PatchRow:
    """Take back a hand-made category, from every byte-identical copy:
    exactly the one entry - the Oberkategorie alone is the one "ohne
    Begriff", not every one by hand below it. Automatic ones are never
    deleted; the ones this category hid are back in `assignments` once no
    other by hand stands in the Oberkategorie."""
    remove_correction(conn, kind=KIND_CATEGORY, value=oberkategorie,
                      file_id=row.file_id, path=row.path, raw_hash=row.raw_hash,
                      unterkategorie=begriff or "", feinbegriff=feinbegriff or "")
    entry = (oberkategorie, begriff, feinbegriff)
    kept = tuple(a for a in row.stored_assignments
                 if not (a.manual and manual_entry(a) == entry))
    return _with_assignments(row, kept)


def _with_assignments(row: PatchRow, stored: tuple[Assignment, ...],
                      rejected: Iterable[Entry] | None = None) -> PatchRow:
    """`row` with these assignments - all of the file's, in stored order -
    split by rejection and precedence as a fresh load would split them.
    `rejected` the entries rejected on it, those of `row` where None."""
    shown, hidden, gone = settle(
        stored, rejected_entries(row) if rejected is None else rejected)
    return _replace(row, assignments=shown, hidden=hidden, rejected=gone)


# --- an automatic category rejected (Aufgabe 596) ----------------------


class NotAutomatic(ValueError):
    """The assignment is one made by hand: `×` takes it back
    (`remove_category`), it is not rejected."""


def reject_category(conn: sqlite3.Connection, row: PatchRow,
                    assignment: Assignment) -> PatchRow:
    """Reject an automatic category of `row`, on the file and on every
    byte-identical copy (decision D1 of 2026-10-31 on Bericht 595, F-3) -
    one transaction (`index/db.add_rejection`). Returns the updated row.

    The entry is the one shown (K1, F-2): every automatic assignment of the
    file that names it goes, whatever step brought it, and so does one that
    comes in later. A second place rejects the assignment it is made from
    (F-6; `data.rejection_entry`). The other copies' list rows are brought
    up to date by `mirror`."""
    if assignment.manual:
        raise NotAutomatic(assignment.oberkategorie)
    entry = rejection_entry(assignment)
    add_rejection(conn, value=entry[0], file_id=row.file_id, path=row.path,
                  raw_hash=row.raw_hash, unterkategorie=entry[1] or "",
                  feinbegriff=entry[2] or "")
    return _with_assignments(row, row.stored_assignments, rejected_entries(row) | {entry})


def unreject_category(conn: sqlite3.Connection, row: PatchRow, entry: Entry) -> PatchRow:
    """Let the rejected `entry` (Oberkategorie, Begriff, Feinbegriff) count
    again, on the file and on every byte-identical copy - one transaction
    (`index/db.remove_rejection`). Returns the updated row. The way back
    that is not Strg+Z (decision B-b of 2026-10-31 on Bericht 595, F-4) -
    "↶" at the removed box on the right since Aufgabe 597."""
    remove_rejection(conn, value=entry[0], file_id=row.file_id, path=row.path,
                     raw_hash=row.raw_hash, unterkategorie=entry[1] or "",
                     feinbegriff=entry[2] or "")
    return _with_assignments(row, row.stored_assignments, rejected_entries(row) - {entry})


# --- the user's own categories (Etappe I, Aufgabe 489) ----------------
#
# Made, renamed and deleted here; assigned to a patch like any category by
# hand (`add_category` with the vocabulary of the index, which has them:
# `ui/data.index_vocabulary`), also for the ticked patches (`checked_reach`) -
# decision (6) (a) of 2026-10-17 on Bericht 488. Each of the three is one
# transaction in the index (`index/db.py`) and one step of Rückgängig
# (`ui/undo.py`, decision (4)).


class NameRefused(ValueError):
    """A name an own category may not have (decision (14) of 2026-10-17
    on Bericht 488). The subclass says why."""


class EmptyName(NameRefused):
    """Nothing is left once the blanks at either end are gone."""


class NameTaken(NameRefused):
    """Another own category has this name - whatever the case of its
    letters: "live-set" beside "Live-Set" would be two rows that read as
    one."""


class NameWithSeparator(NameRefused):
    """The name holds "›", which stands between the steps of a path -
    "Eigene Kategorien › Live › Set" could not be told from a Feinbegriff
    (`texts.PATH_SEPARATOR`)."""


class NameUnchanged(NameRefused):
    """Renamed to the name it has: nothing to write, no step."""


#: The separator of a path without its blanks - the sign of
#: `texts.PATH_SEPARATOR`, written out: a text read from `texts` when this
#: module is imported would be frozen in one language
#: (tests/test_texts.py). tests/test_user_categories.py keeps the two equal.
SEPARATOR = "›"


def user_category_name(name: str, existing: Iterable[str], renaming: str | None = None) -> str:
    """`name` as an own category is stored: the blanks at either end taken
    away, nothing else changed - no length limit (decision (14)); a long
    name is cut with "…" where it is shown, as every name is. Refused
    (`NameRefused`) where nothing is left, where it holds "›", and where
    one of `existing` has it, the case of the letters aside. `renaming` is
    the name it has now, left out of that comparison - "live-set" for
    "Live-Set" changes the case and takes no other's name."""
    name = name.strip()
    if not name:
        raise EmptyName(name)
    if SEPARATOR in name:
        raise NameWithSeparator(name)
    folded = name.casefold()
    if any(other.casefold() == folded for other in existing if other != renaming):
        raise NameTaken(name)
    return name


def create_user_category(conn: sqlite3.Connection, name: str) -> str:
    """Make an own category with no patch in it and return its name as
    stored (`user_category_name`, against the list of the index). One
    transaction."""
    name = user_category_name(name, db.user_categories(conn))
    db.add_user_category(conn, name)
    return name


def rename_user_category(conn: sqlite3.Connection, old: str,
                         new: str) -> tuple[str, set[int]]:
    """Give the own category `old` the name `new`, at every patch that
    carries it and in its entries "ohne Datei" too - one transaction.
    Returns the name as stored and the ids of the files whose list rows
    change (`ui/undo.refreshed` reads them back). `NameUnchanged` where it
    is the name it has."""
    new = user_category_name(new, db.user_categories(conn), renaming=old)
    if new == old:
        raise NameUnchanged(new)
    return new, db.rename_user_category(conn, old, new)


def delete_user_category(conn: sqlite3.Connection,
                         name: str) -> tuple[db.UserCategoryCount, set[int]]:
    """Delete the own category `name`, its assignments at every patch and
    those "ohne Datei" (decision (6) (b) (i)) - one transaction. The other
    categories of the patches stay. Returns what went - patches, files,
    entries "ohne Datei", what the question before it names
    (`db.user_category_count`) - and the ids of the files whose list rows
    change."""
    return db.delete_user_category(conn, name)


# --- tags -------------------------------------------------------------


def tag_value(tag: str) -> str:
    """A typed tag as it is stored. Also what the undo history records
    (`ui/undo.py`), so both name the same correction.

    **Blanks become a hyphen** (decision P6 of 2026-10-13, Aufgabe 448):
    "test 448" is stored as "test-448" - the form of the tag "soft-attack"
    of the vocabulary (categorize/tags.py; decision of 2026-10-12). Several
    in a row are one hyphen, those at either end are dropped; a tab or a
    line break counts as a blank. The one place a tag by hand gets its
    form, for the tag field at one patch and for the ticked patches alike
    (`add_tag`, `checked_reach`).

    **A "#" typed in front is dropped** (Aufgabe 566, B-1): "#test" is
    stored as "test", as every tag of the index is (Bericht 566, B-5:
    none with a "#"), and every place that shows a tag puts the one "#"
    before it. Until then "#test" was stored as typed and shown as
    "##test". Only in front: a "#" inside a word stays.

    Only what is set from now on: an entry stored with a blank before
    Aufgabe 448 stays as it is, and `×` beside it takes it back under the
    name it has (`remove_tag` is handed the stored tag, not a typed one)."""
    return "-".join(tag.strip().lstrip("#").split()).lower()


def add_tag(conn: sqlite3.Connection, row: PatchRow, tag: str) -> PatchRow:
    tag = tag_value(tag)
    if not tag:
        raise ValueError("leerer Tag")
    if tag in {t.tag for t in row.tags}:
        raise AlreadyPresent(tag)

    assignment = TagAssignment(
        tag=tag, confidence=CONFIDENCE_MANUAL, herkunft=HERKUNFT_MANUELL, manual=True,
    )
    add_correction(conn, kind=KIND_TAG, value=tag,
                   file_id=row.file_id, path=row.path, raw_hash=row.raw_hash)
    return _replace(row, tags=row.tags + (assignment,))


def remove_tag(conn: sqlite3.Connection, row: PatchRow, tag: str) -> PatchRow:
    remove_correction(conn, kind=KIND_TAG, value=tag,
                      file_id=row.file_id, path=row.path, raw_hash=row.raw_hash)
    kept = tuple(t for t in row.tags if not (t.manual and t.tag == tag))
    return _replace(row, tags=kept)


# --- the author (Etappe H4, Aufgabe 464) ------------------------------


def author_value(name: str) -> str:
    """A typed author as it is stored: the blanks at either end taken
    away, nothing else changed - a name is the user's, in their spelling.
    '' sets nothing."""
    return name.strip()


def set_author(conn: sqlite3.Connection, row: PatchRow, name: str) -> PatchRow:
    """Set `name` as the author by hand of the one file of `row`, in place
    of one set before, and return the updated row. Refused as
    `AlreadyPresent` where the row carries that very name by hand, and with
    `ValueError` where nothing is left of it."""
    name = author_value(name)
    if not name:
        raise ValueError("leerer Autor")
    if row.author_by_hand and row.author == name:
        raise AlreadyPresent(name)
    db.set_author(conn, file_id=row.file_id, path=row.path, value=name)
    return with_author_by_hand(row, name)


def remove_author(conn: sqlite3.Connection, row: PatchRow) -> PatchRow:
    """`×` beside the author by hand: take it away from the one file; the
    row shows the author of its path or of a twin again."""
    db.remove_author(conn, file_id=row.file_id, path=row.path)
    return with_author_by_hand(row, None)


# --- the other copies in the list -------------------------------------


def copies_in(rows: list[PatchRow], row: PatchRow) -> list[PatchRow]:
    """The byte-identical copies of `row` among `rows`, without `row` itself.

    The same key as `add_correction` uses in the database - raw_hash, never
    normalized_hash (Entscheid 2)."""
    if not row.raw_hash:
        return []
    return [other for other in rows
            if other is not row and other.raw_hash == row.raw_hash]


def mirror(copy: PatchRow, before: PatchRow, after: PatchRow) -> PatchRow:
    """Apply to `copy` the hand-made change that turned `before` into `after`.

    What the database did to the copy, repeated on its list row: a manual
    category or tag that `after` gained is added unless the copy already
    carries it by hand; one that `after` lost goes. A category is the one
    entry - Oberkategorie, Begriff and Feinbegriff. Automatic rows are
    left as they are, as in the database - and hidden or shown again by
    precedence, as on `after`. Returns `copy` itself when nothing changes,
    a new row otherwise.

    **The copy keeps its own author** - by hand or not (Etappe H4, Aufgabe
    464): an author by hand is not a copy's, and the new row is the copy's
    own with the categories and tags changed."""
    def manual_names(items, name):
        return {name(item) for item in items if item.manual}

    def carry(items, old, new, name):
        gone = manual_names(old, name) - manual_names(new, name)
        mine = manual_names(items, name)
        added = tuple(item for item in new
                      if item.manual and name(item) not in manual_names(old, name)
                      and name(item) not in mine)
        kept = tuple(item for item in items if not (item.manual and name(item) in gone))
        return kept + added

    # A rejection gained or lost goes to the copy as well (Aufgabe 596,
    # D1), as far as the copy carries what it names.
    rejected = ((rejected_entries(copy) | (rejected_entries(after) - rejected_entries(before)))
                - (rejected_entries(before) - rejected_entries(after)))
    assignments, hidden, gone = settle(carry(
        copy.stored_assignments, before.stored_assignments, after.stored_assignments,
        manual_entry), rejected)
    tags = carry(copy.tags, before.tags, after.tags, lambda t: t.tag)
    if (assignments == copy.assignments and hidden == copy.hidden and gone == copy.rejected
            and tags == copy.tags):
        return copy
    return _replace(copy, assignments=assignments, hidden=hidden, rejected=gone, tags=tags)


def _replace(row: PatchRow, **changes) -> PatchRow:
    return PatchRow(**{**row.__dict__, **changes})


# --- many patches at once (Etappe H3, Aufgabe 446; Aufgabe 491) --------


def folder_of(row: PatchRow) -> str:
    """The folder of a patch: the one its file lies in (decision of
    2026-10-11 on Bericht 438, Frage 2 (1) (a)) - "Alle 19 im Ordner …
    auswählen" in the context menu of the list (Aufgabe 569, E-5)."""
    return os.path.dirname(row.path)


def listed_in_folder(rows: Iterable[PatchRow], folder: str) -> int:
    """How many readable patches among `rows` lie directly in `folder`,
    without the folders below - the number "Alle 19 im Ordner … auswählen"
    names (Aufgabe 569, E-5), as the header of the folder's section did up
    to Aufgabe 568 (decision N11 of 2026-10-13, Aufgabe 447).

    Counted in the rows the list holds, not read from the index: it is
    asked at every right click, and the list is in memory."""
    if not folder:
        return 0
    prefix = folder if folder.endswith(os.sep) else folder + os.sep
    start = len(prefix)
    return sum(1 for row in rows
               if row.ok and row.path.startswith(prefix) and os.sep not in row.path[start:])


@dataclass(frozen=True)
class FolderReach:
    """What a category or a tag by hand for the ticked patches of the list
    would reach (`checked_reach`, Aufgabe 491) - read before the change, for
    the question that names it and for the step that can take it back.

    `file_ids` are the ticks the index holds, and `in_folder` counts them;
    the change holds for every byte-identical copy of each, wherever it
    lies. **Nothing is kept about the selection**: every file gets an entry
    of its own, as if it had been set at each.

    Made for a whole folder (Etappe H3, Aufgabe 446), whose way is gone
    since Aufgabe 569 (E-5): `folder` is '' and `below` 0 since then, and
    the names keep the word.
    """

    #: '' since Aufgabe 569 (the folder's way is gone).
    folder: str
    #: The ticked files the index holds as readable.
    file_ids: tuple[int, ...]
    #: 0 since Aufgabe 569: up to 568 the readable files in folders below
    #: the folder, not part of the change.
    below: int
    #: The correction as it stands on those files and their copies:
    #: `state.files` counts them all, `state.derived` holds a row for each
    #: that carries the correction by hand.
    state: CorrectionState
    #: Setting a category: how many automatic assignments of its
    #: Oberkategorie count today on those files and their copies, and are
    #: hidden once it is set (Auftrag Abschnitt 202.2 (14); decision N12 of
    #: 2026-10-13). 0 for a tag - tags hide nothing.
    replaced: int = 0

    @property
    def in_folder(self) -> int:
        return len(self.file_ids)

    @property
    def copies(self) -> int:
        """Byte-identical copies that lie somewhere else."""
        return self.state.files - len(self.file_ids)

    @property
    def by_hand(self) -> int:
        """How many of all those files carry the correction by hand."""
        return len({row[1] for row in self.state.derived})

    @property
    def by_hand_in_folder(self) -> int:
        inside = set(self.file_ids)
        return len({row[1] for row in self.state.derived if row[1] in inside})


@dataclass(frozen=True)
class AuthorReach:
    """What an author by hand for the ticked patches would reach (decision
    F-1 of 2026-10-28, Aufgabe 569) - the ticked files and **no copy**: it
    holds for each file alone (decision of 2026-10-11 on Bericht 438, Frage
    4 (4)), as it did for the files of a whole folder up to Aufgabe 568
    (`AuthorFolderReach`, Etappe H4, Aufgabe 464). The names the window and
    the question read are those of `FolderReach`; `folder` is '' and `below`
    0."""

    #: '' since Aufgabe 569 (the folder's way is gone).
    folder: str
    #: The ticked files the index holds as readable.
    file_ids: tuple[int, ...]
    #: 0 since Aufgabe 569: up to 568 the readable files in folders below
    #: the folder, not part of the change.
    below: int
    #: The authors by hand at those files' paths as they stand.
    state: AuthorState
    #: The name to set or take back, as stored.
    value: str
    #: Files whose author by hand is `value` already.
    by_hand: int = 0
    #: Files with another author by hand - setting replaces it. The
    #: question no longer names it (Aufgabe 465, R1); until then it did, and
    #: the automatic authors replaced as well, which the window counted.
    replaced_own: int = 0

    @property
    def in_folder(self) -> int:
        return len(self.file_ids)

    @property
    def copies(self) -> int:
        return 0

    @property
    def by_hand_in_folder(self) -> int:
        return self.by_hand


def author_reach(conn: sqlite3.Connection, file_ids: Iterable[int], value: str) -> AuthorReach:
    """Read what the author by hand `value` would reach on these files -
    the ticked ones the index holds as readable (`db.readable_ids`), and no
    copy (decision F-1 of 2026-10-28, Aufgabe 569; read as
    `author_folder_reach` read a folder up to Aufgabe 568). `value` is taken
    as `author_value` stores it, an empty one refused (`ValueError`). Reads
    only."""
    value = author_value(value)
    if not value:
        raise ValueError("leerer Autor")
    file_ids = db.readable_ids(conn, file_ids)
    paths = [path for _id, path in db.paths_of(conn, file_ids)]
    state = author_state(conn, paths)
    standing = authors_by_hand(conn, paths)
    return AuthorReach(
        folder="", file_ids=tuple(file_ids), below=0, state=state, value=value,
        by_hand=sum(1 for name in standing.values() if name == value),
        replaced_own=sum(1 for name in standing.values() if name != value))


def checked_reach(conn: sqlite3.Connection, file_ids: Iterable[int], kind: str, value: str,
                  begriff: str | None = None, feinbegriff: str | None = None,
                  vocabulary: Vocabulary = VOCABULARY) -> FolderReach | AuthorReach:
    """What `kind` and `value` would reach on the ticked patches of the
    list (Aufgabe 491, M1; Bericht 438, D.7): `file_ids` are the ticks. A
    category or a tag holds for every byte-identical copy of each
    (`_reach_of`); a tick the index no longer holds as a readable file is
    passed by (`db.readable_ids`). A category is checked against the
    vocabulary as at one patch (`NotInVocabulary`); a tag is taken as
    `tag_value` stores it, an empty one refused (`ValueError`).

    **An author reaches the ticked files alone** (`author_reach`; decision
    F-1 of 2026-10-28, Aufgabe 569) - up to Aufgabe 568 the ticks were no
    way to set one (M-1), and a whole folder was. Reads only;
    `change_folder` writes it."""
    if kind == KIND_AUTHOR:
        return author_reach(conn, file_ids, value)
    return _reach_of(conn, "", db.readable_ids(conn, file_ids), 0, kind, value, begriff,
                     feinbegriff, vocabulary)


def _reach_of(conn: sqlite3.Connection, folder: str, file_ids: list[int], below: int, kind: str,
              value: str, begriff: str | None, feinbegriff: str | None,
              vocabulary: Vocabulary) -> FolderReach:
    """The reach of a category or a tag on `file_ids` and their copies
    (`checked_reach`; up to Aufgabe 568 also `folder_reach`)."""
    if kind == KIND_CATEGORY:
        check_category(value, begriff, feinbegriff, vocabulary)
    else:
        value, begriff, feinbegriff = tag_value(value), None, None
        if not value:
            raise ValueError("leerer Tag")
    state = corrections_state(conn, kind=kind, value=value, file_ids=file_ids,
                              unterkategorie=begriff or "", feinbegriff=feinbegriff or "")
    replaced = (automatic_in_force(conn, oberkategorie=value, file_ids=file_ids)
                if kind == KIND_CATEGORY else 0)
    return FolderReach(folder=folder, file_ids=tuple(file_ids), below=below, state=state,
                       replaced=replaced)


def change_folder(conn: sqlite3.Connection, reach: FolderReach | AuthorReach, *,
                  added: bool) -> set[int]:
    """Set (`added`) or take back the correction `reach` was read for, on
    every file it reached and every byte-identical copy - one
    transaction (`index/db.add_corrections`, `remove_corrections`).
    Returns the ids of the files it changed: a file that already carried
    the correction by hand is left as it is and is not among them, and
    neither is one that had nothing to take back.

    The list rows are not touched here - `ui/undo.refreshed` reads the
    changed ones back in one pass.

    **A tag goes onto a file that already carries it automatically too** -
    unlike `add_tag`, which refuses the one patch it is asked for. A
    correction holds for the whole group of byte-identical copies or for
    none of them (Entscheid 2): `attach_corrections` gives every copy its
    entry at the next read, so a file left out here would get the tag by
    hand then.

    **An author goes onto the ticked files alone**, in place of another
    one by hand; taken back, it goes only where it is that name
    (`index/db.set_authors`, `remove_authors`)."""
    if isinstance(reach, AuthorReach):
        change_authors = db.set_authors if added else db.remove_authors
        return change_authors(conn, value=reach.value, file_ids=reach.file_ids)
    state = reach.state
    change = add_corrections if added else remove_corrections
    return change(conn, kind=state.kind, value=state.value, file_ids=reach.file_ids,
                  unterkategorie=state.unterkategorie, feinbegriff=state.feinbegriff)
