"""Main window: filter panel, patch list, detail panel.

Arbeitspaket 5 scope (Vorschlag Abschnitt 6): browsing the archive without
any hardware. No MIDI, no NME socket, no playback controls - Auftrag 14.4
restates that these belong to Arbeitspaket 6/7.
"""

from __future__ import annotations

import os
import sqlite3
import sys
from collections import Counter
from collections.abc import Iterable

from pathlib import Path
from typing import NamedTuple

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpacerItem,
    QSplitter,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from g1patchhamster.categorize.begriffe import MYPATCHES, VOCABULARY, Vocabulary
from g1patchhamster.categorize.reference import DAMAGE_LOG_LINE
from g1patchhamster.categorize.tags import CONTROLLED_TAGS
from g1patchhamster.index.db import (
    KIND_AUTHOR,
    KIND_CATEGORY,
    KIND_REJECTED,
    KIND_TAG,
    FolderCorrections,
    corrections_in_folder,
    corrections_without_file,
    delete_corrections_in_folder,
    delete_corrections_without_file,
    one_transaction,
    open_db,
    restore_corrections,
    user_category_count,
)
from g1patchhamster.hardware.nme import PROBE_SECONDS as NME_PROBE_SECONDS
from g1patchhamster.midi.ports import (
    MidiUnavailable,
    Port,
    RtMidiBackend,
    RtMidiMissing,
    SequencerFull,
    output_ports,
    uses_supriya,
)
from g1patchhamster.ui import branding, port_choice, qt_language, texts, theme
from g1patchhamster.ui import tooltip_switch
from g1patchhamster.ui import about
from g1patchhamster.ui.about import AboutDialog
from g1patchhamster.ui.branding import app_icon, header_pixmap
from g1patchhamster.ui.check_header import CheckHeader
from g1patchhamster.ui.collapsible import CollapsibleSection, PairRow
from g1patchhamster.ui import connect_button
from g1patchhamster.ui.connect_button import ConnectButton
from g1patchhamster.ui import g1_panel
from g1patchhamster.ui.g1_panel import G1Display, SlotButtons
from g1patchhamster.ui.notice_strip import (
    CHOOSE_PORT,
    CONNECT,
    CONNECTION,
    DELETING,
    EDITING,
    EXPORT,
    FAILURE,
    FOLDER,
    HINT,
    PROGRESS,
    READING,
    SEND_AGAIN,
    SENDING,
    SIMILAR,
    SUCCESS,
    TO_LIST,
    UNDO,
    NoticeStrip,
)
from g1patchhamster.ui.data import (
    CONFIDENCE_ORDER,
    Filter,
    PatchRow,
    apply_filter,
    author_names,
    collect_collections,
    collect_features,
    collect_tags,
    features_measured,
    file_key,
    group_counts,
    group_key,
    index_vocabulary,
    manual_entry,
    modules_indexed,
    load_structure_vectors,
    rejection_entry,
    split_query,
    term_counts,
    undetermined_groups,
)
from g1patchhamster.modules.features import SHOWN_ONLY_WHEN_FOUND
from g1patchhamster.modules.similarity import cosine
from g1patchhamster.ui.empty_state import EmptyState
from g1patchhamster.ui.delegates import CategoryChipDelegate, NameFingerprintDelegate
from g1patchhamster import archivort, protection
from g1patchhamster.index import backup
from g1patchhamster.index.roots import (
    MAX_ROOTS,
    NOT_A_FOLDER,
    OVERLAPPING_ROOTS,
    TOO_MANY_ROOTS,
    FolderConflict,
    Root,
    check_new_label,
    overlaps,
    protected_paths,
    writable_roots,
)
from g1patchhamster.protection import WriteIntoProtectedFolder
from g1patchhamster.ui.export import (
    ExportIntoArchive,
    ExportReport,
    copy_plan,
    existing_names,
    plan_export,
)
from g1patchhamster.ui.browser import ColumnBrowser
from g1patchhamster.ui.legend import FingerprintLegend
from g1patchhamster.ui.root_dialog import bring_to_front, protected_elsewhere
from g1patchhamster.ui.settings import ROUTE_NME, Settings, default_export_folder
from g1patchhamster.ui.patch_table import PatchTableView
from g1patchhamster.ui.export_target_dialog import ExportTargetDialog
from g1patchhamster.ui.port_dialog import PortDialog, nme_ports_to_offer
from g1patchhamster.ui.settings_dialog import SettingsDialog, deleted_notice
from g1patchhamster.ui.preview import PreviewController
from g1patchhamster.ui import preview_state
from g1patchhamster.ui.rescan import (
    FIRST_READ,
    RECLASSIFY,
    REMOVED,
    UPDATE,
    RescanController,
    RunOutcome,
    read_folder_key,
)
from g1patchhamster.ui import shutdown
from g1patchhamster.ui import edits, folder_ask, orphans, undo
from g1patchhamster.ui import user_categories as own_categories
from g1patchhamster.ui.orphans import OrphanRow, OrphansDialog
from g1patchhamster.ui.user_categories import UserCategoriesDialog
from g1patchhamster.ui.wrapping_check import WrappingCheckBox
from g1patchhamster.ui.detail import (
    CONFIDENCE_DOTS,
    TARGET_CHECKED,
    TARGET_ROW,
    DetailPanel,
    mnemonic_safe,
)
from g1patchhamster.ui.cell_assign import CellAssign
from g1patchhamster.ui.model import (
    COL_AUTHOR,
    COL_CATEGORIES,
    COL_FORMAT,
    COL_NAME,
    COL_SELECT,
    PatchTableModel,
)
from g1patchhamster.ui.pills import PillButton, PillGrid, widest_rendering
from g1patchhamster.ui import widths as view_widths
from g1patchhamster.ui.safe_answer import make_safe
from g1patchhamster.ui import backup_flow

#: How many suggestions a similarity search offers. Measured lift is 2.5x
#: over a random draw, so this is a shortlist to listen through, not an
#: answer - a longer list would only dilute it.
SIMILAR_LIMIT = 50

#: How wide the divider between the three columns is drawn.
#:
#: Set here rather than in the stylesheet because the stylesheet cannot:
#: QSplitter sizes its handles from this property, and a `width` on
#: `QSplitter::handle` is ignored (see theme.py, where that line spent
#: weeks claiming 2px while 4px was drawn).
#:
#: 2, not the style's default 4. Measured 2026-08-14: the handle *widget*
#: stays 4px wide whatever this says - that is the grab area - and only
#: the painted band follows. So a thinner line costs nothing in
#: pointability and is simply less of a wall between three columns that
#: are meant to be read together.
SPLITTER_HANDLE_PX = 2

#: How the gap in front of the search box may be sized.
#:
#: **`Maximum`, not `Fixed`, since Aufgabe 371** (Auftrag Abschnitt 202.2
#: (13): the window must fit 1366 x 768). The gap is what puts the search
#: box on the divider, so it is as wide as the filter panel minus the brand
#: - and as long as it was `Fixed`, that width was part of the header's
#: minimum: the window could never be narrower than *panel + 812 px*
#: (Bericht 362, B.2 (c)), 1446 px with A3. `Maximum` lets the layout take
#: the gap down to nothing when the window is too narrow for it: the
#: search box then sits left of the divider instead of pushing the window
#: off the screen. Where the row has room the gap keeps its full width and
#: the box stays on the divider - measured at the default widths from 1280
#: to 2560 px (Bericht 371, Teil B.3). Where it has not, the search box
#: gives way first, down to `SEARCH_MIN_PX`, and only then the gap: at
#: 1366 px with an interface chosen the box sat 15 px left of the divider,
#: 58 px while connected (90'000 test rows, measured). It never grows past its width: `Maximum` has no grow flag,
#: so the stretch in the row stays where it was.
SEARCH_GAP_POLICY = QSizePolicy.Policy.Maximum

#: The least the search box gives way to, since Aufgabe 371 - 230 px up
#: to then. The other half of the same measure: with the pre-listen slot
#: box the program always has, 90'000 test rows and the connect button in
#: its widest states, the window could not get narrower than 1457 px once
#: an interface was chosen and 1504 px while connected, at a 320 px panel
#: (Bericht 371, Teil B.3). The shrinking gap alone left 1367 and 1414 px;
#: these 80 px bring it to 1287 and 1334. The German placeholder is 135 px
#: of text, the English one 167 px (measured), so at 150 px the English one
#: is cut; the box only gets this narrow when the row has no room - where
#: it has, it takes up to the 340 px cap first (see `_build_header`).
SEARCH_MIN_PX = 150

#: Between "PatchHamster" and "G1" in the header (Aufgabe 525, C1): one
#: space of the name's type, 5.97 px at 17pt (measured,
#: `doku/messung-aufgabe525/c1-schrift-rohausgabe.txt`). Two labels, since
#: colour and weight differ, so the space is a gap of the layout.
BRAND_WORD_GAP_PX = 6

#: Between the number and "von 35'892 Patches" (`_build_hit_bar`): the
#: header's spacing, where the two stood up to Aufgabe 528.
HIT_COUNT_GAP_PX = 9

#: How far into the right column the hit count and the export button above
#: it start (Aufgabe 530, B3 and Nachtrag N2): the detail panel's own left
#: margin, 12 px, so the three stand on one line.
RIGHT_COLUMN_INSET_PX = 12

#: The hit count's row above and below the count (Aufgabe 530, N1: a lower
#: row; 10 above and 0 below in 529).
HIT_BAR_MARGIN_Y_PX = 4

#: The header's margin above and below (Aufgabe 530, B2): the display's
#: 40 px in the middle of the 58, and the buttons at its bottom end with it.
HEADER_INNER_MARGIN_Y_PX = 9

#: The least width of the filter panel, where its browser needs less
#: (`MainWindow._fit_panel_floor`; the fixed minimum up to Aufgabe 500).
PANEL_LEAST = 300

#: Auftrag 17.3: the toggle for the patches without a category ("Auch
#: Patches ohne Kategorie zeigen"; "Patches ohne Kategorie mitanzeigen" up
#: to Aufgabe 446, "Nicht kategorisierte anzeigen" up to Aufgabe 434)
#: starts off. One constant
#: so the startup value and the reset button can never drift apart.
UNDETERMINED_DEFAULT = False

#: "Duplikate ausblenden" starts **on** (Auftrag 28) - since Aufgabe 494 a
#: setting of the dialog (`Settings.hide_duplicates`), where its default and
#: the reasons for it live: `settings.HIDE_DUPLICATES_DEFAULT`.

class _Part(NamedTuple):
    """One field of "Selbst zuordnen" as the window writes it (Aufgabe 565,
    F-8): its kind, the value as stored - the Oberkategorie, the tag after
    `edits.tag_value`, the author after `edits.author_value` -, how a hint
    in the notice strip names it, and the Begriff and Feinbegriff of a
    category, None for none."""

    kind: str
    value: str
    what: str
    begriff: str | None = None
    feinbegriff: str | None = None


def _sentence(text: str) -> str:
    """`text` with a capital first letter - "author “X” assigned …" begins
    an English notice (Aufgabe 565, `texts.EDIT_WHAT_AUTHOR`)."""
    return text[:1].upper() + text[1:]


def grouped(n: int) -> str:
    """50681 -> 50’681, or 50,681 in English - texts.grouped, the
    separator of the active language (Aufgabe 404). Module level rather
    than nested in _update_status, because the export messages count
    things too."""
    return texts.grouped(n)


def counted(key: str, n: int) -> str:
    """The text `key` for n things, or `key_ONE` for one: singular and
    plural as two texts (Aufgabe 354; Bericht 402, G.1 Frage 7)."""
    if n == 1:
        return getattr(texts, key + "_ONE")
    return getattr(texts, key).format(count=grouped(n))


def total_tooltip(readable: int, different: int) -> str:
    """The tooltip of the header's total: every readable file, the
    duplicates among them, the different patches they make - "Gesamt
    85’701 Dateien, davon 49’809 Duplikate – also 35’892 verschiedene
    Patches." (Aufgabe 498, B3 (1)); each number in its singular or
    plural."""
    return texts.HEADER_HITS_TOTAL_TOOLTIP.format(
        files=counted("HEADER_HITS_TOTAL_TOOLTIP_FILES", readable),
        duplicates=counted("HEADER_HITS_TOTAL_TOOLTIP_DUPLICATES", readable - different),
        patches=counted("HEADER_HITS_TOTAL_TOOLTIP_PATCHES", different),
    )


def reading_summary(
    outcome: RunOutcome, read: int, files: int, readable: int, different: int,
) -> str:
    """The message at the end of a run (Auftrag Abschnitt 210.4).

    `read` the files this run read, `files` every row of the index,
    `readable` the readable ones, `different` the distinct contents among
    them (raw_hash, as the header counts - Bericht 402, G.1 Frage 9). The
    three parts of the collection add up to `files`: different patches,
    duplicates (what "hide duplicates" hides), and "unreadable" - the last
    two only when there are any (Frage 1; Aufgabe 406, Entscheid G1-2).
    """
    stock = [counted("READ_DIFFERENT", different)]
    if readable > different:
        stock.append(counted("READ_DUPLICATES", readable - different))
    if files > readable:
        stock.append(texts.READ_UNREADABLE.format(count=grouped(files - readable)))
    if outcome.kind == RECLASSIFY:
        # Only the readable are classified; the pipeline skips the rest.
        return texts.READ_DONE_RECLASSIFY.format(files=counted("READ_FILES", readable))
    if outcome.kind == REMOVED:
        # Nothing read, so no number of files read (Entscheid G1-6); the
        # English text has a singular for one folder, the German one form.
        key = "READ_DONE_REMOVED_ONE" if outcome.removed == 1 else "READ_DONE_REMOVED"
        text = getattr(texts, key).format(stock=", ".join(stock))
    elif outcome.kind == FIRST_READ:
        # The index was empty, so every row came from this read: `files`
        # is what the progress counted to (Entscheid L2).
        text = texts.READ_DONE_FIRST.format(files=counted("READ_FILES", files), stock=", ".join(stock))
    else:
        text = texts.READ_DONE_UPDATE.format(files=counted("READ_FILES", read), stock=", ".join(stock))
    if outcome.new_version:
        text += " " + texts.READ_DONE_NEW_VERSION
    return text


#: Two more reasons a chosen folder cannot become an export target, next
#: to the ones `index/roots.py` raises. Keys of `texts.EXPORT_TARGET_REFUSED`
#: like those, and here rather than in `roots.py` because neither is a
#: rule of the list: one is the write guard's, the other the filesystem's.
INSIDE_PROTECTED = "inside_protected"
NOT_WRITABLE = "not_writable"


def _listed_entry(folder: Path, roots: tuple[Root, ...]) -> Root | None:
    """The entry whose folder *is* `folder`, or None. Compared resolved,
    as `overlaps` compares, so a symlink to a listed folder counts as the
    folder and not as a stranger overlapping it."""
    resolved = Path(folder).resolve()
    for root in roots:
        if Path(root.path).resolve() == resolved:
            return root
    return None


class _OnLayoutRequest(QObject):
    """Calls `callback` whenever the widget it watches is to be laid out
    anew - before it is: what the widget needs is then known again (Qt
    posts the request once a size hint below it changed). Swallows
    nothing."""

    def __init__(self, callback, parent: QObject):
        super().__init__(parent)
        self._callback = callback

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.LayoutRequest:
            self._callback()
        return False


#: Kind, button and topic of each sentence the preview controller reports,
#: by the name of its text (`PreviewController.failure`): Bericht 527, C3,
#: column "Art", and the buttons of Aufgabe 536, B6. The topic is what a
#: later success overcomes (`NoticeStrip.take_back`): a connection that
#: stands takes back what was said about connecting, a patch that arrived
#: what was said about sending. A name missing here - the raw text of an
#: error nobody named (M53) - is a failure without a button.
PREVIEW_NOTICES = {
    "PREVIEW_NO_SLOT_NAMES": (FAILURE, CONNECT, CONNECTION),          # M39
    "PREVIEW_HEARD_NO_ANSWER": (FAILURE, CONNECT, CONNECTION),        # M39, since 534
    "PREVIEW_NOT_CONFIRMED": (FAILURE, SEND_AGAIN, SENDING),          # M43
    "PREVIEW_NOT_ARRIVED_REASON": (FAILURE, SEND_AGAIN, SENDING),     # M44
    "PREVIEW_NOT_CONNECTED": (HINT, CONNECT, CONNECTION),             # M45
    "PREVIEW_UNREACHABLE": (FAILURE, CONNECT, CONNECTION),            # M46
    "PREVIEW_ALSA_FULL": (FAILURE, None, CONNECTION),                 # M47
    # Since Aufgabe 588 (F-1 of Bericht 581): no python-rtmidi. Without a
    # button, as PREVIEW_ALSA_FULL - a press cannot bring the package.
    "PREVIEW_NO_RTMIDI": (FAILURE, None, CONNECTION),
    # Since Aufgabe 621: the same on the Mac and under Windows, no supriya-midi.
    "PREVIEW_NO_SUPRIYA": (FAILURE, None, CONNECTION),
    # Since Aufgabe 630 (628 F-2 (a), 630 F-4 (a)): the interface is not in the
    # list. With "Connect": plugged back in, a click connects; still out, the
    # same click opens the port dialog (`_on_connect_clicked`).
    "PREVIEW_INTERFACE_MISSING": (FAILURE, CONNECT, CONNECTION),
    "PREVIEW_TIMEOUT": (FAILURE, CONNECT, CONNECTION),                # M48
    # Since Aufgabe 553 (F8 (a) and F7 (a) of Bericht 552): the time limit
    # while connecting, and a connection lost while no order ran.
    "PREVIEW_CONNECT_TIMEOUT": (FAILURE, CONNECT, CONNECTION),
    "PREVIEW_CONNECTION_LOST": (FAILURE, CONNECT, CONNECTION),
    "PREVIEW_REFUSED": (FAILURE, SEND_AGAIN, SENDING),                # M49
    "PREVIEW_FILE_MISSING": (FAILURE, None, SENDING),                 # M50
    "PREVIEW_UNPLAYABLE": (FAILURE, None, SENDING),
    "PREVIEW_UNKNOWN_MODULE": (FAILURE, None, SENDING),
    # Since Aufgabe 591 (S5): every refused module is a G1-Mods one.
    "PREVIEW_MODS_MODULE": (FAILURE, None, SENDING),
    "PREVIEW_DAMAGED": (FAILURE, None, SENDING),
    # "Verbinden" since Aufgabe 553 (F4 (a)), in place of the sentence's
    # "Dann auf „not connected“ klicken." (no button up to 552).
    "PREVIEW_NME_SILENT": (FAILURE, CONNECT, CONNECTION),             # M51
    "PREVIEW_NME_PORT_OFF": (FAILURE, CHOOSE_PORT, CONNECTION),
    # Since Aufgabe 539 (D2 of Bericht 538; the button of NO_SYNTH by F4):
    # what NME's events say before anything is sent. Topic SENDING, so a
    # patch that arrives afterwards takes them back.
    "PREVIEW_NME_NO_SYNTH": (FAILURE, SEND_AGAIN, SENDING),
    "PREVIEW_NME_MANY_SYNTHS": (HINT, CHOOSE_PORT, SENDING),
    "PREVIEW_NME_PORT_FORGOTTEN": (FAILURE, CHOOSE_PORT, SENDING),
    "PREVIEW_NME_BUSY": (HINT, SEND_AGAIN, SENDING),
    "PREVIEW_210_VIA_NME": (HINT, CHOOSE_PORT, SENDING),              # M52
    # Since Aufgabe 747 (S7, F-2 (a) of HALT 747): a patch with G1-Mods
    # modules not sent through NME - like PREVIEW_MODS_MODULE, no button.
    "PREVIEW_NME_MODS_NO_OS": (FAILURE, None, SENDING),
    "PREVIEW_NME_MODS_UNKNOWN_OS": (FAILURE, None, SENDING),
}


class MainWindow(QMainWindow):
    #: The filter the list was last set to (`_apply_filter`) - what
    #: `_hidden_without_category` widens, so the count below the hit count
    #: and the rows of the model speak of the same filter even while a
    #: widget has moved on (A37, Aufgabe 727). None until the first one.
    _shown_filter: Filter | None = None

    def __init__(self, rows: list[PatchRow], parent=None, db_path=None,
                 preview_target=None, settings=None, midi_backend=None,
                 vocabulary: Vocabulary | None = None, nme_target=None):
        super().__init__(parent)
        # First, before anything that could fail: `closeEvent` reads this,
        # and a window whose construction went wrong is exactly the one
        # somebody closes again straight away.
        self._shutdown_done = False
        # Injectable so tests write into a throwaway INI instead of the
        # settings of whoever runs the suite.
        self._settings = settings if settings is not None else Settings()
        # "Duplikate ausblenden" - a setting since Aufgabe 494 (V-1), read
        # once here and then changed through the settings dialog
        # (`set_hide_duplicates`). Not part of the filter panel, so neither
        # "Filter zurücksetzen" nor a rebuild touches it.
        self._hide_duplicates = self._settings.hide_duplicates()
        # "2.10-Patches ausblenden" (Aufgabe 759): a setting like the one
        # above, read once here and changed through the dialog
        # (`set_hide_210`); neither "Filter zurücksetzen" nor a rebuild
        # touches it.
        self._hide_210 = self._settings.hide_210()
        # Injected so tests and offscreen renders run without a G1 or a
        # running NME (Auftrag Abschnitt 8). None means "no preview" - the
        # window is fully usable without it.
        #
        # The target itself is kept as well (Aufgabe 219): the shutdown
        # step that used to end the button's probe child now ends the
        # held pre-listen server, and the server is the target's.
        self._preview_target = preview_target
        # The second way, through Animatek NME's bridge (Aufgabe 509, W14),
        # or None - then the port dialog shows no NME entry. Previews take
        # it when the port dialog chose it (`Settings.preview_route`);
        # `_preview_target` stays the MIDI way, whose server the shutdown
        # ends whichever way is chosen.
        self._nme_target = nme_target if preview_target is not None else None
        self._preview = (
            PreviewController(self._chosen_target(), parent=self)
            if preview_target is not None else None
        )
        # Only needed to load the structural vectors on demand; the window
        # works fully without it, minus the similarity search.
        self._db_path = db_path
        self._vectors: dict[int, dict[str, float]] | None = None
        # The vocabulary of the index (Etappe I, Aufgabe 489): the eleven
        # and "Eigene Kategorien" with the user's own categories, read
        # with the rows (`ui/data.index_vocabulary`, cli/gui.py). The
        # browser, the detail panel, the counting and every check before a
        # category by hand is written take this one - with the fixed one
        # alone an own category was refused (Bericht 488, B8). Without an
        # index: the twelfth row with no own category, as in a new index.
        self._vocabulary = (vocabulary if vocabulary is not None
                            else VOCABULARY.with_user_categories(()))
        # Why the reference table in the package cannot be used, once a
        # start has said so (Aufgabe 401) - None while it can. Kept on the
        # window, not on the strip: a language switch builds the strip anew.
        self._reference_damage: str | None = None
        self.setWindowTitle(texts.WINDOW_TITLE)
        # On the window, not the application, for the same reason as the
        # stylesheet below: a MainWindow built by a test or the screenshot
        # script should be the whole program, not most of it. On X11 this
        # is what fills _NET_WM_ICON, which is where the titlebar, the task
        # list and Alt-Tab all read from.
        self.setWindowIcon(app_icon())
        self.resize(1180, 720)
        # Set on the window rather than the application so that a bare
        # MainWindow - as tests and the screenshot script build it - is
        # themed too, with no app-level setup to remember.
        self.setStyleSheet(theme.stylesheet())
        # Same reasoning for Qt's own dialogs: cli/gui.py installs the
        # translator at startup, but a window built directly - by a test,
        # by the screenshot script - would otherwise open a file dialog in
        # whatever language the last install left behind.
        application = QApplication.instance()
        if application is not None:
            qt_language.install(application, texts.language())
            # "Tooltips anzeigen" (Aufgabe 757), for the same reason:
            # cli/gui.py sets it at startup, a window built directly follows
            # its own settings.
            tooltip_switch.install(application, self._settings.show_tooltips())

        self._model = PatchTableModel(rows)
        # "Gilt für" and the one button of the detail panel follow the ticks
        # (Aufgabe 491, M-3; Aufgabe 565). Here, once: the model outlives every rebuild
        # of the panel, and the slot asks for the panel of the moment.
        self._model.selection_changed.connect(self._on_ticks_changed)
        # The most the export button can ever be asked to count. Kept from
        # the full list rather than read off the model later, which filters.
        self._row_total = len(rows)
        # The folders with at least one row in the index, readable or not -
        # what a run asks to tell a folder never read from one it keeps
        # (`unread` in ui/rescan.py). The settings dialog frees "Refresh
        # now" for a listed read folder without any (Aufgabe 415; Bericht
        # 414, G.1 Frage 3, "a"). From the rows as they came, not from the
        # model, which holds the readable ones only. Counted since Aufgabe
        # 416: a folder with unreadable files only says how many.
        self._rows_per_label = Counter(row.collection for row in rows)

        # Injected for the same reason as `preview_target` above, and with
        # a sharper edge: the default is the machine's real ALSA
        # sequencer, so a suite that could not replace it would enumerate
        # whatever hardware the person running it has plugged in. It is
        # `None` here and not `RtMidiBackend()`: building one imports
        # `rtmidi`, and a start that does that costs the module import on
        # every machine including the ones with no MIDI stack at all.
        # Built at the moment the dialog opens instead - see
        # `_output_ports`.
        self._midi_backend = midi_backend

        # **Built here rather than in `_build_header`** (Aufgabe 171).
        # `_build_central` has three callers - `__init__`,
        # `change_language` and `_on_own_patches_read` - and every one of
        # them replaces the central widget. Measured on 2026-08-31
        # (`doku/messung-aufgabe171`): `setCentralWidget` disposes of the
        # old one with `deleteLater`, and a widget still inside it is
        # destroyed with it. A button built in the header would therefore
        # forget its state and go back to grey every time the language
        # changed or the own folder finished reading. Built once and only
        # hung up by `_build_header`, it keeps its port, its firmware and
        # its colour across all three.
        #
        # **Why that is safe**, and it is an ordering and not a hope:
        # `_build_central` puts the new header into the new central widget
        # *before* it calls `setCentralWidget`, so the button has already
        # left the old header by the time the old header is thrown away.
        self._connect = ConnectButton()
        # The right click, over the same mechanism the patch table already
        # uses (`_build_table`, `CustomContextMenu`) - one way of doing
        # this in the file rather than two. The alternative,
        # `contextMenuEvent`, would need a subclass of `ConnectButton`,
        # and Aufgabe 171 must not touch that file: a subclass declared
        # here to catch one event would be a second widget class carrying
        # the first one's name.
        self._connect.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self._connect.customContextMenuRequested.connect(
            self._on_connect_context_menu)
        # The arrow ▾ in the button, and F4 / Alt+Down (Aufgabe 554): the
        # same dialog as the right click, which stays.
        self._connect.port_requested.connect(self._on_connect_arrow)
        # The left click. The button's own `clicked` handler refuses
        # silently when no port is set - so this slot only has to answer
        # the other half of the question and open the dialog.
        self._connect.clicked.connect(self._on_connect_clicked)
        # The two requests a press can make (Aufgabe 219, E1/E2): the
        # button only asks; the work runs on the preview worker thread.
        self._connect.connect_requested.connect(self._on_connect_requested)
        self._connect.disconnect_requested.connect(
            self._on_disconnect_requested)
        # The slot Auftrag 126.2 reserved: the courtesy half of "ohne
        # Verbindung kein Vorhoeren" hangs on the state (Aufgabe 219, C2).
        self._connect.state_changed.connect(self._on_connect_state)
        # The G1 panel beside the button (Aufgabe 528): built with every
        # header by `_build_header`, None until then and in a window
        # without a preview controller. Line 2 of its display follows the
        # button's face - state, port and firmware.
        self._g1_display: G1Display | None = None
        self._slot_buttons: SlotButtons | None = None
        self._connect.face_changed.connect(self._show_g1_display)
        # The tooltip follows the face, not only the state (Aufgabe 553): a
        # port chosen or dropped changes `disconnected` to `connect` and back
        # while the state stays `no-port`.
        self._connect.face_changed.connect(self._show_connect_tooltip)

        # Rückgängig for hand-made corrections (Auftrag Abschnitt 196,
        # Entscheid 4): every change since the program started, in memory
        # only - a new window, like a new start, begins with none. Strg+Z
        # is the key of the entry "Rückgängig" in the menu "Bearbeiten"
        # (`_build_menus`; a QShortcut of the window until Aufgabe 450).
        # Inside a text field Strg+Z stays the field's own: Qt gives the
        # key to the focused QLineEdit first.
        self._history = undo.History()
        # Before `_build_central`, which names the menus.
        self._build_menus()

        # The widths the user dragged (Auftrag Abschnitt 198.3 N12), or
        # None while the default rules (`ui/widths.py`). Held here and not
        # read back off the widgets, because `_build_central` throws the
        # widgets away - that was the defect of Auftrag Abschnitt 198.4:
        # every language switch and every finished folder read put the
        # panel and the columns back to 320 | 190 | 130.
        self._widths = self._settings.view_widths()
        # True while this file sets widths itself, so the signals that
        # report a drag can tell the two apart (`sectionResized` fires for
        # `setColumnWidth` too).
        self._applying_widths = False
        # A drag reports every pixel; the settings file is written once it
        # has settled, and on the way out (`shutdown`) if still pending.
        self._widths_save = QTimer(self)
        self._widths_save.setSingleShot(True)
        self._widths_save.setInterval(500)
        self._widths_save.timeout.connect(self._save_widths)

        # True from the moment a first read begins until its rows arrive or
        # it fails (Aufgabe 406, B6): the middle and the Merkmale box then
        # say that the folders are being read, instead of inviting the user
        # to read them. Held here, because a rebuild in between - a
        # language switch - has to say the same.
        self._first_read_running = False
        # The read folders the last run that ended without failing had
        # read, or found read and unchanged (RescanController.read_folders;
        # Aufgabe 413, Befund B33). With no rows, a read folder in here was
        # read and holds no file, one not in here is not read yet. Empty
        # until a run ends: before it, nothing in this window was read.
        self._folders_read: frozenset[tuple[str, str]] = frozenset()
        self._features_hint: QLabel | None = None
        # A run is under way, and what is wanted after it - `_start_run`.
        # Before `_build_central`: the detail panel it builds is told
        # whether the ways of assigning by hand are open
        # (`DetailPanel.set_busy`).
        self._run_active = False
        self._run_wanted: tuple[bool, bool] | None = None
        # The sentence a way refused during a run said (`_refuse_in_run`):
        # said again behind every progress sentence of that run, which
        # would write over it within a tenth of a second.
        self._refused_in_run: str | None = None
        # The run's own last sentence in the strip (`_run_notice`).
        self._run_said: str | None = None
        # The row last sent and the slot it went to, for "Noch einmal
        # senden" (Aufgabe 536, B6), and the name the last patch arrived
        # under, for line 1 of the display (B4).
        self._sent: tuple[PatchRow, int] | None = None
        self._arrived_name = ""
        # The step of the connect under way, 1 or 2, for line 2 of the
        # display (B4); 0 where none is known.
        self._connect_step = 0

        self._build_central()

        # **After the button exists, and before anything can be pressed.**
        # It never probes - Auftraggeber, 2026-08-31: the button starts
        # grey whatever is remembered, and the first check is the user's.
        #
        # **The real list, and read exactly once** (Aufgabe 179, B2). Up
        # to 178 an empty tuple went in here, which made every remembered
        # name fall on `port-not-found` and left `set_port` unreachable
        # from `__init__` - so a name the user had chosen was forgotten at
        # every start. `_output_ports()` is called once, on this line, and
        # its result is passed on; it is not called per widget and not per
        # branch. **This costs one ALSA client at startup**, which the
        # rule of Aufgabe 171 spent only on opening the dialog - the
        # Auftraggeber weighed that against a forgotten choice and decided
        # for the list (2026-09-01). Since Aufgabe 424 only for as long as
        # the listing takes (`ports._release`); up to 423 it stayed taken
        # until the window closed.
        self._apply_remembered_port(self._output_ports())

        if self._preview is not None:
            # **Sending and the steps of a connect are the display's since
            # Aufgabe 536** (B4, F-8 (a)): `started` and `notice` - "wird
            # gesendet", "noch nicht bestätigt", "(1/2)", "(2/2)" - no longer
            # reach the strip, nor does `loaded`'s "liegt im Anhör-Slot";
            # the display says them from the light and the button.
            self._preview.loaded.connect(self._on_preview_loaded)
            self._preview.failed.connect(self._on_preview_failed)
            self._preview.notice.connect(self._on_preview_step)
            self._preview.slots_known.connect(self._on_slots_known)
            self._preview.slot_changed.connect(self._on_preview_slot)
            # The connect life (Aufgabe 219): the button mirrors the
            # client through these four.
            self._preview.connected.connect(self._on_server_connected)
            self._preview.connect_failed.connect(
                self._on_server_connect_failed)
            self._preview.disconnected.connect(self._on_server_disconnected)
            self._preview.connection_gone.connect(self._on_server_gone)
            # The light at the headphones and the lock (Aufgabe 508), and
            # the window's own connect after a given-up request, which
            # paints `checking…` as a press does.
            self._preview.light_changed.connect(self._on_preview_light)
            self._preview.reconnecting.connect(self._connect.show_checking)
            # **No startup ask any more** (Aufgabe 219, C4). Up to 218 a
            # `refresh_slots()` here started the server and paid the 3 to
            # 9.6 s detection with a remembered port - at window start,
            # with no user action. The Auftraggeber's promise of
            # 2026-08-31, "in no case is anything checked at startup",
            # is only whole without it: the slot names now come after
            # `connected`, and until then the boxes say "unbekannt",
            # which they already can.

        # No status bar: its only content was the hit count, which now sits
        # in the header where it is actually noticed (Auftrag 18.2).
        #
        # Apply the filter once rather than only updating the count: the
        # model starts holding every row, so any default that is not "show
        # everything" would otherwise take effect only after the user
        # touched some other control. Caught when Auftrag 17.3 turned the
        # undetermined toggle off and the 11282 undetermined patches stayed
        # on screen anyway.
        #
        # Rows an edit took out of the list "ohne Kategorie", kept listed
        # until the next change of the filter (decision F-5 of 2026-10-28,
        # Aufgabe 567; `_apply_filter`), by file_id - and since Aufgabe 601
        # (E3) what Enter in the frame at the cell changed, under every
        # filter - since Aufgabe 602 (E3) also what a change on the right
        # changed (`_hold_row`).
        self._kept: set[int] = set()
        #: The frame at the cell "ohne Kategorie" while it is open
        #: (`_open_cell_assign`).
        self._cell_assign: CellAssign | None = None
        self._apply_filter()

        # A sentence to be said again when the run under way has ended
        # (`delete_own_in_folder`): the run it comes just before writes
        # over the notice strip.
        self._say_after_run: str | None = None
        # The read folders of the list as the last run was started for, or
        # as the window found them: a change in the settings dialog that
        # changes them is read at once (`_read_what_changed`).
        self._read_listed = self._read_keys()

        # Last, and off the drawing thread: the window is already usable
        # by the time this begins, and it only costs anything when the own
        # folder actually changed (see ui/rescan.py).
        self._start_run()

    def _build_menus(self) -> None:
        """The menu bar: Datei, Bearbeiten, Hilfe (Aufgabe 450; decisions
        of 2026-10-13 on Bericht 449, Teil E, Frage 10 (a) and 11 (a)). It
        stands in the place of the gear that opened the settings from the
        right end of the header.

        Built once and named by `_name_menus`: the bar is the window's and
        not part of the central widget, so a language switch does not
        rebuild it.

        **Strg+Z is the entry's, and no QShortcut beside it.** Until
        Aufgabe 450 a QShortcut of the window carried the key. Two things
        with one key cancel each other out - Qt reports the key as
        ambiguous and runs neither (measured, Bericht 449, B11) - so the
        entry took the key over. The field with the keyboard still comes
        first: in the search field and in the tag field Strg+Z takes back
        typing, as before.

        **Every entry with a key is an action of the window as well**
        (`addAction`; Bericht 449, Setzung S14): where a desktop shows the
        bar as a global menu, it is not in this window, and the keys must
        not depend on where it is. The bar is not forced into the window.

        No style of its own in ui/theme.py (Setzung S11).
        """
        bar = self.menuBar()
        self._menu_file = bar.addMenu("")
        self._menu_edit = bar.addMenu("")
        self._menu_help = bar.addMenu("")

        def entry(menu, slot, key=None) -> QAction:
            action = QAction(self)
            if key is not None:
                action.setShortcut(QKeySequence(key))
                self.addAction(action)
            action.triggered.connect(slot)
            menu.addAction(action)
            return action

        # "Sicherung erstellen…" and "Sicherung zurückspielen…" (Aufgabe
        # 575; decisions of 2026-10-29 on Bericht 573), a separator, then
        # "Beenden". No key (C6): no everyday way, and a slip at the second
        # would weigh heavily. Grey while a run reads the folders, with a
        # tooltip (C13 (a), `_backup_follow`) - which a menu shows only when
        # told to.
        self._backup_create_action = entry(self._menu_file, self.create_backup)
        self._backup_restore_action = entry(self._menu_file, self.restore_backup)
        self._menu_file.addSeparator()
        self._menu_file.setToolTipsVisible(True)
        self._quit_action = entry(self._menu_file, self._quit, "Ctrl+Q")
        # Always to be chosen, and without a step it does nothing - as
        # Strg+Z always did (Setzung S12).
        self._undo_action = entry(self._menu_edit, self.undo_last_edit,
                                  QKeySequence.StandardKey.Undo)
        # The list of what the user assigned and that stands without its
        # file (Aufgabe 451; decision of 2026-10-14 on Bericht 449, Frage 1
        # (a)), between two separators as Bericht 449, C.2 has it. No key:
        # it is no everyday way.
        self._menu_edit.addSeparator()
        # The window of the own categories (Etappe I, Aufgabe 490; decision
        # (3) of 2026-10-17 on Bericht 488, P-b): beside the other list of
        # what the user made, between the same separators. No key either.
        self._user_categories_action = entry(self._menu_edit, self.open_user_categories)
        self._orphans_action = entry(self._menu_edit, self.open_orphans)
        self._menu_edit.addSeparator()
        self._settings_action = entry(self._menu_edit, self.open_settings, "Ctrl+,")
        # The manual on GitHub, before "About" (Aufgabe 652; decision 650
        # F-1 (a)). No key.
        self._manual_action = entry(self._menu_help, self.open_manual)
        self._about_action = entry(self._menu_help, self.open_about)

    def _name_menus(self) -> None:
        """The titles and entries of the menu bar, from the active
        language - at the start and after every switch."""
        self._menu_file.setTitle(texts.MENU_FILE)
        self._menu_edit.setTitle(texts.MENU_EDIT)
        self._menu_help.setTitle(texts.MENU_HELP)
        self._backup_create_action.setText(texts.MENU_BACKUP_CREATE)
        self._backup_restore_action.setText(texts.MENU_BACKUP_RESTORE)
        self._backup_follow()
        self._quit_action.setText(texts.MENU_QUIT)
        self._undo_action.setText(texts.MENU_UNDO)
        self._user_categories_action.setText(texts.USER_CATEGORIES_MENU)
        self._orphans_action.setText(texts.ORPHANS_MENU)
        self._settings_action.setText(texts.MENU_SETTINGS)
        self._manual_action.setText(texts.MENU_MANUAL)
        self._about_action.setText(texts.MENU_ABOUT)

    def _quit(self) -> None:
        """"Beenden": the way of the cross in the window frame. `close()`
        sends the window its close event, so `closeEvent` and `shutdown`
        run - the same wait, the same message, and no question, as there
        is none at the cross either. Not `QApplication.quit()`, which
        `cli/gui.py` says appears nowhere."""
        self.close()

    def _build_central(self) -> None:
        """Everything made of words, built from the active language.

        Split out of __init__ so a language switch can run it again. The
        model is deliberately NOT rebuilt: it holds the rows and the export
        ticks, and those have nothing to do with what language the labels
        are in.
        """
        rows = self._model.all_rows
        self.setWindowTitle(texts.WINDOW_TITLE)
        self._name_menus()

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(SPLITTER_HANDLE_PX)
        self._splitter = splitter
        splitter.addWidget(self._build_filter_panel(rows))
        # The table and the invitation share one slot: exactly one of them
        # has anything to say, and stacking them keeps the splitter's three
        # columns three rather than growing a fourth that is usually empty.
        self._middle = QStackedWidget()
        self._middle.addWidget(self._build_table())
        self._empty_state = EmptyState()
        self._empty_state.settings_requested.connect(self.open_settings)
        self._middle.addWidget(self._empty_state)
        # **The notice strip above the list, in the list's column** (Aufgabe
        # 536, B1; F-5 (b) of 2026-10-24): it is as wide as the column and
        # moves with it when the dividers are dragged. Up to 535 it spanned
        # the window under the header. Below it the line of the similarity
        # search (F-10 (a) and the answer of 2026-10-24 to Aufgabe 536),
        # then the list.
        middle_column = QWidget()
        middle_column.setObjectName("middleColumn")
        middle_stack = QVBoxLayout(middle_column)
        middle_stack.setContentsMargins(0, 0, 0, 0)
        middle_stack.setSpacing(0)
        middle_stack.addWidget(self._build_similar_banner())
        middle_stack.addWidget(self._build_ranking_line())
        middle_stack.addWidget(self._middle, 1)
        self._middle_column = middle_column
        splitter.addWidget(middle_column)
        # The tag drop-down offers what the tag pills show, in their
        # order (`_sync_filter_panel` keeps it so). The two category
        # drop-downs take the vocabulary and need nothing from the rows.
        self._detail = DetailPanel(vocabulary=self._vocabulary, tags=list(self._tag_pills),
                                   checked_count=self._checked_count,
                                   carried=self._carried_by_hand)
        # The author field suggests the authors of the rows (Aufgabe 464).
        self._detail.set_authors(author_names(rows))
        self._detail.similar_requested.connect(self._show_similar)
        self._detail.path_copy_requested.connect(self._copy_path)
        self._detail.folder_open_requested.connect(self._open_folder)
        self._detail.category_added.connect(self._on_category_added)
        self._detail.category_removed.connect(self._on_category_removed)
        self._detail.category_rejected.connect(self._on_category_rejected)
        self._detail.category_unrejected.connect(self._on_category_unrejected)
        self._detail.tag_added.connect(self._on_tag_added)
        self._detail.tag_removed.connect(self._on_tag_removed)
        self._detail.author_set.connect(self._on_author_set)
        self._detail.author_removed.connect(self._on_author_removed)
        self._detail.notice.connect(self._show_notice)
        self._detail.user_category_requested.connect(self._on_user_category_requested)
        self._detail.checked_category_requested.connect(self._on_checked_category)
        self._detail.checked_tag_requested.connect(self._on_checked_tag)
        self._detail.checked_author_requested.connect(self._on_checked_author)
        self._detail.assign_requested.connect(self._on_assign_many)
        # A run's rows arrive in a rebuild while it is still under way
        # (`_on_own_patches_read`, `_run_over` after it).
        self._detail.set_busy(self._run_active)
        # In a scroll area, because a busy patch does not fit. Measured on
        # DisjunctionPercussionWithFunKnobs: the panel needs 742px and has
        # 654, and Qt answers that by squeezing labels below the height
        # they asked for - the properties label got 67px for 136px of text
        # and lost half its lines with no sign that anything was missing.
        # Nothing here elides or scrolls of its own accord, so the text was
        # simply gone.
        self._detail_scroll = QScrollArea()
        self._detail_scroll.setObjectName("detailScroll")
        self._detail_scroll.setWidget(self._detail)
        # Resizable, or the panel keeps its own width and the text stops
        # wrapping to the column.
        self._detail_scroll.setWidgetResizable(True)
        self._detail_scroll.setFrameShape(QFrame.Shape.NoFrame)
        # Vertically only: every label here already wraps, so a horizontal
        # bar would mean something is laid out wrongly, not that the reader
        # needs to scroll.
        self._detail_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        # Its floor (Nachtrag zu Aufgabe 371): below 320 px its contents are
        # cut - they scroll only vertically - and before this the splitter
        # squeezed it to 63 px at the smallest window (measured). Also the
        # least a drag can make of it.
        self._detail_scroll.setMinimumWidth(view_widths.FLOOR.detail)
        # The hit count above it (Aufgabe 529, B8), the two as the right
        # column.
        detail_column = QWidget()
        detail_column.setObjectName("detailColumn")
        stack = QVBoxLayout(detail_column)
        stack.setContentsMargins(0, 0, 0, 0)
        stack.setSpacing(0)
        stack.addWidget(self._build_hit_bar())
        stack.addWidget(self._build_hidden_line())
        stack.addWidget(self._build_hidden_210_line())
        stack.addWidget(self._detail_scroll, 1)
        splitter.addWidget(detail_column)
        # **Not collapsible since Aufgabe 529** (decision of 2026-10-23 on
        # C2): Qt lets a drag shut any column of a splitter, and the right
        # one shut to 0 px and stayed shut until the next resize (measured,
        # Bericht 529) - with the hit count in it since then. Its floor
        # holds instead, the 320 px above.
        splitter.setCollapsible(2, False)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        # The widths the user dragged, or the default for this window
        # width - no longer a fixed `setSizes([300, 560, 320])`, which put
        # every rebuild back to the start (Auftrag Abschnitt 198.4).
        self._apply_widths()
        # **A lambda on purpose, not the bound method** (measured, Bericht
        # 371). Its closure holds `self`, and the connection holds the
        # closure, so every MainWindow lives until the process ends - which
        # is how it has always been: the lambda that stood here before
        # (`lambda *_: self._align_search_with_divider()`) did the same.
        # Connected as a bound method, a window became collectable, and the
        # suite crashed: the cyclic garbage collector ran inside a rescan
        # worker thread and destroyed a window's widgets there (segfault in
        # `QAbstractItemView`'s destructor, after
        # `test_refreshing_uses_the_folder_chosen_a_moment_ago`). Changing
        # how long a window lives is not this change's business.
        splitter.splitterMoved.connect(lambda *args: self._on_widths_dragged(*args))

        central = QWidget()
        column = QVBoxLayout(central)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self._build_header())
        column.addWidget(self._build_reference_warning(central))
        column.addWidget(splitter, 1)

        self.setCentralWidget(central)
        # The search box lines up with the divider between the filter panel
        # and the list (Auftrag 12). Followed rather than computed once:
        # the divider moves whenever the user drags it, and
        # `_on_widths_dragged`, connected above, re-aligns it each time.
        self._align_search_with_divider()
        # **And once more with finished geometry** (Aufgabe 373, S1). The
        # call above finds none: `setCentralWidget` shows the new widget
        # only through a queued call, so the new header still has its
        # search box at x 0 and the call bails out. At the first build
        # `showEvent` makes up for it; on a rebuild in a window already on
        # screen - a language switch, a finished folder read - nothing did,
        # and the box sat at its 10 px starting gap until the next resize
        # (Bericht 371, W5: 642 -> 242 px at A3). Queued after the show, so
        # the header and the splitter have been laid out by then.
        if self.isVisible():
            QTimer.singleShot(0, self._align_search_with_divider)
        self._show_empty_state_if_needed()
        # Only now, with the header inside the window, does the button
        # inherit the window's stylesheet - and only then does its sizeHint
        # include the QSS padding. Measured a header-build too early, the
        # reservation came out 12px short of what the widest wording needs.
        self._reserve_export_width()

    # --- construction -------------------------------------------------

    def resizeEvent(self, event) -> None:
        """Keep the search box on the divider while the window changes size.

        The splitter re-distributes its columns on every resize without
        emitting `splitterMoved` - that signal is for dragging - so the
        alignment has to be renewed here as well or it holds only until
        the window is first stretched.
        """
        super().resizeEvent(event)
        # The widths follow the window at every resize (Nachtrag zu Aufgabe
        # 371): the default does, because the program opens at 1180 px and
        # is maximised a moment later and A3 belongs to the maximised size;
        # and the dragged widths do, because they are *wished* widths that
        # give way when the window is too narrow for them and come back
        # when it is wide enough again. Nothing here is saved.
        self._apply_widths()
        self._align_search_with_divider()

    # --- widths (Auftrag Abschnitt 198.3 N11, N12; 202.2 (13)) ---------

    def _apply_widths(self, pinned: frozenset[str] = frozenset()) -> None:
        """Put the widths to show on the widgets: the wished ones (dragged,
        or the default for this window width), given way where the window
        is too narrow for them (`ui/widths.py`, `fit`).

        Only the panel and the detail get a number in the splitter; the
        list is its stretched column and takes what is left, as the
        categories column does inside the list. **Never changes
        `self._widths`** - the wish stays what the user dragged, so a wider
        window gives it back, and nothing the program adjusts is saved.
        """
        splitter = getattr(self, "_splitter", None)
        table = getattr(self, "_table", None)
        if splitter is None or table is None:
            return
        space = self._splitter_space()
        shown = view_widths.fit(space, self._wished_widths(), *self._list_needs(),
                                pinned=pinned, categories_soft=self._categories_soft(),
                                panel_floor=self._panel_floor())
        self._applying_widths = True
        try:
            splitter.setSizes([shown.panel, max(1, space - shown.panel - shown.detail),
                               shown.detail])
            table.setColumnWidth(COL_NAME, shown.name)
            table.setColumnWidth(COL_AUTHOR, shown.author)
        finally:
            self._applying_widths = False

    def _categories_soft(self) -> int:
        """The categories column's soft limit (Teil I.3): only for widths
        the user dragged; the default keeps the hard floor alone."""
        return (view_widths.CATEGORIES_SOFT if self._widths is not None
                else view_widths.CATEGORIES_FLOOR)

    def _wished_widths(self) -> view_widths.Widths:
        return self._widths or view_widths.default_widths(self.width())

    def _splitter_space(self) -> int:
        """What the three columns share: the window's width less the two
        dividers (the splitter spans the window, margins 0)."""
        return max(0, self.width() - 2 * self._splitter.handleWidth())

    def _list_needs(self) -> tuple[int, int]:
        """(what the list spends besides Name, Autor and Kategorien; the
        least the list itself may be).

        The first is the tick and Format columns, the frame and room for
        the vertical scrollbar whether it shows or not - reserving it
        always costs Kategorien a few pixels and never lets a sideways
        scrollbar in. The second is the larger of the list's own minimum
        (500 px, measured) and what its columns need at their floors, which
        is also put on the list as its minimum: then the window cannot get
        narrower than a list holding every column.
        """
        table = self._table
        header = table.horizontalHeader()
        fixed = (2 * table.frameWidth()
                 + table.verticalScrollBar().sizeHint().width()
                 + table.columnWidth(COL_SELECT)
                 + max(table.columnWidth(COL_FORMAT), header.sectionSizeHint(COL_FORMAT)))
        columns_floor = (fixed + view_widths.FLOOR.name + view_widths.FLOOR.author
                         + view_widths.CATEGORIES_FLOOR)
        # An explicit minimum replaces the widget's own hint for the
        # splitter, so it has to carry both.
        floor = max(columns_floor, self._middle.minimumSizeHint().width())
        if self._middle.minimumWidth() != floor:
            self._middle.setMinimumWidth(floor)
        return fixed, floor

    def _on_widths_dragged(self, _pos=None, index=None) -> None:
        """The user moved a divider: the dragged part gets a new wish.

        Only that part - the others keep theirs, and nothing the program
        gave way on becomes a wish (Nachtrag zu Aufgabe 371, H.3). The
        splitter is not touched while it is being dragged; only Name and
        Autor give way if the list the drag left is too narrow for them.
        """
        self._align_search_with_divider()
        if self._applying_widths:
            return
        sizes = self._splitter.sizes()
        part = "detail" if index == 2 else "panel"
        self._widths = view_widths.changed(self._wished_widths(),
                               **{part: sizes[2] if part == "detail" else sizes[0]})
        fixed, _floor = self._list_needs()
        shown = view_widths.fit(sizes[0] + sizes[1] + sizes[2], self._widths, fixed,
                                sizes[1], pinned=frozenset({"panel", "detail"}),
                                categories_soft=self._categories_soft(),
                                panel_floor=self._panel_floor())
        self._applying_widths = True
        try:
            self._table.setColumnWidth(COL_NAME, shown.name)
            self._table.setColumnWidth(COL_AUTHOR, shown.author)
        finally:
            self._applying_widths = False
        self._widths_save.start()

    def _on_section_resized(self, index: int, _old: int, new: int) -> None:
        # Only the two Interactive columns can be dragged; the stretched
        # and the content-sized ones report every window resize too.
        if self._applying_widths or index not in (COL_NAME, COL_AUTHOR):
            return
        part = "name" if index == COL_NAME else "author"
        self._widths = view_widths.changed(self._wished_widths(), **{part: new})
        # The dragged column gives way last; panel, detail and the other
        # column first, so the list still holds every column.
        self._apply_widths(pinned=frozenset({part}))
        self._widths_save.start()

    def _save_widths(self) -> None:
        self._widths_save.stop()
        if self._widths is not None:
            self._settings.set_view_widths(self._widths)

    def reset_widths(self) -> None:
        """"Zurücksetzen auf Vorgabe" (N12): forget the dragged widths and
        follow the default again - A3 at 1920 px."""
        self._widths_save.stop()
        self._widths = None
        self._settings.clear_view_widths()
        self._apply_widths()
        self._align_search_with_divider()

    def _build_header_menu(self) -> QMenu:
        """The list header's context menu - where "Zurücksetzen auf
        Vorgabe" sits (Aufgabe 371, a proposal). Returned unshown, like
        `_build_context_menu`, so a test can trigger the entry headless."""
        menu = QMenu(self._table)
        reset = menu.addAction(texts.VIEW_RESET_WIDTHS)
        reset.setObjectName("resetWidths")
        reset.triggered.connect(self.reset_widths)
        return menu

    def _on_header_context_menu(self, point) -> None:
        header = self._table.horizontalHeader()
        self._build_header_menu().exec(header.mapToGlobal(point))

    def showEvent(self, event) -> None:
        """And once more after the window is on screen.

        Needed because the alignment reads the laid-out geometry, and
        neither of the two calls before this one has any: `resize()` fires
        `resizeEvent` before the first layout pass, and the call at the end
        of `_build_central` runs before there is a window at all. Both bail
        out on the empty geometry they find, correctly - which left the
        first *usable* moment unclaimed until this was added, and the box
        sat at its 10px starting gap for the whole session.

        Deferred by a zero timer rather than run inline: at showEvent time
        the layout has been requested but not performed, so reading it here
        directly would find the same empty numbers again.
        """
        super().showEvent(event)
        QTimer.singleShot(0, self._align_search_with_divider)

    def closeEvent(self, event) -> None:
        """The ordered end - see `ui/shutdown.py` for what it covers.

        **The close is always accepted, even when the wait ran out.**
        Refusing it would produce the exact failure this was built to
        prevent: a window that will not go away when its cross is clicked.
        Somebody at a desk has no `py-spy` and no process list; leaving
        them with an unclosable window because the tidying up is stuck
        would be worse than the stuck tidying up.
        """
        self.shutdown()
        super().closeEvent(event)

    def shutdown(self) -> tuple[str, ...]:
        """Stop the background work and wait for it. Says what would not stop.

        **Idempotent on purpose.** Two paths lead here - `closeEvent` and
        the `aboutToQuit` in `cli/gui.py` - and the ordinary close takes
        both of them one after the other. Waiting twice would double every
        shutdown that had anything to wait for, and reporting twice would
        show the same warning again to somebody who has just dismissed it.
        """
        if self._shutdown_done:
            return ()
        self._shutdown_done = True
        # The display's dimming timer (Aufgabe 530, B6): nothing is left to
        # dim once the window goes.
        if self._g1_display is not None:
            self._g1_display.stop()
        # A drag in the last half second before closing would otherwise be
        # lost with the timer that was about to write it.
        if self._widths_save.isActive():
            self._save_widths()
        # The `connect` step ends the held pre-listen server (Aufgabe
        # 219; up to 218 it ended the button's probe child, which no
        # longer exists). Handed over only where the target has the
        # handle - the fake NME and the socket client hold no server -
        # with the same `hasattr` restraint `ui/preview.py` uses for the
        # hooks. It goes after the pool waits, so the ordinary close
        # finds the server between orders and the EOF reaches it there.
        target = self._preview_target
        closer = target if hasattr(target, "stop_and_wait") else None
        unfinished = shutdown.wait_for_background_work(
            self._preview, connect=closer)
        # Copies for NME whose send ran out of time (Aufgabe 539, F5): at
        # the program's end at the latest.
        drop_copies = getattr(self._nme_target, "drop_copies", None)
        if drop_copies is not None:
            drop_copies()
        if unfinished:
            self._report_unfinished(unfinished)
        return unfinished

    def _report_unfinished(self, unfinished: tuple[str, ...]) -> None:
        """Tell the user the wait ran out, in a box they have to dismiss.

        **A modal box here and nowhere else.** `_notice` says why the rest
        of this window avoids them, and the reason holds: they have hung
        this test suite twice. But the banner it offers instead is on a
        window that is about to vanish, and a warning nobody can read is
        not a warning. This is the one message that must survive the
        window it is shown on.

        Its own method so a headless test can replace it. The test then
        still drives the real `close()`, so the path being checked is the
        one Qt takes - only the box at the end is swapped out.
        """
        names = {
            shutdown.RESCAN: texts.SHUTDOWN_WORK_RESCAN,
            shutdown.PREVIEW: texts.SHUTDOWN_WORK_PREVIEW,
            shutdown.CONNECT: texts.SHUTDOWN_WORK_CONNECT,
        }
        QMessageBox.warning(
            self,
            texts.SHUTDOWN_STILL_RUNNING_TITLE,
            texts.SHUTDOWN_STILL_RUNNING.format(
                what=", ".join(names[name] for name in unfinished)
            ),
        )

    def _align_search_with_divider(self) -> None:
        """Put the search box's left edge on the filter panel's right edge.

        Auftraggeber, 2026-08-13. The header and the splitter are stacked
        in the same margin-free column, so they share an x axis - but the
        divider is draggable, which is why this is computed rather than
        written down. A literal would be correct exactly until somebody
        moved the panel, and then quietly wrong forever.

        Nothing about the box's width is touched: the stretch factor and
        the 340px cap from Auftrag 9 stay as they are, so moving the left
        edge right is simply less room, not a different rule. At 1180px
        that is 283px of field before and 225px after.

        DERIVED FROM THE LAID-OUT GEOMETRY, not from arithmetic over the
        widgets in front of it. Two earlier versions got this wrong and
        both are worth recording, because each looked obviously right:

        The first corrected by the observed error ("adjust the gap by how
        far off it is"). On the very first call the header has not been
        laid out, the search box still reports x=0, and the correction
        lands 282px too wide - after which it needs further calls to
        converge, with nothing guaranteeing one arrives before the window
        is painted.

        The second added it up: brand's right edge, plus a layout spacing
        on each side of the spacer. It came out 37px short, because
        QHBoxLayout puts its spacing before this spacer and not after it -
        measured, not looked up. Encoding that quirk would have worked
        until a Qt release changed its mind.

        So the spacing is measured instead: whatever sits between the
        spacer's right edge and the box's left edge today is what will sit
        there afterwards. Exact in one pass, and it survives the layout
        being rearranged around it.
        """
        gap = getattr(self, "_search_gap", None)
        splitter = getattr(self, "_splitter", None)
        if gap is None or splitter is None:
            return
        sizes = splitter.sizes()
        if len(sizes) < 2 or not sizes[0]:
            return
        header = self._search.parentWidget()
        layout = header.layout() if header is not None else None
        if layout is None:
            return
        box = self._search.geometry()
        here = gap.geometry()
        # Nothing has been positioned yet - a resize is coming, and it will
        # find real numbers. Acting on these would only introduce an error
        # that has to be corrected later.
        if not box.x() or not here.width() and not here.x():
            return

        # The list's own left edge, which is `sizes()[0] + handleWidth()`
        # written the short way: the panel's width plus the grip between
        # them. Read off the widget rather than added up, because the
        # widget is the thing being aligned to and cannot be out of date.
        #
        # A correction, since the note here got this wrong: it claimed
        # `setHandleWidth(2)` leaves the handle painted 4px. It does not -
        # that was a reading of `handle().geometry()`, which reports the
        # 4px GRAB area and never changes. The painted band follows the
        # property exactly (measured 2026-08-14). The reason to read the
        # widget stands; the evidence given for it did not.
        edge = splitter.widget(1).geometry().x()
        target = header.mapFrom(self, splitter.mapTo(self, QPoint(edge, 0))).x()
        trailing = box.x() - here.right() - 1
        width = max(0, target - here.x() - trailing)
        if width != gap.sizeHint().width():
            gap.changeSize(width, 0, SEARCH_GAP_POLICY, QSizePolicy.Policy.Minimum)
            layout.invalidate()
            layout.activate()
        # The G1 panel and the export button follow the other divider
        # (Aufgabe 530, B3) - at every moment this one is called, which is
        # every moment a divider or the window can have moved.
        self._align_panel_with_divider(header, layout)

    def _align_panel_with_divider(self, header: QWidget, layout) -> None:
        """Put the connect button's right edge on the divider between the
        list and the right column, and the export button's left edge
        `RIGHT_COLUMN_INSET_PX` into that column (Aufgabe 530, B3).

        Two gaps do it, both measured as `_align_search_with_divider`
        measures its own: the one between the connect button and the
        export button, and the one after the export button. Widening the
        one after moves both buttons and the panel left by as much -
        everything right of the row's stretch is packed to the right -,
        widening the one between moves the connect button and the panel
        alone. So each is put right by what its button is off its mark
        now, read off the laid-out geometry, and the next layout pass
        finds both on it.

        **When the row is too short** (decision of the Auftraggeber,
        2026-10-23, on B3): the search box gives way first, down to
        `SEARCH_MIN_PX` - it takes the stretch the row has left -, then the
        gap after the export button, so that the panel and the export
        button move right over the column while the search box stays on
        its divider. Only when that gap is gone does the search box's own
        gap give way (`SEARCH_GAP_POLICY`). The hit count stays where it
        is (decision of the same day on Nachtrag N2): it and the export
        button stand on one line only while the panel fits.
        """
        between = getattr(self, "_export_gap", None)
        after = getattr(self, "_export_tail", None)
        splitter = self._splitter
        if between is None or after is None or splitter.count() < 3:
            return
        connect = self._connect.geometry()
        export = self._export_button.geometry()
        if not export.x():
            return

        def in_header(x: int) -> int:
            return header.mapFrom(self, splitter.mapTo(self, QPoint(x, 0))).x()

        listing = splitter.widget(1).geometry()
        divider = in_header(listing.x() + listing.width())
        mark = in_header(splitter.widget(2).geometry().x()) + RIGHT_COLUMN_INSET_PX
        gap = max(0, between.geometry().width()
                  + (mark - divider) - (export.x() - connect.x() - connect.width()))
        tail = max(0, after.geometry().width() + export.x() - mark)
        # What the row would lack with these two gaps and every other part
        # at its preferred width - the layout's own sum, the two gaps as
        # they are now taken out of it -: taken from the gap after the
        # export button first, as said above.
        now = (between.sizeHint().width(), after.sizeHint().width())
        short = layout.sizeHint().width() - sum(now) + gap + tail - header.width()
        if short > 0:
            tail = max(0, tail - short)
        if (gap, tail) == now:
            return
        between.changeSize(gap, 0, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        after.changeSize(tail, 0, SEARCH_GAP_POLICY, QSizePolicy.Policy.Minimum)
        layout.invalidate()
        layout.activate()


    def _build_header(self) -> QWidget:
        """The one place the brand appears at full strength.

        **Not red any more since Aufgabe 525** (C1; variant D, Auftraggeber
        2026-10-23): "PatchHamster" light and strong, "G1" grey and
        lighter, the hamster behind them as before. The colours and the
        thresholds are in theme.py, at QLabel#brand. What follows is the
        reasoning of the red mark, kept as the history of the corner.

        Red since 2026-08-13, where the note here used to argue for gold:
        red was spoken for as "selected", and a red brand mark would teach
        the eye the wrong word. The Auftraggeber overruled that, and what
        makes it hold is that this red is not that red - it comes off the
        icon and the G1's front panel, and the mark it colours never
        changes state, never sits beside a pill, and is the same three
        words in the same corner every time the window opens. It is a
        logotype, not a signal.

        The exact colour is BRAND_RED_TEXT, not the icon's BRAND_RED: the
        drawing's own red reads at 2.20:1 here. See theme.py, which carries
        the numbers.

        The icon joined the mark the same day. It is the picture the
        titlebar and the task list already show (Auftrag 6), so the window
        now names itself the same way inside as out - and the height below
        grew to fit it without crowding.
        """
        header = QWidget()
        header.setObjectName("headerBar")
        # 46px before the icon arrived. 58 leaves 13px of air above and
        # below a 32px hamster, which is what the 9px gaps either side of
        # it read as horizontally - the mark should sit in the bar, not
        # wedge into it. The tallest thing in the row is still the search
        # field, well inside this.
        header.setFixedHeight(58)
        bar = QHBoxLayout(header)
        # 9 px above and below since Aufgabe 530 (B2), 0 up to then: the
        # 40 px between them are the display's, and the connect and export
        # buttons sit at their bottom (`AlignBottom` below), so all four
        # end on one line, y 49. Everything else is centred as before - the
        # middle of 9 to 49 is the middle of 0 to 58.
        bar.setContentsMargins(14, HEADER_INNER_MARGIN_Y_PX, 14,
                               HEADER_INNER_MARGIN_Y_PX)
        bar.setSpacing(9)

        mark = QLabel()
        mark.setObjectName("brandMark")
        mark.setPixmap(header_pixmap(self.devicePixelRatioF()))
        mark.setFixedSize(branding.HEADER_ICON_PX, branding.HEADER_ICON_PX)
        mark.setScaledContents(False)

        # Name and addition apart (Aufgabe 525, C1), in a row of their own
        # so the gap between them is one space and not the bar's 9 px.
        # `brand` keeps its name: it is still the name, and the window title,
        # the menu and the about window go on reading HEADER_BRAND whole.
        brand = QLabel(texts.HEADER_BRAND_NAME)
        brand.setObjectName("brand")
        self._brand = brand
        suffix = QLabel(texts.HEADER_BRAND_SUFFIX)
        suffix.setObjectName("brandSuffix")
        words = QHBoxLayout()
        words.setContentsMargins(0, 0, 0, 0)
        words.setSpacing(BRAND_WORD_GAP_PX)
        words.addWidget(brand)
        words.addWidget(suffix)

        # The search box lives here rather than in the sidebar: it is the
        # one control used constantly, and the sidebar it came from is
        # 1069px tall. Capped in width so it does not swallow the row.
        self._search = QLineEdit()
        self._search.setObjectName("headerSearch")
        self._search.setPlaceholderText(texts.FILTER_SEARCH_PLACEHOLDER)
        self._search.setToolTip(texts.FILTER_SEARCH_TOOLTIP)
        self._search.setClearButtonEnabled(True)
        self._search.setMinimumWidth(SEARCH_MIN_PX)
        self._search.setMaximumWidth(340)
        self._search.textChanged.connect(self._apply_filter)

        # Which slot a preview goes to. In the header rather than in the
        # settings, and showing what the slots hold: the question is not
        # "which slot do I use" once, but "which one may I overwrite right
        # now" - and that depends on what is in them.
        #
        # **The G1 panel since Aufgabe 528** (Auftraggeber 2026-10-23,
        # Bericht 527, draft a): the display and the slot buttons A B C D,
        # where up to 527 the label "Anhör-Slot" and the slot list stood.
        # Built with every header and filled from the controller and the
        # button (`_show_g1_display`) - the panel keeps nothing, so a
        # rebuild cannot lose the slot or the names.
        if self._preview is not None:
            # The display a rebuild replaces passes on whether it was lit
            # (Aufgabe 530, B6): a language switch in the ten seconds after
            # an event does not dim it early, and one while work runs keeps
            # it lit. Its timer stops with it.
            old = self._g1_display
            self._g1_display = G1Display()
            self._g1_display.lit_changed.connect(self._on_display_lit)
            if old is not None:
                old.stop()
                if old.is_lit():
                    self._g1_display.wake()
            self._follow_g1_activity()
            self._slot_buttons = SlotButtons(self._preview.slot)
            self._slot_buttons.setObjectName("slotButtons")
            self._slot_buttons.chosen.connect(self._on_slot_chosen)
            self._show_g1_display()

        # Text first, hamster second. Auftraggeber, 2026-08-14, after
        # comparing four states side by side (Auftrag 17 and 19).
        #
        # The reason is outside this window: xfwm4 draws the same hamster
        # in the titlebar directly above, and with the icon leading, the
        # two sat in one vertical line and read as an accident rather than
        # as a choice. Reversing the order moves it from x=14 to x=191,
        # which is further clear than the 64px indent the other candidate
        # used - and it costs no indent at all, so the header still starts
        # flush with everything below it.
        bar.addLayout(words)
        bar.addWidget(mark)
        # Was a fixed 10px. It is now the distance that puts the search
        # box's left edge on the divider below it - see
        # `_align_search_with_divider`, which owns the number. Starting
        # value only, and never a hard-coded position: the divider is
        # draggable, so any literal here would be right until first use.
        self._search_gap = QSpacerItem(
            10, 0, SEARCH_GAP_POLICY, QSizePolicy.Policy.Minimum)
        bar.addSpacerItem(self._search_gap)
        # Stretched, which it was not before. The subtitle used to sit
        # here and take 239px; without it that space would simply have
        # become more gap in the middle of the row. The search is the one
        # control used constantly, so it gets first refusal on the space -
        # up to the 340px cap it already had, no further. What is left
        # over stays as the gap that separates the brand from the counter.
        #
        # **First refusal literally since Aufgabe 371**: the stretch after
        # the box has factor 0, not 1. With both at 1 the two shared the
        # space from the box's *minimum* up - `QBoxLayout` gives a
        # stretched item its minimum, not its size hint - which was
        # harmless while the minimum was 230, and with the 150 of
        # `SEARCH_MIN_PX` left the box at 150 px beside empty space
        # (measured, Bericht 371, Teil B.3). Now the box takes the room
        # first and gives it back first: when the row is short it shrinks
        # before the gap in front of it does, so it stays on the divider
        # as long as it can.
        bar.addWidget(self._search, 1)
        bar.addStretch(0)
        # The display and the slot buttons before the connect button, the
        # three as one panel (Aufgabe 528, B1): what the G1 holds and how
        # it is reached, beside the button that reaches it.
        if self._preview is not None:
            bar.addWidget(self._g1_display)
            bar.addWidget(self._slot_buttons)
        # **Hung up, not built** (Aufgabe 171). It was made in `__init__`
        # and outlives every rebuild this method is part of; `addWidget`
        # reparents it into the new bar, which is what takes it out of the
        # old one before the old one is thrown away. See `__init__` for
        # the measurement.
        #
        # Here rather than beside the export button: it says something
        # about the hardware, not about the list, and the right half of
        # the bar is where the list's own controls are.
        #
        # **Its right edge on the divider between the list and the right
        # column since Aufgabe 530** (B3): the display, the slot buttons and
        # the button stand over the list, the export button over the right
        # column - `_align_panel_with_divider`.
        bar.addWidget(self._connect, 0, Qt.AlignmentFlag.AlignBottom)
        # What the connect button says when the pointer rests on it -
        # **translated since Aufgabe 422** (B.2; up to then an English
        # constant here, by the decision of 127.8 that the button is not
        # translated, which still holds for its captions). Set here and
        # not in `__init__`: the button outlives every rebuild, and this
        # method is what runs again when the language changes.
        #
        # **Here and not in `connect_button.py`**: the widget knows
        # nothing about a right click. The right click is this file's
        # doing (`_on_connect_context_menu`), so the sentence describing
        # it is set where the wiring is. It names the right click because
        # nothing else does: a mouse button that opens the only way to
        # choose an interface is not discoverable by looking. On green a
        # sentence of its own since Aufgabe 530, on the two greys since 534
        # (`_show_connect_tooltip`) - the right click is named on red, and
        # since Aufgabe 553 each face has one sentence of its own.
        self._show_connect_tooltip()
        # The hit count stood here, after the button, up to Aufgabe 528; it
        # is at the top of the right column since 529 (`_build_hit_bar`).

        # Named, not tucked into a context menu - the same lesson the
        # similarity search taught: a feature nobody can see is a feature
        # nobody uses. It carries its own count, so pressing it is never a
        # guess about how much is about to be copied.
        self._export_button = QPushButton(texts.EXPORT_BUTTON)
        self._export_button.setObjectName("exportButton")
        # Tab only (Aufgabe 534, P3), like the slot and connect buttons: a
        # click would take the focus and paint the gold frame of `:focus`.
        self._export_button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._export_button.setEnabled(False)
        self._export_button.clicked.connect(self.export_selection)
        self._model.selection_changed.connect(self._on_selection_count)
        # **Over the right column since Aufgabe 530** (B3), its left edge
        # `RIGHT_COLUMN_INSET_PX` into it, where the hit count below starts
        # (Nachtrag N2). The gap before it and the one after it are what
        # puts it there and the connect button on the divider; their
        # widths are `_align_panel_with_divider`'s, these are starting
        # values only. The gap before it was a fixed 10 px up to 529. The
        # one after it is `Maximum`, as the search box's gap is and for the
        # same reason: fixed, its width would be part of the header's
        # minimum and the window could not get as narrow as before. Where
        # the row is too short, it gives way, and the panel and the export
        # button move right over the column (decision of 2026-10-23 on B3).
        self._export_gap = QSpacerItem(
            0, 0, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        bar.addSpacerItem(self._export_gap)
        # The last widget in the row since Aufgabe 450. Until then a gear
        # followed it, which opened the settings; they are in the menu
        # "Bearbeiten" now (`_build_menus`).
        bar.addWidget(self._export_button, 0, Qt.AlignmentFlag.AlignBottom)
        self._export_tail = QSpacerItem(
            0, 0, SEARCH_GAP_POLICY, QSizePolicy.Policy.Minimum)
        bar.addSpacerItem(self._export_tail)
        return header

    def _build_hit_bar(self) -> QWidget:
        """The hit count, at the top of the right column: "22'935 von
        35'892 Patches".

        **There since Aufgabe 529** (B8, Auftraggeber 2026-10-23): between
        the header and the detail panel, in a smaller type (`theme.py`),
        the wording unchanged. From Auftrag 17.1/18.2 to Aufgabe 528 it
        stood in the header, after the connect button, rather than in the
        status bar: it is the one figure that changes on every filter
        click, and at the bottom edge of a 50681-row window it was easy to
        miss entirely. Split in two so the number carries the weight and
        the wording stays quiet beside it. Built with the right column, so
        a language switch builds it anew as it built the header.
        """
        bar = QFrame()
        bar.setObjectName("hitBar")
        row = QHBoxLayout(bar)
        # The detail panel's own margin, 12 px, on the left and the right,
        # so the count stands over the panel's text - and under the export
        # button's left edge (Aufgabe 530, Nachtrag N2). 4 px above and
        # below since Aufgabe 530 (N1; 10 and 0 in 529): a lower row.
        row.setContentsMargins(RIGHT_COLUMN_INSET_PX, HIT_BAR_MARGIN_Y_PX,
                               RIGHT_COLUMN_INSET_PX, HIT_BAR_MARGIN_Y_PX)
        row.setSpacing(HIT_COUNT_GAP_PX)
        self._hits = QLabel()
        self._hits.setObjectName("hitCount")
        self._hits_total = QLabel()
        self._hits_total.setObjectName("hitTotal")
        row.addWidget(self._hits)
        row.addWidget(self._hits_total)
        row.addStretch(1)
        return bar

    def _build_hidden_line(self) -> QLabel:
        """What the toggle "Alle Patches anzeigen (auch die ohne Kategorie)"
        hides, on a line of its own below the hit count: "12 ohne Kategorie
        ausgeblendet" (A37; decision D-257, wordings and placing of the
        Auftraggeber of 2026-11-23 on the HALT of Aufgabe 727).

        **Always a second line** (F-3 (b)), never beside the count: beside
        it the German "8 von 20 Patches · 12 ohne Kategorie ausgeblendet"
        already widened the 320 px column by 28 px, a large archive by
        78 px (measured, Bericht 727). Down here it claims no width of its
        own - ignored horizontally, wrapping - so the column keeps the
        width the splitter gives it. Hidden while nothing is hidden
        (`_update_status`).
        """
        line = QLabel()
        line.setObjectName("hitHidden")
        line.setWordWrap(True)
        line.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        line.setMinimumWidth(0)
        # Under the count's text, the bar's own inset; its bottom margin
        # below, as the bar has it.
        line.setContentsMargins(RIGHT_COLUMN_INSET_PX, 0,
                                RIGHT_COLUMN_INSET_PX, HIT_BAR_MARGIN_Y_PX)
        line.hide()
        self._hits_hidden = line
        return line

    def _build_hidden_210_line(self) -> QLabel:
        """What "2.10-Patches ausblenden" hides, on a line of its own below
        the line of A37: "4’267 im Format 2.10 ausgeblendet" (Aufgabe 759,
        F-4 (a)). Built and styled like that line; hidden while nothing is
        hidden (`_update_status`)."""
        line = QLabel()
        line.setObjectName("hitHidden")
        line.setWordWrap(True)
        line.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        line.setMinimumWidth(0)
        line.setContentsMargins(RIGHT_COLUMN_INSET_PX, 0,
                                RIGHT_COLUMN_INSET_PX, HIT_BAR_MARGIN_Y_PX)
        line.hide()
        self._hits_hidden_210 = line
        return line

    def _hidden_210(self, key) -> int:
        """How many patches - groups, or files with `key=file_key` - the
        setting "2.10-Patches ausblenden" keeps out of the list right now:
        the 2.10 rows the shown filter would let through without it, less
        what is shown already (Aufgabe 759, F-4 (a); counted like
        `_hidden_without_category`). So a 2.10 patch without a category
        counts here only while the toggle "ohne Kategorie" is on - each
        line says what its own switch alone brings back (B-2 of the HALT).
        0 while the setting is off and while the list shows a similarity
        ranking."""
        filt = self._shown_filter
        if filt is None or not filt.hide_210 or self._model.is_ranked:
            return 0
        # Spelled out rather than `dataclasses.replace`, as in `_empty_hint`.
        wider = Filter(**{**filt.__dict__, "hide_210": False})
        shown = {key(row) for row in self._model.matched_rows}
        return len({key(row) for row in self._model.all_rows
                    if row.format_family == "2.10" and wider.matches(row)} - shown)

    def _hidden_without_category(self, key) -> int:
        """How many patches - groups, or files with `key=file_key` - the
        toggle "ohne Kategorie" keeps out of the list right now: those the
        shown filter would let through with the toggle on, less those it
        lets through already (A37, Aufgabe 727).

        From the rows in memory, no index: only a row without a category
        can be held back by the toggle (`Filter.matches`), so only those are
        asked. Counted by `key` against the keys already shown, so a group
        with one copy listed and one without a category counts nothing -
        unlike the column browser's "ohne Kategorie (N)" (Bericht 725, B.1).
        0 while the toggle is on, while "ohne Kategorie" itself is chosen,
        and while the list shows a similarity ranking rather than a filter.
        """
        filt = self._shown_filter
        if (filt is None or filt.show_undetermined or filt.only_undetermined
                or self._model.is_ranked):
            return 0
        # Spelled out rather than `dataclasses.replace`, as in `_empty_hint`.
        wider = Filter(**{**filt.__dict__, "show_undetermined": True})
        shown = {key(row) for row in self._model.matched_rows}
        return len({key(row) for row in self._model.all_rows
                    if row.is_undetermined and wider.matches(row)} - shown)

    def _build_reference_warning(self, parent: QWidget) -> QWidget:
        """Says that the reference table in the package is damaged and not
        used (Aufgabe 401; Bericht 400, G.1 Frage 1, (b)).

        **A strip of its own, not the banner below it.** The banner is
        shared and whoever writes last owns it (`_clear_notice`): the
        rescan's own "… neu eingelesen und einsortiert" arrives moments
        after this, and any preview, search or export would take it away
        the next moment. The condition lasts until the program is
        reinstalled, so the sentence stays for the whole session and
        nothing else writes here. Bold full-strength text like a refused
        setting (theme.py, `errorText`) - never red, which means
        "selected" in this program.

        Built with its `parent`, the central widget it goes into: after a
        damaged start every rebuild sets it visible before the layout
        takes it in, and a widget without a parent set visible is a window
        of its own (Aufgabe 461; Bericht 460, B6)."""
        self._reference_warning = QLabel(texts.REFERENCE_TABLE_DAMAGED, parent)
        self._reference_warning.setObjectName("referenceWarning")
        self._reference_warning.setWordWrap(True)
        self._reference_warning.setVisible(self._reference_damage is not None)
        return self._reference_warning

    def _on_reference_damaged(self, reason: str) -> None:
        """The start found the table damaged; the classification went on
        without it. The strip, and once per window one line on stderr -
        the program keeps no log (Auftrag Abschnitt 176.4, X1), so that
        line is the record of the reason, which the strip does not show."""
        if self._reference_damage is None:
            print(DAMAGE_LOG_LINE.format(reason=reason), file=sys.stderr, flush=True)
        self._reference_damage = reason
        self._reference_warning.setVisible(True)

    def _build_similar_banner(self) -> QWidget:
        """Says, when the list is a similarity ranking, that it is one.

        A list that silently stopped being "everything matching your
        filters" would be the worst kind of surprise in a 50681-row
        archive.

        Since Etappe 2 of Auftrag Abschnitt 196 it can carry a button -
        see `NoticeStrip`. Since Aufgabe 536 the strip of every notice,
        above the list (`ui/notice_strip.py`); the similarity search itself
        has a line of its own below it (`_build_ranking_line`).

        **A failure on show is carried over** to the new strip (Aufgabe
        536, B3: it stands until its cross is pressed): the rows of a run
        rebuild the middle, and the strip with it. A language switch says
        `SETTINGS_LANGUAGE_CHANGED` instead, as it always did (B7), and
        empties the strip before (`change_language`)."""
        old = getattr(self, "_similar_banner", None)
        self._similar_banner = NoticeStrip()
        self._similar_banner.action_requested.connect(self._on_notice_action)
        self._similar_banner.setVisible(False)
        if old is not None and old.kind == FAILURE and old.is_showing():
            self._similar_banner.restore(old.state())
        return self._similar_banner

    def _build_ranking_line(self) -> QWidget:
        """The line that says the list is a similarity ranking (M01 of
        Bericht 527), with "Zur Liste", which ends it as any filter change
        does (`_apply_filter`).

        **A line of its own, not a notice** (F-10 (a); the Auftraggeber's
        answer of 2026-10-24 during Aufgabe 536): it says what the list is
        for as long as it is, and a failure standing in the strip above it
        must not hide that - nor may the ranking take a failure's place.
        A hint without cross; the button is its way out."""
        self._ranking_line = NoticeStrip(name="similarLine")
        self._ranking_line.action_requested.connect(self._on_notice_action)
        self._ranking_line.setVisible(False)
        return self._ranking_line

    def _show_empty_state_if_needed(self) -> None:
        """Table or invitation, decided by what there is rather than by
        which screen we happen to be on.

        Called after every build and after the folder list changes in the
        settings dialog (`_show_state`, since Aufgabe 414 - before, only at
        the next build: Bericht 413, B38), so the window follows the
        settings without anybody having to remember.
        """
        if self._model.all_rows:
            self._middle.setCurrentIndex(0)
            return
        # Read folders only (Aufgabe 406, B6): an export target is listed
        # too, but nothing is read from it, and "3 folders are listed" was
        # 5 with two of them. None to read is the same advice as none at
        # all - add one.
        folders = sum(1 for root in self._settings.roots() if root.read)
        unread = self._unread_folders()
        if self._first_read_running:
            self._empty_state.show_reading()
        elif self._row_total and folders:
            # Rows, but none readable: the model holds the readable ones
            # only (Aufgabe 409, G3-7; Befund B20). With no read folder
            # left they are on their way out - add one, as below.
            self._empty_state.show_unreadable(self._row_total)
        elif folders and not unread:
            # No row at all, and every read folder read: they hold no file
            # (Aufgabe 413, Befund B33). Inviting a read here sent the user
            # to read them again.
            self._empty_state.show_read_empty(folders)
        elif folders:
            # Counted are all listed read folders, also when some were read
            # by a run and one was added after it: Setzung S21 of Aufgabe
            # 413 counted only the unread, taken back (Bericht 413, G.1
            # Frage 5, "b"; Aufgabe 414). Whether it is shown at all still
            # asks for one unread. With some read, the sentence also says
            # how many are not (Bericht 416, G.1 Frage 1, "b"; Aufgabe 417) -
            # the ground the folder list says "not read yet" on.
            self._empty_state.show_nothing_read(folders, unread)
        else:
            self._empty_state.show_no_folders()
        self._middle.setCurrentIndex(1)

    def _unread_folders(self) -> int:
        """How many listed read folders no run of this window has read
        (`_folders_read`, Aufgabe 413)."""
        return sum(1 for root in self._settings.roots()
                   if root.read and read_folder_key(root) not in self._folders_read)

    def _note_folders_read(self) -> None:
        """A run ended without failing: its read folders are read (Aufgabe
        413, Befund B33; see RescanController.read_folders). Taken from the
        controller that sent the signal - a second run may have been
        started meanwhile with another list. A call that no signal made, a
        test handing rows in, says nothing about any folder.

        Every settings dialog of this window, open or closed, is told what
        there is now - its folder list and its "Refresh now" follow at once
        (Aufgabe 415 the button, Aufgabe 416 the list; Bericht 415, G.1
        Frage 1, "a"). Here, because every end of a run that changes either
        passes here: `rows_ready`, `unchanged`, `nothing_read`."""
        controller = self.sender()
        if isinstance(controller, RescanController):
            self._folders_read = controller.read_folders
        state = self._folder_state()
        for dialog in self.findChildren(
                SettingsDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            dialog.set_folder_state(**state)

    def _folder_state(self) -> dict:
        """What the settings dialog shows beside each folder (Aufgabe 416):
        the readable rows per label, every row per label, and the folders
        read. Counted from the rows already in memory rather than from the
        index: the window has them, and a dialog that opened a database to
        count would be slower and need a connection it has no other use
        for. And the readable rows per label counted as patches - a group
        of byte-identical files is one, `group_key` -, and how many of those
        have a duplicate in another read folder: what the remove question
        names while "Duplikate ausblenden" is on (Aufgabe 500, Punkt 2 (a)
        and the answer of the Auftraggeber in the session: only what is no
        longer listed - a patch with a duplicate elsewhere stays)."""
        labels: dict[str, set[str]] = {}
        for row in self._model.all_rows:
            labels.setdefault(group_key(row), set()).add(row.collection)
        patches: Counter = Counter()
        elsewhere: Counter = Counter()
        for where in labels.values():
            for label in where:
                patches[label] += 1
                elsewhere[label] += len(where) > 1
        return {
            "counts": dict(Counter(row.collection for row in self._model.all_rows)),
            "with_rows": dict(self._rows_per_label),
            "read": self._folders_read,
            "patches": dict(patches),
            "elsewhere": dict(elsewhere),
        }

    def _features_hint_text(self) -> str:
        """What the Merkmale box says when there are none: that they are on
        the way while a first read runs (B6), and also while read folders
        are listed and the index is empty - the invitation in the middle
        says how to read them (Aufgabe 407, G2-6). The invitation to add a
        folder otherwise: no read folder, or rows without Merkmale (that
        case only reported, Bericht 407, B.4). And that there are none to
        come when every file read was unreadable, as the middle says then
        (Aufgabe 409, G3-7) - or when the read folders were read and hold
        no file (Aufgabe 413, B33)."""
        if self._first_read_running:
            return texts.FILTER_FEATURES_READING
        reading = any(root.read for root in self._settings.roots())
        if not self._model.all_rows and self._row_total and reading:
            return texts.FILTER_FEATURES_UNREADABLE
        if not self._model.all_rows and reading and not self._unread_folders():
            return texts.FILTER_FEATURES_READ_EMPTY
        if not self._model.all_rows and reading:
            return texts.FILTER_FEATURES_READING
        return texts.FILTER_FEATURES_MISSING

    def _set_first_read_running(self, running: bool) -> None:
        """A first read began or ended: the middle and the Merkmale box say
        so. Ending is also what the rows arriving do, by a rebuild."""
        self._first_read_running = running
        self._show_state()

    def _show_state(self) -> None:
        """The Merkmale box and the middle anew from what there is now.

        Also what the settings dialog's `roots_changed` calls (Aufgabe 414;
        Bericht 413, G.1 Frage 9, "b"): a folder entered or taken out there
        shows at once - "2 Leseordner sind eingetragen ..." the moment a
        second one is applied - not at the next build. A list with rows
        stays the list, and its box does not depend on the folders."""
        if self._features_hint is not None:
            self._features_hint.setText(self._features_hint_text())
        self._show_empty_state_if_needed()

    def _build_table(self) -> QWidget:
        self._table = PatchTableView()
        self._table.setModel(self._model)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setSortingEnabled(True)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        # The pencil button at the right of the cell (Aufgabe 611, E1): its
        # click goes the way of the double click and F2.
        chip_delegate = CategoryChipDelegate(self._table)
        chip_delegate.edit_requested.connect(self._table.assign_requested)
        self._table.setItemDelegateForColumn(COL_CATEGORIES, chip_delegate)
        name_delegate = NameFingerprintDelegate(self._table)
        name_delegate.preview_requested.connect(self._preview_row)
        # Kept as an attribute (Aufgabe 219, C2): `_on_connect_state`
        # tells it whether the connection is green, and a rebuild - a
        # language switch, a finished folder read - builds a fresh
        # delegate that must start with the button's current truth
        # rather than with "disconnected".
        self._name_delegate = name_delegate
        name_delegate.set_connected(
            self._is_connected(),
            checking=self._connect.state() == connect_button.CHECKING)
        # And the way (Aufgabe 509): on the NME way a 2.10 row is locked.
        name_delegate.set_nme_route(self._nme_way())
        # And whether duplicates are hidden (Aufgabe 611, D4): then no mark.
        name_delegate.set_hide_duplicates(self._hide_duplicates)
        # The light too (Aufgabe 508): a rebuild while a patch is on its
        # way must not forget that it is, nor free the lock it holds.
        if self._preview is not None:
            name_delegate.set_preview_light(self._preview.lights.light,
                                            self._preview.lights.locked)
        self._table.setItemDelegateForColumn(COL_NAME, name_delegate)
        # Needed for the play button's hover state: without tracking, Qt
        # only reports mouse moves while a button is held down.
        self._table.viewport().setMouseTracking(True)
        # And for its end (Aufgabe 525, C2): the delegate hears the moves of
        # its own column only, so it watches the viewport for the pointer
        # leaving the list or moving on in another column.
        self._table.viewport().installEventFilter(name_delegate)
        # The pencil button follows the pointer the same way (Aufgabe 611).
        self._table.viewport().installEventFilter(chip_delegate)
        self._table.verticalHeader().setDefaultSectionSize(26)

        header = CheckHeader(COL_SELECT, self._table)
        header.setSortIndicatorShown(True)
        header.toggled_all.connect(self._on_toggle_all_visible)
        # No tooltip on the header widget any more (Aufgabe 371, Teil I.1):
        # set here, it showed over every heading. The tick column's comes
        # from the model (`PatchTableModel.headerData`, ToolTipRole).
        # QHeaderView starts at ElideNone - unlike every other item view in
        # Qt - so a section too narrow for its heading paints the *middle*
        # of the word and drops both ends. Reported 2026-08-15 (Aufgabe 27):
        # "Kategorien" in a 38px section came out as "egor", which reads as
        # a different word rather than as a shortened one. ElideRight turns
        # any such section into "Kateg…", where the ellipsis says what
        # happened.
        #
        # Set on the header rather than fixed by widths alone, because the
        # width fix below only covers the default window: Name and Autor are
        # Interactive, so the reader can drag either of them down to the
        # 38px minimum at any time and would have got "am" for "Name". This
        # is the net under all five columns; the budget below is what keeps
        # the default size off the net.
        header.setTextElideMode(Qt.TextElideMode.ElideRight)
        self._table.setHorizontalHeader(header)
        # Named constants, not the literal 0..3 that stood here: adding the
        # tick column shifted every index, and literals would have moved the
        # stretch onto the wrong column silently.
        header.setSectionResizeMode(COL_SELECT, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(COL_AUTHOR, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(COL_CATEGORIES, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(COL_FORMAT, QHeaderView.ResizeMode.ResizeToContents)
        # A budget that fits the default window, which the old one did not.
        # At 1180x720 the list gets a 536px viewport, and 38 + 264 + 130 +
        # 84 of fixed columns left the stretched categories column 20px of
        # a 554px demand: it bottomed out at the 38px minimum section size,
        # the heading was clipped to "egor", every row showed nothing but a
        # "+2" overflow chip, and the list carried a horizontal scrollbar at
        # the size the app opens at.
        #
        # Name pays for it, because Name was the column with the slack.
        # Measured over the 86753 names in the index: the delegate spends 94
        # fixed pixels on the fingerprint strip, the preview button and the
        # margins, so 264 offered 170px of text where the 90th percentile
        # name is 98px. 190 offers 96px - or 81px on a duplicated row while
        # "Duplikate ausblenden" is off, once the duplicate mark takes its
        # 15 - which is the 75th percentile. With it on, no row carries the
        # mark and every row keeps the 96 (Aufgabe 611, D4).
        # Nine names in ten still arrive whole, the rest elide with "…" as
        # they always did, and the categories column goes from 38px to 83px
        # (with the archive's vertical scrollbar present), which holds the
        # 75px the heading needs.
        #
        # Autor is deliberately untouched: at 130px it shows 88% of the
        # archive's author names in full and loses them fast - 100px of text
        # room would already drop it to 81%. Name is the cheaper column to
        # take pixels from, not the one there is most of.
        #
        # 28 for the tick column is what is asked for, not what is granted:
        # the style's minimum section size is 38, so that is what it gets.
        # Left as asked rather than written as 38 - the request is honest
        # about the intent, and lowering the global minimum to grant it
        # would lower the floor under the categories column too.
        #
        # **Name and Autor are no longer set here** (Aufgabe 371): 190 and
        # 130 are now the narrow end of the default rule in `ui/widths.py`,
        # and `_build_central` puts the remembered widths or the default on
        # both through `_apply_widths`, after this method. A3 gives them 310
        # and 191 at 1920 px.
        self._table.setColumnWidth(COL_SELECT, 28)
        header.sectionResized.connect(self._on_section_resized)
        # "Zurücksetzen auf Vorgabe" (Auftrag Abschnitt 198.3 N12) on a
        # right click into the header: the widths it resets are the ones
        # dragged there and at the divider beside it.
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._on_header_context_menu)

        # setSortingEnabled() alone leaves the header's sort indicator at its
        # default, which is DescendingOrder - the list would open Z->A.
        # Verified offscreen before fixing: the first rows were "Zzzzrammond",
        # "ZZZZipper", ... Set the indicator explicitly instead of relying on
        # the default.
        # COL_NAME, not the literal 0 that stood here: the tick column took
        # index 0, and the list quietly began sorting by the tick instead.
        # It still *looked* right, because ticked-first falls back to name
        # order while nothing is ticked - found on a screenshot, not by a
        # test, which is why the test below now checks the column too.
        self._table.sortByColumn(COL_NAME, Qt.SortOrder.AscendingOrder)

        self._table.selectionModel().selectionChanged.connect(self._on_selection_changed)

        self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table.customContextMenuRequested.connect(self._on_table_context_menu)
        # A double click on "ohne Kategorie", or F2 (Aufgabe 567).
        self._table.assign_requested.connect(self._open_cell_assign)
        return self._table

    # --- a category at the cell "ohne Kategorie" (Aufgabe 567) ----------

    def _open_cell_assign(self, index) -> None:
        """A double click on the cell of the categories - since Aufgabe 576
        on the author's too (decision of 2026-10-29) -, or F2 at the row
        clicked (decisions F-3, F-4 and F-6 of 2026-10-28; `CellAssign`):
        the frame at that cell - **at every patch since Aufgabe 600** (E1;
        decision F-5 of 2026-10-31 on Bericht 594), up to 599 only where the
        patch had no category. It reaches the one row, ticked patches or
        not, and says so while any are. The first field starts on its
        placeholder, as the right one does (B11 of Aufgabe 570; from 567 to
        569 on the Oberkategorie remembered)."""
        row = self._model.row_at(index)
        if row is None:
            return
        self._close_cell_assign()
        frame = CellAssign(self._table, row, index.siblingAtColumn(COL_CATEGORIES),
                           self._vocabulary, self._model.selection_count,
                           busy=self._run_active)
        frame.taken.connect(self._on_cell_taken)
        frame.changed.connect(self._on_cell_changed)
        frame.create_requested.connect(self._on_cell_create)
        frame.finished.connect(self._on_cell_assign_finished)
        self._cell_assign = frame

    def _cell_assign_follow_busy(self) -> None:
        """An open frame follows a run that began or ended: its `×` grey
        while one reads (Aufgabe 601, E4), as `DetailPanel.set_busy`."""
        frame = self._cell_assign
        if frame is not None and isValid(frame):
            frame.set_busy(self._run_active)

    def _hold_row(self, row: PatchRow) -> None:
        """What Enter in the frame changes stays listed until the filter
        changes - **under every filter**, a filter of categories too (Aufgabe
        601, E3; F-4 of Bericht 594): the patch and its copies the list
        shows, by file_id (`_kept`, `_apply_filter`). Up to 600 a row was
        kept under "ohne Kategorie" alone; in the filter "Lead", "Lead"
        removed in the frame took the row away, and its choice with it.

        **A change on the right at the patch shown the same** (Aufgabe 602,
        E3): `_edit`, `_edit_parts` and `create_user_category` with a patch
        call it once written. Up to 601 such a change kept the row under
        "ohne Kategorie" alone (Setzung S-6 of Bericht 601). Not the ways
        of the ticked patches."""
        listed = {listed.file_id for listed in self._model.visible_rows}
        reached = {row.file_id, *(copy.file_id for copy in
                                  edits.copies_in(self._model.all_rows, row))}
        self._kept |= reached & listed

    def _on_cell_taken(self, row: PatchRow, name: str, begriff: str, feinbegriff: str) -> None:
        """Enter in the frame with an entry named and nothing marked: as
        "Dem Patch zuordnen" (`_on_category_added`), the row held (E3)."""
        self._hold_row(row)
        self._on_category_added(row, name, begriff, feinbegriff)

    def _on_cell_create(self, row: PatchRow, typed: str, marked) -> None:
        """Enter in the frame below "Eigene Kategorien" with a name that is
        none of them (Aufgabe 601, E1; way (b) of Bericht 594): "Neue eigene
        Kategorie" with the name typed in its field. Made, it is assigned to
        the patch and every byte-identical copy - one step, one Strg+Z.
        Cancelled, nothing is written; a name refused keeps the window open
        with the reason (`_ask_name`).

        **With something marked (E2)**: the same window, and then the
        making, what is marked and the assigning in **one** transaction and
        one step (`_edit_frame`, `create`) - as Enter in the frame writes
        the rest (E3 of Aufgabe 600). Without, `create_user_category` as the
        detail panel makes one (P-c)."""
        self._hold_row(row)
        if not marked:
            self.create_user_category(row, text=typed)
            return
        if self._db_path is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        name = self._ask_name(
            title=texts.USER_CATEGORY_NEW_TITLE, label=texts.USER_CATEGORY_NEW_LABEL,
            yes=texts.USER_CATEGORY_NEW_YES, text=typed,
            hint=texts.USER_CATEGORY_NEW_FOR.format(name=row.name))
        if name is None:
            return
        self._edit_frame(row, list(marked), (MYPATCHES, name, None), create=name)

    def _close_cell_assign(self) -> None:
        # `isValid`: a new list - a language switch builds it anew - takes
        # the frame with it, without closing it.
        frame, self._cell_assign = self._cell_assign, None
        if frame is not None and isValid(frame):
            frame.close()

    def _on_cell_changed(self, row: PatchRow, marked, added) -> None:
        """Enter in the frame with something marked (Aufgabe 600, E3 and
        E4): the categories by hand marked are taken back
        (`edits.remove_category`), the automatic ones removed
        (`edits.reject_category`, a second place with the one it is made
        from), and the entry the fields name, if any, is added
        (`edits.add_category`) - at the file and every byte-identical copy
        (E9), in **one** transaction and as **one** step (`_edit_frame`).
        The row stays listed until the filter changes (E3 of Aufgabe 601)."""
        self._hold_row(row)
        self._edit_frame(row, list(marked), added)

    def _edit_frame(self, row: PatchRow, marked: list, added, *,
                    create: str | None = None) -> None:
        """The step of the frame, as `_edit` writes one field: not while a
        run of this window reads the folders, nor while the index is held
        from outside (E10). The state before each part is read on the same
        connection just before it is written, all inside
        `one_transaction`: **a lock anywhere in it - at the last part or at
        the commit - writes nothing of it**, no step is kept, and the strip
        says `EDIT_LOCKED`. Unlike `_edit_parts`, which writes each part
        in a transaction of its own and takes them back after a failure.

        An entry named that the patch carries by hand already, and that is
        not taken back in the same step, is passed by, as `_edit_parts`
        passes it (Setzung S-6 of Bericht 600); with nothing else written
        the strip says why. **Marked and named both, it is passed by too**
        (Aufgabe 602, E4): nothing of it is written, and with nothing else
        the strip says the same. The rows of the patch and its duplicates are
        read back once it is written (`undo.refreshed`).

        **`create`: an own category made first, in the same transaction**
        (Aufgabe 601, E2) - `added` names it -, its state before (absent)
        first in the step: one Strg+Z takes the making, what is marked and
        the assigning back (`Step.change` CREATED, as `create_user_category`
        keeps it). Another window of this index that took the name meanwhile
        writes nothing of it (`edits.NameRefused`)."""
        if self._db_path is None or row is None or not (marked or added):
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            self._detail.not_written()
            return
        if create is None and added is not None:
            # An entry by hand marked and named both (Aufgabe 602, E4; Bericht
            # 601, BF-1): both parts are passed by. Up to 601 it was taken back
            # and written anew - a new entry, its old `created` gone.
            same = [assignment.manual and manual_entry(assignment) == tuple(added)
                    for assignment in marked]
            if any(same):
                marked = [assignment for assignment, passed in zip(marked, same)
                          if not passed]
                passed, added = added, None
                if not marked:
                    self._show_notice(_sentence(texts.EDIT_CATEGORY_ALREADY_BY_HAND.format(
                        what=self._named([(KIND_CATEGORY, *passed)]))), HINT)
                    return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            self._detail.not_written()
            return
        try:
            parts: list[tuple[bool, str, str | None, str | None]] = []
            states = []
            created = ()
            vocabulary = self._vocabulary
            refused = None
            try:
                with one_transaction(conn) as held:
                    if create is not None:
                        created = undo.before_user_categories(held, create)
                        create = edits.create_user_category(held, create)
                        vocabulary = index_vocabulary(held)
                        added = (MYPATCHES, create, None)
                    current = row
                    for assignment in marked:
                        if assignment.manual:
                            entry = manual_entry(assignment)
                            states.append(undo.before(held, current, KIND_CATEGORY, *entry))
                            current = edits.remove_category(held, current, *entry)
                        else:
                            entry = rejection_entry(assignment)
                            states.append(undo.before(held, current, KIND_REJECTED, *entry))
                            current = edits.reject_category(held, current, assignment)
                        parts.append((False, *entry))
                    if added is not None:
                        state = undo.before(held, current, KIND_CATEGORY, *added)
                        try:
                            current = edits.add_category(held, current, *added, vocabulary)
                        except edits.AlreadyPresent:
                            refused = added
                        else:
                            states.append(state)
                            parts.append((True, *added))
            except sqlite3.OperationalError:
                # Rolled back (`one_transaction`): nothing of the step.
                self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
                self._detail.not_written()
                return
            except edits.NotInVocabulary:
                self._show_notice(_sentence(texts.EDIT_NOT_IN_VOCABULARY.format(
                    what=self._named([(KIND_CATEGORY, *added)]))), HINT)
                return
            except edits.NameRefused:
                # Another window of this index took the name meanwhile, as
                # in `create_user_category`; rolled back.
                return
            if not parts:
                self._show_notice(_sentence(texts.EDIT_CATEGORY_ALREADY_BY_HAND.format(
                    what=self._named([(KIND_CATEGORY, *refused)]))), HINT)
                return
            # What was added named first, then what was taken away - the
            # order of the notice (E7).
            changed = tuple(sorted(parts, key=lambda part: not part[0]))
            copies = edits.copies_in(self._model.all_rows, row)
            pairs = undo.refreshed(conn, self._model.all_rows,
                                   {row.file_id, *(copy.file_id for copy in copies)})
            updated = next((new for _old, new in pairs if new.file_id == row.file_id), row)
            _added, value, begriff, feinbegriff = changed[0]
            step = undo.Step(kind=KIND_CATEGORY, value=value, added=True,
                             files=max(state.files for state in states),
                             before=(*created, *states), begriff=begriff,
                             feinbegriff=feinbegriff, patches=1, name=row.name,
                             in_files=not self._model.hides_duplicates,
                             undetermined=updated.is_undetermined, changed=changed,
                             change=undo.CREATED if created else None)
            self._history.push(step)
        finally:
            conn.close()
        self._model.replace_each(pairs)
        if created:
            # The new own category in the browser, the drop-downs and every
            # check, as after `create_user_category` (`_after_own_change`).
            self.take_vocabulary(vocabulary)
        self._detail.show_row(updated)
        self._sync_filter_panel(self._model.all_rows)
        self._apply_filter(keep=True)
        self._select_row(updated)
        # Last: `_apply_filter` empties the strip.
        self._similar_banner.offer(self._step_text(step, done=False), texts.EDIT_UNDO)
        self._keep_undo_in_reach()
        self._orphans_follow()

    def _on_cell_assign_finished(self, by_key: bool) -> None:
        """Closed by Enter or Esc, the list takes the focus back - so Strg+Z
        reaches "Rückgängig" and F2 the next row."""
        self._cell_assign = None
        if by_key:
            self._table.setFocus()

    # --- similarity ---------------------------------------------------

    def _on_table_context_menu(self, point) -> None:
        row = self._model.row_at(self._table.indexAt(point))
        if row is None:
            return
        self._build_context_menu(row).exec(self._table.viewport().mapToGlobal(point))

    def _build_context_menu(self, row: PatchRow) -> QMenu:
        """Built separately from being shown, on purpose.

        QMenu.exec() is modal and waits for a click; headless there is
        nobody to click and the test simply hung - the same trap the
        missing-index QMessageBox fell into in Arbeitspaket 5. Splitting the
        two lets a test inspect the menu without opening it.
        """
        menu = QMenu(self._table)

        if self._preview is not None:
            preview = QAction(texts.PREVIEW_ACTION, menu)
            # Greyed out rather than failing on click: the index already
            # knows this file cannot be parsed, so there is no reason to
            # let the user find out by pressing it. hardware/nme.py checks
            # again anyway - this is the courtesy, that is the guarantee.
            #
            # And since Aufgabe 219 also greyed out while nothing is
            # connected (C2): without a server the click could only earn
            # the not-connected sentence, and the connect button above is
            # the affordance that changes that. The guarantee for the
            # race - the connection falls between painting and clicking -
            # is the client's own raise, shown through the banner (C3).
            #
            # And since Aufgabe 508 greyed out while another patch is on
            # its way (B1) - the guarantee for that race is the
            # controller's own refusal.
            preview.setEnabled(row.ok and self._is_connected()
                               and not self._preview.lights.locked)
            # Through the window's own road since Aufgabe 509: a 2.10 row
            # on the NME way earns the sentence there and sends nothing.
            preview.triggered.connect(lambda: self._preview_row(row))
            menu.addAction(preview)
            menu.addSeparator()

        similar = QAction(texts.SIMILAR_ACTION, menu)
        similar.triggered.connect(lambda: self._show_similar(row))
        menu.addAction(similar)
        if self._model.is_ranked:
            clear = QAction(texts.SIMILAR_CLEAR, menu)
            clear.triggered.connect(self._apply_filter)
            menu.addAction(clear)

        # The whole folder (decision E-5 of 2026-10-28, Aufgabe 569): its
        # patches selected, and "Selbst zuordnen" then applies to them as to
        # any selection. Up to Aufgabe 568 a folded section of that block.
        folder = edits.folder_of(row)
        count = edits.listed_in_folder(self._model.all_rows, folder)
        if count:
            menu.addSeparator()
            name = mnemonic_safe(os.path.basename(folder) or folder)
            wording = (texts.FOLDER_SELECT_ACTION_ONE.format(folder=name) if count == 1
                       else texts.FOLDER_SELECT_ACTION.format(count=texts.grouped(count),
                                                              folder=name))
            whole = QAction(wording, menu)
            whole.setObjectName("folderSelectAction")
            whole.triggered.connect(lambda: self._select_folder(row))
            menu.addAction(whole)
        return menu

    def _select_folder(self, row: PatchRow) -> None:
        """Select every patch directly in the folder of `row` - "Alle 19 im
        Ordner „LeadSwitches“ auswählen" (decision E-5 of 2026-10-28,
        Aufgabe 569). What is selected stays selected. The patches the
        current filter does not list are selected too, held at the top of
        the list as every selection outside the filter, and "Gilt für" says
        how many of them there are (`EDIT_TARGET_*_OUTSIDE`).

        The folder is what the way for a whole folder reached up to
        Aufgabe 568: the readable files directly in it, without the folders
        below (`edits.listed_in_folder`, the number the entry names). Where held
        rows come, the list is built anew (`PatchTableModel.select_files`);
        the row that was clicked is chosen again then."""
        folder = edits.folder_of(row)
        prefix = folder if folder.endswith(os.sep) else folder + os.sep
        ids = [r.file_id for r in self._model.all_rows
               if r.ok and r.path.startswith(prefix) and os.sep not in r.path[len(prefix):]]
        clicked = self._clicked_row()
        self._model.select_files(ids)
        if clicked is not None and self._clicked_row() is None:
            self._select_listed(clicked)

    def _clicked_row(self) -> PatchRow | None:
        """The row clicked in the list, or None."""
        indexes = self._table.selectionModel().selectedRows()
        return self._model.row_at(indexes[0]) if indexes else None

    def _show_similar(self, row: PatchRow) -> None:
        """Rank the rows that currently pass the filter by how much they are
        built like `row`.

        Ranking within the filter rather than across the whole archive is
        what makes "similar, but only Synth" work without any extra
        machinery - the filter panel is already the way to say that.

        **Not while a run of this window reads the folders**, and refused
        with a sentence (decision of 2026-10-14 on Bericht 456, Frage 1
        (a); Aufgabe 457): the first search after every run reads the
        vectors from the index (`_structure_vectors`), which the run holds
        until it is done. A run from outside holding it is said as well
        (Frage 2 (a)).
        """
        if self._run_active:
            self._refuse_in_run(texts.SIMILAR_BUSY)
            return
        try:
            vectors = self._structure_vectors()
        except sqlite3.OperationalError:
            self._show_notice(texts.SIMILAR_LOCKED, FAILURE, topic=SIMILAR)
            return
        # The search runs: a refusal by a lock before is overcome (Aufgabe
        # 536), also where it finds nothing to compare.
        self._similar_banner.take_back(SIMILAR)
        query = vectors.get(row.file_id)
        if not query:
            # A patch without a single module has no vector because there
            # is nothing to compare, not because the index lacks one
            # (Aufgabe 415; Bericht 414, B45 and G.1 Frage 2, "a"). The row
            # says so: `module_names` is "" for it, None for an index from
            # before that column (index/build.py). A vector is empty for no
            # other readable patch (modules/similarity.structure_vector),
            # and an index with the names but without the vectors is none
            # this program made - the vectors came a day earlier.
            self._show_notice(texts.SIMILAR_NO_MODULES if row.module_names == ""
                              else texts.SIMILAR_NO_VECTORS, HINT)
            return

        # Byte-identical twins are dropped, for the same reason the
        # measurement in cli/similarity.py drops them: a copy of the patch
        # you are already holding is not a suggestion. 45.7% of the
        # non-presorted archive has one, so without this the top of the
        # list would routinely be the reference three times over (seen on
        # the first screenshot). Name relatives - an author's consecutive
        # saves - are deliberately kept: they are different patches and
        # worth hearing, though the measured 2.5x excluded them too, so
        # expect a few near-repeats the figure does not account for.
        candidates = apply_filter(self._model.all_rows, self._current_filter())
        scored = [
            (cosine(query, vectors[c.file_id]), c)
            for c in candidates
            if c.file_id != row.file_id
            and c.file_id in vectors
            and not (c.normalized_hash and c.normalized_hash == row.normalized_hash)
        ]
        scored.sort(key=lambda pair: -pair[0])

        # ...and the suggestions are deduplicated against each other too.
        # The archive holds the same patch under several paths, so without
        # this a shortlist of 50 was really about 25 patches shown twice
        # (measured on the second screenshot). The first path wins; which
        # copy you are offered does not matter, only that it is offered
        # once.
        ranked: list[PatchRow] = []
        seen: set[str] = set()
        for _, candidate in scored:
            if candidate.normalized_hash and candidate.normalized_hash in seen:
                continue
            if candidate.normalized_hash:
                seen.add(candidate.normalized_hash)
            ranked.append(candidate)
            if len(ranked) >= SIMILAR_LIMIT:
                break

        self._model.set_ranked(ranked)
        self._detail.show_row(None)
        banner = (texts.SIMILAR_BANNER_ONE.format(name=row.name) if len(ranked) == 1
                  else texts.SIMILAR_BANNER.format(name=row.name, count=len(ranked)))
        self._ranking_line.say(banner, HINT, closable=False, action=TO_LIST,
                               button_text=texts.SIMILAR_TO_LIST)
        self._update_status()

    # --- manual corrections (Arbeitspaket 9) --------------------------

    def _on_category_added(self, row: PatchRow, name: str, begriff: str | None = None,
                           feinbegriff: str | None = None) -> None:
        """A category by hand: the Oberkategorie alone - "ohne Begriff" -
        or an entry below it, as the panel's two drop-downs name it
        (Etappe H). The panel's signal says '' for "none".

        Nothing is remembered since Aufgabe 570 (B11): from 561 to 569 its
        Oberkategorie was, and the panel's first drop-down started on it at
        the next patch and after a restart."""
        begriff, feinbegriff = begriff or None, feinbegriff or None
        self._edit(row, lambda conn: edits.add_category(conn, row, name, begriff, feinbegriff,
                                                        self._vocabulary),
                   self._named([(KIND_CATEGORY, name, begriff, feinbegriff)]),
                   KIND_CATEGORY, name, added=True, begriff=begriff, feinbegriff=feinbegriff)

    def _on_category_removed(self, row: PatchRow, name: str, begriff: str | None = None,
                             feinbegriff: str | None = None) -> None:
        """`×` beside a category by hand: that one entry, and no other by
        hand of its Oberkategorie. The panel's signal says '' for "none"."""
        begriff, feinbegriff = begriff or None, feinbegriff or None
        self._edit(row, lambda conn: edits.remove_category(conn, row, name, begriff, feinbegriff),
                   self._named([(KIND_CATEGORY, name, begriff, feinbegriff)]),
                   KIND_CATEGORY, name, added=False, begriff=begriff, feinbegriff=feinbegriff)

    def _on_category_rejected(self, row: PatchRow, assignment) -> None:
        """`×` at an automatic category (Aufgabe 597, S3 of Bericht 595;
        decision (c) of 2026-10-31 on Bericht 594): the entry shown is
        removed at the file and every byte-identical copy - a second place
        with the assignment it is made from (F-6), and so named in the
        notice. One step, as `×` beside a category by hand."""
        name, begriff, feinbegriff = rejection_entry(assignment)
        self._edit(row, lambda conn: edits.reject_category(conn, row, assignment),
                   self._named([(KIND_REJECTED, name, begriff, feinbegriff)]),
                   KIND_REJECTED, name, added=True, begriff=begriff, feinbegriff=feinbegriff)

    def _on_category_unrejected(self, row: PatchRow, name: str, begriff: str | None = None,
                                feinbegriff: str | None = None) -> None:
        """"↶" at a removed automatic category (Aufgabe 597; decision B-b of
        2026-10-31 on Bericht 595, F-4): it counts again, at the file and
        every byte-identical copy - a step of its own. The panel's signal
        says '' for "none"."""
        begriff, feinbegriff = begriff or None, feinbegriff or None
        self._edit(row, lambda conn: edits.unreject_category(conn, row,
                                                             (name, begriff, feinbegriff)),
                   self._named([(KIND_REJECTED, name, begriff, feinbegriff)]),
                   KIND_REJECTED, name, added=False, begriff=begriff, feinbegriff=feinbegriff)

    @staticmethod
    def _category_text(name: str, begriff: str | None, feinbegriff: str | None) -> str:
        """How a notice names a category by hand: by its path where it has
        a Begriff ("Instrumente › Guitar"), by its Oberkategorie alone
        where it has none - as the detail panel names it
        (`detail.category_path`)."""
        if begriff is None:
            return texts.oberkategorie_label(name)
        return texts.term_path(name, begriff, feinbegriff)

    def _on_tag_added(self, row: PatchRow, tag: str) -> None:
        # Named in the form it is set in, also where it is refused: typed
        # "test 448" is the tag "test-448" (decision P6 of 2026-10-13,
        # Aufgabe 448), typed "#test" the tag "test" (Aufgabe 566, B-1;
        # `edits.tag_value`).
        value = edits.tag_value(tag)
        self._edit(row, lambda conn: edits.add_tag(conn, row, tag),
                   self._named([(KIND_TAG, value, None, None)]), KIND_TAG, value, added=True)

    def _on_tag_removed(self, row: PatchRow, tag: str) -> None:
        self._edit(row, lambda conn: edits.remove_tag(conn, row, tag),
                   self._named([(KIND_TAG, tag, None, None)]), KIND_TAG, tag, added=False)

    def _on_author_set(self, row: PatchRow, name: str) -> None:
        """The author field: the name as typed, set by hand at the one file
        of `row` (Etappe H4, Aufgabe 464). Named in the form it is set in,
        the blanks at either end taken away; empty sets nothing."""
        value = edits.author_value(name)
        if not value:
            return
        self._edit(row, lambda conn: edits.set_author(conn, row, value),
                   self._named([(KIND_AUTHOR, value, None, None)]), KIND_AUTHOR, value, added=True)

    def _on_author_removed(self, row: PatchRow, name: str) -> None:
        """`×` beside the author by hand."""
        self._edit(row, lambda conn: edits.remove_author(conn, row),
                   self._named([(KIND_AUTHOR, name, None, None)]), KIND_AUTHOR, name, added=False)

    def _on_assign_many(self, row: PatchRow | None, target: str, parts, added: bool) -> None:
        """The one button of "Selbst zuordnen" with more than one field
        filled in (Aufgabe 565, F-8; `DetailPanel.assign_requested`): each
        part (kind, value as typed, Begriff, Feinbegriff, '' for none), for
        the patch on show or the ticked patches (up to Aufgabe 568 also the
        whole folder) - in one step, undone with one Strg+Z. The values are
        taken as the ways of one field take them (`_on_tag_added`,
        `_on_author_set`, `_on_checked_tag`, ...), and named as the notice
        names them (`_named`): up to Aufgabe 565 the questions of the ticks
        and the folder put a "#" before a tag that had one typed already
        (Bericht 566, B-1)."""
        wanted = []
        for kind, value, begriff, feinbegriff in parts:
            if kind == KIND_TAG:
                value, begriff, feinbegriff = edits.tag_value(value), None, None
            elif kind == KIND_AUTHOR:
                value, begriff, feinbegriff = edits.author_value(value), None, None
            else:
                begriff, feinbegriff = begriff or None, feinbegriff or None
            wanted.append(_Part(kind, value, self._named([(kind, value, begriff, feinbegriff)]),
                                begriff, feinbegriff))
        if target == TARGET_ROW:
            self._edit_parts(row, wanted)
        else:
            self._edit_checked_parts(row, wanted, added=added)

    def _edit_parts(self, row: PatchRow, parts: list[_Part]) -> None:
        """Several fields at one patch and its duplicates, in one step
        (Aufgabe 565, F-8) - each as `_edit` writes one: the state before is
        read, the field written, refused where the patch carries it
        already. **What is refused is passed by** and the rest written; with
        nothing left the strip says why, as for one field. A run of this
        window, an index held from outside, an entry not in the vocabulary:
        nothing is written - what was written of the step so far is taken
        back first (`_took_back`). Once written, the Oberkategorie of a
        category is remembered (Aufgabe 561), and the rows of the patch and
        its duplicates are read back (`undo.refreshed`)."""
        parts = [part for part in parts if part.value]
        if self._db_path is None or row is None or not parts:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            self._detail.not_written()
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            self._detail.not_written()
            return
        written: list[tuple[_Part, object]] = []
        refused: list[_Part] = []
        partly = False
        try:
            current = row
            try:
                for part in parts:
                    state = undo.before(conn, current, part.kind, part.value, part.begriff,
                                        part.feinbegriff)
                    try:
                        current = self._write_part(conn, current, part)
                    except edits.AlreadyPresent:
                        refused.append(part)
                        continue
                    written.append((part, state))
            except (sqlite3.OperationalError, ValueError) as error:
                if not written or self._took_back(conn, [state for _part, state in written]):
                    if isinstance(error, edits.NotInVocabulary):
                        what = next(part.what for part in parts if part.kind == KIND_CATEGORY)
                        self._show_notice(_sentence(texts.EDIT_NOT_IN_VOCABULARY.format(what=what)),
                                          HINT)
                    elif isinstance(error, sqlite3.OperationalError):
                        self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
                        self._detail.not_written()
                    return
                partly = True
            if not written:
                self._show_notice(" ".join(self._refusal(part) for part in refused), HINT)
                return
            (first, _state), *rest = written
            step = undo.Step(kind=first.kind, value=first.value, added=True,
                             files=max(state.files for _part, state in written),
                             before=tuple(state for _part, state in written),
                             begriff=first.begriff, feinbegriff=first.feinbegriff,
                             also=tuple((part.kind, part.value, part.begriff, part.feinbegriff)
                                        for part, _state in rest),
                             patches=1, name=row.name, in_files=not self._model.hides_duplicates)
            self._history.push(step)
            copies = edits.copies_in(self._model.all_rows, row)
            pairs = undo.refreshed(conn, self._model.all_rows,
                                   {row.file_id, *(copy.file_id for copy in copies)})
        finally:
            conn.close()
        self._hold_row(row)
        self._model.replace_each(pairs)
        updated = next((new for _old, new in pairs if new.file_id == row.file_id), row)
        self._detail.show_row(updated)
        self._sync_filter_panel(self._model.all_rows)
        self._apply_filter(keep=True)
        self._select_row(updated)
        # Last: `_apply_filter` empties the strip.
        if partly:
            self._show_notice(texts.EDIT_LOCKED_PARTLY, FAILURE, topic=EDITING)
        else:
            self._similar_banner.offer(self._step_text(step, done=False), texts.EDIT_UNDO)
        self._keep_undo_in_reach()
        self._orphans_follow()

    def _write_part(self, conn: sqlite3.Connection, row: PatchRow, part: _Part) -> PatchRow:
        """One field at one patch, as `_on_category_added`, `_on_tag_added`
        and `_on_author_set` write it; the row as it is then."""
        if part.kind == KIND_CATEGORY:
            return edits.add_category(conn, row, part.value, part.begriff, part.feinbegriff,
                                      self._vocabulary)
        if part.kind == KIND_TAG:
            return edits.add_tag(conn, row, part.value)
        return edits.set_author(conn, row, part.value)

    @staticmethod
    def _refusal(part: _Part) -> str:
        """Why one field at one patch was not written - as `_edit` says it."""
        notice = (texts.EDIT_CATEGORY_ALREADY_BY_HAND if part.kind == KIND_CATEGORY
                  else texts.EDIT_AUTHOR_ALREADY_BY_HAND if part.kind == KIND_AUTHOR
                  else texts.EDIT_ALREADY_PRESENT)
        return _sentence(notice.format(what=part.what))

    @staticmethod
    def _took_back(conn: sqlite3.Connection, states) -> bool:
        """Put back what a step of several fields wrote before one of them
        failed (Aufgabe 565, F-8); False where that fails too - the index
        held from outside in between."""
        try:
            restore_corrections(conn, tuple(states))
        except sqlite3.OperationalError:
            return False
        return True

    def _edit(self, row: PatchRow, action, what: str, kind: str, value: str,
              *, added: bool, begriff: str | None = None,
              feinbegriff: str | None = None) -> None:
        """Write the correction, then let the list catch up.

        The connection is opened and closed around each edit rather than
        held: a GUI holding an SQLite connection open for a whole session
        is a lock waiting to happen, and one correction costs a millisecond.

        What the change is about to alter is read first, on the same
        connection, and kept as a step of the undo history (Auftrag
        Abschnitt 196, Entscheid 4); the notice then names how many files
        the change reached and offers "Rückgängig".

        `begriff` and `feinbegriff` name, with `value`, the entry of a
        category - what the state is read for and what the step is named
        by. The copies in the list follow by `edits.mirror`, which also
        hides and shows their automatic assignments (Auftrag Abschnitt
        202.2 (14)).

        **Not while a run of this window reads the folders** (decision of
        2026-10-14 on Bericht 456, Frage 1 (a); Aufgabe 457): the detail
        panel greys its ways out then (`DetailPanel.set_busy`), and a
        request that comes all the same is refused with a sentence. **A
        run from outside** holding the index is said too, and nothing is
        written (Frage 2 (a)): until Aufgabe 457 the window stood still
        five seconds and the slot died with "database is locked"
        (Bericht 456, B1). Either way the step is not in the history and
        the tag field keeps what was typed (`DetailPanel.not_written`).
        """
        if self._db_path is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            self._detail.not_written()
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            self._detail.not_written()
            return
        try:
            state = undo.before(conn, row, kind, value, begriff, feinbegriff)
            updated = action(conn)
        except sqlite3.OperationalError:
            # Nothing is written: a correction is one transaction
            # (`index/db.add_correction`, `remove_correction`).
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            self._detail.not_written()
            return
        except edits.AlreadyPresent:
            # A category is refused only as the same one by hand a second
            # time; a tag also where it stands automatically; an author
            # where the file carries that very name by hand.
            notice = (texts.EDIT_CATEGORY_ALREADY_BY_HAND if kind == KIND_CATEGORY
                      else texts.EDIT_AUTHOR_ALREADY_BY_HAND if kind == KIND_AUTHOR
                      else texts.EDIT_ALREADY_PRESENT)
            self._show_notice(_sentence(notice.format(what=what)), HINT)
            return
        except edits.NotInVocabulary:
            self._show_notice(_sentence(texts.EDIT_NOT_IN_VOCABULARY.format(what=what)), HINT)
            return
        except ValueError:
            return
        finally:
            conn.close()
        # Written: the row stays until the filter changes (E3 of Aufgabe 602).
        self._hold_row(row)
        # What the strip names beside an author (Aufgabe 465, T4 and T5):
        # the author by hand it replaced, or after `×` the one that holds
        # again - of the path or of a twin -, if any.
        other = None
        if kind == KIND_AUTHOR:
            other = (row.author if row.author_by_hand else None) if added else updated.author
        # A category removed (Aufgabe 597): whether the patch is without one
        # while it is removed - after `×`, or before "↶" - the notice says so.
        undetermined = kind == KIND_REJECTED and (updated if added else row).is_undetermined
        step = undo.Step(kind=kind, value=value, added=added, files=state.files,
                         before=(state,), begriff=begriff, feinbegriff=feinbegriff,
                         other=other, patches=1, name=row.name,
                         in_files=not self._model.hides_duplicates,
                         undetermined=undetermined)
        self._history.push(step)

        # Every byte-identical copy got the same change in the database
        # (Auftrag Abschnitt 196, Entscheid 2 and 12); the list has to show
        # it on all of them at once, not at the next read. Not an author:
        # it holds for the one file (Etappe H4, Aufgabe 464).
        copies = [] if kind == KIND_AUTHOR else edits.copies_in(self._model.all_rows, row)
        self._model.replace_each(
            [(row, updated)] + [(copy, edits.mirror(copy, row, updated)) for copy in copies]
        )
        self._detail.show_row(updated)
        # A hand-typed tag is a value the panel has never seen - "eigene"
        # on an own patch is the case Auftrag Abschnitt 19 asks for - and
        # without a pill it can be set but never filtered by.
        self._sync_filter_panel(self._model.all_rows)
        # The correction can change whether the row still passes the filter
        # - categorising an undetermined patch while "Nicht kategorisierte anzeigen"
        # is off makes it disappear, which is correct and would otherwise
        # only show up at the next filter change. **Not the row changed**:
        # it stays until then, under "ohne Kategorie" (F-5, Aufgabe 567) and
        # since Aufgabe 602 under every filter (`_hold_row`).
        self._apply_filter(keep=True)
        self._select_row(updated)
        # Last: `_apply_filter` empties the strip.
        self._similar_banner.offer(self._step_text(step, done=False), texts.EDIT_UNDO)
        self._keep_undo_in_reach()
        self._orphans_follow()

    # --- the user's own categories (Etappe I, Aufgabe 489) -------------

    def take_vocabulary(self, vocabulary: Vocabulary,
                        renamed: dict[str, str] | None = None) -> None:
        """The vocabulary of the index anew, once its list of own
        categories changed - made, renamed, deleted, or such a change
        undone: the browser shows the rows of "Eigene Kategorien" at once,
        by name (decision (15) of 2026-10-17 on Bericht 488; Bericht 488,
        B9), and the two drop-downs and every check before a category by
        hand take it. `renamed` (old name -> new one) keeps an own category
        chosen in the browser chosen under its new name."""
        self._vocabulary = vocabulary
        self._detail.set_vocabulary(vocabulary)
        if self._browser.set_vocabulary(vocabulary, renamed):
            self._apply_filter(keep=True)
        else:
            self._update_counts()
        self._on_selection_changed()

    # --- making, renaming, deleting one (Etappe I, Bau I2, Aufgabe 490) ---
    #
    # Three ways in (decision (3) of 2026-10-17 on Bericht 488): the second
    # drop-down of the detail panel makes one and assigns it to the patch
    # shown (P-c), and the window "Eigene Kategorien…" under "Bearbeiten"
    # makes, renames and deletes (P-b). The menu of an own category on the
    # right of the column browser (U-a) is gone since Aufgabe 496 (decision
    # of 2026-10-18: U-a lifted). All of them end
    # in the three methods below: ask, read, write in `ui/edits.py`, keep the
    # step (decision (4)) - as `_edit` does, and not while a run reads the
    # folders.

    def open_user_categories(self) -> UserCategoriesDialog:
        """"Eigene Kategorien…" in the menu "Bearbeiten" (P-b): the own
        categories by name with the number of their patches, and "Neu…",
        "Umbenennen…", "Löschen…". Shown with `show()` and returned, and one
        at a time, like the list "Zuordnungen ohne Patch": one still open is
        brought to the front."""
        for dialog in self.findChildren(
                UserCategoriesDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if dialog.isVisible():
                bring_to_front(dialog)
                return dialog
        dialog = UserCategoriesDialog(parent=self)
        dialog.new_requested.connect(self.create_user_category)
        dialog.rename_requested.connect(self.rename_user_category)
        dialog.delete_requested.connect(self.delete_user_category)
        dialog.show_list(None if self._run_active else self._user_category_entries(),
                         busy=self._run_active)
        dialog.show()
        return dialog

    def _user_category_entries(self) -> list[tuple[str, int]] | None:
        """(name, patches) of each own category, by name - what the window
        "Eigene Kategorien" lists; None where the index cannot be read just
        now. The number is the one the question before deleting names
        (`db.user_category_count`): the patches that carry it.

        Read on a connection of its own, opened and closed, as
        `_loose_rows` reads; not while a run of this window is under way."""
        if self._db_path is None:
            return []
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            return None
        try:
            names = [term.begriff for term in index_vocabulary(conn).terms(MYPATCHES)]
            return [(name, user_category_count(conn, name).groups) for name in names]
        except sqlite3.OperationalError:
            return None
        finally:
            conn.close()

    def _user_categories_follow(self, chosen: str | None = None) -> None:
        """An open window "Eigene Kategorien" follows what happened, as the
        list "Zuordnungen ohne Patch" does (`_orphans_follow`): a run that
        began makes it wait; otherwise it shows what the index holds now,
        with `chosen` chosen."""
        for dialog in self.findChildren(
                UserCategoriesDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if not dialog.isVisible():
                continue
            if self._run_active:
                dialog.set_busy(True)
            else:
                dialog.show_list(self._user_category_entries(), busy=False, chosen=chosen)

    def _asked_from(self) -> QWidget:
        """Where a question about an own category stands: over the window
        "Eigene Kategorien" when it was asked there, over this window
        otherwise."""
        sender = self.sender()
        return sender if isinstance(sender, UserCategoriesDialog) else self

    def _ask_name(self, *, title: str, label: str, yes: str, text: str = "",
                  hint: str = "", renaming: str | None = None) -> str | None:
        """The name for an own category, typed in a window of its own; None
        where it was cancelled. A name refused by decision (14) keeps the
        window open with the reason (`NameDialog`). Checked against the own
        categories this window knows - those of its vocabulary, which it
        takes anew after every change - and written only after
        `ui/edits.py` checked it once more against the index."""
        names = [term.begriff for term in self._vocabulary.terms(MYPATCHES)]
        dialog = own_categories.NameDialog(
            self._asked_from(), title=title, label=label, yes=yes, names=names, text=text,
            hint=hint, check=lambda typed: edits.user_category_name(typed, names, renaming))
        self._exec_dialog(dialog)
        # As after the question for the ticked patches (`_confirm_checked`):
        # Strg+Z is to work the moment it is answered.
        self.activateWindow()
        return dialog.name

    def _on_user_category_requested(self, row: PatchRow | None) -> None:
        """"+ Neue eigene Kategorie…" in the detail panel: for the patch on
        show (P-c), or - while anything is ticked - for the ticked patches,
        after the question of the one button (decision E-4 of 2026-10-28,
        Aufgabe 566; up to 565 it only made the category then, S-10)."""
        if self._model.selection_count:
            self.create_user_category(checked=True)
        else:
            self.create_user_category(row)

    def create_user_category(self, row: PatchRow | None = None, *,
                             checked: bool = False, text: str = "") -> None:
        """Make an own category - in the window "Eigene Kategorien" with no
        patch (P-b), or from the second drop-down of the detail panel and
        assigned to `row` at once (P-c), at the patch and every
        byte-identical copy (decision (6) (a)). **One step either way**
        (decision (4)): the step holds the name as absent and, for P-c, the
        state of the assignment before it; one Rückgängig takes both back.

        **`checked`: for the ticked patches** (decision E-4, Aufgabe 566):
        made first, then the question the one button asks for the ticked
        patches (`_confirm_checked`) - with the new category it needs the
        vocabulary that holds it -, and after a yes assigned to them and
        their copies, one step with the making. "Abbrechen" leaves it made,
        and that is the step (Setzung).

        Making and assigning are two writes. Where the second meets an index
        held from outside, the own category stays made and is the step
        alone; the notice says that nothing was assigned (Setzung).

        `text`: the name the window starts with - typed in the frame at the
        cell (Aufgabe 601, E1); empty from everywhere else."""
        if self._db_path is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        if checked:
            count, files = self._model.selection_count, not self._model.hides_duplicates
            key = "USER_CATEGORY_NEW_FOR_CHECKED" + ("_FILES" if files else "")
            hint = (getattr(texts, key + "_ONE") if count == 1
                    else getattr(texts, key).format(count=grouped(count)))
        else:
            hint = texts.USER_CATEGORY_NEW_FOR.format(name=row.name) if row is not None else ""
        name = self._ask_name(
            title=texts.USER_CATEGORY_NEW_TITLE, label=texts.USER_CATEGORY_NEW_LABEL,
            yes=texts.USER_CATEGORY_NEW_YES, text=text, hint=hint)
        if name is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        locked = False
        try:
            try:
                before = undo.before_user_categories(conn, name)
                name = edits.create_user_category(conn, name)
            except sqlite3.OperationalError:
                self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
                return
            except edits.NameRefused:
                # Another window of this index took the name meanwhile.
                return
            vocabulary = index_vocabulary(conn)
            files, pairs = 0, []
            if row is not None:
                try:
                    state = undo.before(conn, row, KIND_CATEGORY, MYPATCHES, name)
                    edits.add_category(conn, row, MYPATCHES, name, vocabulary=vocabulary)
                except sqlite3.OperationalError:
                    locked = True
                else:
                    before += (state,)
                    files = state.files
                    reached = {row.file_id} | {copy.file_id for copy in
                                               edits.copies_in(self._model.all_rows, row)}
                    pairs = undo.refreshed(conn, self._model.all_rows, reached)
        finally:
            conn.close()
        refused = None
        patches, in_files = None, False
        if checked:
            files, pairs, states, refused, patches = self._assign_new_to_checked(name, vocabulary)
            before += states
            in_files = not self._model.hides_duplicates
        # With ticks the notice counts the patches first (decision on G-1 of
        # Bericht 566, F-2; Aufgabe 567): `checked`, `patches`, `in_files`.
        # At one patch it names the patch first (B13, Aufgabe 570): `name`.
        if row is not None and files:
            in_files = not self._model.hides_duplicates
            self._hold_row(row)
        step = undo.Step(kind=KIND_CATEGORY, value=MYPATCHES, added=True, files=files,
                         before=before, begriff=name, change=undo.CREATED,
                         checked=bool(checked and files), patches=patches, in_files=in_files,
                         name=row.name if row is not None else "")
        self._after_own_change(step, pairs, vocabulary)
        if locked or refused == "locked":
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
        elif refused == "busy":
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)

    def _assign_new_to_checked(self, name: str, vocabulary: Vocabulary):
        """The own category `name`, just made, for the ticked patches
        (`create_user_category`, decision E-4 of Aufgabe 566): read what it
        reaches, ask as the one button asks, read again and write - as
        `_edit_checked` does, with the vocabulary that holds the new name.
        (files changed, the rows read back, the state before for the step,
        None - or "locked" / "busy" where nothing was assigned for that
        reason -, the patches reached as `_edit_reach` counts them: groups
        under "Duplikate ausblenden", the ticked files without it)."""
        ticked = [r.file_id for r in self._model.selected_rows()]
        what = self._named([(KIND_CATEGORY, MYPATCHES, name, None)])

        def reach_of(conn):
            return edits.checked_reach(conn, ticked, KIND_CATEGORY, MYPATCHES, name, None,
                                       vocabulary)

        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            return 0, [], (), "locked", 0
        try:
            reach = reach_of(conn)
        except sqlite3.OperationalError:
            return 0, [], (), "locked", 0
        finally:
            conn.close()
        if not reach.in_folder or not self._confirm_checked(reach, what, added=True):
            return 0, [], (), None, 0
        if self._run_active:
            return 0, [], (), "busy", 0
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            return 0, [], (), "locked", 0
        try:
            try:
                reach = reach_of(conn)
                changed = edits.change_folder(conn, reach, added=True)
            except sqlite3.OperationalError:
                return 0, [], (), "locked", 0
            pairs = undo.refreshed(conn, self._model.all_rows, changed)
        finally:
            conn.close()
        patches = (len(changed & set(reach.file_ids)) if not self._model.hides_duplicates
                   else len({self._model.group_of(i) for i in changed}))
        return len(changed), pairs, (reach.state,), None, patches

    def rename_user_category(self, name: str) -> None:
        """Give the own category `name` another name - asked "Neuer Name für
        „…“:" with the old name chosen (Bericht 488, C3), at every patch that
        carries it and in its assignments without a patch, one step. The
        same name - also with blanks at its edges - changes nothing and is
        no step; only the case of its letters is a change (Bericht 489,
        S5). Chosen in the browser, it stays chosen under its new name."""
        if self._db_path is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        new = self._ask_name(
            title=texts.USER_CATEGORY_RENAME_TITLE,
            label=texts.USER_CATEGORY_RENAME_LABEL.format(name=name),
            yes=texts.USER_CATEGORY_RENAME_YES, text=name, renaming=name)
        if new is None or new == name:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        try:
            try:
                before = undo.before_user_categories(conn, name, new)
                new, touched = edits.rename_user_category(conn, name, new)
            except sqlite3.OperationalError:
                self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
                return
            except (edits.NameRefused, KeyError):
                return
            pairs = undo.refreshed(conn, self._model.all_rows, touched)
            vocabulary = index_vocabulary(conn)
        finally:
            conn.close()
        step = undo.Step(kind=KIND_CATEGORY, value=MYPATCHES, added=True, files=len(touched),
                         before=before, begriff=new, other=name, change=undo.RENAMED)
        self._after_own_change(step, pairs, vocabulary, {name: new})

    def delete_user_category(self, name: str) -> None:
        """Delete the own category `name` after the question of Bericht
        488, C3 (decision (3)) - with its assignments at every patch and
        those without a patch (decision (6) (b) (i)) -, one step.

        **Read, ask, write**, as for the ticked patches (`_edit_reach`): what
        the question counts is read on a connection that is closed again
        before it - the question waits for a person -, and the deletion
        reports what really went (`db.delete_user_category`)."""
        if self._db_path is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        try:
            count = user_category_count(conn, name)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        finally:
            conn.close()
        box, yes = own_categories.delete_box(self._asked_from(), name, count, orphans.menu_path())
        self._exec_dialog(box)
        self.activateWindow()
        if box.clickedButton() is not yes:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        try:
            try:
                before = undo.before_user_categories(conn, name)
                counted, touched = edits.delete_user_category(conn, name)
            except sqlite3.OperationalError:
                self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
                return
            except KeyError:
                return
            pairs = undo.refreshed(conn, self._model.all_rows, touched)
            vocabulary = index_vocabulary(conn)
        finally:
            conn.close()
        step = undo.Step(kind=KIND_CATEGORY, value=MYPATCHES, added=False, files=counted.files,
                         before=before, begriff=name, change=undo.DELETED, loose=counted.loose)
        self._after_own_change(step, pairs, vocabulary)

    def _after_own_change(self, step: undo.Step, pairs, vocabulary: Vocabulary,
                          renamed: dict[str, str] | None = None) -> None:
        """What follows a change to the list of own categories: the step in
        the history, the rows it reached, the vocabulary anew - the browser,
        the two drop-downs and every check take it (`take_vocabulary`) -,
        the patch that was chosen chosen again, and the notice with
        "Rückgängig", as after `_edit`.

        **Deleted, a patch the list no longer shows is not shown either**
        (Aufgabe 491, S-5): the detail panel stays empty, as after any
        change of the filter that takes the shown patch out of the list
        (measured, Bericht 491). Until then it went on showing the patch
        whose row was gone. Rückgängig already did what a filter does - no
        row chosen, the panel empty - and is left as it is."""
        chosen = self._selected_file_id()
        self._history.push(step)
        self._model.replace_each(pairs)
        self.take_vocabulary(vocabulary, renamed)
        self._sync_filter_panel(self._model.all_rows)
        self._apply_filter(keep=True)
        if chosen is not None:
            again = next((r for r in self._model.all_rows if r.file_id == chosen), None)
            if again is not None and step.change == undo.DELETED:
                self._select_listed(again)
            elif again is not None:
                self._select_row(again)
        # Last: `_apply_filter` empties the strip.
        self._similar_banner.offer(self._step_text(step, done=False), texts.EDIT_UNDO)
        self._keep_undo_in_reach()
        self._orphans_follow()
        if step.change != undo.DELETED:
            for dialog in self.findChildren(
                    UserCategoriesDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
                dialog.choose(step.begriff)

    # --- for many patches at once (Etappe H3, Aufgabe 446; Aufgabe 491) --

    def _carried_by_hand(self, target: str, row: PatchRow | None) -> frozenset:
        """What "Entfernen…" could take away from the ticked patches
        (decision B-2 of 2026-10-28, Aufgabe 566): every category, tag and
        author by hand of the ticked patches - (kind, value, Begriff,
        Feinbegriff), '' for none. The panel greys the button out while the
        fields name none of them; up to Aufgabe 565 it could be pressed for
        anything filled in, and the strip said afterwards that there was
        nothing to remove. `target` is `TARGET_CHECKED`; up to Aufgabe 568
        it could also name the folder of `row`, whose way is gone (E-5).

        Read in the rows the list holds, not in the index: the panel asks
        when the ticks change, and a read of the folders may be writing to
        the index meanwhile. A copy carries what its patch carries by hand
        (Auftrag Abschnitt 196, Entscheid 2), so the ticked rows stand for
        their copies."""
        if self._db_path is None or target != TARGET_CHECKED:
            return frozenset()
        carried = set()
        for r in self._model.selected_rows():
            for assignment in r.stored_assignments:
                if assignment.manual:
                    name, begriff, feinbegriff = manual_entry(assignment)
                    carried.add((KIND_CATEGORY, name, begriff or "", feinbegriff or ""))
            carried.update((KIND_TAG, tag.tag, "", "") for tag in r.tags if tag.manual)
            if r.author_by_hand:
                carried.add((KIND_AUTHOR, r.author, "", ""))
        return frozenset(carried)

    def _edit_reach(self, row: PatchRow | None, parts: list[_Part], *, added: bool, reach_of,
                    confirm, empty: str, all_by_hand: str, none_by_hand: str) -> None:
        """Set a category, a tag or an author by hand on many files, or take
        it back from them - the ticked patches of the list (Aufgabe 491, M1;
        `_edit_checked_parts`), one field or several (Aufgabe 565, F-8): read
        (`reach_of`, for each part), say where there is nothing to do
        (`empty`, `all_by_hand`, `none_by_hand` - for several, the sentence
        of each), ask (`confirm`, with every reach), read again and write
        each part in one transaction (`edits.change_folder`), keep one step,
        let the list follow. `row` is the patch on show, None for none
        (ticks without one, Aufgabe 565). Made for a whole folder (Etappe
        H3, Aufgabe 446; decisions of 2026-10-11 on Bericht 438, Frage 2),
        whose way is gone since Aufgabe 569 (E-5): a folder is a selection.

        **Read, ask, read again, write.** What the change would reach is
        read first and the connection closed again: the question is modal
        and waits for a person, and a connection held meanwhile is the lock
        `_edit` warns of. After a yes the reach is read once more on the
        connection that writes - a read of the folders may have come in
        while the question stood, and file ids from before it are not to
        be trusted (`index/db._CORRECTIONS_TABLE`). That second reading is
        the state the step puts back.

        **The list follows in one pass** (`undo.refreshed`): the rows of
        the changed files are read back together. `_edit` looks for the
        copies of its one row by walking all rows; done for each of
        thousands of files that is the walk Bericht 438, D.2 measured in
        minutes.

        **Not while a run reads the folders, and said when the index is
        held from outside** - as at one patch (`_edit`; Aufgabe 457). A run
        that began while the question stood is asked for again after it,
        as `_delete_orphans` does: the question waits for a person.

        **A part with nothing to do is passed by** - it is named in the
        question, with how many carry it already - and not named in the
        step. **Several parts, one of them refused** because a read began or
        the index is held from outside: what was written of the step is
        taken back, and nothing is changed (`_took_back`); where even that
        is refused, the written part is the step and the strip says so."""
        parts = [part for part in parts if part.value]
        if self._db_path is None or not parts:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        try:
            reaches = [reach_of(conn, part) for part in parts]
        except edits.NotInVocabulary:
            what = next(part.what for part in parts if part.kind == KIND_CATEGORY)
            self._show_notice(_sentence(texts.EDIT_NOT_IN_VOCABULARY.format(what=what)), HINT)
            return
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        finally:
            conn.close()
        if not reaches[0].in_folder:
            self._show_notice(empty, HINT)
            return
        idle = (all_by_hand if added else none_by_hand)
        if all((reach.by_hand == reach.state.files) if added else not reach.by_hand
               for reach in reaches):
            self._show_notice(" ".join(_sentence(idle.format(what=part.what)) for part in parts),
                              HINT)
            return
        if not confirm(reaches):
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_BUSY_REFUSED)
            return

        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
            return
        partly = False
        step = None
        try:
            written: list[tuple[_Part, object, set[int]]] = []
            try:
                reaches = [reach_of(conn, part) for part in parts]
                for part, reach in zip(parts, reaches):
                    # One transaction (`index/db.add_corrections`):
                    # refused, nothing of it is written.
                    written.append((part, reach, edits.change_folder(conn, reach, added=added)))
            except sqlite3.OperationalError:
                done = [reach.state for _part, reach, changed in written if changed]
                if not done or self._took_back(conn, done):
                    self._show_notice(texts.EDIT_LOCKED, FAILURE, topic=EDITING)
                    return
                partly = True
            done = [(part, reach) for part, reach, changed in written if changed]
            changed = set().union(*(changed for _part, _reach, changed in written))
            # Written: the step is in the history before the rows are read
            # back, whatever the reading back meets (as `undo_last_edit`).
            # Duplicates among the changed files: two changed files of one
            # group (Aufgabe 498, B3 (7)).
            duplicates = len({self._model.group_of(i) for i in changed}) < len(changed)
            # As "Gilt für" and the question count them (Aufgabe 565, B5):
            # the ticked patches - groups under "Duplikate ausblenden", files
            # without it; kept in the step for its notice made and undone
            # (Aufgabe 566).
            model = self._model
            in_files = not model.hides_duplicates
            patches = (len(changed & set(reaches[0].file_ids)) if in_files
                       else len({model.group_of(i) for i in changed}))
            if done:
                (first, _reach), *rest = done
                step = undo.Step(kind=first.kind, value=first.value, added=added,
                                 files=len(changed),
                                 before=tuple(reach.state for _part, reach in done),
                                 begriff=first.begriff, feinbegriff=first.feinbegriff,
                                 checked=True, duplicates=duplicates,
                                 also=tuple((part.kind, part.value, part.begriff, part.feinbegriff)
                                            for part, _reach in rest),
                                 patches=patches, in_files=in_files,
                                 author_files=sum(len(changed_) for part, _reach, changed_ in written
                                                  if part.kind == KIND_AUTHOR))
                self._history.push(step)
            pairs = undo.refreshed(conn, self._model.all_rows, changed)
        finally:
            conn.close()
        if not changed:
            return

        self._model.replace_each(pairs)
        shown = (None if row is None
                 else next((new for _old, new in pairs if new.file_id == row.file_id), row))
        self._detail.show_row(shown)
        self._sync_filter_panel(self._model.all_rows)
        self._apply_filter(keep=True)
        if shown is not None:
            self._select_row(shown)
        # Last: `_apply_filter` empties the strip.
        if partly:
            self._show_notice(texts.EDIT_LOCKED_PARTLY, FAILURE, topic=EDITING)
        else:
            self._similar_banner.offer(self._step_text(step, done=False), texts.EDIT_UNDO)
        self._keep_undo_in_reach()
        self._orphans_follow()

    def _confirm_parts(self, parts: list[_Part], reaches, *, added: bool) -> bool:
        """The question before the ticked patches get one field
        (`_confirm_checked`) or several (Aufgabe 565, F-8;
        `folder_ask.many_box`) - one question that names all of them."""
        if len(parts) == 1:
            return self._confirm_checked(reaches[0], parts[0].what, added=added)
        items = [(reach, self._named([part])) for part, reach in zip(parts, reaches)]
        model = self._model
        box, yes = folder_ask.many_box(
            self, items, self._named(parts), added=added,
            outsides=[self._checked_outside(reach, added=added) for reach in reaches],
            group_of=model.group_of if model.hides_duplicates else None)
        self._exec_dialog(box)
        self.activateWindow()
        return box.clickedButton() is yes

    @staticmethod
    def _named(parts: Iterable) -> str:
        """Fields as the notice strip and the question name them, each with
        the word of its kind (decision E-3 of 2026-10-28, Aufgabe 566;
        Aufgabe 565, B5): Kategorie „Bass › Bass Carpet“, Tag „#warm“, Autor
        „Name“ - several with ", " and " und ". `parts` are `_Part`s or
        (kind, value, Begriff, Feinbegriff). Lower case in English
        ("category “…”"); a sentence that begins with it is given its
        capital by `_sentence`."""
        names = []
        for part in parts:
            kind, value, begriff, feinbegriff = (
                (part.kind, part.value, part.begriff, part.feinbegriff)
                if isinstance(part, _Part) else part)
            if kind == KIND_TAG:
                names.append(texts.EDIT_WHAT_TAG.format(what=value))
            elif kind == KIND_AUTHOR:
                names.append(texts.EDIT_WHAT_AUTHOR.format(what=value))
            else:
                names.append(texts.EDIT_WHAT_CATEGORY.format(
                    what=MainWindow._category_text(value, begriff, feinbegriff)))
        if len(names) == 1:
            return names[0]
        return texts.EDIT_JOIN.join(names[:-1]) + texts.EDIT_JOIN_LAST + names[-1]

    # --- for the ticked patches (Aufgabe 491, M1) ----------------------

    def _checked_count(self) -> tuple[int, int, bool] | None:
        """(ticked, of them outside the current filter, counted in files?) -
        "Gilt für" in the detail panel (M-3, M-6; Aufgabe 565; two lines
        since Aufgabe 569, E-2). The ticks are held by file id in the model,
        over every change of the filter (M-4). Under "Duplikate ausblenden"
        patches, otherwise files - the number on "Auswahl exportieren"
        (`selection_count`; Aufgabe 495, Punkte 1 and 2). None without an
        index: nothing counts as ticked in the panel then, as nothing could
        be written."""
        if self._db_path is None:
            return None
        model = self._model
        return model.selection_count, model.selected_outside, not model.hides_duplicates

    def _on_ticks_changed(self, _count: int) -> None:
        # The header box follows every tick (B6, Aufgabe 570). Up to 569 it
        # was told only in `_update_status` - after a filter, a run, the
        # header box itself -, and a tick in a row left it as it stood: empty
        # with three of ten ticked (measured, Bericht 570).
        self._table.horizontalHeader().set_state(self._model.selection_state())
        self._detail.refresh_checked()

    def _on_checked_category(self, row: PatchRow, name: str, begriff: str, feinbegriff: str,
                             added: bool) -> None:
        """"Den 3 ausgewählten zuordnen…" or "Bei den 3 ausgewählten
        entfernen…" (Aufgabe 565; in the box "Ausgewählte Patches" up to
        564), with a category chosen in the panel's two drop-downs and
        nothing else filled in. '' is "none". `row` is None where no patch
        is on show."""
        begriff, feinbegriff = begriff or None, feinbegriff or None
        self._edit_checked(row, KIND_CATEGORY, name,
                           self._named([(KIND_CATEGORY, name, begriff, feinbegriff)]),
                           added=added, begriff=begriff, feinbegriff=feinbegriff)

    def _on_checked_tag(self, row: PatchRow, tag: str, added: bool) -> None:
        """The same with a tag in the panel's tag field."""
        value = edits.tag_value(tag)
        self._edit_checked(row, KIND_TAG, value, self._named([(KIND_TAG, value, None, None)]),
                           added=added)

    def _on_checked_author(self, row: PatchRow | None, name: str, added: bool) -> None:
        """The same with a name in the panel's author field (decision F-1
        of 2026-10-28, Aufgabe 569): at each ticked file and no copy, after
        the question for an author (`folder_ask._author_question`) - as the
        way of a whole folder set it up to Aufgabe 568 (Etappe H4, Aufgabe
        464). Up to 568 the ticks were no way to set an author (M-1)."""
        value = edits.author_value(name)
        self._edit_checked(row, KIND_AUTHOR, value,
                           self._named([(KIND_AUTHOR, value, None, None)]), added=added)

    def _edit_checked(self, row: PatchRow, kind: str, value: str, what: str, *, added: bool,
                      begriff: str | None = None, feinbegriff: str | None = None) -> None:
        """Set a category, a tag or an author by hand on every ticked patch
        of the list, or take it back from them - a category or a tag at
        every byte-identical copy, an author at the ticked files alone
        (F-1, Aufgabe 569) -, after a question that names the numbers, in
        one step (Aufgabe 491, M-2, M-6, M-7; `_edit_reach`, read by
        `edits.checked_reach`, written by `edits.change_folder`), with the
        refusals while a run reads the folders or the index is held. Taking
        back takes only what was set by hand; automatic assignments stay.
        The ticks stay where they are (M-4)."""
        self._edit_checked_parts(row, [_Part(kind, value, what, begriff, feinbegriff)],
                                 added=added)

    def _edit_checked_parts(self, row: PatchRow | None, parts: list[_Part], *,
                            added: bool) -> None:
        """`_edit_checked` for one field or several (Aufgabe 565, F-8): one
        question that names all of them, one step."""
        ticked = [r.file_id for r in self._model.selected_rows()]
        self._edit_reach(
            row, parts, added=added,
            reach_of=lambda conn, part: edits.checked_reach(
                conn, ticked, part.kind, part.value, part.begriff, part.feinbegriff,
                self._vocabulary),
            confirm=lambda reaches: self._confirm_parts(parts, reaches, added=added),
            empty=texts.CHECKED_EMPTY, all_by_hand=texts.CHECKED_ALL_BY_HAND,
            none_by_hand=texts.CHECKED_NONE_BY_HAND)

    def _confirm_checked(self, reach: edits.FolderReach | edits.AuthorReach, what: str, *,
                         added: bool) -> bool:
        """The question before a change on the ticked patches; True means
        *do it*. Modal on purpose, like `SettingsDialog.confirm_remove`: a
        question that does not stop and wait is none. Run through
        `_exec_dialog`, which a headless test replaces. It names the number
        of ticks the filter does not list (M-6). Counted as the box counts: patches under "Duplikate
        ausblenden", files without it (Aufgabe 495, Punkte 1 and 2).

        **Before a removal only those that carry it by hand** (Aufgabe 498,
        B3 (6)): the line says "N davon" under the line that counts them,
        and a tick outside the filter that does not carry it is not
        changed."""
        model = self._model
        group_of = model.group_of if model.hides_duplicates else None
        box, yes = folder_ask.checked_box(self, reach, what, added=added,
                                          outside=self._checked_outside(reach, added=added),
                                          group_of=group_of)
        self._exec_dialog(box)
        # The question had the keyboard, and Strg+Z is to work the moment
        # it is answered. A window manager hands the keyboard back to this
        # window; where none does - the offscreen platform has none - a
        # Strg+Z right after a yes went nowhere (measured, Aufgabe 446).
        # So the window asks for it itself.
        self.activateWindow()
        return box.clickedButton() is yes

    def _checked_outside(self, reach: edits.FolderReach | edits.AuthorReach, *,
                         added: bool) -> int:
        """How many of the ticks the question names lie outside the filter,
        counted as the box counts: patches under "Duplikate ausblenden",
        files without it - before a removal only those that carry it. An
        author counts the ticked files (F-1, Aufgabe 569): those of them
        outside, and before a removal those that carry the name by hand."""
        model = self._model
        if isinstance(reach, edits.AuthorReach):
            beyond = model.selected_outside_ids() & set(reach.file_ids)
            if added:
                return len(beyond)
            return sum(1 for r in model.selected_rows()
                       if r.file_id in beyond and r.author_by_hand and r.author == reach.value)
        group_of = model.group_of if model.hides_duplicates else None
        if added:
            reached = (reach.in_folder if group_of is None
                       else len({group_of(i) for i in reach.file_ids}))
            return min(model.selected_outside, reached)
        # As the line above counts them: the ticked files that carry it, or
        # the groups any file of which carries it.
        carrying = {row[1] for row in reach.state.derived}
        beyond = model.selected_outside_ids()
        if group_of is None:
            return len(carrying & beyond)
        return len({group_of(i) for i in carrying} & {group_of(i) for i in beyond})

    def clear_ticks(self) -> None:
        """"Auswahl aufheben" below the one button of the detail panel (Aufgabe
        491, M-5; the wording since Aufgabe 494, N-1): every tick goes -
        also those the current filter does not list -, and the notice strip
        says how many. The export is the same as ever; "Auswahl exportieren"
        has no number afterwards. Not a step of Rückgängig: a tick is no
        correction (a Setzung). The patch on show stays chosen where the
        list still shows it.

        **Asked first only where ticks outside the filter go too**
        (decision of 2026-10-18 on Bericht 491, S-j (b); Aufgabe 494, N-3):
        those are the ones nobody sees go. "Abbrechen" is the default;
        without any outside it goes at once, as before.

        Counted as the box counts: patches under "Duplikate ausblenden",
        files without it (Aufgabe 495, Punkte 1 and 2)."""
        model = self._model
        count, outside, files = (model.selection_count, model.selected_outside,
                                 not model.hides_duplicates)
        if not count:
            return
        if outside:
            box, yes = folder_ask.clear_box(self, count, outside, files)
            self._exec_dialog(box)
            self.activateWindow()
            if box.clickedButton() is not yes:
                return
        chosen = self._selected_file_id()
        self._model.clear_selection()
        if chosen is not None:
            again = next((r for r in self._model.all_rows if r.file_id == chosen), None)
            if again is not None:
                self._select_listed(again)
        if count == 1 and files:
            text = (texts.CHECKED_CLEARED_FILES_ONE_OUTSIDE if outside
                    else texts.CHECKED_CLEARED_FILES_ONE)
        elif count == 1:
            text = texts.CHECKED_CLEARED_ONE_OUTSIDE if outside else texts.CHECKED_CLEARED_ONE
        elif outside:
            text = (texts.CHECKED_CLEARED_FILES_OUTSIDE if files
                    else texts.CHECKED_CLEARED_OUTSIDE).format(count=grouped(count),
                                                               outside=grouped(outside))
        else:
            text = (texts.CHECKED_CLEARED_FILES if files
                    else texts.CHECKED_CLEARED).format(count=grouped(count))
        self._notice(text, SUCCESS)
        self._update_status()

    def _keep_undo_in_reach(self) -> None:
        """Give the keyboard to the list after a hand-made change.

        The button or field that was clicked has just been rebuilt away,
        and Qt passes the focus down the chain - measured (Aufgabe 354): to
        the search field, every time. A QLineEdit keeps Strg+Z for its own
        text, so the next Strg+Z would have undone nothing but typing. The
        list is where the changed row is selected, and it leaves Strg+Z to
        the window."""
        self._table.setFocus(Qt.FocusReason.OtherFocusReason)

    def undo_last_edit(self) -> None:
        """Strg+Z and the strip's "Rückgängig": undo the newest step.

        Nothing to undo does nothing - no notice, no error. The step leaves
        the history only once the database has taken the undo; a failure
        keeps it there to be tried again.

        **Not while a run of this window reads the folders**, and said
        when a run from outside holds the index (decisions of 2026-10-14
        on Bericht 456, Frage 1 (a) and 2 (a); Aufgabe 457): a sentence,
        the index not opened, and the step stays in the history."""
        step = self._history.last()
        if step is None or self._db_path is None:
            return
        if self._run_active:
            self._refuse_in_run(texts.EDIT_UNDO_BUSY)
            return
        chosen = self._selected_file_id()
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            self._show_notice(texts.EDIT_UNDO_LOCKED, FAILURE, topic=EDITING)
            return
        try:
            try:
                touched = restore_corrections(conn, step.before)
            except sqlite3.OperationalError:
                # One transaction (`index/db.restore_corrections`): refused,
                # nothing of it is written, and the step stays.
                self._show_notice(texts.EDIT_UNDO_LOCKED, FAILURE, topic=EDITING)
                return
            # Written: the step leaves the history before the rows are read
            # back - apart from `undo.undo`, which does both - whatever the
            # reading back meets.
            self._history.drop_last()
            pairs = undo.refreshed(conn, self._model.all_rows, touched)
            # A step that changed the list of own categories changed the
            # vocabulary of the index too (Etappe I, Aufgabe 489).
            vocabulary = index_vocabulary(conn) if step.change is not None else None
        finally:
            conn.close()
        self._model.replace_each(pairs)
        if vocabulary is not None:
            self.take_vocabulary(vocabulary, {step.begriff: step.other}
                                 if step.change == undo.RENAMED else None)
        self._sync_filter_panel(self._model.all_rows)
        self._apply_filter(keep=True)
        if chosen is not None:
            again = next((r for r in self._model.all_rows if r.file_id == chosen), None)
            if again is not None:
                self._select_row(again)
        self._show_notice(self._step_text(step, done=True), SUCCESS, topic=EDITING)
        self._keep_undo_in_reach()
        self._orphans_follow()

    def _selected_file_id(self) -> int | None:
        indexes = self._table.selectionModel().selectedRows()
        return self._model.row_at(indexes[0]).file_id if indexes else None

    @staticmethod
    def _step_text(step: undo.Step, *, done: bool, patches: int | None = None,
                   name: str = "", in_files: bool = False) -> str:
        """The notice for a step, when made (`done` False) or undone.

        **Made, it counts the patches first and the files after** (Aufgabe
        565, B5; decision F-7 of 2026-10-28 on Bericht 564, B4): "Kategorie
        „Bass › Bass Carpet“ den 3 ausgewählten Patches zugeordnet – mit
        ihren Duplikaten 6 Dateien." - as "Gilt für" and the question count
        them. `patches` are those the step
        reached - at one patch 1, its name `name` -, `in_files` says the list
        counts files ("Duplikate ausblenden" off); the files (`step.files`)
        follow only where more were changed than that, the duplicates. Each
        defaults to what the step keeps (`Step.patches`, `name`,
        `in_files`). Up to Aufgabe 568 a folder had sentences of its own,
        "allen 19 Patches im Ordner „…“" (decision E-2, Aufgabe 566).

        **An author among other fields has a sentence of its own** (decision
        E-3, Aufgabe 566; Bericht 565, BF-1): it holds for the one file, or
        the ticked files (F-1, Aufgabe 569; up to 568 the files in the
        folder), and not for the duplicates the first sentence counts.

        **Undone, it is the notice of the other way round** behind
        "Rückgängig:" (decision E-6, Aufgabe 566): "Rückgängig: Kategorie
        „…“ bei den 3 ausgewählten Patches entfernt – mit ihren Duplikaten 6
        Dateien." Up to Aufgabe 565 it counted the files alone.

        A step that changed the list of own categories has notices of its
        own (`user_categories.notice`; Aufgabe 490): it names the own
        category by its name, not as a category set at files. **Made in the
        frame at the cell with something marked** (Aufgabe 601, E2) the
        sentence of making it comes first, then that of the frame:
        "Eigene Kategorie „R“ angelegt. Beim Patch „P“: Eigene Kategorien › R
        zugeordnet; Lead entfernt." - undone, "Rückgängig: eigene Kategorie
        „R“ wieder entfernt. Beim Patch „P“: … entfernt; Lead gilt wieder."
        (Setzung)."""
        if step.change == undo.CREATED and step.changed:
            key = "USER_CATEGORY_UNDONE_CREATED" if done else "USER_CATEGORY_CREATED"
            frame = MainWindow._frame_sentence(step, done=done, name=step.name,
                                               in_files=step.in_files)
            return f"{getattr(texts, key).format(name=step.begriff)} {_sentence(frame)}"
        if step.change is not None:
            return own_categories.notice(step, done=done)
        sentences = MainWindow._made_sentences(
            step, done=done, patches=step.patches if patches is None else patches,
            name=name or step.name, in_files=in_files or step.in_files)
        if done:
            sentences[0] = texts.EDIT_UNDONE.format(text=sentences[0])
        return " ".join(_sentence(text) for text in sentences)

    @staticmethod
    def _made_sentences(step: undo.Step, *, done: bool, patches: int | None, name: str,
                        in_files: bool) -> list[str]:
        """The sentences of `_step_text`, each with its full stop and as yet
        without its capital: what the step did - or, `done`, what undoing it
        does, the other way round -, and an author among other fields
        apart."""
        if step.changed:
            return [MainWindow._frame_sentence(step, done=done, name=name, in_files=in_files)]
        added = step.added != done
        change = "ADDED" if added else "REMOVED"
        if step.kind == KIND_REJECTED:
            # An automatic category removed (Aufgabe 597): in the words of
            # one taken away by hand, "entfernt" (EDIT_MADE_ROW_REMOVED; E1 of
            # 2026-10-31), and "gilt wieder" the other way round.
            change = "REMOVED" if added else "UNREJECTED"
        unit = "FILE_" if in_files else ""
        at_row = not step.checked
        parts = [(step.kind, step.value, step.begriff, step.feinbegriff), *step.also]
        others = [part for part in parts if part[0] != KIND_AUTHOR]
        authors = [part for part in parts if part[0] == KIND_AUTHOR] if others else []
        what = MainWindow._named(others or parts)
        if at_row and not others:
            # The author alone at one patch (Aufgabe 465, T4 and T5): a name
            # that replaces another by hand names it; `×` names the author
            # that holds again, or says that there is none - and undoing the
            # name that replaced one brings that one back. One file; the
            # _FILE forms where the list counts files (Aufgabe 566, BF-2).
            file = "_FILE" if in_files else ""
            if added and step.added and step.other:
                return [getattr(texts, f"EDIT_AUTHOR_REPLACED{file}").format(
                    what=what, name=name, before=step.other)]
            if not added and (not step.added or step.other):
                key = (f"EDIT_AUTHOR_REMOVED_BACK{file}_ONE" if step.other
                       else f"EDIT_AUTHOR_REMOVED_BARE{file}_ONE")
                return [getattr(texts, key).format(what=what, name=name,
                                                   before=step.other or "")]
        if at_row:
            count = 1
            text = getattr(texts, f"EDIT_MADE_ROW_{unit}{change}").format(what=what, name=name)
        else:
            count = step.files if patches is None else patches
            key = f"EDIT_MADE_CHECKED_{unit}{change}" + ("_ONE" if count == 1 else "")
            text = getattr(texts, key).format(what=what, count=grouped(count))
        if step.files > count:
            if count > 1:
                tail = texts.EDIT_MADE_TAIL_MANY
            elif step.files == 2:
                tail = texts.EDIT_MADE_TAIL_FILE_ONE if in_files else texts.EDIT_MADE_TAIL_PATCH_ONE
            else:
                tail = texts.EDIT_MADE_TAIL_FILE if in_files else texts.EDIT_MADE_TAIL_PATCH
            text += tail.format(files=grouped(step.files))
        if step.kind == KIND_REJECTED and added and step.undetermined:
            text += texts.EDIT_NOW_UNDETERMINED
        sentences = [text + "."]
        if authors:
            named = MainWindow._named(authors)
            if at_row:
                sentences.append(getattr(texts, f"EDIT_MADE_AUTHOR_ROW_{unit}{change}").format(
                    what=named))
            else:
                key = (f"EDIT_MADE_AUTHOR_CHECKED_{unit}{change}"
                       + ("_ONE" if step.author_files == 1 else ""))
                sentences.append(getattr(texts, key).format(
                    what=named, count=grouped(step.author_files)))
        return sentences

    @staticmethod
    def _frame_sentence(step: undo.Step, *, done: bool, name: str, in_files: bool) -> str:
        """The notice of a step of the frame (Aufgabe 600, E7): "beim Patch
        „X“: Bass zugeordnet; Lead und Other entfernt" - what was added,
        then what was taken away, by hand and automatic in one word -, the
        tail of the duplicates as at one patch, and " – jetzt ohne
        Kategorie" where the step leaves none. Undone, the other way round
        (Setzung): what was added is "entfernt", what was taken away "gilt
        wieder"; `_step_text` puts "Rückgängig:" before it."""
        def names(parts) -> str:
            named = [MainWindow._category_text(value, begriff, feinbegriff)
                     for _added, value, begriff, feinbegriff in parts]
            if len(named) == 1:
                return named[0]
            return texts.EDIT_JOIN.join(named[:-1]) + texts.EDIT_JOIN_LAST + named[-1]

        gained = [part for part in step.changed if part[0]]
        lost = [part for part in step.changed if not part[0]]
        pieces = []
        if gained:
            key = "EDIT_PART_REMOVED" if done else "EDIT_PART_ADDED"
            pieces.append(getattr(texts, key).format(what=names(gained)))
        if lost:
            key = ("EDIT_PART_REMOVED" if not done
                   else "EDIT_PART_BACK_ONE" if len(lost) == 1 else "EDIT_PART_BACK")
            pieces.append(getattr(texts, key).format(what=names(lost)))
        key = "EDIT_MADE_ROW_FILE_CHANGED" if in_files else "EDIT_MADE_ROW_CHANGED"
        text = getattr(texts, key).format(name=name, parts=texts.EDIT_PARTS_JOIN.join(pieces))
        if step.files > 1:
            if step.files == 2:
                tail = texts.EDIT_MADE_TAIL_FILE_ONE if in_files else texts.EDIT_MADE_TAIL_PATCH_ONE
            else:
                tail = texts.EDIT_MADE_TAIL_FILE if in_files else texts.EDIT_MADE_TAIL_PATCH
            text += tail.format(files=grouped(step.files))
        if not done and step.undetermined:
            text += texts.EDIT_NOW_UNDETERMINED
        return text + "."

    def _select_row(self, row: PatchRow) -> None:
        for position in range(self._model.visible_count):
            if self._model.row_at(self._model.index(position, 0)) is row:
                self._table.selectRow(position)
                return
        self._detail.show_row(row)

    def _select_listed(self, row: PatchRow) -> bool:
        """Choose the row of `row` where the list shows it - among the hits
        or held at the top -, and say whether it did. Where it does not,
        nothing is chosen and the detail panel stays as it is: as a change
        of the filter leaves it (Aufgabe 491, S-5)."""
        for position in range(self._model.rowCount()):
            if self._model.row_at(self._model.index(position, 0)) is row:
                self._table.selectRow(position)
                return True
        return False

    # --- language -------------------------------------------------------

    def _filter_state(self) -> dict:
        """What the user has narrowed down, in values rather than widgets.

        By value, because the widgets themselves are about to be
        destroyed. The export ticks are not in here: they live in the
        model, and the model survives a language switch untouched.
        """
        return {
            "search": self._search.text(),
            # The chosen Oberkategorien in the order of the clicks - the
            # last is the active one - and the entries chosen below each.
            "browser": self._browser.state(),
            "tags": {v for v, p in self._tag_pills.items() if p.isChecked()},
            "features": {v for v, p in self._feature_pills.items() if p.isChecked()},
            "confidences": {v for v, p in self._confidence_pills.items() if p.isChecked()},
            "collections": {v for v, b in self._collection_boxes.items() if b.isChecked()},
            "undetermined": self._undetermined_box.isChecked(),
            "tab": self._detail._tab_index,
            # No "slot" since Aufgabe 528 (C1): the controller holds it, and
            # the new header reads it from there.
        }

    def _restore_filter_state(self, state: dict) -> None:
        blockers = [self._search, self._undetermined_box]
        blockers += list(self._tag_pills.values())
        blockers += list(self._feature_pills.values())
        blockers += list(self._confidence_pills.values())
        blockers += list(self._collection_boxes.values())
        for widget in blockers:
            widget.blockSignals(True)

        self._search.setText(state["search"])
        # Says nothing while it is put back (`ColumnBrowser.restore`).
        self._browser.restore(state["browser"])
        for registry, chosen in (
            (self._tag_pills, state["tags"]),
            (self._feature_pills, state["features"]),
            (self._confidence_pills, state["confidences"]),
        ):
            for value, pill in registry.items():
                pill.setChecked(value in chosen)
        for value, box in self._collection_boxes.items():
            box.setChecked(value in state["collections"])
        self._undetermined_box.setChecked(state["undetermined"])
        self._detail._tab_index = state["tab"]

        for widget in blockers:
            widget.blockSignals(False)

    def change_language(self, code: str) -> None:
        """Switch language and rebuild the window around it.

        A restart hint would have been one line. Rebuilding is worth the
        difference because the alternative is telling somebody who just
        found the setting that they now have to close the program - and
        because everything that would be lost can be carried across:
        the ticks live in the model, which is not rebuilt, and the filter
        is captured by value before the widgets holding it are destroyed.

        Qt's own dialogs are switched too, or the file dialog would keep
        answering in the language before this one (see ui/qt_language.py).
        """
        if code == texts.language():
            return
        state = self._filter_state()
        # `SETTINGS_LANGUAGE_CHANGED` takes the strip as it always did
        # (Aufgabe 536, B7) - a failure on show too, in the old language.
        self._similar_banner.dismiss()

        self._settings.set_language(code)
        texts.set_language(code)
        application = QApplication.instance()
        if application is not None:
            qt_language.install(application, code)

        self._build_central()
        self._restore_filter_state(state)
        self._apply_filter()
        # The settings dialog the switch was made in stays open, and is not
        # rebuilt with the window - it is the window's child, not part of
        # the central widget. It said its fixed texts in the old language
        # until it was opened again (Aufgabe 373, S2). Every one of them, the
        # closed ones too: `open_settings` opens one at a time since Aufgabe
        # 374, but a closed dialog stays the window's child, and an "Ordner"
        # sub-dialog it opened stays on show after it (measured) - its
        # `retranslate` passes the switch on to those (Z2). The window
        # "Über PatchHamster" likewise.
        for dialog in self.findChildren(
                SettingsDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            dialog.retranslate()
        for dialog in self.findChildren(
                AboutDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            dialog.retranslate()
        for dialog in self.findChildren(
                OrphansDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            dialog.retranslate()
        for dialog in self.findChildren(
                UserCategoriesDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            dialog.retranslate()
        self._notice(texts.SETTINGS_LANGUAGE_CHANGED, SUCCESS)

    # --- own patches ----------------------------------------------------

    def _sync_filter_panel(self, rows) -> None:
        """Give the panel the values the new rows brought with them.

        Without this the feature is invisible: the Quelle boxes are built
        once from the rows the window opened with, an own patch belongs to
        a collection none of them names, and the collection filter then
        excludes it - the patches sit in the index and never appear.
        Measured exactly that way before this existed.

        Added rather than rebuilt. Rebuilding the panel would throw away
        whatever the user had narrowed down while the worker ran, which is
        precisely the moment they were most likely doing so. New
        collections arrive ticked (nothing should vanish because it was
        just discovered); new tags arrive unticked (a tag is a narrowing,
        and narrowing is the user's to ask for).

        One thing is taken away, and not here: the pill of a tag of the
        user's own that no row carries any more goes in the
        `_apply_filter` that follows every call of this
        (`_drop_spent_tag_pills`).
        """
        for collection in collect_collections(rows):
            if collection in self._collection_boxes:
                continue
            box = QCheckBox(texts.collection_label(collection))
            box.setChecked(True)
            box.stateChanged.connect(self._apply_filter)
            self._source_section.add_widget(box)
            self._collection_boxes[collection] = box
        # The header counts the collections ("alle 3"): one more, and it
        # must not wait for the next filter change to say so.
        self._update_source_summary()

        metrics = self.fontMetrics()
        # **Kategorien, und zwar zuerst** (Aufgabe 61). Bis dahin ergaenzte
        # diese Stelle Sammlungen und Tags, Kategorien aber nicht - eine
        # von Hand gesetzte Kategorie liess sich setzen und danach nie
        # filtern, genau wie ein handgetippter Tag es vorher nicht konnte.
        #
        # Seit Aufgabe 434 steht dort der Spalten-Browser, und er zeigt
        # jede Oberkategorie des Vokabulars von Anfang an. Nachzutragen
        # bleibt eine, die das Vokabular nicht kennt, und die Breite, die
        # er fuer die Zahlen freihaelt.
        self._browser.sync(rows)

        for tag, count in collect_tags(rows):
            if tag in self._tag_pills:
                continue
            label = f"#{tag}"
            pill = PillButton(label, tag)
            pill.base_label = label
            pill.reserve_for(widest_rendering(f"{label} ({grouped(count)})", metrics))
            pill.toggled.connect(self._apply_filter)
            self._tag_grid.add_pill(pill)
            self._tag_pills[tag] = pill
        # The panel's tag drop-down offers the same tags in the same order.
        self._detail.set_tags(self._tag_pills)
        # And its author field suggests every author the rows name (Aufgabe 464).
        self._detail.set_authors(author_names(rows))

    def _drop_spent_tag_pills(self) -> None:
        """Take away the pill of a tag of the user's own once no row
        carries the tag any more - at once, after "×", after "Bei allen
        entfernen…" and after "Rückgängig" (Aufgabe 450; decision of
        2026-10-13). Until then it stood there at (0) until the panel was
        next rebuilt, by a read or a language switch. With the pill the
        tag leaves the tag drop-down of the detail panel.

        **Never a pill of the vocabulary**: those stand there for every
        user, also at (0) (`_build_filter_panel`). **Never one a row
        carries** - asked of all rows, not of the listed ones. **And not
        one that is chosen** (Bericht 449, Setzung S13): it stays, at (0)
        and to be unchosen as since Aufgabe 448, or the filter would lose
        an entry nobody took away; it goes the moment it is unchosen.

        Called from `_apply_filter`, and from there alone: every change by
        hand ends in it (`_edit`, `_edit_reach`, `undo_last_edit`), and
        so does every way of unchoosing a pill, the blocked ones of
        "Filter zurücksetzen" too. After `_update_counts`: a pill whose
        number under the filter is above 0 is carried by a listed row and
        needs no look at all rows.

        Costs nothing while every pill of the user's own is chosen or
        counts something; all rows are looked through only for one that
        stands unchosen at (0) - 10 ms for 85 701 rows where it was done
        at every change of the filter (measured, Aufgabe 450), which is
        why it is not.
        """
        doubtful = {tag for tag, pill in self._tag_pills.items()
                    if tag not in CONTROLLED_TAGS and pill.muted and not pill.isChecked()}
        if not doubtful:
            return
        spent = set(doubtful)
        for row in self._model.all_rows:
            for carried in row.tags:
                spent.discard(carried.tag)
            if not spent:
                return
        for tag in spent:
            self._tag_grid.take_pill(self._tag_pills.pop(tag))
        self._detail.set_tags(self._tag_pills)

    def refresh_own_patches(self) -> bool:
        """Read the own-patches folder again, whatever the fingerprint says.

        A fresh controller rather than the one built at startup: the folder
        may have been chosen moments ago in the very dialog this came from,
        and a controller still holding the old one would read the wrong
        place - or nothing at all.

        Measured, so the notice is honest about the wait: reading costs
        10-65 ms, the classification that has to follow costs about 1.5 s
        whether one file changed or five hundred.

        While a run is under way this one waits for it (`_start_run`), and
        the notice is said again when it begins.
        """
        if not self._start_run(force=True):
            return False
        self._run_notice(texts.READ_REFRESHING)
        return True

    def _start_run(self, force: bool = False, clearing: bool = False) -> bool:
        """Start a run over the folders as they are listed now - or, while
        one is under way, note that another is wanted after it. Returns
        whether it began or is noted.

        The one door to `RescanController` for the start of the program,
        "refresh now" and a changed folder list (Aufgabe 429, B.3) - a
        fresh controller each time, with the list of that moment.

        **One run at a time.** Until Aufgabe 429 "refresh now" started a
        second run beside one under way, each with a connection of its own
        to the same index; with the folder list starting runs too, the
        second would decide by what the first has not written yet - a
        folder unticked and ticked again would find its rows still there
        and its fingerprint still stored, read nothing, and lose them when
        the first run finished. So the second waits: it is noted, and
        `_run_over` starts it when the first has ended, whichever way.
        Several wishes while one runs are one run - it takes the list as
        it is then - forced if one of them was.
        """
        if self._run_active:
            wanted = self._run_wanted or (False, False)
            self._run_wanted = (wanted[0] or force, wanted[1] or clearing)
            return True
        self._rescan = RescanController(
            self._db_path, self._settings.roots(), parent=self
        )
        self._rescan.rows_ready.connect(self._on_own_patches_read)
        self._rescan.failed.connect(self._on_rescan_failed)
        self._rescan.unchanged.connect(self._on_rescan_unchanged)
        self._rescan.nothing_read.connect(self._on_rescan_nothing_read)
        self._rescan.progress.connect(self._on_rescan_progress)
        self._rescan.reading.connect(self._on_rescan_reading)
        self._rescan.classifying.connect(self._on_rescan_classifying)
        self._rescan.classify_progress.connect(self._on_classify_progress)
        self._rescan.reference_damaged.connect(self._on_reference_damaged)
        self._run_said = self._refused_in_run = None
        self._run_active = self._rescan.start(force=force, clearing=clearing)
        # An open list "Zuordnungen ohne Patch" cannot delete beside it,
        # and nothing can be assigned by hand (Aufgabe 457).
        self._orphans_follow()
        self._detail.set_busy(self._run_active)
        self._cell_assign_follow_busy()
        self._backup_follow()
        return self._run_active

    def _run_over(self) -> None:
        """A run has ended, in whichever way: one noted while it ran begins
        now (`_start_run`). Only for an end the run under way reports
        itself - a test calling the slot says nothing about any run, as in
        `_note_folders_read`."""
        if self.sender() is not self._rescan:
            return
        self._run_active = False
        # A way refused while it ran is open again: its sentence, where it
        # still stands - alone or behind the run's last one -, is taken
        # back; it says that a run is under way (`_refuse_in_run`). A run
        # that brought rows or found nothing to read has said its end
        # over it already.
        if self._refused_in_run is not None:
            self._clear_notice(self._said_in_run(self._run_said) if self._run_said
                               else self._refused_in_run)
        self._run_said = self._refused_in_run = None
        wanted, self._run_wanted = self._run_wanted, None
        if wanted is not None and self._start_run(*wanted) and wanted[0]:
            self._run_notice(texts.READ_REFRESHING)
        if not self._run_active:
            # What a final deletion said just before this run began, again
            # behind what the run said at its end - the run wrote over it
            # (`delete_own_in_folder`). A sentence still on show is not
            # said twice.
            again, self._say_after_run = self._say_after_run, None
            if again and again not in self._similar_banner.text():
                # `isHidden`, not `isVisible`: rows that arrived have just
                # rebuilt the middle, and the new strip is not on the
                # screen yet though it is shown (measured, Aufgabe 451).
                shown = "" if self._similar_banner.isHidden() else self._similar_banner.text()
                self._notice(f"{shown} {again}".strip(), SUCCESS, topic=DELETING)
        # After every run an open list "Zuordnungen ohne Patch" shows what
        # the index holds now, and can delete again (Aufgabe 451, A.1 (i)),
        # and the ways of assigning by hand are open again (Aufgabe 457).
        self._orphans_follow()
        self._detail.set_busy(self._run_active)
        self._cell_assign_follow_busy()
        self._backup_follow()

    def _run_notice(self, text: str) -> None:
        """A sentence of the run under way in the strip - with the one a
        way refused meanwhile behind it (`_refuse_in_run`). Progress, with
        no cross: it goes at the end of the run (Aufgabe 536, B3)."""
        self._run_said = text
        self._notice(self._said_in_run(text), PROGRESS, closable=False)

    def _said_in_run(self, text: str) -> str:
        """`text` as `_run_notice` shows it."""
        return f"{text} {self._refused_in_run}" if self._refused_in_run else text

    def _refuse_in_run(self, text: str) -> None:
        """Say that a way is refused because a run of this window reads the
        folders (decision of 2026-10-14 on Bericht 456, Frage 1 (a);
        Aufgabe 457) - and keep saying it until the run ends.

        The run says how far it is in the same strip, up to a hundred times
        a run (`index/build.PROGRESS_STEPS`): a sentence written once would
        be gone within a tenth of a second. So it stands behind the run's
        own sentence, now and at each that follows, and goes with the run
        (`_run_over`). No cross (Bericht 527, C3): it goes at the end of
        the run - a hint on its own, progress behind the run's sentence."""
        self._refused_in_run = text
        if self._run_said:
            self._notice(f"{self._run_said} {text}", PROGRESS, closable=False)
        else:
            self._notice(text, HINT, closable=False)

    def _read_keys(self) -> frozenset[tuple[str, str]]:
        """The read folders of the list as it is now, as
        `RescanController.read_folders` names them."""
        return frozenset(read_folder_key(root) for root in self._settings.roots() if root.read)

    def _read_what_changed(self) -> None:
        """The folder list changed in the settings dialog: when its read
        folders are not the ones they were, a run begins at once (Aufgabe
        429, B.3; the Auftraggeber's decision of 2026-09-23, A2 "der
        Umbau", second part). Until then nothing was read on Apply, and a
        folder entered there showed no patch until "refresh now" or the
        next start (A2, "Anmerkung zu P2").

        The run is the one a start of the program makes, not forced: it
        reads a folder newly read - entered, or "read" ticked - with the
        progress said in the strip, and takes the rows of one no longer
        read out of the index (Entscheid D1) - "read" unticked, or the
        entry removed. An entry renamed is both: its rows are kept under
        its name. A change of the other ticks alone starts nothing.
        `clearing`, because the last read folder may be the one that went.
        """
        listed = self._read_keys()
        if listed == self._read_listed:
            return
        self._read_listed = listed
        self._start_run(clearing=True)

    def _on_own_patches_read(self, rows, count: int, outcome: RunOutcome | None = None) -> None:
        """Swap in the freshly read list. Runs on the drawing thread.

        Everything expensive happened in the worker, so this is a list
        assignment plus a re-filter. The current filter is deliberately
        re-applied rather than reset: someone who narrowed the list before
        the read finished should not have that undone under them.

        The one case that needs more than a sync is a window that opened on
        an empty index (Auftrag 26). `_sync_filter_panel` only ever *adds*,
        and it adds nothing to a section that was never built: with no rows
        to build from, `_pill_box` hides its section and the categories and
        features get no pills at all. So the panel is rebuilt instead - the
        same thing a language switch does, which is why a language switch
        was what appeared to "repair" the window.

        `outcome` says which of the cases of Auftrag Abschnitt 210.4 this
        was (ui/rescan.RunOutcome); a call without one - a test handing
        rows in directly - reads as an update of `count` files.
        """
        # **Ein Weg, nicht zwei** (Aufgabe 61). Hier stand eine
        # Fallunterscheidung: ein Fenster, das auf leerem Index aufging,
        # baute die Leiste neu, jedes andere liess `_sync_filter_panel`
        # ergaenzen. Der zweite Weg ergaenzte Sammlungen und Tags - und
        # Kategorien nicht. Nach einem Wiedereinlesen mit zwoelf
        # Kategorien blieb die eine stehen, die das Fenster beim Start
        # gesehen hatte, mit richtiger Zahl daneben. Die Zahlen waren nie
        # veraltet; es fehlten die Pillen.
        #
        # Zusammengelegt auf den Weg, der schon alles konnte. Der andere
        # kam nicht in Frage: fehlen beim Start die Merkmale, steht an
        # ihrer Stelle ein Hinweiskasten statt einer Pillen-Sektion, und
        # in den laesst sich nichts nachtragen.
        #
        # Was ein Neubau frueher gekostet haette - die Einschraenkung des
        # Benutzers -, kostet er nicht mehr: `_filter_state` nimmt sie
        # nach Werten mit, samt Suchfeld, Reiter und Vorhoer-Slot, und
        # `_restore_filter_state` setzt sie danach zurueck. Und das Modell
        # ist ohnehin gerade zurueckgesetzt worden, die Zeilenauswahl
        # also so oder so weg.
        bekannte_sammlungen = set(self._collection_boxes)
        state = self._filter_state()
        self._model.replace_rows(rows)
        # The export button reserves its width from this and then fixes it.
        # Left at the count the window opened with, a window that opened on
        # an empty index would reserve room for "0" and clip the real
        # number for the rest of the session.
        self._row_total = len(rows)
        self._rows_per_label = Counter(row.collection for row in rows)
        # New rows can bring structure vectors the ones loaded do not hold -
        # a patch this run read, or vectors filled in. Forgotten here, so
        # the next similarity search loads them anew (Aufgabe 415; Bericht
        # 414, B44 and G.1 Frage 2, "a"); until rows come again every search
        # uses the ones loaded. Rows arrive here only (`rows_ready`).
        self._vectors = None
        # The first read, if it was one, is over: the rebuild below says
        # what there is now - read, if no row came (B33). The settings
        # dialogs are told there.
        self._note_folders_read()
        self._first_read_running = False
        self._build_central()
        # Neu entdeckte Sammlungen kommen angehakt - die Regel, der auch
        # `_sync_filter_panel` folgte. Ohne das kaemen sie aus dem
        # gespeicherten Satz unangehakt zurueck, und der Filter versteckte
        # genau die Zeilen, die eben erst angekommen sind. **Nur die
        # neuen**: eine, die der Benutzer bewusst abgewaehlt hat, bleibt
        # abgewaehlt.
        state["collections"] |= set(self._collection_boxes) - bekannte_sammlungen
        self._restore_filter_state(state)
        self._apply_filter()
        # Last, and unconditional: the table and the invitation swap on what
        # there is now, and after a rebuild there is a new stack to tell.
        self._show_empty_state_if_needed()
        # Counted as the model counts (Bericht 402, B.1 to B.3): its rows
        # are the readable ones, its total the distinct contents.
        self._notice(reading_summary(
            outcome or RunOutcome(kind=UPDATE, new_version=False), count,
            len(rows), self._model.total_count, self._model.total_group_count,
        ), SUCCESS, topic=READING)
        self._run_over()

    def _progress_text(self, key: str, done: int, total: int) -> str:
        return getattr(texts, key).format(
            percent=int(done * 100 / total) if total else 100,
            done=grouped(done),
            total=grouped(total),
        )

    def _on_rescan_progress(self, kind: str, done: int, total: int) -> None:
        """Say how far along the read is, in the strip the result will use.

        The same banner the finished message lands in, so the sentence is
        replaced rather than joined by a second one - and so nothing moves
        on screen when the run ends.

        Percentage and counts together, no bar. A bar would be the one
        graphic element in a window built out of text and would need a
        home in a strip designed for a sentence; the counts also answer
        "how big is this run", which a bar cannot.

        One count over every file the run reads, all folders together
        (Aufgabe 404, Entscheid L2): it ends at the first number of the
        message that follows.
        """
        self._run_notice(self._progress_text(
            "READ_PROGRESS_FIRST" if kind == FIRST_READ else "READ_PROGRESS_UPDATE", done, total))

    def _on_rescan_reading(self, kind: str) -> None:
        """The run has begun to read. Only a first read changes anything
        here: the window has no rows yet, and its middle must not go on
        inviting the user to read what is being read (B6)."""
        if kind == FIRST_READ:
            self._set_first_read_running(True)

    def _on_rescan_classifying(self, kind: str = "") -> None:
        """Reading is done, or there was nothing to read; the pipeline is
        not. Without this the percentage would stand at 100 while the
        classification runs, which looks stuck rather than nearly
        finished - and below the floor nothing else says anything.

        After a removal nothing was read, so it must not begin with
        "Eingelesen." (Aufgabe 406, G1-6)."""
        if kind == RECLASSIFY:
            self._run_notice(texts.READ_RECLASSIFYING)
        elif kind == REMOVED:
            self._run_notice(texts.READ_CLASSIFYING_ONLY)
        else:
            self._run_notice(texts.READ_CLASSIFYING)

    def _on_classify_progress(self, kind: str, done: int, total: int) -> None:
        """How far the classification is, over the readable rows (Bericht
        402, G.1 Frage 3)."""
        self._run_notice(self._progress_text(
            "READ_RECLASSIFY_PROGRESS" if kind == RECLASSIFY else "READ_CLASSIFY_PROGRESS", done, total))

    def _on_rescan_unchanged(self) -> None:
        """Nothing to say - and nothing said (Aufgabe 407, G2-1/2). But a
        run that read no file and dropped no row ends here too, after it
        began: a first read under way is then over, and the sentence of
        "refresh now" is taken back rather than left standing as though
        the run were still going. Both are no message; they only stop
        saying that something runs. What it read is read (B33)."""
        self._note_folders_read()
        if self._first_read_running:
            self._set_first_read_running(False)
        self._clear_notice(texts.READ_REFRESHING)
        # No read folder left: the last one went, and it held no row - the
        # run that cleared it said nothing (G2-1/2). What the run before it
        # said is about folders no longer listed, and stood beside "Noch
        # keine Ordner" (Bericht 414, B50; Aufgabe 725). It goes; a failure
        # stays until its cross, and a notice of another topic stays.
        strip = self._similar_banner
        if (strip.topic == READING and strip.kind != FAILURE
                and not any(root.read for root in self._settings.roots())):
            strip.dismiss()
        self._run_over()

    def _on_rescan_nothing_read(self) -> None:
        """"Refresh now" read no file and changed nothing: said, as an
        update of 0 files with what there is, but nothing classified and
        the list left as it is (Aufgabe 409, Entscheid G3-1). Counted from
        what the window holds - no row came or went. What it read is read
        (B33)."""
        self._note_folders_read()
        if self._first_read_running:
            self._set_first_read_running(False)
        self._notice(reading_summary(
            RunOutcome(kind=UPDATE, new_version=False), 0,
            self._row_total, self._model.total_count, self._model.total_group_count,
        ), SUCCESS, topic=READING)
        self._run_over()

    def _on_rescan_failed(self, message: str) -> None:
        """Say so and carry on. The archive half of the app is complete
        without the second folder, so a broken one must not take the
        window with it. Any error of the run lands here, not only one of
        reading a folder - a missing folder is none (Bericht 402, V).

        A first read that failed is no longer under way: the invitation
        comes back (B6)."""
        if self._first_read_running:
            self._set_first_read_running(False)
        self._notice(texts.READ_FAILED.format(reason=message), FAILURE, topic=READING)
        self._run_over()

    # --- getting at the file -------------------------------------------

    def _copy_path(self, row: PatchRow) -> None:
        QApplication.clipboard().setText(row.path)
        self._notice(texts.DETAIL_PATH_COPIED, SUCCESS)

    def _open_folder(self, row: PatchRow) -> bool:
        """Open the folder the patch sits in. Returns whether it worked.

        **The folder, never the file.** Handing a .pch to the desktop opens
        whatever is registered for it, and on this machine that is an
        editor which can write the file back - into an archive Auftrag
        Abschnitt 4 declares untouchable. Opening the folder shows the
        patch without offering anything a double-click could ruin.

        Checked before asking: QDesktopServices reports failure for a
        missing folder on some platforms and quietly does nothing on
        others, so "the folder is gone" is established here rather than
        inferred from a return value that may not mean it.
        """
        folder = Path(row.path).parent
        if not folder.is_dir():
            self._notice(texts.DETAIL_FOLDER_MISSING, FAILURE, topic=FOLDER)
            return False
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
            self._notice(texts.DETAIL_FOLDER_FAILED, FAILURE, topic=FOLDER)
            return False
        # It says nothing when it works; a refusal before is overcome
        # (Aufgabe 536).
        self._similar_banner.take_back(FOLDER)
        return True

    # --- export -------------------------------------------------------

    def _on_toggle_all_visible(self, select: bool) -> None:
        """The header box (decision B6 of 2026-10-28, Aufgabe 570).

        **Empty, it ticks every row listed** and says out loud what it just
        did, with "sichtbar" - the one thing about this control that could
        be misread is that it might have touched all 50681 rows. One row in
        the singular, the key with `_ONE` (Aufgabe 471).

        **With its tick - any patch selected, listed or not - it takes every
        selection away**, also outside the filter: the way of "Auswahl
        aufheben", with its question where ticks outside the filter go too
        and its notices (`clear_ticks`). Up to Aufgabe 569 it took away the
        ticks of the listed rows alone, and "Auswahl aufheben" in the detail
        panel the rest (B5)."""
        if not select:
            self.clear_ticks()
            return
        touched = self._model.set_visible_selected(True)
        self._notice(counted("EXPORT_SELECTED_ALL", touched), SUCCESS)
        self._update_status()

    def _reserve_export_width(self) -> None:
        """Hold width for the widest wording the export button will show.

        Auftrag 17.5, the same reservation the category pills already use,
        arriving here through the header instead of the grid. The button
        gains "(1'234)" the moment a row is ticked, and because the header
        packs everything against the right edge, the preview slot and the
        hit total slid sideways with it - the reader's eye lost the number
        it was watching, on the click that produced it.

        The width is taken from the widget rather than computed from the
        font: the stylesheet's padding and border belong in it, and asking
        the widget is the only way to include them without writing the
        current QSS values down a second time. Same lesson as the header
        checkbox, which was aligned by asking the style for the rect the
        rows use rather than by shifting it five pixels.
        """
        counted = texts.EXPORT_BUTTON_COUNT.format(count=grouped(self._row_total))
        widest = widest_rendering(counted, self._export_button.fontMetrics())
        resting = self._export_button.text()
        reserved = self._export_button.sizeHint().width()
        self._export_button.setText(widest)
        reserved = max(reserved, self._export_button.sizeHint().width())
        self._export_button.setText(resting)
        self._export_button.setFixedWidth(reserved)

    def _on_selection_count(self, count: int) -> None:
        self._export_button.setEnabled(count > 0)
        self._export_button.setText(
            texts.EXPORT_BUTTON if not count
            else texts.EXPORT_BUTTON_COUNT.format(count=grouped(count))
        )

    def export_selection(self) -> ExportReport | None:
        """Copy the selected patches into one of the export targets.

        Returns the report rather than only showing it, so a test can check
        what actually happened on disk without reading a label. None means
        nothing was copied - nothing was selected, there is no target, the
        target dialog was cancelled, or the guard refused.

        **Which target, by how many there are** (decision of the
        Auftraggeber, 2026-09-25):

        * none - nothing is copied and the banner says so. Deliberately
          not the documents folder: that is the fallback `export_folder`
          used to have, and a copy landing in a folder nobody chose is
          what Bericht 325 found. Choosing one on the spot is Schritt 3.
        * one - it is used without asking. The same behaviour as before
          the list existed, and a dialog with one row in it would be a
          click that cannot go any other way.
        * more than one - `ExportTargetDialog` asks, through
          `_exec_dialog` so a headless test can reach the path. Cancel
          copies nothing, remembers nothing and says nothing: the user
          took the question back, and a banner would report an event they
          did not cause. The selection stays as it was, so the same press
          can be repeated.

        Still no confirmation dialog beyond that one: this writes into a
        folder the user chose, under names that never overwrite what is
        already there, and it reads the archive without touching it.
        """
        rows = self._model.selected_rows()
        if not rows:
            self._notice(texts.EXPORT_NOTHING, HINT)
            return None

        folder = self._choose_export_target()
        if folder is None:
            return None

        plan = plan_export(rows, existing_names(folder))
        try:
            report = copy_plan(plan, folder)
        except (WriteIntoProtectedFolder, ExportIntoArchive):
            # Two rules, one sentence. The guard refuses any target inside
            # a protected root; ExportIntoArchive refuses a target holding
            # the sources even when it is not protected. Both leave the
            # user in the same place - the folder in the settings cannot
            # receive this export - so telling them apart here would be a
            # distinction without a difference to act on.
            self._notice(texts.EXPORT_INTO_ARCHIVE, FAILURE, topic=EXPORT)
            return None

        if report.written:
            # Only after something really arrived, and only past the guard
            # above: a target that refused, or copied nothing at all, is
            # not the target to open the next dialog on.
            self._settings.set_last_export_target(folder)

        # Singular and plural are two texts, as in `_step_text`. The folder's
        # name, not its path (Aufgabe 537, E3; Bericht 527, B-5): a deep
        # path made the sentence long.
        if len(report.written) == 1:
            parts = [texts.EXPORT_DONE_ONE.format(folder=Path(folder).name)]
        else:
            parts = [texts.EXPORT_DONE.format(count=grouped(len(report.written)),
                                              folder=Path(folder).name)]
        if report.duplicates:
            parts.append(texts.EXPORT_DONE_DUPLICATES.format(count=grouped(report.duplicates)))
        if report.renamed:
            parts.append(texts.EXPORT_DONE_RENAMED.format(count=grouped(report.renamed)))
        if len(report.failed) == 1:
            parts.append(texts.EXPORT_FAILED_ONE.format(reason=report.failed[0][1]))
        elif report.failed:
            parts.append(texts.EXPORT_FAILED.format(
                count=grouped(len(report.failed)), reason=report.failed[0][1]
            ))
        # A success, unless a file could not be copied (Bericht 527, C3:
        # M32 is E, with EXPORT_FAILED among its parts F).
        self._notice(" ".join(parts), FAILURE if report.failed else SUCCESS, topic=EXPORT)
        return report

    def _choose_export_target(self) -> Path | None:
        """The folder this export copies into, or `None` for *do not copy*.

        Asked of `writable_roots` rather than of `Settings.export_folder`:
        that one answers with the *first* writable entry, and the first of
        several is exactly the silent choice this step removes. It also
        says nothing about whether there was a choice to make.
        """
        targets = writable_roots(self._settings.roots())
        if not targets:
            return self._choose_new_export_target()
        if len(targets) == 1:
            return targets[0].path

        dialog = ExportTargetDialog(
            targets, self._settings.last_export_target(), self)
        self._exec_dialog(dialog)
        # `choice()` rather than `selected()`: a cancelled dialog may well
        # have had a row selected, and reading the selection here would
        # turn a cancel into a choice.
        chosen = dialog.choice()
        return None if chosen is None else chosen.path

    # --- no export target yet (A9, Schritt 3) ------------------------------

    def _choose_new_export_target(self) -> Path | None:
        """Let the user pick a folder, put it in the list as an export
        target, and hand it back for this export - or `None` for *do not
        copy*.

        Decisions of the Auftraggeber, 2026-09-27 (Bericht 340). The hint
        comes first, as a box with Continue/Cancel: the second half of it -
        that the folder ends up in the folder list - is a consequence the
        user should read *before* choosing, and a file dialog has nowhere
        to say it. Then the chooser, starting in the documents folder as a
        suggestion; a refused folder reopens the chooser where the user
        was, so one level up is a click away.

        **The checks, in this order** (Bericht 340, A.4 - each earlier one
        would otherwise hide a later one):

        1. not a folder any more - nothing below means anything for a path
           that is not there;
        2. inside a protected folder (`protected_elsewhere`): the archive,
           or a listed folder without the export role. Before 3, so that a
           listed *archive* folder is refused rather than offered;
        3. already listed - then it is the existing entry that gains
           `write`, after the user confirmed, and no new entry is made.
           Before 4 and 5: a full list still allows this, and the overlap
           check would refuse a folder for overlapping itself;
        4. the list is full - this one ends the attempt instead of
           reopening the chooser, since no other folder would help;
        5. overlaps a listed folder - with `_install_protection` in force
           only the *containing* direction gets this far, the *inside*
           direction is already 2. `overlaps` and `MAX_ROOTS` are the rule
           of `check_roots`, applied to the new folder alone: run over the
           whole list, `check_roots` would also refuse for another entry
           whose folder has since vanished, naming a folder the user did
           not choose;
        6. not writable - `os.access` catches the plain case cheaply; it
           is unreliable on network shares and on Windows, which is why the
           error at copy time stays as well.

        After the entry: `_install_protection()` **before** anything is
        copied. For case 3 that is the difference between an export and a
        refusal - the folder sits in `PROTECTED_ROOTS` as a read folder
        until the guard is told otherwise (Bericht 332, C.4).

        Cancel anywhere - the hint, the chooser, the question of case 3 -
        copies nothing, enters nothing and says nothing, like Cancel in
        the target dialog.
        """
        if not self._confirm_new_target():
            return None
        start = default_export_folder()
        while True:
            folder = self._pick_folder(start)
            if folder is None:
                return None
            roots = self._settings.roots()
            reason = self._export_target_refusal(folder, roots)
            if reason is not None:
                self._refuse_target(reason)
                if reason == TOO_MANY_ROOTS:
                    return None
                start = folder
                continue
            listed = _listed_entry(folder, roots)
            if listed is not None:
                if not self._confirm_also_read():
                    return None
                # Spelled out rather than `dataclasses.replace(root,
                # write=True)`: `tests/test_protection.py` reads a one-
                # argument `replace()` as `Path.replace` and flags it, and
                # it says itself that it errs towards flagging.
                new_roots = [
                    Root(path=root.path, label=root.label, read=root.read, write=True,
                         rescan=root.rescan, author_depth=root.author_depth)
                    if root is listed else root
                    for root in roots
                ]
            else:
                new_roots = list(roots) + [Root(
                    path=folder, label=self._free_label(folder, roots),
                    # Decision 7 of 2026-09-27: an export target and nothing
                    # else. `read` would make the folder a source at the
                    # next start - with everything already in it and the
                    # copies just made (Bericht 329); `rescan` without
                    # `read` would be a claim the program does not act on.
                    read=False, write=True, rescan=False, author_depth=None,
                )]
            self._settings.set_roots(new_roots)
            self._install_protection()
            return folder

    def _export_target_refusal(self, folder: Path, roots: tuple[Root, ...]) -> str | None:
        """Why `folder` cannot become an export target, as a key of
        `texts.EXPORT_TARGET_REFUSED`, or `None` when it can - which
        includes the folder being listed already (case 3 above)."""
        if not folder.is_dir():
            return NOT_A_FOLDER
        if protected_elsewhere(folder):
            return INSIDE_PROTECTED
        if _listed_entry(folder, roots) is not None:
            return None
        if len(roots) + 1 > MAX_ROOTS:
            return TOO_MANY_ROOTS
        if any(overlaps(folder, root.path) for root in roots):
            return OVERLAPPING_ROOTS
        if not os.access(folder, os.W_OK):
            return NOT_WRITABLE
        return None

    @staticmethod
    def _free_label(folder: Path, roots: tuple[Root, ...]) -> str:
        """The folder's own name, numbered when that is taken or reserved.

        The same first suggestion `RootDialog.set_path` makes - here
        without a field to change it in, so a collision is resolved by
        counting rather than refusing: `Export`, `Export (2)`, `Export (3)`.
        A reserved name (the archive's collections, `own_patches`) is
        numbered too, since `check_new_label` would refuse it for any
        folder that is not the collection itself, and the user chose the
        folder, not its name. The root of a filesystem has no name; the
        path stands in.
        """
        base = folder.name or str(folder)
        archive_root = (protection.ALWAYS_PROTECTED[0]
                        if protection.ALWAYS_PROTECTED else None)
        label, n = base, 1
        while True:
            try:
                check_new_label(label, roots, folder, archive_root)
                return label
            except FolderConflict:
                n += 1
                label = f"{base} ({n})"

    def _pick_folder(self, start: Path) -> Path | None:  # pragma: no cover - QFileDialog is modal
        """The folder chooser. A method of its own so a test can hand in a
        path instead - the same reason `RootDialog._choose` is separate
        from `set_path`."""
        chosen = QFileDialog.getExistingDirectory(
            self, texts.SETTINGS_CHOOSE_TITLE, str(start),
            QFileDialog.Option.ShowDirsOnly,
        )
        return Path(chosen) if chosen else None

    def _confirm_new_target(self) -> bool:
        """The hint before the chooser; True means *go on and choose*."""
        box = QMessageBox(self)
        box.setObjectName("exportNoTargetHint")
        box.setWindowTitle(texts.EXPORT_NO_TARGET_TITLE)
        box.setText(texts.EXPORT_NO_TARGET_HINT)
        box.setIcon(QMessageBox.Icon.Information)
        go_on = box.addButton(texts.EXPORT_NO_TARGET_OK, QMessageBox.ButtonRole.AcceptRole)
        box.addButton(texts.EXPORT_NO_TARGET_CANCEL, QMessageBox.ButtonRole.RejectRole)
        # Return opens the chooser: nothing is entered or written until a
        # folder has passed the checks, so the forward answer is safe to
        # be the default.
        box.setDefaultButton(go_on)
        self._exec_dialog(box)
        return box.clickedButton() is go_on

    def _refuse_target(self, reason: str) -> None:
        """Say why the chosen folder was refused, before the chooser opens
        again (or, for a full list, before giving up)."""
        box = QMessageBox(self)
        box.setObjectName("exportTargetRefused")
        box.setProperty("reason", reason)
        box.setWindowTitle(texts.EXPORT_TARGET_REFUSED_TITLE)
        box.setText(texts.EXPORT_TARGET_REFUSED[reason].format(max=MAX_ROOTS))
        box.setIcon(QMessageBox.Icon.Warning)
        # Qt's own Ok: it is translated with the rest of Qt's dialogs
        # (tests/test_qt_language.py), and a refusal has one answer.
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        self._exec_dialog(box)

    def _confirm_also_read(self) -> bool:
        """Case 3: a folder that is listed already. True means *make it an
        export target as well*; Cancel is the default, as in
        `SettingsDialog.confirm_remove` - a stray Return must not change a
        setting, whatever had the focus (`make_safe`, Aufgabe 496)."""
        box = QMessageBox(self)
        box.setObjectName("exportTargetAlsoRead")
        box.setWindowTitle(texts.EXPORT_TARGET_ALSO_READ_TITLE)
        box.setText(texts.EXPORT_TARGET_ALSO_READ)
        box.setIcon(QMessageBox.Icon.Question)
        yes = box.addButton(texts.EXPORT_TARGET_ALSO_READ_OK, QMessageBox.ButtonRole.AcceptRole)
        cancel = box.addButton(texts.EXPORT_TARGET_ALSO_READ_CANCEL,
                               QMessageBox.ButtonRole.RejectRole)
        make_safe(box, cancel)
        self._exec_dialog(box)
        return box.clickedButton() is yes

    def _notice(self, text: str, kind: str = HINT, *, closable: bool = True,
                action: str | None = None, topic: str | None = None) -> None:
        """The banner strip above the list, also used by the preview and the
        similarity search. A QMessageBox would be modal, and modal dialogs
        have hung this test suite twice already.

        **Since Aufgabe 536 every notice says its kind** - failure, hint,
        success or progress (Bericht 527, C3) - and whether it has a cross
        and a button (`ui/notice_strip.py`). A failure on show stays until
        its cross is pressed, or until a success overcomes it (`topic`);
        what is said meanwhile is not shown (`NoticeStrip.say`)."""
        self._similar_banner.say(text, kind, closable=closable, action=action,
                                 button_text=self._notice_button_text(action),
                                 topic=topic)
        self._sync_notice_action()

    @staticmethod
    def _notice_button_text(action: str | None) -> str:
        """The label of a notice's button (Aufgabe 536, B6)."""
        return {UNDO: texts.EDIT_UNDO, CONNECT: texts.NOTICE_CONNECT,
                SEND_AGAIN: texts.NOTICE_SEND_AGAIN, CHOOSE_PORT: texts.NOTICE_CHOOSE_PORT,
                TO_LIST: texts.SIMILAR_TO_LIST}.get(action, "")

    def _on_notice_action(self, action: str) -> None:
        """A button of the strip or of the ranking line was pressed: the
        same act as the control it stands for (Aufgabe 536, B6) - a press
        of connect in the state it is in, a click on the headphones of the
        patch sent last, the right click on connect, a filter change."""
        if action == UNDO:
            self.undo_last_edit()
        elif action == CONNECT:
            self._connect.click()
        elif action == SEND_AGAIN:
            self._send_again()
        elif action == CHOOSE_PORT:
            self.open_port_dialog()
        elif action == TO_LIST:
            self._apply_filter()

    def _sync_notice_action(self) -> None:
        """Whether the button on show can do its work now: "Noch einmal
        senden" not while a patch is on its way or where the headphones
        would refuse (B6); "Verbinden" not while connect is busy or green,
        where a press would free the line instead."""
        strip = self._similar_banner
        if strip.action == SEND_AGAIN:
            delegate = getattr(self, "_name_delegate", None)
            row = self._sent[0] if self._sent is not None else None
            strip.set_action_enabled(delegate is not None and delegate.can_preview(row))
        elif strip.action == CONNECT:
            strip.set_action_enabled(not self._connect.is_busy()
                                     and self._connect.state() != connect_button.CONNECTED)

    # --- preview ------------------------------------------------------

    def open_settings(self) -> SettingsDialog:
        """Returns the dialog so a test can drive it without exec().

        exec() is modal and waits for a click; headless there is nobody to
        click it - the trap QMenu.exec and the missing-index QMessageBox
        both fell into before.

        **One at a time** (Aufgabe 374, Z1). A dialog of this window that is
        still open is brought to the front instead - minimised or behind
        the window, with whatever is chosen in it, because it is the same
        dialog. Each click used to build a new one, and two could be open
        side by side (Bericht 373, C.5). Closed is not open: `close()` only
        hides a dialog, and then a new one is opened, as before.
        """
        for dialog in self.findChildren(
                SettingsDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if dialog.isVisible():
                dialog.bring_to_front()
                return dialog
        dialog = SettingsDialog(self._settings, parent=self, own=self, **self._folder_state())
        dialog.language_changed.connect(self.change_language)
        dialog.hide_duplicates_changed.connect(self.set_hide_duplicates)
        dialog.hide_210_changed.connect(self.set_hide_210)
        dialog.tooltips_changed.connect(self.set_show_tooltips)
        dialog.refresh_requested.connect(self.refresh_own_patches)
        dialog.roots_changed.connect(self._install_protection)
        dialog.roots_changed.connect(self._show_state)
        dialog.roots_changed.connect(self._read_what_changed)
        dialog.show()
        return dialog

    def set_show_tooltips(self, on: bool) -> None:
        """"Tooltips anzeigen" in the settings dialog (Aufgabe 757): every
        tooltip of the application follows at once (`ui/tooltip_switch.py`).
        The dialog has stored the value already; this only applies it."""
        application = QApplication.instance()
        if application is not None:
            tooltip_switch.install(application, on)

    def set_hide_duplicates(self, on: bool) -> None:
        """"Duplikate ausblenden" in the settings dialog (Aufgabe 494, V-1):
        the list follows at once. The dialog has stored the value already
        (`SettingsDialog`, changes are written as they are made); this only
        applies it. The ticks stay where they are."""
        if on == self._hide_duplicates:
            return
        self._hide_duplicates = on
        # The duplicate mark follows at once (Aufgabe 611, D4).
        self._name_delegate.set_hide_duplicates(on)
        self._apply_filter()
        self._table.viewport().update()

    def set_hide_210(self, on: bool) -> None:
        """"2.10-Patches ausblenden" in the settings dialog (Aufgabe 759):
        the list and every number follow at once. The dialog has stored the
        value already; this only applies it. The ticks stay where they are -
        a ticked 2.10 patch stays on show among the held rows."""
        if on == self._hide_210:
            return
        self._hide_210 = on
        self._apply_filter()
        self._table.viewport().update()

    def open_manual(self) -> bool:
        """"Handbuch (online)" in the menu "Hilfe" (Aufgabe 652; decision
        650 F-1 (a)): hands the address of the manual on GitHub
        (`about.MANUAL_URL`) to the desktop, which opens it in the browser
        of the system. Returns what `QDesktopServices.openUrl` says. Where
        no browser opens, nothing is shown - collected, not built (Bericht
        652)."""
        return QDesktopServices.openUrl(QUrl(about.MANUAL_URL))

    def open_about(self) -> AboutDialog:
        """"Über PatchHamster" in the menu "Hilfe" (ui/about.py). Shown
        with `show()` and returned, like the settings dialog, and one at
        a time like it: one still open is brought to the front."""
        for dialog in self.findChildren(
                AboutDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if dialog.isVisible():
                bring_to_front(dialog)
                return dialog
        dialog = AboutDialog(parent=self)
        dialog.show()
        return dialog

    # --- a backup (Aufgabe 575) ----------------------------------------

    def create_backup(self) -> Path | None:
        """"Sicherung erstellen…" in the menu "Datei": the save dialog, the
        backup of index, settings and archive location, the message
        (`backup_flow.create`). Returns the backup, None where none was
        made."""
        if self._db_path is None:
            return None
        return backup_flow.create(self, self._backup_places(), self._settings,
                                  reading=lambda: self._run_active, ask=self._exec_dialog)

    def restore_backup(self) -> str | None:
        """"Sicherung zurückspielen…": a backup scheduled for the next start
        - and then this window closes, as "Beenden" does (decision C2 (b)
        of 2026-10-29: no restart by the program). A scheduled one is shown
        first and can be taken back (E16, Setzung); that is said in the
        strip. Returns what `backup_flow.restore` returned."""
        if self._db_path is None:
            return None
        outcome = backup_flow.restore(self, self._backup_places(), self._settings,
                                      reading=lambda: self._run_active, ask=self._exec_dialog)
        if outcome == backup_flow.PREPARED:
            self._quit()
        elif outcome == backup_flow.UNMARKED:
            self._notice(texts.BACKUP_UNMARKED, SUCCESS)
        return outcome

    def _backup_places(self) -> backup.Places:
        """The user's own places, with the settings this window writes -
        the same file as `backup.default_places`' in the program, and the
        store of a test where a test built the window. Set on the places
        rather than through `dataclasses.replace`, which
        `tests/test_protection.py` reads as `Path.replace`."""
        places = backup.default_places(self._db_path)
        places.settings = self._settings.store
        return places

    def _backup_follow(self) -> None:
        """Both entries grey while a run reads the folders, with the
        tooltip that says why (C13 (a)); grey without an index too."""
        reading = self._run_active
        for action in (self._backup_create_action, self._backup_restore_action):
            action.setEnabled(self._db_path is not None and not reading)
            action.setToolTip(texts.BACKUP_READING_TIP if reading else "")

    def show_start_restore(self, result: backup.StartRestore) -> None:
        """What the start did with a scheduled backup (E17 to E22), once
        the window is on the screen (`cli/gui.py`). Where read folders of
        the list do not exist here, the message names them and the
        settings open to choose them again (C3 (a))."""
        roots = [root for root in self._settings.roots() if root.read]
        missing = [str(root.path) for root in roots if not Path(root.path).is_dir()]
        try:
            archive = archivort.read_archive_root()
        except archivort.BrokenArchiveLocation:
            # Said at the start already, by `install_protection`.
            archive = None
        box = backup_flow.start_box(
            self, result, missing=missing if result.restored else (), total=len(roots),
            archive_missing=str(archive) if result.restored and archive is not None
            and not archive.is_dir() else None,
            automatic_folder=self._backup_places().automatic_folder)
        self._exec_dialog(box)
        if result.restored and missing:
            self.open_settings()

    # --- deleted for good (Auftrag Abschnitt 196, Etappe 4; Aufgabe 451) -

    def open_orphans(self) -> OrphansDialog:
        """"Zuordnungen ohne Patch…" in the menu "Bearbeiten": the list of
        the categories and tags the user assigned whose file is no longer
        in the index (ui/orphans.py). Shown with `show()` and returned,
        and one at a time, like the settings dialog: one still open is
        brought to the front - with what is ticked in it."""
        for dialog in self.findChildren(
                OrphansDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if dialog.isVisible():
                bring_to_front(dialog)
                return dialog
        dialog = OrphansDialog(parent=self)
        dialog.delete_requested.connect(self._delete_orphans)
        dialog.show_rows(None if self._run_active else self._loose_rows(),
                         busy=self._run_active)
        dialog.show()
        return dialog

    def _loose_rows(self) -> list[OrphanRow] | None:
        """The rows of the list as the index holds them now; None where it
        cannot be read just now - a run from outside is writing it.

        Read on a connection of its own, opened and closed, like every
        hand-made change (`_edit`). Not while a run of this window is
        under way: it holds the index until it is done, and opening it
        would wait for that (`open_orphans`, `_orphans_follow`)."""
        if self._db_path is None:
            return []
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            return None
        try:
            entries = corrections_without_file(conn)
        except sqlite3.OperationalError:
            return None
        finally:
            conn.close()
        return orphans.rows_from(entries, self._settings.roots())

    def _orphans_follow(self) -> None:
        """An open list follows what happened: a run that began makes it
        wait, and after a run - or a change by hand, or Rückgängig, which
        can bring back an entry without a file - it shows what the index
        holds now. A list that is closed is read when it is opened.

        The window "Eigene Kategorien" follows at the same moments
        (`_user_categories_follow`, Aufgabe 490): the number of patches of
        an own category changes with every one of them."""
        for dialog in self.findChildren(
                OrphansDialog, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if not dialog.isVisible():
                continue
            if self._run_active:
                dialog.set_busy(True)
            else:
                dialog.show_rows(self._loose_rows(), busy=False)
        self._user_categories_follow()

    def _delete_orphans(self, rows: list[OrphanRow]) -> None:
        """"Ausgewählte endgültig löschen…" of the list: ask, delete, empty
        the undo history, say how many went (Aufgabe 451, A.1 (e) to (i)).

        **Not while a run is under way** - the button is grey then, and
        asked again here after the question, which waits for a person.

        **The history is emptied** once something was deleted (decision of
        2026-10-14 on Bericht 449, Frage 4 (a)): a step from before holds
        the entries of its reach and would write a deleted one back
        (`undo.History.clear`). The question says so.

        What is deleted is looked at again in the index, in the deletion's
        own transaction (`delete_corrections_without_file`): an entry
        whose file came back since stays, and the notice names what really
        went."""
        if self._db_path is None or not rows:
            return
        if self._run_active:
            self._orphans_follow()
            return
        box, yes = orphans.box(self.sender() if isinstance(self.sender(), QWidget) else self,
                               rows)
        self._exec_dialog(box)
        if box.clickedButton() is not yes:
            # Cancelled: the list stays as it is, with what is ticked.
            return
        if self._run_active:
            self._orphans_follow()
            return
        try:
            conn = open_db(self._db_path)
            try:
                deleted, _files = delete_corrections_without_file(
                    conn, [entry for row in rows for entry in row.entries])
            finally:
                conn.close()
        except sqlite3.OperationalError:
            self._notice(texts.ORPHANS_LOCKED, FAILURE, topic=DELETING)
            return
        if deleted:
            self._history.clear()
        # By name or counted apart, from the rows that were asked for - all
        # of them went when the number is theirs. Where some came back
        # meanwhile, which ones is not known without asking the index once
        # more; the notice then says so without numbers (Aufgabe 452, A.3).
        asked = sum(len(row.entries) for row in rows)
        self._notice(texts.ORPHANS_DELETED_NONE if not deleted
                     else orphans.deleted_text(rows) if deleted == asked
                     else texts.ORPHANS_DELETED_PART, SUCCESS, topic=DELETING)
        self._orphans_follow()

    # The three below are what a settings dialog of this window asks for
    # the question before a folder is removed (`settings_dialog.OwnAssignments`).

    def deleting_blocked(self) -> bool:
        """A run is under way: it holds the index until it is done, and a
        deletion beside it would wait for it or fail."""
        return self._run_active

    def own_in_folder(self, root: Root) -> FolderCorrections | None:
        """What the user assigned in the folder of `root` and what goes
        with it at copies elsewhere - the numbers of the remove question.
        None without an index, and where it cannot be read just now."""
        if self._db_path is None:
            return None
        try:
            conn = open_db(self._db_path)
        except sqlite3.OperationalError:
            return None
        try:
            return corrections_in_folder(conn, str(root.path))
        except sqlite3.OperationalError:
            return None
        finally:
            conn.close()

    def delete_own_in_folder(self, root: Root) -> None:
        """The tick of the remove question: delete for good what the user
        assigned in the folder of `root`, and the same at byte-identical
        copies in other folders (decision of 2026-10-14 on Bericht 449,
        Frage 6 (b)). Called by the dialog once the folder list is stored
        and before `roots_changed` starts the read (`SettingsDialog._store`).

        **The copies elsewhere stay in the list**, so their rows are
        brought up to date here - pill and chips at once, as after `×` -
        and not left to the read: taking out an entry that is not read
        starts none.

        **The history is emptied**, as after a deletion from the list
        (`_delete_orphans`), and the notice names what went. A read
        usually follows at once and writes over the strip, so the sentence
        is said again when that read has ended (`_run_over`)."""
        if self._db_path is None or self._run_active:
            return
        try:
            conn = open_db(self._db_path)
            try:
                gone, touched = delete_corrections_in_folder(conn, str(root.path))
                pairs = undo.refreshed(conn, self._model.all_rows, touched)
            finally:
                conn.close()
        except sqlite3.OperationalError:
            self._notice(texts.ORPHANS_LOCKED, FAILURE, topic=DELETING)
            return
        if not gone.total:
            return
        self._history.clear()
        self._model.replace_each(pairs)
        self._sync_filter_panel(self._model.all_rows)
        self._apply_filter()
        # What went in the folder, counted apart (Aufgabe 452, A.5), the
        # rejections apart (Aufgabe 596). **No duplicates and no "nur
        # hier"** since Aufgabe 599 (decision F-3 of 2026-10-31 on Bericht
        # 598): the notice reads the same with and without them. Up to 598
        # "…, auch an 2 Duplikaten" and, where copies and authors came
        # together, "…, dazu 2 Autoren nur hier" (Aufgabe 466, B-a of
        # Bericht 465). **Different ones counted, and what was assigned
        # named beside removed categories**, as in the question before,
        # since Aufgabe 604 (E1, E5; `deleted_notice`); up to 603 the
        # entries were counted here, `gone.categories` and so on.
        text = deleted_notice(root.label, gone)
        # Last: `_apply_filter` empties the strip.
        self._notice(text, SUCCESS, topic=DELETING)
        self._say_after_run = text
        self._orphans_follow()

    def _install_protection(self) -> None:
        """Tell the guard about the list as it is now.

        `cli/gui.py` does this once at startup. Since β (Aufgabe 306) the
        export box *is* the protection switch, and an entry turned into an
        export target - or out of one - in the settings dialog has to take
        effect in this session: otherwise the new target would still sit in
        `PROTECTED_ROOTS` and the next export into it would be refused,
        while the old one stayed open until the program was restarted.

        Here, on the window, and not in `Settings` or the dialog: the same
        reason `cli/gui.py` gives - those are built with throwaway stores
        all over the test suite.
        """
        protection.set_protected_roots(protected_paths(self._settings.roots()))

    # --- the MIDI interface ---------------------------------------------

    def _apply_remembered_port(self, ports: tuple[Port, ...]) -> None:
        """Hand the button the remembered interface, if it resolves to one.

        The four cases are `port_choice`'s and are not re-derived here:
        `port-unnamed`, `port-ready`, `port-not-found`, `port-not-unique`.
        **`PortCheck.port` is filled on exactly one of them**, which is
        why this reads the case rather than testing the field - a caller
        that tested the field would work today and would be one refactor
        away from taking a port out of a branch that has none.

        Nothing is probed here, on any branch. The button starts grey
        whatever comes back, and the first check is the user's press.

        > **`__init__` now passes the real list** (Aufgabe 179, B2), and
        > this paragraph used to say the opposite: until 178 it passed an
        > empty tuple, no remembered name could resolve against it, and
        > `set_port` was therefore unreachable from `__init__`. That is
        > what made a chosen interface disappear at every start, and it
        > is corrected rather than annotated because a docstring that
        > states a rule the code no longer follows is worse than none.
        > The price is named at the call site: one ALSA client at
        > startup, where Aufgabe 171 spent none.

        **Three of the four branches hand the button a name, and only one
        of them takes it from the check** (Aufgabe 179, B3):

            port-ready       check.port.name   the port that answers to it
            port-not-found   the remembered one
            port-not-unique  the remembered one
            port-unnamed     nothing - there is nothing to show

        The two middle ones must read the *remembered* name, because
        `PortCheck.port` is `None` on both (measured 2026-09-01,
        `doku/messung-aufgabe179`) - that is the negation of Abschnitt
        126.6, and this reads the case rather than the field so that no
        branch can start taking a port out of one that has none.

        They hand it over all the same, and that is the decision of E4 and
        not an oversight: the button then shows the interface, stays grey
        because nothing has been checked, and a press asks for a
        connection on that name. Since Aufgabe 219 (`bebba52`) the press
        runs no `probe_iam` child of its own: the button emits
        `connect_requested` (`connect_button._on_clicked`), this window
        paints `checking…` and calls `PreviewController.connect_server`
        (`_on_connect_requested`), and the client starts the pre-listen
        server on that port. A port that is not there fails the connect,
        and `_on_server_connect_failed` turns the button red with the
        reason in the banner. **A visible consequence:** with a name set,
        a left click checks instead of opening the dialog
        (`_on_connect_clicked` reads `port()`), so a missing interface is
        now re-chosen through the right click or the menu.
        """
        if self._nme_way():
            # NME chosen (Aufgabe 509): the button names it and its port -
            # since 539 only a port chosen in the dialog; the remembered
            # MIDI interface waits in its key.
            self._connect.set_port(
                connect_button.nme_port_name(self._settings.nme_port()))
            return
        remembered = self._settings.midi_port()
        check = port_choice.check_remembered_port(remembered, ports)
        if check.case == port_choice.PORT_READY:
            self._connect.set_port(check.port.name)
        elif check.case in (port_choice.PORT_MISSING,
                            port_choice.PORT_NOT_UNIQUE):
            self._connect.set_port(remembered)

    def _output_ports(self) -> tuple[Port, ...]:
        """The sequencer's output ports. **The one place this window asks.**

        Counted from the source, since `/dev/snd` is not reachable from
        the sandbox this was written in: one call makes one
        `rtmidi.MidiOut` (`RtMidiBackend.output_names` -> `_make`), and
        Aufgabe 167 measured that the ALSA client appears when that object
        is *created*, not when a port is opened. So one client per
        opening of the dialog, out of 64 - **and up to Aufgabe 423 it was
        never given back**: `del handle` left it to the garbage collector,
        and at the device on 2026-10-09 every opening still held its
        client when the window closed (Bericht 423, Teil D). Since
        Aufgabe 424 `output_names` frees it before returning
        (`ports._release`), so the dialog costs a client only while it
        lists.

        **Three callers, counted** (`grep -n '_output_ports()'` in this
        file, 2026-10-09, Aufgabe 427; two up to 426): `__init__`, once;
        `open_port_dialog`, once per opening that was handed no list; and
        `_on_connect_clicked`, once per left click on red, which hands its
        list on to the dialog when it opens one (P1: the click looks
        whether the remembered interface is there). Up to Aufgabe 423 a
        start with the dialog never opened kept one client, and each
        opening kept one more.

        The startup one is Aufgabe 179's and was argued for: without it
        the remembered name has nothing to match against and is dropped at
        every start. The one on red is a question the user asks with the
        click. What stays refused is the *repeated* ask - no timer, no
        refresh, no second call inside a branch - because that spends the
        same client over and over for a question nobody asked.

        **Both halves of `MidiUnavailable` are answered with an empty list
        rather than an exception**, and the docstring of that class names
        exactly two:

            python-rtmidi is not installed   -> `ports.rtmidi()`, and it
                                                raises in `RtMidiBackend.
                                                __init__`
            the ALSA sequencer would not open -> `RtMidiBackend._make`,
                                                reached from
                                                `output_names`

        `PortDialog` has a line for exactly that state ("no ports"), and
        its docstring names this machine's sandbox as a real way of
        reaching it. A traceback in its place would be the window
        disappearing because no interface is plugged in.

        **Until Aufgabe 258 only the second one was answered that way**,
        and the difference was one line of indentation: the backend was
        built *above* the `try`, so the first case flew past the `except`
        and `__init__` never finished. `python-rtmidi` is optional
        (`[project.optional-dependencies]`, measured in Abschnitt 163.4:
        `pip install g1patchhamster` does not fetch it), so the case is
        not exotic - it is what a fresh installation does. **The
        construction now sits inside the guarded block**, which is the
        whole of the repair.

        **One case of the second half is told apart since Aufgabe 425**
        (T2, Auftraggeber 2026-10-09): a sequencer with no client left
        (`SequencerFull`) still gives the empty list, and
        `_ports_full` says so, for the dialog's sentence - "plug the
        interface in" is wrong advice there, a restart is the help. Set
        on every call, so it always describes the last listing; every
        other failure leaves it `False` and keeps `PORT_NONE`.

        **And the first half since Aufgabe 581** (Auftraggeber
        2026-10-30, after a test of the Arch package on a machine without
        `python-rtmidi`): `RtMidiMissing` gives the empty list as well,
        and `_ports_no_rtmidi` says so, in the same way and for the same
        reason - the cable is wrong advice for a missing package. The
        backend is built on every call while none was handed in, so the
        import is tried again at each listing, and a package installed in
        the meantime is found by the next one (Bericht 581, A.1).
        """
        self._ports_full = False
        self._ports_no_rtmidi = False
        try:
            backend = self._midi_backend
            if backend is None:
                # Inside the `try` on purpose - see above. Building one
                # imports `rtmidi`, and that import is the first of the
                # two failures.
                backend = RtMidiBackend()
            return output_ports(backend)
        except SequencerFull:
            self._ports_full = True
            return ()
        except RtMidiMissing:
            self._ports_no_rtmidi = True
            return ()
        except MidiUnavailable:
            return ()

    def open_port_dialog(self, ports: tuple[Port, ...] | None = None
                         ) -> PortDialog:
        """Choose the MIDI interface, and hand the answer to the button.

        Returns the dialog for the same reason `open_settings` does: a
        headless test has nobody to click `exec()` shut.

        `ports` is a list the same click has just read (Aufgabe 427: the
        click on red looks for the remembered interface first), so that
        one click lists the sequencer once; `None` - every other way
        here - lists now. `_ports_full` and `_ports_no_rtmidi` then still
        describe that one listing.

        **This window does not write the name.** `PortDialog.accept` puts
        it into QSettings (Aufgabe 173, 2d). A second writer for one key is
        how two spellings of one interface end up in one file - which is
        why the one other caller of `Settings.set_midi_port` in `src/`,
        since Aufgabe 521, writes nothing a user chose: `cli/gui.
        port_for_connect` replaces the remembered name only with the same
        device under new connection numbers, right before a connect.

        **And the dialog does not check.** It chooses and stores, even
        when nothing answers - the decision of the Auftraggeber, and the
        reason is that a G1 is usually switched off while somebody is
        setting the program up. The button stays grey afterwards, and
        that is right: a chosen interface that has not answered yet is
        exactly what grey means.
        """
        if ports is None:
            ports = self._output_ports()
        # **The NME entry and what the bridge answers** (Aufgabe 509, B3):
        # asked here, as the ports are listed, and handed in. Since
        # Aufgabe 539 with NME's ports (`synth_ports`): a status question
        # and the events, nothing sent; `PROBE_SECONDS` at most each on
        # this thread. A target without the question answers as before.
        nme_answers = None
        nme_ports: tuple[int, ...] = ()
        if self._nme_target is not None:
            asking = getattr(self._nme_target, "synth_ports", None)
            if asking is None:
                nme_answers = self._nme_target.is_available(
                    timeout=NME_PROBE_SECONDS)
            else:
                found = asking(timeout=NME_PROBE_SECONDS)
                nme_answers = found is not None
                nme_ports = nme_ports_to_offer(found)
        # The empty list has three sentences (Aufgabe 425, T2; Aufgabe
        # 581): a full sequencer asks for a restart, a missing
        # MIDI package for the package, anything else for the interface. Which
        # package depends on the platform (Aufgabe 621): the sentence names
        # python-rtmidi, and asks for a reinstall where that is supriya-midi
        # (618 F-3 (a)).
        if self._ports_full:
            empty_text = texts.PORT_ALSA_FULL
        elif self._ports_no_rtmidi:
            empty_text = (texts.PORT_NO_SUPRIYA if uses_supriya()
                          else texts.PORT_NO_RTMIDI)
        else:
            empty_text = None
        dialog = PortDialog(self._settings, ports, self,
                            empty_text=empty_text,
                            nme_answers=nme_answers, nme_ports=nme_ports)
        # On `accepted` rather than on what `exec()` returns: it is the
        # same event, raised by the same `accept()`, and it is the one a
        # test can reach without a modal loop.
        dialog.accepted.connect(lambda: self._apply_dialog_choice(dialog))
        self._exec_dialog(dialog)
        return dialog

    def _apply_port_change(self, name: str) -> None:
        """What one confirmed port dialog does to the running state (D1).

        **Every confirmed dialog ends the running server, deliberately and
        at once** - as a job on the preview worker, never here: `close()`
        takes the client's lock and can hang behind a running transfer
        for up to 30 s plus the ending ladder. The milder form - marking
        the client as used up and restarting at the next order - was
        weighed in Aufgabe 217 and is rejected here for its reason: it
        would let the old-port server live on in exactly the window in
        which the accident of 129.9 happened ("Ein Patch ging ueber den
        Uno hinaus, waehrend in den Einstellungen 'Scarlett' stand").

        **The same name too, since Aufgabe 424** (E6, Auftraggeber
        2026-10-09). Up to 423 an unchanged name ended nothing - "a server
        on the right port has done nothing to deserve a restart". It had:
        a server whose interface was unplugged and plugged back in holds
        subscriptions ALSA has dropped, hears nothing and says nothing
        (Bericht 423, B1 and Teil D), and choosing the interface again is
        what a user does about it. The dialog is now that way out, and it
        costs one detection.

        The slot labels go back to "unbekannt" with the server: what
        they said was learned over the old server. The button goes back
        to grey through `set_port`, as it always has - deliberately not to
        `disconnected` (B4) - and since Aufgabe 427 that grey names the
        interface, `connect · mioXC` (P3). **"Übernehmen" does not
        connect** (P2, Auftraggeber 2026-10-09): a press on that face
        does.

        A step sentence of a connect the dialog cut short goes too
        (Aufgabe 427): the right click reaches the dialog while
        `checking…` runs, the job's answers are dropped by the
        generation guard, and nothing else would ever take its `(1/2)` or
        `(2/2)` back. Since Aufgabe 536 the step stands in the display, and
        `set_port` takes it back: its new state resets `_connect_step`
        (`_on_connect_state`). **Up to Aufgabe 539 a call of the banner's
        `_clear_steps` stood here as well**, which 536 had removed: it
        raised `AttributeError` inside this slot - swallowed by Qt - and
        the delegate never heard of the way chosen (Bericht 539, Teil D).
        """
        if self._preview is not None:
            self._preview.end_server()
            # Back from NME (Aufgabe 509): the MIDI way again, after the
            # NME way's end above.
            self._preview.set_target(self._preview_target)
            self._preview.forget_slot_names()
        self._connect.set_port(name)
        self._take_back_for_a_new_way()
        self._tell_delegate_the_way()

    def _take_back_for_a_new_way(self) -> None:
        """A port or a way was chosen: what the strip says about connecting
        and sending was said about the old one, and goes - failure, hint or
        not (Aufgabe 553, M-c of Bericht 552, F3 (a), Auftraggeber
        2026-10-26). Up to 552 a red sentence about the old port stayed,
        its button "Verbinden" now connecting the new one (552 B1, `a09`),
        and `PREVIEW_NME_SILENT` told to click `not connected` beside a
        grey `disconnected` (552 B2, `n03`, `n04`). The same name chosen
        again counts: it ends the server as any choice does (E6 of 424).
        Notices of other topics stay."""
        self._similar_banner.take_back(CONNECTION)
        self._similar_banner.take_back(SENDING)

    def _apply_dialog_choice(self, dialog: PortDialog) -> None:
        """What a confirmed dialog chose: a MIDI port or NME (509)."""
        if dialog.chosen_route() == ROUTE_NME:
            self._apply_nme_choice(dialog.chosen_nme_port())
        else:
            self._apply_port_change(dialog.chosen())

    def _apply_nme_choice(self, port: int) -> None:
        """NME was chosen, with `port` (Aufgabe 509, B1, B2, B7).

        **The two ways exclude each other** (B7): the MIDI way's server is
        ended first - `end_server` on the pool, as for any port change -,
        and only then does the controller take NME. With NME no server
        starts: its connect asks the bridge and nothing else. The button
        goes grey with NME and the port; "Übernehmen" does not connect,
        as for a MIDI port (P2 of Aufgabe 427).
        """
        if self._preview is not None:
            self._preview.end_server()
            self._preview.set_target(self._nme_target)
            self._preview.forget_slot_names()
        self._connect.set_port(connect_button.nme_port_name(port))
        self._take_back_for_a_new_way()
        self._tell_delegate_the_way()

    def _chosen_target(self):
        """The target the remembered way asks for (Aufgabe 509)."""
        if self._nme_way():
            return self._nme_target
        return self._preview_target

    def _nme_way(self) -> bool:
        """Whether previews go through NME: chosen in the port dialog,
        and the window has the way at all. Up to Aufgabe 538 with a port
        as well; since 539 the port is found (E1)."""
        return (self._nme_target is not None
                and self._settings.preview_route() == ROUTE_NME)

    def _tell_delegate_the_way(self) -> None:
        delegate = getattr(self, "_name_delegate", None)
        if delegate is not None:
            delegate.set_nme_route(self._nme_way())
            self._table.viewport().update()

    def _exec_dialog(self, dialog) -> int:
        """`exec()`, in a method of its own so a headless test can replace
        it - the same device as `_report_unfinished`, and for the same
        reason: what is being tested is the path to here, and a modal loop
        with nobody to close it hangs the suite rather than failing it."""
        return dialog.exec()

    def _on_connect_clicked(self) -> None:
        """The left click, minus the half the button already answers.

        The button's own `clicked` handler emits `connect_requested` or
        `disconnect_requested` where a press means one of those, and
        refuses silently otherwise. So the halves of the Auftrag are
        already partly done, and doing them again here would mean two
        requests racing for one press.

        **Two cases are answered here**, and they are read off different
        things on purpose:

        * **no port** - read off `port()` and not off the state:
          `no-port` is also the state of a port that is chosen but never
          connected, and that one must connect, not re-open the dialog.
          The dialog opens.
        * **red** - read off the state (Aufgabe 260, Auftraggeber
          2026-09-16). **Since Aufgabe 427** (P1, Auftraggeber
          2026-10-09) red connects again when the remembered interface is
          on the machine (`_remembered_port_present`), through the
          button's `reconnect()` - `checking…`, then green or red, no
          dialog. Only when it is missing does the dialog open, as it
          always did from 260 to 426. `is_busy()` guards it because the
          button's refusal and its face are deliberately two fields
          (`_on_clicked`): today nothing paints red while work is in
          flight, and this way nothing has to stay true for the refusal
          to hold.

        Both halves run on the *same* press: this slot is the second
        `clicked` receiver, after the button's own. The order is
        measured (`doku/messung-aufgabe260/a3_maustasten.txt`), and **one
        press asks at most once** in either order: the button's own
        handler refuses red, and `reconnect()` refuses anything but an
        idle red - so if this slot ran first, the `checking…` it
        started would make the button's handler refuse as busy.
        """
        if not self._connect.port():
            self.open_port_dialog()
            return
        failed = (self._connect.state() == connect_button.NOT_CONNECTED
                  and not self._connect.is_busy())
        if not failed:
            return
        if self._nme_way():
            # Red on the NME way (Aufgabe 509): there is no interface to
            # look for - ask the bridge again, as `PREVIEW_NME_SILENT`
            # tells the user to.
            self._connect.reconnect()
            return
        # **One listing per click**, handed on to the dialog when it opens
        # - the rule of `_output_ports`: no second call inside a branch.
        try:
            ports = self._output_ports()
        except Exception as error:  # noqa: BLE001 - a click on red must lead somewhere
            print(f"g1patchhamster: listing the MIDI ports failed: {error!r}",
                  file=sys.stderr, flush=True)
            ports = None
        if ports is not None and self._remembered_port_present(ports):
            self._connect.reconnect()
        else:
            self.open_port_dialog(ports)

    def _remembered_port_present(self, ports: tuple[Port, ...]) -> bool:
        """Whether the remembered interface is among `ports`.

        **The rule is the one the connection itself applies** (Aufgabe
        427, B.1): "present" here means exactly "the server would find
        it" - a click that connects again where the server would refuse
        would only turn red a second time.

        **Since Aufgabe 521 that rule is `port_choice`'s, everywhere**
        (B1): exact name, then a substring only one port contains, then the
        same device under other connection numbers (`renumbered`); none or
        several is a refusal. Up to 520 the server resolved with
        `ports.choose` alone, and this method followed it: a renumbered
        interface counted as missing here and the dialog opened, while the
        start of the window had already shown it as found (Bericht 423,
        W-7). Now the start, this click and the server
        (`port_choice.require_remembered_port`) agree, and the connect the
        click starts writes the new name before the server is started
        (`cli/gui.port_for_connect`) - this window still writes nothing.

        The click reads `ports` through `_output_ports`, which gives the
        listing's ALSA client back before it returns (`ports._release`,
        since Aufgabe 424) - so a click on red costs a client only while
        it lists. A full sequencer (`SequencerFull`) and every other
        `MidiUnavailable` give the empty list there, and an empty list
        finds nothing: the dialog opens and says which (Aufgabe 425,
        T2). Anything else the listing raises is answered the same way
        by the click, with one line on stderr - a click on red must lead
        somewhere.

        A plain question of a list; nothing is opened and nothing sent.
        """
        check = port_choice.check_remembered_port(self._settings.midi_port(),
                                                  ports)
        return check.case == port_choice.PORT_READY

    def _on_connect_context_menu(self, where: QPoint) -> None:
        """The right click: the dialog, straight away.

        A menu with one entry was the alternative and is not built: it
        would be a click to reach a click, and this window already says
        elsewhere what it thinks of controls hidden in menus (see the
        export button). Nothing is destroyed by opening it either - the
        dialog writes only on `Apply` and has a Cancel, so an accidental
        right click costs one keystroke.

        `where` is the position Qt hands to `customContextMenuRequested`.
        Unused: the dialog places itself on the window, not on the
        pointer.
        """
        self.open_port_dialog()

    def _on_connect_arrow(self) -> None:
        """The arrow ▾ in the connect button, or F4 / Alt+Down on it
        (Aufgabe 554, way a): the dialog of the right click. The button
        asks only outside `checking…` (`ConnectButton._ask_for_port`)."""
        self.open_port_dialog()

    def _on_connect_state(self, state: str) -> None:
        """The courtesy half of "ohne Verbindung kein Vorhoeren" (C2).

        The play button in the name column dims and refuses while the
        connection is not green; the context menu asks the button's live
        state itself when it is built, so only the painted delegate needs
        telling here. Guarded with `getattr` because the button announces
        its first state from its constructor, before `_build_central`
        has built a table to tell.
        """
        connected = state == connect_button.CONNECTED
        # A new state ends the step it had; a connect says its first step
        # only after the button shows `checking…` (`_on_preview_step`).
        self._connect_step = 0
        delegate = getattr(self, "_name_delegate", None)
        if delegate is not None:
            delegate.set_connected(connected,
                                   checking=state == connect_button.CHECKING)
            self._table.viewport().update()
        self._show_connect_tooltip()
        self._follow_g1_activity()
        self._sync_notice_action()

    def _show_connect_tooltip(self) -> None:
        """The connect button's tooltip for its face, one sentence each
        (Aufgabe 553, F5 (a) and B.4 of Bericht 552): grey `disconnected`
        "Klicken, um einen Port zu wählen" - a press opens the dialog
        there (I4) -, blue `connect` "Klicken zum Verbinden", green "Klicken
        zum Trennen" (Aufgabe 530, B4), red "Klicken, um neu zu verbinden.
        Rechtsklick: Port wählen.", `checking…` "Bitte warten …". Up to 552
        both greys said "Klicken zum Verbinden" (534, P1) and red and
        `checking…` the sentence about both mouse buttons.

        **Since Aufgabe 554** grey `disconnected` after a disconnect says
        "Klicken zum Verbinden" as blue does - a press connects on both -,
        and the arrow ▾ "Port wählen" (`set_arrow_tooltip`; the button
        shows it over the arrow, and its own sentence while `checking…`)."""
        tip = {
            connect_button.NO_PORT: texts.CONNECT_BUTTON_TOOLTIP_NO_PORT,
            connect_button.CHOSEN: texts.CONNECT_BUTTON_TOOLTIP_DISCONNECTED,
            connect_button.DISCONNECTED: texts.CONNECT_BUTTON_TOOLTIP_DISCONNECTED,
            connect_button.CONNECTED: texts.CONNECT_BUTTON_TOOLTIP_CONNECTED,
            connect_button.NOT_CONNECTED: texts.CONNECT_BUTTON_TOOLTIP_FAILED,
            connect_button.CHECKING: texts.CONNECT_BUTTON_TOOLTIP_WAIT,
        }[self._connect.look()]
        self._connect.setToolTip(tip)
        self._connect.set_arrow_tooltip(texts.CONNECT_BUTTON_TOOLTIP_ARROW)

    def _follow_g1_activity(self) -> None:
        """Tell the display whether work is under way (Aufgabe 530, B6):
        a connect or a disconnect (the button is busy) or a patch on its
        way, until its outcome - the light is yellow. Lit for as long as
        either runs; their end lights it for `DIM_AFTER_MS` more
        (`G1Display.set_busy`). Run on every change of the button's state
        and of the light."""
        if self._g1_display is None:
            return
        light = self._preview.lights.light if self._preview is not None else None
        sending = light is not None and light.state in preview_state.YELLOW
        self._g1_display.set_busy(self._connect.is_busy() or sending)

    def _is_connected(self) -> bool:
        """One question, one place: may a preview be offered right now?

        Read off the button, which mirrors the client (129.9). The
        guarantee sits in the client itself - `open_patch` raises without
        a connected server - this is only what greys the affordances out.
        """
        return self._connect.state() == connect_button.CONNECTED

    def _on_connect_requested(self) -> None:
        """A press asked for a connection. Queue it and say so.

        Without a preview controller there is nothing to connect to and
        the press changes nothing - deliberately not `checking…`, which
        would be a wait for an answer that cannot come.
        """
        if self._preview is None:
            return
        # A new attempt: what was said about the last one goes (Aufgabe
        # 553, M-c of Bericht 552) - for as long as `checking…` stands; a
        # failure brings its own sentence again.
        self._similar_banner.take_back(CONNECTION)
        self._connect.show_checking()
        self._preview.connect_server()

    def _on_disconnect_requested(self) -> None:
        """A press on green asked for the line to be freed (E2/E4).

        On the worker, never here: `close()` can hang behind a running
        transfer for up to 30 s plus the ending ladder.
        """
        if self._preview is None:
            return
        # Freed on purpose: nothing said about connecting holds any more
        # (Aufgabe 553, M-c of Bericht 552).
        self._similar_banner.take_back(CONNECTION)
        self._connect.show_disconnecting()
        self._preview.disconnect_server()

    def _on_server_connected(self, info) -> None:
        """The client has a ready server: green, with what it heard.

        `info.firmware` may be `None` - a server can be ready on the
        idle stream alone - and the button then names the interface with
        no invented number behind it (B2; the name since Aufgabe 424, E9).

        **The slot names are already on screen by the time this runs**
        (Aufgabe 250, E1): the same job read them and emitted
        `slots_known` immediately before this, so there is no refresh
        left to ask for here. Up to 249 this line asked - and only on
        the change to green, because the mirror and the job both
        announced an ordinary connect. The mirror is now gated while a
        connect job runs (`PreviewController._on_server_ready`), so this
        handler sees one announcement per press and needs no guard of
        its own.
        """
        self._connect.show_connected(info.firmware)
        # The steps of the connect are the display's since Aufgabe 536
        # (B4); up to 535 the two step sentences were taken off the strip
        # here. What goes now is a notice the connection has overcome -
        # "Keine Verbindung zum G1 …" and the like, failure or not (the
        # Auftraggeber's answer of 2026-10-24 during Aufgabe 536).
        self._similar_banner.take_back(CONNECTION)

    def _on_server_connect_failed(self, message: str) -> None:
        """Red, and the reason into the banner - the one place preview
        outcomes go. The sentence arrives ready-made from `message_for`,
        like every failure the worker reports. Its kind and button by the
        name of its text (`PreviewController.failure`; Aufgabe 536)."""
        self._connect.show_not_connected()
        self._say_preview_failure(message, sending=False)

    def _on_server_disconnected(self) -> None:
        """A deliberate disconnect finished: grey `disconnected` (E3).

        The slot labels go back to "unbekannt" as well: the whole point
        of freeing the line (E4) is that another program - NME - may now
        send, and what the slots hold afterwards is exactly what this
        window no longer knows.
        """
        self._connect.show_disconnected()
        self._preview.forget_slot_names()

    def _on_server_gone(self) -> None:
        """The held server was lost without anybody pressing anything -
        a fatal answer or a timeout mid-life. Red, not grey: E3 keeps
        grey `disconnected` for the deliberate act.

        No step sentence to take back here (Aufgabe 427, P5): mid-life
        none is on show, and during a connect the job that lost its
        server ends in `connect_failed`, whose banner replaces the step
        (`_on_server_connect_failed`).

        The display lights up for it (Aufgabe 530, a setting of the B6
        list: a connection lost is a failure of the connection, though no
        connect was running).

        **And the strip says so since Aufgabe 553** (F7 (a), Auftraggeber
        2026-10-26): "Die Verbindung zum G1 ist abgebrochen." with
        "Verbinden" - up to 552 the button turned red and the strip said
        nothing (Bericht 552, `a14`). Only where no order runs: a patch on
        its way (the light is yellow) or a connect (the button is busy)
        ends in a sentence of its own, which the job reports after this
        (`_abandon` fires `on_gone` before the error is raised, and both
        cross on one queued road) - read before `show_not_connected`
        clears the busy flag."""
        light = self._preview.lights.light if self._preview is not None else None
        order = (self._connect.is_busy()
                 or (light is not None and light.state in preview_state.YELLOW))
        self._connect.show_not_connected()
        if not order:
            kind, action, topic = PREVIEW_NOTICES["PREVIEW_CONNECTION_LOST"]
            self._notice(texts.PREVIEW_CONNECTION_LOST, kind, action=action,
                         topic=topic)
        if self._g1_display is not None:
            self._g1_display.wake()

    def _preview_row(self, row: PatchRow) -> None:
        """The per-row play button. Selecting a row deliberately does not
        do this - selection shows the detail panel and nothing more.

        **A 2.10 row on the NME way is refused here** (Aufgabe 509, B7):
        no call to the bridge, the sentence that points at a MIDI port, no
        "send anyway". Read off `row.format_family`, which the click
        carries; `NmeClient` refuses again from the file itself."""
        if self._preview is not None:
            if self._nme_way() and row.format_family == "2.10":
                kind, action, topic = PREVIEW_NOTICES["PREVIEW_210_VIA_NME"]
                self._show_notice(texts.PREVIEW_210_VIA_NME, kind, action=action, topic=topic)
                return
            self._sent = (row, self._preview.slot)
            self._preview.preview(Path(row.path), row.name, key=row.file_id)

    def _send_again(self) -> None:
        """"Noch einmal senden" (Aufgabe 536, B6): the patch sent last, to
        the slot it went to, by the way a click on its headphones takes -
        `_preview_row`, no second one. A slot chosen since is set back
        first, so the lamp shows where it goes."""
        if self._sent is None or self._preview is None:
            return
        row, slot = self._sent
        if self._preview.slot != slot:
            self._preview.set_slot(slot)
        self._preview_row(row)

    def _on_preview_light(self) -> None:
        """The controller's light or lock moved (Aufgabe 508): hand it to
        the delegate and repaint, as `_on_connect_state` does for the
        connection."""
        delegate = getattr(self, "_name_delegate", None)
        if delegate is not None:
            delegate.set_preview_light(self._preview.lights.light,
                                       self._preview.lights.locked)
            self._table.viewport().update()
        self._follow_g1_activity()
        # Line 2 says what became of the patch (Aufgabe 536, B4), and "Noch
        # einmal senden" is locked while one is on its way (B6).
        self._show_g1_display()
        self._sync_notice_action()

    def _on_slot_chosen(self, index: int) -> None:
        """A slot button was pressed: ask the controller (Aufgabe 528). The
        buttons and the display follow its `slot_changed`, so a press
        changes nothing on screen by itself - except that it lights the
        display (Aufgabe 530, B6), also on the slot already chosen."""
        if self._g1_display is not None:
            self._g1_display.wake()
        if self._preview is not None:
            self._preview.set_slot(index)

    def _on_preview_slot(self, index: int) -> None:
        """The controller's slot changed: one lamp, and line 1."""
        if self._slot_buttons is not None:
            self._slot_buttons.set_current(index)
        self._show_g1_display()

    def _on_slots_known(self, slots: dict) -> None:
        """New names, or none: line 1 of the display again.

        `slots` is not read here: the controller has kept it before this
        runs (`PreviewController.slot_names`), and the display reads it
        from there like everything else it shows. Up to Aufgabe 527 this
        relabelled the four entries of the slot list, which were the only
        place the names were kept. **Nothing here can change the chosen
        slot**: the display only reads it, which is what the blocked
        signals of the list stood guard over.
        """
        self._show_g1_display()

    def _show_g1_display(self) -> None:
        """Both lines of the display from what they show (Aufgabe 528):
        the controller's slot and names, the button's state, port and
        firmware - `g1_panel.display_lines`, a plain function. Run on a
        change of any of them, after a language switch with the header,
        and never with a display missing: the button paints its first
        face before any header is built."""
        if self._g1_display is None or self._preview is None:
            return
        slots = self._preview.slot_names
        light = self._preview.lights.light
        sending = self._send_word()
        if light is not None and light.slot == self._preview.slot:
            # Line 1 names the patch line 2 speaks of (Aufgabe 536, B4: "„…“
            # wird gesendet" and "liegt im Anhör-Slot D" are the display's
            # now) - not what the slot held before, which beside "sendet …"
            # would read as the patch on its way. Once arrived, the name it
            # arrived under, until the next send: NME's way reads no slot
            # names, and on the MIDI way they are read again only after it.
            if light.state == preview_state.ARRIVED and self._arrived_name:
                slots[light.slot] = self._arrived_name
            elif sending is not None:
                slots[light.slot] = light.name
        self._g1_display.show_lines(*g1_panel.display_lines(
            self._preview.slot, slots,
            self._connect.state(), self._display_port(),
            self._display_firmware(), self._connect.is_disconnecting(),
            sending=sending, step=self._connect_step))

    def _display_port(self) -> str:
        """The button's port for line 2 - on the NME way without a chosen
        port, with the port the last connect or send found (Aufgabe 539,
        the Auftraggeber's answer to F3): `Animatek NME · Port 2`."""
        port = self._connect.port()
        if port == connect_button.NME_NAME and self._nme_way():
            found = getattr(self._nme_target, "synth_port", None)
            if found:
                return connect_button.nme_port_name(found)
        return port

    def _display_firmware(self) -> str | None:
        """The firmware for line 2. On the MIDI way the button's, as the
        connect heard it. **On the NME way the OS NME last named for the
        port line 2 shows** (Aufgabe 750; the Auftraggeber's answer to HALT
        750, F-1 (b), F-2 (a)): the client's `synth_os`, renewed at the
        connect and at every send, and only when its port is the one
        `_display_port` names - never a version for another port. None
        otherwise, and the face is NME's name and port as up to 749."""
        if not self._nme_way():
            return self._connect.firmware()
        seen = getattr(self._nme_target, "synth_os", None)
        if not seen:
            return None
        port, version = seen
        if self._display_port() != connect_button.nme_port_name(port):
            return None
        return version

    def _on_preview_step(self, text: str) -> None:
        """A sentence of the controller between the outcomes: one of the
        two steps of a connect goes to line 2 of the display (Aufgabe 536,
        B4). Read off the sentence, which the controller has just made in
        the language on show. "Noch nicht bestätigt" says the light."""
        if text == texts.PREVIEW_STEP_FIND:
            self._connect_step = 1
        elif text == texts.PREVIEW_STEP_NAMES:
            self._connect_step = 2
        else:
            return
        self._show_g1_display()

    def _send_word(self) -> str | None:
        """What line 2 says about a sent patch, or None for the connection
        (Aufgabe 536, B4; F-1 (a)): only for the slot it went to, and only
        while connected - a disconnect or a lost line takes it away at once
        (B5). On its way it says so for as long as that lasts; arrived or
        not, only while the display is lit, so that once it dims line 2
        names the connection again."""
        light = self._preview.lights.light
        if (light is None or light.slot != self._preview.slot
                or self._connect.state() != connect_button.CONNECTED):
            return None
        if light.state == preview_state.SENDING:
            return texts.G1_DISPLAY_SENDING
        if light.state == preview_state.UNCONFIRMED:
            return texts.G1_DISPLAY_UNCONFIRMED
        if self._g1_display is None or not self._g1_display.is_lit():
            return None
        if light.state == preview_state.ARRIVED:
            return texts.G1_DISPLAY_ARRIVED
        if light.state == preview_state.FAILED and light.reason == preview_state.TIMED_OUT:
            return texts.G1_DISPLAY_NOT_CONFIRMED
        if light.state == preview_state.FAILED and light.reason in (
                preview_state.REFUSED, preview_state.NO_ANSWER, preview_state.CONNECTION_LOST):
            return texts.G1_DISPLAY_NOT_ARRIVED
        return None

    def _on_display_lit(self, _lit: bool) -> None:
        self._show_g1_display()

    def _on_preview_loaded(self, name: str) -> None:
        """A patch arrived: its name for the display, and a notice about
        sending that this overcomes goes (Aufgabe 536; the Auftraggeber's
        answer of 2026-10-24). No sentence any more - "„…“ liegt im
        Anhör-Slot D" is the display's (B4)."""
        self._arrived_name = name
        self._similar_banner.take_back(SENDING)
        self._show_g1_display()

    def _on_preview_failed(self, message: str) -> None:
        self._say_preview_failure(message, sending=True)

    def _say_preview_failure(self, message: str, *, sending: bool) -> None:
        """A sentence of the preview controller in the strip, its kind,
        button and topic read off the name of its text
        (`PreviewController.failure`, `PREVIEW_NOTICES`). "Noch einmal
        senden" only for a send that failed and a row to send again;
        a connect has nothing to send."""
        key = self._preview.failure
        kind, action, topic = PREVIEW_NOTICES.get(
            key, (FAILURE, None, SENDING if sending else CONNECTION))
        if action == SEND_AGAIN and (not sending or self._sent is None):
            action = None
        self._show_notice(message, kind, action=action, topic=topic)

    def _show_notice(self, text: str, kind: str = HINT, **options) -> None:
        """`_notice`, under the name the preview and the detail panel have
        always reached it by."""
        self._notice(text, kind, **options)

    def _clear_notice(self, text: str) -> None:
        """Take **one named sentence** off the banner, and only that one.

        Until Aufgabe 220 the banner had no way of emptying itself at
        all: every writer set a text and made it visible, and the single
        `setVisible(False)` in the file sits in `_apply_filter`, where it
        belongs to the similarity ranking. So a sentence stayed until
        some other message replaced it - which the Auftraggeber saw at
        the device on 2026-09-06: the cold-start sentence stood through
        the connect, through a preview and through the disconnect.

        The strip is shared - similarity, export, search, the preview
        outcomes and the connect all write into it - so a blanket hide
        from one of them would sweep away another's message. The caller
        therefore names the sentence it put there, and the banner is
        emptied only while that exact sentence is still the one on show.
        Whoever wrote last owns the strip; a text comparison is what says
        so without a second piece of state to keep in step.
        """
        if self._similar_banner.text() == text:
            self._similar_banner.dismiss()

    def _structure_vectors(self) -> dict[int, dict[str, float]]:
        """Loaded on first use only: 27 MB read, 0.3 s, 82 MB held. Nobody
        who never asks for similar patches should pay that."""
        if self._vectors is None:
            if self._db_path is None or not self._db_path.is_file():
                self._vectors = {}
            else:
                QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
                try:
                    # "database is locked" goes to the caller, and the
                    # vectors stay unloaded (`_show_similar`, Aufgabe 457).
                    conn = open_db(self._db_path)
                    try:
                        self._vectors = load_structure_vectors(conn)
                    finally:
                        conn.close()
                finally:
                    QApplication.restoreOverrideCursor()
        return self._vectors

    def _pill_box(self, title, entries, registry, *, parent, checked=False) -> QGroupBox:
        """One titled section holding a wrapping grid of filter pills.

        `parent` is the panel the box goes into, given before the box is
        set visible (Aufgabe 461; decision F1 (a) of 2026-10-15 on Bericht
        460). A widget without a parent that is set visible is a window of
        its own: built as `QGroupBox(title)`, each of these boxes stood on
        the screen as an empty 640x480 window for a few milliseconds, at
        every start, language switch and run with rows, until the layout
        took it in (Bericht 460, B1 to B3).

        entries: (value, label, tooltip, upper_bound) - `value` is the
        internal key the filter works with, `label` is what the user reads,
        and `upper_bound` is the largest count this pill can ever show, or
        None if it shows no count at all.

        The bound is the pill's own GLOBAL count, and that is exactly
        right: a live count counts the rows passing the filter that carry
        this value, which is a subset of every row carrying it. So the
        global figure is the maximum, and reserving its width is both
        sufficient and the least that suffices - no uniform padding across
        pills, which would cost far more in a 300px column.

        Since Aufgabe 381 the pills count groups, and a group is counted
        only through rows carrying the value, so the global row count is
        still an upper bound - sufficient, though no longer the least.
        The callers still pass row counts; changing the reservation was
        outside that task.
        """
        box = QGroupBox(title, parent)
        # A titled box with nothing in it says nothing and takes the room
        # of something that would. Only ever empty before the first folder
        # is added - with patches in the index, every one of these has
        # entries.
        box.setVisible(bool(entries))
        outer = QVBoxLayout(box)
        outer.setContentsMargins(8, 6, 8, 6)
        outer.setSpacing(6)

        grid = PillGrid()
        self._last_grid = grid
        metrics = self.fontMetrics()
        for value, label, tooltip, upper_bound in entries:
            pill = PillButton(label, value)
            if upper_bound is not None:
                pill.reserve_for(
                    widest_rendering(f"{label} ({grouped(upper_bound)})", metrics)
                )
            # The wording without the number, kept so the count can be
            # rewritten on every filter change without re-deriving the
            # label (Oberkategorie labels are translated, tags carry a #).
            pill.base_label = label
            pill.setChecked(checked)
            if tooltip:
                pill.setToolTip(tooltip)
            pill.toggled.connect(self._apply_filter)
            grid.add_pill(pill)
            registry[value] = pill
        outer.addWidget(grid)
        return box

    def _build_filter_panel(self, rows: list[PatchRow]) -> QWidget:
        # Not the column of the panel this one replaces (a rebuild): the box
        # of the browser below can be laid out before the new column is there.
        self._filter_panel = self._filter_column = None
        panel = QWidget()
        panel.setObjectName("filterPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # The legend for the list's fingerprint strips, first thing under
        # the search box. It started at the foot of the panel on the theory
        # that a reference is not a control - but the strip it explains is
        # on every one of the 50681 rows, and a key you have to scroll a
        # 1069px panel to reach is a key nobody finds.
        legend_box = QGroupBox(texts.FILTER_LEGEND)
        legend_layout = QVBoxLayout(legend_box)
        legend_layout.setContentsMargins(8, 6, 8, 6)
        legend_layout.addWidget(FingerprintLegend())
        layout.addWidget(legend_box)

        # Categories: the column browser (Auftrag Abschnitt 198.3; Etappe
        # E2, Aufgabe 434), where the category pills stood - directly under
        # the legend, which keeps its place (decision of 2026-10-10 on
        # Bericht 432, Frage 8 (c)). The box is there for an index without
        # a single patch too: the vocabulary is the same for everyone
        # (Frage 4 (a)), where the pills hid their box while it was empty.
        #
        # Connected to the bound methods, as the pills below are. That
        # leaves how long a window lives alone - see the lambda at
        # `splitterMoved` in `_build_central`.
        self._category_box = QGroupBox(texts.FILTER_CATEGORIES)
        browser_layout = QVBoxLayout(self._category_box)
        browser_layout.setContentsMargins(8, 6, 8, 6)
        self._browser = ColumnBrowser(rows, self._vocabulary)
        self._browser.changed.connect(self._apply_filter)
        # Another column on show is no other filter: the list, the row
        # chosen in it and the detail panel stay; only the numbers of the
        # new column are needed.
        self._browser.active_changed.connect(self._update_counts)
        # Stretched, and its box below as well: the browser takes the
        # height the panel has free, and never less than the rows of its
        # left list need (Auftrag Abschnitt 198.3 N2 as decided on
        # 2026-10-11, Bericht 439, Frage 1 (c); Aufgabe 440). Up to then
        # that height stood empty at the foot of the panel.
        browser_layout.addWidget(self._browser, 1)
        # The toggle for the patches without a category, under the browser
        # and so beside its row "ohne Kategorie" (Auftrag Abschnitt 202.2
        # (7); Aufgabe 435) - up to Aufgabe 434 it stood in the box
        # "Konfidenz". The two are not the same thing and must not look
        # it: the row lists those patches ALONE, the toggle takes them in
        # AS WELL (Archiv 015-088, Auftrag Abschnitt 17.3). While the row
        # is chosen the toggle has nothing to add and is greyed, and so it
        # is while an Oberkategorie or an entry is chosen (`_apply_filter`).
        #
        # Auftrag 17.3: off by default. The 11282 uncategorised patches
        # would otherwise dominate ordinary browsing. Nothing is hidden
        # from the index - the toggle brings them back at any time, which
        # is what the manual correction in Auftrag Abschnitt 2 needs.
        #
        # Its wording since decision (18) of 2026-10-17 is long - "Ohne Wahl
        # alle Patches zeigen (auch die ohne Kategorie)" - and wraps where
        # the panel is too narrow for one line (`WrappingCheckBox`); a
        # QCheckBox would have made the panel as wide as its wording.
        self._undetermined_box = WrappingCheckBox(texts.FILTER_SHOW_UNDETERMINED)
        # Named for the style: greyed, its box is grey too (ui/theme.py;
        # decision P5 of 2026-10-13, Aufgabe 448).
        self._undetermined_box.setObjectName("undeterminedToggle")
        self._undetermined_box.setChecked(UNDETERMINED_DEFAULT)
        self._undetermined_box.stateChanged.connect(self._apply_filter)
        browser_layout.addWidget(self._undetermined_box)
        # Below it stood the line with the whole filter (Auftrag Abschnitt
        # 198.3 N7, 202.2 (5); Aufgaben 435 to 498), and its height was held
        # while it was empty. Gone with its room since Aufgabe 499 (decision
        # V2 of 2026-10-19): the tabs of the browser name every chosen
        # Oberkategorie, and the browser has the height.
        layout.addWidget(self._category_box, 1)

        # Tags: own section, separate from category and confidence filters.
        # A pill for every tag of the controlled vocabulary, whether or not
        # a patch carries it, and after those for what the rows carry
        # beyond it - a tag made by hand (decision of 2026-10-11 on Bericht
        # 439, Frage 4 (1) (b); Aufgabe 442). The column browser no longer
        # shows the Feinbegriffe below "ohne Begriff"; their character is
        # found here, so what there is to choose must not depend on the
        # index at hand. A pill at 0 is muted (`_update_counts`). Up to
        # then the pills came from the rows alone, and the box was hidden
        # while there were none.
        self._tag_pills: dict[str, PillButton] = {}
        layout.addWidget(
            self._pill_box(
                texts.FILTER_TAGS,
                [(tag, f"#{tag}", None, count)
                 for tag, count in collect_tags(rows, CONTROLLED_TAGS)],
                self._tag_pills,
                parent=panel,
            )
        )
        # Kept so a tag that only appears after startup - the hand-set
        # "eigene" on an own patch - can still get a pill without
        # rebuilding the panel and losing the user's filter state.
        self._tag_grid = self._last_grid

        # Merkmale: measured from the module content, so their own section
        # and - deliberately - above Konfidenz, because the confidence
        # filter below does not apply to them (Auftrag 18.3). Putting them
        # under it would imply otherwise.
        self._feature_pills: dict[str, PillButton] = {}
        self._features_hint = None
        if features_measured(rows):
            layout.addWidget(
                self._pill_box(
                    texts.FILTER_FEATURES,
                    [
                        (name, texts.FEATURE_LABELS.get(name, name), None, count)
                        for name, count in collect_features(rows)
                        # "braucht G1-Mods" only where a patch has it
                        # (Aufgabe 591; F-3 of 2026-10-30).
                        if count or name not in SHOWN_ONLY_WHEN_FOUND
                    ],
                    self._feature_pills,
                    parent=panel,
                )
            )
        else:
            stale = QGroupBox(texts.FILTER_FEATURES)
            stale_layout = QVBoxLayout(stale)
            stale_layout.setContentsMargins(8, 6, 8, 6)
            hint = QLabel(self._features_hint_text())
            hint.setObjectName("mutedText")
            hint.setWordWrap(True)
            stale_layout.addWidget(hint)
            self._features_hint = hint
            layout.addWidget(stale)

        # Confidence. Only the three levels are pills - they are values of
        # one property. "Duplikate ausblenden" stood below them up to
        # Aufgabe 493; since Aufgabe 494 it is a setting of the dialog
        # (decision of 2026-10-18 on Bericht 493, F1 = V2). **With the dots
        # of the detail panel's boxes** since Aufgabe 570 (B9), "●●● hoch":
        # they say what the dots mean, in the place of the legend that stood
        # below the table of the detail panel (F-4 of Aufgabe 569).
        self._confidence_pills: dict[str, PillButton] = {}
        conf_box = self._pill_box(
            texts.FILTER_CONFIDENCE,
            # No count on these, so nothing to reserve.
            [(level, f"{CONFIDENCE_DOTS[level]} {texts.CONFIDENCE_LABELS[level]}", None, None)
             for level in CONFIDENCE_ORDER],
            self._confidence_pills,
            parent=panel,
            checked=True,
        )
        # The box is as high as the one beside it, and that one grows when
        # it is opened: what is in here stays at the top.
        conf_box.layout().addStretch(1)

        # Collections
        # Collapsed by default: all three collections start ticked, so
        # there is nothing to look at until someone changes it - and the
        # header says how many are chosen (see _update_source_summary).
        #
        # A box of its own, titled "Quelle", beside the box of the levels;
        # the tick boxes open inside it (decision of 2026-10-12, E2;
        # Aufgabe 443). In Aufgabe 440 the header stood in the other box
        # beside "Duplikate ausblenden", and opened, the collections read
        # as if they belonged to that tick box. Not always open either: a
        # user may bind up to MAX_ROOTS folders (index/roots.py). The
        # height the tick boxes take the browser above gives: the panel
        # does not scroll for it.
        self._source_section = CollapsibleSection("")
        self._collection_boxes: dict[str, QCheckBox] = {}
        for collection in collect_collections(rows):
            box = QCheckBox(texts.collection_label(collection))
            box.setChecked(True)
            box.stateChanged.connect(self._apply_filter)
            self._source_section.add_widget(box)
            self._collection_boxes[collection] = box
        # With its parent from the start, like the boxes of `_pill_box`:
        # `_update_source_summary` below sets it visible before `PairRow`
        # takes it in, and without a parent it stood on the screen as a
        # window of its own for that moment (Aufgabe 461; Bericht 460, B1).
        self._source_box = QGroupBox(texts.FILTER_SOURCE, panel)
        source_layout = QVBoxLayout(self._source_box)
        source_layout.setContentsMargins(8, 6, 8, 6)
        source_layout.addWidget(self._source_section)
        source_layout.addStretch(1)
        self._update_source_summary()
        # Side by side, each half of the panel - and one below the other
        # where the panel is too narrow for both (`PairRow`).
        self._confidence_grid = self._last_grid
        self._confidence_box = conf_box
        layout.addWidget(PairRow(conf_box, self._source_box, layout.spacing(),
                                 left_needs=self._confidence_box_width))

        # No stretch at the foot: what the panel has free goes to the box
        # of the browser (above).
        #
        # An explicit minimum width, because the pill grids ask for the
        # width they have: left to the layout, the panel could never get
        # narrower again. 300 px up to Aufgabe 500 - less than the browser
        # needs for both its columns side by side, and the right one lay
        # over the left list (Sichtprüfung of 499); since then what the box
        # of the browser needs, and 300 px at least (`_fit_panel_floor`).
        self._filter_panel = panel
        # Again whenever the box is laid out anew - the browser measured
        # anew (`ColumnBrowser._measure`: a number of more digits, an
        # Oberkategorie outside the vocabulary), the stylesheet polished it.
        self._category_box.installEventFilter(_OnLayoutRequest(self._fit_panel_floor,
                                                               self._category_box))

        # The pill grids ask for their full height, which pushed the window's
        # minimum height to 894px - measured, and more than a 1366x768 laptop
        # screen has. The scrollable lists this replaced had no such demand.
        # A scroll area keeps "all pills visible when there is room" without
        # dictating how tall the window must be.
        scroller = QScrollArea()
        scroller.setWidget(panel)
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QScrollArea.Shape.NoFrame)
        scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # "Reset" sits below the scroll area, not inside it. Inside, it was
        # the last widget in a column taller than any window, so it was
        # simply scrolled out of sight - the way to undo a filter was itself
        # only reachable by scrolling past every filter.
        reset = QPushButton(texts.FILTER_RESET)
        reset.setObjectName("resetFilters")
        reset.clicked.connect(self._reset_filters)
        # Its own row, so it keeps the panel's side margins while the scroll
        # area above it stays flush with the panel edge.
        reset_row = QWidget()
        reset_bar = QHBoxLayout(reset_row)
        reset_bar.setContentsMargins(10, 0, 10, 10)
        reset_bar.addWidget(reset)

        column = QWidget()
        column.setObjectName("filterPanel")
        outer = QVBoxLayout(column)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)
        outer.addWidget(scroller, 1)
        outer.addWidget(reset_row)
        self._filter_column = column
        self._filter_scroller = scroller
        self._fit_panel_floor()
        return column

    def _fit_panel_floor(self) -> None:
        """The least width of the panel and of its column in the splitter:
        what the box of the browser needs, at every layout of it
        (`_OnLayoutRequest`), and 300 and 320 px at least - the floors up to
        Aufgabe 500. The column holds the panel and room for the scroll bar
        beside it, so a panel that scrolls is not made narrower by it
        either. The splitter's widths follow (`_apply_widths`,
        `_panel_floor`)."""
        panel = getattr(self, "_filter_panel", None)
        column = getattr(self, "_filter_column", None)
        if panel is None or column is None:
            return
        margins = panel.layout().contentsMargins()
        need = (self._category_box.minimumSizeHint().width()
                + margins.left() + margins.right())
        least = max(PANEL_LEAST, need)
        bar = self._filter_scroller.verticalScrollBar().sizeHint().width()
        floor = max(view_widths.FLOOR.panel, least + bar)
        if (panel.minimumWidth(), column.minimumWidth()) == (least, floor):
            return
        panel.setMinimumWidth(least)
        column.setMinimumWidth(floor)
        # Not while the panel is being built: `_build_central` applies the
        # widths once the splitter holds all three columns.
        if column.parentWidget() is self._splitter:
            self._apply_widths()

    def _panel_floor(self) -> int:
        """The least the panel's column may be in the splitter: its minimum
        (`_fit_panel_floor`), at least `FLOOR.panel`."""
        column = getattr(self, "_filter_column", None)
        return max(view_widths.FLOOR.panel, column.minimumWidth() if column is not None else 0)

    # --- behaviour ----------------------------------------------------

    def _current_filter(self) -> Filter:
        # No pill selected means "no restriction", not "show nothing" - the
        # latter would make the panel look broken on first use. The same
        # for the browser: no Oberkategorie chosen, no entry chosen.
        categories = frozenset(self._browser.chosen) or None
        terms = self._browser.terms or None

        checked_tags = {v for v, p in self._tag_pills.items() if p.isChecked()}
        tags = frozenset(checked_tags) if checked_tags else None

        checked_features = {v for v, p in self._feature_pills.items() if p.isChecked()}
        features = frozenset(checked_features) if checked_features else None

        # Confidence starts fully selected, so here an empty set genuinely
        # means "nothing passes" - the user deselected every level.
        confidences = frozenset(
            level for level, pill in self._confidence_pills.items() if pill.isChecked()
        )
        collections = frozenset(
            name for name, box in self._collection_boxes.items() if box.isChecked()
        )

        query = split_query(self._search.text())
        return Filter(
            search=query.free,
            authors=query.authors,
            modules=query.modules,
            tag_terms=query.tags,
            categories=categories,
            confidences=confidences,
            collections=collections,
            tags=tags,
            features=features,
            terms=terms,
            only_undetermined=self._browser.only_undetermined,
            show_undetermined=self._undetermined_box.isChecked(),
            hide_duplicates=self._hide_duplicates,
            hide_210=self._hide_210,
        )

    def _apply_filter(self, *_args, keep: bool = False) -> None:
        """The list anew, after a change of the filter - or, `keep`, after an
        edit: **then a row it listed stays, under "ohne Kategorie"**
        (decision F-5 of 2026-10-28, Aufgabe 567). A patch just given a
        category no longer passes that filter; until Aufgabe 566 it left the
        list at once, the rows below moved up and none was chosen any more
        (Bericht 564, B2). Now it stays where it was, with its new chip,
        until the filter changes - `_kept` is emptied at every call without
        `keep`.

        **What Enter in the frame at the cell changed stays under every
        filter** (Aufgabe 601, E3), and since Aufgabe 602 (E3) what a change
        on the right changed: `_hold_row` puts it into `_kept`, and every listing with `keep` lists it until the
        filter changes. Under "ohne Kategorie" every row listed stays, as
        before."""
        # A hint or a success goes with every filter change, a failure and
        # progress stay (Aufgabe 536, B3); a ranking ends here, and its line
        # with it.
        self._similar_banner.filter_changed()
        self._ranking_line.dismiss()
        filt = self._current_filter()
        if not keep:
            self._kept = set()
        elif filt.only_undetermined:
            self._kept |= {row.file_id for row in self._model.visible_rows}
        self._model.set_filter(filt, self._kept)
        self._shown_filter = filt
        self._table.set_empty_hint(self._empty_hint(filt))
        self._update_source_summary()
        # Greyed while it has no say (decision N13 of 2026-10-13, Aufgabe
        # 447): while the row "ohne Kategorie" is chosen (202.2 (7)) - the
        # row lists those patches alone -, and while an Oberkategorie is
        # chosen - a patch without a category carries none, so none is
        # listed whatever the toggle says (`Filter.matches`). An entry of
        # the browser is only ever chosen below a chosen Oberkategorie
        # (`ColumnBrowser.terms`). Its tick stays as it is and counts again
        # when the choice goes.
        self._undetermined_box.setEnabled(
            not (filt.only_undetermined or filt.categories is not None))

        # A modul: search against an index that predates the column would
        # quietly return nothing at all, which reads as "no such module"
        # rather than "this index cannot answer that". Say which it is.
        if filt.modules and not modules_indexed(self._model.all_rows):
            self._show_notice(texts.SEARCH_NO_MODULE_INDEX, HINT, closable=False)
        self._detail.show_row(None)
        self._update_counts()
        # After the numbers: a pill of the user's own that stands at (0)
        # and that no row carries any more goes.
        self._drop_spent_tag_pills()
        self._update_status()

    def _empty_hint(self, filt: Filter) -> tuple[str, str] | None:
        """What the list says when it shows no row although the index has
        patches - "0 von N" (Aufgabe 525, C5; Bericht 516, B-4 and C6, where
        a newcomer saw that and nothing else). None while it shows rows, and
        while the index has none: then the invitation stands instead
        (`_show_empty_state_if_needed`).

        Two sentences, because they ask for different things. When the
        toggle "Alle Patches anzeigen" is off and ticking it would list
        rows, the sentence names the toggle - the case of 516, where every
        patch was without a category. Otherwise the choice itself excludes
        everything, and the sentence says to choose less. Asking the rows
        costs one pass over them, and only when the list is empty.
        """
        rows = self._model.all_rows
        if not rows or self._model.rowCount():
            return None
        if not filt.show_undetermined:
            # Spelled out rather than `dataclasses.replace`: the guard test
            # reads a one-argument `replace()` as `Path.replace`
            # (tests/test_protection.py), as in `ui/data.py`.
            wider = Filter(**{**filt.__dict__, "show_undetermined": True})
            if any(wider.matches(row) for row in rows):
                return (texts.EMPTY_FILTER_UNDETERMINED_TITLE,
                        texts.EMPTY_FILTER_UNDETERMINED_TEXT.format(
                            toggle=texts.FILTER_SHOW_UNDETERMINED))
        return (texts.EMPTY_FILTER_NONE_TITLE,
                texts.EMPTY_FILTER_NONE_TEXT.format(reset=texts.FILTER_RESET))

    def _reset_filters(self) -> None:
        """"Filter zurücksetzen". Not "Duplikate ausblenden": a setting
        since Aufgabe 494 (V-1), kept as it is."""
        blockers = [self._search, self._undetermined_box]
        blockers += list(self._tag_pills.values())
        blockers += list(self._feature_pills.values())
        blockers += list(self._confidence_pills.values()) + list(self._collection_boxes.values())
        for widget in blockers:
            widget.blockSignals(True)

        self._search.clear()
        # Nothing chosen and no column on show; it says nothing either.
        self._browser.reset()
        for pill in self._tag_pills.values():
            pill.setChecked(False)
        for pill in self._feature_pills.values():
            pill.setChecked(False)
        for pill in self._confidence_pills.values():
            pill.setChecked(True)
        for box in self._collection_boxes.values():
            box.setChecked(True)
        self._undetermined_box.setChecked(UNDETERMINED_DEFAULT)

        for widget in blockers:
            widget.blockSignals(False)
        self._apply_filter()

    def _on_selection_changed(self, *_args) -> None:
        indexes = self._table.selectionModel().selectedRows()
        self._detail.show_row(self._model.row_at(indexes[0]) if indexes else None)

    def _confidence_box_width(self) -> int:
        """What the box of the levels needs beside the box "Quelle": its
        pills in one row (and up to Aufgabe 493 "Duplikate ausblenden" at
        full length). The grid of the pills cannot be asked - it wraps, and
        names the width it has (`PairRow`)."""
        grid = self._confidence_grid
        pills = sum(pill.sizeHint().width() for pill in self._confidence_pills.values())
        one_row = grid.heightForWidth(100_000)
        while grid.heightForWidth(pills) > one_row:
            pills += 1
        box = self._confidence_box
        inner, outer = box.layout().contentsMargins(), box.contentsMargins()
        return pills + inner.left() + inner.right() + outer.left() + outer.right()

    def _update_source_summary(self) -> None:
        """Keep the collapsed "Quelle" header honest about its own state.

        Called on every filter change rather than once: a header still
        reading "2 von 3" after the third box came back would be worse
        than no header note at all.

        The header names what the entries below it are - the read
        folders, "Leseordner (3)" - and how many of them are chosen,
        "Leseordner (2 von 3)" (decision of 2026-10-12, E5; Aufgabe 444).
        Not the word "Quelle" again: that is the title of the box it
        stands in (Aufgabe 443, E2). Without a single collection there is
        nothing to choose from and the box is not shown, like a box of
        pills with no pill (`_pill_box`).
        """
        total = len(self._collection_boxes)
        shown = sum(1 for box in self._collection_boxes.values() if box.isChecked())
        self._source_section.set_title(
            texts.FILTER_SOURCE_ALL.format(total=total) if shown == total
            else texts.FILTER_SOURCE_SOME.format(shown=shown, total=total)
        )
        self._source_box.setVisible(total > 0)

    def _update_counts(self) -> None:
        """Rewrite every pill's number from what the list currently shows.

        **An experiment, deliberately against Auftrag 17.1**, which fixed
        these as global totals precisely because recomputing them was
        expected to be felt at 50681 rows. Requested by the Auftraggeber on
        2026-08-09 to find out whether it actually is.

        The order of the pills stays the one global frequency gave them at
        startup. Re-sorting by the live number as well would move pills out
        from under the cursor between one click and the next, which is a
        worse problem than a stale ordering.

        **Groups, not rows** (Auftrag 202.2 (4), Aufgabe 381): a group of
        byte-identical files counts when any member passes the filter
        and the pill. Counted over the shown rows, as before, the number
        followed the copy that happened to represent a group and jumped on
        click (Bericht 328).

        **Files while "Duplikate ausblenden" is off** (decision of
        2026-10-18 on Bericht 493; Aufgabe 494, V-4): the list then shows
        every copy as a row, and every number here says how many rows the
        click lists. Up to Aufgabe 493 they counted groups in both states
        (Auftrag 204.2 E2, for "off" superseded).
        """
        key = self._count_key()
        counts = group_counts(self._model.matched_rows, self._model.confidences, key)
        for registry, values in (
            (self._tag_pills, counts.tags),
            (self._feature_pills, counts.features),
        ):
            for value, pill in registry.items():
                pill.setText(f"{pill.base_label} ({grouped(values.get(value, 0))})")
                # A pill at 0 is set back like a row of the browser at 0
                # (217.3 (4)): the tag pills are the whole vocabulary
                # since Aufgabe 442, so one of them may have nothing
                # behind it. The Merkmale likewise since Aufgabe 443
                # (decision of 2026-10-12, E4) - "reiner Effekt-Patch (0)"
                # stood in full white right below the muted tags. And at
                # 0 it cannot be chosen, unless it is chosen already
                # (decision P4 of 2026-10-13, Aufgabe 448;
                # `PillButton.set_muted`).
                pill.set_muted(values.get(value, 0) == 0)
        # The browser: on the left what the category pills said, on the
        # right the entries of the active Oberkategorie - how many groups
        # carry each under everything else that is set, without the
        # entries chosen beside it (`term_counts`; decision of 2026-10-10
        # on Bericht 432, Frage 6 (a)). Counted only for the column on
        # show, and not at all while none is.
        active = self._browser.active
        filt = self._current_filter()
        entries = None
        if active is not None:
            entries = term_counts(
                self._model.all_rows, filt, self._browser.vocabulary,
                matched=self._model.matched_rows, key=key,
            ).get(active)
        # The row "ohne Kategorie": how many groups the click on it lists
        # (`undetermined_groups`). And while it is chosen, the numbers at
        # the Oberkategorien: what is listed carries none of them, so
        # counted over it each would say 0 - but a click on one takes the
        # row's place and lists its patches. They say what that click
        # lists, as they do in every other state.
        left = counts.categories
        if filt.only_undetermined:
            without_row = Filter(**{**filt.__dict__, "only_undetermined": False})
            left = group_counts(
                (row for row in self._model.all_rows if without_row.matches(row)),
                self._model.confidences, key,
            ).categories
        self._browser.set_counts(
            left, entries,
            undetermined_groups(self._model.all_rows, filt, self._model.matched_rows, key),
        )

    def _count_key(self):
        """What a number of the panel counts: groups of byte-identical
        files while "Duplikate ausblenden" is on, files while it is off
        (Aufgabe 494, V-4)."""
        return group_key if self._hide_duplicates else file_key

    def _update_status(self) -> None:
        # The header box: a tick while anything is selected (B6, Aufgabe
        # 570). Set at every tick too (`_on_ticks_changed`).
        self._table.horizontalHeader().set_state(self._model.selection_state())
        readable, groups = self._model.total_count, self._model.total_group_count
        # What the total is made of, the same sentence whether "Duplikate
        # ausblenden" is on or off (Wortlaut des Auftraggebers vom
        # 2026-10-19, Aufgabe 498, B3 (1)): the readable rows, unfiltered -
        # the same whatever the filter does. Set here because every
        # language switch and every new set of rows ends in this method,
        # on a label the switch may just have rebuilt.
        tooltip = total_tooltip(readable, groups)
        # A37 (Aufgabe 727): what the toggle "ohne Kategorie" hides. The
        # line below the count counts like the count (files while
        # "Duplikate ausblenden" is off), the line in the tooltip patches,
        # like the tooltip's own "ohne Duplikate N Patches" (F-4 (a)).
        hidden = self._hidden_without_category(self._count_key())
        self._hits_hidden.setText(texts.HEADER_HITS_HIDDEN.format(count=grouped(hidden)))
        self._hits_hidden.setVisible(hidden > 0)
        # Aufgabe 759, F-4 (a): what "2.10-Patches ausblenden" hides, counted
        # like the line above.
        hidden_210 = self._hidden_210(self._count_key())
        self._hits_hidden_210.setText(texts.HEADER_HITS_HIDDEN_210.format(count=grouped(hidden_210)))
        self._hits_hidden_210.setVisible(hidden_210 > 0)
        hidden_patches = hidden if self._hide_duplicates else self._hidden_without_category(group_key)
        if hidden_patches:
            tooltip += "\n" + (
                texts.HEADER_HITS_TOTAL_TOOLTIP_HIDDEN_ONE if hidden_patches == 1
                else texts.HEADER_HITS_TOTAL_TOOLTIP_HIDDEN
            ).format(count=grouped(hidden_patches), toggle=texts.FILTER_SHOW_UNDETERMINED)
        self._hits_total.setToolTip(tooltip)
        if not self._hide_duplicates:
            # Files while "Duplikate ausblenden" is off (decision of
            # 2026-10-18 on Bericht 493, F6 (b); Aufgabe 494, V-3): the
            # rows listed of all readable files, "3 von 85’701 Dateien" -
            # what the list, the frame and "Auswahl exportieren" count then
            # too.
            self._hits.setText(texts.HEADER_HITS.format(shown=grouped(self._model.visible_count)))
            self._hits_total.setText(
                texts.HEADER_HITS_TOTAL_FILES_ONE if readable == 1
                else texts.HEADER_HITS_TOTAL_FILES.format(total=grouped(readable))
            )
            return
        # Groups, like the pills (Auftrag 202.2 (4)): a group of
        # byte-identical files is one patch, listed once.
        self._hits.setText(
            texts.HEADER_HITS.format(shown=grouped(self._model.visible_group_count))
        )
        self._hits_total.setText(
            texts.HEADER_HITS_TOTAL_ONE if groups == 1
            else texts.HEADER_HITS_TOTAL.format(total=grouped(groups))
        )
