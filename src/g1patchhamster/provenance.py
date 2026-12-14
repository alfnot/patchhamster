"""How sure an assignment is, and where it came from.

Auftrag Abschnitt 11.1 makes both mandatory: a tree-membership label and a
filename guess must never look equally reliable. These are the values that
carry that, and they are stored in the index alongside every assignment.

**English identifiers, per Auftrag Abschnitt 4.** They used to be German -
`hoch`, `Heuristik Dateiname`, `vorsortiert (Smith_Tony)` - written
straight into the database and shown verbatim in the detail panel. That
worked while the interface was German only. It became a problem the moment
the interface had to speak English too: the display would have needed a
lookup table keyed on German words, which cements exactly the mistake
instead of correcting it.

At the package root rather than under `index/`, `categorize/` or `ui/`:
all three use these, `categorize` writes them, `index` constrains them and
`ui` displays them, and none of the three owns the vocabulary.

Qt-free, like everything the CLI tools touch.
"""

from __future__ import annotations

# --- confidence -------------------------------------------------------

CONFIDENCE_HIGH = "high"
CONFIDENCE_MEDIUM = "medium"
CONFIDENCE_LOW = "low"

#: Strongest first. The filter panel shows them in this order, and the
#: pipeline compares by position when two sources disagree.
CONFIDENCE_ORDER = (CONFIDENCE_HIGH, CONFIDENCE_MEDIUM, CONFIDENCE_LOW)

# --- provenance -------------------------------------------------------

#: The file sits in one of the two human-sorted trees. Two constants
#: rather than one built from the tree name, so the display tables can be
#: complete and a test can check that they are.
PRESORTED_CATEGORIES_ARCHIVE = "presorted_categories_archive"
#: **His name is Tony Smyth.** The archive folder is called
#: `CategoriesArchive_Smith_Tony`, and this project read that folder name
#: as a person's name for months - it reached the database, both language
#: tables and the detail panel. His own document in that folder
#: (`NordModularFolders.htm`) and the archive's index page both say Tony
#: Smyth. The folder name stays as it is, because it is a fact about an
#: untouchable archive; the person's name is corrected wherever this
#: program states it.
PRESORTED_TONY_SMYTH = "presorted_tony_smyth"

#: A content-identical twin in a sorted tree carried the category over.
HASH_BOTH_TREES = "hash_both_trees"
HASH_ONE_TREE = "hash_one_tree"
#: The same for tags, where the two trees are not told apart.
HASH_TRANSFER = "hash_transfer"

#: A hash match against the reference table in the package
#: (categorize/reference.py) rather than against a file the user has -
#: step 2b. The package carries the table in Form S2 since Aufgabe 400
#: (Auftrag 208.3). Distinguished from the two above on purpose: the
#: evidence is the same strength - the same two people sorted the same
#: patch - but it is not something the user can go and look at, and a
#: panel that said "Hash-Treffer" would invite them to go looking for a
#: twin they do not own.
HASH_REFERENCE = "hash_reference"
#: The same for tags: a folder tag the reference table carried to a file
#: step 2b classified (Auftrag 204.5 F7; 208.3, Frage 4 - "mit eigener
#: Herkunft"). Not HASH_TRANSFER, for the reason above: no twin of the
#: user's carried it.
REFERENCE_TAG = "reference_tag"

HEURISTIC_FILENAME = "heuristic_filename"
HEURISTIC_MODULES = "heuristic_modules"

#: A tag read off the folder name of a sorted tree.
FOLDER_NAME = "folder_name"

#: Set by a person who listened to the patch (Auftrag Abschnitt 2).
MANUAL = "manual"

ALL_PROVENANCES = (
    PRESORTED_CATEGORIES_ARCHIVE,
    PRESORTED_TONY_SMYTH,
    HASH_BOTH_TREES,
    HASH_ONE_TREE,
    HASH_TRANSFER,
    HASH_REFERENCE,
    REFERENCE_TAG,
    HEURISTIC_FILENAME,
    HEURISTIC_MODULES,
    FOLDER_NAME,
    MANUAL,
)

#: Tree folder name -> the provenance of a file found inside it.
_PRESORTED_BY_TREE = {
    "CategoriesArchive": PRESORTED_CATEGORIES_ARCHIVE,
    # The key is the archive's folder-derived tree name, the value
    # names the person. They differ, and that is the whole point.
    "Smith_Tony": PRESORTED_TONY_SMYTH,
}


def presorted(tree: str) -> str:
    """Provenance for a file that sits in `tree` itself.

    An unknown tree would previously have produced a plausible-looking
    string of its own; now it raises, because a value that is not in
    ALL_PROVENANCES has no display text and would reach the panel as a
    bare identifier.
    """
    try:
        return _PRESORTED_BY_TREE[tree]
    except KeyError:
        raise ValueError(f"unknown presorted tree: {tree}") from None


# --- migrating the German values that came before ---------------------

#: Old value -> new. Kept because indexes built before 2026-08-11 hold the
#: German strings, and rebuilding a 78 MB index to rename a column value
#: is not a reasonable thing to ask of anyone.
LEGACY_CONFIDENCE = {
    "hoch": CONFIDENCE_HIGH,
    "mittel": CONFIDENCE_MEDIUM,
    "niedrig": CONFIDENCE_LOW,
}

LEGACY_PROVENANCE = {
    "vorsortiert (CategoriesArchive)": PRESORTED_CATEGORIES_ARCHIVE,
    "vorsortiert (Smith_Tony)": PRESORTED_TONY_SMYTH,
    "Hash-Treffer, beide Bäume": HASH_BOTH_TREES,
    "Hash-Treffer, ein Baum": HASH_ONE_TREE,
    "Hash-Treffer": HASH_TRANSFER,
    "Heuristik Dateiname": HEURISTIC_FILENAME,
    "Heuristik Modul-Signatur": HEURISTIC_MODULES,
    "Ordnername (vorsortiert)": FOLDER_NAME,
    "manuell": MANUAL,
}
