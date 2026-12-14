"""A lock on the user's real index and real settings.

Sibling of `protection.py` and built on the same idea, one step further
out. That module keeps *this program* from writing into the archive. This
one keeps *anything that is not this program* - a check-image script, a
scratch experiment, a half-finished tool - from touching the one index and
the one settings file the user actually works with.

WHY IT EXISTS, precisely. On 2026-08-12 a script written to render a
screenshot built a real MainWindow. It passed `default_db_path()` and a
bare `Settings()`, because that is what the application does and the
script was copied from the application. The window did what the window
does: it rescanned. `drop_unlisted_collections` then removed 49924 archive
rows, because the settings the script had loaded did not list the archive.
The index went from 50697 rows to 773 and had to be rebuilt.

Nothing was broken. Every part behaved exactly as designed. The script
simply had the same rights as the program, and there was nothing in the
code that could tell the two apart - only a comment asking the reader to
be careful, which is not a mechanism.

THE SHAPE OF THE FIX, and why this shape rather than another. Three were
considered:

1. *A mandatory path argument with no default.* Rejected: the defaults are
   genuinely wanted - `g1patchhamster-gui` should open the user's index
   without being told where it is - so the parameter would acquire a
   default again within a release, and the protection would be gone.

2. *Refuse while pytest is running.* Rejected as the primary mechanism,
   because it protects against the one case that did not happen. The
   accident was a standalone script, not a test. A guard that only arms
   itself under pytest would have watched this one go past.

3. *Opt in to production, refuse by default.* Taken. The seven entry
   points in `cli/` say `unlock()` as their first act; everything else
   fails loudly on contact with the real files. A new script inherits the
   refusal for free, which is the only property that matters - the whole
   problem was that being careful required remembering to be.

WHAT IS GUARDED, and why only two things. The doors are narrow: exactly
one `sqlite3.connect` in `index/db.py`, and `Settings()` built without a
store. Guarding those two covers every route to the real data, and
guarding anything further in would mean sprinkling checks through code
that has no business knowing about this.

The check is by path, not by function. `default_db_path()` may be called
freely - computing where the index would be is harmless, and
`tests/test_index_location.py` does exactly that. Only opening the real
file is refused. A test working in `tmp_path` never comes near this.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

#: False until an entry point says otherwise. Refusing by default is the
#: whole design: the failure mode of forgetting to call `unlock` is a loud
#: error in a tool, and the failure mode of the opposite default is a
#: silently destroyed index.
_UNLOCKED = False

#: Who unlocked it, for the error message when something later gets it
#: wrong. A bare "already unlocked" tells you nothing at 2am.
_UNLOCKED_BY: str | None = None

#: Zweite, getrennte Erlaubnis: **schreiben**. `unlock` oeffnete bis
#: Aufgabe 64 beides zusammen, und der Vorfall vom 2026-08-18 lief genau
#: durch diese Luecke - ein Pruefaeufbau wollte lesen und hat geschrieben.
#: Auch ein entsperrter Prozess muss diese Schranke eigens passieren.
_WRITES_ALLOWED = False
_WRITES_ALLOWED_BY: str | None = None

#: Ausdruecklich erklaerte Wegwerforte. **Der Kern der Umkehr aus Aufgabe
#: 64**: produktiv ist alles, was hier nicht steht.
#:
#: Vorher hiess das Kriterium "liegt unter `Path.home()`". Das beschrieb
#: nicht, was die Wache schuetzen will, und es liess sich mit einer
#: Umgebungsvariablen abschalten: Qt bestimmt den Ort der Konfiguration
#: aus `XDG_CONFIG_HOME`, `Path.home()` aber aus `HOME`. Wer nur `HOME`
#: umbog, zeigte weiter auf die echte Datei - und die Wache hielt sie fuer
#: einen Wegwerfort. Sie wurde nicht umgangen, sie hat mitgemacht.
#:
#: Jetzt muss ein Pruefaeufbau aktiv sagen "das hier ist meins". Wer
#: nichts sagt, wird geschuetzt. Der Fehler kann damit nur noch zu streng
#: sein, und das faellt beim ersten Lauf auf - derselbe Massstab, der in
#: Abschnitt 56.7 Liste gegen Merkmal entschieden hat.
_SCRATCH: list[Path] = []


class ProductionDataRefused(RuntimeError):
    """Raised when a tool reaches for the real index or the real settings.

    Deliberately not a subclass of anything the application catches. This
    is not a condition to recover from - it means the running code thinks
    it is the application and is not.
    """


def unlock(who: str) -> None:
    """Declare that this process *is* the application.

    Called by the `main()` of each entry point in `cli/`, first thing, and
    nowhere else. `who` names the caller and appears in later errors.
    """
    global _UNLOCKED, _UNLOCKED_BY
    _UNLOCKED = True
    _UNLOCKED_BY = who


def is_unlocked() -> bool:
    return _UNLOCKED


def declare_scratch(path: Path | str) -> None:
    """Erklaert einen Ort zum Wegwerfort - alles darunter gilt als nicht
    produktiv.

    Der einzige Weg, die Wache stillzustellen, und er verlangt einen Pfad.
    Eine Umgebungsvariable zu verstellen genuegt nicht mehr.
    """
    _SCRATCH.append(Path(path).expanduser().resolve())


def is_scratch(path: Path | str) -> bool:
    try:
        target = Path(path).expanduser().resolve()
    except OSError:
        return False
    return any(target == ort or ort in target.parents for ort in _SCRATCH)


def allow_writes(who: str) -> None:
    """Erlaubt diesem Prozess, in die echten Einstellungen zu schreiben.

    Getrennt von `unlock`, weil Lesen und Schreiben verschieden schwer
    wiegen: ein Leser, der sich irrt, sieht falsche Daten; ein Schreiber,
    der sich irrt, hinterlaesst welche. Die sieben Einstiegspunkte in
    `cli/` lesen alle, geschrieben wird nur von einem.
    """
    global _WRITES_ALLOWED, _WRITES_ALLOWED_BY
    _WRITES_ALLOWED, _WRITES_ALLOWED_BY = True, who


def writes_allowed() -> bool:
    return _WRITES_ALLOWED


#: FOLDERID_LocalAppData, {F1B32785-6FBA-4FCF-9D55-7B8E7F157091}
#: (KnownFolders.h), in den Feldern einer GUID (Aufgabe 691).
_FOLDERID_LOCAL_APPDATA = (0xF1B32785, 0x6FBA, 0x4FCF,
                           (0x9D, 0x55, 0x7B, 0x8E, 0x7F, 0x15, 0x70, 0x91))


def _windows_lokale_daten() -> Path | None:
    """Der Known Folder "LocalAppData" des Kontos, oder `None`.

    Ueber `SHGetKnownFolderPath` aus `shell32` (Aufgabe 691, Entscheid 645
    F-2 (a)), mit `ctypes` aus der Standardbibliothek; kein Qt, damit
    `livedata` so Qt-frei bleibt wie `index.location`. Den Speicher, den
    Windows fuer den Pfad anlegt, gibt `CoTaskMemFree` frei, auch wenn der
    Aufruf scheitert (so verlangt es die Beschreibung der Funktion).

    `None`, wo es den Aufruf nicht gibt oder er scheitert - unter Linux mit
    gestelltem `sys.platform`, wie die Wache in `tests/conftest.py` fragt,
    fehlt `ctypes.windll`. Die Liste hat dann nur, was sie ohne diesen Ort
    hat.
    """
    try:
        import ctypes

        class _Guid(ctypes.Structure):
            _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                        ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]

        erstes, zweites, drittes, rest = _FOLDERID_LOCAL_APPDATA
        kennung = _Guid(erstes, zweites, drittes, (ctypes.c_ubyte * 8)(*rest))
        pfad = ctypes.c_wchar_p()
        ergebnis = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(kennung), 0, None, ctypes.byref(pfad))
        try:
            if ergebnis != 0 or not pfad.value:
                return None
            return Path(pfad.value)
        finally:
            ctypes.windll.ole32.CoTaskMemFree(pfad)
    except (ImportError, AttributeError, OSError, ValueError):
        return None


def production_db_paths() -> tuple[Path, ...]:
    """Every file `default_db_path()` might hand back, resolved.

    Imported here rather than at module scope: `index.location` is a leaf
    that must not gain a dependency on this module's own importers.
    """
    from g1patchhamster.index.location import (
        INDEX_FILENAME, data_dir, legacy_db_paths,
    )

    # **Auch der Ort, den HOME nicht verschieben kann** (Aufgabe 64).
    # `data_dir()` folgt XDG_DATA_HOME beziehungsweise HOME - richtig fuer
    # die Anwendung, aber als alleinige Grundlage einer Wache zu wenig:
    # mit umgebogenem HOME erkannte sie den echten Index nicht mehr
    # (gemessen). Der Eintrag in der Passwortdatei laesst sich mit einer
    # Umgebungsvariablen nicht verstellen, also kommt er dazu. Anders als
    # bei den Einstellungen wandert hier zwar auch das Ziel mit - ein
    # Skript mit den Vorgabepfaden trifft die echte Datei gar nicht -,
    # aber eines, das den echten Pfad ausschreibt, kaeme sonst durch.
    candidates = [data_dir() / INDEX_FILENAME, *legacy_db_paths()]
    # **Und unter Windows der Ort, den keine Umgebungsvariable verschiebt**
    # (Aufgabe 691, Entscheid 645 F-2 (a); Bericht 645, B-7). Dort gibt es
    # kein `pwd`, und `data_dir()` folgt `LOCALAPPDATA`, sonst `USERPROFILE`:
    # Mit umgebogener Umgebung erkannte die Wache den echten Index nicht.
    # Der Known Folder "LocalAppData" wird beim System erfragt, nicht aus der
    # Umgebung des Prozesses gelesen; darunter die Form von `data_dir()`.
    # Ob er ein umgebogenes `USERPROFILE` wirklich uebergeht, ist unter Linux
    # nicht zu pruefen (Pruefpunkt fuer L1, Bericht 691).
    import sys

    if sys.platform.startswith("win"):
        lokal = _windows_lokale_daten()
        if lokal is not None:
            candidates.append(lokal / data_dir().name / INDEX_FILENAME)
    try:
        import os
        import pwd
        import sys

        echtes_heim = Path(pwd.getpwuid(os.getuid()).pw_dir)
        candidates.append(echtes_heim / ".local" / "share"
                          / data_dir().name / INDEX_FILENAME)
        # **Und am Mac die Form unter `Library`** (Aufgabe 645, Bericht 644
        # B-2, Entscheid F-3 (a)). Dort folgt `data_dir()` nur `HOME`, nicht
        # XDG, und die Zeile oben bildet nur die Linux-Form: Mit umgebogenem
        # HOME erkannte die Wache den echten Index unter
        # `~/Library/Application Support/` nicht.
        if sys.platform == "darwin":
            candidates.append(echtes_heim / "Library" / "Application Support"
                              / data_dir().name / INDEX_FILENAME)
    except (ImportError, KeyError, OSError):  # pragma: no cover - kein pwd
        pass
    resolved: list[Path] = []
    for candidate in candidates:
        try:
            fertig = Path(candidate).resolve()
        except OSError:
            continue
        if fertig not in resolved:
            resolved.append(fertig)
    return tuple(resolved)


def is_production_db(path: Path | str) -> bool:
    """True when this is one of the user's real index files."""
    try:
        target = Path(path).resolve()
    except OSError:
        return False
    return target in production_db_paths()


def guard_db(path: Path | str) -> None:
    """Refuse to open the real index unless an entry point unlocked it."""
    if _UNLOCKED or not is_production_db(path):
        return
    raise ProductionDataRefused(
        f"refusing to open the real index at {path}.\n"
        "This is the index the user actually works with. On 2026-08-12 a "
        "screenshot script opened it, triggered a rescan and destroyed "
        "49924 rows.\n"
        "If you are writing a tool: copy the file to a temporary path and "
        "open the copy. If you are an entry point in cli/: call "
        "livedata.unlock(__name__) in main()."
    )


def is_production_settings(path: Path | str) -> bool:
    """True, solange dieser Ort nicht ausdruecklich zum Wegwerfort erklaert
    wurde.

    **Umgekehrt seit Aufgabe 64**, siehe `_SCRATCH`. `Path.home()` kommt
    hier bewusst nicht mehr vor: der Ort der Datei und das Kriterium der
    Wache waren zwei Ableitungen derselben Sache, die auseinanderlaufen
    konnten - und genau das ist am 2026-08-18 passiert.

    Die Testreihe erklaert ihren Wegwerfort in `tests/conftest.py`. Ein
    Test, der das vergisst, wird abgewiesen statt durchgelassen, und das
    ist die richtige Richtung: er meldet sich.
    """
    return not is_scratch(path)


def guard_settings(path: Path | str) -> None:
    """Refuse to open the user's real settings unless unlocked."""
    if _UNLOCKED or not is_production_settings(path):
        return
    raise ProductionDataRefused(
        f"refusing to open the user's real settings at {path}.\n"
        "Pass a QSettings of your own - Settings(QSettings(str(tmp/'x.ini'), "
        "QSettings.Format.IniFormat)) - or, if you are an entry point in "
        "cli/, call livedata.unlock(__name__) in main().\n"
        "The 2026-08-12 incident began exactly here: a script loaded the "
        "real settings, they did not list the archive, and the rescan then "
        "dropped every archive row from the index."
    )


def guard_settings_write(path: Path | str) -> None:
    """Weist einen Schreibversuch in die echten Einstellungen ab.

    **Die Ebene, die den Vorfall vom 2026-08-18 allein verhindert haette**,
    obwohl alles andere schiefging: der Pruefaeufbau war entsperrt, die
    Wache war entwaffnet, und er wollte trotzdem nur lesen. Geschrieben
    hat er, weil Lesen und Schreiben dieselbe Erlaubnis teilten.
    """
    if _WRITES_ALLOWED or not is_production_settings(path):
        return
    raise ProductionDataRefused(
        f"refusing to WRITE the user's real settings at {path}.\n"
        "Reading them is a separate permission and may already be granted; "
        "writing is not.\n"
        "If you are an entry point in cli/ that legitimately changes "
        "settings: call livedata.allow_writes(__name__) in main(). If you "
        "are a tool or a probe: declare your own throwaway location with "
        "livedata.declare_scratch(path), or pass a QSettings of your own.\n"
        "On 2026-08-18 a probe with only HOME redirected called set_roots "
        "and replaced the user's five folders with one; the next start "
        "then emptied the index from 86753 rows to 2."
    )


@contextmanager
def writes_allowed_for(who: str):
    """Voruebergehend schreiben duerfen, mit sauberem Zurueck.

    Fuer Tests dieses Moduls und fuer die wenigen Werkzeuge, die die
    Einstellungen absichtlich anfassen. Wie `unlocked` stellt es den
    vorigen Zustand auch bei einer Ausnahme wieder her.
    """
    global _WRITES_ALLOWED, _WRITES_ALLOWED_BY
    before, before_by = _WRITES_ALLOWED, _WRITES_ALLOWED_BY
    _WRITES_ALLOWED, _WRITES_ALLOWED_BY = True, who
    try:
        yield
    finally:
        _WRITES_ALLOWED, _WRITES_ALLOWED_BY = before, before_by


@contextmanager
def unlocked(who: str):
    """Temporarily unlock, for the few places that must reach production.

    Exists for tests *of this module* and for a deliberate maintenance
    tool. It restores the previous state on the way out, including on an
    exception - a helper that leaves the lock open would be worse than no
    helper, because everything after it would silently pass.
    """
    global _UNLOCKED, _UNLOCKED_BY
    before, before_by = _UNLOCKED, _UNLOCKED_BY
    _UNLOCKED, _UNLOCKED_BY = True, who
    try:
        yield
    finally:
        _UNLOCKED, _UNLOCKED_BY = before, before_by
