"""Copying chosen patches out of the archive.

**The archive is read-only, always** (Auftrag Abschnitt 4). This module
opens source files for reading and writes only inside the folder the user
picked in the settings. It never renames, moves or deletes anything under
the archive, and `copy_plan` refuses outright if the target folder turns
out to contain the sources - see `ExportIntoArchive`.

Planning and copying are separate on purpose. `plan_export` is pure: it
decides every target name without touching a disk, so the naming rules -
which are the whole difficulty here - can be tested exhaustively and fast.
`copy_plan` is the thin loop that actually writes.

The naming rules, all three decided by the Auftraggeber on 2026-08-09:

1. **The original file name, unchanged, whenever it is free.** 33.9% of
   the archive's names are unique, and those patches should arrive looking
   exactly as they left.
2. **On collision, the alphabetically first Oberkategorie in front**
   (`Bass_LeadSaw02.pch`). Alphabetical rather than "highest confidence":
   across all 483 patches carrying several categories, confidence is tied
   in every single case, so ranking by it would be a criterion in name
   only. Measured, not assumed.
3. **Undetermined patches get no prefix**, they go straight to numbering.
   Auftrag 14.2 requires that "ohne Kategorie" never reads as a category of
   its own, and in a sorted target folder an `OhneKategorie_` prefix would
   file itself among the real ones.

**The prefix comes from the fixed Oberkategorien only** (Etappe I, Aufgabe
489; decision (13) of 2026-10-17 on Bericht 488): "MyPatches", the key of
the user's own categories, sorts before "Synth" but says nothing about the
sound the prefix groups by. A patch that carries own categories alone is
numbered, as one without a category.

Numbering carries the rest, and it is the normal case, not the edge: 66.0%
of the archive's file names occur more than once, and the category prefix
resolves only about 13% of those.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from g1patchhamster.categorize.begriffe import MYPATCHES
from g1patchhamster.protection import guard_write
from g1patchhamster.ui.data import PatchRow, by_normalized_hash, split_duplicates


class ExportIntoArchive(Exception):
    """The chosen target folder holds the patches being exported.

    Copying there could overwrite a source file, which is the one thing
    Auftrag Abschnitt 4 rules out. Raised before anything is written.
    """


@dataclass(frozen=True)
class ExportItem:
    row: PatchRow
    target_name: str

    @property
    def renamed(self) -> bool:
        return self.target_name != Path(self.row.path).name


@dataclass(frozen=True)
class ExportPlan:
    items: tuple[ExportItem, ...]
    #: Rows dropped because an earlier row had the same content. Kept as
    #: rows rather than a count so a caller could name them if it wanted.
    duplicates: tuple[PatchRow, ...]

    @property
    def renamed(self) -> int:
        return sum(1 for item in self.items if item.renamed)


@dataclass(frozen=True)
class ExportReport:
    written: tuple[Path, ...]
    duplicates: int
    renamed: int
    #: (row, reason) for each file that could not be copied. One unreadable
    #: file must not abandon the other 199.
    failed: tuple[tuple[PatchRow, str], ...]


def plan_export(rows: Iterable[PatchRow], taken: Iterable[str] = ()) -> ExportPlan:
    """Decide what lands in the target folder under which name.

    `taken` are names already present there. Existing files are treated as
    occupied rather than overwritten: the target folder belongs to the
    user, and silently replacing something they put there is not ours to
    do. A second export of the same selection therefore adds numbered
    copies instead of quietly clobbering the first.
    """
    # Case-insensitive, though Linux is not: the target may sit on an
    # exFAT stick or a macOS volume, where "A.pch" and "a.pch" are one
    # file. Comparing this way never overwrites, it only numbers slightly
    # more often - the failure this avoids is the destructive one.
    used = {name.lower() for name in taken}

    # Content-identical copies are dropped, decided by the Auftraggeber:
    # 48.8% of the archive's name collisions are copies of one another, so
    # without this a target folder fills up with the same sound under
    # several numbers. Shared with the list's "Hide duplicates" filter
    # (Auftrag 16.4) - same question, and the two must not drift apart.
    #
    # **The digests differ, on purpose.** The list filter goes by bytes,
    # which Auftrag 16.4 names; the export goes by content, which is what
    # "the same sound arriving twice" means. Byte-identity is the stricter
    # of the two, so the export skips 171 rows archive-wide that the list
    # filter would still show - measured, and in the safe direction: the
    # export never keeps a copy the list would have hidden.
    keep, duplicates = split_duplicates(rows, by_normalized_hash)

    items: list[ExportItem] = []
    for row in keep:
        name = _free_name(row, used)
        used.add(name.lower())
        items.append(ExportItem(row=row, target_name=name))

    return ExportPlan(items=tuple(items), duplicates=tuple(duplicates))


def _free_name(row: PatchRow, used: set[str]) -> str:
    original = Path(row.path).name
    stem, suffix = _split(original)

    if original.lower() not in used:
        return original

    # Rule 2: the alphabetically first Oberkategorie, and only if there is
    # one - an own category is none here (decision (13), Aufgabe 489).
    # `category_names` is in assignment order, so it has to be sorted
    # here - assignment order is a fact about the pipeline, not about the
    # patch, and would make the exported name depend on indexing order.
    # Nor is a second place (`Assignment.derived`, Aufgabe 533): a Theremin
    # patch stays `Lead_`, as the index files it.
    categories = sorted({a.oberkategorie for a in row.assignments
                         if not a.derived and a.oberkategorie != MYPATCHES})
    if categories:
        prefixed = f"{categories[0]}_{stem}"
        if f"{prefixed}{suffix}".lower() not in used:
            return f"{prefixed}{suffix}"
        # Two Bass patches both called LeadSaw02: keep the prefix and
        # number it, so the folder still groups by category.
        stem = prefixed

    # Rule 3, and the ordinary case for undetermined patches.
    number = 2
    while True:
        candidate = f"{stem}_{number}{suffix}"
        if candidate.lower() not in used:
            return candidate
        number += 1


def _split(name: str) -> tuple[str, str]:
    """Stem and suffix, keeping the archive's own spelling of the suffix.

    `.PCH` occurs alongside `.pch` and both are copied through untouched -
    the file name is data about the archive, not something to tidy up.
    """
    dot = name.rfind(".")
    return (name[:dot], name[dot:]) if dot > 0 else (name, "")


def copy_plan(plan: ExportPlan, folder: Path | str) -> ExportReport:
    """Write the plan into `folder`, creating it if need be.

    Two refusals, and they are not the same rule. `guard_write` refuses a
    target inside a protected root however the sources were chosen, and is
    the one that holds when the target sits *beside* them - the case this
    function used to wave through. The source check below refuses copying
    a selection into the folder it came from even when that folder is not
    protected at all - which an export target, since β (Aufgabe 306), never
    is.
    """
    folder = guard_write(folder)

    for item in plan.items:
        source = Path(item.row.path).resolve()
        if folder == source.parent or folder in source.parents:
            raise ExportIntoArchive(folder)

    folder.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    failed: list[tuple[PatchRow, str]] = []
    for item in plan.items:
        # Guarded per file, not only per folder: the target name is built
        # from patch and category names, and a name that ever escaped its
        # folder would otherwise leave the guarded ground unnoticed.
        target = guard_write(folder / item.target_name)
        try:
            # copy2, not copy: the modification date is information about
            # the archive worth carrying across.
            shutil.copy2(item.row.path, target)
        except OSError as error:
            failed.append((item.row, error.strerror or str(error)))
            continue
        written.append(target)

    return ExportReport(
        written=tuple(written),
        duplicates=len(plan.duplicates),
        renamed=plan.renamed,
        failed=tuple(failed),
    )


def existing_names(folder: Path | str) -> Sequence[str]:
    """What is already in the target folder, or nothing if it has none."""
    folder = Path(folder)
    if not folder.is_dir():
        return ()
    return [entry.name for entry in folder.iterdir() if entry.is_file()]
