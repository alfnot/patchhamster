#!/usr/bin/env bash
# Friert PatchHamster mit pyinstaller als Ordner ein (Aufgabe 654).
# Nimmt die Bau-venv build/einfrieren/venv (pyinstaller 6.22.3, das Projekt
# mit dem Extra midi; angelegt nach packaging/einfrieren/ANLEITUNG.md)
# und baut nach build/einfrieren/dist/PatchHamster; Zwischendateien unter
# build/einfrieren/arbeit. Beides gitignoriert.
# Gebaut und gemessen unter Linux. Unter macOS baut die Spec zusaetzlich
# dist/PatchHamster.app; aus ihr macht dieses Skript nach der Pruefung das
# .dmg (Aufgabe 670, Entscheide zu Bericht 669, F-3 und F-4). Unter Windows
# (Git Bash, Entscheide D-95 und D-111) macht es nach der Pruefung aus dem
# Ordner mit Inno Setup 7 den Installer (Aufgabe 696) - geschrieben unter
# Linux, unter Windows noch nicht gefahren. Nach dem Bau drei Pruefungen:
# kein Pfad des Baurechners (Aufgabe 666), die Lizenztexte (Aufgabe 679) und
# unter Windows keine DLL der Microsoft-Laufzeit (Entscheid D-96). Unter
# Windows gibt es dem Installer die Mindestfassung der Laufzeit mit, die die
# Spec ermittelt (Aufgabe 698). Vor dem Bau die Pruefung Version = Tag,
# standardmaessig streng; ein Probebau nur mit PATCHHAMSTER_PROBEBAU=1
# (Aufgabe 739).
set -eu
WURZEL=$(cd "$(dirname "$0")/../.." && pwd)
VENV=${PATCHHAMSTER_BAU_VENV:-$WURZEL/build/einfrieren/venv}
FASSUNG=6.22.3
# Windows nach uname: Git Bash (MSYS2) sagt MINGW64_NT-..., MSYS_NT-...
case $(uname -s) in
    MINGW*|MSYS*|CYGWIN*) WINDOWS=ja ;;
    *) WINDOWS= ;;
esac
# Das Python der Bau-venv: unter Linux und macOS bin/python, in einer
# Windows-venv Scripts/python.exe (Bericht 689, F-3 (a)).
if [ -x "$VENV/bin/python" ]; then
    PY=$VENV/bin/python
elif [ -n "$WINDOWS" ] && [ -x "$VENV/Scripts/python.exe" ]; then
    PY=$VENV/Scripts/python.exe
else
    echo "keine Bau-venv: $VENV" >&2
    exit 1
fi
# Pfade fuer Programme von Windows (Python, ISCC.exe): unter Git Bash mit
# cygpath in die Form C:\... (-w) oder C:/... (-m); ohne cygpath (Linux,
# macOS) unveraendert.
windows_pfad() {  # windows_pfad -w|-m <pfad>
    if [ -n "$WINDOWS" ] && command -v cygpath >/dev/null 2>&1; then
        cygpath "$1" "$2"
    else
        printf '%s\n' "$2"
    fi
}
HAT=$("$PY" -m PyInstaller --version)
test "$HAT" = "$FASSUNG" || { echo "pyinstaller $HAT, erwartet $FASSUNG" >&2; exit 1; }
# Version = Tag (Aufgabe 739; D-307 mit Bericht 736, F-3 (a)): vor dem Bau,
# ehe etwas geschrieben wird, standardmaessig streng -
#   - der Baum ist sauber (keine verfolgte Datei geaendert; die Spec nimmt
#     den Code aus src/ des Baums, Bericht 736 B-4) und hat keine
#     unverfolgte Datei unter src/ und packaging/einfrieren/lizenzen/
#     (Aufgabe 742),
#   - HEAD traegt den Tag v<Version>, die Version aus pyproject.toml
#     (Abschnitt [project]),
#   - die Bau-venv traegt g1patchhamster in dieser Version (geholt ueber
#     $PY, auf jeder Plattform gleich; Bericht 736 B-11).
# Sonst Rueckgabewert 1: kein Bau, kein .dmg, kein Installer. Nur mit
# PATCHHAMSTER_PROBEBAU=1 (genau 1) ein Probebau ohne diese Pruefung; er
# sagt es in der ersten Zeile (stdout) und der letzten (stderr) und ist
# nicht zum Weitergeben.
PROBEBAU_ZEILE="Probebau - nicht zum Weitergeben"
if [ "${PATCHHAMSTER_PROBEBAU:-}" = 1 ]; then
    echo "$PROBEBAU_ZEILE (PATCHHAMSTER_PROBEBAU=1: ohne die Pruefung von Version und Tag)"
    # Die letzte Zeile, auch nach einem Abbruch: auf stderr, beim Ende des
    # Skripts - die Ausgabe nach stdout endet weiter mit dem Paket.
    trap 'echo "$PROBEBAU_ZEILE" >&2' EXIT
else
    stopp() {
        echo "Version = Tag: $* - es wird nicht gebaut (ein Probebau nur mit PATCHHAMSTER_PROBEBAU=1)" >&2
        exit 1
    }
    command -v git >/dev/null 2>&1 || stopp "kein git"
    KOPF=$(git -C "$WURZEL" rev-parse -q --verify 'HEAD^{commit}' 2>/dev/null) \
        || stopp "$WURZEL ist kein git-Baum mit einem Commit"
    AENDERUNGEN=$(git -C "$WURZEL" status --porcelain --untracked-files=no) || stopp "git status ging nicht"
    if [ -n "$AENDERUNGEN" ]; then
        printf '%s\n' "$AENDERUNGEN" >&2
        stopp "der Baum ist nicht sauber (verfolgte Dateien geaendert, oben genannt)"
    fi
    # Keine unverfolgte Datei in den Ordnern, die die Spec ohne git liest:
    # src/ (die Muster von PACKAGE_DATA) und packaging/einfrieren/lizenzen/
    # (_license_datas) - sie kaemen sonst ins Paket (Bericht 741 B-2, B-10;
    # Entscheid 741 F-1 (a)). Gitignorierte Dateien zeigt der Aufruf nicht.
    UNVERFOLGT=$(git -C "$WURZEL" status --porcelain --untracked-files=all -- src packaging/einfrieren/lizenzen) || stopp "git status ging nicht"
    if [ -n "$UNVERFOLGT" ]; then
        printf '%s\n' "$UNVERFOLGT" >&2
        stopp "unverfolgte Dateien unter src oder packaging/einfrieren/lizenzen (oben genannt) - sie kaemen ins Paket"
    fi
    VERSION_PYPROJECT=$(awk '
        /^\[/ { im_projekt = ($0 ~ /^\[project\][ \t\r]*$/) }
        im_projekt && /^version[ \t]*=/ { sub(/^version[ \t]*=[ \t]*"/, ""); sub(/".*/, ""); print; exit }
    ' "$WURZEL/pyproject.toml" 2>/dev/null) || VERSION_PYPROJECT=
    test -n "$VERSION_PYPROJECT" || stopp "keine Version in pyproject.toml (Abschnitt [project])"
    TAG=v$VERSION_PYPROJECT
    TAG_COMMIT=$(git -C "$WURZEL" rev-parse -q --verify "refs/tags/$TAG^{commit}") \
        || stopp "es gibt keinen Tag $TAG (Version $VERSION_PYPROJECT aus pyproject.toml)"
    test "$TAG_COMMIT" = "$KOPF" || stopp "der Tag $TAG liegt nicht auf HEAD"
    VERSION_VENV=$("$PY" -c 'from importlib.metadata import version; print(version("g1patchhamster"))') \
        || stopp "die Version von g1patchhamster in der Bau-venv war nicht zu lesen"
    VERSION_VENV=${VERSION_VENV%$'\r'}
    test "$VERSION_VENV" = "$VERSION_PYPROJECT" \
        || stopp "die Bau-venv traegt g1patchhamster $VERSION_VENV, pyproject.toml und der Tag $TAG sagen $VERSION_PYPROJECT - die Bau-venv neu anlegen (ANLEITUNG.md)"
    echo "Version = Tag: $TAG auf HEAD ($(git -C "$WURZEL" rev-parse --short HEAD)), Baum sauber, Bau-venv $VERSION_VENV"
fi
if [ -n "$WINDOWS" ]; then
    # Ein Installer aus einem frueheren Bau soll nicht fuer diesen gelten:
    # er geht weg, bevor gebaut wird (Bericht 689, B-3).
    rm -f "$WURZEL"/build/einfrieren/dist/PatchHamster-*-setup.exe
fi
# -P: das Arbeitsverzeichnis kommt nicht in den Suchpfad der Analyse.
"$PY" -P -m PyInstaller --noconfirm --clean \
    --workpath "$(windows_pfad -m "$WURZEL/build/einfrieren/arbeit")" \
    --distpath "$(windows_pfad -m "$WURZEL/build/einfrieren/dist")" \
    "$(windows_pfad -m "$WURZEL/packaging/einfrieren/PatchHamster.spec")"

# Pruefung nach dem Bau (Aufgabe 666): kein Pfad des Baurechners im Paket.
# Durchsucht wird der ganze Ordner dist/PatchHamster - der Inhalt jeder
# Datei (auch der Binaerdateien), die Namen und die Ziele der Verweise -,
# Gross/klein egal, nach
#   - dem Heimordner ($HOME), ganz; unter Windows auch in den Formen
#     C:\Users\Konto und C:/Users/Konto (cygpath), denn Git Bash sagt
#     /c/Users/Konto, Python schreibt C:\... (Bericht 689, B-2);
#   - dem Kontonamen (id -un, unter Windows ersatzweise USERNAME) als Teil
#     eines Pfads: /Konto/ oder \Konto\.
#     Nicht ohne Schraegstriche: der Name des Autors in METADATA kann den
#     Kontonamen enthalten.
# Gibt es dist/PatchHamster.app (nur unter macOS), wird sie ebenso geprueft
# - sie enthaelt Kopien, keine Verweise auf dist/PatchHamster -, danach der
# Ordner, aus dem das .dmg entsteht (Aufgabe 670).
# Bei einem Treffer: die Liste und Rueckgabewert 1; das Paket ist dann nicht
# zum Weitergeben, und es entsteht kein .dmg. Nicht durchsucht: der Inhalt
# gepackter Teile (das Archiv der Python-Module im Programm,
# base_library.zip). Unter macOS (bash 3.2, BSD-grep) erst mit Aufgabe 670
# gefahren; was sie dort tat, steht in deren Bericht.
PAKET=$WURZEL/build/einfrieren/dist/PatchHamster
APP=$WURZEL/build/einfrieren/dist/PatchHamster.app
DMG_ORDNER=$WURZEL/build/einfrieren/dmg
HEIM=${HOME:-}
HEIM=${HEIM%/}
KONTO=$(id -un 2>/dev/null) || KONTO=
if [ -z "$KONTO" ] && [ -n "$WINDOWS" ]; then KONTO=${USERNAME:-}; fi
case $HEIM in
    /?*) ;;
    *) echo "HOME ist kein absoluter Pfad - das Paket ist nicht geprueft" >&2; exit 1 ;;
esac
test -n "$KONTO" || { echo "kein Kontoname (id -un) - das Paket ist nicht geprueft" >&2; exit 1; }
# Die Formen des Heimordners, nach denen gesucht wird; unter Windows dazu
# C:\... und C:/..., wenn cygpath sie kennt.
HEIM_FORMEN=("$HEIM")
if [ -n "$WINDOWS" ]; then
    for form in -w -m; do
        anders=$(windows_pfad "$form" "$HEIM")
        if [ "$anders" != "$HEIM" ]; then HEIM_FORMEN+=("$anders"); fi
    done
fi
test -d "$PAKET" || { echo "kein Paket: $PAKET" >&2; exit 1; }

# Pruefung der Lizenztexte (Aufgabe 679, Entscheid F-4 (a) zu Bericht 678):
# jede Datei des Pakets gehoert zu einem Teil, und jeder Teil, der im Paket
# liegt, hat seine Texte. Die Liste Teil -> Muster -> Texte steht in
# lizenzen/liste.txt neben diesem Skript, die Form dort. Geprueft werden die
# Dateien (find -type f), nicht die Verweise und nicht der Inhalt gepackter
# Teile. Die Plattform: Windows nach uname, macOS, wenn es die .app gibt,
# sonst Linux. Unter macOS und Windows endet das Skript bei einer Luecke mit
# Rueckgabewert 1, vor dem .dmg; unter Linux meldet es sie nur - der
# Linux-Probebau ist kein Lieferweg (Bericht 678, S-7). Unter macOS und
# Windows erst mit deren Bau gefahren.
LISTE=$WURZEL/packaging/einfrieren/lizenzen/liste.txt
TAB=$(printf '\t')
case $(uname -s) in
    MINGW*|MSYS*|CYGWIN*) PLATTFORM=win32 ;;
    *) if [ -e "$APP" ]; then PLATTFORM=darwin; else PLATTFORM=linux; fi ;;
esac
LUECKEN=0

lizenzen() {  # lizenzen <paket> <datenordner>: zaehlt die Luecken nach LUECKEN
    local paket=$1 daten=$2 zuordnung art teil zahl texte text fehlt ohne=0
    if [ ! -f "$LISTE" ]; then
        echo "Lizenzen: keine Liste ($LISTE)"
        LUECKEN=$((LUECKEN + 1))
        return 0
    fi
    # Je Datei die erste Zeile der Liste, deren Muster passt (awk, ERE);
    # unter Windows auf den klein geschriebenen Pfad.
    zuordnung=$( (cd "$paket" && find . -type f | sed 's|^\./||') | LC_ALL=C sort | awk -F';' -v p="$PLATTFORM" '
        FNR == NR {
            if ($0 ~ /^#/ || $0 ~ /^[ \t]*$/) next
            if ($1 == p) { n++; teil[n] = $2; muster[n] = $3; texte[n] = $4 }
            next
        }
        {
            pfad = $0
            if (p == "win32") pfad = tolower(pfad)
            for (i = 1; i <= n; i++) if (pfad ~ muster[i]) { zahl[i]++; next }
            print "OHNE\t" $0
        }
        END { for (i = 1; i <= n; i++) print "TEIL\t" teil[i] "\t" (zahl[i] + 0) "\t" texte[i] }
    ' "$LISTE" -) || { echo "Lizenzen: die Zuordnung scheiterte" >&2; exit 1; }
    while IFS=$TAB read -r art teil zahl texte; do
        [ -n "$art" ] || continue
        if [ "$art" = OHNE ]; then
            echo "Lizenzen: keinem Teil zugeordnet: $teil"
            ohne=$((ohne + 1))
            continue
        fi
        if [ "$zahl" -eq 0 ]; then
            echo "Lizenzen: $teil: nicht im Paket"
            continue
        fi
        case $texte in
            -) echo "Lizenzen: $teil: $zahl Dateien, kein eigener Text noetig" ;;
            MELDUNG) echo "Lizenzen: $teil: $zahl Dateien ohne eigenen Text, als Gruppe gemeldet" ;;
            OFFEN)
                echo "Lizenzen: $teil: $zahl Dateien, Text fehlt (offen)"
                LUECKEN=$((LUECKEN + 1)) ;;
            *)
                # Die Texte als Woerter, ohne sie hier schon zu expandieren;
                # das Muster * erst unter dem Datenordner des Pakets.
                fehlt=
                set -f
                for text in $texte; do
                    set +f
                    set -- "$paket/$daten/"$text
                    set -f
                    [ -s "$1" ] || fehlt="$fehlt $text"
                done
                set +f
                if [ -n "$fehlt" ]; then
                    echo "Lizenzen: $teil: $zahl Dateien, Text fehlt:$fehlt"
                    LUECKEN=$((LUECKEN + 1))
                else
                    echo "Lizenzen: $teil: $zahl Dateien, Text da"
                fi ;;
        esac
    done <<EOF
$zuordnung
EOF
    LUECKEN=$((LUECKEN + ohne))
}

fundstellen() {  # fundstellen <ordner> <text>...: Pfade im Ordner mit einem der Texte
    local ordner=$1
    shift
    local muster=() text verweis
    for text in "$@"; do muster+=(-e "$text"); done
    cd "$ordner" || return 2
    grep -r -l -a -i -F "${muster[@]}" . || [ $? -eq 1 ] || return 2
    find . -print | sed 's|$|/|' | grep -i -F "${muster[@]}" | sed 's|/$| (Name)|' || true
    find . -type l -print | while IFS= read -r verweis; do
        if printf '/%s/\n' "$(readlink "$verweis")" | grep -q -i -F "${muster[@]}"; then
            echo "$verweis (Ziel des Verweises)"
        fi
    done
}

TREFFER=0
pruefe() {  # pruefe <ordner> <wessen>: zaehlt die Fundstellen nach TREFFER
    local ordner=$1 wessen=$2 art liste n
    for art in Heimordner Kontonamen; do
        if [ "$art" = Heimordner ]; then
            liste=$(fundstellen "$ordner" "${HEIM_FORMEN[@]}") || { echo "Pruefung auf den $art scheiterte" >&2; exit 1; }
        else
            liste=$(fundstellen "$ordner" "/$KONTO/" "\\$KONTO\\") || { echo "Pruefung auf den $art scheiterte" >&2; exit 1; }
        fi
        n=$(printf '%s' "$liste" | grep -c . || true)
        echo "Pruefung $wessen auf den $art: $n Treffer"
        if [ "$n" -gt 0 ]; then
            printf '%s\n' "$liste" | sed 's/^/    /'
            TREFFER=$((TREFFER + n))
        fi
    done
}

pruefe "$PAKET" "des Pakets"
if [ -e "$APP" ]; then
    pruefe "$APP" "der App"
    # Der Inhalt des .dmg (Entscheid D-8): die App, daneben die Lizenzdatei
    # und ein Verweis auf den Ordner der Programme. ditto behaelt Verweise
    # und die Signatur der App.
    rm -rf "$DMG_ORDNER"
    mkdir -p "$DMG_ORDNER"
    ditto "$APP" "$DMG_ORDNER/PatchHamster.app"
    cp "$WURZEL/LICENSE" "$DMG_ORDNER/LICENSE"
    # Die Lizenztexte auch neben die App (Entscheid F-3 Mac (a) zu Bericht
    # 678), als Kopie des Ordners in der App.
    if [ -d "$APP/Contents/Resources/THIRD-PARTY-LICENSES" ]; then
        cp -R "$APP/Contents/Resources/THIRD-PARTY-LICENSES" "$DMG_ORDNER/THIRD-PARTY-LICENSES"
    else
        echo "Lizenzen: kein Ordner THIRD-PARTY-LICENSES in der App - nichts neben die App gelegt"
        LUECKEN=$((LUECKEN + 1))
    fi
    ln -s /Applications "$DMG_ORDNER/Applications"
    pruefe "$DMG_ORDNER" "des Ordners fuer das .dmg"
fi
# Die Microsoft-Laufzeit (Entscheid D-96, Aufgabe 696): unter Windows gibt
# der Bau ihre DLLs nicht mit - die Spec nimmt sie aus dem, was pyinstaller
# sammelt; hier wird nachgesehen, dass keine im Paket liegt, gleich in
# welchem Ordner, Gross/klein egal. Jede Datei wird genannt; danach
# Rueckgabewert 1, ohne Installer. Eine Ausnahme, genau in dieser Form
# (Entscheid vom 2026-11-17 zu Bericht 696, F-2 (a)): die umbenannte
# _internal/supriya_midi.libs/msvcp140-<Pruefsumme>.dll, die das Rad von
# supriya-midi mitbringt (delvewheel) - supriya-midi laedt sie unter diesem
# Namen. Sie wird genannt und bleibt; jede andere umbenannte Kopie haelt an.
LAUFZEIT=0
if [ "$PLATTFORM" = win32 ]; then
    laufzeit=$( (cd "$PAKET" && find . -type f | sed 's|^\./||') | LC_ALL=C sort | awk '{
        name = tolower($0); sub(/.*\//, "", name)
        if (name ~ /^(msvcp140[^\/]*|vcruntime140[^\/]*|concrt140|vccorlib140|ucrtbase|api-ms-win-[^\/]*)\.dll$/) print
    }') || { echo "Pruefung auf die Microsoft-Laufzeit scheiterte" >&2; exit 1; }
    while IFS= read -r datei; do
        [ -n "$datei" ] || continue
        klein=$(printf '%s' "$datei" | tr '[:upper:]' '[:lower:]')
        if printf '%s\n' "$klein" | grep -q -E '^_internal/supriya_midi\.libs/msvcp140-[0-9a-f]+\.dll$'; then
            echo "Microsoft-Laufzeit: $datei bleibt (umbenannte Kopie aus dem Rad von supriya-midi, Entscheid vom 2026-11-17)"
            continue
        fi
        case $klein in
            */msvcp140-*|*/vcruntime140-*)
                echo "Microsoft-Laufzeit: $datei im Paket (umbenannte Kopie, nicht die aus supriya-midi; nicht zugelassen)" ;;
            *)
                echo "Microsoft-Laufzeit: $datei im Paket (nach D-96 nicht mitgeben)" ;;
        esac
        LAUFZEIT=$((LAUFZEIT + 1))
    done <<EOF
$laufzeit
EOF
    echo "Pruefung des Pakets auf die Microsoft-Laufzeit: $LAUFZEIT Dateien"
fi
if [ "$PLATTFORM" = darwin ]; then
    lizenzen "$APP" Contents/Resources
else
    lizenzen "$PAKET" _internal
fi
if [ "$TREFFER" -gt 0 ]; then
    echo "Das Paket traegt den Heimordner oder den Kontonamen des Bauenden ($TREFFER Treffer) - nicht weitergeben." >&2
    exit 1
fi
if [ "$LAUFZEIT" -gt 0 ]; then
    echo "Microsoft-Laufzeit: $LAUFZEIT Datei(en) im Paket - nach D-96 gibt der Bau sie nicht mit; es entsteht kein Installer." >&2
fi
if [ "$LUECKEN" -gt 0 ]; then
    if [ "$PLATTFORM" = linux ]; then
        echo "Lizenzen: $LUECKEN Luecke(n) - unter Linux nur gemeldet, das Linux-Paket ist kein Lieferweg"
    else
        echo "Lizenzen: $LUECKEN Luecke(n) - das Paket ist nicht zum Weitergeben, es entsteht kein .dmg." >&2
        exit 1
    fi
else
    echo "Lizenzen: jede Datei einem Teil zugeordnet, jeder Teil mit seinen Texten"
fi
if [ "$LAUFZEIT" -gt 0 ]; then
    exit 1
fi

if [ -e "$APP" ]; then
    # Das .dmg, erst nach einer Pruefung ohne Treffer. Nicht notarisiert
    # (Entscheid D-1); der Name traegt die Fassung des Programms.
    VERSION=$("$VENV/bin/python" -c 'from importlib.metadata import version; print(version("g1patchhamster"))')
    DMG=build/einfrieren/dist/PatchHamster-$VERSION.dmg
    hdiutil create -volname PatchHamster -srcfolder "$DMG_ORDNER" -ov -format UDZO "$WURZEL/$DMG"
    hdiutil verify "$WURZEL/$DMG"
    echo "Das .dmg: $DMG"
fi

if [ "$PLATTFORM" = win32 ]; then
    # Der Installer, erst nach den Pruefungen ohne Treffer, ohne Luecke und
    # ohne Microsoft-Laufzeit (Aufgabe 696; D-8, D-111): Inno Setup 7 mit
    # packaging/einfrieren/PatchHamster.iss. ISCC.exe aus PATCHHAMSTER_ISCC,
    # sonst am ersten dieser Orte, an dem es liegt - welcher Ort der
    # uebliche ist, ist nicht gemessen (Bericht 696): Programme, Programme
    # (x86), %LOCALAPPDATA%\Programs (Installation nur fuer ein Konto).
    # Das Symbol schreibt die Spec in den Arbeitsordner.
    VERSION=$("$PY" -c 'from importlib.metadata import version; print(version("g1patchhamster"))')
    SYMBOL=$WURZEL/build/einfrieren/arbeit/PatchHamster/PatchHamster.ico
    test -s "$SYMBOL" || { echo "kein Programmsymbol: $SYMBOL - es entsteht kein Installer" >&2; exit 1; }
    # Die Mindestfassung der Microsoft-Laufzeit (Aufgabe 698, Entscheid vom
    # 2026-11-18 zu Bericht 697, F-1 (b)): die hoechste Dateifassung der
    # DLLs der Laufzeit, die die Spec aus dem Paket genommen hat; die Spec
    # schreibt sie als a.b.c.d in den Arbeitsordner. Der Installer bietet
    # vc_redist.x64.exe an, wenn die Laufzeit fehlt oder aelter ist. Ohne
    # sie entsteht kein Installer.
    MINDEST_DATEI=$WURZEL/build/einfrieren/arbeit/PatchHamster/laufzeit-mindestfassung.txt
    MINDEST=
    if [ -f "$MINDEST_DATEI" ]; then
        IFS= read -r MINDEST < "$MINDEST_DATEI" || true
    fi
    MINDEST=${MINDEST%$'\r'}
    if ! [[ $MINDEST =~ ^([0-9]{1,5})\.([0-9]{1,5})\.([0-9]{1,5})\.([0-9]{1,5})$ ]]; then
        echo "keine Mindestfassung der Microsoft-Laufzeit in $MINDEST_DATEI ('$MINDEST') - es entsteht kein Installer" >&2
        exit 1
    fi
    LAUFZEIT_TEILE=("${BASH_REMATCH[@]:1}")
    echo "Mindestfassung der Microsoft-Laufzeit fuer den Installer: $MINDEST (die hoechste Fassung der herausgenommenen DLLs)"
    ISCC=${PATCHHAMSTER_ISCC:-}
    orte=()
    if [ -z "$ISCC" ]; then
        orte=("/c/Program Files/Inno Setup 7/ISCC.exe" "/c/Program Files (x86)/Inno Setup 7/ISCC.exe")
        if [ -n "${LOCALAPPDATA:-}" ] && command -v cygpath >/dev/null 2>&1; then
            orte+=("$(cygpath -u "$LOCALAPPDATA")/Programs/Inno Setup 7/ISCC.exe")
        fi
        for ort in "${orte[@]}"; do
            if [ -f "$ort" ]; then ISCC=$ort; break; fi
        done
    fi
    if [ -z "$ISCC" ] || [ ! -f "$ISCC" ]; then
        echo "kein ISCC.exe von Inno Setup 7 gefunden (PATCHHAMSTER_ISCC oder ${orte[*]}) - es entsteht kein Installer" >&2
        exit 1
    fi
    echo "Inno Setup: $ISCC"
    # Ohne die Umwandlung von Git Bash: die Schalter /D... sind keine Pfade.
    MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' "$ISCC" \
        "/DVersion=$VERSION" \
        "/DWurzel=$(windows_pfad -w "$WURZEL")" \
        "/DSymbol=$(windows_pfad -w "$SYMBOL")" \
        "/DLaufzeitMajor=${LAUFZEIT_TEILE[0]}" \
        "/DLaufzeitMinor=${LAUFZEIT_TEILE[1]}" \
        "/DLaufzeitBld=${LAUFZEIT_TEILE[2]}" \
        "/DLaufzeitRbld=${LAUFZEIT_TEILE[3]}" \
        "$(windows_pfad -w "$WURZEL/packaging/einfrieren/PatchHamster.iss")"
    SETUP=build/einfrieren/dist/PatchHamster-$VERSION-setup.exe
    test -s "$WURZEL/$SETUP" || { echo "kein Installer: $SETUP" >&2; exit 1; }
    echo "Der Installer: $SETUP"
fi
