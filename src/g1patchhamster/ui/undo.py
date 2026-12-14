"""Rückgängig for hand-made corrections (Auftrag Abschnitt 196, Entscheid 4).

`×` in the detail panel removes a correction without asking, and since
Etappe 1 it removes it from every byte-identical copy (Entscheid 12). The
Auftraggeber's answer to both (2026-09-29): no question, **Rückgängig**
instead - Strg+Z and a button in the notice strip, for every hand-made
change since the program started, adding as well as removing. The history
lives in memory and ends with the program.

**A step is one action as the user took it**: one correction added or
removed, together with all the copies it reached. It holds the state
*before* - `index/db.CorrectionState` - and undoing it puts that state
back (`index/db.restore_corrections`). A step can hold several states.
**A change on the ticked patches is one step too** (Aufgabe 491, M1; for a
whole folder since Etappe H3, Aufgabe 446, decision of 2026-10-11 on
Bericht 438, Frage 2 (5) (a) - a folder is a selection since Aufgabe 569,
E-5): one Strg+Z takes it back from every file it reached - its one state
holds them all (`index/db.corrections_state`).

**An author by hand is undone the same way** (Etappe H4, Aufgabe 464):
setting, replacing, removing and the change on the ticked patches (since
Aufgabe 569, F-1; up to 568 for a folder), each one step.
Its state before is the names at the paths it reached
(`index/db.AuthorState`).

**So is a rejection of an automatic category** (Aufgabe 596, the core
for the `×` of S3 and S4): its state before is a `CorrectionState` of the
kind `KIND_REJECTED` - the entries of the rejection in the reach, no
derived rows - read by `before` like that of a category by hand.

**So are the three changes to the list of own categories** (Etappe I,
Aufgabe 489; decision (4) of 2026-10-17 on Bericht 488, R-a): creating,
renaming and deleting one, each one step (`Step.change`). Its state before
is the own category as it stood - its row on the list, every entry and
every derived row (`index/db.UserCategoryState`, `before_user_categories`):
creating has the name absent, deleting has it whole, renaming has both
names. **Creating one and assigning it to a patch at once is one step
too**: its `before` holds the absent name and the state of the
correction. Undone, such a step changes the vocabulary as well - the
caller reads it anew (`ui/data.index_vocabulary`).

**What Enter in the frame at the cell writes is one step too** (Aufgabe
600, E3): categories by hand taken back, automatic ones removed and one
added, each with its state in `before`, the parts in `Step.changed`.

**Several fields set with one click are one step too** (Aufgabe 565, F-8):
a category, a tag and an author - at one patch or on the ticked patches (up
to Aufgabe 568 also for a whole folder) - each with its state in `before`, the parts after the first
in `Step.also`. One Strg+Z takes all of them back.

Qt-free, like `ui/edits.py`: the history is a list, and a correction is a
database fact.

**No Wiederholen (Strg+Y).** It would need the state *after* the change as
well - a second `correction_state` once the change is written - and a second
list that every new change empties. Not asked for, so not built.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass

from g1patchhamster.index.db import (
    KIND_AUTHOR,
    AuthorState,
    CorrectionState,
    UserCategoryState,
    author_state_of,
    authors_by_hand,
    correction_state,
    in_lists,
    rejections_by_path,
    restore_corrections,
    user_category_state,
)
from g1patchhamster.ui.data import (
    PatchRow,
    TagAssignment,
    assignments_with_begriffe,
    settle,
    with_author_by_hand,
)


#: What a step did to the list of own categories (`Step.change`).
CREATED = "created"
RENAMED = "renamed"
DELETED = "deleted"


@dataclass(frozen=True)
class Step:
    """One hand-made change, undoable as a whole."""

    #: KIND_CATEGORY, KIND_TAG, KIND_AUTHOR or KIND_REJECTED, for the notice.
    kind: str
    #: The value as stored - the Oberkategorie, the tag after
    #: `edits.tag_value`, or the author's name. A category is named in
    #: full by this, `begriff` and `feinbegriff` below.
    value: str
    #: True if the step added the correction, False if it removed it -
    #: for an own category: created, or renamed, against deleted.
    added: bool
    #: How many files the step covered, as the notice names them.
    files: int
    #: What to put back, restored last first.
    before: tuple[CorrectionState | AuthorState | UserCategoryState, ...]
    #: Begriff and Feinbegriff of a category made by hand, None for none
    #: (Aufgabe 444) - with `value` the entry the notice names by its path.
    begriff: str | None = None
    feinbegriff: str | None = None
    #: For an author at one patch (Aufgabe 465, T4 and T5), what the
    #: notice names beside it: set, the other name by hand it replaced;
    #: taken away, the author that holds again. None for none. For an own
    #: category renamed, the name it had.
    other: str | None = None
    #: For a change to the list of own categories (Etappe I, Aufgabe 489):
    #: CREATED, RENAMED or DELETED - `kind` is then KIND_CATEGORY, `value`
    #: MyPatches and `begriff` the name (after renaming, the new one). None
    #: for every other step.
    change: str | None = None
    #: For an own category deleted (Aufgabe 491, S-6): how many of its
    #: assignments whose file is no longer found went with it - the notice
    #: names them where there were any.
    loose: int = 0
    #: For a change made on the ticked patches of the list (Aufgabe 491,
    #: M1): True, and the notice says so. `files` then counts the files the
    #: change really altered - those that already carried the correction by
    #: hand, or did not carry it when it was removed, are not among them. Up
    #: to Aufgabe 568 a change for a whole folder had a `folder` instead,
    #: and a `whole`, how many patches lay in it (E-5).
    checked: bool = False
    #: For such a change: whether two or more of the files it altered are
    #: duplicates of one another - only then does the notice say "(mit den
    #: Duplikaten)" (Aufgabe 498, B3 (7)).
    duplicates: bool = False
    #: For a step that set or took back several fields at once - the one
    #: button of "Selbst zuordnen" takes all that is filled in (Aufgabe 565,
    #: F-8) -: the other parts after the first, (kind, value, begriff,
    #: feinbegriff) each, named in the notice after `kind` and `value`.
    #: `before` then holds a state for every part, restored in one
    #: transaction (`index/db.restore_corrections`). Empty for one field.
    also: tuple[tuple[str, str, str | None, str | None], ...] = ()
    #: What the notice counts and names, made and undone alike (Aufgabe
    #: 566, E-6; up to 565 an undone step counted files alone): the patches
    #: the step reached - None where the notice counts `files` -, the name
    #: of the one patch, whether the list counted files ("Duplikate
    #: ausblenden" off), and how many files an author reached - among
    #: several fields, or alone on the ticked patches.
    patches: int | None = None
    name: str = ""
    in_files: bool = False
    author_files: int = 0
    #: For a category removed or let count again at one patch (Aufgabe 597,
    #: KIND_REJECTED): whether the patch is "ohne Kategorie" while it is
    #: removed - the notice of removing it says so, made or undone. For a
    #: step of the frame (`changed`): whether it is once the step is made.
    undetermined: bool = False
    #: For a step of the frame at the cell with something marked (Aufgabe
    #: 600, E3): its parts in the order written, (added, Oberkategorie,
    #: Begriff, Feinbegriff) each - added True for the entry the fields
    #: named, False for one taken away, by hand or automatic -, which the
    #: notice names. `before` holds a state for each, restored in one
    #: transaction. Empty for every other step.
    changed: tuple[tuple[bool, str, str | None, str | None], ...] = ()


class History:
    """The steps since the program started, newest last."""

    def __init__(self) -> None:
        self._steps: list[Step] = []

    def __len__(self) -> int:
        return len(self._steps)

    def push(self, step: Step) -> None:
        self._steps.append(step)

    def last(self) -> Step | None:
        return self._steps[-1] if self._steps else None

    def drop_last(self) -> None:
        self._steps.pop()

    def clear(self) -> None:
        """Forget every step - after a correction was deleted for good
        (Aufgabe 451; decision of 2026-10-14 on Bericht 449, Frage 4 (a)).
        A step holds the entries of its reach as they were before it, and
        undoing it writes them back: an entry deleted for good since would
        return with it (Bericht 449, B.5, Fälle (u1) and (u2)). Which steps
        would do that is not worked out; all of them go, and the question
        before the deletion says so."""
        self._steps.clear()


def before(conn: sqlite3.Connection, row: PatchRow, kind: str, value: str,
           begriff: str | None = None,
           feinbegriff: str | None = None) -> CorrectionState | AuthorState:
    """The state a change to `value` on `row` is about to alter. Read on the
    connection the change will use, just before it. For a category
    `begriff` and `feinbegriff` name the entry, as `edits.add_category`
    and `edits.remove_category` take them. For an author it is whatever
    name stands by hand at the row's file - the change may replace it."""
    if kind == KIND_AUTHOR:
        return author_state_of(conn, file_id=row.file_id, path=row.path)
    return correction_state(conn, kind=kind, value=value, file_id=row.file_id,
                            path=row.path, raw_hash=row.raw_hash,
                            unterkategorie=begriff or "", feinbegriff=feinbegriff or "")


def before_user_categories(conn: sqlite3.Connection,
                           *names: str) -> tuple[UserCategoryState, ...]:
    """The own categories `names` as they stand, for the step of a change
    to the list: the one name of creating or deleting, the old and the new
    one of renaming. Read on the connection the change will use, just
    before it. A name the list does not have yet comes back absent (`row`
    None) - undoing takes it away again."""
    return tuple(user_category_state(conn, name) for name in names)


def undo(conn: sqlite3.Connection, step: Step,
         rows: Iterable[PatchRow]) -> list[tuple[PatchRow, PatchRow]]:
    """Undo `step` in the database; return (old, new) for each list row
    that changed, for `PatchTableModel.replace_each`.

    The rows are read back from the database rather than worked out from
    the step: a read may have come in between and rebuilt them, and after
    it the database is the only account of where each correction hangs.
    In the order `load_rows` uses - categories by id, tags by name - so a
    row after Rückgängig looks as it will after the next start."""
    touched = restore_corrections(conn, step.before)
    return refreshed(conn, rows, touched)


def refreshed(conn: sqlite3.Connection, rows: Iterable[PatchRow],
              file_ids: set[int]) -> list[tuple[PatchRow, PatchRow]]:
    """(old, new) for each of `rows` among `file_ids` whose categories,
    tags or author by hand the database now holds differently.

    **One pass over `rows`**, however many files changed: the rows are
    picked out by their id, their assignments read in a few statements and
    put together again. A change on the ticked patches brings the list up
    to date through here as well (for a whole folder since Etappe H3,
    Aufgabe 446) - a search for the copies of each changed row, as
    `edits.copies_in` does it for one, would walk all rows of the list once
    for every file (Bericht 438, D.2). The ids go to SQLite in pieces
    (`in_lists`): a selection may reach thousands of files."""
    wanted = [row for row in rows if row.file_id in file_ids]
    if not wanted:
        return []
    ids = sorted({row.file_id for row in wanted})
    categories: dict[int, list[tuple]] = {}
    tags: dict[int, list[TagAssignment]] = {}
    for chunk in in_lists(ids):
        marks = ",".join("?" * len(chunk))
        # Every row of a file lies in the piece its file is in, so the
        # order within a file - by id, by tag - is that of `load_rows`.
        for file_id, *stored in conn.execute(
                "SELECT file_id, oberkategorie, unterkategorie, confidence, herkunft, manual, "
                f"third_level, feinbegriff FROM category_assignments WHERE file_id IN ({marks}) "
                "ORDER BY id", chunk):
            categories.setdefault(file_id, []).append(stored)
        for file_id, tag, confidence, herkunft, manual in conn.execute(
                "SELECT file_id, tag, confidence, herkunft, manual "
                f"FROM tag_assignments WHERE file_id IN ({marks}) ORDER BY tag", chunk):
            tags.setdefault(file_id, []).append(TagAssignment(
                tag=tag, confidence=confidence, herkunft=herkunft, manual=bool(manual)))
    # The authors by hand by path, as load_rows reads them (Aufgabe 464);
    # the rejections likewise (Aufgabe 596).
    authors = authors_by_hand(conn, [row.path for row in wanted])
    rejections = rejections_by_path(conn, [row.path for row in wanted])
    pairs = []
    for row in wanted:
        # With their Begriffe and by precedence, as load_rows builds them -
        # otherwise every refreshed row would differ from its loaded self
        # in them alone.
        assignments, hidden, rejected = settle(
            assignments_with_begriffe(categories.get(row.file_id, ()), row.third_level),
            rejections.get(row.path, ()))
        row_tags = tuple(tags.get(row.file_id, ()))
        new = with_author_by_hand(row, authors.get(row.path))
        if (assignments != row.assignments or hidden != row.hidden
                or rejected != row.rejected or row_tags != row.tags):
            new = PatchRow(**{**new.__dict__, "assignments": assignments,
                              "hidden": hidden, "rejected": rejected, "tags": row_tags})
        if new is not row:
            pairs.append((row, new))
    return pairs
