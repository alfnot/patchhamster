"""Structural similarity between patches: what is in them, and what is wired
to what.

The question this answers is not "what category is this patch" - that is the
classification pipeline's job, and parameter values were measured and found
useless for it. It is "the Auftraggeber listened to this one and liked it,
what else looks built the same way", as a pre-selection for listening
(Auftrag Abschnitt 16's tag axis, approached from the other side).

Two feature groups, both derived from data Arbeitspaket 3 already produces:

* **Module composition** - how many of each module class, normalized. This
  alone reaches 2.3x the base rate at finding patches from the same curated
  sound folder.
* **Cable classes** - for every cable, the two module classes it joins and
  **which socket of the target it arrives at** ("envelope into the filter's
  second input"). Adding the cables at all took the measure from 2.3x to
  2.5x when this was first built; naming the socket took it further, see
  below. The graph earns its place for character, barely for category.

**The socket, added 2026-08-15 (Auftrag 20).** Until then a cable was
reduced to the unordered pair of module classes, because that was all the
extraction kept. Once the full cable record was stored, the obvious
question was whether the discarded fields carry anything, and it was
measured rather than argued about: five variants, against the real index,
paired per query so the same queries decide every variant.

Naming the target socket won, on its own. Direction, signal type and the
poly/common split each did less, and combining everything did *worse*
than the socket alone - more dimensions, thinner evidence in each.

=====================  ==========  ==========  ==========
axis                     produktiv    + socket   n queries
=====================  ==========  ==========  ==========
shares a tag                 2.75x       3.05x        1500
same sound folder            2.77x       2.98x        1500
same Oberkategorie           1.68x       1.75x        1498
=====================  ==========  ==========  ==========

All three improve, each by more than three standard errors of the paired
difference (4.4 on the tag axis, the one Auftrag 16.3 set the 2.0
threshold for). It is a real gain and a modest one: 1 in 8 useful
suggestions becomes about 1.4 in 10. The price is dimensionality - a
vector goes from 14.3 to 23.6 entries, the index column from ~27 MB to
~48 MB - which is why the losing variants stayed out.

**Why the endpoints are resolved here and not in the extraction.** A
cable names its modules by the patch's own indices, which repeat across
the two areas, so they have to be looked up per area. `PatchModules`
already publishes that lookup's result as `edges` - but undirected and
without the socket, which is the part that turned out to matter. Rather
than widen a data model that other things depend on, this file does the
same lookup for itself, keyed on (area, module index). The two agree
except in the 13 archive files that repeat a whole area pair.

Both groups are L1-normalized before being concatenated, so a 90-module
patch is comparable with an 8-module one: the vector says *in what
proportion*, not *how much*. The result is then L2-normalized so that
`cosine` is a plain dot product.

Deliberately sparse dicts rather than dense lists: a patch touches about 6
of the 8 module classes and 12 of the 36 class pairs, so a dot product costs
~18 multiplications. Measured over the full archive: 81 ms to score all
50681 patches against one query, in pure Python. No numpy, no new
dependency.

Keys are strings so a vector can be stored as JSON without a codec.
"""

from __future__ import annotations

import math

from g1patchhamster.modules.classes import class_of
from g1patchhamster.modules.extract import PatchModules

MODULE_PREFIX = "m:"
EDGE_PREFIX = "e:"

#: Which shape the keys have. Bump it whenever they change.
#:
#: A stored vector is only as current as the code that built it, and two
#: vectors built by different code do not compare - they simply share no
#: keys, so `cosine` returns 0 and the patch quietly stops being similar
#: to anything. Nothing else in the index would notice: the rescan asks
#: whether the *files* changed, and the files did not.
#:
#: Version 2 is Auftrag 20 - "envelope>filter#1" instead of
#: "envelope|filter". Version 1 was never stamped, so an index built
#: before this constant existed reports "" and counts as out of date,
#: which is exactly right for it.
#:
#: Version 3 is Aufgabe 591 - the modules of the G1-Mods layer get their
#: class instead of "unknown" in a v3.0 patch (`classes.class_of`), and
#: the Merkmal `g1mods` and their names in `module_names` come with them,
#: which only a new read fills in. Every other patch keeps its vector key
#: for key (Bericht 591). `tests/test_g1mods_formatgrenze.py` holds the
#: layer's sha256 and this number together.
VECTOR_FORMAT = "3"


def structure_vector(patch: PatchModules) -> dict[str, float]:
    """L2-normalized sparse feature vector, or {} for a patch with no modules.

    An empty vector has cosine 0 with everything, which is the honest answer
    for the six files in the archive that do not parse: no similarity claim
    at all, rather than a misleading one.
    """
    if not patch.modules:
        return {}

    classes = [class_of(m.type_id, patch.format_family) for m in patch.modules]

    module_counts: dict[str, int] = {}
    for name in classes:
        module_counts[name] = module_counts.get(name, 0) + 1

    # Patch module index -> position, per area. `setdefault` because the
    # 13 files that repeat an area pair reuse their indices; the first
    # module of a given number wins, which is the same one the ranking
    # saw when this was measured.
    positions: dict[tuple[int, int], int] = {}
    for position, module in enumerate(patch.modules):
        positions.setdefault((module.area, module.index), position)

    edge_counts: dict[str, int] = {}
    for cable in patch.cables:
        source = positions.get((cable.area, cable.source_module))
        target = positions.get((cable.area, cable.target_module))
        if source is None or target is None:
            continue
        # Directed, and named by the socket the signal arrives at: an
        # envelope into a filter's cutoff is a different patch from the
        # same envelope into its level, and until this was kept the two
        # were the same feature. See the module docstring for the numbers.
        key = f"{classes[source]}>{classes[target]}#{cable.target_connector}"
        edge_counts[key] = edge_counts.get(key, 0) + 1

    vector: dict[str, float] = {}
    total_modules = sum(module_counts.values())
    for name, count in module_counts.items():
        vector[MODULE_PREFIX + name] = count / total_modules

    total_edges = sum(edge_counts.values())
    if total_edges:
        for key, count in edge_counts.items():
            vector[EDGE_PREFIX + key] = count / total_edges

    length = math.sqrt(sum(value * value for value in vector.values()))
    if not length:
        return {}
    return {key: value / length for key, value in vector.items()}


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    """Both vectors come from structure_vector, so they are already unit
    length and this is just their dot product."""
    if len(a) > len(b):
        a, b = b, a
    return sum(value * b[key] for key, value in a.items() if key in b)


def lift_at_k(
    query: dict[str, float],
    candidates: list[tuple[dict[str, float], bool]],
    k: int = 10,
) -> tuple[float, float] | None:
    """(precision@k, base rate) for one query. None if nothing is relevant.

    Reported as a pair, never as precision alone: base rates differ wildly
    between sound folders, so a raw 12% can be excellent or worthless
    depending on what a random draw would have given. The ratio of the two
    is the only comparable number.

    Deciding relevance, and excluding candidates, is the caller's job -
    which exclusions are made is the part that decides whether a
    measurement is honest (see cli/similarity.py).
    """
    relevant_total = sum(1 for _, relevant in candidates if relevant)
    if not candidates or not relevant_total:
        return None
    scored = sorted(
        ((cosine(query, vector), relevant) for vector, relevant in candidates),
        key=lambda pair: -pair[0],
    )
    top = scored[:k]
    return sum(1 for _, relevant in top if relevant) / len(top), relevant_total / len(candidates)


def rank(query: dict[str, float], candidates, limit: int = 20):
    """The `limit` most similar candidates, most similar first.

    `candidates` is an iterable of (key, vector). Ties keep their input
    order, so a stable candidate order gives a stable ranking.
    """
    scored = [(cosine(query, vector), key) for key, vector in candidates]
    scored.sort(key=lambda pair: -pair[0])
    return [(key, score) for score, key in scored[:limit]]
