"""How wide the filter panel, the detail panel and the two draggable list
columns are - the default, and what a remembered value may be.

Auftrag Abschnitt 198.3 N11 and N12, built in Aufgabe 371 (Etappe G of
Bericht 369):

* **N11 - the default is A3** at 1920 x 1040: panel 640 | list with tick
  38, Name 310, Autor 191, Kategorien 322, Format 84 | detail 320. Only
  Name and Autor are numbers here: the tick column is fixed, Format sizes
  to its contents, and Kategorien is the stretched column, so its 322 px
  is what is left over (Bericht 362, D.5).
* **N12 - dragged widths are remembered**, in the session and across a
  restart, and "Zurücksetzen auf Vorgabe" brings the default back.
* **Auftrag Abschnitt 202.2 (13) - the window must fit 1366 x 768.** A3
  cannot hold there: a 640 px panel and a 320 px detail leave the list
  402 px, less than Name and Autor alone (501 px). So the default is a
  rule of the window width, not one fixed layout - see `default_widths`.
  *The rule is a proposal of Aufgabe 371, not a decision.*

Qt-free on purpose, like `ui/data.py`: the rule and the bounds are plain
arithmetic and are tested without a window.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Widths:
    """The four widths a user can drag, in pixels."""

    panel: int
    detail: int
    name: int
    author: int


def changed(widths: Widths, **parts: int) -> Widths:
    """The same widths with some parts changed. (Not `dataclasses.replace`:
    the write guard's test reads every `replace` call as a file operation.)"""
    return Widths(**{**asdict(widths), **parts})


#: A3, Auftrag Abschnitt 198.3 N11.
DEFAULT_WIDE = Widths(panel=640, detail=320, name=310, author=191)
#: The layout up to Aufgabe 371 (`setSizes([300, 560, 320])` with the
#: panel's 320 px minimum, `setColumnWidth` 190 and 130). At 1366 x 768 it
#: leaves the categories column 269 px (Bericht 361, Teil C.2), close to
#: the 322 px A3 gives it at 1920 - which is why it is the other end of
#: the rule rather than something new.
DEFAULT_NARROW = Widths(panel=320, detail=320, name=190, author=130)
#: The window widths the two layouts belong to.
WIDE_AT = 1920
NARROW_AT = 1366

#: How far each part gives way when the window is too narrow for the
#: widths the user wants (Nachtrag zu Aufgabe 371, Entscheid des
#: Auftraggebers 2026-10-03: dragged widths are *wished* widths).
#:
#: * **Panel 320** - the minimum `_build_filter_panel` sets on it, and
#:   what both ends of the default rule use below 1366 px; the panel may
#:   scroll (Auftrag Abschnitt 202.2 (13)).
#: * **Detail 320** - what both ends of the default rule give it. Its
#:   contents need 262 to 280 px with a selected patch (measured, Bericht
#:   371, Teil H); below that they are cut, because the detail scrolls
#:   only vertically. Set on the widget as its minimum, so it is also the
#:   least a drag can make of it.
#: * **Name 150, Autor 100** - only reached under pressure. Name keeps
#:   56 px of text beside its 94 px of strip, button and margins; Autor
#:   keeps about 90 px. Both together with `CATEGORIES_FLOOR` and the
#:   fixed columns stay below the list's own 500 px minimum, so at the
#:   smallest window every column still fits.
FLOOR = Widths(panel=320, detail=320, name=150, author=100)
#: The least the stretched categories column keeps before anything else
#: gives way: the heading needs 75 px (`_build_table`, Aufgabe 27), and
#: the default at 1180 px already gives it 83 - which this must not
#: disturb, or the default window would start trimming Name.
CATEGORIES_FLOOR = 80
#: The softer limit for the categories column when the user has dragged
#: widths (Aufgabe 371, Teil I.3, Entscheid des Auftraggebers 2026-10-03,
#: "Alternative C"): it keeps 200 px while panel, detail, Name and Autor
#: give way, and only then goes on down to `CATEGORIES_FLOOR`. Measured in
#: Teil H: at 80 px most rows showed nothing but "+N".
#:
#: **Not used for the default** (nothing dragged): there it would trim
#: Name at the 1180 px the window opens at from 190 to 150 px, against the
#: column budget `_build_table` documents (Suchtext `Name pays for it`) and
#: `test_the_name_column_still_shows_a_typical_patch_name_whole`. The
#: default keeps the hard floor alone (Bericht 371, Teil I, Widerspruch).
CATEGORIES_SOFT = 200

#: The smallest value a remembered width may have. The panel's and the
#: detail's are their floors (`FLOOR`) - a drag cannot go below them; the
#: two columns' is the header's minimum section size.
MINIMUM = Widths(panel=320, detail=320, name=38, author=38)
#: The largest. Anything above is taken for a broken or foreign value -
#: no screen this program is laid out for (Auftrag Abschnitt 197.2:
#: 1920 x 1040) has room for a 2000 px panel next to a list.
MAXIMUM_PX = 2000


def default_widths(window_width: int) -> Widths:
    """The default for a window this wide.

    **The narrow layout up to 1366 px, A3 from 1920 px, and in between
    each width moved the same share of the way from one to the other.**
    Linear rather than a step, so that a window between the two - a
    1600 or 1680 px screen - gets neither a 640 px panel that squeezes the
    list down to its 500 px minimum nor a 320 px panel next to a wide
    list: at 1680 px the panel is 501 px and the categories column keeps
    roughly the 300 px it has at both ends (Bericht 371, Teil B.3).

    Below 1366 nothing gets smaller than the narrow layout: that is what
    the window was built to before, and it keeps fitting where it did.
    """
    share = (window_width - NARROW_AT) / (WIDE_AT - NARROW_AT)
    share = min(1.0, max(0.0, share))

    def between(narrow: int, wide: int) -> int:
        return round(narrow + share * (wide - narrow))

    return Widths(
        panel=between(DEFAULT_NARROW.panel, DEFAULT_WIDE.panel),
        detail=between(DEFAULT_NARROW.detail, DEFAULT_WIDE.detail),
        name=between(DEFAULT_NARROW.name, DEFAULT_WIDE.name),
        author=between(DEFAULT_NARROW.author, DEFAULT_WIDE.author),
    )


def fit(space: int, wish: Widths, list_fixed: int, list_floor: int,
        pinned: frozenset[str] = frozenset(),
        categories_soft: int = CATEGORIES_FLOOR,
        panel_floor: int = FLOOR.panel) -> Widths:
    """The widths to show in a splitter `space` px wide, given the wished
    ones (Nachtrag zu Aufgabe 371).

    `list_fixed` is what the list spends besides Name, Autor and
    Kategorien (tick and Format columns, frame, vertical scrollbar);
    `list_floor` the least the list itself may be. The list then always
    holds every column without scrolling sideways: Name + Autor +
    `CATEGORIES_FLOOR` + `list_fixed` fit into what is left.

    **The order in which things give way** (Entscheid des Auftraggebers
    2026-10-03, Alternative C, Bericht 371, Teil I.3): first the
    categories column, down to `categories_soft` - it is the stretched one
    and has always taken what is left; then the panel, down to 320 - it
    may scroll; then the detail, down to 320; then Name and Autor
    together, each in proportion to what it has above its floor; only then
    the categories column on down to `CATEGORIES_FLOOR`. Nothing goes below
    its floor. With `categories_soft` left at the floor (the default
    layout) the first and the last step are one: Teil H's order.

    `pinned` names parts the user is dragging right now: they give way
    last, after everything else, so a drag is not undone under the
    pointer.

    `panel_floor` is the least the panel may be where it needs more than
    `FLOOR.panel`: the width its column browser needs for both columns
    side by side (Aufgabe 500, Punkt 1; `MainWindow._panel_floor`).

    Never changes `wish`: what is shown is worked out afresh from the
    wish at every width, so a wider window gives the wished widths back.
    """
    floor = changed(FLOOR, panel=max(FLOOR.panel, panel_floor))
    w = Widths(
        panel=max(wish.panel, floor.panel),
        detail=max(wish.detail, FLOOR.detail),
        name=wish.name,
        author=wish.author,
    )

    soft = max(categories_soft, CATEGORIES_FLOOR)

    def overrun(v: Widths, categories: int) -> int:
        columns = v.panel + v.detail + list_fixed + v.name + v.author + categories
        return max(columns, v.panel + v.detail + list_floor) - space

    def columns_overrun(v: Widths, categories: int) -> int:
        return v.panel + v.detail + list_fixed + v.name + v.author + categories - space

    free = [part for part in ("panel", "detail") if part not in pinned]
    columns = tuple(part for part in ("name", "author") if part not in pinned)
    # (parts, what the categories column keeps while they give way)
    stages: list[tuple[tuple[str, ...], int]] = [((part,), soft) for part in free]
    if columns:
        stages.append((columns, soft))
    # Below `soft` the categories column itself gives way, down to the
    # floor - before anything the user is dragging right now.
    stages += [((part,), CATEGORIES_FLOOR)
               for part in ("name", "author", "panel", "detail") if part in pinned]

    for stage, categories in stages:
        over = (columns_overrun(w, categories) if stage[0] in ("name", "author")
                else overrun(w, categories))
        if over <= 0:
            continue
        room = {part: max(0, getattr(w, part) - getattr(floor, part)) for part in stage}
        total = sum(room.values())
        if not total:
            continue
        take = min(over, total)
        cuts, given = {}, 0
        for i, part in enumerate(stage):
            if i == len(stage) - 1:
                cuts[part] = min(room[part], take - given)
            else:
                cuts[part] = take * room[part] // total
                given += cuts[part]
        w = changed(w, **{part: getattr(w, part) - cut for part, cut in cuts.items()})
    return w


def parse_stored(values) -> Widths | None:
    """Four stored values as `Widths`, or None if any one is unusable.

    `values` comes from the settings file in the order of the fields
    (panel, detail, name, author). **All or nothing:** one missing, one
    that is not a whole number, one outside `MINIMUM`..`MAXIMUM_PX`, and
    the whole set is dropped and the default applies. Keeping three good
    values beside a default for the fourth would produce a layout nobody
    ever dragged.
    """
    values = list(values)
    if len(values) != 4:
        return None
    parsed: list[int] = []
    for value, low in zip(values, (MINIMUM.panel, MINIMUM.detail,
                                   MINIMUM.name, MINIMUM.author)):
        if value is None or isinstance(value, bool):
            return None
        try:
            number = int(str(value).strip())
        except ValueError:
            return None
        if not low <= number <= MAXIMUM_PX:
            return None
        parsed.append(number)
    return Widths(*parsed)
