"""The folders the index is built from, and what must not overlap.

The archive is one root with three known collections under it. A second,
freely chosen root holds the Auftraggeber's own patches - saved by NME
after editing at the G1, never by this app (Auftrag Abschnitt 7: editing
and saving stay with NME, we only ever read).

Qt-free on purpose: `cli/build_index.py` must not pull PySide6 in, and the
same checks have to hold whether a folder arrives from the settings dialog
or from a command line.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

#: Collection key for the second root. English, like every internal
#: identifier (Auftrag Abschnitt 4); the German label lives in ui/texts.py.
OWN_COLLECTION = "own_patches"

#: The archive's own three, in the order the index builder walks them.
ARCHIVE_COLLECTIONS = ("011_patches", "014_threads", "015_workshops")

# **Hier stand `DEFAULT_ARCHIVE_ROOT`, und hier steht nichts mehr**
# (Aufgabe 322, Schritt 2 von Posten A1). Wer nach dem Namen sucht, sucht
# den Archivort: der ist seit Aufgabe 320 eine Einstellung und wird von
# `archivort.read_archive_root()` gelesen. Bis Aufgabe 322 blieb die
# Konstante als Quelle einer einmaligen Übernahme stehen; nachdem der
# Auftraggeber am 2026-09-23 bestätigt hatte, dass die Einstellung bei ihm
# steht, war sie nur noch der eine fest eingebaute Pfad, den das Paket
# nicht enthalten soll. `test_t4_the_fixed_path_appears_nowhere_in_the_package`
# hält jetzt fest, dass er nirgends mehr steht.
#
# Ein Rechner ohne Archivort-Einstellung hat kein Archiv - kein
# Vorgabewert tritt an die Stelle. `build_initial_roots(None, ...)` sagt
# genau das und ist der vorgesehene Fall (Aufgabe 56).


class FolderConflict(Exception):
    """The chosen folder overlaps something it must not.

    Carries a `reason` the caller turns into a sentence, rather than a
    ready-made message: this module is Qt-free and stays out of the German
    texts (Auftrag Abschnitt 4).
    """

    def __init__(self, reason: str, other: Path):
        super().__init__(f"{reason}: {other}")
        self.reason = reason
        self.other = other


#: Reason codes. Kept as constants so the texts table and the raise site
#: cannot drift apart on a typo.
INSIDE_ARCHIVE = "inside_archive"
INSIDE_EXPORT = "inside_export"
NOT_A_FOLDER = "not_a_folder"


def overlaps(a: Path, b: Path) -> bool:
    """True if the two folders are the same or one contains the other.

    Symmetric on purpose: picking the archive's parent is as bad as picking
    the archive itself, and both directions of nesting cause the same
    damage. Paths are resolved first, so a symlink or a `..` cannot walk
    around the check.
    """
    a, b = Path(a).resolve(), Path(b).resolve()
    return a == b or a in b.parents or b in a.parents


def check_own_folder(
    folder: Path, archive_root: Path, export_folder: Path | None = None
) -> None:
    """Raise FolderConflict unless `folder` can serve as the second root.

    Two hazards, both silent if unchecked:

    * **Overlapping the archive** would index every file twice. Every row
      would then carry the duplicate mark, and the "Hide duplicates"
      filter would hide half the list - a broken-looking app whose cause
      sits in a settings dialog nobody would think to suspect.
    * **Overlapping the export target** closes a loop: each export writes
      copies into a folder that the next start reads back in as own
      patches, so the index grows with every export-and-restart.

    The export folder is optional because the archive check has to work
    before any export target exists.
    """
    folder = Path(folder)
    if not folder.is_dir():
        raise FolderConflict(NOT_A_FOLDER, folder)
    if overlaps(folder, archive_root):
        raise FolderConflict(INSIDE_ARCHIVE, Path(archive_root))
    if export_folder is not None and overlaps(folder, export_folder):
        raise FolderConflict(INSIDE_EXPORT, Path(export_folder))


def folder_fingerprint(folder: Path) -> str:
    """A cheap digest of what a folder currently holds.

    Answers one question: has anything changed since we last read it. The
    alternative is re-reading and re-classifying on every start, which
    costs 2.5 s of classification for a folder that usually did not
    change - measured over the whole index, and unavoidable there because
    the hash transfer needs the archive as donor.

    Name, size and modification time of every .pch, hashed. **Not the
    contents**: reading them is the expensive thing this exists to avoid.
    A patch edited at the G1 and saved back gets a new size or a new
    mtime, and NME writes both; a file whose bytes change while size and
    mtime stay exactly the same would be missed, which no ordinary save
    produces.

    An unreadable folder yields the empty digest, which never matches a
    stored one - so a vanished folder always counts as changed and the
    collection is emptied rather than left stale.
    """
    folder = Path(folder)
    if not folder.is_dir():
        return ""
    digest = hashlib.sha256()
    entries = []
    for root, _dirs, names in os.walk(folder):
        for name in names:
            if not name.lower().endswith(".pch"):
                continue
            path = Path(root) / name
            try:
                info = path.stat()
            except OSError:
                continue
            entries.append((str(path), info.st_size, info.st_mtime_ns))
    # Sorted, or the digest would depend on the order the file system
    # happens to hand the names back and every start would look changed.
    for path, size, mtime in sorted(entries):
        digest.update(f"{path}|{size}|{mtime}\n".encode())
    return digest.hexdigest()


# --- the folder list (Auftrag Abschnitt 24) ---------------------------
#
# Everything above this line serves the fixed pair "archive plus one own
# folder". Everything below is the list that replaces it. The two live
# side by side until the callers move over, step by step - `check_own_folder`
# still answers the old question and is still the only caller of the
# symmetric `overlaps` above.


@dataclass(frozen=True)
class Root:
    """One folder in the list, and what it is for.

    `label` becomes the `collection` value in the index, which is why it is
    stored rather than derived from the path: two folders can both be
    called `Patches`, and the user is the one who knows which is which.

    **`read` and `write` are independent, and both may be true** (decided
    2026-08-12). A folder that is indexed *and* exported into is the
    natural case for someone managing only their own patches - "sort some
    out and keep them here". The earlier design forbade it. What follows
    from it has to be said in the dialog rather than prevented: an exported
    copy is byte-identical to its source, so it shows up as a duplicate and
    disappears under "Hide duplicates". That is correct behaviour, not a
    fault, but it surprises anyone who was not told.

    **Protected is derived, not stored** (Vorgabe β, entschieden
    2026-09-21, VEROEFFENTLICHUNG.md E11; gebaut in Aufgabe 306): an entry
    is protected unless it is explicitly an export target. It used to be a
    field of its own with the default `False`, which left every folder
    somebody added unprotected unless they ticked a box - on a machine
    without the archive that meant nothing was protected at all (Bericht
    305, Teil B). Deriving it also makes "write *and* protected" a state
    that cannot be expressed any more, rather than one that `writable_roots`
    had to resolve.

    **`rescan` is the other half of what `protected` used to mean.** Until
    Aufgabe 306 a protected folder was also never re-read, neither at
    startup nor on "Jetzt aktualisieren" - meant for the archive, whose
    re-read takes minutes (Auftrag 24.11). With β every read folder is
    protected, and keeping that coupling would have frozen them all. So the
    two are separate now: `rescan` says whether the startup check and the
    refresh button look at this folder. Off for the archive's own entries;
    for a folder a person adds, the "Ordner" dialog sets it once "read" is
    ticked there (Aufgabe 429, Entscheid D2 of 2026-10-10 - until then it
    said here "on for anything a person adds", and the dialog opened with
    both ticked). The defaults of the fields below are those of the class,
    for an entry built in code; the dialog starts with nothing ticked.

    There is deliberately no `presorted` field. It would be an
    ackowledgement the user could set and never truthfully could: the
    presorted folder names are the archive's own (`CategoriesArchive`,
    `SORTED CLAVIA 3.03`), hard-coded in index/classify.py, and someone
    without the archive does not get those categories from their own
    folder names - with a reference table in the package
    (categorize/reference.py) they get them from the table, which the
    package carries since Aufgabe 400 (Auftrag Abschnitt 208.3). The index
    builder derives it instead.
    """

    path: Path
    label: str
    read: bool = True
    write: bool = False
    #: Whether the startup check and "Jetzt aktualisieren" re-read this
    #: folder when its fingerprint changed. Independent of `write` - see
    #: the class docstring.
    rescan: bool = True
    #: Which level under `path` names the author, or None for "this entry
    #: names none".
    #:
    #: 1 means the first folder under the root, which is how the archive's
    #: `011_patches` is arranged - `011_patches/Hordijk_Rob/Foo.pch`. Nobody
    #: else's library has to be arranged that way, and guessing would be
    #: worse than saying nothing: a library sorted by `Bass/`, `Lead/` would
    #: acquire an author called Bass. Hence None as the default, and hence
    #: this being a property of the entry rather than a rule in the code.
    #:
    #: One rule in the code since Aufgabe 428, for an entry with None: the
    #: folder below a folder named `011_patches`, wherever the entry's path
    #: has one, names the author (ui/data.py, `_author_in`; Auftrag
    #: Abschnitt 207.2, Frage 1 (c)). That is the archive's own arrangement
    #: recognised by its own name, not a guess about anybody's library.
    author_depth: int | None = None

    @property
    def protected(self) -> bool:
        """Nothing may be written here unless it is an export target (β).

        A property, not a field, so that no stored value and no constructor
        argument can say otherwise - `Root(..., protected=...)` fails
        loudly rather than being quietly ignored.
        """
        return not self.write


#: How many folders the list holds. **A guard against derailment, not a
#: usability threshold, and not a statement about how anyone should
#: organise their patches** (Auftraggeber, 2026-08-12: "jedem sein Chaos
#: lassen").
#:
#: Measured before choosing it, and the measurement did not support the
#: reasoning it was meant to: a row is 42px, the settings dialog can show
#: about five of them on an 800px-usable screen, so the list scrolls from
#: six entries onward whatever number stands here. Startup does not bind
#: either - `folder_fingerprint` costs 38ms on a 7455-file folder and 2ms
#: on a realistic own folder.
#:
#: So 20 is chosen, not derived: high enough that no real collection meets
#: it, low enough that a script adding folders in a loop is caught before
#: the program starts slowly. The reason belongs where a user reads it -
#: see the dialog's own hint text, and the manual this project does not
#: have yet.
MAX_ROOTS = 20

#: Reason codes for the list, alongside the three above.
TOO_MANY_ROOTS = "too_many_roots"
DUPLICATE_LABEL = "duplicate_label"
OVERLAPPING_ROOTS = "overlapping_roots"
NO_ROLE = "no_role"
RESERVED_LABEL = "reserved_label"
#: The folder is already in the list, as itself (Aufgabe 376, T1). Asked by
#: `check_not_listed` before `check_roots`, which says OVERLAPPING_ROOTS for
#: this too - "lies inside another one" is true of a nested folder, and
#: reads as wrong for the same folder chosen twice.
SAME_FOLDER = "same_folder"

#: Collection names the index already uses. A label colliding with one of
#: these would merge a folder into rows that belong to something else -
#: same column, same value, no way to tell them apart afterwards.
#:
#: **Checked where a label is chosen, not where a list is validated.** The
#: distinction only became visible in step 2: the migration has to hand out
#: exactly these labels, because the rows already in the index carry them
#: and renaming would orphan every one. So `check_roots` stays about
#: structure, and `check_new_label` guards what a person may type.
RESERVED_LABELS = frozenset(ARCHIVE_COLLECTIONS) | {OWN_COLLECTION}


def check_root(root: Root) -> None:
    """Raise FolderConflict unless this entry is usable on its own.

    Only what can be judged without seeing the others; `check_roots` adds
    the rest. Split so the dialog can complain about a bad path while the
    user is still typing, without needing the whole list.
    """
    if not root.read and not root.write:
        raise FolderConflict(NO_ROLE, Path(root.path))
    if not Path(root.path).is_dir():
        raise FolderConflict(NOT_A_FOLDER, Path(root.path))


def check_roots(roots: Sequence[Root]) -> None:
    """Raise FolderConflict unless the list as a whole is usable.

    The overlap check is pairwise and uses the symmetric `overlaps`, for
    the same reason it was symmetric before: a root that *contains* another
    root reads its files a second time, and every row would then carry the
    duplicate mark while "Hide duplicates" hid half the list. That is
    the indexing rule.

    It is emphatically **not** the writing rule. `protection.guard_write`
    refuses a target inside a protected root and says nothing about
    ancestors, because the archive lives under the home directory and a
    symmetric rule there would refuse the documents folder - which is where
    exports are meant to go. The two rules look alike and must not be
    merged; see protection.py, which says the same thing from its side.
    """
    if len(roots) > MAX_ROOTS:
        raise FolderConflict(TOO_MANY_ROOTS, Path(roots[MAX_ROOTS].path))

    seen_labels: set[str] = set()
    for root in roots:
        check_root(root)
        if root.label in seen_labels:
            raise FolderConflict(DUPLICATE_LABEL, Path(root.path))
        seen_labels.add(root.label)

    for i, first in enumerate(roots):
        for second in roots[i + 1:]:
            if overlaps(first.path, second.path):
                raise FolderConflict(OVERLAPPING_ROOTS, Path(second.path))


def check_not_listed(folder: Path, existing: Sequence[Root]) -> None:
    """Raise FolderConflict(SAME_FOLDER) if `folder` is one of the folders
    of `existing` - the same folder, not one inside or around it.

    Separate from `check_roots`, which is left as it is: it asks whether a
    whole list is sound, for every caller, and answers OVERLAPPING_ROOTS
    for both cases alike. The dialog asks this first, so the
    person who picked a folder the list already has is told so rather
    than that it lies inside another (Aufgabe 376, T1). Resolved like
    `overlaps`, so a symlink or a `..` is the same folder here too.
    """
    resolved = Path(folder).resolve()
    for root in existing:
        if Path(root.path).resolve() == resolved:
            raise FolderConflict(SAME_FOLDER, Path(root.path))


def protected_paths(roots: Sequence[Root]) -> tuple[Path, ...]:
    """The folders nothing may be written into, in list order.

    Feeds `protection.PROTECTED_ROOTS` once the callers move over (step 4).
    A function rather than a constant because the list is a setting now,
    and a constant would freeze whatever it was at import time.
    """
    return tuple(Path(root.path) for root in roots if root.protected)


def writable_roots(roots: Sequence[Root]) -> tuple[Root, ...]:
    """The entries an export may target.

    Since β (Aufgabe 306) simply the ones with `write`: `protected` is
    derived from it, so the two can no longer disagree. A stored setting
    that claims both - written before β, or by hand - is resolved where it
    is read (`ui/settings._read_roots`), in favour of the protection.
    """
    return tuple(root for root in roots if root.write)


def owns_reserved_label(label: str, path: Path | None,
                        archive_root: Path | None = None) -> bool:
    """True when this folder is genuinely the collection that name belongs to.

    The archive's three collection names are reserved because a *different*
    folder wearing one of them would merge into rows that are not its own.
    That danger comes from the mismatch, not from the name - the real
    `011_patches` carrying the label `011_patches` is the arrangement the
    index was built around.

    `archive_root` is passed in rather than read here: this module is
    Qt-free and, since Aufgabe 320, the archive is a setting rather than a
    constant. **Without it the answer is False** - a machine that has no
    archive configured has no folder that owns a reserved name, which is
    the careful answer and the one that keeps a stranger's `011_patches`
    from merging into somebody else's rows.
    """
    if path is None or archive_root is None or label not in ARCHIVE_COLLECTIONS:
        return False
    try:
        return Path(path).resolve() == (Path(archive_root) / label).resolve()
    except OSError:
        # An unreadable or vanished path is not the archive, and deciding
        # that is not this function's job - check_root reports it properly.
        return False


def check_new_label(label: str, existing: Sequence[Root] = (),
                    path: Path | None = None,
                    archive_root: Path | None = None) -> None:
    """Raise FolderConflict unless a person may choose this label.

    Separate from `check_roots` on purpose. That one asks whether a list is
    structurally sound, and the migration builds lists carrying exactly the
    reserved names - it must, because rows already in the index are keyed on
    them. This one asks a different question: may somebody type this into
    the dialog.

    THE PATH ARGUMENT EXISTS BECAUSE OF A DEAD END, 2026-08-13. Without it
    the answer was no for every reserved name, and that made removing the
    archive entry a one-way door: the confirmation dialog lets it go, and
    "Hinzufügen..." then refuses to take it back, because the only name the
    index will accept for that folder is the one name nobody may type. The
    Auftraggeber hit this on 2026-08-12 and the entry had to be restored by
    editing the settings file.

    So the check now asks what it always meant to ask. A reserved name is
    refused for a folder that is not that collection - which is the whole
    point, since a stranger wearing the label would merge into rows it does
    not own - and allowed for the folder the name was reserved *for*.
    OWN_COLLECTION stays refused outright: it has no fixed path to match
    against, so there is nothing to recognise it by.

    `archive_root` is handed down to `owns_reserved_label` - see there for
    why it is a parameter and why None means "refuse" (Aufgabe 320).
    """
    if label in RESERVED_LABELS and not owns_reserved_label(label, path,
                                                            archive_root):
        raise FolderConflict(RESERVED_LABEL, Path(label))
    if any(root.label == label for root in existing):
        raise FolderConflict(DUPLICATE_LABEL, Path(label))


def build_initial_roots(
    archive_root: Path | None,
    own_folder: Path | None,
    export_folder: Path | None,
) -> tuple[Root, ...]:
    """Today's fixed arrangement, expressed as a list.

    Pure, so the migration can be checked without a settings file - and so
    the "no archive here" case is a normal outcome rather than an error.
    `archive_root=None` says exactly that and is not an error either: the
    own folder and the export target still come across.

    **Three archive entries, not one.** The archive root holds three
    collections, and those names are already the `collection` values on
    50681 rows in the index. One entry per collection keeps every stored
    row exactly where it is; a single entry labelled "archive" would have
    orphaned all of them or forced a special case into the index builder,
    which is what decision 3 of the concept set out to remove. Collections
    whose folder is not there are skipped, which is how a machine without
    the archive ends up with a short list or none at all.
    """
    roots: list[Root] = []
    # None since Aufgabe 320: the archive is a setting, and a machine
    # without one has no archive collections. Not `Path("")` - that is the
    # working directory, and a folder called `011_patches` next to wherever
    # the program was started from would quietly become an archive entry.
    for collection in ARCHIVE_COLLECTIONS if archive_root is not None else ():
        folder = Path(archive_root) / collection
        if folder.is_dir():
            roots.append(Root(
                path=folder, label=collection, read=True, write=False,
                # Not re-read at startup: 50681 files, indexed by
                # `g1patchhamster-index` (Auftrag 24.11).
                rescan=False,
                # Only the main collection is arranged by author. The other
                # two hold threads and workshops, whose folders are topics.
                author_depth=1 if collection == ARCHIVE_COLLECTIONS[0] else None,
            ))
    if own_folder is not None and Path(own_folder).is_dir():
        roots.append(Root(path=Path(own_folder), label=OWN_COLLECTION,
                          read=True, write=False))
    if export_folder is not None:
        roots.append(Root(path=Path(export_folder), label=EXPORT_LABEL,
                          read=False, write=True))
    return tuple(roots)


#: What the migrated export target is called. Not a collection name: it is
#: never read, so nothing is ever stored under it.
EXPORT_LABEL = "export"


def warns_about_duplicates(root: Root) -> bool:
    """Whether this entry needs the sentence about exported copies.

    True for an entry that is both read and written. Exporting into a
    folder that is also indexed is allowed on purpose (2026-08-12) - "sort
    some out and keep them here" is the natural case for someone managing
    only their own patches. What follows is not a fault and is not
    prevented: the copy is byte-identical to its source, so it shows up as
    a duplicate and disappears under "Hide duplicates".

    A predicate rather than a message, because this module is Qt-free and
    stays out of the texts. The dialog shows the sentence (step 6); the
    rule about when lives here, where the roles are defined.
    """
    return root.read and root.write
