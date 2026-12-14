"""The question before a category, a tag or an author by hand is set on
the ticked patches of the list, or taken back from them (Aufgabe 491, M1;
the author since Aufgabe 569, F-1).

A single patch is changed without a question and undone with Strg+Z
(Auftrag Abschnitt 196.2 Nr. 4). The ticked patches may be many - "Alle 19
im Ordner … auswählen" ticks a whole folder (Aufgabe 569, E-5), and the
largest folder of the index measured holds 7323 patches and 9327 copies of
them -, so it asks first, and says what it is about to do in numbers
(decisions of 2026-10-11 on Bericht 438, Frage 2 (4) (a), (5) (a) and (6)
(b), made for the way of a whole folder up to Aufgabe 568):

* what is assigned or removed, as the detail panel names it;
* how many patches are ticked, and how many byte-identical copies of them
  are not - the change reaches those too (Auftrag Abschnitt 196.2 Nr. 2);
* how many carry it by hand already;
* where a category is set: how many automatic assignments of its
  Oberkategorie it replaces on those files (Auftrag Abschnitt 202.2 (14);
  decision N12 of 2026-10-13, Aufgabe 447);
* where there are any, how many of the ticks the current filter does not
  list: they count all the same, and one could not tell from the list
  (M-6);
* that one "Rückgängig" takes all of it back.

**It counts as "Gilt für" does** (decision of 2026-10-18, Punkte 1 and 2;
Aufgabe 495): patches under "Duplikate ausblenden", the other files of
their groups as copies; without it files.

**An author has a question of its own** (`_author_question`; decision F-1
of 2026-10-28, Aufgabe 569), after the one an author for a whole folder had
up to 568 (Aufgabe 465, R1 and R2): a first line that names the name and
the number of ticked patches; that it holds for them and not for their
copies; how many carry the name already; what holds when the name is taken
away again; and how to undo it.

**Several fields with one click have a question of their own** (Aufgabe
565, F-8; `many_question`): one sentence names all of them, and below it
each field with the lines of its own question.

**`what` is named as the notice strip names it** (decision E-3 of
2026-10-28, Aufgabe 566; `MainWindow._named`): with the word of its kind -
Kategorie „…“, Tag „#…“, Autor „…“ -, so the sentences here put no quotes
of their own around it. **No "selbst" in these questions** (B-3).

Up to Aufgabe 568 a whole folder had a question of its own here (`box`,
`question`), named by its path; its way is gone (E-5).

The text is put together here from the numbers `ui/edits.checked_reach`
read, and is testable without a window; the `*_box` functions make the
modal box, which the window runs through its `_exec_dialog` seam.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QMessageBox, QPushButton, QWidget

from g1patchhamster.index.db import KIND_AUTHOR, KIND_CATEGORY
from g1patchhamster.ui import texts
from g1patchhamster.ui.edits import AuthorReach, FolderReach
from g1patchhamster.ui.safe_answer import make_safe

def _replaced(reach: FolderReach) -> str:
    category = texts.oberkategorie_label(reach.state.value)
    if reach.replaced == 1:
        return texts.FOLDER_ASK_ADD_REPLACES_ONE.format(category=category)
    return texts.FOLDER_ASK_ADD_REPLACES.format(count=texts.grouped(reach.replaced),
                                                category=category)


def _capital(text: str) -> str:
    """`text` with a capital first letter - "category “X”: …" begins a
    line in English (`MainWindow._named`)."""
    return text[:1].upper() + text[1:]


# --- the ticked patches (Aufgabe 491, M1) ------------------------------------


def _ticked(count: int, files: bool) -> str:
    if files:
        if count == 1:
            return texts.CHECKED_ASK_FILES_ONE
        return texts.CHECKED_ASK_FILES.format(count=texts.grouped(count))
    if count == 1:
        return texts.CHECKED_ASK_PATCHES_ONE
    return texts.CHECKED_ASK_PATCHES.format(count=texts.grouped(count))


def _unticked_copies(count: int) -> str:
    if count == 0:
        return texts.CHECKED_ASK_COPIES_NONE
    if count == 1:
        return texts.CHECKED_ASK_COPIES_ONE
    return texts.CHECKED_ASK_COPIES.format(count=texts.grouped(count))


def _group_copies(count: int) -> str:
    """The other files of the ticked patches' groups, ticked or not - the
    copies where patches are counted (Aufgabe 495, Punkt 1)."""
    if count == 0:
        return texts.CHECKED_ASK_COPIES_NONE
    if count == 1:
        return texts.CHECKED_ASK_COPIES_GROUPED_ONE
    return texts.CHECKED_ASK_COPIES_GROUPED.format(count=texts.grouped(count))


def _outside(count: int, files: bool) -> str:
    if files:
        return (texts.CHECKED_ASK_OUTSIDE_FILES_ONE if count == 1
                else texts.CHECKED_ASK_OUTSIDE_FILES.format(count=texts.grouped(count)))
    return (texts.CHECKED_ASK_OUTSIDE_ONE if count == 1
            else texts.CHECKED_ASK_OUTSIDE.format(count=texts.grouped(count)))


def _author_question(reach: AuthorReach, *, added: bool, outside: int, files: bool) -> str:
    """The whole text of the question for an author on the ticked patches
    (decision F-1 of 2026-10-28, Aufgabe 569), after the one for a whole
    folder (Aufgabe 465, R1 and R2): when it is set, `count` is every ticked
    file; when it is taken away, the ones that carry exactly this name by
    hand. Then that it holds for them and not for their copies; where there
    are any, how many of them the filter does not list and how many carry
    the name already; what holds afterwards; how to undo it. Its sentences
    name the kind themselves ("„X“ als Autor …"), and take the name as
    stored (`reach.value`). Counted in the ticked files: an author holds
    for one file (Etappe H4) - named "Dateien" where the list counts files
    ("Duplikate ausblenden" off, `files`), as "Gilt für" does."""
    what = reach.value
    count = reach.in_folder if added else reach.by_hand
    key = "CHECKED_ASK_AUTHOR_ADD" if added else "CHECKED_ASK_AUTHOR_REMOVE"
    key += "_FILES" if files else ""
    if count == 1:
        key += "_ONE"
    lines = [texts.CHECKED_ASK_AUTHOR_ONLY_FILES if files else texts.CHECKED_ASK_AUTHOR_ONLY]
    if outside:
        lines.append(_outside(outside, files))
    if added and reach.by_hand:
        lines.append(texts.FOLDER_ASK_ADD_BY_HAND.format(count=texts.grouped(reach.by_hand)))
    after = (texts.FOLDER_ASK_AUTHOR_ADD_AFTER.format(what=what) if added
             else texts.FOLDER_ASK_AUTHOR_REMOVE_AFTER)
    return "\n\n".join([getattr(texts, key).format(what=what, count=texts.grouped(count)),
                         "\n".join(lines), after, texts.FOLDER_ASK_AUTHOR_UNDO])


def checked_question(reach: FolderReach | AuthorReach, what: str, *, added: bool, outside: int,
                     group_of: Callable[[int], str] | None = None) -> str:
    """The whole text of the question before a category or a tag is set
    on every ticked patch, or taken back from them (M-6). `reach` is
    `edits.checked_reach`: its `in_folder` are the ticks the index holds,
    `copies` the byte-identical copies of them that are not ticked.
    `outside` is how many of the ticks the current filter does not list,
    counted as the numbers here are - and, where it is removed, only of
    those that carry it (`MainWindow._confirm_checked`; Aufgabe 498).

    **`group_of`, the group of a file id, counts patches** - "Duplikate
    ausblenden" on (Aufgabe 495, Punkt 1): the groups of the ticks, and
    as copies every other file of those groups, ticked or not; where it is
    removed, the groups that carry it by hand and their other files that
    do. **Without it the ticked files** ("3 ausgewählte Dateien";
    Punkt 2), and their copies that are not ticked, as up to Aufgabe 494.

    **Setting counts the ticks, removing counts the ones that carry it**,
    as for a folder (`question`): before it is set, the ticked patches and
    their copies, how many carry it by hand already, and for a category
    what it replaces; before it is removed, those of them that carry it by
    hand. Right under that first line, where there are any, how many "of
    them" the filter does not list (Aufgabe 498, B3 (6); until then below
    every other line, "… der ausgewählten Patches …"); last, how to undo
    it.

    An author (`AuthorReach`) by `_author_question` (Aufgabe 569, F-1).
    The setting and the removal of a category or a tag were worded first for
    a whole folder (`FOLDER_ASK_*`, up to Aufgabe 568) and are those words."""
    if reach.state.kind == KIND_AUTHOR:
        return _author_question(reach, added=added, outside=outside, files=group_of is None)
    lead = texts.CHECKED_ASK_ADD if added else texts.CHECKED_ASK_REMOVE
    undo = texts.FOLDER_ASK_ADD_UNDO if added else texts.FOLDER_ASK_REMOVE_UNDO
    lines = _checked_lines(reach, added=added, outside=outside, group_of=group_of)
    return "\n\n".join([_capital(lead.format(what=what)), "\n".join(lines), undo])


def _checked_lines(reach: FolderReach, *, added: bool, outside: int,
                   group_of: Callable[[int], str] | None) -> list[str]:
    """The lines of `checked_question` that count what it reaches, with the
    one of the ticks the filter does not list right under the first."""
    category = reach.state.kind == KIND_CATEGORY
    files = group_of is None
    carrying = {row[1] for row in reach.state.derived}
    if added:
        if files:
            reached = _ticked(reach.in_folder, True), _unticked_copies(reach.copies)
            by_hand = reach.by_hand
        else:
            patches = len({group_of(i) for i in reach.file_ids})
            reached = _ticked(patches, False), _group_copies(reach.state.files - patches)
            by_hand = len({group_of(i) for i in carrying})
        lines = [texts.FOLDER_ASK_ADD_REACH.format(patches=reached[0], copies=reached[1])]
        if by_hand:
            lines.append(texts.FOLDER_ASK_ADD_BY_HAND.format(count=texts.grouped(by_hand)))
        if category and reach.replaced:
            lines.append(_replaced(reach))
    else:
        if files:
            inside = reach.by_hand_in_folder
            reached = _ticked(inside, True), _unticked_copies(reach.by_hand - inside)
        else:
            patches = len({group_of(i) for i in carrying})
            reached = _ticked(patches, False), _group_copies(reach.by_hand - patches)
        lines = [texts.FOLDER_ASK_REMOVE_REACH.format(patches=reached[0], copies=reached[1])]
    if outside:
        # Right under the first line: "davon" is the patches it counts
        # (Aufgabe 498, B3 (6)) - not what is by hand or replaced.
        lines.insert(1, _outside(outside, files))
    return lines


def checked_box(parent: QWidget | None, reach: FolderReach | AuthorReach, what: str, *,
                added: bool, outside: int, group_of: Callable[[int], str] | None = None
                ) -> tuple[QMessageBox, QPushButton]:
    """(the question as a modal box, its button that says yes). Not run
    here: the caller does that and reads `clickedButton()`.

    "Abbrechen" is the default: a stray Return must not write to thousands
    of files - and it answers "Abbrechen" whatever had the focus
    (`make_safe`, Aufgabe 496). An author has its own title and, set, the
    button "Eintragen" (Aufgabe 465)."""
    dialog = QMessageBox(parent)
    dialog.setObjectName("checkedAddQuestion" if added else "checkedRemoveQuestion")
    author = reach.state.kind == KIND_AUTHOR
    dialog.setWindowTitle(texts.CHECKED_ASK_AUTHOR_TITLE if author
                          else texts.CHECKED_ASK_ADD_TITLE if added
                          else texts.CHECKED_ASK_REMOVE_TITLE)
    dialog.setText(checked_question(reach, what, added=added, outside=outside, group_of=group_of))
    dialog.setIcon(QMessageBox.Icon.Question)
    yes = dialog.addButton(texts.FOLDER_ASK_AUTHOR_ADD_YES if author and added
                           else texts.FOLDER_ASK_ADD_YES if added
                           else texts.FOLDER_ASK_REMOVE_YES,
                           QMessageBox.ButtonRole.AcceptRole)
    no = dialog.addButton(texts.FOLDER_ASK_NO, QMessageBox.ButtonRole.RejectRole)
    make_safe(dialog, no)
    return dialog, yes


# --- several fields with one click (Aufgabe 565, F-8) ------------------------


def _author_lines(reach: AuthorReach, *, added: bool, files: bool) -> list[str]:
    """The lines of an author in `many_question`: it reaches the ticked
    files alone, never their copies (Aufgabe 464; for the ticked patches
    since Aufgabe 569, F-1) - "Dateien" where the list counts files."""
    unit = "_FILES" if files else ""
    if added:
        key = "ASK_MANY_AUTHOR_ADD_REACH" + unit + ("_ONE" if reach.in_folder == 1 else "")
        lines = [getattr(texts, key).format(count=texts.grouped(reach.in_folder))]
        if reach.by_hand:
            lines.append(texts.FOLDER_ASK_ADD_BY_HAND.format(count=texts.grouped(reach.by_hand)))
        return lines + [texts.FOLDER_ASK_AUTHOR_ADD_AFTER.format(what=reach.value)]
    key = "ASK_MANY_AUTHOR_REMOVE_REACH" + unit + ("_ONE" if reach.by_hand == 1 else "")
    return [getattr(texts, key).format(count=texts.grouped(reach.by_hand)),
            texts.FOLDER_ASK_AUTHOR_REMOVE_AFTER]


def many_question(items: list[tuple[FolderReach | AuthorReach, str]], what: str, *,
                  added: bool, outsides: list[int],
                  group_of: Callable[[int], str] | None = None) -> str:
    """The question when the one button of "Selbst zuordnen" takes more than
    one field for the ticked patches - a category, a tag, an author (Aufgabe
    565, F-8; the author since Aufgabe 569, F-1). `items` are each field's
    reach with the field named as the notice strip names it ("Tag „#warm“",
    "Autor „Name“"), `what` all of them in one ("Kategorie „Bass › Bass
    Carpet“ und Tag „#warm“"), `outsides` for each item how many of the
    ticks the filter does not list, as `MainWindow._confirm_checked` counts
    them. The first sentence is that of one field (Aufgabe 566, B-3). Below
    it each field with the lines its own question would have
    (`_checked_lines`, `_author_lines`); the undo once, at the end. Up to
    Aufgabe 568 also for a whole folder, named by its path.

    **What every field reaches alike is said once** (decision B-4 of
    2026-10-28, Aufgabe 566): where the first line of each field -
    "Betroffen: …", and the one of those outside the filter under it - is
    the same for all, it stands once under the first sentence, and below it
    only the fields that have more to say - an author always, its lines
    count no duplicates. Up to Aufgabe 565 "Betroffen: 2 ausgewählte
    Patches" stood under each field."""
    lead = texts.CHECKED_ASK_ADD if added else texts.CHECKED_ASK_REMOVE
    blocks = [_capital(lead.format(what=what))]
    # (named, lines, how many of the first lines count what it reaches - 0
    # for an author, whose lines say something else: no duplicates).
    parts = []
    for position, (reach, named) in enumerate(items):
        if reach.state.kind == KIND_AUTHOR:
            lines, head = _author_lines(reach, added=added, files=group_of is None), 0
        else:
            lines = _checked_lines(reach, added=added, outside=outsides[position],
                                   group_of=group_of)
            head = 2 if outsides[position] else 1
        parts.append((named, lines, head))
    heads = {tuple(lines[:head]) for _named, lines, head in parts if head}
    if len(heads) == 1:
        blocks.append("\n".join(heads.pop()))
        parts = [(named, lines[head:], 0) for named, lines, head in parts]
    for named, lines, _head in parts:
        if lines:
            blocks.append("\n".join([_capital(texts.ASK_MANY_PART.format(what=named)), *lines]))
    blocks.append(texts.FOLDER_ASK_ADD_UNDO if added else texts.FOLDER_ASK_REMOVE_UNDO)
    return "\n\n".join(blocks)


def many_box(parent: QWidget | None, items: list[tuple[FolderReach | AuthorReach, str]],
             what: str, *, added: bool, outsides: list[int],
             group_of: Callable[[int], str] | None = None) -> tuple[QMessageBox, QPushButton]:
    """(the question as a modal box, its button that says yes), as
    `checked_box`: "Abbrechen" is the default, whatever has the focus."""
    dialog = QMessageBox(parent)
    dialog.setObjectName("checkedAddQuestion" if added else "checkedRemoveQuestion")
    dialog.setWindowTitle(texts.CHECKED_ASK_ADD_TITLE if added
                          else texts.CHECKED_ASK_REMOVE_TITLE)
    dialog.setText(many_question(items, what, added=added, outsides=outsides,
                                 group_of=group_of))
    dialog.setIcon(QMessageBox.Icon.Question)
    yes = dialog.addButton(texts.FOLDER_ASK_ADD_YES if added else texts.FOLDER_ASK_REMOVE_YES,
                           QMessageBox.ButtonRole.AcceptRole)
    no = dialog.addButton(texts.FOLDER_ASK_NO, QMessageBox.ButtonRole.RejectRole)
    make_safe(dialog, no)
    return dialog, yes


def clear_question(count: int, outside: int, files: bool = False) -> str:
    """The question before "Auswahl aufheben" takes every tick away, asked
    only where ticks outside the current filter go too (decision of
    2026-10-18 on Bericht 491, S-j (b); Aufgabe 494, N-3): how many, how
    many of them outside, and that it cannot be undone. `count` is every
    tick, `outside` those the filter does not list (`selected_outside`),
    both as the box "Ausgewählte Patches" counts them: patches, or with
    `files` files (Aufgabe 495, Punkt 2). **Where all of them lie outside,
    one sentence says so** ("Sie liegen alle ausserhalb …"; Punkt 5) rather
    than "bei allen 3 … Davon liegen 3 …"."""
    if count == 1:
        lines = [texts.CHECKED_CLEAR_ASK_FILES_ONE if files else texts.CHECKED_CLEAR_ASK_ONE]
    elif outside >= count:
        lines = [(texts.CHECKED_CLEAR_ASK_FILES_ALL_OUTSIDE if files
                  else texts.CHECKED_CLEAR_ASK_ALL_OUTSIDE).format(count=texts.grouped(count))]
    else:
        lines = [(texts.CHECKED_CLEAR_ASK_FILES if files
                  else texts.CHECKED_CLEAR_ASK).format(count=texts.grouped(count)),
                 texts.CHECKED_CLEAR_ASK_OUTSIDE_ONE if outside == 1
                 else texts.CHECKED_CLEAR_ASK_OUTSIDE.format(outside=texts.grouped(outside))]
    return "\n\n".join([" ".join(lines), texts.CHECKED_CLEAR_ASK_NO_UNDO])


def clear_box(parent: QWidget | None, count: int, outside: int,
              files: bool = False) -> tuple[QMessageBox, QPushButton]:
    """(the question as a modal box, its button that says yes), as `checked_box`:
    "Abbrechen" is the default, whatever has the focus."""
    dialog = QMessageBox(parent)
    dialog.setObjectName("checkedClearQuestion")
    dialog.setWindowTitle(texts.CHECKED_CLEAR)
    dialog.setText(clear_question(count, outside, files))
    dialog.setIcon(QMessageBox.Icon.Question)
    yes = dialog.addButton(texts.CHECKED_CLEAR, QMessageBox.ButtonRole.AcceptRole)
    no = dialog.addButton(texts.FOLDER_ASK_NO, QMessageBox.ButtonRole.RejectRole)
    make_safe(dialog, no)
    return dialog, yes
