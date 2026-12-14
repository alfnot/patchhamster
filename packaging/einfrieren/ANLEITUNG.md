# Building PatchHamster as a folder · PatchHamster als Ordner bauen

*English · Deutsch unten*

## English

This folder holds the build recipe that freezes PatchHamster with
pyinstaller into one folder: `PatchHamster.spec` and `bauen.sh`. This page
says how to set up the build venv it needs and how to build.

**Built and measured on Linux and on macOS (Apple Silicon).** For Windows
the recipe and the lines below are written but have not been built yet.
The parts for macOS and for Windows are further down.

**Requirements on Linux:**

- Linux on a 64-bit PC (x86_64), with `git`, `tar` and `bash`.
- Python 3 with the module `venv` (on Debian and Ubuntu the package
  `python3-venv`). **Measured with Python 3.14.9 and 3.14.10; other
  versions are not checked.**
- The source as a git clone. `bauen.sh` builds only a clean clone: if a
  tracked file is changed and not committed, or if an untracked file lies
  under `src/` or `packaging/einfrieren/lizenzen/`, it stops with return
  value 1 and nothing is built (section 2). A trial build with
  `PATCHHAMSTER_PROBEBAU=1` takes `src/` as it lies in the clone, changes
  that are not committed included.
- An internet connection while setting up the build venv (pypi.org and
  files.pythonhosted.org). The largest download is PySide6-Essentials,
  about 80 MB.
- For Python 3.14: python-rtmidi 1.5.8 has no ready-made package for it and
  is compiled from its source package. That needs a C++ compiler, the
  Python header files, `pkg-config` and the ALSA header files — the same
  packages `packaging/install.sh` names for this (on Debian and Ubuntu
  `g++`, `python3-dev`, `pkg-config`, `libasound2-dev`; on Arch `gcc`,
  `pkgconf`, `alsa-lib`).
- Disk space: about 270 MB for the build venv, 215 MB for the built folder
  and 12 MB for intermediate files, plus a copy of the commit.

### 1. The build venv

A venv of its own under `build/einfrieren/venv`, not the development venv.
The project goes into it as a wheel built from the last commit, not
editable, with the extra `midi`. pyinstaller is pinned to 6.22.3 (`bauen.sh`
checks it); all other packages are held to the versions that were measured,
except pip.

Start a new `bash` for this in the top folder of the clone and paste the
lines; `set -eu` ends this `bash` at the first error, and you are back in
your shell with the message:

```bash
set -eu
B=build/einfrieren
test ! -e "$B/venv"
python3 -VV
python3 -m venv "$B/venv"
"$B/venv/bin/python" -VV
mkdir "$B/quelle" "$B/rad"
git archive HEAD | tar -x -C "$B/quelle"
"$B/venv/bin/python" -m pip wheel --no-deps -w "$B/rad" "$B/quelle"
printf '%s\n' 'altgraph==0.17.5' 'packaging==26.3' 'pyinstaller-hooks-contrib==2026.9' \
    'PySide6-Essentials==6.11.1' 'python-rtmidi==1.5.8' 'setuptools==84.2.1' 'shiboken6==6.11.1' \
    > "$B/beschraenkung.txt"
"$B/venv/bin/python" -m pip install -c "$B/beschraenkung.txt" 'pyinstaller==6.22.3' "$(ls "$B"/rad/g1patchhamster-*.whl)[midi]"
"$B/venv/bin/python" -m pip freeze --all
"$B/venv/bin/pyinstaller" --version
```

`test ! -e` stops if there is already a build venv; remove it first,
together with the copy and the wheel from the last time
(`rm -r build/einfrieren/venv build/einfrieren/quelle build/einfrieren/rad`),
or choose another place for `B`. A new version in `pyproject.toml` needs a new build venv, too:
`bauen.sh` stops if the build venv has another version. The wheel
is built from a copy of the commit in `$B/quelle`, so that nothing is
written below `src/`.

`pip freeze --all` should show these versions (measured on 2026-11-08 and
2026-11-10). All are fixed except `pip`, which comes with Python and may be
newer for you:

```
altgraph==0.17.5
g1patchhamster @ file:///…/g1patchhamster-<version>-py3-none-any.whl#sha256=…
packaging==26.3
pip==26.2.2
pyinstaller==6.22.3
pyinstaller-hooks-contrib==2026.9
PySide6_Essentials==6.11.1
python-rtmidi==1.5.8
setuptools==84.2.1
shiboken6==6.11.1
```

and `pyinstaller --version` shows `6.22.3`.

Afterwards `build/einfrieren/quelle` is no longer needed. When the
dependencies in `pyproject.toml` change, make the build venv again.

### 2. Build

```bash
bash packaging/einfrieren/bauen.sh
```

Before it builds, `bauen.sh` checks that no tracked file of the clone is
changed and no untracked file lies under `src/` or
`packaging/einfrieren/lizenzen/`, that `HEAD` carries the tag
`v<version>` with the version of `pyproject.toml` and that the build venv
has that version, and otherwise
stops without building; under Linux, where the folder is not passed on, a
trial build is the usual case: `PATCHHAMSTER_PROBEBAU=1 bash
packaging/einfrieren/bauen.sh` skips that check, takes `src/` as it lies in
the clone and says “Probebau - nicht zum Weitergeben” first and last.

The program lands in `build/einfrieren/dist/PatchHamster/`, the
intermediate files in `build/einfrieren/arbeit/`; both are replaced on every
build. Start it with `build/einfrieren/dist/PatchHamster/PatchHamster`.
After the build, `bauen.sh` checks the whole folder for your home folder and
for your account name as part of a path; if it finds either, it stops with
an error and lists the files.

Then `bauen.sh` checks the licence texts: every file of the folder has to
belong to a part named in `packaging/einfrieren/lizenzen/liste.txt`, and
every part needs its texts in `_internal/THIRD-PARTY-LICENSES`. The result
is in the lines `Lizenzen: …`. Under Linux a gap is only reported; the
folder built on Linux is not a way of handing the program on.

A build venv in another place: give its path to `bauen.sh` in the variable
`PATCHHAMSTER_BAU_VENV`, for example
`PATCHHAMSTER_BAU_VENV=$PWD/other/venv bash packaging/einfrieren/bauen.sh`.

**Measured** on 2026-11-10 under CachyOS with Python 3.14.9: setting up
the build venv took 22 seconds, the build 7 seconds, with one warning
(`libtiff.so.5` not found, for Qt's TIFF image plugin; PatchHamster reads no
TIFF). The folder `build/einfrieren/dist/PatchHamster` has 332 files,
214 652 421 bytes. Since 2026-11-14 it also holds the licence texts:
measured on 2026-11-14 with Python 3.14.10, 337 files, 214 606 245 bytes,
every file assigned to a part and every part with its texts.

### macOS

On a Mac with Apple Silicon the same recipe builds, besides the folder,
the app `PatchHamster.app` and from it the disk image
`PatchHamster-<version>.dmg`. Built on 2026-11-11 under macOS 27.2 and, with
the lines below as written and with the licence texts, on 2026-11-14 under
macOS 27.2.1, each time in the account of an administrator; the package was
started in a standard account.

**Requirements on macOS:**

- A Mac with Apple Silicon (`arm64`); the package is built only for it.
  Measured under macOS 27.2 and 27.2.1.
- The Command Line Tools of Xcode, for `git` and `/usr/bin/python3`
  (`xcode-select --install`). `iconutil`, `hdiutil`, `ditto` and
  `codesign` come with macOS.
- The build in the account of an administrator, as measured; the lines ask
  for no password. Not in an account whose name occurs as part of a path
  inside the package: `bauen.sh` then stops (an account named `test` does,
  measured under Linux).
- An internet connection while setting up the build venv: pypi.org,
  files.pythonhosted.org, and github.com, from where `uv` fetches CPython.

### macOS 1. The build venv

A venv of its own under `build/einfrieren/venv`, with CPython 3.13.17 from
`uv` 0.13.5; `uv` itself goes into a small venv `build/einfrieren/boot`
made with the Python of the Command Line Tools. `uv` keeps its Python and
its cache under `build/einfrieren/`; pip keeps no cache. The project comes
in as a wheel built from the last commit, not editable, with the extra
`midi` — on macOS that is supriya-midi, not python-rtmidi. Qt is 6.12.0.
pyinstaller is pinned to 6.22.3; all other packages are held to the
versions that were measured, except pip — on macOS also `macholib`, which
pyinstaller needs there, and `typing_extensions`.

Start a new `/bin/bash` for this in the top folder of the clone (type
`/bin/bash` in Terminal) and paste the lines; `set -eu` ends this `bash`
at the first error, and you are back in your shell with the message:

```bash
set -eu
B=build/einfrieren
test ! -e "$B/venv"
test ! -e "$B/boot"
export PIP_NO_CACHE_DIR=1 UV_NO_CONFIG=1 UV_CACHE_DIR="$PWD/$B/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/$B/uv-python"
/usr/bin/python3 -VV
/usr/bin/python3 -m venv "$B/boot"
"$B/boot/bin/python" -m pip install 'uv==0.13.5'
"$B/boot/bin/uv" venv --seed --python 3.13.17 --managed-python "$B/venv"
"$B/venv/bin/python" -VV
mkdir "$B/quelle" "$B/rad"
git archive HEAD | tar -x -C "$B/quelle"
"$B/venv/bin/python" -m pip wheel --no-deps -w "$B/rad" "$B/quelle"
printf '%s\n' 'altgraph==0.17.5' 'macholib==1.16.4' 'packaging==26.3' 'pyinstaller-hooks-contrib==2026.9' \
    'PySide6-Essentials==6.12.0' 'setuptools==84.2.1' 'shiboken6==6.12.0' 'supriya-midi==26.10b4' \
    'typing_extensions==4.16.0' > "$B/beschraenkung.txt"
"$B/venv/bin/python" -m pip install -c "$B/beschraenkung.txt" 'pyinstaller==6.22.3' "$(ls "$B"/rad/g1patchhamster-*.whl)[midi]"
"$B/venv/bin/python" -m pip freeze --all
"$B/venv/bin/pyinstaller" --version
```

`test ! -e` stops if there is already a build venv or a `boot` venv;
remove them first, together with the copy and the wheel from the last time
(`rm -r build/einfrieren/venv build/einfrieren/boot build/einfrieren/quelle build/einfrieren/rad`).
A new version in `pyproject.toml` needs a new build venv, too:
`bauen.sh` stops if the build venv has another version.
Instead of `uv`, Python 3.13 from python.org can be used (its installer
asks for the password of an administrator): then the lines from
`/usr/bin/python3 -VV` to the `uv venv` line are replaced by
`/usr/local/bin/python3.13 -m venv "$B/venv"`. Not measured.

`pip freeze --all` should show these versions (measured on 2026-11-11 and
2026-11-14). All are fixed except `pip`, which comes with `uv` and may be
newer for you:

```
altgraph==0.17.5
g1patchhamster @ file:///…/g1patchhamster-<version>-py3-none-any.whl#sha256=…
macholib==1.16.4
packaging==26.3
pip==26.3
pyinstaller==6.22.3
pyinstaller-hooks-contrib==2026.9
PySide6_Essentials==6.12.0
setuptools==84.2.1
shiboken6==6.12.0
supriya-midi==26.10b4
typing_extensions==4.16.0
```

and `pyinstaller --version` shows `6.22.3`.

### macOS 2. Build

```bash
/bin/bash packaging/einfrieren/bauen.sh
```

Before it builds, `bauen.sh` checks that no tracked file of the clone is
changed and no untracked file lies under `src/` or
`packaging/einfrieren/lizenzen/`, that `HEAD` carries the tag
`v<version>` with the version of `pyproject.toml` and that the build venv
has that version — otherwise it
stops and makes no disk image; a trial build that is not passed on skips
that check with `PATCHHAMSTER_PROBEBAU=1 /bin/bash
packaging/einfrieren/bauen.sh`, takes `src/` as it lies in the clone,
changes that are not committed included, and says “Probebau - nicht zum
Weitergeben” first and last.

`/bin/bash` is the `bash` that comes with macOS (version 3.2). The app
lands in `build/einfrieren/dist/PatchHamster.app`, next to it the folder
`build/einfrieren/dist/PatchHamster`, and the disk image in
`build/einfrieren/dist/PatchHamster-<version>.dmg`. `bauen.sh` makes the icon
`PatchHamster.icns` with `iconutil` from the PNG files of the project,
checks the folder, the app and the folder for the disk image for your home
folder and your account name as part of a path, checks the licence texts
of the app (`Contents/Resources/THIRD-PARTY-LICENSES`), and only then makes
the disk image with `hdiutil`: the app, `LICENSE`, a copy of the folder
`THIRD-PARTY-LICENSES` and a link to `/Applications`. If a check finds
something, `bauen.sh` stops with an error and makes no disk image. The app
is signed ad hoc, not with a certificate of Apple, and not notarized; after
a download macOS warns on the first start (handbook, section 10.4).

**Measured** on 2026-11-14 under macOS 27.2.1 with the lines above:
setting up the build venv took 24 seconds, the build 31 seconds, without a
warning from pyinstaller (`hdiutil` says that `hdiutil create` is
deprecated). Every check without a hit; every file of the app assigned to a
part and every part with its texts. The app has 183 files, 9 of them licence
texts, which the signature covers; the disk image has 37 539 665 bytes. On
2026-11-11, before the licence texts: 44 seconds, 174 files,
37 109 702 bytes.

### Windows

On a PC with 64-bit Windows the same recipe builds, besides the folder,
the installer `PatchHamster-<version>-setup.exe` with Inno Setup 7. **Built
and run on 2026-11-18** on one PC with 64-bit Windows, with the lines
below: built, installed, started, connected to the G1, a patch sent,
uninstalled. **Not checked:** an account without administrator rights,
the Microsoft runtime installed from such an account (with an
administrator's password), and a download through a browser.

**Requirements on Windows:**

- Windows 10 or 11 on a 64-bit PC (x64).
- Python 3.14 from python.org, with the launcher `py`. Installed for your
  account only is enough. Other versions are not checked.
- Git for Windows with Git Bash. The build runs in Git Bash; Git Bash need
  not be on the `PATH`.
- Inno Setup 7, the 64-bit edition, from jrsoftware.org. Inno Setup 6 does
  not do: the script uses `SetupArchitecture`, which came with version 7.
  `bauen.sh` looks for `ISCC.exe` in `C:\Program Files\Inno Setup 7`,
  `C:\Program Files (x86)\Inno Setup 7` and
  `%LOCALAPPDATA%\Programs\Inno Setup 7`; if it is elsewhere, give its path
  in the variable `PATCHHAMSTER_ISCC`.
- The source as a git clone, made with
  `git -c core.autocrlf=false clone …`, so that the files keep their line
  ends.
- An internet connection while setting up the build venv (pypi.org and
  files.pythonhosted.org).
- Not in an account whose name occurs as part of a path inside the
  package: `bauen.sh` then stops.

The package does not contain the DLLs of the Microsoft Visual C++ runtime
(`vcruntime140.dll` and the like); the PC on which PatchHamster runs needs
the runtime (x64) installed, at least in the version the build needs. That
version is the highest file version of the runtime DLLs the build leaves
out (for PySide6 6.12.0: 14.44.35211.0); `bauen.sh` names it and hands it to
the installer. The installer looks for the runtime after installing. If it
is missing, or older than that version, the installer says so — when it is
older: PatchHamster may not start with it — and offers to download
`vc_redist.x64.exe` from Microsoft and start it; Windows then asks for the
consent of an administrator (on an account without administrator
rights, for that administrator's password). Without internet, or if you say no, it shows
the link `https://aka.ms/vc14/vc_redist.x64.exe`. PatchHamster is installed
either way, but it does not start without the runtime.

### Windows 1. The build venv

A venv of its own under `build/einfrieren/venv`, made with Python 3.14
from python.org. The project comes in as a wheel built from the last
commit, not editable, with the extra `midi` — under Windows that is
supriya-midi. Qt is 6.12.0. pyinstaller is pinned to 6.22.3; the other
packages are held to the versions measured under Windows when the program
ran from its source, except pip and the two packages pyinstaller needs only
under Windows, `pefile` and `pywin32-ctypes`, whose versions are not
measured yet.

Open Git Bash, go to the top folder of the clone, start a new `bash` there
(type `bash`) and paste the lines; `set -eu` ends this inner `bash` at the
first error, and you are back in Git Bash with the message:

```bash
set -eu
B=build/einfrieren
test ! -e "$B/venv"
py -3.14 -VV
py -3.14 -m venv "$B/venv"
"$B/venv/Scripts/python.exe" -VV
mkdir "$B/quelle" "$B/rad"
git -c core.autocrlf=false archive HEAD | tar -x -C "$B/quelle"
"$B/venv/Scripts/python.exe" -m pip wheel --no-deps -w "$B/rad" "$B/quelle"
printf '%s\n' 'altgraph==0.17.5' 'packaging==26.3' 'pyinstaller-hooks-contrib==2026.9' \
    'PySide6-Essentials==6.12.0' 'setuptools==84.2.1' 'shiboken6==6.12.0' 'supriya-midi==26.10b4' \
    'typing_extensions==4.16.0' > "$B/beschraenkung.txt"
"$B/venv/Scripts/python.exe" -m pip install -c "$B/beschraenkung.txt" 'pyinstaller==6.22.3' "$(ls "$B"/rad/g1patchhamster-*.whl)[midi]"
"$B/venv/Scripts/python.exe" -m pip freeze --all
"$B/venv/Scripts/pyinstaller.exe" --version
```

`test ! -e` stops if there is already a build venv; remove it first,
together with the copy and the wheel from the last time
(`rm -r build/einfrieren/venv build/einfrieren/quelle build/einfrieren/rad`).
A new version in `pyproject.toml` needs a new build venv, too:
`bauen.sh` stops if the build venv has another version. `pyinstaller --version` should show
`6.22.3`.

### Windows 2. Build

In Git Bash, in the top folder of the clone:

```bash
bash packaging/einfrieren/bauen.sh
```

or from PowerShell, in the top folder of the clone, with the full path of
Git Bash:

```
& "C:\Program Files\Git\bin\bash.exe" packaging/einfrieren/bauen.sh
```

Before it builds, `bauen.sh` checks that no tracked file of the clone is
changed and no untracked file lies under `src/` or
`packaging/einfrieren/lizenzen/`, that `HEAD` carries the tag
`v<version>` with the version of `pyproject.toml` and that the build venv
has that version — otherwise it
stops and makes no installer; a trial build that is not passed on skips
that check with `PATCHHAMSTER_PROBEBAU=1 bash packaging/einfrieren/bauen.sh`
in Git Bash, takes `src/` as it lies in the clone, changes that are not
committed included, and says “Probebau - nicht zum Weitergeben” first and
last.

The program lands in `build\einfrieren\dist\PatchHamster\` (started with
`PatchHamster.exe`), the installer in
`build\einfrieren\dist\PatchHamster-<version>-setup.exe`. `bauen.sh` makes the
icon `PatchHamster.ico` from the PNG files of the project, leaves the DLLs
of the Microsoft runtime out of the folder and checks that none is in it,
checks the folder for your home folder (also in the form `C:\Users\…`) and
your account name as part of a path, checks the licence texts, and only
then makes the installer with Inno Setup 7. If a check finds something,
`bauen.sh` stops with an error and makes no installer.

The installer installs PatchHamster for the account that runs it, without
the rights of an administrator, into `%LOCALAPPDATA%\Programs\PatchHamster`,
with an entry in that account's start menu; beside `PatchHamster.exe` lie
`LICENSE` and the folder `THIRD-PARTY-LICENSES`, and `LICENSE` is shown as
the licence page. The installer is not signed. Uninstalling it leaves the
index and the settings of PatchHamster in place.

### Source archives for a release

The ready-made packages for the Mac and Windows carry Qt, PySide6 and
shiboken6 (GNU LGPL version 3), and every release has their source code
attached. `packaging/einfrieren/quellen.txt` names the two archives for the
Qt version above — the whole Qt source tree and `pyside-setup` (PySide6
and shiboken6) —, each with its address on download.qt.io and its SHA-256.
For every release, fetch them by hand and check them against the list, in
the top folder of the clone (about 462 MB):

```bash
mkdir -p build/quellen
sed -n 's|^# \(https://.*\)$|\1|p' packaging/einfrieren/quellen.txt |
    while read -r a; do curl -fL -o "build/quellen/${a##*/}" "$a"; done
(cd build/quellen && sha256sum -c ../../packaging/einfrieren/quellen.txt)
```

Both lines have to say `OK`. Then attach both files to the release on
GitHub. If the Qt version in the lines of the build venv changes, the list
needs the archives of the new version (`tests/test_quellen_739.py` stops
otherwise).

## Deutsch

In diesem Ordner liegt die Bauvorschrift, die PatchHamster mit pyinstaller
in einen Ordner einfriert: `PatchHamster.spec` und `bauen.sh`. Diese Seite
sagt, wie Sie die Bau-venv anlegen, die sie braucht, und wie Sie bauen.

**Gebaut und gemessen unter Linux und unter macOS (Apple Silicon).** Für
Windows sind die Bauvorschrift und die Zeilen unten geschrieben, aber noch
nicht gebaut. Die Teile für macOS und für Windows stehen weiter unten.

**Voraussetzungen unter Linux:**

- Linux auf einem 64-Bit-PC (x86_64), mit `git`, `tar` und `bash`.
- Python 3 mit dem Modul `venv` (unter Debian und Ubuntu das Paket
  `python3-venv`). **Gemessen mit Python 3.14.9 und 3.14.10; andere
  Fassungen sind nicht geprüft.**
- Der Quelltext als git-Klon. `bauen.sh` baut nur einen sauberen Klon:
  Ist eine verfolgte Datei geändert und nicht committet oder liegt eine
  unverfolgte Datei unter `src/` oder `packaging/einfrieren/lizenzen/`,
  bricht es mit Rückgabewert 1 ab, und es entsteht nichts (Abschnitt 2).
  Ein Probebau mit `PATCHHAMSTER_PROBEBAU=1` nimmt `src/` so, wie es im
  Klon liegt, auch mit Änderungen, die nicht committet sind.
- Eine Internetverbindung beim Anlegen der Bau-venv (pypi.org und
  files.pythonhosted.org). Der grösste Download ist PySide6-Essentials,
  rund 80 MB.
- Für Python 3.14: python-rtmidi 1.5.8 gibt es dafür nicht fertig; es wird
  aus dem Quellpaket übersetzt. Dafür braucht es einen C++-Übersetzer, die
  Python-Kopfdateien, `pkg-config` und die ALSA-Kopfdateien — dieselben
  Pakete, die `packaging/install.sh` dafür nennt (unter Debian und Ubuntu
  `g++`, `python3-dev`, `pkg-config`, `libasound2-dev`; unter Arch `gcc`,
  `pkgconf`, `alsa-lib`).
- Platz auf der Platte: rund 270 MB für die Bau-venv, 215 MB für den
  gebauten Ordner und 12 MB für Zwischendateien, dazu eine Kopie des
  Commits.

### 1. Die Bau-venv

Eine eigene venv unter `build/einfrieren/venv`, nicht die venv der
Entwicklung. Das Projekt kommt als Rad aus dem letzten Commit hinein, nicht
editierbar, mit dem Extra `midi`. pyinstaller ist auf 6.22.3 festgelegt
(`bauen.sh` prüft das); alle übrigen Pakete sind auf die gemessenen
Fassungen beschränkt, ausser pip.

Im obersten Ordner des Klons eine neue `bash` dafür starten und die Zeilen
einfügen; `set -eu` beendet diese `bash` beim ersten Fehler, und Sie sind
mit der Meldung zurück in Ihrer Shell:

```bash
set -eu
B=build/einfrieren
test ! -e "$B/venv"
python3 -VV
python3 -m venv "$B/venv"
"$B/venv/bin/python" -VV
mkdir "$B/quelle" "$B/rad"
git archive HEAD | tar -x -C "$B/quelle"
"$B/venv/bin/python" -m pip wheel --no-deps -w "$B/rad" "$B/quelle"
printf '%s\n' 'altgraph==0.17.5' 'packaging==26.3' 'pyinstaller-hooks-contrib==2026.9' \
    'PySide6-Essentials==6.11.1' 'python-rtmidi==1.5.8' 'setuptools==84.2.1' 'shiboken6==6.11.1' \
    > "$B/beschraenkung.txt"
"$B/venv/bin/python" -m pip install -c "$B/beschraenkung.txt" 'pyinstaller==6.22.3' "$(ls "$B"/rad/g1patchhamster-*.whl)[midi]"
"$B/venv/bin/python" -m pip freeze --all
"$B/venv/bin/pyinstaller" --version
```

`test ! -e` hält an, wenn es schon eine Bau-venv gibt; sie zuerst entfernen,
zusammen mit der Kopie und dem Rad vom letzten Mal
(`rm -r build/einfrieren/venv build/einfrieren/quelle build/einfrieren/rad`),
oder für `B` einen anderen Ort wählen. Eine neue Version in `pyproject.toml` braucht ebenfalls eine neue
Bau-venv: `bauen.sh` hält an, wenn die Bau-venv eine andere Version trägt. Das
Rad entsteht aus einer Kopie des Commits in `$B/quelle`, damit unter `src/`
nichts geschrieben wird.

`pip freeze --all` sollte diese Fassungen zeigen (gemessen am 2026-11-08
und 2026-11-10). Festgelegt sind alle ausser `pip`; es kommt mit Python und
kann bei Ihnen neuer sein:

```
altgraph==0.17.5
g1patchhamster @ file:///…/g1patchhamster-<version>-py3-none-any.whl#sha256=…
packaging==26.3
pip==26.2.2
pyinstaller==6.22.3
pyinstaller-hooks-contrib==2026.9
PySide6_Essentials==6.11.1
python-rtmidi==1.5.8
setuptools==84.2.1
shiboken6==6.11.1
```

und `pyinstaller --version` zeigt `6.22.3`.

Danach wird `build/einfrieren/quelle` nicht mehr gebraucht. Ändern sich
die Abhängigkeiten in `pyproject.toml`, die Bau-venv neu anlegen.

### 2. Bauen

```bash
bash packaging/einfrieren/bauen.sh
```

Vor dem Bau prüft `bauen.sh`, dass keine verfolgte Datei des Klons
geändert ist und keine unverfolgte Datei unter `src/` oder
`packaging/einfrieren/lizenzen/` liegt, dass `HEAD` den Tag
`v<Version>` mit der Version aus `pyproject.toml` trägt und dass die
Bau-venv diese Version hat, und bricht
sonst ohne Bau ab; unter Linux, wo der Ordner nicht weitergegeben wird, ist
ein Probebau der übliche Fall: `PATCHHAMSTER_PROBEBAU=1 bash
packaging/einfrieren/bauen.sh` lässt diese Prüfung weg, nimmt `src/` so,
wie es im Klon liegt, und sagt zuerst und zuletzt „Probebau - nicht zum
Weitergeben“.

Das Programm liegt danach in `build/einfrieren/dist/PatchHamster/`, die
Zwischendateien in `build/einfrieren/arbeit/`; beide werden bei jedem Bau
ersetzt. Starten mit `build/einfrieren/dist/PatchHamster/PatchHamster`.
Nach dem Bau prüft `bauen.sh` den ganzen Ordner auf Ihren Heimordner und
auf Ihren Kontonamen als Teil eines Pfads; findet es eines davon, bricht es
mit einer Meldung ab und nennt die Dateien.

Danach prüft `bauen.sh` die Lizenztexte: Jede Datei des Ordners muss zu
einem Teil gehören, den `packaging/einfrieren/lizenzen/liste.txt` nennt,
und jeder Teil braucht seine Texte in `_internal/THIRD-PARTY-LICENSES`. Das
Ergebnis steht in den Zeilen `Lizenzen: …`. Unter Linux wird eine Lücke nur
gemeldet; der unter Linux gebaute Ordner ist kein Weg, das Programm
weiterzugeben.

Eine Bau-venv an einem anderen Ort: ihren Pfad in der Variablen
`PATCHHAMSTER_BAU_VENV` an `bauen.sh` geben, zum Beispiel
`PATCHHAMSTER_BAU_VENV=$PWD/anderswo/venv bash packaging/einfrieren/bauen.sh`.

**Gemessen** am 2026-11-10 unter CachyOS mit Python 3.14.9: Das Anlegen
der Bau-venv dauerte 22 Sekunden, der Bau 7 Sekunden, mit einer Warnung
(`libtiff.so.5` nicht gefunden, für Qts TIFF-Bild-Plugin; PatchHamster liest
kein TIFF). Der Ordner `build/einfrieren/dist/PatchHamster` hat 332 Dateien,
214 652 421 Bytes. Seit dem 2026-11-14 liegen darin auch die Lizenztexte:
gemessen am 2026-11-14 mit Python 3.14.10, 337 Dateien, 214 606 245 Bytes,
jede Datei einem Teil zugeordnet und jeder Teil mit seinen Texten.

### macOS

Auf einem Mac mit Apple Silicon baut dieselbe Bauvorschrift ausser dem
Ordner die App `PatchHamster.app` und aus ihr das Festplattenabbild
`PatchHamster-<version>.dmg`. Gebaut am 2026-11-11 unter macOS 27.2 und, mit
den Zeilen unten wörtlich und mit den Lizenztexten, am 2026-11-14 unter
macOS 27.2.1, jedes Mal im Konto eines Administrators; gestartet wurde das
Paket in einem Standardkonto.

**Voraussetzungen unter macOS:**

- Ein Mac mit Apple Silicon (`arm64`); nur dafür wird das Paket gebaut.
  Gemessen unter macOS 27.2 und 27.2.1.
- Die Befehlszeilenwerkzeuge von Xcode (Command Line Tools), für `git` und
  `/usr/bin/python3` (`xcode-select --install`). `iconutil`, `hdiutil`,
  `ditto` und `codesign` bringt macOS mit.
- Der Bau im Konto eines Administrators, wie gemessen; die Zeilen fragen
  nach keinem Passwort. Nicht in einem Konto, dessen Name als Teil eines
  Pfads im Paket vorkommt: dann bricht `bauen.sh` ab (ein Konto namens
  `test` tut das, gemessen unter Linux).
- Eine Internetverbindung beim Anlegen der Bau-venv: pypi.org,
  files.pythonhosted.org und github.com, von wo `uv` CPython holt.

### macOS 1. Die Bau-venv

Eine eigene venv unter `build/einfrieren/venv`, mit CPython 3.13.17 über
`uv` 0.13.5; `uv` selbst kommt in eine kleine venv `build/einfrieren/boot`,
angelegt mit dem Python der Befehlszeilenwerkzeuge. `uv` legt sein Python
und seinen Zwischenspeicher unter `build/einfrieren/` ab; pip legt keinen
Zwischenspeicher an. Das Projekt kommt als Rad aus dem letzten Commit
hinein, nicht editierbar, mit dem Extra `midi` — unter macOS ist das
supriya-midi, nicht python-rtmidi. Qt ist 6.12.0. pyinstaller ist auf
6.22.3 festgelegt; alle übrigen Pakete sind auf die gemessenen Fassungen
beschränkt, ausser pip — unter macOS auch `macholib`, das pyinstaller dort
braucht, und `typing_extensions`.

Im obersten Ordner des Klons eine neue `/bin/bash` dafür starten (im
Terminal `/bin/bash` tippen) und die Zeilen einfügen; `set -eu` beendet
diese `bash` beim ersten Fehler, und Sie sind mit der Meldung zurück in
Ihrer Shell:

```bash
set -eu
B=build/einfrieren
test ! -e "$B/venv"
test ! -e "$B/boot"
export PIP_NO_CACHE_DIR=1 UV_NO_CONFIG=1 UV_CACHE_DIR="$PWD/$B/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/$B/uv-python"
/usr/bin/python3 -VV
/usr/bin/python3 -m venv "$B/boot"
"$B/boot/bin/python" -m pip install 'uv==0.13.5'
"$B/boot/bin/uv" venv --seed --python 3.13.17 --managed-python "$B/venv"
"$B/venv/bin/python" -VV
mkdir "$B/quelle" "$B/rad"
git archive HEAD | tar -x -C "$B/quelle"
"$B/venv/bin/python" -m pip wheel --no-deps -w "$B/rad" "$B/quelle"
printf '%s\n' 'altgraph==0.17.5' 'macholib==1.16.4' 'packaging==26.3' 'pyinstaller-hooks-contrib==2026.9' \
    'PySide6-Essentials==6.12.0' 'setuptools==84.2.1' 'shiboken6==6.12.0' 'supriya-midi==26.10b4' \
    'typing_extensions==4.16.0' > "$B/beschraenkung.txt"
"$B/venv/bin/python" -m pip install -c "$B/beschraenkung.txt" 'pyinstaller==6.22.3' "$(ls "$B"/rad/g1patchhamster-*.whl)[midi]"
"$B/venv/bin/python" -m pip freeze --all
"$B/venv/bin/pyinstaller" --version
```

`test ! -e` hält an, wenn es schon eine Bau-venv oder eine venv `boot`
gibt; sie zuerst entfernen, zusammen mit der Kopie und dem Rad vom letzten Mal
(`rm -r build/einfrieren/venv build/einfrieren/boot build/einfrieren/quelle build/einfrieren/rad`).
Eine neue Version in `pyproject.toml` braucht ebenfalls eine neue
Bau-venv: `bauen.sh` hält an, wenn die Bau-venv eine andere Version trägt.
Statt über `uv` geht auch Python 3.13 von python.org (sein
Installationsprogramm fragt nach dem Passwort eines Administrators): dann
treten an die Stelle der Zeilen von `/usr/bin/python3 -VV` bis zur Zeile
mit `uv venv` die Zeile `/usr/local/bin/python3.13 -m venv "$B/venv"`.
Nicht gemessen.

`pip freeze --all` sollte diese Fassungen zeigen (gemessen am 2026-11-11
und 2026-11-14). Festgelegt sind alle ausser `pip`; es kommt mit `uv` und
kann bei Ihnen neuer sein:

```
altgraph==0.17.5
g1patchhamster @ file:///…/g1patchhamster-<version>-py3-none-any.whl#sha256=…
macholib==1.16.4
packaging==26.3
pip==26.3
pyinstaller==6.22.3
pyinstaller-hooks-contrib==2026.9
PySide6_Essentials==6.12.0
setuptools==84.2.1
shiboken6==6.12.0
supriya-midi==26.10b4
typing_extensions==4.16.0
```

und `pyinstaller --version` zeigt `6.22.3`.

### macOS 2. Bauen

```bash
/bin/bash packaging/einfrieren/bauen.sh
```

Vor dem Bau prüft `bauen.sh`, dass keine verfolgte Datei des Klons
geändert ist und keine unverfolgte Datei unter `src/` oder
`packaging/einfrieren/lizenzen/` liegt, dass `HEAD` den Tag
`v<Version>` mit der Version aus `pyproject.toml` trägt und dass die
Bau-venv diese Version hat — sonst
bricht es ab und macht kein Festplattenabbild; ein Probebau, der nicht
weitergegeben wird, lässt diese Prüfung mit `PATCHHAMSTER_PROBEBAU=1
/bin/bash packaging/einfrieren/bauen.sh` weg, nimmt `src/` so, wie es im
Klon liegt, auch mit Änderungen, die nicht committet sind, und sagt zuerst
und zuletzt „Probebau - nicht zum Weitergeben“.

`/bin/bash` ist die `bash`, die macOS mitbringt (Fassung 3.2). Die App
liegt danach in `build/einfrieren/dist/PatchHamster.app`, daneben der Ordner
`build/einfrieren/dist/PatchHamster`, das Festplattenabbild in
`build/einfrieren/dist/PatchHamster-<version>.dmg`. `bauen.sh` macht das Symbol
`PatchHamster.icns` mit `iconutil` aus den PNG-Dateien des Projekts, prüft
den Ordner, die App und den Ordner für das Festplattenabbild auf Ihren
Heimordner und Ihren Kontonamen als Teil eines Pfads, prüft die
Lizenztexte der App (`Contents/Resources/THIRD-PARTY-LICENSES`) und macht
erst danach mit `hdiutil` das Festplattenabbild: die App, `LICENSE`, eine
Kopie des Ordners `THIRD-PARTY-LICENSES` und einen Verweis auf
`/Applications`. Findet eine Prüfung etwas, bricht `bauen.sh` mit einer
Meldung ab und macht kein Festplattenabbild. Die App ist ad hoc signiert,
nicht mit einem Zertifikat von Apple, und nicht notarisiert; nach einem
Herunterladen warnt macOS beim ersten Start (Handbuch, Abschnitt 10.4).

**Gemessen** am 2026-11-14 unter macOS 27.2.1 mit den Zeilen oben: Das
Anlegen der Bau-venv dauerte 24 Sekunden, der Bau 31 Sekunden, ohne Warnung
von pyinstaller (`hdiutil` meldet, `hdiutil create` sei veraltet). Jede
Prüfung ohne Treffer; jede Datei der App einem Teil zugeordnet und jeder
Teil mit seinen Texten. Die App hat 183 Dateien, davon 9 Lizenztexte, die
die Signatur mit abdeckt; das Festplattenabbild hat 37 539 665 Bytes. Am
2026-11-11, vor den Lizenztexten: 44 Sekunden, 174 Dateien,
37 109 702 Bytes.

### Windows

Auf einem PC mit 64-Bit-Windows baut dieselbe Bauvorschrift ausser dem
Ordner mit Inno Setup 7 das Installationsprogramm
`PatchHamster-<version>-setup.exe`. **Gebaut und gefahren am 2026-11-18** auf
einem PC mit 64-Bit-Windows, mit den Zeilen unten: gebaut, installiert,
gestartet, mit dem G1 verbunden, einen Patch gesendet, deinstalliert.
**Nicht geprüft:** ein Konto ohne Administratorrechte, die
Microsoft-Laufzeit aus einem solchen Konto installiert (mit dem
Administratorpasswort) und ein Download über einen Browser.

**Voraussetzungen unter Windows:**

- Windows 10 oder 11 auf einem 64-Bit-PC (x64).
- Python 3.14 von python.org, mit dem Starter `py`. Installiert nur für
  Ihr Konto genügt. Andere Fassungen sind nicht geprüft.
- Git für Windows mit Git Bash. Gebaut wird in Git Bash; Git Bash muss
  nicht im `PATH` stehen.
- Inno Setup 7, die 64-Bit-Ausgabe, von jrsoftware.org. Inno Setup 6 geht
  nicht: Das Skript nutzt `SetupArchitecture`, das mit Fassung 7 kam.
  `bauen.sh` sucht `ISCC.exe` in `C:\Program Files\Inno Setup 7`,
  `C:\Program Files (x86)\Inno Setup 7` und
  `%LOCALAPPDATA%\Programs\Inno Setup 7`; liegt es anderswo, seinen Pfad in
  der Variablen `PATCHHAMSTER_ISCC` angeben.
- Der Quelltext als git-Klon, angelegt mit
  `git -c core.autocrlf=false clone …`, damit die Dateien ihre Zeilenenden
  behalten.
- Eine Internetverbindung beim Anlegen der Bau-venv (pypi.org und
  files.pythonhosted.org).
- Nicht in einem Konto, dessen Name als Teil eines Pfads im Paket
  vorkommt: dann bricht `bauen.sh` ab.

Das Paket enthält die DLLs der Microsoft-Laufzeit für Visual C++ nicht
(`vcruntime140.dll` und ähnliche); der PC, auf dem PatchHamster läuft,
braucht die Laufzeit (x64) installiert, mindestens in der Fassung, die der
Bau braucht. Diese Fassung ist die höchste Dateifassung der DLLs der
Laufzeit, die der Bau weglässt (für PySide6 6.12.0: 14.44.35211.0);
`bauen.sh` nennt sie und gibt sie dem Installationsprogramm mit. Das
Installationsprogramm sieht nach dem Installieren nach. Fehlt die Laufzeit
oder ist sie älter als diese Fassung, sagt es das — wenn sie älter ist:
Damit startet PatchHamster vielleicht nicht — und bietet an,
`vc_redist.x64.exe` bei Microsoft herunterzuladen und zu starten; Windows
fragt dann nach der Zustimmung eines Administrators (bei einem Konto ohne
Administratorrechte nach dessen Passwort). Ohne Internet oder wenn
Sie verneinen, zeigt es den Link `https://aka.ms/vc14/vc_redist.x64.exe`.
PatchHamster wird in jedem Fall installiert, startet aber ohne die
Laufzeit nicht.

### Windows 1. Die Bau-venv

Eine eigene venv unter `build/einfrieren/venv`, angelegt mit Python 3.14
von python.org. Das Projekt kommt als Rad aus dem letzten Commit hinein,
nicht editierbar, mit dem Extra `midi` — unter Windows ist das
supriya-midi. Qt ist 6.12.0. pyinstaller ist auf 6.22.3 festgelegt; die
übrigen Pakete sind auf die Fassungen beschränkt, die unter Windows
gemessen sind, als das Programm aus dem Quelltext lief — ausser pip und den
zwei Paketen, die pyinstaller nur unter Windows braucht, `pefile` und
`pywin32-ctypes`, deren Fassungen noch nicht gemessen sind.

Git Bash öffnen, in den obersten Ordner des Klons gehen, dort eine neue
`bash` starten (`bash` tippen) und die Zeilen einfügen; `set -eu` beendet
diese innere `bash` beim ersten Fehler, und Sie sind mit der Meldung zurück
in Git Bash:

```bash
set -eu
B=build/einfrieren
test ! -e "$B/venv"
py -3.14 -VV
py -3.14 -m venv "$B/venv"
"$B/venv/Scripts/python.exe" -VV
mkdir "$B/quelle" "$B/rad"
git -c core.autocrlf=false archive HEAD | tar -x -C "$B/quelle"
"$B/venv/Scripts/python.exe" -m pip wheel --no-deps -w "$B/rad" "$B/quelle"
printf '%s\n' 'altgraph==0.17.5' 'packaging==26.3' 'pyinstaller-hooks-contrib==2026.9' \
    'PySide6-Essentials==6.12.0' 'setuptools==84.2.1' 'shiboken6==6.12.0' 'supriya-midi==26.10b4' \
    'typing_extensions==4.16.0' > "$B/beschraenkung.txt"
"$B/venv/Scripts/python.exe" -m pip install -c "$B/beschraenkung.txt" 'pyinstaller==6.22.3' "$(ls "$B"/rad/g1patchhamster-*.whl)[midi]"
"$B/venv/Scripts/python.exe" -m pip freeze --all
"$B/venv/Scripts/pyinstaller.exe" --version
```

`test ! -e` hält an, wenn es schon eine Bau-venv gibt; sie zuerst
entfernen, zusammen mit der Kopie und dem Rad vom letzten Mal
(`rm -r build/einfrieren/venv build/einfrieren/quelle build/einfrieren/rad`).
Eine neue Version in `pyproject.toml` braucht ebenfalls eine neue
Bau-venv: `bauen.sh` hält an, wenn die Bau-venv eine andere Version trägt. `pyinstaller --version` sollte
`6.22.3` zeigen.

### Windows 2. Bauen

In Git Bash, im obersten Ordner des Klons:

```bash
bash packaging/einfrieren/bauen.sh
```

oder aus der PowerShell, im obersten Ordner des Klons, mit dem vollen Pfad
von Git Bash:

```
& "C:\Program Files\Git\bin\bash.exe" packaging/einfrieren/bauen.sh
```

Vor dem Bau prüft `bauen.sh`, dass keine verfolgte Datei des Klons
geändert ist und keine unverfolgte Datei unter `src/` oder
`packaging/einfrieren/lizenzen/` liegt, dass `HEAD` den Tag
`v<Version>` mit der Version aus `pyproject.toml` trägt und dass die
Bau-venv diese Version hat — sonst
bricht es ab und macht kein Installationsprogramm; ein Probebau, der nicht
weitergegeben wird, lässt diese Prüfung mit `PATCHHAMSTER_PROBEBAU=1 bash
packaging/einfrieren/bauen.sh` in Git Bash weg, nimmt `src/` so, wie es im
Klon liegt, auch mit Änderungen, die nicht committet sind, und sagt zuerst
und zuletzt „Probebau - nicht zum Weitergeben“.

Das Programm liegt danach in `build\einfrieren\dist\PatchHamster\`
(gestartet mit `PatchHamster.exe`), das Installationsprogramm in
`build\einfrieren\dist\PatchHamster-<version>-setup.exe`. `bauen.sh` macht das
Symbol `PatchHamster.ico` aus den PNG-Dateien des Projekts, lässt die DLLs
der Microsoft-Laufzeit aus dem Ordner weg und prüft, dass keine darin
liegt, prüft den Ordner auf Ihren Heimordner (auch in der Form
`C:\Users\…`) und Ihren Kontonamen als Teil eines Pfads, prüft die
Lizenztexte und macht erst danach mit Inno Setup 7 das
Installationsprogramm. Findet eine Prüfung etwas, bricht `bauen.sh` mit
einer Meldung ab und macht kein Installationsprogramm.

Das Installationsprogramm installiert PatchHamster für das Konto, das es
ausführt, ohne die Rechte eines Administrators, nach
`%LOCALAPPDATA%\Programs\PatchHamster`, mit einem Eintrag im Startmenü
dieses Kontos; neben `PatchHamster.exe` liegen `LICENSE` und der Ordner
`THIRD-PARTY-LICENSES`, und `LICENSE` erscheint als Lizenzseite. Das
Installationsprogramm ist nicht signiert. Beim Deinstallieren bleiben der
Index und die Einstellungen von PatchHamster erhalten.

### Die Quellarchive für ein Release

Die fertigen Pakete für den Mac und Windows tragen Qt, PySide6 und
shiboken6 (GNU LGPL Version 3), und jedem Release liegt ihr Quelltext bei.
`packaging/einfrieren/quellen.txt` nennt die zwei Archive zur Qt-Fassung
oben — den ganzen Qt-Quellbaum und `pyside-setup` (PySide6 und
shiboken6) —, je mit ihrer Adresse auf download.qt.io und ihrem SHA-256.
Je Release die Archive von Hand laden und gegen die Liste prüfen, im
obersten Ordner des Klons (rund 462 MB):

```bash
mkdir -p build/quellen
sed -n 's|^# \(https://.*\)$|\1|p' packaging/einfrieren/quellen.txt |
    while read -r a; do curl -fL -o "build/quellen/${a##*/}" "$a"; done
(cd build/quellen && sha256sum -c ../../packaging/einfrieren/quellen.txt)
```

Beide Zeilen müssen `OK` sagen. Dann beide Dateien an das Release auf
GitHub hängen. Ändert sich die Qt-Fassung in den Zeilen der Bau-venv,
braucht die Liste die Archive der neuen Fassung (sonst hält
`tests/test_quellen_739.py` an).
