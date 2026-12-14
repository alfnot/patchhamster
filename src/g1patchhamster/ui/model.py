"""Table model over the patch list.

QAbstractTableModel rather than QTableWidget: the widget variant would
allocate one widget item per cell, i.e. ~200000 objects for 50681 rows,
which is exactly the "Reaktionsgeschwindigkeit bei 50681 Einträgen"
problem Auftrag Abschnitt 4 names as a selection criterion. The model
serves rows on demand from a plain Python list; Qt only ever materializes
the visible viewport.
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal

from g1patchhamster.categorize.begriffe import MYPATCHES
from g1patchhamster.ui import fingerprint, texts
from g1patchhamster.ui.data import (
    Filter,
    PatchRow,
    by_raw_hash,
    copy_counts,
    count_groups,
    filter_rows,
    group_key,
    representative_rank,
    split_duplicates,
)

# Custom roles - the chip delegate needs the structured data, not a string.
# UserRole + 1 was CATEGORIES_ROLE, the keys of the Oberkategorien; nothing
# read it once the chips took their words from CHIPS_ROLE (Bericht 490,
# B-3), and it went in Aufgabe 491 (K-4).
UNDETERMINED_ROLE = Qt.ItemDataRole.UserRole + 2
ROW_ROLE = Qt.ItemDataRole.UserRole + 3
TAGS_ROLE = Qt.ItemDataRole.UserRole + 4
FINGERPRINT_ROLE = Qt.ItemDataRole.UserRole + 5
#: How many rows in the archive are byte-identical to this one, counting
#: itself. 1 means unique - the delegate draws nothing.
COPIES_ROLE = Qt.ItemDataRole.UserRole + 6
#: True fuer eine festgehaltene Zeile, False fuer einen Treffer. Die
#: Tabellenansicht braucht das, um Trennlinie und Randbalken zu zeichnen.
HELD_ROLE = Qt.ItemDataRole.UserRole + 7
#: True nur fuer die Hinweiszeile unter dem festgehaltenen Block.
HINT_ROLE = Qt.ItemDataRole.UserRole + 8
#: The words of the category chips, in the order they are drawn
#: (`chip_labels`).
CHIPS_ROLE = Qt.ItemDataRole.UserRole + 9
#: For each chip of CHIPS_ROLE, whether it is an own category - drawn in a
#: style of its own (`chip_kinds`; Aufgabe 491, S-3).
OWN_CHIPS_ROLE = Qt.ItemDataRole.UserRole + 10


def chip_labels(row: PatchRow) -> tuple[str, ...]:
    """The words of the chips of `row` (`chips`)."""
    return tuple(label for label, _own in chips(row))


def chip_kinds(row: PatchRow) -> tuple[bool, ...]:
    """For each chip of `chip_labels`, whether it names an own category.
    By the place, not by the word: an own category may be called "Synth"
    (decision (14) leaves it free), and the chip of the Oberkategorie
    "Synth" beside it is not one."""
    return tuple(own for _label, own in chips(row))


def chips(row: PatchRow) -> tuple[tuple[str, bool], ...]:
    """What the chips of the column "Kategorien" say for `row`: each
    Oberkategorie once, by its name in the active language (Auftrag 14.1;
    197.2 Nr. 2) - and in the place of "Eigene Kategorien" **the names of
    the own categories the patch carries**, one chip each, by name
    (decision (12) of 2026-10-17 on Bericht 488; Aufgabe 490). The chip
    "Eigene Kategorien" said only that there was one; "Live-Set" says
    which. By name as on the right of the column browser (decision (15)).
    Read when the cell is painted, not at import: the words follow the
    language. Each with whether it is an own category (Aufgabe 491,
    S-3)."""
    labels: list[tuple[str, bool]] = []
    for name in row.category_names:
        if name != MYPATCHES:
            labels.append((texts.oberkategorie_label(name), False))
            continue
        own = {a.begriff for a in row.assignments if a.oberkategorie == MYPATCHES and a.begriff}
        # A row under MyPatches with no name cannot be made (an own
        # category is always a name, Aufgabe 489); were there one, it would
        # still get a chip.
        labels.extend((label, True) for label in
                      sorted(own, key=str.casefold) or [texts.oberkategorie_label(name)])
    return tuple(labels)

#: Wie viele angewaehlte Patches hoechstens oben festgehalten werden.
#:
#: Gemessen (Aufgabe 54): eine Zeile ist 26px hoch, das Fenster zeigt 24
#: Zeilen bei 1180x720 und 36 maximiert. Bei zehn festgehaltenen bleiben
#: also auch im kleinen Fenster 13 Zeilen fuer die Treffer, und die Suche
#: sieht nicht kaputt aus. Ohne Deckelung waeren die Treffer ab 24 Haken
#: vollstaendig verdraengt - und ein Export-Korb, der ueber mehrere Suchen
#: waechst, erreicht das muehelos.
HELD_LIMIT = 10

# The tick column leads, because that is where a list you pick from is
# ticked everywhere else. It shifts every other column by one - the reason
# the column numbers are named rather than written out at each use.
COL_SELECT = 0
COL_NAME = 1
COL_AUTHOR = 2
COL_CATEGORIES = 3
COL_FORMAT = 4

#: Column -> the name of the text, not the text. Read at import time it
#: would freeze the language the application happened to start in: the
#: headers stayed "Autor" and "Kategorien" in the English interface, which
#: is what the check image showed. Resolved in headerData instead, once
#: per repaint of the header - five lookups, 184 ns each.
_HEADER_KEYS = {
    COL_SELECT: "COL_SELECT",
    COL_NAME: "COL_NAME",
    COL_AUTHOR: "COL_AUTHOR",
    COL_CATEGORIES: "COL_CATEGORIES",
    COL_FORMAT: "COL_FORMAT",
}


def readable(rows: list[PatchRow]) -> list[PatchRow]:
    """Only the rows PatchHamster can read - decision of 2026-09-20.

    **PatchHamster verwaltet Patches, die an den G1 gehen. Was er nicht
    lesen kann, kann er nicht senden - es gehoert nicht in die Liste.**

    `row.ok` and nothing else. A patch carrying a module the catalog does
    not know (`UnknownModule`) is readable and stays; so does one carrying
    a value the format has no room for (`ValueOutOfRange`). Neither is
    this filter's business. Counted over today's index (Bericht 511, C1;
    4508 and 21 were the archive of Aufgabe 213): 7964 rows with the
    morph module of a 2.10 patch, which the preview sends without it
    since Aufgabe 512, and 61 with a value out of range, 50 of them
    `MasterOsc.kbt`, sendable since the catalog says 127 (Aufgabe 512,
    B5). The rest is refused by the preview with a sentence of its own,
    "beschädigt" (B4).

    **The row is dropped from the list, not from the index.** `ok` and
    `error` stay in the `files` table for every file
    (`index/build.py`, Suchtext `ok=result.ok`), so why a patch is
    missing remains answerable - `cli/build_index.py` prints the two
    counts side by side, and the column is there for anyone who asks the
    database.
    """
    return [row for row in rows if row.ok]


class PatchTableModel(QAbstractTableModel):
    #: How many are ticked, as the export button and the box "Ausgewählte
    #: Patches" count them (`selection_count`). The button listens, so the
    #: count it shows can never drift from the set it would copy.
    selection_changed = Signal(int)

    def __init__(self, rows: list[PatchRow], parent=None):
        super().__init__(parent)
        # Filtered here and not in `load_rows`: the index is what holds
        # every file, the model is what the list shows, and the two have
        # to stay tellable apart - see `readable`.
        self._all_rows = readable(rows)
        self._rows = list(self._all_rows)
        # Every row passing the filter, before "hide duplicates" keeps one
        # per group - what the pill counts read (see `matched_rows`).
        self._matched = list(self._all_rows)
        # Fixed while the rows are: a filter never changes how many groups
        # the archive holds. See `total_group_count`.
        self._total_groups = count_groups(self._all_rows)
        self._sort_column = COL_NAME
        self._sort_order = Qt.SortOrder.AscendingOrder
        # Which confidence levels are currently allowed. The chip delegate
        # needs this to decide which tags to draw - a tag below the
        # threshold is hidden, though it never hides its patch.
        self._confidences: frozenset[str] | None = None
        # True while the list shows a similarity ranking rather than a
        # filtered, sorted view - see set_ranked().
        self._ranked = False
        # Ticked rows, by file_id rather than by object: PatchRow is frozen,
        # so a manual correction replaces the object, and a selection that
        # lived in a set of rows would silently lose the corrected patch.
        self._selected: set[int] = set()
        # Whether the current filter keeps one row per group ("Duplikate
        # ausblenden"). Off until the first `set_filter`: until then every
        # row is listed. Under it a listed row stands for its group in the
        # tick column (`_stands_ticked`; Aufgabe 494, V-5).
        self._hide = False
        # The group of each readable file, by file_id - fixed while the rows
        # are: a correction replaces a row, never its bytes.
        self._group_of = {row.file_id: group_key(row) for row in self._all_rows}
        # `_ticked_groups`, kept between two changes of the ticks: asked at
        # every tick box that is painted, it cost 110 ms for 40 boxes with
        # 30'000 ticks (measured, Aufgabe 494). None: to be worked out anew.
        self._ticked_cache: set[str] | None = None
        # Angewaehlte Zeilen, die **nicht** im aktuellen Treffersatz liegen.
        # Sie stehen oben in der Liste, damit nicht verschwindet, was
        # exportiert wuerde - siehe `_refresh_held`.
        self._held: list[PatchRow] = []
        #: Wie viele darueber hinaus angewaehlt und nicht gelistet sind.
        self._held_extra = 0
        #: The rows `set_filter` lists although the filter no longer passes
        #: them (`keep`; F-5 of Aufgabe 567), by file_id: they carry the bar
        #: of the held rows and say why they stand there (Aufgabe 570, B14;
        #: `kept_ids`, KEPT_TOOLTIP). Empty after any other listing.
        self._kept: set[int] = set()
        # Worked out here rather than handed in: the count and the "unique
        # sounds only" filter must answer from the same grouping, and the
        # surest way to keep two things equal is not to have two. One pass
        # over the rows at construction, inside the load that built them.
        #
        # Over the readable rows, like everything else here. That changes
        # no number on screen: `parse_patch_bytes` reads nothing but the
        # bytes, so two files with the same `raw_hash` are either both
        # readable or both not, and a listed row can never lose a twin to
        # this filter.
        self._copies = copy_counts(self._all_rows, by_raw_hash)

    # --- festgehaltene Zeilen -----------------------------------------

    def _refresh_held(self) -> None:
        """Welche angewaehlten Zeilen oben festgehalten werden.

        **Nur die, die der aktuelle Treffersatz nicht ohnehin zeigt.** Ein
        angehakter Patch, der zur Suche passt, bleibt an seiner sortierten
        Stelle - ihn zusaetzlich nach oben zu ziehen hiesse, ihn aus seinem
        Zusammenhang zu reissen, und er waere doppelt da.

        **Filter werden dabei uebergangen.** Das ist der Kern der Sache:
        was exportiert wird, muss sichtbar sein. Bliebe eine angehakte
        Zeile versteckt, haetten wir dieselbe Fehlanzeige nur an anderer
        Stelle.

        **Unter „Duplikate ausblenden" zeigt die Zeile einer Gruppe auch
        ihre ausgeblendeten Kopien** (Entscheid vom 2026-10-18 zu Bericht
        493, F8 (a); Aufgabe 494, V-5). Eine ausgewaehlte Kopie, deren
        Gruppe gelistet ist, wird darum nicht festgehalten und zaehlt nicht
        als ausserhalb des Filters - bis Aufgabe 493 stand sie gelb oben,
        mit dem Tooltip, sie passe nicht zur Suche (Befund B-1). Sichtbar
        bleibt sie trotzdem: der Haken der Zeile steht fuer die Gruppe
        (`_stands_ticked`). Ausgewaehlt bleibt sie auch, und sie zaehlt mit
        - der Export kopiert, was er immer kopiert hat (Setzung S-V5).

        **Unter „Duplikate ausblenden" steht ein festgehaltener Patch in
        einer Zeile** (Entscheid vom 2026-10-18, Punkt 3; Aufgabe 495), auch
        wenn mehrere seiner Kopien ausgewaehlt sind - bis dahin stand jede
        ausgewaehlte Kopie gelb oben. Die Zeile zeigt unter den
        ausgewaehlten Kopien die, die die Liste ohne Filter zeigen wuerde
        (`representative_rank`, dann die erste nach Pfad; Setzung S-3), und
        ihr Haken steht fuer die Gruppe wie bei einem Treffer
        (`_stands_ticked`, `setData`). Ohne das Haekchen eine Zeile je Datei,
        wie bisher.

        Sortiert wie die Treffer, nicht nach Auswahlreihenfolge: zwei
        Sortierungen unter einem Tabellenkopf sind nicht erklaerbar, und
        ein Klick auf eine Spaltenueberschrift wuerde nur die halbe Liste
        umsortieren.
        """
        self._held, self._held_extra = self._held_now()

    def _held_now(self) -> tuple[list[PatchRow], int]:
        """Was `_refresh_held` festhaelt, ohne es festzuhalten: die Zeilen
        oben und wie viele darueber hinaus (Aufgabe 569, `select_files`)."""
        gezeigt = {row.file_id for row in self._rows}
        gruppen = {self._group_of.get(row.file_id) for row in self._rows} if self._hide else set()
        offen = [row for row in self._all_rows
                 if row.file_id in self._selected and row.file_id not in gezeigt
                 and self._group_of.get(row.file_id) not in gruppen]
        if self._hide:
            offen = split_duplicates(offen, by_raw_hash, prefer=representative_rank)[0]
        if not self._ranked:
            offen.sort(key=self._sort_key(self._sort_column),
                       reverse=(self._sort_order == Qt.SortOrder.DescendingOrder))
        return offen[:HELD_LIMIT], len(offen) - len(offen[:HELD_LIMIT])

    def _ticked_groups(self) -> set[str]:
        """The groups with at least one ticked file."""
        if self._ticked_cache is None:
            self._ticked_cache = {self._group_of[i] for i in self._selected if i in self._group_of}
        return self._ticked_cache

    def _stands_ticked(self, art: str, row: PatchRow, ticked_groups: set[str] | None = None) -> bool:
        """Whether the tick box of a listed row shows a tick.

        A row of its own file. **Under "Duplikate ausblenden" a hit stands
        for its group** (Aufgabe 494, V-5): it shows a tick when any file of
        the group is ticked - also a copy the filter hides, which is no
        longer held at the top (`_refresh_held`). Without that the tick
        would be nowhere on screen, and what is exported has to be."""
        if row.file_id in self._selected:
            return True
        if not self._hide or art != "hit":
            return False
        groups = self._ticked_groups() if ticked_groups is None else ticked_groups
        return self._group_of.get(row.file_id) in groups

    def _untick_group(self, row: PatchRow) -> None:
        """Take every tick of the row's group away - unticking a row that
        stands for its group (`_stands_ticked`), a hit or, since Aufgabe 495,
        a held row. Only from `setData`, which has emptied `_ticked_cache`
        already."""
        group = self._group_of.get(row.file_id)
        self._selected = {i for i in self._selected if self._group_of.get(i) != group}
        self._selected.discard(row.file_id)

    @property
    def _lead(self) -> int:
        """Wie viele Zeilen vor dem ersten Treffer stehen."""
        return len(self._held) + (1 if self._held_extra else 0)

    def _entry(self, position: int):
        """(Art, Zeile) fuer eine Zeilennummer der Ansicht."""
        if position < len(self._held):
            return "held", self._held[position]
        if self._held_extra and position == len(self._held):
            return "hint", None
        return "hit", self._rows[position - self._lead]

    @property
    def held_rows(self) -> list[PatchRow]:
        return self._held

    @property
    def held_extra(self) -> int:
        return self._held_extra

    @property
    def kept_ids(self) -> set[int]:
        """The rows listed only because they were kept (`set_filter`)."""
        return self._kept

    # --- Qt interface -------------------------------------------------

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else self._lead + len(self._rows)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(_HEADER_KEYS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            key = _HEADER_KEYS.get(section)
            return None if key is None else getattr(texts, key)
        # No heading has a tooltip since Aufgabe 422 (B.4) - but the tick
        # box's since Aufgabe 570 (decision B6 of 2026-10-28; the
        # Auftraggeber's answer of 2026-10-29: this box alone): what a click
        # on it does, "Auswahl aufheben" while it shows a tick, "Alle
        # sichtbaren auswählen" while it is empty (`selection_state`). From
        # 422 to 569 none; up to 421 "Wählt alle Patches an." (Aufgabe
        # 371/372). The header widget carries none, so QHeaderView has
        # nothing else to fall back to.
        if (orientation == Qt.Orientation.Horizontal and section == COL_SELECT
                and role == Qt.ItemDataRole.ToolTipRole):
            return texts.CHECKED_CLEAR if self._selected else texts.HEADER_CHECK_ALL
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        art, row = self._entry(index.row())

        if art == "hint":
            # Die Hinweiszeile traegt genau eine Auskunft und sonst nichts -
            # die Chip-Delegates duerfen hier keine Kategorien finden.
            if role == HINT_ROLE:
                return True
            if role == HELD_ROLE:
                return False
            if role == Qt.ItemDataRole.DisplayRole and index.column() == COL_NAME:
                return texts.HELD_MORE.format(count=self._held_extra)
            if role in (CHIPS_ROLE, OWN_CHIPS_ROLE, TAGS_ROLE):
                return ()
            return None

        if role == HELD_ROLE:
            return art == "held"
        if role == HINT_ROLE:
            return False
        if role == ROW_ROLE:
            return row
        if role == CHIPS_ROLE:
            return chip_labels(row)
        if role == OWN_CHIPS_ROLE:
            return chip_kinds(row)
        if role == UNDETERMINED_ROLE:
            return row.is_undetermined
        if role == COPIES_ROLE:
            return self._copies.get(row.raw_hash, 1)
        if role == FINGERPRINT_ROLE:
            # Parsed on demand and cached; only the rows Qt actually paints
            # ever reach this. See ui/fingerprint.py for the cost measured.
            return fingerprint.class_counts_for(row.path)
        if role == TAGS_ROLE:
            seen: list[str] = []
            for t in row.visible_tags(self._confidences):
                if t.tag not in seen:
                    seen.append(t.tag)
            return tuple(seen)

        if role == Qt.ItemDataRole.CheckStateRole and index.column() == COL_SELECT:
            return (
                Qt.CheckState.Checked
                if self._stands_ticked(art, row)
                else Qt.CheckState.Unchecked
            )

        if role == Qt.ItemDataRole.DisplayRole:
            col = index.column()
            if col == COL_NAME:
                return row.name
            if col == COL_AUTHOR:
                return row.author or ""
            if col == COL_FORMAT:
                return row.format_family or ""
            # COL_CATEGORIES is painted by the delegate, not by text.
            return None

        # No cell names the file path any more (Aufgabe 372, Entscheid des
        # Auftraggebers 2026-10-03): the detail panel shows it. Only the
        # name cell has a tooltip, and only when it has something to say;
        # every other cell - the tick box included - has none.
        if role == Qt.ItemDataRole.ToolTipRole and index.column() == COL_NAME:
            # The fingerprint strip's required companion: six hues a few
            # pixels wide cannot be read exactly by colour, so the exact
            # reading has to exist in words (see ui/theme.py).
            described = fingerprint.describe(
                fingerprint.class_counts_for(row.path), texts.MODULE_CLASS_LABELS
            )
            lines = [described] if described else []
            copies = self._copies.get(row.raw_hash, 1)
            if copies > 1:
                # The mark on the row is a shape, so how many copies
                # there are has to exist in words somewhere - the same
                # rule the fingerprint strip follows.
                lines.append(texts.DUPLICATE_TOOLTIP.format(count=copies))
            if art == "held":
                # Warum diese Zeile hier steht, obwohl sie nicht zur
                # Suche passt. Als Tooltip, weil eine Erklaerung in der
                # Zeile selbst Platz kostete, den die Liste nicht hat.
                lines.append(texts.HELD_TOOLTIP)
            elif row.file_id in self._kept:
                # Why it stands in "ohne Kategorie" with a category (B14).
                lines.append(texts.KEPT_TOOLTIP)
            return "\n".join(lines) or None

        return None

    def setData(self, index: QModelIndex, value, role=Qt.ItemDataRole.EditRole) -> bool:
        if not index.isValid() or role != Qt.ItemDataRole.CheckStateRole:
            return False
        if index.column() != COL_SELECT:
            return False
        art, row = self._entry(index.row())
        if art == "hint":
            return False
        # Qt hands the value across as an int, not as the enum.
        self._ticked_cache = None
        if Qt.CheckState(value) == Qt.CheckState.Checked:
            self._selected.add(row.file_id)
        else:
            if self._hide and art in ("hit", "held"):
                # The row stood for its group: unticked, the group is.
                self._untick_group(row)
            else:
                self._selected.discard(row.file_id)
            if art == "held":
                # **Weg damit, sofort.** Eine abgewaehlte Zeile im
                # festgehaltenen Block truege weiter Randbalken und den
                # Tooltip „angewaehlt" - und behauptete damit das Gegenteil
                # dessen, was gerade geklickt wurde. Genau diese Art
                # Fehlanzeige ist der Anlass der ganzen Aufgabe.
                self._remove_held(index.row())
                self.selection_changed.emit(self.selection_count)
                return True
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.CheckStateRole])
        self.selection_changed.emit(self.selection_count)
        return True

    def _remove_held(self, position: int) -> None:
        """Eine festgehaltene Zeile aus der Liste nehmen.

        Zwei Wege, und der laengere ist der haeufige: ohne Ueberhang
        verschwindet genau eine Zeile, das laesst sich Qt genau sagen, und
        die angeklickte Zeile daneben behaelt ihren Fokus samt
        Detailansicht. Nur wenn ein Nachruecker aus dem Ueberhang
        aufsteigt, aendert sich mehr als eine Zeile - dann ist ein
        Neuaufbau der ehrlichere Weg als eine Kette von Einzelmeldungen.
        """
        if self._held_extra:
            self.beginResetModel()
            self._refresh_held()
            self.endResetModel()
            return
        self.beginRemoveRows(QModelIndex(), position, position)
        self._held.pop(position)
        self.endRemoveRows()

    def flags(self, index: QModelIndex):
        base = super().flags(index)
        if not index.isValid():
            return base
        # Die Hinweiszeile ist eine Auskunft, kein Eintrag: nicht
        # anklickbar, nicht anhakbar, nicht auswaehlbar.
        if self._entry(index.row())[0] == "hint":
            return Qt.ItemFlag.NoItemFlags
        if index.column() == COL_SELECT:
            return base | Qt.ItemFlag.ItemIsUserCheckable
        return base

    # --- export selection ---------------------------------------------

    @property
    def selected_count(self) -> int:
        """How many files are ticked - what `selected_rows` hands the
        export."""
        return len(self._selected)

    @property
    def selection_count(self) -> int:
        """What the box "Ausgewählte Patches" and "Auswahl exportieren (N)"
        count (decision of 2026-10-18, Punkte 1 and 2; Aufgabe 495): **under
        "Duplikate ausblenden" the patches** - the groups with at least one
        ticked file; three ticked copies of one patch are "1 Patch" and
        "(1)", and the export copies one file of them (`plan_export`,
        measured in Bericht 495). **Without it the ticked files**, as the
        list then shows every file. Until Aufgabe 494 both counted the files
        in either case (Setzung S-g of Aufgabe 491)."""
        return len(self._ticked_groups()) if self._hide else len(self._selected)

    @property
    def selected_outside(self) -> int:
        """How many ticked rows are not among the hits of the current
        filter - those held at the top and those beyond them
        (`_refresh_held`), in what `selection_count` counts: under "Duplikate
        ausblenden" patches, one held row each (Aufgabe 495), otherwise
        files. The box "Ausgewählte Patches" and the question
        before a change on the ticked patches name them: they count too,
        though the filter does not list them (Aufgabe 491, M-6)."""
        return len(self._held) + self._held_extra

    def selected_outside_ids(self) -> set[int]:
        """The ticked files `selected_outside` counts: not among the hits
        of the current filter and, under "Duplikate ausblenden", of no
        group a hit stands for (`_refresh_held`). The question before a
        removal on the ticked patches counts those of them that carry what
        is removed (Aufgabe 498, B3 (6))."""
        gezeigt = {row.file_id for row in self._rows}
        gruppen = {self._group_of.get(row.file_id) for row in self._rows} if self._hide else set()
        return {row.file_id for row in self._all_rows
                if row.file_id in self._selected and row.file_id not in gezeigt
                and self._group_of.get(row.file_id) not in gruppen}

    def selected_rows(self) -> list[PatchRow]:
        """The ticked rows, in the order they are currently listed.

        Drawn from `_all_rows`, not from what is on screen: a tick survives
        a filter change, and a selection that quietly shrank because the
        user narrowed the list would be the worst possible surprise just
        before copying files.
        """
        return [row for row in self._all_rows if row.file_id in self._selected]

    def _listed(self) -> list[PatchRow]:
        """Jede Zeile, die die Tabelle zeigt - festgehaltene zuerst.

        **Zahlen ueber die Suche zaehlen Treffer, Bedienelemente ueber
        Zeilen wirken auf Zeilen** (Aufgabe 54). Das Haekchen im
        Tabellenkopf sitzt ueber diesen Zeilen hier, und „alle abwaehlen"
        duerfte keine sichtbar angehakte Zeile stehen lassen.

        The hit count and the pill numbers do not read this list: they
        count groups among the rows passing the filter
        (`visible_group_count`, `matched_rows`; Aufgabe 381), so they stay
        statements about the search and held rows never enter them.
        """
        return self._held + self._rows

    def selection_state(self) -> Qt.CheckState:
        """What the tick box in the head of the list shows: a tick while any
        patch is selected - listed, held above the hits or beyond them -,
        else none (decision B6 of 2026-10-28, Aufgabe 570). A click on the
        tick takes every selection away, outside the filter too.

        Up to Aufgabe 569 `visible_selection_state`: whether all, some or
        none of the *listed* rows were ticked, a dash for some. With every
        tick held outside the filter the box was then empty, and the way to
        take those ticks away was "Auswahl aufheben" in the detail panel."""
        return Qt.CheckState.Checked if self._selected else Qt.CheckState.Unchecked

    def set_visible_selected(self, selected: bool) -> int:
        """Tick or untick every row currently listed, and say how many.

        Only the listed ones: unticking here must not silently discard a
        selection the user made under a different filter, which is the
        mirror image of why `selected_rows` reads from `_all_rows`.
        """
        listed = self._listed()
        visible = {row.file_id for row in listed}
        groups = self._ticked_groups() if self._hide else set()
        self._ticked_cache = None
        if selected:
            # A row that already stands ticked for its group adds nothing:
            # the number on "Auswahl exportieren" grows by the ticks that
            # appear (Aufgabe 494, V-5).
            self._selected |= {row.file_id for row in listed
                               if not (self._hide and self._group_of.get(row.file_id) in groups)}
        else:
            self._selected -= visible
            if self._hide:
                # The hidden copies the listed rows stood for go with them -
                # also those of a held row, which stands for its group too
                # (Aufgabe 495, Punkt 3).
                shown = {self._group_of.get(row.file_id) for row in listed}
                self._selected = {i for i in self._selected if self._group_of.get(i) not in shown}

        if not selected and self._held:
            # „Alle abwaehlen" trifft auch den festgehaltenen Block, und
            # der muss danach leer sein - aus demselben Grund wie beim
            # einzelnen Haken: was nicht angewaehlt ist, gehoert dort nicht
            # hin. Hier ein Neuaufbau statt einer Einzelmeldung, weil in
            # einem Zug beliebig viele Zeilen verschwinden.
            self.beginResetModel()
            self._refresh_held()
            self.endResetModel()
        elif listed:
            self.dataChanged.emit(
                self.index(0, COL_SELECT),
                self.index(self.rowCount() - 1, COL_SELECT),
                [Qt.ItemDataRole.CheckStateRole],
            )
        self.selection_changed.emit(self.selection_count)
        return len(visible)

    def select_files(self, file_ids: Iterable[int]) -> int:
        """Tick these files as well; what is ticked stays ticked - "Alle 19
        im Ordner … auswählen" in the context menu of the list (decision E-5
        of 2026-10-28, Aufgabe 569). A file the current filter does not list
        is held at the top, as every tick outside the filter
        (`_refresh_held`), and counts as outside (`selected_outside`). Says
        how many were ticked anew.

        **The rows of the list change only where held rows come**: then the
        list is built anew, as when "Alle abwählen" empties the held block,
        and the row clicked is no longer chosen - the window chooses it again
        (`MainWindow._select_folder`). Else only the tick boxes are painted
        anew, and the row clicked stays chosen."""
        new = {file_id for file_id in file_ids if file_id not in self._selected}
        if not new:
            return 0
        self._ticked_cache = None
        self._selected |= new
        held = self._held_now()
        if held != (self._held, self._held_extra):
            self.beginResetModel()
            self._held, self._held_extra = held
            self.endResetModel()
        elif self.rowCount():
            self.dataChanged.emit(
                self.index(0, COL_SELECT),
                self.index(self.rowCount() - 1, COL_SELECT),
                [Qt.ItemDataRole.CheckStateRole],
            )
        self.selection_changed.emit(self.selection_count)
        return len(new)

    def clear_selection(self) -> None:
        if not self._selected:
            return
        self._selected.clear()
        self._ticked_cache = None
        self.beginResetModel()
        self._refresh_held()
        self.endResetModel()
        self.selection_changed.emit(0)

    def set_ranked(self, rows: list[PatchRow]) -> None:
        """Show exactly these rows, in exactly this order.

        Used by the similarity search, where the order *is* the result -
        re-sorting it alphabetically would throw the answer away. Any
        later sort() or set_filter() leaves this mode again, so the user
        is never stuck in it.
        """
        self.beginResetModel()
        self._rows = list(rows)
        self._kept = set()
        self._ranked = True
        self._refresh_held()
        self.endResetModel()

    @property
    def is_ranked(self) -> bool:
        return self._ranked

    def sort(self, column: int, order=Qt.SortOrder.AscendingOrder) -> None:
        self._sort_column = column
        self._sort_order = order
        self._ranked = False
        self.layoutAboutToBeChanged.emit()
        self._rows.sort(
            key=self._sort_key(column),
            reverse=(order == Qt.SortOrder.DescendingOrder),
        )
        # Mitsortieren, nicht neu bestimmen: welche Zeilen festgehalten
        # sind, aendert eine Sortierung nicht - nur ihre Reihenfolge.
        self._held.sort(key=self._sort_key(column),
                        reverse=(order == Qt.SortOrder.DescendingOrder))
        self.layoutChanged.emit()

    # --- own API ------------------------------------------------------

    def set_filter(self, filt: Filter, keep: Iterable[int] = ()) -> None:
        """Show the rows `filt` passes - and, by file_id, those of `keep` it
        no longer passes: a patch the user just gave a category stays in
        the list "ohne Kategorie" until the next change of the filter
        (decision F-5 of 2026-10-28, Aufgabe 567; `MainWindow._apply_filter`).
        Listed as hits, sorted with them, one row per group under "Duplikate
        ausblenden". What the filter passes is not changed by them: the
        pill counts read `matched_rows`, which leaves them out."""
        self.beginResetModel()
        self._confidences = filt.confidences
        self._ranked = False
        self._hide = filt.hide_duplicates
        self._matched, shown = filter_rows(self._all_rows, filt)
        # A copy: `sort` below works in place, and without "hide
        # duplicates" both names would be the same list.
        self._rows = list(shown)
        self._kept = set()
        keep = set(keep)
        if keep:
            listed = {row.file_id for row in self._rows}
            groups = {self._group_of.get(row.file_id) for row in self._rows} if self._hide else set()
            for row in self._all_rows:
                if row.file_id not in keep or row.file_id in listed:
                    continue
                group = self._group_of.get(row.file_id)
                if self._hide and group in groups:
                    continue
                self._rows.append(row)
                self._kept.add(row.file_id)
                groups.add(group)
        self._rows.sort(
            key=self._sort_key(self._sort_column),
            reverse=(self._sort_order == Qt.SortOrder.DescendingOrder),
        )
        self._refresh_held()
        self.endResetModel()
        # What the box and the export button count follows "Duplikate
        # ausblenden" (`selection_count`), and how many lie outside follows
        # every filter.
        self.selection_changed.emit(self.selection_count)

    def row_at(self, index: QModelIndex) -> PatchRow | None:
        if not index.isValid():
            return None
        return self._entry(index.row())[1]

    @property
    def visible_count(self) -> int:
        """How many hits the list shows - files, every copy one. X in the
        header while "Duplikate ausblenden" is off (Aufgabe 494, V-3)."""
        return len(self._rows)

    @property
    def hides_duplicates(self) -> bool:
        """Whether the current filter keeps one row per group."""
        return self._hide

    def group_of(self, file_id: int) -> object:
        """The group of a readable file (`group_key`); a file the list does
        not hold is a group of its own. What the question before a change
        on the ticked patches counts patches by (Aufgabe 495, Punkt 1)."""
        return self._group_of.get(file_id, ("file", file_id))

    @property
    def visible_rows(self) -> list[PatchRow]:
        """Exactly what the list shows."""
        return self._rows

    @property
    def matched_rows(self) -> list[PatchRow]:
        """Every row passing the current filter, copies included.

        The same as `visible_rows` unless "hide duplicates" is on; then
        the list shows one row per group and this keeps them all. The
        pill counts read these (`group_counts`): a group counts when any
        member passes, not only the one the list happens to show.
        """
        return self._matched

    @property
    def confidences(self) -> frozenset[str] | None:
        """The confidence levels of the current filter - the pill counts
        read categories and tags through them, as the filter does."""
        return self._confidences

    @property
    def visible_group_count(self) -> int:
        """X in the header: how many groups the listed rows belong to.

        Groups, not rows (Auftrag 202.2 (4)): with "hide duplicates" on
        the list shows one row per group, so the two are equal; with it
        off the list shows every copy and the figure stays the same.
        """
        return count_groups(self._rows)

    @property
    def total_count(self) -> int:
        return len(self._all_rows)

    @property
    def total_group_count(self) -> int:
        """Y in the header: the groups among all readable rows - what
        `total_count` is in rows, unfiltered."""
        return self._total_groups

    def replace_rows(self, rows: list[PatchRow]) -> None:
        """Take a wholly new row list, as the startup re-read produces.

        The tick selection is kept - it is held by file_id, and those
        survive a re-read now that the index updates in place rather than
        deleting and re-inserting. Ids that are gone drop out of the set
        rather than pointing at whatever inherited them.

        The duplicate counts are recomputed here rather than left alone:
        an own patch saved unchanged out of the G1 turns a unique archive
        row into one of two copies, and a stale count would mark neither.
        """
        self.beginResetModel()
        self._all_rows = readable(rows)
        self._rows = list(self._all_rows)
        self._kept = set()
        self._matched = list(self._all_rows)
        self._total_groups = count_groups(self._all_rows)
        self._copies = copy_counts(self._all_rows, by_raw_hash)
        self._group_of = {row.file_id: group_key(row) for row in self._all_rows}
        alive = {row.file_id for row in rows}
        self._selected &= alive
        self._ticked_cache = None
        self._refresh_held()
        self.endResetModel()
        self.selection_changed.emit(self.selection_count)

    def replace_row(self, old: PatchRow, new: PatchRow) -> None:
        """Swap one row for a corrected copy, in place.

        PatchRow is frozen, so a manual correction produces a new object;
        both lists have to learn about it or the list view and the filter
        would keep answering from the old one. Identity, not equality: two
        patches can be equal in every field that matters here.
        """
        self.replace_each([(old, new)])

    def replace_each(self, pairs: list[tuple[PatchRow, PatchRow]]) -> None:
        """`replace_row` for several rows at once.

        A correction holds for every byte-identical copy (Auftrag Abschnitt
        196, Entscheid 2), so one click can change several rows of the
        list - the clicked one and its copies.
        """
        swap = {id(old): new for old, new in pairs if old is not new}
        if not swap:
            return
        changed: list[int] = []
        for rows in (self._all_rows, self._rows, self._matched):
            for index, row in enumerate(rows):
                new = swap.get(id(row))
                if new is not None:
                    rows[index] = new
                    if rows is self._rows:
                        changed.append(index)
        for position in changed:
            top = self.index(position, 0)
            self.dataChanged.emit(top, self.index(position, self.columnCount() - 1))

    @property
    def all_rows(self) -> list[PatchRow]:
        """Every row, filtered or not. The similarity search needs these to
        rank against, not just the ones currently on screen."""
        return self._all_rows

    def _sort_key(self, column: int):
        if column == COL_AUTHOR:
            return lambda r: ((r.author or "").lower(), r.name.lower())
        if column == COL_FORMAT:
            return lambda r: ((r.format_family or ""), r.name.lower())
        if column == COL_CATEGORIES:
            # Undetermined rows sort last within ascending order rather than
            # first, so an empty cell never leads the list by accident.
            return lambda r: ((1, "") if r.is_undetermined else (0, r.category_names[0].lower()))
        return lambda r: r.name.lower()
