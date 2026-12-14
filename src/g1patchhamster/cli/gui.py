"""PatchHamster's window: browse, search and categorise the patches of the
read folders, and listen to them on a G1.
"""

# The docstring above is what `g1patchhamster-gui --help` shows (argparse,
# `description=__doc__` in `main`). Until Aufgabe 608 it was the note of
# Arbeitspaket 5 - "no hardware ... nothing in this window talks to either"
# the G1 or NME, and "Requires an index built by g1patchhamster-index" -,
# which the window outgrew long ago and a command that is no longer
# installed (Bericht 608, B-1; decision F-3 (a) of 2026-11-01).

from __future__ import annotations

# **The switch of the frozen program comes first** (Aufgabe 653, K2argF):
# frozen and started with `weiche.TOOL_MARK`, this program is the
# pre-listen server or `unstick`, not the window - decided before any of
# the imports below loads Qt, the index or livedata. Not frozen, or
# without the mark, it returns at once and the window starts as before.
from g1patchhamster import weiche

weiche.run_tool_if_asked()

import argparse
import sqlite3
import sys
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.index.db import IndexTooNew, open_db
from g1patchhamster.index.location import default_db_path
from g1patchhamster.ui import qt_language, texts
from g1patchhamster.ui.data import index_vocabulary, load_rows

#: What a start beside a run from outside leaves on stderr (Aufgabe 458).
#: Until then the start ended there with a traceback and nothing on the
#: screen (Bericht 457, D.3: 5.3 s, exit code 1); the Auftraggeber chose a
#: dialog and an end on 2026-10-14 (Frage F1 (a)). The dialog says it in the
#: user's language; this line is for whoever reads stderr, one fixed English
#: line as for the preview (`ui/preview.UNREACHABLE_LOG_LINE`).
LOCKED_LOG_LINE = "g1patchhamster: the index is locked by another program, not started: {path}"

#: What a start on an index of a newer program version leaves on stderr
#: (Aufgabe 575, E23; Befund B-d of Bericht 574): until then that start
#: ended in a traceback. The dialog says it in the user's language.
TOO_NEW_LOG_LINE = ("g1patchhamster: the index has version {found}, this program reads up "
                    "to {own}; not started: {path}")


#: What `port_for_connect` leaves on stderr when it rewrites the remembered
#: port (Aufgabe 521, B2): one fixed English line like `LOCKED_LOG_LINE`.
RENUMBERED_LOG_LINE = ("g1patchhamster: the MIDI port {old!r} is now {new!r} "
                       "(other connection numbers); remembered the new name")

#: The menu entry install.sh writes, `patchhamster.desktop`, without its
#: ending (Aufgabe 524). The window carries it so that a dock finds that
#: entry and its icon: under Wayland as the app_id, under X11 as
#: `_GTK_APPLICATION_ID`. Without it Qt used the executable's name -
#: "python3", measured with xprop - and GNOME's dock showed a gear.
DESKTOP_FILE_NAME = "patchhamster"


def port_for_connect(settings, backend=None) -> str:
    """The port name a connect hands the pre-listen server - **and the one
    place that writes a renumbered name back** (Aufgabe 521, B2).

    Called by `SysExClient` right before it starts a server, on the
    preview worker thread, so on every way a connect begins: a press on
    grey, a click on red, the window's own connect after a given-up
    request. The rule is `port_choice.check_remembered_port`, the same one
    the start of the window and the server use (B1). When it finds the
    remembered interface under other connection numbers (`renumbered`),
    the new full name goes into `midi/port` before the server is started
    with it, and stderr says old and new.

    **Why here and nowhere else**: the server may not write the settings
    (it is a reading entry point, `livedata`), the start of the window
    connects nothing (the Auftraggeber's rule of 2026-08-31), and the click
    on red is one of three ways to a connect, not all of them. The port
    dialog stays the writer of a *choice*; this writes only what the check
    marks as the same device renumbered - never an abbreviation the user
    typed, never another port (Abschnitt 126.6).

    Anything else comes back unchanged, and the server answers it as it
    always did: a missing or ambiguous name with its refusal, a sequencer
    that will not list (`MidiUnavailable`) with its own sentence.
    """
    from g1patchhamster.midi.ports import (
        MidiUnavailable,
        RtMidiBackend,
        output_ports,
    )
    from g1patchhamster.ui import port_choice

    remembered = settings.midi_port()
    if not remembered:
        return remembered
    try:
        ports = output_ports(RtMidiBackend() if backend is None else backend)
    except MidiUnavailable:
        return remembered
    check = port_choice.check_remembered_port(remembered, ports)
    if check.case != port_choice.PORT_READY or not check.renumbered:
        return remembered
    settings.set_midi_port(check.port.name)
    print(RENUMBERED_LOG_LINE.format(old=remembered, new=check.port.name),
          file=sys.stderr, flush=True)
    return check.port.name


def _is_locked(error: sqlite3.OperationalError) -> bool:
    """SQLite's own words for a lock another connection holds (SQLITE_BUSY,
    after the 5 s `sqlite3.connect` waits by default). Anything else - a
    broken file, a full disk - is not caught here and ends the start as it
    always did."""
    return str(error) == "database is locked"


def _close_connections_of(error: BaseException) -> None:
    """Close every connection the frames of `error` still hold.

    `open_db` returns no connection when it fails, so the one it opened is
    out of reach except through the traceback, and it stays open as long
    as the traceback lives - measured in Aufgabe 458 behind a held
    `BEGIN IMMEDIATE`: still in a transaction after the error
    (`doku/messung-aufgabe458/c-probe-sperre-rohausgabe.txt`). Closed here
    before the dialog, so nothing of this process touches the index while
    the user reads it.
    """
    tb = error.__traceback__
    while tb is not None:
        for value in list(tb.tb_frame.f_locals.values()):
            if isinstance(value, sqlite3.Connection):
                value.close()
        tb = tb.tb_next


def _apply_dark_palette(app) -> None:
    """Application-level half of the theme.

    MainWindow carries the style sheet; this covers what a style sheet
    cannot reach - the error dialog below (which exists before any window
    does), text cursors, placeholder text - and pins the widget style to
    Fusion so the theme looks the same whatever desktop it starts on.
    """
    from PySide6.QtGui import QColor, QPalette

    from g1patchhamster.ui import theme

    app.setStyle("Fusion")
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: theme.BASE,
        QPalette.ColorRole.WindowText: theme.TEXT,
        QPalette.ColorRole.Base: theme.SUNKEN,
        QPalette.ColorRole.AlternateBase: theme.ROW_ALT,
        QPalette.ColorRole.Text: theme.TEXT,
        QPalette.ColorRole.PlaceholderText: theme.TEXT_DIM,
        QPalette.ColorRole.Button: theme.CONTROL,
        QPalette.ColorRole.ButtonText: theme.TEXT,
        QPalette.ColorRole.ToolTipBase: theme.RAISED,
        QPalette.ColorRole.ToolTipText: theme.TEXT,
        QPalette.ColorRole.Highlight: theme.SELECTED,
        QPalette.ColorRole.HighlightedText: theme.SELECTED_TEXT,
        QPalette.ColorRole.Link: theme.ACCENT,
    }
    for role, colour in roles.items():
        p.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                 QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(theme.TEXT_DIM))
    app.setPalette(p)


def main(argv: list[str] | None = None) -> int:
    # First thing in every entry point: this process IS the
    # application, so it may open the user's real index and settings.
    # Anything that does not say this is refused - see livedata.py.
    livedata.unlock(__name__)
    # Und getrennt davon die Erlaubnis zu **schreiben** (Aufgabe 64).
    # Dieses Programm ist das einzige, das die Einstellungen des Benutzers
    # ändern darf - die sechs übrigen Einstiegspunkte lesen nur, und ein
    # Prüfaufbau, der sich als Anwendung ausgibt, kommt hier nicht vorbei,
    # ohne es ausdrücklich zu sagen.
    #
    # **Sie stand hier ab Aufgabe 321 vor `install_protection`, und seit
    # Aufgabe 322 entscheidet die Reihenfolge nichts mehr.** Bis `27a5c8b`
    # übernahm `install_protection` den Archivort aus einer eingebauten
    # Konstante und fragte dafür `livedata.writes_allowed()`; stand diese
    # Zeile danach, lautete die Antwort beim ersten echten Start am
    # 2026-09-23 Nein, `archivort.ini` blieb aus, und der Benutzer bekam
    # eine fünfzeilige Fehlermeldung, an der er nichts reparieren konnte.
    # Die Konstante ist in Aufgabe 322 gefallen, `install_protection`
    # schreibt nichts mehr, und diese Erlaubnis gilt jetzt nur noch für
    # die Qt-Einstellungen, die das Fenster später selbst schreibt. Die
    # Reihenfolge bewacht weiter `test_archivort.py`, Suchtext
    # `test_t9_die_erlaubnis_steht_vor_der_installation` - sie hält jetzt
    # die Gestalt dieser Funktion fest, nicht mehr das Gelingen einer
    # Übernahme.
    livedata.allow_writes(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320). Es liest dabei nur:
    # seit Aufgabe 322 schreibt auch dieses Programm den Archivort nicht.
    archivort.install_protection()
    # **Hier und nicht erst im Dialog** (Aufgabe 52). Die Kennung soll
    # sagen, welcher Stand *läuft*; wer nach dem Start Dateien ändert,
    # ändert daran nichts mehr. Also wird sie erhoben, solange das noch
    # stimmt - der Dialog liest sie später nur ab.
    from g1patchhamster import buildinfo
    buildinfo.current()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-path", type=Path, default=None)
    args = parser.parse_args(argv)
    # Resolved here rather than as an argparse default: the default
    # depends on whether an index already exists in the old place,
    # and argparse would settle that at import time.
    if args.db_path is None:
        args.db_path = default_db_path()
    # **A restore waits for this point** (Aufgabe 574, decision C2 (b) of
    # 2026-10-29): the window checked a backup and unpacked it into the
    # data folder, and the exchange happens here - before anything opens
    # the index or reads the settings, so no connection, no thread and no
    # write guard holds the old state (Bericht 573, A5). The floor stands
    # already (above) and guards the exchange; afterwards it is installed
    # again, because the archive location may be another now.
    from g1patchhamster.index import backup

    restored = backup.restore_at_start(args.db_path)
    if restored is not None:
        archivort.install_protection()

    # Imported here, not at module import time, so --help works without a
    # display and the CLI entry point stays cheap to introspect.
    from PySide6.QtWidgets import QApplication, QMessageBox

    from g1patchhamster.ui import tooltip_switch
    from g1patchhamster.ui.main_window import MainWindow

    app = QApplication(sys.argv[:1])
    # QSettings needs these to find its own file; without them it invents a
    # location from the executable name, which differs between a venv run
    # and a packaged one.
    from g1patchhamster import protection
    from g1patchhamster.index.roots import protected_paths
    from g1patchhamster.ui.settings import APPLICATION, ORGANISATION, Settings

    app.setOrganizationName(ORGANISATION)
    app.setApplicationName(APPLICATION)
    # Before the first window, which takes it over when it is created. It
    # does not move the settings: QSettings goes by the two names above.
    app.setDesktopFileName(DESKTOP_FILE_NAME)
    _apply_dark_palette(app)
    # Before the first message: the missing-index dialog below is the one
    # window some people will ever see, and it should not be half German
    # and half English - nor in the wrong language entirely, which is why
    # the setting is read here rather than after the window is built.
    settings = Settings()
    texts.set_language(settings.language())
    # Before any window exists, and before anything could write: the floor
    # was installed at the top of main (`archivort.install_protection`),
    # and this is where the guard learns about the rest of the user's
    # list. Installed here rather than inside Settings, which the test
    # suite builds with throwaway stores - a constructor with a global
    # side effect would let one test decide what the next one may write
    # to.
    #
    # **This adds to the floor, it does not replace it** - see
    # `set_protected_roots`. The archive stays protected whatever the list
    # says, which is the promise Auftrag 164.11 makes.
    protection.set_protected_roots(protected_paths(settings.roots()))
    qt_language.install(app, texts.language())
    # Before the first window, like the language (Aufgabe 757): the
    # missing-index dialog below follows "Tooltips anzeigen" too.
    tooltip_switch.install(app, settings.show_tooltips())

    # A missing index used to end here: a line on stderr, a modal dialog
    # and exit code 1. That is the wrong answer for the first start of
    # somebody who has just installed this - they own no archive and have
    # done nothing wrong (Auftrag 24, Schritt 7). `open_db` creates an
    # empty index instead, and the window opens on its invitation.
    #
    # **A run from outside may hold the index** (Aufgabe 458): a
    # `g1patchhamster-index` writing it, or another PatchHamster in its
    # start run. Then `open_db` or `load_rows` fails after sqlite3's 5 s
    # with "database is locked" - at `executescript` behind an exclusive
    # lock, at the first migration behind a reserved one (Bericht 457,
    # D.3). The start says so in a dialog and ends, without a window: no
    # waiting, no second try (decision F1 (a) of 2026-10-14). Exit code 1,
    # as the missing index above had it.
    #
    # **An index of a newer program version** (Aufgabe 575, E23): `open_db`
    # refuses it before it writes anything (Aufgabe 574). The start says so
    # and ends without a window, exit code 1 as for the lock - and offers
    # the one way out this program has: scheduling a backup that fits it,
    # exchanged at the next start before the index is opened (decision
    # F2 (a) of 2026-10-29).
    conn = None
    locked = False
    too_new = None
    try:
        conn = open_db(args.db_path)
        # The list decides which collection derives an author and from
        # which level; without it every row would fall back to the
        # archive's arrangement, which is a guess about someone else's
        # folders.
        rows = load_rows(conn, settings.roots())
        # The user's own categories, on the same connection (Etappe I,
        # Aufgabe 489): the twelfth row of the browser and every check
        # before a category by hand take the vocabulary of this index.
        vocabulary = index_vocabulary(conn)
    except sqlite3.OperationalError as error:
        if not _is_locked(error):
            raise
        _close_connections_of(error)
        locked = True
    except IndexTooNew as error:
        too_new = error
    finally:
        if conn is not None:
            conn.close()
    if locked:
        print(LOCKED_LOG_LINE.format(path=args.db_path), file=sys.stderr, flush=True)
        # A warning, not a critical: nothing is broken, the index is busy.
        box = QMessageBox(QMessageBox.Icon.Warning, texts.WINDOW_TITLE,
                          texts.START_INDEX_LOCKED, QMessageBox.StandardButton.Ok)
        box.exec()
        return 1
    if too_new is not None:
        from g1patchhamster.index.db import INDEX_VERSION
        from g1patchhamster.ui import backup_flow

        print(TOO_NEW_LOG_LINE.format(found=too_new.found, own=INDEX_VERSION,
                                      path=args.db_path), file=sys.stderr, flush=True)
        places = backup.default_places(args.db_path)
        places.settings = settings.store
        backup_flow.too_new(too_new, places, settings, ask=lambda dialog: dialog.exec())
        return 1

    # The client is created unconditionally - it starts nothing until
    # the connect button is pressed (Auftrag 129.9, since Aufgabe 219:
    # the orders themselves start no server any more), so a window opened
    # without a G1 costs nothing and a preview click without a connection
    # gives a sentence instead of a missing menu entry. Since Aufgabe 210
    # the target is the pre-listen server spoken to over the project's
    # own MIDI path (Auftrag Abschnitt 129).
    #
    # **NME is a choice again since Aufgabe 509** (W14, decision of
    # 2026-10-20; up to 508 this said "`NmeClient` stays in the tree,
    # constructed nowhere - whether it returns as a choice is undecided").
    # "Animatek NME" is an entry of the port dialog, and with it chosen a
    # 3.0 patch goes through NME's bridge. Both clients are built here;
    # which one previews is the window's, by the remembered way. The two
    # exclude each other (B7): the window ends the MIDI server before it
    # takes NME, and the socket client starts nothing - one connection per
    # call, none held.
    #
    # The ports are read fresh at every use, through their own Settings
    # instances because the read happens on the preview worker thread
    # and QSettings is reentrant, not thread-safe: one instance per
    # thread is the safe form. The MIDI port goes through
    # `port_for_connect` since Aufgabe 521: a renumbered interface is
    # written back there, before the server is started with its name.
    from g1patchhamster.hardware.nme import NmeClient
    from g1patchhamster.hardware.sysex_client import SysExClient

    preview_target = SysExClient(lambda: port_for_connect(Settings()))
    nme_target = NmeClient(port_provider=lambda: Settings().nme_port())

    window = MainWindow(rows, db_path=args.db_path, preview_target=preview_target,
                        settings=settings, vocabulary=vocabulary,
                        nme_target=nme_target)
    # **Maximised, not 1180x720** (Auftrag 43). The window opened at the
    # size the column budget was tuned for, and that size is where the
    # budget runs out: measured over all 86753 indexed rows, 14.79% of
    # them show a "+N" overflow marker instead of their categories,
    # because the stretched categories column gets 94px there. Maximised
    # on a 1920x1080 screen it gets 834px and the figure is 0.00%.
    #
    # `showMaximized` rather than resizing to the screen: it asks for a
    # window *state*, which is the only form that works under both X11
    # and Wayland. Wayland does not let an application place its own
    # window - a compositor may refuse a position outright - but it
    # honours the maximised state, and the compositor then fits the
    # window to the free area itself, so the panel is never covered.
    # Nothing here needs to know the screen size or where the panel is.
    #
    # The `resize(1180, 720)` in MainWindow stays as the restore size:
    # un-maximising gives back exactly the layout the budget was written
    # for, and the minimum size (885x260) is untouched, so the window
    # still fits the smaller laptop screen.
    window.showMaximized()
    # What the exchange above did with a scheduled backup (E17 to E22),
    # once the window is on the screen and its loop runs (Aufgabe 575).
    if restored is not None:
        from PySide6.QtCore import QTimer

        QTimer.singleShot(0, lambda: window.show_start_restore(restored))
    # The second half of the ordered end (Aufgabe 163). `MainWindow.closeEvent`
    # covers the ordinary way out - somebody clicks the cross - and today that
    # is the only way out there is: `.quit()` appears nowhere in `ui/` or in
    # this file, counted, zero hits. This connection covers the ways that do
    # not go through the window: a quit action added later, or a session
    # manager ending the session. `shutdown` is idempotent, so the ordinary
    # path travelling through both of them still waits once.
    #
    # `aboutToQuit` and not `atexit`: Aufgabe 162 measured `atexit` running at
    # 0.050 s while the worker it would have to wait for finished at 1.500 s.
    # By then the interpreter is already being torn down, with the worker
    # still executing Python inside it - that is the crash, not the cure.
    app.aboutToQuit.connect(window.shutdown)
    # After the shutdown above, in connection order: `shutdown` waits for
    # the preview worker, so the server sits between orders and the EOF
    # of `close()` reaches it there - the orphan guard's ordinary case.
    # `close()` still carries terminate() and kill() for a server wedged
    # mid-transfer (Auftrag Abschnitt 133.7: never SIGTERM alone).
    app.aboutToQuit.connect(preview_target.close)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
