"""One place that answers: may this program write here?

Auftrag Abschnitt 4 makes the archive untouchable, and until now that rule
lived as separate checks inside the functions that happened to write. Two
of them disagreed about what the rule even was - `check_own_folder` in
index/roots.py compared against the archive root, while `copy_plan` in
ui/export.py compared against the paths of the selected rows. The second
reading looks more precise and is in fact weaker: a target folder *beside*
the sources is not an ancestor of them, so exporting into `015_workshops`
while the sources sat in `011_patches` wrote into the archive and nothing
objected. Measured on a rebuilt archive tree on 2026-08-11, not supposed;
the archive has 1398 folders, and any of them could stand in for that one.

So the rule is written down once, here, and every write in this package
goes through `guard_write` first. `tests/test_protection.py` walks the
syntax tree of the whole package and fails on any write that does not -
which is the closest a Python program can come to "unavoidable". It cannot
be made impossible to call `shutil.copy2` directly; it can be made
impossible to do so *unnoticed*.

Qt-free, like index/roots.py and ui/data.py, so the CLI entry points can
use it without pulling PySide6 in.

**This check is deliberately asymmetric, unlike `roots.overlaps`.** That
one is symmetric because indexing a folder that *contains* the archive is
as bad as indexing the archive itself. Writing is different: the archive
lives under the home directory, so refusing to write anywhere above it
would refuse the documents folder, which is where exports are supposed to
go. Only the root itself and everything under it is protected.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

#: Protected whatever anyone configures. Auftrag Abschnitt 4 makes the
#: archive untouchable, and that is a property of this project rather than
#: a preference: a folder list that dropped its archive entry must not be
#: able to switch it off. Everything else the user marks is added to this,
#: never substituted for it.
#:
#: **Empty until `set_always_protected` runs** (Aufgabe 320). It used to
#: be the one fixed absolute path in `index/roots.py`; the archive is
#: a setting now (`archivort.py`), and a setting cannot be read at import
#: time without deciding where it lives before anyone asked.
ALWAYS_PROTECTED: tuple[Path, ...] = ()

#: Every folder this program must never write into, itself or below.
#:
#: Rebound by `set_protected_roots` once the folder list is known.
PROTECTED_ROOTS: tuple[Path, ...] = ()

#: Whether anyone has told this module what to protect yet.
#:
#: **Until they have, every write is refused** - see `protected_root_for`.
#: The old default protected the archive alone, which worked because the
#: archive was a constant compiled into the program. It no longer is, so
#: "nobody installed the floor" can no longer mean "the archive is safe";
#: it means we do not know what to protect. Refusing everything keeps the
#: failure mode of forgetting at "too careful", which is the one to have -
#: the same sentence this comment has carried since the module was
#: written, now that it needs a different mechanism to stay true.
#:
#: Measured in Aufgabe 320: of the twelve entry points in pyproject.toml,
#: eleven never called `set_protected_roots` at all, and nine of those
#: write through `guard_write`. They relied entirely on this default.
_FLOOR_INSTALLED = False


def set_always_protected(paths: Iterable[Path]) -> tuple[Path, ...]:
    """Tell the guard where the archive is, and that somebody asked.

    Called from `archivort.install_protection`, which is the only place
    that knows how to find the setting - and the only caller there should
    be. Installing an empty floor is a valid answer and still counts as
    installed: a machine without an archive protects whatever its folder
    list marks, and nothing else.
    """
    global ALWAYS_PROTECTED, PROTECTED_ROOTS, _FLOOR_INSTALLED
    ALWAYS_PROTECTED = tuple(Path(p) for p in paths)
    PROTECTED_ROOTS = ALWAYS_PROTECTED
    _FLOOR_INSTALLED = True
    return ALWAYS_PROTECTED


def clear_floor() -> None:
    """Take the floor back out, so every write is refused again.

    For the one case that needs it: a location file that exists and
    cannot be understood. A program that had installed a floor earlier -
    the test suite does it for every test - must not keep writing on the
    strength of it once we have found out we do not know where the
    archive is. "Broken" has to be at least as careful as "never asked".
    """
    global ALWAYS_PROTECTED, PROTECTED_ROOTS, _FLOOR_INSTALLED
    ALWAYS_PROTECTED = ()
    PROTECTED_ROOTS = ()
    _FLOOR_INSTALLED = False


def floor_installed() -> bool:
    """Whether the floor has been installed. Reads the flag rather than
    exporting it, so a caller cannot bind the value and hold a stale
    one."""
    return _FLOOR_INSTALLED


def set_protected_roots(paths: Iterable[Path]) -> tuple[Path, ...]:
    """Tell the guard which folders the user marked read-only.

    Called once at startup, from the one place that owns it - `cli/gui.py`,
    after the settings are read. Not from `Settings` itself: that is built
    with a throwaway store all over the test suite, and a constructor with
    a global side effect would let one test's temporary folder decide what
    the next test may write to.

    Returns the resulting list, so a caller can log or check it rather than
    read a module global back.

    **It adds to the floor, it does not replace it** - `ALWAYS_PROTECTED +
    extra`, as the line below says. A version that replaced it was written
    by accident while measuring Aufgabe 320 and took a dialog test with
    it; `test_the_list_adds_to_the_floor_it_does_not_replace_it` now holds
    the difference.
    """
    global PROTECTED_ROOTS
    extra = tuple(Path(p) for p in paths)
    PROTECTED_ROOTS = ALWAYS_PROTECTED + tuple(
        p for p in extra if p not in ALWAYS_PROTECTED
    )
    return PROTECTED_ROOTS


class WriteIntoProtectedFolder(Exception):
    """A write was refused because its target lies in a protected folder.

    Carries both paths rather than a finished sentence: this module is
    Qt-free and stays out of the German texts (Auftrag Abschnitt 4).
    """

    def __init__(self, target: Path, root: Path):
        super().__init__(f"{target} lies inside the protected folder {root}")
        self.target = target
        self.root = root


def protected_root_for(target: Path | str) -> Path | None:
    """Which protected root `target` falls into, or None if it falls into
    none.

    Paths are resolved first, so neither a symlink nor a `..` walks around
    the check - the same reasoning as `roots.overlaps`, and the reason both
    resolve rather than compare strings.

    **Before the floor is installed, everything is protected** - the root
    of the filesystem is returned for any target at all. See
    `_FLOOR_INSTALLED`: a program that has not said what to protect does
    not get to write, rather than getting to write everywhere.
    """
    if not _FLOOR_INSTALLED:
        return Path(Path(target).anchor or "/")
    resolved = Path(target).resolve()
    for root in PROTECTED_ROOTS:
        root = Path(root).resolve()
        if resolved == root or root in resolved.parents:
            return root
    return None


def guard_write(target: Path | str) -> Path:
    """Raise unless `target` may be written to; return it resolved.

    Call this immediately before every write, and use the value it returns
    rather than the path passed in - then a caller cannot guard one path
    and write to another. Folders and files alike: creating a directory
    inside the archive is as much a change to it as copying a file there.
    """
    resolved = Path(target).resolve()
    root = protected_root_for(resolved)
    if root is not None:
        raise WriteIntoProtectedFolder(resolved, root)
    return resolved
