"""Loading and filtering patch rows for the GUI - deliberately Qt-free.

Keeping this layer free of PySide6 imports means the whole
load/search/filter behaviour is unit-testable headlessly, which matters
because the GUI itself cannot be meaningfully asserted on in CI.

All 50681 rows are loaded into memory once (measured well under 100 MB)
and filtered in Python rather than re-querying SQLite per keystroke.
Auftrag Abschnitt 4 requires responsiveness at 50681 entries; an in-memory
list plus a virtualized table view (see ui/model.py) is what delivers that.
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from g1patchhamster import provenance
from g1patchhamster.categorize.begriffe import (
    ALSO,
    MYPATCHES,
    VOCABULARY,
    Term,
    Vocabulary,
    shown_entry,
)
from g1patchhamster.index.classify import (
    CATEGORIES_ARCHIVE,
    SMITH_TONY_ROOT,
    collection_by_structure,
)
from g1patchhamster.index.db import authors_by_hand, rejections_by_path, user_categories
from g1patchhamster.index.roots import (
    OWN_COLLECTION,
    Root,
)
from g1patchhamster.modules.features import FEATURE_ORDER, decode as decode_features

# Re-exported so the UI keeps one import; the values live in
# g1patchhamster/provenance.py, which the CLI tools share.
CONFIDENCE_ORDER = provenance.CONFIDENCE_ORDER

# Auftrag Abschnitt 8 lists author extraction for these two folders as an
# open question - they are collection dumps, not people. Rather than invent
# an author name, rows from them carry author=None and the UI shows a
# neutral placeholder. By name here; a collection folder under another
# name is known by its inner folders (index/classify.py, Weg S) and kept
# out where the rows are loaded - see `load_rows`.
NON_AUTHOR_FOLDERS = frozenset({CATEGORIES_ARCHIVE, SMITH_TONY_ROOT})

#: The archive's folder of authors. Its name is what the author level is
#: found by in an entry that names no level of its own (`_author_in`).
MAIN_COLLECTION = "011_patches"

#: Prefixes that steer a search term at one field instead of the free text.
#:
#: `autor:` replaces the sidebar field that was removed - without it, a
#: query like "Bass von Hordijk" could not be stated at all, because one
#: input cannot express a conjunction.
#:
#: `modul:` exists because a shared, unmarked result list was measured and
#: found unusable: 58 of the 110 module names also occur in file or author
#: names, and folding module hits into the same list would drown the name
#: hits. "ADSR" matches 6 file names against 23560 patches containing an
#: ADSR module - a factor of 3927. "Mixer (3)" is in 73% of the archive.
#: Both spellings work in both languages, always. Typing "autor:" in the
#: English interface is odd and "author:" in the German one is what an
#: English forum post would have shown someone - and a habit, or a search
#: written down somewhere, must not stop working because the language was
#: switched. There is no ambiguity: the German forms differ from the
#: English ones before the colon ("autor" vs "auth", "modul" vs "module").
#: `tag:` has ONE spelling, unlike the two above, and that is not an
#: oversight. Those needed a pair because the word itself differs between
#: the languages; this one does not - the German interface calls the
#: section "Tags" too (texts_de.FILTER_TAGS), so "tag:" is the native
#: form on both sides and a second spelling would be inventing a synonym
#: nobody uses. It is also why there is no ambiguity to resolve here.
TAG_PREFIX = "tag:"
AUTHOR_PREFIX = "autor:"
AUTHOR_PREFIX_EN = "author:"
MODULE_PREFIX = "modul:"
MODULE_PREFIX_EN = "module:"
SEARCH_PREFIXES = {
    AUTHOR_PREFIX: "authors",
    AUTHOR_PREFIX_EN: "authors",
    MODULE_PREFIX: "modules",
    MODULE_PREFIX_EN: "modules",
    TAG_PREFIX: "tags",
}


@dataclass(frozen=True)
class SearchQuery:
    """What one search box entry asks for, on up to four axes at once."""

    free: str = ""
    authors: tuple[str, ...] = ()
    #: Module-name terms from `modul:`, AND-linked.
    modules: tuple[str, ...] = ()
    #: Tag terms from `tag:`, AND-linked.
    tags: tuple[str, ...] = ()


def split_query(text: str) -> SearchQuery:
    """Parse a search box entry into its free text and prefixed terms.

    Only the prefixed words are lifted out; everything else is rejoined
    unchanged, so an ordinary multi-word search keeps working as the single
    substring it has always been ("ADD Atmo" still means that literal
    string, not two terms). The one oddity of that choice: a prefix in the
    middle closes the gap around it, so "ADD autor:x Atmo" searches for
    "ADD Atmo". Rare enough to accept, documented rather than papered over.
    """
    free: list[str] = []
    found: dict[str, list[str]] = {field: [] for field in SEARCH_PREFIXES.values()}
    for word in text.split(" "):
        lowered = word.lower()
        for prefix, field in SEARCH_PREFIXES.items():
            if lowered.startswith(prefix):
                term = word[len(prefix):].strip()
                if term:
                    found[field].append(term)
                break
        else:
            free.append(word)
    return SearchQuery(
        free=" ".join(free).strip(),
        authors=tuple(found["authors"]),
        modules=tuple(found["modules"]),
        tags=tuple(found["tags"]),
    )


@dataclass(frozen=True)
class Assignment:
    oberkategorie: str
    unterkategorie: str | None
    confidence: str
    herkunft: str
    manual: bool
    #: The fine name under the Oberkategorie (categorize/begriffe.py), or
    #: None - "ohne Begriff". Not stored: derived from the four fields
    #: above and a third level - the file's own, or for a row carried from
    #: a twin the one stored on it (Aufgabe 391) - whenever rows are built
    #: from the index (load_rows, undo.refreshed), so the stored
    #: Unterkategorie stays the raw folder name. The column browser shows it
    #: (ui/browser.py, Aufgabe 434) and so does the detail panel
    #: (`detail.category_path`, Aufgabe 435); the list is
    #: filtered and counted by it since Aufgabe 433 (`Filter.terms`,
    #: `term_counts`). Two kinds of row are the exception - their
    #: Unterkategorie is the Begriff: a step 2b row (Aufgabe 400) and a row
    #: made by hand (Aufgabe 444).
    begriff: str | None = None
    #: The step below the Begriff (categorize/begriffe.py, Aufgabe 400),
    #: or None. Stored for a step 2b row (the reference table brought it)
    #: and for a row made by hand (Aufgabe 444), derived like the Begriff
    #: for a step 1 or step 2 row (Auftrag 209.2, Frage 3). Shown by the
    #: column browser as a row below its Begriff (Aufgabe 434) and by the
    #: detail panel as the last step of the path (Aufgabe 435); filtered
    #: and counted like the Begriff.
    feinbegriff: str | None = None
    #: Not in the index: the second place of an entry that stands in two
    #: (`begriffe.ALSO`, Weg A of Bericht 533) - DX7 below Keys gives one
    #: below Other > Original Synths as well. Made by `by_precedence`
    #: right after the assignment it comes from, with its confidence and
    #: herkunft and never by hand; filtered and counted as any other, left
    #: out of `PatchRow.stored_assignments` and of the export's prefix.
    derived: bool = False


@dataclass(frozen=True)
class TagAssignment:
    tag: str
    confidence: str
    herkunft: str
    manual: bool


@dataclass(frozen=True)
class PatchRow:
    file_id: int
    path: str
    name: str
    author: str | None
    collection: str
    format_family: str | None
    ok: bool
    error: str | None
    #: Needed so the similarity search can drop byte-identical twins - see
    #: MainWindow._show_similar. 45.7% of the non-presorted archive has one.
    normalized_hash: str = ""
    #: The unnormalised digest, for the duplicate marker and the "unique
    #: sounds only" filter (Auftrag 16.4). Byte-identity is the stricter of
    #: the two criteria this project holds - every byte-identical pair is
    #: also content-identical, but 171 content-identical rows archive-wide
    #: differ in bytes (a stored patch name, mostly).
    raw_hash: str = ""
    #: Measured Merkmale (Auftrag 18.3). None means the index predates the
    #: column - "not measured", which is not the same as "none apply".
    features: frozenset[str] | None = None
    #: Distinct module names, lower-cased and comma-joined, for `modul:`
    #: searches. A prepared string rather than a set because the search is
    #: by substring - "modul:mixer" has to find "Mixer (3)". None means an
    #: index built before the column existed, same distinction as features.
    module_names: str | None = None
    #: True when the author was not read from this file's own path but
    #: taken from a content-identical twin (see fill_authors_from_twins).
    #: The detail panel says so; the list column does not, because there
    #: the author is a fact about the patch either way.
    author_inferred: bool = False
    assignments: tuple[Assignment, ...] = ()
    tags: tuple[TagAssignment, ...] = ()
    #: CategoriesArchive only: the folder below the subcategory, as stored
    #: in files.third_level (index/classify.third_level). None where there
    #: is none - and in an index the startup rescan has not filled in yet.
    #: Part of the key the Begriff of a step 1 assignment is looked up by
    #: (Assignment.begriff); nothing shows it.
    third_level: str | None = None
    #: The automatic assignments an assignment made by hand takes
    #: precedence over (Auftrag Abschnitt 202.2 (14); `by_precedence`):
    #: they are in the index and not in `assignments`, so nothing that
    #: lists, filters, counts or exports sees them. Each with its place
    #: among all of the file's assignments in stored order, so that `×`
    #: can put it back where a fresh load would (`stored_assignments`).
    #: The detail panel shows them, muted, below the assignment made by
    #: hand (`detail.panel_boxes`, Etappe H2, Aufgabe 445); nothing else
    #: does.
    hidden: tuple[tuple[int, Assignment], ...] = ()
    #: The automatic assignments rejected by hand (Aufgabe 596; decision (c)
    #: of 2026-10-31 on Bericht 594, F-2; `index/db.KIND_REJECTED`): in the
    #: index and in no other field here, so they count nowhere - not in the
    #: filter, the numbers, "ohne Kategorie", the export or the column
    #: browser. Each with its place among all of the file's assignments in
    #: stored order, as `hidden`. Taken out before the precedence of an
    #: assignment made by hand is settled (`settle`): a rejected one is
    #: neither shown nor hidden.
    rejected: tuple[tuple[int, Assignment], ...] = ()
    #: True when `author` was set by hand for this file (Etappe H4,
    #: Aufgabe 464; `index/db.KIND_AUTHOR`). It goes before the author of
    #: the path and the one of a twin (Auftrag Abschnitt 216.5), and
    #: `author` holds it - the column, the sorting, the search and the
    #: detail panel read the one value. `author_inferred` is then False.
    author_by_hand: bool = False
    #: What the row shows without the author by hand - the one of its path
    #: or of a twin, and whether it came from a twin. Kept so that `×`
    #: brings it back at once (`with_author_by_hand`); None and False
    #: while `author_by_hand` is False, `author` then being that one.
    automatic_author: str | None = None
    automatic_author_inferred: bool = False

    @property
    def stored_assignments(self) -> tuple[Assignment, ...]:
        """Every assignment the index holds for the file, in stored order:
        `assignments` with the `hidden` and the `rejected` ones back in their
        places, and without the derived ones (`Assignment.derived`), which
        the index does not hold."""
        stored = [a for a in self.assignments if not a.derived]
        if not self.hidden and not self.rejected:
            return tuple(stored)
        for position, assignment in sorted((*self.hidden, *self.rejected),
                                           key=lambda placed: placed[0]):
            stored.insert(position, assignment)
        return tuple(stored)

    @property
    def is_undetermined(self) -> bool:
        """Undetermined means "no category". Tags do not change that - they
        are a different axis (see g1patchhamster/categorize/tags.py). A patch can
        legitimately show both the dashed "ohne Kategorie" marker and a tag."""
        return not self.assignments

    def visible_tags(self, confidences: frozenset[str] | None) -> tuple[TagAssignment, ...]:
        """Tags passing the confidence filter. Hiding a tag never hides the
        patch (Auftraggeber decision 2026-08-07) - it only removes the chip."""
        if confidences is None:
            return self.tags
        return tuple(t for t in self.tags if t.confidence in confidences)

    @property
    def category_names(self) -> tuple[str, ...]:
        """Distinct Oberkategorien, in assignment order, duplicates removed.
        A patch can carry two assignments naming the same Oberkategorie
        (e.g. a conflicting hash match plus a heuristic guess); the list
        view should show that chip once, not twice."""
        seen: list[str] = []
        for a in self.assignments:
            if a.oberkategorie not in seen:
                seen.append(a.oberkategorie)
        return tuple(seen)

    @property
    def search_haystack(self) -> str:
        return f"{self.name}\n{self.author or ''}".lower()


def author_from_path(path: str, root_path: Path | str, depth: int | None) -> str | None:
    """The folder `depth` levels under `root_path`, or None.

    **Relative to the root, not found by name in the path.** The old
    version looked for the collection's own name among the path parts,
    which worked while every collection was a folder called exactly that.
    A listed folder need not be: `Root(path=~/Musik/G1,
    label="Meine")` has no `Meine` anywhere in its files' paths, and the
    search would have quietly returned None for every one of them.

    `depth=None` means the entry says nothing about authors, which is the
    default for anything but the archive - see `Root.author_depth`.

    NON_AUTHOR_FOLDERS still applies: the two sorted trees are collection
    dumps rather than people, and that stays true wherever they turn up.

    Only the level an entry names. What an entry without one gets -
    the folder below `011_patches` - is `_author_in`'s business, and
    `load_rows` asks that for every row.
    """
    if depth is None:
        return None
    parts = _placed(path, root_path)
    if parts is None:
        return None
    return _author_in(parts, "", depth)


def _placed(path: str, root_path: Path | str) -> tuple[str, ...] | None:
    """The path's parts below `root_path`, the filename last - or None."""
    try:
        return Path(path).relative_to(Path(root_path)).parts
    except ValueError:
        # A row from a folder no longer in the list, or a path that never
        # belonged to this root. Saying nothing beats guessing.
        return None


def _author_in(
    parts: tuple[str, ...],
    root_name: str,
    depth: int | None,
    renamed: frozenset[tuple[str, ...]] | set[tuple[str, ...]] = frozenset(),
) -> str | None:
    """The folder among `parts` that names the author, or None.

    `parts` are a file's path parts below its read folder, the filename
    last. With a `depth` - the entry names the level itself - it is the
    folder that many levels down. **Without one it is the folder below
    the first folder named `011_patches`**, at any depth, and the read
    folder itself counts when that is its name (`root_name`): Aufgabe 428,
    Auftrag Abschnitt 207.2, Frage 1 (c). So someone who lists the folder
    `archive.zip` unpacks into gets the archive's authors as the entry
    `011_patches` with level 1 always did, and a library of one's own -
    no folder of that name in it - gets none (207.4, Frage 8 (a)). **The
    name is the rule**: with `011_patches` itself renamed there are no
    authors from the folders (Entscheid des Auftraggebers, 2026-10-10).
    Not found when it lies above the read folder - only the read folder's
    own name is known here, not its parents'.

    The folder is no author when it is one of the two collections: by its
    name (NON_AUTHOR_FOLDERS), or because it is in `renamed` - the folders,
    as parts below the read folder, that Weg S knows as a collection under
    another name.
    """
    if depth is not None:
        level = depth - 1 if 1 <= depth < len(parts) else None
    else:
        # The folders a folder still lies below: the read folder and all
        # but the last one. parts[level] is the folder below the match.
        level = next(
            (index for index, name in enumerate((root_name, *parts[:-2]))
             if name == MAIN_COLLECTION),
            None,
        )
    if level is None:
        return None
    candidate = parts[level]
    if candidate in NON_AUTHOR_FOLDERS or parts[:level + 1] in renamed:
        return None
    return candidate


def assignments_with_begriffe(
    stored: Iterable[Sequence], third_level: str | None,
) -> tuple[Assignment, ...]:
    """One file's category rows as `Assignment`s, each with its Begriff.

    `stored` holds (oberkategorie, unterkategorie, confidence, herkunft,
    manual, third_level, feinbegriff) in the column order of
    category_assignments; `third_level` is the file's own. A row carried
    from a twin is looked up by the third level stored on it, every other
    row by the file's - the folder a row names is the twin's or the file's
    own; a step 2b row brings its Feinbegriff stored, and a row made by
    hand both its Begriff and its Feinbegriff. The one place both
    builders of rows from the index go through - load_rows and
    undo.refreshed - so a row read back after an undo carries the same
    Begriffe and Feinbegriffe as one loaded at startup and compares equal
    to it. Every row of the file comes back; which of them count is
    `by_precedence`'s business, which both builders ask next.

    An automatic row whose entry is shown in another place stands there
    (`begriffe.INSTEAD`, E12 of Aufgabe 533: MultiSounds > Pad is Pad
    without a Begriff) - its Oberkategorie too, as the precedence of one
    made by hand reads it. The stored Unterkategorie stays the folder's."""
    result = []
    for ober, unter, conf, herkunft, manual, carried_level, fein in stored:
        entry = shown_entry(ober, unter, herkunft, bool(manual), carried_level, fein,
                            third_level)
        result.append(Assignment(
            oberkategorie=entry[0],
            unterkategorie=unter,
            confidence=conf,
            herkunft=herkunft,
            manual=bool(manual),
            begriff=entry[1],
            feinbegriff=entry[2],
        ))
    return tuple(result)


def manual_entry(assignment: Assignment) -> tuple[str, str | None, str | None]:
    """(Oberkategorie, Begriff, Feinbegriff) of an assignment made by hand,
    as the correction behind it names them (index/db.py,
    `manual_corrections`): the Begriff is its stored Unterkategorie. What
    `×` takes back and what a second, identical assignment is refused by."""
    return (assignment.oberkategorie, assignment.unterkategorie or None, assignment.feinbegriff)


#: A second place -> the entry it is made from (`begriffe.ALSO`).
_SOURCE_OF = {second: first for first, second in ALSO.items()}

#: An entry as a rejection names it: (Oberkategorie, Begriff, Feinbegriff),
#: None for none (`index/db.rejections_by_path`).
Entry = tuple[str, str | None, str | None]


def rejection_entry(assignment: Assignment) -> Entry:
    """The entry a rejection of this automatic assignment names - the one
    shown (K1 of Bericht 595). **A second place names the assignment it is
    made from** (decision of 2026-10-31 on Bericht 595, F-6): both are one
    assignment in the index, so `×` at "Synth › Original Synths › DX7"
    rejects "Keys › Piano / EP / Clav › DX7" and the two go together."""
    entry = (assignment.oberkategorie, assignment.begriff, assignment.feinbegriff)
    return _SOURCE_OF.get(entry, entry) if assignment.derived else entry


def settle(
    assignments: Sequence[Assignment], rejected: Iterable[Entry] = (),
) -> tuple[tuple[Assignment, ...], tuple[tuple[int, Assignment], ...],
           tuple[tuple[int, Assignment], ...]]:
    """(the assignments that count, the ones hidden, the ones rejected) of
    one file - `PatchRow.assignments`, `hidden` and `rejected`.

    **First the rejected automatic ones go** (Aufgabe 596): every automatic
    assignment whose entry is among `rejected` (`rejection_entry`), whatever
    step brought it (K1). One made by hand is never rejected - `×` takes it
    back instead. **Then `by_precedence`** on the rest: what is rejected is
    neither shown nor hidden, and an assignment made by hand still hides
    the remaining automatic ones of its Oberkategorie (Auftrag Abschnitt
    202.2 (14) stays, decision of 2026-10-31 on Bericht 594). A second
    place goes with the assignment it is made from.

    The positions of both kinds are those among all of `assignments`
    without the derived ones, in stored order (`stored_assignments`).

    The one door the rows go through: both builders from the index
    (`load_rows`, `undo.refreshed`) and the functions that change a row in
    memory after a hand-made change (`ui/edits.py`)."""
    assignments = [a for a in assignments if not a.derived]
    rejected = frozenset(rejected)
    if not rejected:
        shown, hidden = by_precedence(assignments)
        return shown, hidden, ()
    kept: list[tuple[int, Assignment]] = []
    gone: list[tuple[int, Assignment]] = []
    for position, assignment in enumerate(assignments):
        if not assignment.manual and rejection_entry(assignment) in rejected:
            gone.append((position, assignment))
        else:
            kept.append((position, assignment))
    shown, hidden = by_precedence([assignment for _position, assignment in kept])
    return (shown, tuple((kept[place][0], assignment) for place, assignment in hidden),
            tuple(gone))


def rejected_entries(row: PatchRow) -> frozenset[Entry]:
    """The entries rejected on `row`, as far as the row carries an
    assignment they name - what a change in memory hands `settle` again."""
    return frozenset(rejection_entry(assignment) for _position, assignment in row.rejected)


def by_precedence(
    assignments: Sequence[Assignment],
) -> tuple[tuple[Assignment, ...], tuple[tuple[int, Assignment], ...]]:
    """(the assignments that count, the ones hidden) of one file - the
    precedence of an assignment made by hand (Auftrag Abschnitt 202.2
    (14); Etappe H, Aufgabe 444).

    **An assignment made by hand replaces, in display and filter, the
    automatic assignments of the same Oberkategorie.** Those of other
    Oberkategorien stay, and so does every assignment made by hand - there
    may be several in one Oberkategorie (decision of 2026-10-11 on Bericht
    438, Frage 8 (b)). The automatic ones are hidden, not deleted: the
    index keeps them, the pipeline writes them as before, and they are
    back as soon as the last assignment made by hand of their
    Oberkategorie is taken away.

    **The one place where this is decided.** Both builders of rows from
    the index hand their assignments through here (`load_rows`,
    `undo.refreshed`), and so do the three functions that change a row in
    memory after a hand-made change (`ui/edits.py`) - since Aufgabe 596
    by way of `settle`, which takes the rejected ones out first. Everything
    that lists, filters, counts and exports reads `PatchRow.assignments`
    and needs to know nothing of it.

    `assignments` are all of the file's, in stored order. The hidden ones
    come back with their position in that order (`PatchRow.hidden`).

    **Tags are not hidden** - 202.2 (14) speaks of categories: a hidden
    "Keys › Organ › Leslie" leaves the folder's tag `leslie` (Bericht 438,
    B9).

    **The confidence filter does not bring a hidden assignment back**
    (Setzung of Aufgabe 444). An assignment made by hand is "hoch"; with
    "hoch" unticked it does not count, and the file is then not listed
    under that Oberkategorie at all, although a hidden assignment of
    "mittel" would pass. Precedence is settled when the row is built, the
    confidence when it is filtered.

    **The second places are made here** (`begriffe.ALSO`, Weg A of
    Bericht 533): every assignment shown whose entry stands in two places
    is followed by a derived one there (`Assignment.derived`). Here and
    not where rows are read, so that a hidden assignment takes its second
    place with it and every builder and change by hand gets the same.
    Derived ones handed in - `assignments` are meant to be the stored ones
    - are dropped and made anew.
    """
    assignments = [a for a in assignments if not a.derived]
    # Nearly every file has none by hand, and all 85996 rows of a start
    # come through here.
    if not any(a.manual for a in assignments):
        return _with_second_places(assignments), ()
    manual = {a.oberkategorie for a in assignments if a.manual}
    shown: list[Assignment] = []
    hidden: list[tuple[int, Assignment]] = []
    for position, assignment in enumerate(assignments):
        if not assignment.manual and assignment.oberkategorie in manual:
            hidden.append((position, assignment))
        else:
            shown.append(assignment)
    return _with_second_places(shown), tuple(hidden)


def _with_second_places(assignments: Sequence[Assignment]) -> tuple[Assignment, ...]:
    """`assignments`, each followed by the derived one of its second place
    where its entry has one (`begriffe.ALSO`)."""
    result: list[Assignment] = []
    for a in assignments:
        result.append(a)
        also = ALSO.get((a.oberkategorie, a.begriff, a.feinbegriff))
        if also is not None:
            result.append(Assignment(
                oberkategorie=also[0], unterkategorie=a.unterkategorie,
                confidence=a.confidence, herkunft=a.herkunft, manual=False,
                begriff=also[1], feinbegriff=also[2], derived=True))
    return tuple(result)


def counting(assignments: Sequence[Assignment],
             confidences: frozenset[str] | None) -> Sequence[Assignment]:
    """The assignments the confidence filter lets through - the one
    reading `Filter.matches`, `group_counts` and `term_counts` share.

    **An own category is not judged by it** (decision (11) of 2026-10-17
    on Bericht 488): an assignment to MyPatches is the user's order, not a
    guess about the sound, so it has no level to tick off - as the
    Merkmale have none (Auftrag 18.3). With "hoch" unticked every own
    category stayed at 0 (Bericht 488, B2). The detail panel names no
    level for it either (`ui/detail.py`)."""
    if confidences is None:
        return assignments
    return tuple(a for a in assignments
                 if a.confidence in confidences or a.oberkategorie == MYPATCHES)


def load_rows(
    conn: sqlite3.Connection,
    roots: Sequence[Root] | None = None,
) -> list[PatchRow]:
    """Every indexed patch, with the authors its roots know how to derive.

    `roots` tells each collection where its folder starts and which level
    names the author - or, where an entry names none, lets the folder
    below `011_patches` do it (`_author_in`).
    **Passing None now means "no roots", not "the
    archive's own arrangement"** - the archive is a setting since Aufgabe
    320, and this module is Qt-free and cannot read one. Rows still come
    out; they come out without derived authors.

    Measured before the change: both callers in `src/` pass `roots`
    explicitly (`cli/gui.py` and `ui/rescan.py`), so nothing the program
    does went through the old fallback. Five tests called it without
    `roots`; two of them wanted the archive's arrangement and now say so.
    """
    if roots is None:
        roots = ()
    by_collection = {root.label: root for root in roots}
    # Kept as tuples until the file's third level is known: the Begriff
    # is derived from both (assignments_with_begriffe).
    assignments: dict[int, list[tuple]] = {}
    for file_id, *stored in conn.execute(
        "SELECT file_id, oberkategorie, unterkategorie, confidence, herkunft, manual, "
        "third_level, feinbegriff FROM category_assignments ORDER BY id"
    ):
        assignments.setdefault(file_id, []).append(stored)

    tags: dict[int, list[TagAssignment]] = {}
    for file_id, tag, conf, herkunft, manual in conn.execute(
        "SELECT file_id, tag, confidence, herkunft, manual FROM tag_assignments ORDER BY tag"
    ):
        tags.setdefault(file_id, []).append(
            TagAssignment(tag=tag, confidence=conf, herkunft=herkunft, manual=bool(manual))
        )

    stored = conn.execute(
        "SELECT id, path, collection, format_family, ok, error, normalized_hash, "
        "features, module_names, raw_hash, third_level FROM files ORDER BY path"
    ).fetchall()
    # Where the files lie below their read folders - and, before any
    # author is named, which folders are a collection under another name
    # (Weg S, index/classify.py). That has to be known of every folder
    # first, because it holds for the collection folder and not for the
    # file: a renamed collection also holds files outside its known inner
    # folders, and its folder is no author for those either (Aufgabe 428;
    # Bericht 394, F.4, Befund B6).
    #
    # One answer per folder, not per file: where a file lies, whether a
    # collection begins above it and who its author is depend on its
    # folder alone, and the unpacked archive's 50681 files lie in 1293
    # folders. Asked per file it cost 0.8 s more at every start, measured
    # on those (Bericht 428, Teil D). The parts are those of the first
    # file seen in the folder; only its folders are ever looked at.
    placed: dict[tuple[str, str], tuple[str, ...] | None] = {}
    renamed: dict[str, set[tuple[str, ...]]] = {}
    for _file_id, path, collection, *_rest in stored:
        key = (collection, os.path.dirname(path))
        if key in placed:
            continue
        root = by_collection.get(collection)
        parts = _placed(path, root.path) if root is not None else None
        placed[key] = parts
        found = collection_by_structure(parts) if parts is not None else None
        if found is not None:
            renamed.setdefault(collection, set()).add(parts[:found[0]])
    authors = {
        (collection, folder): None if parts is None else _author_in(
            parts, Path(by_collection[collection].path).name,
            by_collection[collection].author_depth,
            renamed.get(collection, frozenset()))
        for (collection, folder), parts in placed.items()
    }

    # The rejections by path (Aufgabe 596), as the index hangs them on the
    # files (`index/db.attach_corrections`).
    rejections = rejections_by_path(conn)
    rows: list[PatchRow] = []
    for (file_id, path, collection, fmt, ok, error, digest, feature_blob,
         module_blob, raw_digest, level) in stored:
        shown, hidden, rejected = settle(
            assignments_with_begriffe(assignments.get(file_id, ()), level),
            rejections.get(path, ()))
        rows.append(
            PatchRow(
                file_id=file_id,
                path=path,
                name=Path(path).stem,
                author=authors[(collection, os.path.dirname(path))],
                collection=collection,
                format_family=fmt,
                ok=bool(ok),
                error=error,
                normalized_hash=digest or "",
                raw_hash=raw_digest or "",
                features=decode_features(feature_blob),
                module_names=module_blob,
                assignments=shown,
                tags=tuple(tags.get(file_id, ())),
                third_level=level,
                hidden=hidden,
                rejected=rejected,
            )
        )
    # The authors by hand last, over what the paths and the twins gave: so
    # no twin is given one (decision of 2026-10-11 on Bericht 438, Frage 4
    # (4)), and each row keeps what it would show without it. By path
    # alone, as the index finds them (`index/db.attach_corrections`).
    by_hand = authors_by_hand(conn)
    return [with_author_by_hand(row, by_hand.get(row.path))
            for row in fill_authors_from_twins(rows)]


def index_vocabulary(conn: sqlite3.Connection) -> Vocabulary:
    """The vocabulary of this index: the eleven of `VOCABULARY` and
    MyPatches with the user's own categories (Etappe I, Aufgabe 489;
    `Vocabulary.with_user_categories`). What the window hands to the column
    browser, the detail panel, the counting and the checks before a
    category by hand is written (`ui/edits.add_category`, `checked_reach`)
    - with the fixed one alone an assignment to an own category was
    refused (Bericht 488, B8). Read with the rows, on the same connection
    (cli/gui.py). Reads only."""
    return VOCABULARY.with_user_categories(user_categories(conn))


def with_author_by_hand(row: PatchRow, name: str | None) -> PatchRow:
    """`row` with `name` as its author set by hand - or, with None, with the
    author of its path or of a twin back (Etappe H4, Aufgabe 464). Returns
    `row` itself where nothing changes.

    The one place a row's author by hand is put on or taken off: `load_rows`,
    `undo.refreshed` and `edits.set_author`/`remove_author` come through
    here, so a row after `×` or Rückgängig is the row a fresh load builds."""
    if row.author_by_hand:
        automatic, inferred = row.automatic_author, row.automatic_author_inferred
    else:
        automatic, inferred = row.author, row.author_inferred
    if name is None:
        if not row.author_by_hand:
            return row
        return PatchRow(**{**row.__dict__, "author": automatic, "author_inferred": inferred,
                           "author_by_hand": False, "automatic_author": None,
                           "automatic_author_inferred": False})
    if row.author_by_hand and row.author == name:
        return row
    return PatchRow(**{**row.__dict__, "author": name, "author_inferred": False,
                       "author_by_hand": True, "automatic_author": automatic,
                       "automatic_author_inferred": inferred})


@dataclass
class Filter:
    """None means "no restriction on this axis"; an empty set means
    "nothing passes", which is a genuinely different thing and is what the
    user gets when they untick every box."""

    search: str = ""
    #: Author terms, AND-linked like every other axis. A list rather than a
    #: string because "autor:hordijk autor:rob" has to be able to mean both.
    authors: tuple[str, ...] = ()
    #: Module-name terms from `modul:`, AND-linked.
    modules: tuple[str, ...] = ()
    #: Tag terms typed as `tag:`, AND-linked and matched as substrings -
    #: "tag:mel" finds mellow, the way "autor:hor" finds Hordijk.
    #: Deliberately separate from `tags` below, which carries the pill
    #: selection and matches whole names: the two axes combine rather than
    #: override, so a typed term can narrow a selection made by clicking.
    tag_terms: tuple[str, ...] = ()
    categories: frozenset[str] | None = None
    confidences: frozenset[str] | None = None
    collections: frozenset[str] | None = None
    tags: frozenset[str] | None = None
    features: frozenset[str] | None = None
    #: The entries chosen in the column browser's right-hand column, per
    #: Oberkategorie (Etappe E; Auftrag Abschnitt 198.3 N5). An entry is a
    #: `Term`: a Begriff, "ohne Begriff", or a Feinbegriff under one of
    #: the two. **Unlike the axes above, nothing chosen is no restriction
    #: here** - None, an Oberkategorie that is missing and an Oberkategorie
    #: with an empty set all mean the same. The browser has no state in
    #: which every entry of a column is unticked and nothing may pass; the
    #: Oberkategorie itself is `categories`' business. Set from the
    #: column browser (`MainWindow._current_filter`, Aufgabe 434).
    terms: Mapping[str, frozenset[Term]] | None = None
    show_undetermined: bool = True
    #: Only the files without any category: the row "ohne Kategorie" of the
    #: column browser (Auftrag Abschnitt 198.3 N10, 202.2 (6); Etappe F,
    #: Aufgabe 435). Where `show_undetermined` takes them in *as well*,
    #: this lists them *alone* - and then it does not matter what
    #: `show_undetermined` says. AND-linked to the other axes like every
    #: one of them, so beside a category or an entry nothing passes; the
    #: browser never sets both (a click on the row unchooses the
    #: Oberkategorien).
    only_undetermined: bool = False
    #: Auftrag 16.4: show one row per byte-identical sound. Not a per-row
    #: test like every other axis - whether a row is a repeat depends on
    #: the rows before it - so it is applied after matching, in
    #: apply_filter, and deliberately not in Filter.matches.
    hide_duplicates: bool = False
    #: "2.10-Patches ausblenden" (Aufgabe 759, F-3 (a)): no row whose
    #: column "Format" says 2.10 passes - the whole family, 2.00 and "2.10
    #: Beta" too. **A test per row, unlike `hide_duplicates`**, and the
    #: first one: so every count read through `matches` - the pills, the
    #: browser, "ohne Kategorie (N)", the line of A37 and the similarity
    #: ranking - leaves them out with the list.
    hide_210: bool = False

    def matches(self, row: PatchRow) -> bool:
        """Rules per Auftrag 17.1 (corrected 2026-08-08):

        - **Category and tag selections are AND-linked**, both within each
          axis and across the two. Selecting `Drum` and `Loops` means "in
          both", not "in either" - the Auftraggeber wants to find the
          patches that carry several categories at once (Auftrag 11.1
          allows exactly that), not to walk through them one at a time.
        - The confidence filter decides which *assignments* count, not
          whether a file is listed. A hidden tag never hides its patch.
          An own category counts whatever it says (`counting`).
        - **The entries of the column browser (`terms`) are OR-linked within
          an Oberkategorie and AND-linked between Oberkategorien** and to
          everything else (Auftrag Abschnitt 198.3 N5). What a file carries
          is read from the assignments the confidence filter lets through
          (`carried_terms`).
        - An undetermined file carries no category at all, so an **active
          category filter excludes it**. The toggle for the patches without
          a category (`show_undetermined`) governs only the case where no
          category was asked for. Without
          this, ticking `Drum` returned 12773 rows against the real index -
          1485 actual Drum patches plus every uncategorised file - which is
          part of what made the hit counts unpredictable (Auftrag 18.1).
        - **`only_undetermined` lists the files without a category and no
          others** (198.3 N10). The search, the collections, tags and
          Merkmale narrow them as they narrow everything. The confidence
          filter has no say in whether such a file is listed - there is no
          assignment for it to qualify - exactly as under
          `show_undetermined`; it still decides which of the file's *tags*
          count.
        """
        if self.hide_210 and row.format_family == "2.10":
            return False

        if self.collections is not None and row.collection not in self.collections:
            return False

        if self.search:
            if self.search.lower() not in row.search_haystack:
                return False

        if self.authors:
            author = (row.author or "").lower()
            if not all(term.lower() in author for term in self.authors):
                return False

        # Modules, AND-linked like every other axis. An index without the
        # column matches nothing rather than everything - the UI says so
        # instead of silently returning an empty list (see modules_indexed).
        if self.modules:
            haystack = row.module_names or ""
            if not all(term.lower() in haystack for term in self.modules):
                return False

        # Merkmale are measured, not guessed (Auftrag 18.3), so the
        # confidence filter deliberately has no say here - there is nothing
        # for it to qualify. AND-linked like categories and tags.
        if self.features is not None:
            if not self.features:
                return False
            if not self.features <= (row.features or frozenset()):
                return False

        # Typed tag terms, matched against the tags this row actually
        # shows at the current confidence - the same set the pills test
        # against, so a tag hidden by the confidence filter cannot be found
        # by typing its name either.
        if self.tag_terms:
            visible = {t.tag.lower() for t in row.visible_tags(self.confidences)}
            for term in self.tag_terms:
                needle = term.lower()
                if not any(needle in tag for tag in visible):
                    return False

        # An empty set is not a vacuous AND: the dataclass contract above
        # says it means "nothing passes", and `set() <= anything` is True,
        # so it has to be caught before the subset test.
        if self.tags is not None:
            if not self.tags:
                return False
            if not self.tags <= {t.tag for t in row.visible_tags(self.confidences)}:
                return False

        # The row "ohne Kategorie". After every axis that narrows a file
        # without a category too, before those it cannot pass.
        if self.only_undetermined:
            return (row.is_undetermined and self.categories is None
                    and not any((self.terms or {}).values()))

        passing = counting(row.assignments, self.confidences)

        # Before the categories, which return: a file has to carry one of
        # the entries chosen below each Oberkategorie. That it carries the
        # Oberkategorie follows - every entry is read from an assignment
        # of it - so an undetermined file never passes here either.
        #
        # Only the assignments of the Oberkategorie are handed on: most
        # files have none and are done here, and reading the entries of
        # every file cost 240 ms more per pass over 85701 rows (Bericht
        # 433, D.5).
        if self.terms:
            for ober, chosen in self.terms.items():
                if not chosen:
                    continue
                own = [a for a in passing if a.oberkategorie == ober]
                if not own:
                    return False
                carried = carried_terms(own)
                if not any((ober, begriff, fein) in carried for begriff, fein in chosen):
                    return False

        if self.categories is not None:
            if not self.categories:
                return False
            return self.categories <= {a.oberkategorie for a in passing}

        if row.is_undetermined:
            return self.show_undetermined
        return bool(passing)


def apply_filter(rows: list[PatchRow], filt: Filter) -> list[PatchRow]:
    return filter_rows(rows, filt)[1]


def filter_rows(rows: list[PatchRow], filt: Filter) -> tuple[list[PatchRow], list[PatchRow]]:
    """(every row passing the filter, the rows the list shows).

    The two differ only under "hide duplicates", which keeps one row per
    group. The first list is what the group counts read (Auftrag 202.2
    (4)): a group counts when ANY of its members passes, and which member
    the list happens to show must not change the number.
    """
    matched = [r for r in rows if filt.matches(r)]
    if not filt.hide_duplicates:
        return matched, matched
    # After matching, not instead of it: whichever copy survives should
    # be one the user's other filters kept. Deduplicating first and
    # filtering after would drop a matching row because an earlier,
    # non-matching twin had already claimed the digest.
    shown, _ = split_duplicates(matched, by_raw_hash, prefer=representative_rank)
    return matched, shown


def collect_categories(rows: list[PatchRow]) -> list[tuple[str, int]]:
    """(Oberkategorie, count) sorted by descending count, for the filter panel."""
    counts: dict[str, int] = {}
    for row in rows:
        for name in row.category_names:
            counts[name] = counts.get(name, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def collect_tags(rows: list[PatchRow], always: Iterable[str] = ()) -> list[tuple[str, int]]:
    """(tag, count) sorted by descending count, then by name, for the tag
    filter panel.

    Every tag of `always` is in the result, also at 0 - after those the
    rows carry, by name. The panel hands in the controlled vocabulary
    (categorize/tags.CONTROLLED_TAGS): the tag pills are the same for
    every user, as the column browser's entries are, and what the rows
    carry beyond it - a tag made by hand - still gets its pill (decision
    of 2026-10-11 on Bericht 439, Frage 4 (1) (b), and its condition;
    Aufgabe 442)."""
    counts: dict[str, int] = {tag: 0 for tag in always}
    for row in rows:
        for tag in {t.tag for t in row.tags}:
            counts[tag] = counts.get(tag, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def author_names(rows: Iterable[PatchRow]) -> list[str]:
    """Every author the rows show - of the path, of a twin, set by hand -
    once each, by name whatever its case: what the author field of the
    detail panel suggests (Etappe H4, Aufgabe 464)."""
    return sorted({row.author for row in rows if row.author}, key=lambda name: (name.casefold(), name))


def collect_features(rows: list[PatchRow]) -> list[tuple[str, int]]:
    """(Merkmal, count) in FEATURE_ORDER - not sorted by count, unlike
    categories and tags. The order is fixed by how much each one narrows
    the archive (see modules/features.py), and a pill that moved around
    between indexes would be harder to find than one that is always third."""
    counts = {name: 0 for name in FEATURE_ORDER}
    for row in rows:
        for name in row.features or ():
            if name in counts:
                counts[name] += 1
    return [(name, counts[name]) for name in FEATURE_ORDER]


def is_own_patch(row: PatchRow) -> bool:
    """From the Auftraggeber's own folder rather than the archive."""
    return row.collection == OWN_COLLECTION


def representative_rank(row: PatchRow) -> tuple[bool, bool]:
    """Which copy of a group the list shows under "hide duplicates" - the
    higher the rank, the sooner (`split_duplicates`, `prefer`).

    **First a copy with an author set by hand** (Etappe H4, Aufgabe 464;
    decision E7 of 2026-10-15 on Bericht 462, H-A, Weg c, and on Bericht
    463, Frage 1): set at a copy the list does not show, the author would
    be seen nowhere but in a search. It goes before the own folder too
    (Frage 1 (2)), and wherever the copy lies - also in a folder that is
    read and is an export target (Frage 1 (1) (a); `VEROEFFENTLICHUNG.md`,
    A2, "Sichtbar ist das Original", holds for the other groups).
    **Then, as before, a copy of the own folder** (`is_own_patch`), then
    the first by path. A group without an author by hand chooses exactly
    as before; between several copies with one, the order before decides.
    The row shown always shows its own file's author, never one of
    another copy."""
    return (row.author_by_hand, is_own_patch(row))


def fill_authors_from_twins(rows: list[PatchRow]) -> list[PatchRow]:
    """Give a file without an author the one its content-identical twin has.

    22859 of 50681 files carry no author, because they sit in
    CategoriesArchive or CategoriesArchive_Smith_Tony - collection dumps
    whose folder names are categories, not people (Auftrag Abschnitt 8).
    But a byte-identical file *is* the same patch, and 64.5% of the
    authorless ones have a twin in an author's folder. Measured: coverage
    goes from 54.9% to 83.9%.

    The same mechanism categories (Auftrag Abschnitt 10) and tags (16.2)
    already use, and the same digest as those - content-identity, which
    reaches 76 more files than byte-identity here.

    **Only when the donors agree.** 24 sounds sit in two different
    authors' folders (dnb.bass2.pch under both Phrenzy and Scientist);
    those keep no author at all. An author is a claim about a person, and
    picking one of two by alphabet would attribute someone's work to
    somebody else to save 24 dashes.

    **An author set by hand is never handed on and never overwritten**
    (Etappe H4, Aufgabe 464; decision of 2026-10-11 on Bericht 438, Frage
    4 (4)): it holds for its one file. Such a row donates what it would
    show without it, and gets nothing.
    """
    donors: dict[str, set[str]] = {}
    for row in rows:
        donated = row.automatic_author if row.author_by_hand else row.author
        if donated and row.normalized_hash:
            donors.setdefault(row.normalized_hash, set()).add(donated)

    filled: list[PatchRow] = []
    for row in rows:
        if row.author or row.author_by_hand or not row.normalized_hash:
            filled.append(row)
            continue
        candidates = donors.get(row.normalized_hash)
        if candidates is None or len(candidates) != 1:
            filled.append(row)
            continue
        filled.append(
            PatchRow(**{**row.__dict__,
                        "author": next(iter(candidates)),
                        "author_inferred": True})
        )
    return filled


def split_duplicates(
    rows: Iterable[PatchRow],
    key: Callable[[PatchRow], str],
    prefer: Callable[[PatchRow], bool | tuple[bool, ...]] | None = None,
) -> tuple[list[PatchRow], list[PatchRow]]:
    """The row representing each digest, and every other one carrying it.

    One implementation for two callers that had no business having two:
    the export skips content-identical copies so a target folder does not
    fill up with the same sound, and the list filter (Auftrag 16.4) shows
    one row per sound. Same question, different digest - hence `key`.

    **A row with an empty digest is never a duplicate of anything.** The 6
    unparsable files have no hash, and "unknown content" is not "same
    content" - they all stay.

    **`prefer` decides who represents a group.** Without it the first row
    wins, and `load_rows` sorts by path, so the archive would speak for
    the Auftraggeber's own copy of a patch: "~/Dokumente/..."
    sorts before "~/Eigene_Patches/...". Saving a patch
    unchanged out of the G1 would then make it vanish from the list under
    "Hide duplicates" - the one row the filter should have kept.

    `prefer` gives a rank: a row takes the place of the one chosen so far
    when its rank is higher, so among equal ranks the first stays. A
    function that answers True or False ranks as before (Aufgabe 464:
    `representative_rank` answers a pair).

    Output order is the input order either way; preferring changes which
    row is kept, never where it sits.
    """
    rows = list(rows)
    chosen: dict[str, int] = {}
    for position, row in enumerate(rows):
        digest = key(row)
        if not digest:
            continue
        if digest not in chosen:
            chosen[digest] = position
        elif prefer is not None and prefer(row) > prefer(rows[chosen[digest]]):
            chosen[digest] = position

    first: list[PatchRow] = []
    repeats: list[PatchRow] = []
    for position, row in enumerate(rows):
        digest = key(row)
        if not digest or chosen[digest] == position:
            first.append(row)
        else:
            repeats.append(row)
    return first, repeats


def copy_counts(
    rows: Iterable[PatchRow], key: Callable[[PatchRow], str]
) -> dict[str, int]:
    """digest -> how many rows carry it, for digests carried more than once.

    Only the repeated ones: a dict holding all 33264 single copies as well
    would be three times the size and answer a question nobody asks.
    """
    counts: dict[str, int] = {}
    for row in rows:
        digest = key(row)
        if digest:
            counts[digest] = counts.get(digest, 0) + 1
    return {digest: n for digest, n in counts.items() if n > 1}


def by_raw_hash(row: PatchRow) -> str:
    """Byte-identity, the criterion Auftrag 16.4 names for the list."""
    return row.raw_hash


def by_normalized_hash(row: PatchRow) -> str:
    """Content-identity, the criterion the export uses. Wider than
    byte-identity by 171 rows archive-wide."""
    return row.normalized_hash


@dataclass(frozen=True)
class LiveCounts:
    """How often each filter value occurs among the rows currently listed.

    An experiment, deliberately against Auftrag 17.1, which fixed the
    counters as global totals. The number a pill shows here answers "how
    many of the patches on screen carry this", so clicking an unticked pill
    lands on exactly that many rows - every axis is AND-linked, so the
    promise holds.

    Counted over the *result* of the whole filter, not with the pill's own
    axis excluded. With AND-linked axes that is the only version that keeps
    the promise: excluding the own axis, a ticked "Bass" plus a "Pad (37)"
    would give 5 rows on click, not 37.

    Two producers: `live_counts` counts rows, `group_counts` counts groups
    of byte-identical files. The pills read the second since Aufgabe 381
    (Auftrag 202.2 (4)); counted over the shown rows, a group's number
    followed whichever copy "hide duplicates" happened to keep, and the
    pill jumped on click (Bericht 328).
    """

    categories: dict[str, int]
    tags: dict[str, int]
    features: dict[str, int]


def live_counts(rows: Iterable[PatchRow]) -> LiveCounts:
    """One pass over the rows for all three axes at once.

    Three separate passes would be the obvious way and cost three times as
    much on every single filter click, which is the whole question this
    experiment is asking.
    """
    categories: dict[str, int] = {}
    tags: dict[str, int] = {}
    features: dict[str, int] = {}

    for row in rows:
        for name in row.category_names:
            categories[name] = categories.get(name, 0) + 1
        # Distinct per row, matching collect_tags: a patch carrying the
        # same tag from two sources is one patch, not two.
        for tag in {t.tag for t in row.tags}:
            tags[tag] = tags.get(tag, 0) + 1
        for name in row.features or ():
            features[name] = features.get(name, 0) + 1

    return LiveCounts(categories=categories, tags=tags, features=features)


def group_key(row: PatchRow) -> str:
    """The group a row belongs to: its byte-identity, `raw_hash`.

    A row without a digest is a group of its own - the rule
    `split_duplicates` follows: unknown content is not the same content.
    The key then cannot collide with a digest, which is plain hex.
    """
    return row.raw_hash or f"\0{row.file_id}\0{row.path}"


def file_key(row: PatchRow) -> tuple[int, str]:
    """A key of its own for every file - what the counts take in place of
    `group_key` while "Duplikate ausblenden" is off (decision of
    2026-10-18 on Bericht 493, F6 (b); Aufgabe 494, V-3 and V-4). The list
    then shows every copy as a row, and the numbers say how many rows a
    click lists."""
    return row.file_id, row.path


def count_groups(rows: Iterable[PatchRow],
                 key: Callable[[PatchRow], Hashable] = group_key) -> int:
    """How many groups the rows belong to - the figures in the header.
    With `key=file_key`, how many files."""
    return len({key(row) for row in rows})


def group_counts(
    rows: Iterable[PatchRow], confidences: frozenset[str] | None = None,
    key: Callable[[PatchRow], Hashable] = group_key,
) -> LiveCounts:
    """Per filter value, how many groups the click on its pill would list.

    Counting rule Z1 (Auftrag 202.2 (4), Bericht 369 C.5): a group counts
    for a value when at least one member passes the current filter *and*
    that value's pill. A group of byte-identical files is one patch
    (decision of 2026-09-25), so the number is the same whether "hide
    duplicates" is on or off, and the same before and after the click -
    which member the list shows has no say in it.

    `rows` must be every row passing the current filter, before "hide
    duplicates" picks one per group (`filter_rows`, first list). A row
    that passes carries a value exactly when adding the value's pill
    keeps it passing - provided the values are read the way
    `Filter.matches` reads them: categories and tags only from the
    assignments the confidence filter lets through, Merkmale as measured.
    `live_counts` read every assignment, so with a confidence unticked a
    pill could promise rows the click did not deliver.

    `key=file_key` counts files instead, while "Duplikate ausblenden" is
    off (Aufgabe 494, V-4): the list then shows every copy, and the number
    is the rows the click lists.
    """
    categories: dict[str, set] = {}
    tags: dict[str, set] = {}
    features: dict[str, set] = {}

    for row in rows:
        group = key(row)
        for a in counting(row.assignments, confidences):
            categories.setdefault(a.oberkategorie, set()).add(group)
        for t in row.visible_tags(confidences):
            tags.setdefault(t.tag, set()).add(group)
        for name in row.features or ():
            features.setdefault(name, set()).add(group)

    return LiveCounts(
        categories={name: len(groups) for name, groups in categories.items()},
        tags={tag: len(groups) for tag, groups in tags.items()},
        features={name: len(groups) for name, groups in features.items()},
    )


def undetermined_groups(
    rows: Iterable[PatchRow], filt: Filter, matched: Iterable[PatchRow] | None = None,
    key: Callable[[PatchRow], Hashable] = group_key,
) -> int:
    """The number at the row "ohne Kategorie" of the column browser: how
    many groups the click on it lists.

    The click unchooses the Oberkategorien and their entries (Verhalten A,
    Auftrag Abschnitt 202.2 (6)) and lists the files without a category
    whatever the toggle beside the row says. So the number is counted
    under the rest of the filter - search, collections, tags, Merkmale -
    without the categories, the entries and the toggle.

    Groups by rule Z1, like `group_counts`: one member without a category
    that passes is enough. A group with one copy filed under a category
    and one copy without is therefore counted here *and* under its
    category - 26 groups of the Auftraggeber's index (Bericht 432, B12).

    `rows` is everything the filter is applied to. `matched` may hand over
    the rows passing the whole filter; while the row itself is chosen they
    are the ones counted here, and the pass over `rows` is saved.

    `key=file_key`: files instead of groups (Aufgabe 494, V-4).
    """
    if (matched is not None and filt.only_undetermined and filt.categories is None
            and not any((filt.terms or {}).values())):
        return count_groups(matched, key)
    rest = Filter(**{**filt.__dict__, "categories": None, "terms": None,
                     "only_undetermined": True})
    return count_groups((row for row in rows if row.is_undetermined and rest.matches(row)), key)


def carried_terms(
    assignments: Iterable[Assignment],
) -> set[tuple[str, str | None, str | None]]:
    """(Oberkategorie, Begriff, Feinbegriff) for every entry of the column
    browser these assignments carry - the one reading `Filter.matches` and
    `term_counts` share, so a number and the click on it cannot disagree.

    `assignments` are those the confidence filter lets through. The last
    two values are the entry, as in `Term`:

    - an assignment with a Begriff carries **the Begriff** - also when it
      names a Feinbegriff below it: a chosen Begriff includes its
      Feinbegriffe (decision of 2026-10-10 on Bericht 432, Frage 2 (a);
      Keys: Organ and Leslie together give what Organ gives);
    - an assignment with a Feinbegriff carries **the Feinbegriff under
      its own Begriff** as an entry of its own - "Mellow" under Sequence
      is not "Mellow" under "ohne Begriff";
    - **"ohne Begriff" by rule D1** (Bericht 432, B.1 and C.4): the file
      carries the Oberkategorie and, in it, no Begriff at all. One bare
      assignment beside one with a Begriff is not "ohne Begriff".

    A Feinbegriff under "ohne Begriff" is read from the assignment that
    names it, not by D1: a file filed under Synth > Moog and, by another
    assignment, under Synth without a Begriff but "Bright" carries Moog
    and "ohne Begriff > Bright", and not "ohne Begriff". That is what the
    figures of Bericht 432, B.2 count (Setzung of Aufgabe 433).
    """
    carried: set[tuple[str, str | None, str | None]] = set()
    # Oberkategorie -> whether an assignment of it names a Begriff.
    named: dict[str, bool] = {}
    for a in assignments:
        ober = a.oberkategorie
        if a.begriff is not None:
            named[ober] = True
            carried.add((ober, a.begriff, None))
        elif ober not in named:
            named[ober] = False
        if a.feinbegriff is not None:
            carried.add((ober, a.begriff, a.feinbegriff))
    for ober, has_begriff in named.items():
        if not has_begriff:
            carried.add((ober, None, None))
    return carried


def term_counts(
    rows: Iterable[PatchRow],
    filt: Filter,
    vocabulary: Vocabulary = VOCABULARY,
    matched: Iterable[PatchRow] | None = None,
    key: Callable[[PatchRow], Hashable] = group_key,
) -> dict[str, dict[Term, int]]:
    """Per Oberkategorie and entry of the right-hand column, how many
    groups carry the entry - the numbers of the column browser.

    Groups, by rule Z1 like `group_counts`: one member that passes and
    carries the entry is enough, so the number is the same whether "hide
    duplicates" is on or off.

    **What a member has to pass is the filter without the entries chosen
    in the entry's own Oberkategorie** (decision of 2026-10-10 on Bericht
    432, Frage 6 (a)). The entries of a column are OR-linked, so the
    promise of the pills - "the click lists this many" - cannot hold for
    them: a second tick adds to the list. The number says instead how
    many carry the entry under everything else that is set, and it stays
    put while entries beside it are ticked and unticked. Instrumente with
    Bell chosen lists 143 groups, and Brass still says 787. The entries
    chosen in *another* Oberkategorie do narrow it - those are AND.

    `rows` is everything the filter is applied to (the readable rows),
    not the rows passing it: under a choice the rows that count for an
    entry are more than those listed. `matched` may hand over the rows
    passing the whole filter (`filter_rows`, first list) where the caller
    has them; they save a pass over `rows` as long as no entry is chosen.

    Every Oberkategorie and every entry of `vocabulary` is in the result,
    in its order, also at 0 (Frage 4 (a)). An entry the rows carry and the
    vocabulary does not have - a reference table of another version could
    bring one - follows after those, so nothing carried goes uncounted.

    `key=file_key`: files instead of groups (Aufgabe 494, V-4).
    """
    chosen = {ober: terms for ober, terms in (filt.terms or {}).items() if terms}
    # Spelled out rather than `dataclasses.replace(filt, terms=None)`: the
    # guard test reads a one-argument `replace()` as `Path.replace`
    # (tests/test_protection.py).
    rest = Filter(**{**filt.__dict__, "terms": None})
    if chosen or matched is None:
        candidates, passed = rows, False
    else:
        candidates, passed = matched, True

    groups: dict[tuple[str, str | None, str | None], set] = {}
    confidences = filt.confidences
    for row in candidates:
        passing = counting(row.assignments, confidences)
        if not passing:
            continue
        carried = carried_terms(passing)
        # The one Oberkategorie whose choice this row fails is the only
        # one it still counts for; failing two, it counts for none.
        failed = [ober for ober, terms in chosen.items()
                  if not any((ober, begriff, fein) in carried for begriff, fein in terms)]
        if len(failed) > 1:
            continue
        if failed:
            carried = {entry for entry in carried if entry[0] == failed[0]}
            if not carried:
                continue
        if not passed and not rest.matches(row):
            continue
        group = key(row)
        for entry in carried:
            groups.setdefault(entry, set()).add(group)

    counts: dict[str, dict[Term, int]] = {
        ober: {term: 0 for term in vocabulary.terms(ober)}
        for ober in vocabulary.oberkategorien
    }
    # Sorted for the entries outside the vocabulary only - those of the
    # vocabulary have their place already. "ohne Begriff" last, as there.
    for (ober, begriff, fein), members in sorted(
        groups.items(),
        key=lambda item: (item[0][0], item[0][1] is None, item[0][1] or "", item[0][2] or ""),
    ):
        counts.setdefault(ober, {})[Term(begriff, fein)] = len(members)
    return counts


def modules_indexed(rows: list[PatchRow]) -> bool:
    """False for an index built before the module-name column existed."""
    return any(row.module_names is not None for row in rows)


def features_measured(rows: list[PatchRow]) -> bool:
    """False for an index built before the column existed - the filter
    section then has to say so rather than offer pills that match nothing."""
    return any(row.features is not None for row in rows)


def collect_collections(rows: list[PatchRow]) -> list[str]:
    return sorted({r.collection for r in rows})


def count_undetermined(rows: list[PatchRow]) -> int:
    return sum(1 for r in rows if r.is_undetermined)


def load_structure_vectors(conn: sqlite3.Connection) -> dict[int, dict[str, float]]:
    """file_id -> structural vector, for the similarity search.

    Loaded separately from load_rows and only when a similarity search is
    first requested: measured at 27 MB on disk, 0.3 s to read and parse,
    and 82 MB once held as dicts. Nobody who never asks for similar patches
    should pay that.

    Files indexed before the column existed have NULL and are simply absent
    from the result - the caller reports "reindex needed" rather than
    silently returning an empty ranking.
    """
    vectors: dict[int, dict[str, float]] = {}
    for file_id, blob in conn.execute(
        "SELECT id, structure_vector FROM files WHERE structure_vector IS NOT NULL"
    ):
        try:
            vectors[file_id] = json.loads(blob)
        except (TypeError, ValueError):
            continue
    return vectors
