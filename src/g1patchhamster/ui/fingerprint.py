"""Module fingerprint per patch: class counts and the strip's geometry.

Auftrag 17.2 asks for a coloured strip in front of every patch name, one
segment per module, coloured by module class - the inner structure of a
patch at a glance, without reading. Qt-free like the rest of this layer;
`ui/delegates.py` only paints what is computed here.

**Where the data comes from.** Nothing new is stored. The strip is built
from the Arbeitspaket 1 parser plus the Arbeitspaket 3 module extractor,
run on demand for the rows that are actually on screen and remembered in
an LRU cache. Measured: 0.62 ms per file, so a screenful of ~30 previously
unseen rows costs ~19 ms once, and nothing afterwards. Storing a histogram
in the index would remove even that, at the price of a schema migration
and a full reindex before the strip appears at all - not worth it unless
scrolling actually feels slow.

**Widths are not purely proportional, on purpose.** Measured over 1200
random patches: Utility is 43.4% of all modules and appears in 99.9% of
patches, while Filter is 4.1% (in 52.7%) and Sequencer/Clock 2.7% (in
16.9%). The rare classes are precisely the informative ones - "this patch
has a sequencer" is worth seeing - and at strict proportion a lone
sequencer module in a 30-module patch would round away to nothing. Every
class that is present therefore gets a floor width, and only the remainder
is shared out proportionally. The strip answers "what is in here" before
"how much of it".
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from g1patchhamster.modules.classes import CLASS_ORDER, class_counts
from g1patchhamster.modules.extract import extract_modules, is_legacy_morph
from g1patchhamster.parser.scan import parse_patch_file

#: Enough for a lot of browsing without holding the whole archive: 8192
#: entries of a handful of small ints each.
_CACHE_SIZE = 8192

STRIP_WIDTH = 56
STRIP_GAP = 2      # surface gap between class bands, so they never merge
MIN_BAND = 3       # a present class must stay visible, however rare


@lru_cache(maxsize=_CACHE_SIZE)
def class_counts_for(path: str) -> tuple[tuple[str, int], ...]:
    """(class, count) pairs in CLASS_ORDER for one .pch file.

    Empty for a file that does not parse - the six such files in the
    archive (Arbeitspaket 1) simply get no strip rather than a wrong one.

    **Without the morph module of a 2.10 patch** (Aufgabe 512, C4;
    Entscheid des Auftraggebers vom 2026-10-21), as the detail panel: it
    goes to the G1 without it, and up to 511 it made a band "unbekannt" in
    two thirds of all 2.10 strips. Any other module the catalog does not
    describe keeps its band. Read from the file here, so nothing in the
    index changes - `structure_vector` still counts it (`m:unknown`).
    """
    result = parse_patch_file(Path(path))
    if not result.ok:
        return ()
    patch = extract_modules(result)
    return tuple(class_counts((m.type_id for m in patch.modules
                               if not is_legacy_morph(patch, m)),
                              patch.format_family).items())


def clear_cache() -> None:
    class_counts_for.cache_clear()


def bands(
    counts: tuple[tuple[str, int], ...],
    width: int = STRIP_WIDTH,
    gap: int = STRIP_GAP,
    min_band: int = MIN_BAND,
) -> list[tuple[str, int, int]]:
    """Lay the classes out as (class, x, width), left to right.

    The order is always CLASS_ORDER, never sorted by size: a band has to
    keep its position from row to row or two strips cannot be compared.
    That fixed position is also what carries identity alongside colour -
    six hues where any two can touch cannot be made colour-blind-safe
    (measured, see ui/theme.py), so colour must not be the only channel.
    """
    present = [(name, n) for name, n in counts if n > 0]
    if not present:
        return []

    available = width - gap * (len(present) - 1)
    # More classes than pixels is possible on a very narrow strip; degrade
    # to equal slivers rather than producing negative widths.
    if available < min_band * len(present):
        share = max(1, available // len(present))
        widths = [share] * len(present)
    else:
        total = sum(n for _, n in present)
        spare = available - min_band * len(present)
        widths = [min_band + spare * n // total for _, n in present]
        # Integer division loses a few pixels; give them to the largest
        # band so the strip always ends flush.
        leftover = available - sum(widths)
        if leftover > 0:
            widest = max(range(len(present)), key=lambda i: present[i][1])
            widths[widest] += leftover

    out: list[tuple[str, int, int]] = []
    x = 0
    for (name, _), w in zip(present, widths):
        out.append((name, x, w))
        x += w + gap
    return out


def describe(counts: tuple[tuple[str, int], ...], labels: dict[str, str]) -> str:
    """Human-readable form of the same data, for the tooltip.

    The strip's required companion, not a nicety: with six hues in a
    thin strip, the exact reading has to be available in words somewhere.
    """
    return " · ".join(
        f"{labels.get(name, name)} {n}"
        for name in CLASS_ORDER
        for cname, n in counts
        if cname == name
    )
