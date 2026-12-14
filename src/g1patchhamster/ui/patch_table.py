"""Die Patchliste, mit dem festgehaltenen Block darüber.

Aufgabe 54. Angewählte Patches, die nicht zum aktuellen Suchbegriff
passen, stehen oben in der Liste statt zu verschwinden. Damit erkennbar
bleibt, dass sie *nicht* zu den Treffern gehören, zeichnet diese Ansicht
zwei Dinge, die kein Bedienelement sind:

* eine **Trennlinie** unter dem letzten festgehaltenen Eintrag,
* einen **schmalen Balken am linken Rand** jeder festgehaltenen Zeile.

**Warum beides und nicht nur die Linie:** die Linie erklärt den Block als
Ganzes, läuft aber als erstes aus dem Bild, sobald jemand eine Zeile weit
scrollt - und dann stünde oben etwas Unpassendes ohne jeden Hinweis.
Der Balken bleibt an seiner Zeile.

**Warum kein Hintergrundton:** die Tabelle hat wechselnde Zeilenfarben
(`SURFACE` gegen `ROW_ALT`, zwei sehr nahe Grautöne). Ein dritter Ton
daneben wäre der dritte fast gleiche - und Abschnitt 17.5 verbietet
ausdrücklich, Farbe als einzigen Kanal zu benutzen.

Gezeichnet wird hier statt in den Delegates, weil die Linie über alle
Spalten laufen muss und es für die Spalten schon zwei eigene Delegates
gibt, die davon nichts wissen sollen.

**Seit Aufgabe 525 (C5) auch ein Hinweis in der leeren Liste:** zeigt sie
keine Zeile, obwohl der Index Patches hat („0 von N“), stehen in ihrer
Mitte eine Überschrift und ein Satz, was zu tun ist - wie die Einladung
bei leerem Index (`empty_state.py`), aber ohne Knopf und in der Liste
selbst: Spaltenköpfe und Suchfeld bleiben, wo sie sind. Welchen Satz,
entscheidet das Fenster (`MainWindow._empty_hint`).

**Seit Aufgabe 567 meldet sie Doppelklick und F2** (Entscheide F-3 und F-6
vom 2026-10-28): ein Doppelklick auf die Zelle der Kategorien oder F2 an
der angeklickten Zeile ist `assign_requested`, mit dem Index dieser Zelle.
Seit Aufgabe 576 auch ein Doppelklick auf die Zelle des Autors (Entscheid
vom 2026-10-29), mit der Zelle der Kategorien derselben Zeile.
Ob etwas aufgeht, entscheidet das Fenster (`MainWindow._open_cell_assign`).
Enter an der Liste bleibt ohne Wirkung (Bezug 496).
"""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QTableView

from g1patchhamster.ui import theme
from g1patchhamster.ui.empty_state import TEXT_WIDTH
from g1patchhamster.ui.model import COL_CATEGORIES, COL_FORMAT, COL_NAME

#: Breite des Randbalkens. Schmal genug, um nicht wie eine Spalte zu
#: wirken, breit genug, um bei 26px Zeilenhöhe gesehen zu werden.
MARKER_WIDTH = 3

#: Stärke der Trennlinie unter dem festgehaltenen Block.
SEPARATOR_HEIGHT = 2


#: Rand und Abstand des Hinweises, wie in der Einladung (`EmptyState`).
HINT_MARGIN = 40
HINT_SPACING = 10


class PatchTableView(QTableView):
    """Eine Tabellenansicht, die weiss, wo der festgehaltene Block endet."""

    #: Doppelklick auf die Zelle der Kategorien - seit Aufgabe 576 auch des
    #: Autors - oder F2 an der angeklickten Zeile (Aufgabe 567): der Index
    #: der Zelle der Kategorien dieser Zeile.
    assign_requested = Signal(QModelIndex)

    def __init__(self, parent=None):
        super().__init__(parent)
        #: (Überschrift, Satz) für die leere Liste, oder None.
        self._hint: tuple[str, str] | None = None

    @property
    def empty_hint(self) -> tuple[str, str] | None:
        return self._hint

    def set_empty_hint(self, hint: tuple[str, str] | None) -> None:
        """Was die leere Liste sagt (Aufgabe 525, C5). Gezeichnet nur, solange
        das Modell keine Zeile hat."""
        if hint != self._hint:
            self._hint = hint
            self.viewport().update()

    def _held_count(self) -> int:
        model = self.model()
        # `held_rows` gibt es nur am eigenen Modell; ein Proxy oder ein
        # leeres Modell darf hier nicht stolpern.
        rows = getattr(model, "held_rows", None)
        if rows is None:
            return 0
        return len(rows) + (1 if getattr(model, "held_extra", 0) else 0)

    def mouseDoubleClickEvent(self, event) -> None:
        """Ein Doppelklick in einer Spalte nach dem Namen bis vor dem
        Format - heute Autor und Kategorien - ist `assign_requested`, mit
        der Zelle der Kategorien dieser Zeile (Entscheid vom 2026-10-29,
        Aufgabe 576; bis dahin nur die Zelle der Kategorien). Häkchen,
        Name mit Fingerabdruck und Anhören, und Format gehen den Weg von
        Qt - der öffnet nichts, das Modell kennt keine bearbeitbare Zelle."""
        index = self.indexAt(event.position().toPoint())
        if index.isValid() and COL_NAME < index.column() < COL_FORMAT:
            event.accept()
            self.assign_requested.emit(index.siblingAtColumn(COL_CATEGORIES))
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event) -> None:
        """F2 an der angeklickten Zeile ist `assign_requested`, mit der
        Zelle der Kategorien dieser Zeile; ohne angeklickte Zeile nichts."""
        if (event.key() == Qt.Key.Key_F2
                and event.modifiers() == Qt.KeyboardModifier.NoModifier):
            event.accept()
            chosen = self.selectionModel().selectedRows() if self.selectionModel() else []
            if chosen:
                self.assign_requested.emit(chosen[0].siblingAtColumn(COL_CATEGORIES))
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        model = self.model()
        if self._hint is not None and model is not None and not model.rowCount():
            self._paint_hint()
        gehalten = self._held_count()
        behalten = self._kept_positions()
        if not gehalten and not behalten:
            return

        painter = QPainter(self.viewport())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.ACCENT))

        # Der Balken an jeder festgehaltenen Zeile - die Hinweiszeile
        # ausgenommen, die ist eine Auskunft und kein angewählter Patch -
        # und seit Aufgabe 570 (B14) an jeder Zeile, die nach dem Zuordnen
        # in „ohne Kategorie“ stehen bleibt (`_kept_positions`).
        echte = len(self.model().held_rows) if gehalten else 0
        for position in [*range(echte), *behalten]:
            rect = self.visualRect(self.model().index(position, 0))
            if rect.isValid() and rect.height():
                painter.drawRect(QRect(0, rect.top(), MARKER_WIDTH, rect.height()))

        # Die Linie unter der letzten Zeile des festgehaltenen Blocks; die
        # stehengebliebenen Zeilen stehen zwischen den Treffern und haben
        # keine.
        if gehalten:
            letzte = self.visualRect(self.model().index(gehalten - 1, 0))
            if letzte.isValid() and letzte.height():
                painter.drawRect(QRect(0, letzte.bottom() - SEPARATOR_HEIGHT + 1,
                                       self.viewport().width(), SEPARATOR_HEIGHT))
        painter.end()

    def _kept_positions(self) -> list[int]:
        """Die Zeilen im Bild, die nur stehen, weil sie behalten wurden
        (`kept_ids` des Modells; Aufgabe 567, F-5) - nur die sichtbaren, die
        Liste kann 35'000 Zeilen lang sein."""
        model = self.model()
        kept = getattr(model, "kept_ids", None)
        if not kept:
            return []
        first = max(self.rowAt(0), 0)
        last = self.rowAt(self.viewport().height() - 1)
        if last < 0:
            last = model.rowCount() - 1
        positions = []
        for position in range(first, last + 1):
            row = model.row_at(model.index(position, 0))
            if row is not None and row.file_id in kept:
                positions.append(position)
        return positions

    def _paint_hint(self) -> None:
        """Überschrift und Satz, waagrecht mittig und im oberen Drittel - wie
        `EmptyState`, dessen Layout über dem Inhalt eins und darunter zwei
        Teile Platz lässt. Dieselben Schriften: die Überschrift 3 Punkt
        grösser und fett, der Satz in TEXT_MUTED."""
        title, text = self._hint
        frame = self.viewport().rect()
        width = max(0, min(TEXT_WIDTH, frame.width() - 2 * HINT_MARGIN))
        flags = int(Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap)
        title_font = QFont()
        title_font.setPointSizeF(title_font.pointSizeF() + 3)
        title_font.setBold(True)
        text_font = QFont()
        title_height = QFontMetrics(title_font).boundingRect(
            QRect(0, 0, width, 10_000), flags, title).height()
        text_height = QFontMetrics(text_font).boundingRect(
            QRect(0, 0, width, 10_000), flags, text).height()
        block = title_height + HINT_SPACING + text_height
        top = frame.top() + HINT_MARGIN + max(0, (frame.height() - 2 * HINT_MARGIN - block) // 3)
        left = frame.left() + (frame.width() - width) // 2

        painter = QPainter(self.viewport())
        painter.setPen(QColor(theme.TEXT))
        painter.setFont(title_font)
        painter.drawText(QRect(left, top, width, title_height), flags, title)
        painter.setPen(QColor(theme.TEXT_MUTED))
        painter.setFont(text_font)
        painter.drawText(QRect(left, top + title_height + HINT_SPACING, width, text_height),
                         flags, text)
        painter.end()
