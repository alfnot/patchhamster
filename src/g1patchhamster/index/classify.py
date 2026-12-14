"""Derive presorted tree, category, subcategory and the CategoriesArchive
third level from a file's path, for the two known human-sorted subtrees
(Auftrag Abschnitt 1/10) - wherever they sit under a read folder.

**Fix 2026-08-07:** the first version returned only (tree, category) and
therefore silently discarded CategoriesArchive's second folder level.
Measured consequence: no CategoriesArchive file lives at depth 1 - all
7268 sit two (74.2%) or three (25.8%) levels deep - so the discarded level
was the actual Unterkategorie for every single one of them, 123 distinct
names (Moog, Rhodes, Bassdrum, Vocoder01, ...). 6905 of 7268 assignments
ended up storing the tautology "Synth -> Synth". Now captured.

Level semantics differ between the two trees, because their shapes differ:

  CategoriesArchive/Bass/BassDistorted/x.pch
      category = "Bass"          (level 1, maps to an Oberkategorie)
      subcategory = "BassDistorted"  (level 2, the real Unterkategorie)

  CategoriesArchive_Smith_Tony/SORTED CLAVIA 3.03/BASS 3.03/x.pch
      category = "BASS 3.03"     (the only meaningful level; the
                                  "SORTED CLAVIA 3.03" folder is a container)
      subcategory = None

Deeper levels were deliberately not captured at first: CategoriesArchive
has a third level for 25.8% of files, and the Auftraggeber deferred that
decision on 2026-08-07 (weaker coverage, and recurring modifiers like
"Mellow" cut across categories rather than nesting under them).

**Answered 2026-10-03 (Auftrag Abschnitt 202.2 (2)): the third level is
captured** - as a value of its own, `third_level` below, stored in
`files.third_level`. It does not move the Unterkategorie: that stays the
second level, so `tree_and_category` and `unterkategorie_for` are
unchanged and every stored category row keeps its meaning.

  CategoriesArchive/EmulationsOfInstruments/Vox/Chor/x.pch
      category = "EmulationsOfInstruments", subcategory = "Vox"
      third level = "Chor"   (the folder name as written on disk)

Measured on the archive (Aufgabe 383): 1874 of 7268 CategoriesArchive
files have one, in 43 folders under 10 subcategories; none sits deeper.
A fourth level would not be stored. Smith_Tony is not covered: its one
deeper folder on disk (under DRUM 3.03) holds no .pch file.

**At any depth since Aufgabe 386** (Auftraggeber's decision 2026-10-04 on
question 8 (a) of Bericht 385; Auftrag Abschnitt 201.4 (2)). Until then the
collection had to be the first folder below the read folder - true of
011_patches, but not of someone who lists the folder `archive.zip` unpacks
into (`archive/011_patches/CategoriesArchive/...`): measured in Bericht
385 D.2, 0 instead of 22070 presorted files. Now the first folder on the
way down from the read folder that is named `CategoriesArchive` or
`CategoriesArchive_Smith_Tony` is the collection, and everything from it
on is read exactly as the first folder used to be:

  archive/011_patches/CategoriesArchive/Bass/BassDistorted/x.pch
      tree = "CategoriesArchive", category = "Bass",
      subcategory = "BassDistorted"   (as if 011_patches were listed)

Smith_Tony still needs `SORTED CLAVIA 3.03` right below it for a category.

**The first one wins** when a path names a collection more than once, or
names both: `CategoriesArchive/Bass/CategoriesArchive_Smith_Tony/...` is a
CategoriesArchive file whose subcategory happens to carry that name.
Chosen because it leaves every path the first-folder rule read unchanged
- a path that begins with a collection still begins with it - so no
existing index row moves (measured on the Auftraggeber's index: 0 of
85996), and because a folder inside a collection is part of that
collection's own structure, not a second collection. Only folders are
searched, never the filename.

**By its inner folders too, since Aufgabe 428** (Weg S; Auftrag Abschnitt
207.4, Frage 1 (a)): a collection folder may be called whatever its owner
likes (207.4, Frage 2), so where no folder of a path is named like a
collection, the two are known by what lies inside them -

  Tony Smyth          `SORTED CLAVIA 3.03` directly above one of his
                      folders that has an Oberkategorie (taxonomy.py)
  CategoriesArchive   a category directly above one of its subcategories,
                      a pair of the Begriffe table (begriffe.TABLE)

  archive/011_patches/Kategorien_sortiert/Bass/BassDistorted/x.pch
      tree = "CategoriesArchive", category = "Bass",
      subcategory = "BassDistorted"   (as if the folder had kept its name)

and the path is read from there on as if the collection's own name stood
above the pair. The name is asked first, so every path a name answers for
is read as before; among the pairs the first on the way down wins, as
among the names. Both folders of a pair have to be folders - the filename
is never one - and the pair is judged file by file, from the path alone:
a file of a renamed collection that lies outside every pair (directly in
the collection folder, or in one of Tony's two folders without an
Oberkategorie) is not found, where the name would have given it its tree.
It gets no category either way. A collection renamed *inside* - `BASS
3.03` under another name - is not recognised (207.4, Hinweis zu Frage 9).
"""

from __future__ import annotations

import functools

CATEGORIES_ARCHIVE = "CategoriesArchive"
SMITH_TONY_ROOT = "CategoriesArchive_Smith_Tony"
SMITH_TONY_SORTED_DIR = "SORTED CLAVIA 3.03"

_COLLECTION_FOLDERS = (CATEGORIES_ARCHIVE, SMITH_TONY_ROOT)


@functools.cache
def _inner_folders() -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """What the two collections are known by without their names: Tony
    Smyth's folders, CategoriesArchive's categories, and its
    "<category>/<subcategory>" pairs as the Begriffe table writes them.

    Imported here and not at the top: categorize/begriffe.py imports this
    module for CATEGORIES_ARCHIVE."""
    from g1patchhamster.categorize.begriffe import TABLE
    from g1patchhamster.categorize.taxonomy import (
        CATEGORIES_ARCHIVE_TO_OBERKATEGORIE,
        SMITH_TONY_TO_OBERKATEGORIE,
    )
    return (
        frozenset(SMITH_TONY_TO_OBERKATEGORIE),
        frozenset(CATEGORIES_ARCHIVE_TO_OBERKATEGORIE),
        frozenset(folder for tree, folder, _level in TABLE if tree == CATEGORIES_ARCHIVE),
    )


def collection_by_structure(rel_parts: tuple[str, ...]) -> tuple[int, str] | None:
    """Where a collection's inner folders begin in a path that names no
    collection, and which collection it is - or None.

    Same input as `tree_and_category`. Returns the index of the first
    inner folder and the collection's own folder name; the folder above
    that index is the renamed collection (index 0: the read folder
    itself). None for a path with a folder named like a collection - the
    name answers for it - and for one without a pair (module docstring).
    The filename is never part of a pair: the second folder of the last
    pair looked at is the last folder."""
    if any(part in _COLLECTION_FOLDERS for part in rel_parts[:-1]):
        return None
    tony, categories, pairs = _inner_folders()
    for index in range(len(rel_parts) - 2):
        first, second = rel_parts[index], rel_parts[index + 1]
        if first == SMITH_TONY_SORTED_DIR and second in tony:
            return index, SMITH_TONY_ROOT
        if first in categories and f"{first}/{second}" in pairs:
            return index, CATEGORIES_ARCHIVE
    return None


def _from_collection(rel_parts: tuple[str, ...]) -> tuple[str, ...]:
    """rel_parts from the first folder named like a collection on, or -
    where none is - from the first pair of a collection's inner folders
    on, with the collection's own name put in front; or ().

    The filename (the last element) is never searched: a file is not a
    collection, whatever it is called."""
    for index, part in enumerate(rel_parts[:-1]):
        if part in _COLLECTION_FOLDERS:
            return rel_parts[index:]
    found = collection_by_structure(rel_parts)
    if found is not None:
        index, collection = found
        return (collection, *rel_parts[index:])
    return ()


def collection_folder(rel_parts: tuple[str, ...]) -> tuple[str, tuple[str, ...]] | None:
    """Which collection a path belongs to, and which folder is that
    collection - or None (Aufgabe 429, for the "Ordner" dialog).

    Same input as `tree_and_category`, and the two rules of
    `_from_collection` in its order: the first folder named like a
    collection, else the first pair of inner folders. Returns the
    collection's own folder name and the folders from the read folder down
    to the collection folder, as they are called on disk - () when the read
    folder itself is the collection, which only the structure can say.
    Beside `_from_collection`, not instead of it: what a path is read as
    stays where it was, and a test holds the two to the same answer."""
    for index, part in enumerate(rel_parts[:-1]):
        if part in _COLLECTION_FOLDERS:
            return part, rel_parts[:index + 1]
    found = collection_by_structure(rel_parts)
    if found is not None:
        index, collection = found
        return collection, rel_parts[:index]
    return None


def tree_and_category(rel_parts: tuple[str, ...]) -> tuple[str | None, str | None, str | None]:
    """rel_parts: path components of a .pch file relative to its read
    folder, e.g. ("CategoriesArchive", "Bass", "BassDistorted", "Foo.pch")
    or, one level down, ("011_patches", "CategoriesArchive", ...) - the
    last element is always the filename itself, never a folder. Returns
    (tree, category, subcategory), counted from the collection folder (see
    the module docstring)."""
    rel_parts = _from_collection(rel_parts)
    if not rel_parts:
        return None, None, None

    if rel_parts[0] == CATEGORIES_ARCHIVE:
        # len > 2 means at least tree/category/filename, so rel_parts[1] is
        # a real folder and not the filename.
        category = rel_parts[1] if len(rel_parts) > 2 else None
        subcategory = rel_parts[2] if len(rel_parts) > 3 else None
        return CATEGORIES_ARCHIVE, category, subcategory

    if rel_parts[0] == SMITH_TONY_ROOT:
        if len(rel_parts) > 3 and rel_parts[1] == SMITH_TONY_SORTED_DIR:
            return "Smith_Tony", rel_parts[2], None
        return "Smith_Tony", None, None

    return None, None, None


def third_level(rel_parts: tuple[str, ...]) -> str | None:
    """The folder below the subcategory in CategoriesArchive, or None.

    Same input as `tree_and_category`, and the same collection folder: the
    first one on the way down, so a third level is only ever one of the
    tree `tree_and_category` names. Kept apart from it on purpose: that
    function's three values are what the category rows are made from, and
    the third level must not change them. None for every other tree, for a
    file directly in its subcategory, and for anything shallower. A file
    one level deeper still gets level 3 - the levels below it are not
    kept, as the levels below the subcategory were not kept before."""
    rel_parts = _from_collection(rel_parts)
    # len > 4 means at least tree/category/subcategory/third/filename.
    if len(rel_parts) > 4 and rel_parts[0] == CATEGORIES_ARCHIVE:
        return rel_parts[3]
    return None


def unterkategorie_for(tree: str | None, category: str | None, subcategory: str | None) -> str | None:
    """The most specific approved level, per tree (see module docstring).
    Returning the Oberkategorie name again would be a tautology, which is
    exactly the bug this module was fixed for."""
    if tree == CATEGORIES_ARCHIVE:
        return subcategory
    if tree == "Smith_Tony":
        return category
    return None
