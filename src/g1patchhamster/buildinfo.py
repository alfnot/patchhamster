"""Welcher Stand hier eigentlich läuft.

Aufgabe 52. Eine Versionsnummer beantwortet die Frage nicht, die
tatsächlich gestellt wird: *ist die Änderung von vorhin in dem Programm
drin, das ich gerade gestartet habe?* Dafür braucht es den Commit - und,
genauso wichtig, die Auskunft, ob das Arbeitsverzeichnis beim Start
überhaupt diesem Commit entsprach. Ein Hash ohne diese zweite Angabe
beschreibt einen Stand, der so nie gelaufen ist.

**Drei Quellen, in dieser Reihenfolge, und jede sagt etwas Wahres:**

1. Ein Git-Arbeitsverzeichnis - der Entwicklungsfall, und der einzige,
   in dem die Frage überhaupt aufkommt.
2. Die installierte Paketversion (`importlib.metadata`) - der Fall nach
   Arbeitspaket 10, wo es kein `.git` mehr gibt und auch keine
   ungespeicherten Änderungen geben kann.
3. Gar nichts, ausdrücklich gesagt statt geraten.

**Warum trotzdem `git` als Unterprozess**, obwohl das fragiler ist als
Dateien zu lesen: der Hash und das Datum liessen sich aus `.git` direkt
lesen, die dritte Angabe nicht. Ob das Arbeitsverzeichnis von HEAD
abweicht, weiss nur git selbst, und `git status` nachzubauen wäre die
schlechtere Fragilität. Der Aufruf ist deshalb rundum abgesichert:
er läuft nur, wenn `.git` existiert, mit Zeitgrenze, und jeder Fehler
führt zu „weiss ich nicht" statt zu einer Ausnahme.

**„Weiss ich nicht" ist ein eigener Zustand**, nicht dasselbe wie
„sauber". Ein Anzeiger, der im Zweifel „unverändert" meldet, wäre
schlimmer als keiner - er ist ja gerade für den Zweifelsfall da.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

#: Wo dieses Projekt liegt: …/src/g1patchhamster/buildinfo.py -> …/
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def from_source_tree(package_dir: Path | None = None) -> bool:
    """Ob dieses Paket aus einem Quellbaum läuft - und nicht installiert.

    Aufgabe 729 (Entscheid D-247; Antwort zu 729 F-1 (a) und F-2 (a)):
    **Ein Quellbaum ist da, wo das Paket als `src/g1patchhamster` neben
    einer `pyproject.toml` liegt.** So liegt es im Repo, auch in der
    editierbaren Entwicklungs-venv (dort zeigt `__file__` in `src/`).
    Installiert liegt es anders: mit `install.sh` in
    `…/venv/lib/python3.<x>/site-packages/` (gemessen in Bericht 729), im
    Arch-Paket in `/usr/lib/python3.<x>/site-packages/`, eingefroren im
    Programmordner - und neben `PROJECT_ROOT` liegt dann keine
    `pyproject.toml`.

    **Beim Aufruf gelesen, nicht beim Laden:** zwei Abfragen der Platte,
    nichts angelegt. `package_dir` ist der Ordner des Pakets; ohne Angabe
    der dieses Moduls. Ob das Programm eingefroren ist, fragt
    `weiche.frozen`, nicht diese Funktion.
    """
    package = Path(__file__).resolve().parent if package_dir is None else package_dir
    root = package.parent.parent
    return ((root / "pyproject.toml").is_file()
            and (root / "src" / "g1patchhamster").resolve() == package.resolve())


#: Wie lange auf git gewartet wird. Grosszügig für den Zweck und
#: trotzdem eine Grenze - ein Programmstart darf an einer Auskunft
#: über sich selbst nicht hängen bleiben.
TIMEOUT_SECONDS = 2.0


@dataclass(frozen=True, slots=True)
class BuildInfo:
    """Der Stand, wie er beim Start vorgefunden wurde."""

    #: Kurzhash, oder None ausserhalb eines Arbeitsverzeichnisses.
    commit: str | None = None
    #: Commit-Datum als ISO-Kurzform (2026-08-17), oder None.
    date: str | None = None
    #: True = beim Start wich das Arbeitsverzeichnis ab, False = es
    #: entsprach dem Commit, **None = nicht feststellbar**.
    modified: bool | None = None
    #: Die installierte Paketversion, wenn es kein Git-Verzeichnis gibt.
    version: str | None = None


def _git(root: Path, *args: str) -> str | None:
    """git aufrufen und jedes Scheitern in None verwandeln.

    Fängt bewusst breit: fehlendes git (`FileNotFoundError`), Zeitgrenze,
    kein Repository, kaputtes Repository. Für den Aufrufer ist all das
    dieselbe Auskunft - „hier ist nichts zu holen".
    """
    try:
        done = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.strip()


def _head_from_files(root: Path) -> str | None:
    """Der Hash ohne git, direkt aus `.git`.

    Der seltene Fall: das Arbeitsverzeichnis ist da, git nicht - etwa ein
    kopierter Baum oder eine Umgebung ohne git im Pfad. Dann ist der Hash
    immer noch besser als nichts, und `modified` bleibt eben unbekannt.
    """
    head = root / ".git" / "HEAD"
    try:
        text = head.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if text.startswith("ref: "):
        try:
            text = (root / ".git" / text[5:]).read_text(encoding="utf-8").strip()
        except OSError:
            return None
    return text[:7] if len(text) >= 7 and all(
        c in "0123456789abcdef" for c in text) else None


def _installed_version() -> str | None:
    try:
        from importlib.metadata import PackageNotFoundError, version
        return version("g1patchhamster")
    except Exception:                                   # noqa: BLE001
        # PackageNotFoundError ist der erwartete Fall, aber diese Auskunft
        # darf unter keinen Umständen den Start verhindern.
        return None


def capture(root: Path | None = None) -> BuildInfo:
    """Den Stand feststellen. Ohne Zwischenspeicher - siehe `current`."""
    root = root or PROJECT_ROOT
    if (root / ".git").exists():
        line = _git(root, "log", "-1", "--format=%h%x09%cs")
        if line and "\t" in line:
            commit, date = line.split("\t", 1)
            # `--untracked-files=no` mit Absicht: unversionierte Dateien
            # ändern nicht, was läuft. Damit neuer Code ausgeführt wird,
            # muss ihn ein bestehendes - also versioniertes - Modul
            # einbinden, und das taucht dann selbst als geändert auf. Ohne
            # diese Einschränkung stünde hier dauerhaft „geändert", weil
            # im Arbeitsverzeichnis immer irgendein Nebenprodukt liegt,
            # und ein Anzeiger, der immer anschlägt, zeigt nichts an.
            status = _git(root, "status", "--porcelain", "--untracked-files=no")
            return BuildInfo(commit=commit, date=date,
                             modified=None if status is None else bool(status))
        head = _head_from_files(root)
        if head:
            return BuildInfo(commit=head)
    return BuildInfo(version=_installed_version())


#: Der beim Start festgestellte Stand. Siehe `current`.
_captured: BuildInfo | None = None


def current() -> BuildInfo:
    """Der Stand von **beim Start**, nicht von jetzt.

    Das ist der Punkt der ganzen Übung: wer nach dem Start Dateien
    ändert, ändert nicht, was im laufenden Programm steckt. `cli/gui.py`
    ruft das früh in `main()` auf, damit der Zeitpunkt der Erhebung
    tatsächlich der Start ist und nicht das Öffnen des Dialogs.
    """
    global _captured
    if _captured is None:
        _captured = capture()
    return _captured
