#!/usr/bin/env bash
# PatchHamster - Installation fuer einen Benutzer; sudo nur nach Frage.
#
#   bash install.sh                    installieren (wiederholbar)
#   bash install.sh --entfernen        Programm, Starter und Menueeintrag entfernen
#   bash install.sh --entfernen --alles
#                                      dazu Index und Einstellungen (fragt nach;
#                                      --ja beantwortet die Frage im Voraus)
#   englisch ebenso: --remove, --all, --yes
#
# Fehlen Systempakete, nennt das Skript sie und den Befehl fuer die erkannte
# Distribution (aus /etc/os-release) und fragt "Jetzt ausführen? (j/n)". Nur
# auf j (oder y) fuehrt es genau diesen Befehl aus - sudo, nur die genannten
# Pakete, kein Systemupdate - und startet danach neu. Auf n, ohne Antwort,
# ohne sudo und unter Arch mit einem nicht belegten Paketnamen endet es mit
# Rueckgabewert 3 (Entscheid E7, Aufgabe 522). Jeder Schritt steht im
# Protokoll (install-protokoll.txt neben diesem Skript, sonst im Heimordner).
#
# Rueckgabewerte: 0 fertig; 2 falscher Aufruf; 3 Systempakete fehlen;
# 4 Pruefung nach dem Installieren gescheitert; 5 pip gescheitert (oft: kein
# Netz); 6 Entfernen abgelehnt; 7 Verschlanken abgebrochen (das Muster traefe
# eine Datei, die bleiben muss; nichts geloescht).
#
# Liegt neben diesem Skript ein Ordner raeder/, nimmt pip python-rtmidi von
# dort (Raeder fuer Python 3.13 und 3.14, ohne JACK gebaut, siehe
# raeder_bauen.sh im Quellbaum) - dann braucht es keinen Uebersetzer. Nach
# pip install loescht das Skript aus PySide6 die Uebersetzungen ausser Deutsch
# und Englisch, QML, Quick und Designer (Regeln bei VERSCHLANKEN_PY), und nach
# einer erfolgreichen Installation den Zwischenspeicher von pip (Aufgabe 514).
#
# Herkunft der Listen unten: die Systembibliotheken sind die NEEDED-Eintraege
# der Raeder PySide6-Essentials 6.12.0 und python-rtmidi 1.5.8, die nicht in
# den Raedern selbst liegen (gemessen in Aufgabe 506, Bericht
# doku/messung-aufgabe506/README.md, Teil B1). Die Paketnamen fuer apt folgen
# der Namensregel von Debian (Bibliothek -> Paket); in Aufgabe 524 in den
# Paketlisten von Debian 12 und 13 und Ubuntu 22.04, 24.04 und 26.04
# nachgeschlagen (zwei davon tragen dort den Zusatz t64, siehe apt_name).
# Fuer dnf und zypper nennt das Skript die Bibliothek selbst
# ("libxcb-cursor.so.0()(64bit)"), die beide Werkzeuge als Paketangabe nehmen.

set -u

HIER=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# Fuer den Neustart nach dem Installieren fehlender Pakete (pakete_anbieten).
SKRIPT="$HIER/$(basename "${BASH_SOURCE[0]}")"
AUFRUF=("$@")
PROGRAMM_DIR="$HOME/.local/lib/patchhamster"
VENV="$PROGRAMM_DIR/venv"
STARTER="$HOME/.local/bin/patchhamster"
DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/patchhamster.desktop"
INDEX_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/g1patchhamster"
CONF_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/g1patchhamster"
MARKE="# angelegt von PatchHamster install.sh"
MARKE_DATEI="$PROGRAMM_DIR/.angelegt-von-install.sh"

# ---------------------------------------------------------------- Ausgabe

case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
  de*) SPRACHE=de ;;
  *) SPRACHE=en ;;
esac

# t "deutsch" "english": der Satz in der Sprache der Sitzung
t() { if [ "$SPRACHE" = de ]; then printf '%s' "$1"; else printf '%s' "$2"; fi; }

PROTOKOLL="${PATCHHAMSTER_PROTOKOLL:-$HIER/install-protokoll.txt}"
if ! { : >> "$PROTOKOLL"; } 2>/dev/null; then
  PROTOKOLL="$HOME/patchhamster-install-protokoll.txt"
  : >> "$PROTOKOLL"
fi

log() { printf '%s %s\n' "$(date '+%F %T')" "$*" >> "$PROTOKOLL"; }
sag() { printf '%s\n' "$*"; log "$*"; }
abschnitt() { printf '\n== %s\n' "$*"; log "== $*"; }

# Fehlendes sammeln: FEHLT_PAKETE fuer den Befehl, FEHLT_GRUENDE fuer den Text.
# Der Grund kommt in der Sprache der Sitzung, ueber t() (Aufgabe 526, B3);
# ohne t() nur, was in beiden Sprachen gleich lautet (Python >= ..., python3 -m
# venv, Python.h, pkg-config).
FEHLT_PAKETE=()
FEHLT_GRUENDE=()
fehlt() {  # fehlt <paket> <grund>
  local p
  for p in "${FEHLT_PAKETE[@]+"${FEHLT_PAKETE[@]}"}"; do
    [ "$p" = "$1" ] && { FEHLT_GRUENDE+=("$2"); log "fehlt: $1 ($2)"; return; }
  done
  FEHLT_PAKETE+=("$1")
  FEHLT_GRUENDE+=("$2")
  log "fehlt: $1 ($2)"
}

# ---------------------------------------------------------------- Distribution

DIST_ID=unbekannt; DIST_LIKE=; DIST_VERSION=; DIST_NAME=unbekannt
# PATCHHAMSTER_OS_RELEASE: eine andere os-release-Datei, nur zum Pruefen der
# Meldungen fuer eine andere Distribution (Aufgabe 506, Teil D).
OS_RELEASE=${PATCHHAMSTER_OS_RELEASE:-/etc/os-release}
if [ -r "$OS_RELEASE" ]; then
  DIST_ID=$(. "$OS_RELEASE" && printf '%s' "${ID:-unbekannt}")
  DIST_LIKE=$(. "$OS_RELEASE" && printf '%s' "${ID_LIKE:-}")
  DIST_VERSION=$(. "$OS_RELEASE" && printf '%s' "${VERSION_ID:-}")
  DIST_NAME=$(. "$OS_RELEASE" && printf '%s' "${PRETTY_NAME:-$DIST_ID}")
fi
case " $DIST_ID $DIST_LIKE " in
  *" debian "*|*" ubuntu "*) FAMILIE=apt ;;
  *" fedora "*|*" rhel "*|*" centos "*) FAMILIE=dnf ;;
  *" suse "*|*" opensuse "*|*opensuse*|*" sles "*) FAMILIE=zypper ;;
  *" arch "*) FAMILIE=pacman ;;
  *) FAMILIE=unbekannt ;;
esac

# Der Befehl als einzelne Woerter in BEFEHL, leer ohne erkannte Distribution.
# befehl_fuer zeigt genau diese Woerter, pakete_anbieten fuehrt genau sie aus
# (Aufgabe 522) - so kann nie etwas anderes laufen, als dasteht. apt-get und
# nicht apt: apt warnt in einem Skript "apt does not have a stable CLI
# interface" (Probelauf Ubuntu 26.04.1, Aufgabe 524).
befehl_woerter() {
  BEFEHL=()
  case "$FAMILIE" in
    apt) BEFEHL=(sudo apt-get install "$@") ;;
    dnf) BEFEHL=(sudo dnf install "$@") ;;
    zypper) BEFEHL=(sudo zypper install "$@") ;;
    pacman) BEFEHL=(sudo pacman -S --needed "$@") ;;
  esac
}

befehl_fuer() {  # die Zeile, mit der der Benutzer die Pakete holt
  local zeile="" w woerter
  befehl_woerter "$@"
  woerter=("${BEFEHL[@]+"${BEFEHL[@]}"}")
  if [ ${#BEFEHL[@]} -eq 0 ]; then
    woerter=("$@")
    zeile="$(t "(Distribution nicht erkannt) Pakete:" "(distribution not recognised) packages:")"
  fi
  for w in "${woerter[@]}"; do
    case "$w" in *"("*|*" "*) zeile+=" '$w'" ;; *) zeile+=" $w" ;; esac
  done
  printf '%s' "${zeile# }"
}

# Debian 13 und Ubuntu ab 24.04 haben Bibliothekspakete mit dem Zusatz t64
# neu benannt; der alte Name ist dort nur noch virtuell, und apt-get bricht
# ab, wenn mehrere Pakete ihn bereitstellen (libasound2 auf Ubuntu 26.04.1,
# Aufgabe 524). Darum fragt das Skript apt-cache: hat <name>t64 einen
# Kandidaten, gilt dieser Name, sonst der alte (Debian 12, Ubuntu 22.04).
# Nachgeschlagen in Aufgabe 524: libglib2.0-0 und libasound2 haben eine
# t64-Fassung, die uebrigen Namen der Liste und der Pruefungen keine. Ohne
# apt-cache bleibt der alte Name. LC_ALL=C, weil das Skript die Ausgabe liest.
apt_name() {  # apt_name <debian-paket>
  if LC_ALL=C apt-cache policy "${1}t64" < /dev/null 2>/dev/null | grep -qE '^[[:space:]]*Candidate: [^(]'; then
    printf '%st64' "$1"
  else
    printf '%s' "$1"
  fi
}

# Bibliothek -> Paketangabe fuer die erkannte Familie
paket_fuer_bibliothek() {
  local so=$1 deb=$2 arch=${3:-}
  case "$FAMILIE" in
    apt) apt_name "$deb" ;;
    dnf|zypper) printf '%s()(64bit)' "$so" ;;
    pacman) printf '%s' "${arch:-$so}" ;;
    *) printf '%s' "$so" ;;
  esac
}

# Bibliothek | Debian-Paket | Arch-Paket | Gruppe
BIBLIOTHEKEN="
libglib-2.0.so.0|libglib2.0-0|glib2|qt
libgthread-2.0.so.0|libglib2.0-0|glib2|qt
libz.so.1|zlib1g|zlib|qt
libzstd.so.1|libzstd1|zstd|qt
libEGL.so.1|libegl1|libglvnd|qt
libGL.so.1|libgl1|libglvnd|qt
libX11.so.6|libx11-6|libx11|qt
libdbus-1.so.3|libdbus-1-3|dbus|qt
libfontconfig.so.1|libfontconfig1|fontconfig|qt
libfreetype.so.6|libfreetype6|freetype2|qt
libxkbcommon.so.0|libxkbcommon0|libxkbcommon|qt
libstdc++.so.6|libstdc++6|gcc-libs|qt
libX11-xcb.so.1|libx11-xcb1|libx11|xcb
libxcb.so.1|libxcb1|libxcb|xcb
libxcb-cursor.so.0|libxcb-cursor0|xcb-util-cursor|xcb
libxcb-icccm.so.4|libxcb-icccm4|xcb-util-wm|xcb
libxcb-image.so.0|libxcb-image0|xcb-util-image|xcb
libxcb-keysyms.so.1|libxcb-keysyms1|xcb-util-keysyms|xcb
libxcb-randr.so.0|libxcb-randr0|libxcb|xcb
libxcb-render-util.so.0|libxcb-render-util0|xcb-util-renderutil|xcb
libxcb-render.so.0|libxcb-render0|libxcb|xcb
libxcb-shape.so.0|libxcb-shape0|libxcb|xcb
libxcb-shm.so.0|libxcb-shm0|libxcb|xcb
libxcb-sync.so.1|libxcb-sync1|libxcb|xcb
libxcb-util.so.1|libxcb-util1|xcb-util|xcb
libxcb-xfixes.so.0|libxcb-xfixes0|libxcb|xcb
libxcb-xkb.so.1|libxcb-xkb1|libxcb|xcb
libxkbcommon-x11.so.0|libxkbcommon-x11-0|libxkbcommon-x11|xcb
libwayland-client.so.0|libwayland-client0|wayland|wayland
libwayland-cursor.so.0|libwayland-cursor0|wayland|wayland
libasound.so.2|libasound2|alsa-lib|midi
"

# Paketnamen, die fuer Arch belegt sind (Leitplanke 5 aus E7; Aufgabe 522, D3,
# gemessen am Entwicklungsrechner): die Arch-Spalte oben und die vier Namen,
# die die Pruefungen unten fuer pacman nennen. Jeder ist ein Paket in core
# oder extra (`pacman -Si`), und `pacman -Qo` auf die Datei nennt ihn - ausser
# bei libz.so.1 (dort zlib-ng-compat, das zlib ersetzt) und libstdc++.so.6
# (dort libstdc++, von dem gcc-libs abhaengt). Nennt das Skript unter Arch
# einen anderen Namen - etwa "python3.14" (Bericht 514, B-8) -, zeigt es nur
# den Befehl und fragt nicht.
PACMAN_BELEGT=" $(printf '%s\n' "$BIBLIOTHEKEN" | cut -d'|' -f3 | sort -u | tr '\n' ' ') python gcc alsa-lib pkgconf "

pacman_belegt() {  # pacman_belegt <paket>... - alle belegt?
  local p
  for p in "$@"; do
    case "$PACMAN_BELEGT" in *" $p "*) ;; *) return 1 ;; esac
  done
}

# ---------------------------------------------------------------- Verschlanken (Regeln)

# Was nach pip install aus PySide6 geloescht wird (Bericht 507, Teil D;
# Entscheid zu Bericht 507, F4 Frage 3: D1 + D2, nicht D3):
#   D1  Qt/translations/ ausser *_de.qm und *_en.qm
#   D2  Qt/qml/, Qt/plugins/qmltooling/, Qt/plugins/designer/, dazu die
#       Bibliotheken in Qt/lib/ und die Python-Anbindungen direkt in PySide6/
#       (*.so), die Quick, Qml, 3D oder Designer im Namen tragen
# Muster, keine Dateiliste: pyproject.toml erlaubt PySide6-Essentials >=6.10,<7,
# gemessen ist nur 6.12.0. BLEIBT nennt, was bleiben muss. Trifft das Muster
# eine Datei daraus, oder braucht eine Datei daraus (ldd) eine Bibliothek, die
# das Muster trifft, bricht das Skript vor dem Loeschen ab (rc 7).
#
#   python -I -c "$VERSCHLANKEN_PY" vollstaendig <site-packages>
#       rc 1, wenn eine Datei von PySide6-Essentials fehlt, die das Muster
#       nicht loescht (ein aelteres Muster, von Hand geloescht); rc 2, wenn
#       PySide6-Essentials nicht installiert ist (erster Lauf)
#   python -I -c "$VERSCHLANKEN_PY" pruefen <site-packages>     rc 1 bei Treffern in BLEIBT
#   python -I -c "$VERSCHLANKEN_PY" anwenden <site-packages>
#       zuletzt die Zeile "  summe <Fassung> <D1 Dateien> <D1 MB> <D2 Dateien> <D2 MB>";
#       den Satz dazu sagt das Skript in der Sprache der Sitzung (Aufgabe 525, C4)
# Zeilen mit zwei Leerzeichen vorne gehen nur ins Protokoll.
VERSCHLANKEN_PY=$(cat <<'PY'
import csv, fnmatch, os, re, subprocess, sys

modus, site = sys.argv[1], sys.argv[2]
pyside = os.path.join(site, "PySide6")
FAMILIE = re.compile(r"Quick|Qml|3D|Designer")

# Pfade relativ zu PySide6/; "*" schliesst Unterordner ein.
BLEIBT = [
    # Bericht 507, D3v-Tabelle und Befund B-1 (Aufgabe 514, C4)
    "QtCore.abi3.so", "QtGui.abi3.so", "QtWidgets.abi3.so",
    "Qt/lib/libQt6Core.so*", "Qt/lib/libQt6Gui.so*", "Qt/lib/libQt6Widgets.so*",
    "Qt/lib/libQt6Svg.so*",
    "Qt/plugins/platforms/*", "Qt/plugins/wayland-shell-integration/*",
    "Qt/plugins/wayland-decoration-client/*", "Qt/plugins/platforminputcontexts/*",
    "Qt/plugins/platformthemes/*", "Qt/plugins/imageformats/libqsvg.so",
    "Qt/plugins/iconengines/*",
    "Qt/translations/qtbase_de.qm", "Qt/translations/qtbase_en.qm",
    # dazu: in jedem Lauf geladen (Bericht 507, B3) oder von den Plattform-Plugins
    # fuer OpenGL unter xcb und Wayland gebraucht (D3v)
    "libpyside6.abi3.so*", "Qt/lib/libQt6DBus.so*", "Qt/lib/libicu*",
    "Qt/lib/libQt6XcbQpa.so*", "Qt/lib/libQt6WaylandClient.so*",
    "Qt/plugins/xcbglintegrations/*", "Qt/plugins/wayland-graphics-integration-client/*",
]
# Die Bildschirmtastatur braucht Quick und Qml, die D2 nach dem Entscheid
# loescht; sie bleibt liegen und laedt nicht (nur mit QT_IM_MODULE=qtvirtualkeyboard).
OHNE_LDD = {"Qt/plugins/platforminputcontexts/libqtvirtualkeyboardplugin.so"}


def ist_so(r):
    return re.search(r"\.so(\.|$)", os.path.basename(r)) is not None


def stufe(r):  # "D1", "D2" oder None
    name = os.path.basename(r)
    if r.startswith("Qt/translations/"):
        return None if re.search(r"_(de|en)\.qm$", name) else "D1"
    if r.startswith(("Qt/qml/", "Qt/plugins/qmltooling/", "Qt/plugins/designer/")):
        return "D2"
    if ist_so(r) and ("/" not in r or r.startswith("Qt/lib/")) and FAMILIE.search(name):
        return "D2"
    return None


def bleibt(r):
    return any(fnmatch.fnmatchcase(r, m) for m in BLEIBT)


def dateien():
    for d, _, fs in os.walk(pyside):
        for f in fs:
            yield os.path.relpath(os.path.join(d, f), pyside)


def essentials():
    gefunden = [n for n in os.listdir(site)
                if n.lower().startswith("pyside6_essentials-") and n.endswith(".dist-info")]
    return os.path.join(site, gefunden[0]) if len(gefunden) == 1 else None


dist = essentials()
fassung = os.path.basename(dist)[len("pyside6_essentials-"):-len(".dist-info")] if dist else "?"

if modus == "vollstaendig":
    if not dist:
        print("PySide6-Essentials nicht gefunden in", site)
        sys.exit(2)
    with open(os.path.join(dist, "RECORD"), newline="") as f:
        eintraege = [z[0] for z in csv.reader(f) if z]
    fehlt = []
    for e in eintraege:
        p = os.path.normpath(os.path.join(site, e))
        if e.endswith(".pyc") or os.path.exists(p):
            continue
        r = os.path.relpath(p, pyside)
        if r.startswith("..") or not stufe(r):
            fehlt.append(e)
    print(f"PySide6-Essentials {fassung}: {len(eintraege)} Eintraege in RECORD, "
          f"{len(fehlt)} fehlen ausserhalb des Musters")
    for e in fehlt:
        print("  fehlt", e)
    sys.exit(1 if fehlt else 0)

if not os.path.isdir(pyside):
    print("PySide6 nicht gefunden in", site)
    sys.exit(2)
alle = sorted(dateien())
weg = [r for r in alle if stufe(r)]

if modus == "pruefen":
    treffer = [r for r in weg if bleibt(r)]
    for r in treffer:
        print("  Muster trifft, was bleiben muss:", r)
    wegmenge = {os.path.realpath(os.path.join(pyside, r)) for r in weg}
    geprueft = 0
    for r in alle:
        if stufe(r) or r in OHNE_LDD or not ist_so(r) or not bleibt(r):
            continue
        geprueft += 1
        aus = subprocess.run(["ldd", os.path.join(pyside, r)], capture_output=True, text=True).stdout
        for m in re.finditer(r"=>\s+(/\S+)", aus):
            if os.path.realpath(m.group(1)) in wegmenge:
                treffer.append(r)
                print(f"  {r} braucht {os.path.relpath(m.group(1), pyside)}, die das Muster trifft")
    print(f"PySide6-Essentials {fassung}: Muster trifft {len(weg)} Dateien; "
          f"{geprueft} Bibliotheken aus BLEIBT mit ldd geprueft; {len(treffer)} Treffer")
    sys.exit(1 if treffer else 0)

if modus == "anwenden":
    zahl = {"D1": [0, 0], "D2": [0, 0]}
    for r in weg:
        p = os.path.join(pyside, r)
        groesse = os.lstat(p).st_size
        os.remove(p)
        zahl[stufe(r)][0] += 1
        zahl[stufe(r)][1] += groesse
        print(f"  geloescht {stufe(r)} {groesse} {r}")
    for d, _, _ in os.walk(pyside, topdown=False):
        if d != pyside and not os.listdir(d):
            os.rmdir(d)
    print(f"  summe {fassung} {zahl['D1'][0]} {zahl['D1'][1] / 1e6:.1f} "
          f"{zahl['D2'][0]} {zahl['D2'][1] / 1e6:.1f}")
    sys.exit(0)

print("unbekannter Modus", modus)
sys.exit(2)
PY
)

bibliothek_paket() {  # Paketangabe zu einer Bibliothek aus der Liste, sonst die Bibliothek
  local zeile so deb arch gruppe
  while IFS='|' read -r so deb arch gruppe; do
    [ -z "$so" ] && continue
    if [ "$so" = "$1" ]; then paket_fuer_bibliothek "$so" "$deb" "$arch"; return; fi
  done <<< "$BIBLIOTHEKEN"
  case "$FAMILIE" in dnf|zypper) printf '%s()(64bit)' "$1" ;; *) printf '%s' "$1" ;; esac
}

# Fehlende Systempakete gleich installieren - nur nach Frage (Entscheid E7 des
# Auftraggebers, Aufgabe 522). Die Leitplanken: nie ohne Frage; nur die
# gemeldeten Pakete, kein Systemupdate; bei n oder ohne Antwort wie zuvor nur
# der Befehl; unter Arch nur mit belegten Namen (PACMAN_BELEGT). Kehrt zurueck,
# wenn nichts installiert wurde. Nach einem gelungenen Befehl startet das
# Skript neu und prueft alles noch einmal - mit PATCHHAMSTER_PAKETE_GEHOLT,
# damit es nicht ein zweites Mal fragt, wenn danach noch immer etwas fehlt.
pakete_anbieten() {
  befehl_woerter "${FEHLT_PAKETE[@]}"
  [ ${#BEFEHL[@]} -gt 0 ] || return 0
  if [ -n "${PATCHHAMSTER_PAKETE_GEHOLT:-}" ]; then
    sag "$(t "Eben wurden Pakete installiert, und es fehlt noch immer etwas. Bitte das Protokoll an den Entwickler schicken:" "Packages were just installed, and something is still missing. Please send the log to the developer:") $PROTOKOLL"
    return 0
  fi
  if [ "$FAMILIE" = pacman ] && ! pacman_belegt "${FEHLT_PAKETE[@]}"; then
    log "pacman: nicht jeder Paketname ist fuer Arch belegt - keine Frage, nur der Befehl"
    return 0
  fi
  if ! command -v sudo >/dev/null 2>&1; then
    log "sudo nicht gefunden - keine Frage, nur der Befehl"
    return 0
  fi
  local antwort="" rc
  # Was j und n bewirken, unmittelbar vor der Frage (Aufgabe 526, B4).
  sag "$(t "  j = install.sh führt diesen Befehl jetzt aus (fragt nach Ihrem Passwort)" "  y = install.sh runs this command now (asks for your password)")"
  sag "$(t "  n = Sie installieren die Pakete selbst und starten danach bash install.sh noch einmal" "  n = you install the packages yourself and then run bash install.sh again")"
  printf '%s ' "$(t "Jetzt ausführen? (j/n)" "Run it now? (y/n)")"
  read -r antwort || echo
  log "Jetzt ausfuehren? Antwort: ${antwort:-(keine)}"
  case "$antwort" in j|J|ja|Ja|JA|y|Y|yes|Yes|YES) ;; *) return 0 ;; esac
  log "fuehre aus: $(befehl_fuer "${FEHLT_PAKETE[@]}")"
  "${BEFEHL[@]}"
  rc=$?
  log "Befehl rc=$rc"
  if [ "$rc" -ne 0 ]; then
    sag "$(t "Der Befehl ist gescheitert (Rückgabewert $rc)." "The command failed (exit code $rc).")"
    return 0
  fi
  sag "$(t "Die Pakete sind installiert. install.sh beginnt noch einmal von vorn." "The packages are installed. install.sh starts again from the beginning.")"
  log "Ende: Neustart nach dem Installieren der Pakete"
  exec env PATCHHAMSTER_PAKETE_GEHOLT=1 bash "$SKRIPT" "${AUFRUF[@]+"${AUFRUF[@]}"}"
}

# Die Installation ist nicht fertig geworden, ohne dass ein Systempaket fehlt
# (Rueckgabewert 4). Ein zweiter Lauf repariert, was er kann - etwa ein
# unvollstaendiges PySide6 -, darum zuerst dieser Rat (Bericht 514, S-7;
# Entscheid E6 des Auftraggebers, Aufgabe 522).
unvollstaendig() {
  sag "$(t "Die Installation ist unvollständig. Bitte bash install.sh noch einmal starten. Hilft das nicht, bitte das Protokoll an den Entwickler schicken:" "The installation is incomplete. Please run bash install.sh again. If that does not help, please send the log to the developer:") $PROTOKOLL"
}

# ---------------------------------------------------------------- Entfernen

entfernen() {
  local alles=$1 ja=$2
  abschnitt "$(t "Entfernen" "Removing")"
  if [ -f "$MARKE_DATEI" ]; then
    rm -rf -- "$PROGRAMM_DIR" && sag "$(t "entfernt:" "removed:") $PROGRAMM_DIR"
  elif [ -e "$PROGRAMM_DIR" ]; then
    sag "$(t "NICHT entfernt (nicht von install.sh angelegt):" "NOT removed (not created by install.sh):") $PROGRAMM_DIR"
  else
    sag "$(t "nicht vorhanden:" "not present:") $PROGRAMM_DIR"
  fi
  local f
  for f in "$STARTER" "$DESKTOP"; do
    if [ -f "$f" ] && grep -qF "$MARKE" "$f"; then
      rm -f -- "$f" && sag "$(t "entfernt:" "removed:") $f"
    elif [ -e "$f" ]; then
      sag "$(t "NICHT entfernt (nicht von install.sh angelegt):" "NOT removed (not created by install.sh):") $f"
    else
      sag "$(t "nicht vorhanden:" "not present:") $f"
    fi
  done
  if [ "$alles" != 1 ]; then
    sag "$(t "Index und Einstellungen bleiben:" "Index and settings are kept:") $INDEX_DIR, $CONF_DIR"
    return 0
  fi
  local vorhanden=()
  for f in "$INDEX_DIR" "$CONF_DIR"; do [ -e "$f" ] && vorhanden+=("$f"); done
  if [ ${#vorhanden[@]} -eq 0 ]; then
    sag "$(t "Index und Einstellungen: nicht vorhanden." "Index and settings: not present.")"
    return 0
  fi
  for f in "${vorhanden[@]}"; do sag "  $(du -sh -- "$f" 2>/dev/null | cut -f1)  $f"; done
  if [ "$ja" != 1 ]; then
    printf '%s ' "$(t "Diese Ordner mit Index und Einstellungen löschen? Tippe ja:" "Delete these folders with the index and settings? Type yes:")"
    local antwort=""
    read -r antwort || true
    log "Antwort: $antwort"
    case "$antwort" in ja|yes) ;; *) sag "$(t "Nichts davon gelöscht." "Nothing of it deleted.")"; return 6 ;; esac
  fi
  for f in "${vorhanden[@]}"; do rm -rf -- "$f" && sag "$(t "entfernt:" "removed:") $f"; done
  return 0
}

# ---------------------------------------------------------------- Aufruf

MODUS=installieren; ALLES=0; JA=0
for a in "$@"; do
  case "$a" in
    --entfernen|--remove) MODUS=entfernen ;;
    --alles|--all) ALLES=1 ;;
    --ja|--yes) JA=1 ;;
    -h|--help) sed -n '2,29p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) printf '%s %s\n' "$(t "Unbekannte Angabe:" "Unknown argument:")" "$a" >&2; exit 2 ;;
  esac
done
if [ "$ALLES" = 1 ] && [ "$MODUS" != entfernen ]; then
  printf '%s\n' "$(t "--alles gehört zu --entfernen." "--all goes with --remove.")" >&2; exit 2
fi

log "---- install.sh $* (Ordner $HIER, Benutzer $(id -un), HOME $HOME)"
log "System: $DIST_NAME (ID=$DIST_ID ID_LIKE=$DIST_LIKE VERSION_ID=$DIST_VERSION), Familie $FAMILIE, $(uname -srm)"

if [ "$MODUS" = entfernen ]; then
  entfernen "$ALLES" "$JA"; rc=$?
  log "Ende rc=$rc"; exit $rc
fi

# ---------------------------------------------------------------- Pruefen

abschnitt "$(t "Prüfen" "Checking") - $DIST_NAME"
[ "$(uname -m)" = x86_64 ] || sag "$(t "Achtung: nur auf x86_64 geprüft, hier" "Note: only checked on x86_64, here") $(uname -m)"

if [ ! -f "$HIER/pyproject.toml" ] || [ ! -d "$HIER/src/g1patchhamster" ]; then
  sag "$(t "pyproject.toml oder src/ fehlt neben install.sh - das Archiv ist nicht vollständig entpackt." "pyproject.toml or src/ is missing next to install.sh - the archive is not fully unpacked.")"
  exit 2
fi

# requires-python aus pyproject.toml, z. B. ">=3.11"
MIN=$(sed -n -E 's/^requires-python *= *"> *= *([0-9]+\.[0-9]+)".*/\1/p' "$HIER/pyproject.toml" | head -1)
MIN=${MIN:-3.11}
MIN_MAJOR=${MIN%%.*}; MIN_MINOR=${MIN#*.}
log "requires-python aus pyproject.toml: >=$MIN"

PY=""
for kandidat in ${PATCHHAMSTER_PYTHON:-} python3 python3.15 python3.14 python3.13 python3.12 python3.11; do
  command -v "$kandidat" >/dev/null 2>&1 || continue
  if "$kandidat" -c "import sys; sys.exit(0 if sys.version_info[:2] >= ($MIN_MAJOR, $MIN_MINOR) else 1)" 2>/dev/null; then
    PY=$(command -v "$kandidat"); break
  fi
  log "$kandidat: $("$kandidat" --version 2>&1) - zu alt"
done

if [ -z "$PY" ]; then
  case "$FAMILIE" in
    apt) fehlt "python3.$MIN_MINOR" "Python >= $MIN" ;;
    zypper) fehlt "python3$MIN_MINOR" "Python >= $MIN" ;;
    pacman) fehlt python "Python >= $MIN" ;;
    *) fehlt python3 "Python >= $MIN" ;;
  esac
else
  PYV=$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')
  PYV_KURZ=${PYV/./}
  sag "Python: $PY ($("$PY" --version 2>&1))"
  # Standardmodule, die das Programm oder pip brauchen und die manche
  # Distributionen in eigene Pakete legen.
  for modul in venv ensurepip sqlite3 ssl zlib gzip hashlib xml.etree.ElementTree; do
    if "$PY" -c "import $modul" >/dev/null 2>&1; then
      log "Python-Modul $modul: vorhanden"
      continue
    fi
    case "$FAMILIE:$modul" in
      apt:venv|apt:ensurepip)
        if [ "$PY" = "$(command -v python3)" ]; then fehlt python3-venv "$(t "Python-Modul $modul" "Python module $modul")"
        else fehlt "python$PYV-venv" "$(t "Python-Modul $modul" "Python module $modul")"; fi ;;
      apt:*) fehlt "libpython$PYV-stdlib" "$(t "Python-Modul $modul" "Python module $modul")" ;;
      dnf:*) fehlt python3-libs "$(t "Python-Modul $modul" "Python module $modul")" ;;
      zypper:*) fehlt "python$PYV_KURZ" "$(t "Python-Modul $modul" "Python module $modul")" ;;
      *) fehlt "python$PYV" "$(t "Python-Modul $modul" "Python module $modul")" ;;
    esac
  done
fi

# Systembibliotheken (vor dem Herunterladen, aus dem Cache des Laders)
LDCONFIG=$(command -v ldconfig || { [ -x /sbin/ldconfig ] && echo /sbin/ldconfig; } || { [ -x /usr/sbin/ldconfig ] && echo /usr/sbin/ldconfig; } || true)
SITZUNG=${XDG_SESSION_TYPE:-}
if [ -n "$LDCONFIG" ]; then
  # Nur die Namen der 64-Bit-Eintraege, je Zeile einer; verglichen wird der
  # ganze Name als fester Text (libstdc++ traegt Zeichen, die ein regulaerer
  # Ausdruck anders liest).
  CACHE=$("$LDCONFIG" -p 2>/dev/null | grep -F 'x86-64' | awk '{print $1}' || true)
  log "ldconfig: $LDCONFIG, $(printf '%s\n' "$CACHE" | grep -c .) Eintraege fuer x86-64"
  while IFS='|' read -r so deb arch gruppe; do
    [ -z "$so" ] && continue
    [ "$gruppe" = wayland ] && [ "$SITZUNG" != wayland ] && continue
    if printf '%s\n' "$CACHE" | grep -qxF -- "$so"; then
      log "Bibliothek $so: vorhanden"
    else
      fehlt "$(paket_fuer_bibliothek "$so" "$deb" "$arch")" "$(t "Bibliothek $so ($gruppe)" "Library $so ($gruppe)")"
    fi
  done <<< "$BIBLIOTHEKEN"
else
  sag "$(t "ldconfig nicht gefunden - die Bibliotheken werden erst nach dem Installieren geprüft." "ldconfig not found - libraries are checked after installing.")"
fi

# venv anlegen (wiederholbar), nur wenn Python und venv da sind
venv_bereit=0
if [ -n "$PY" ] && "$PY" -c "import venv, ensurepip" >/dev/null 2>&1; then
  if [ -x "$VENV/bin/python" ] && [ "$("$VENV/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)" = "$PYV" ]; then
    log "venv vorhanden: $VENV (Python $PYV)"
    venv_bereit=1
  else
    if [ -e "$PROGRAMM_DIR" ] && [ ! -f "$MARKE_DATEI" ]; then
      sag "$(t "Der Ordner besteht schon und ist nicht von install.sh:" "The folder already exists and was not created by install.sh:") $PROGRAMM_DIR"
      exit 6
    fi
    [ -f "$MARKE_DATEI" ] && rm -rf -- "$VENV"
    mkdir -p "$PROGRAMM_DIR" && printf '%s\n' "$MARKE" > "$MARKE_DATEI"
    sag "$(t "lege venv an:" "creating venv:") $VENV"
    if "$PY" -m venv "$VENV" >> "$PROTOKOLL" 2>&1; then
      venv_bereit=1
    else
      sag "$(t "venv anlegen gescheitert (Ausgabe im Protokoll)." "creating the venv failed (output in the log).")"
      case "$FAMILIE" in apt) fehlt python3-venv "python3 -m venv" ;; *) fehlt "python$PYV" "python3 -m venv" ;; esac
    fi
  fi
fi

# Der Zwischenspeicher von pip liegt im Programmordner, nicht in ~/.cache/pip:
# --entfernen nimmt ihn so mit, und ein zweiter Durchgang nach einem Abbruch
# laedt nicht neu. Nach einer erfolgreichen Installation loescht das Skript
# ihn (Abschnitt "Fertig").
export PIP_CACHE_DIR="$PROGRAMM_DIR/pip-cache"

# Mitgelieferte Raeder von python-rtmidi (fuer Python 3.13 und 3.14): pip sieht
# sie neben PyPI, die Vorpruefung unten ebenso. PIP_PREFER_BINARY, damit pip
# ein mitgeliefertes Rad nicht gegen ein neueres Quellpaket von PyPI tauscht -
# das muesste wieder uebersetzt werden, und die Vorpruefung haette den
# Uebersetzer nicht verlangt.
if [ -d "$HIER/raeder" ]; then
  export PIP_FIND_LINKS="$HIER/raeder" PIP_PREFER_BINARY=1
  log "mitgelieferte Raeder: $HIER/raeder ($(cd "$HIER/raeder" && ls | tr '\n' ' '))"
fi

bauwerkzeuge_pruefen() {  # was das Uebersetzen von python-rtmidi braucht
  command -v c++ >/dev/null 2>&1 || command -v g++ >/dev/null 2>&1 || \
    case "$FAMILIE" in apt) fehlt g++ "$(t "C++-Übersetzer" "C++ compiler")" ;; pacman) fehlt gcc "$(t "C++-Übersetzer" "C++ compiler")" ;; *) fehlt gcc-c++ "$(t "C++-Übersetzer" "C++ compiler")" ;; esac
  INC=$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["include"])')
  [ -f "$INC/Python.h" ] || \
    case "$FAMILIE" in
      apt) if [ "$PY" = "$(command -v python3)" ]; then fehlt python3-dev "Python.h"; else fehlt "python$PYV-dev" "Python.h"; fi ;;
      dnf|zypper) fehlt "pkgconfig(python-$PYV)" "Python.h" ;;
      *) fehlt "python$PYV-dev" "Python.h" ;;
    esac
  if command -v pkg-config >/dev/null 2>&1; then
    pkg-config --exists alsa || \
      case "$FAMILIE" in apt) fehlt libasound2-dev "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; dnf|zypper) fehlt "pkgconfig(alsa)" "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; pacman) fehlt alsa-lib "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; *) fehlt alsa-dev "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; esac
  else
    case "$FAMILIE" in pacman) fehlt pkgconf "pkg-config" ;; *) fehlt pkg-config "pkg-config" ;; esac
    [ -f /usr/include/alsa/asoundlib.h ] || \
      case "$FAMILIE" in apt) fehlt libasound2-dev "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; dnf|zypper) fehlt "pkgconfig(alsa)" "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; *) fehlt alsa-lib "$(t "ALSA-Kopfdateien" "ALSA header files")" ;; esac
  fi
}

# python-rtmidi: gibt es ein fertiges Rad fuer dieses Python? Sonst wird es
# uebersetzt, und dafuer braucht es Uebersetzer, Python-Kopfdateien,
# pkg-config und die ALSA-Kopfdateien.
if [ "$venv_bereit" = 1 ]; then
  RAD_DIR=$(mktemp -d)
  if "$VENV/bin/python" -m pip download --disable-pip-version-check --no-deps --only-binary=:all: \
       -d "$RAD_DIR" 'python-rtmidi>=1.5' >> "$PROTOKOLL" 2>&1; then
    log "python-rtmidi: fertiges Rad fuer Python $PYV vorhanden ($(ls "$RAD_DIR"))"
  else
    sag "$(t "python-rtmidi: kein fertiges Rad für Python $PYV - es wird übersetzt." "python-rtmidi: no ready-made wheel for Python $PYV - it will be compiled.")"
    # Nur fragen, ob PyPI erreichbar ist: ein `pip download --no-binary`
    # bereitete die Metadaten vor und installierte dafuer die Bauabhaengigkeiten -
    # gemessen rund drei Minuten, bevor die Meldung kam (Aufgabe 506, D).
    if ! "$VENV/bin/python" -m pip index versions --disable-pip-version-check \
         python-rtmidi >> "$PROTOKOLL" 2>&1; then
      sag "$(t "pip konnte nichts herunterladen - besteht eine Netzverbindung? (Ausgabe im Protokoll)" "pip could not download anything - is there a network connection? (output in the log)")"
      rm -rf -- "$RAD_DIR"; log "Ende rc=5"; exit 5
    fi
    bauwerkzeuge_pruefen
  fi
  rm -rf -- "$RAD_DIR"
elif [ -n "$PY" ] && [ "${PYV#*.}" -ge 13 ]; then
  # Ohne venv laesst sich pip nicht fragen. Damit nicht erst eine zweite
  # Runde nach dem Uebersetzer fragt: am 2026-10-20 gab es fertige Raeder von
  # python-rtmidi 1.5.8 fuer Python 3.11 und 3.12, fuer 3.13 und 3.14 keines
  # (Aufgabe 506, B1; aeltere Fassungen nicht gefragt) - ausser den
  # mitgelieferten unter raeder/.
  mitgeliefert=("$HIER"/raeder/python_rtmidi-*-cp"$PYV_KURZ"-cp"$PYV_KURZ"-*x86_64.whl)
  if [ "$(uname -m)" = x86_64 ] && [ -f "${mitgeliefert[0]}" ]; then
    log "keine venv - python-rtmidi fuer Python $PYV: mitgeliefertes Rad $(basename "${mitgeliefert[0]}")"
  else
    log "keine venv - python-rtmidi fuer Python $PYV nach dem Stand vom 2026-10-20 ohne fertiges Rad"
    bauwerkzeuge_pruefen
  fi
fi

if [ ${#FEHLT_PAKETE[@]} -gt 0 ]; then
  abschnitt "$(t "Es fehlt etwas" "Something is missing")"
  for g in "${FEHLT_GRUENDE[@]}"; do sag "  - $g"; done
  sag ""
  sag "$(t "Bitte installieren mit:" "Please install with:")"
  sag "  $(befehl_fuer "${FEHLT_PAKETE[@]}")"
  sag ""
  pakete_anbieten
  sag "$(t "Danach dieses Skript noch einmal starten: bash install.sh" "Then run this script again: bash install.sh")"
  if [ -n "${PATCHHAMSTER_FEHLT_DATEI:-}" ]; then
    { for p in "${FEHLT_PAKETE[@]}"; do printf 'paket\t%s\n' "$p"; done
      for g in "${FEHLT_GRUENDE[@]}"; do printf 'grund\t%s\n' "$g"; done
      printf 'befehl\t%s\n' "$(befehl_fuer "${FEHLT_PAKETE[@]}")"; } > "$PATCHHAMSTER_FEHLT_DATEI"
  fi
  log "Ende rc=3"; exit 3
fi
[ -n "${PATCHHAMSTER_FEHLT_DATEI:-}" ] && : > "$PATCHHAMSTER_FEHLT_DATEI"

# ---------------------------------------------------------------- Installieren

abschnitt "$(t "Installieren (lädt PySide6 und python-rtmidi, rund 90 MB)" "Installing (downloads PySide6 and python-rtmidi, about 90 MB)")"
SITE=$("$VENV/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
verschlanken() { "$VENV/bin/python" -I -c "$VERSCHLANKEN_PY" "$1" "$SITE" 2>&1; }
# pip stellt geloeschte Dateien nicht wieder her und merkt nicht, dass sie
# fehlen (Bericht 507, B-6). Fehlt in einer schon installierten Fassung eine
# Datei, die das Muster nicht loescht - nach einem aelteren, weiteren Muster
# oder von Hand -, kommt PySide6-Essentials weg; pip install unten bringt es
# dann als Abhaengigkeit neu, wie bei einem ersten Lauf. Eine andere Fassung
# bringt pip install ohnehin vollstaendig.
aus=$(verschlanken vollstaendig); rc=$?
log "$aus"
if [ "$rc" -eq 1 ]; then
  sag "$(t "PySide6-Essentials ist unvollständig (Liste im Protokoll) - wird neu installiert." "PySide6-Essentials is incomplete (list in the log) - reinstalling it.")"
  if ! "$VENV/bin/python" -m pip uninstall --disable-pip-version-check -y PySide6-Essentials >> "$PROTOKOLL" 2>&1; then
    sag "$(t "pip uninstall gescheitert. Einzelheiten im Protokoll:" "pip uninstall failed. Details in the log:") $PROTOKOLL"
    log "Ende rc=5"; exit 5
  fi
fi
t0=$(date +%s)
"$VENV/bin/python" -m pip install --disable-pip-version-check --upgrade "$HIER[midi]" 2>&1 | tee -a "$PROTOKOLL"
rc=${PIPESTATUS[0]}
log "pip install rc=$rc nach $(( $(date +%s) - t0 )) s"
if [ "$rc" -ne 0 ]; then
  sag "$(t "pip install gescheitert (rc $rc). Häufigste Ursache: keine Netzverbindung. Einzelheiten im Protokoll:" "pip install failed (rc $rc). Most common cause: no network connection. Details in the log:") $PROTOKOLL"
  log "Ende rc=5"; exit 5
fi

# ---------------------------------------------------------------- Verschlanken

abschnitt "$(t "Verschlanken" "Slimming down")"
aus=$(verschlanken pruefen); rc=$?
log "$aus"
if [ "$rc" -eq 1 ]; then
  sag "$(t "Verschlanken abgebrochen: das Muster würde Dateien löschen, die bleiben müssen (Liste im Protokoll). Nichts gelöscht. Bitte das Protokoll an den Entwickler schicken:" "Slimming stopped: the pattern would delete files that must stay (list in the log). Nothing was deleted. Please send the log to the developer:") $PROTOKOLL"
  log "Ende rc=7"; exit 7
elif [ "$rc" -ne 0 ]; then
  sag "$(t "PySide6 nicht gefunden (Ausgabe im Protokoll)." "PySide6 not found (output in the log).")"
  unvollstaendig
  log "Ende rc=4"; exit 4
fi
aus=$(verschlanken anwenden); rc=$?
jetzt=$(date '+%F %T')
summe=""
while IFS= read -r z; do
  printf '%s %s\n' "$jetzt" "$z" >> "$PROTOKOLL"
  case "$z" in "  summe "*) summe=${z#"  summe "} ;; "  "*) ;; *) printf '%s\n' "$z" ;; esac
done <<< "$aus"
if [ "$rc" -ne 0 ]; then
  sag "$(t "Verschlanken gescheitert (Ausgabe im Protokoll)." "Slimming failed (output in the log).")"
  unvollstaendig
  log "Ende rc=4"; exit 4
fi
# Bis Aufgabe 525 kam dieser Satz deutsch aus dem Python oben, auch in einer
# englischen Sitzung (Aufgabentext 525, C4).
if [ -n "$summe" ]; then
  read -r fassung d1 d1mb d2 d2mb <<< "$summe"
  sag "PySide6-Essentials $fassung: $(t "gelöscht D1 $d1 Dateien ($d1mb MB), D2 $d2 Dateien ($d2mb MB)" "deleted D1 $d1 files ($d1mb MB), D2 $d2 files ($d2mb MB)")"
fi

# ---------------------------------------------------------------- Pruefen nach dem Installieren

abschnitt "$(t "Prüfen nach dem Installieren" "Checking the installation")"
pruef_fehler=0
# Die Haken der Liste sind ein SVG (ui/theme.py): ohne libqsvg und libQt6Svg
# bleiben die Kaestchen leer, ohne Fehlermeldung (Bericht 507, B-1).
for muster in "$SITE"/PySide6/Qt/plugins/imageformats/libqsvg.so "$SITE"/PySide6/Qt/lib/libQt6Svg.so*; do
  if [ ! -f "$muster" ]; then
    sag "$(t "Datei fehlt:" "File missing:") ${muster#"$SITE"/}"; pruef_fehler=1
  fi
done
PRUEF_LIBS=("$SITE"/PySide6/QtCore.abi3.so "$SITE"/PySide6/QtGui.abi3.so "$SITE"/PySide6/QtWidgets.abi3.so
            "$SITE"/PySide6/Qt/plugins/platforms/libqxcb.so "$SITE"/PySide6/Qt/plugins/imageformats/libqsvg.so
            "$SITE"/rtmidi/_rtmidi*.so)
[ "$SITZUNG" = wayland ] && PRUEF_LIBS+=("$SITE"/PySide6/Qt/plugins/platforms/libqwayland.so)
NICHT_GEFUNDEN=$(for so in "${PRUEF_LIBS[@]}"; do
                   [ -f "$so" ] && ldd "$so" 2>/dev/null | sed -n -E 's/^[[:space:]]*([^[:space:]]+) => not found.*/\1/p'
                 done | sort -u)
log "ldd ueber ${#PRUEF_LIBS[@]} Bibliotheken: nicht gefunden: ${NICHT_GEFUNDEN:-keine}"
for so in $NICHT_GEFUNDEN; do
  case "$so" in
    # Bibliotheken von PySide6 selbst: kein Systempaket, die Installation ist unvollstaendig
    libQt6*|libicu*|libpyside6*|libshiboken6*)
      sag "$(t "Bibliothek der Installation fehlt:" "Library of the installation missing:") $so"; pruef_fehler=1 ;;
    *) fehlt "$(bibliothek_paket "$so")" "$(t "Bibliothek $so (ldd: not found)" "Library $so (ldd: not found)")" ;;
  esac
done
if aus=$(QT_QPA_PLATFORM=offscreen "$VENV/bin/python" -c \
     'import PySide6; from PySide6.QtWidgets import QApplication; a = QApplication([]); print("PySide6", PySide6.__version__)' 2>&1); then
  log "$aus"; sag "$(tail -1 <<< "$aus")"
else
  log "$aus"
  sag "$(t "PySide6 lässt sich nicht laden (Ausgabe im Protokoll)." "PySide6 cannot be loaded (output in the log).")"; pruef_fehler=1
fi
if aus=$("$VENV/bin/python" -c 'import rtmidi, sys; a = rtmidi.get_compiled_api(); print("python-rtmidi", rtmidi.__version__, "APIs", a); sys.exit(0 if rtmidi.API_LINUX_ALSA in a else 7)' 2>&1); then
  log "$aus"; sag "$(tail -1 <<< "$aus")"
else
  log "$aus"
  sag "$(t "python-rtmidi lässt sich nicht laden oder ist ohne ALSA gebaut (Ausgabe im Protokoll)." "python-rtmidi cannot be loaded or was built without ALSA (output in the log).")"; pruef_fehler=1
fi
"$VENV/bin/g1patchhamster-gui" --help > /dev/null 2>> "$PROTOKOLL" || { sag "g1patchhamster-gui --help: $(t "gescheitert" "failed")"; pruef_fehler=1; }

if [ ${#FEHLT_PAKETE[@]} -gt 0 ]; then
  abschnitt "$(t "Es fehlt etwas" "Something is missing")"
  for g in "${FEHLT_GRUENDE[@]}"; do sag "  - $g"; done
  sag "$(t "Bitte installieren mit:" "Please install with:")"
  sag "  $(befehl_fuer "${FEHLT_PAKETE[@]}")"
  pakete_anbieten
  sag "$(t "Danach dieses Skript noch einmal starten: bash install.sh" "Then run this script again: bash install.sh")"
  if [ -n "${PATCHHAMSTER_FEHLT_DATEI:-}" ]; then
    { for p in "${FEHLT_PAKETE[@]}"; do printf 'paket\t%s\n' "$p"; done
      for g in "${FEHLT_GRUENDE[@]}"; do printf 'grund\t%s\n' "$g"; done
      printf 'befehl\t%s\n' "$(befehl_fuer "${FEHLT_PAKETE[@]}")"; } > "$PATCHHAMSTER_FEHLT_DATEI"
  fi
  log "Ende rc=3"; exit 3
fi
if [ "$pruef_fehler" -ne 0 ]; then
  unvollstaendig
  log "Ende rc=4"; exit 4
fi

# ---------------------------------------------------------------- Starter und Menueeintrag

abschnitt "$(t "Starter und Menüeintrag" "Launcher and menu entry")"
mkdir -p "$(dirname "$STARTER")" "$(dirname "$DESKTOP")"
if [ -e "$STARTER" ] && ! grep -qF "$MARKE" "$STARTER"; then
  sag "$(t "NICHT überschrieben (nicht von install.sh):" "NOT overwritten (not created by install.sh):") $STARTER"
else
  printf '#!/usr/bin/env bash\n%s\nexec "%s" "$@"\n' "$MARKE" "$VENV/bin/g1patchhamster-gui" > "$STARTER"
  chmod 755 "$STARTER"
  sag "$(t "Starter:" "Launcher:") $STARTER"
fi
ICON="$SITE/g1patchhamster/ui/assets/icon/icon-256.png"
# Damit Dock und Fensterliste das laufende Fenster diesem Eintrag zuordnen
# (Aufgabe 524): unter Wayland ueber die app_id - das Fenster setzt sie auf
# den Namen dieser Datei ohne .desktop (cli/gui.DESKTOP_FILE_NAME) -, unter
# X11 ueber WM_CLASS, deren Klasse Qt aus dem Anwendungsnamen nimmt
# (ui/settings.APPLICATION, gemessen mit xprop: "g1patchhamster").
if [ -e "$DESKTOP" ] && ! grep -qF "$MARKE" "$DESKTOP"; then
  sag "$(t "NICHT überschrieben (nicht von install.sh):" "NOT overwritten (not created by install.sh):") $DESKTOP"
else
  printf '[Desktop Entry]\n%s\nType=Application\nName=PatchHamster\nComment=%s\nExec=%s\nIcon=%s\nTerminal=false\nStartupWMClass=g1patchhamster\nCategories=AudioVideo;Audio;Music;\n' \
    "$MARKE" "Clavia Nord Modular G1 patch archive" "$STARTER" "$ICON" > "$DESKTOP"
  sag "$(t "Menüeintrag:" "Menu entry:") $DESKTOP"
fi

# Erst jetzt, nach bestandener Pruefung: bei einem Abbruch bleibt der
# Zwischenspeicher, und der naechste Durchgang laedt nicht neu.
if [ -d "$PIP_CACHE_DIR" ]; then
  groesse=$(du -sb -- "$PIP_CACHE_DIR" 2>/dev/null | cut -f1)
  rm -rf -- "$PIP_CACHE_DIR" && sag "$(t "Zwischenspeicher von pip gelöscht" "pip cache deleted") ($(( ${groesse:-0} / 1000000 )) MB): $PIP_CACHE_DIR"
fi

abschnitt "$(t "Fertig" "Done")"
sag "$(t "Starten: im Anwendungsmenü PatchHamster, oder im Terminal:" "Start: PatchHamster in the applications menu, or in a terminal:") $STARTER"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) sag "$(t "Hinweis: ~/.local/bin steht nicht im Suchpfad; der Befehl patchhamster geht darum erst nach dem nächsten Anmelden, oder mit dem vollen Pfad oben." "Note: ~/.local/bin is not on your PATH; the command patchhamster works after the next login, or with the full path above.")" ;;
esac
sag "$(t "Entfernen: bash install.sh --entfernen" "Remove: bash install.sh --remove")"
sag "$(t "Protokoll:" "Log:") $PROTOKOLL"
log "Ende rc=0"
exit 0
