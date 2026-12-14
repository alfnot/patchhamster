"""The switch of the frozen program: the window, or one of two tools
(Aufgabe 653; the start K2argF of Auftrag 173.1).

Frozen - built into one program by a tool such as pyinstaller, which sets
`sys.frozen` - there is no interpreter to hand `-m <module>` to:
`sys.executable` is PatchHamster itself, and `-m` would arrive as an
ordinary argument of the window (Auftrag 173.4, measured on a probe). So
the two tools the program starts or names - the pre-listen server and
`unstick` - are reached through the program:

    <program> --g1patchhamster-tool vorhoer_diener --port ...

Not frozen, nothing here does anything: the tools run as `python -m
g1patchhamster.cli.<module>`, as they always did, and the window's
argparse refuses the mark like any option it does not know.

**Called first, before anything of Qt, the index, livedata or the settings
is imported** (`cli/gui.py`, at its top): that is why this module imports
nothing but `sys`, and imports a tool only once it is chosen.

**A fixed list of two** (decision of the Auftraggeber, 2026-11-08):
`vorhoer_diener` and `unstick`. Any other name ends the program with one
line on stderr and exit code 1 - no window, no index.
"""

import sys

#: The argument mark. None of the window's options (`--db-path`, `-h`,
#: `--help`) begins with it or is begun by it, so argparse's abbreviations
#: cannot take it; and the window takes no file names at all.
TOOL_MARK = "--g1patchhamster-tool"

#: The tools behind the mark, and no others.
TOOLS = ("vorhoer_diener", "unstick")


def frozen() -> bool:
    """Whether this program runs frozen (`sys.frozen`, set by the tool
    that froze it)."""
    return bool(getattr(sys, "frozen", False))


def run_tool_if_asked() -> None:
    """Run the tool the command line names instead of the window, and end.

    Returns at once, having imported nothing, unless the program is frozen
    and its first argument is `TOOL_MARK`. Otherwise it does not return:
    the tool's `main()` runs with `sys.argv` as `python -m` gives it -
    the mark and the name taken out, everything after them as it came -
    and its exit code ends the process.
    """
    if not frozen() or sys.argv[1:2] != [TOOL_MARK]:
        return
    name = sys.argv[2] if len(sys.argv) > 2 else ""
    # Imported by name, not through importlib: a freezing tool takes along
    # only the imports it can see (Auftrag 173.7).
    if name == "vorhoer_diener":
        from g1patchhamster.cli import vorhoer_diener as tool
    elif name == "unstick":
        from g1patchhamster.cli import unstick as tool
    else:
        sys.exit(f"g1patchhamster: no tool {name!r}; {TOOL_MARK} takes "
                 f"{' or '.join(TOOLS)}")
    del sys.argv[1:3]
    sys.exit(tool.main())
