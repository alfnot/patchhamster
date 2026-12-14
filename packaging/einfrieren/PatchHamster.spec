# -*- mode: python -*-
# PatchHamster frozen with pyinstaller, as a folder (onedir) - Aufgabe 654.
#
# Decided with reservation until a test build (Auftraggeber, 2026-11-07 and
# 2026-11-08, from the advisor chat; Bericht 649 D.1, Auftrag 255.3):
# pyinstaller, onedir, the pre-listen server started as K2argF through
# `g1patchhamster/weiche.py`. Run through `bauen.sh` next to this file, with
# the build venv under build/einfrieren/venv (pyinstaller pinned there).
#
# **Built and measured on Linux** (Bericht 654). The macOS branch (a .app
# through BUNDLE, its icon and Info.plist) is filled in for the first Mac
# build (Aufgabe 670, decisions on Bericht 669); what that build showed is
# in its report. The Windows branch (a folder for Inno Setup; since Aufgabe
# 696 with its icon and without the Microsoft runtime) is written, NOT
# built. Its one run under Windows (L2, 2026-11-18) stopped when the
# analysis took the data, at the Qt translations (Bericht 697) - before the
# analysis itself, before the runtime was left out and before EXE; since
# Aufgabe 697 they are taken from where the Windows wheel keeps them. Since
# Aufgabe 698 the Windows branch also finds the least version of the
# Microsoft runtime for the installer (below, before the runtime is left out).
#
# The code comes from src/ of the tree being built (`pathex`); the build
# venv supplies pyinstaller, Qt, the MIDI module and the installed
# distribution's metadata. Built from a tree whose dependencies changed,
# the venv has to be made again first.

import re
import sys
import sysconfig
from importlib.metadata import distribution
from importlib.util import find_spec
from pathlib import Path

from PyInstaller.utils.hooks import copy_metadata

ROOT = Path(SPECPATH).resolve().parents[1]
SRC = ROOT / "src"
PACKAGE = SRC / "g1patchhamster"
NAME = "PatchHamster"

# --- the start: cli/gui.py itself as the script ------------------------
# Its first statement is the switch (`weiche.run_tool_if_asked`), before
# the imports that load Qt, the index and livedata (Bericht 653, A.1).
# Run as the script, the module is `__main__`: a tool behind the switch
# runs while the script runs, not inside an import of `cli.gui`
# (Bericht 653, B-2). Not a separate start file: that would be a second
# place to keep in step with the window's entry point.
SCRIPT = PACKAGE / "cli" / "gui.py"

# --- package data: the files of [tool.setuptools.package-data] ---------
# A freezing tool does not read pyproject.toml (Auftrag 175.10 point 6), so
# every pattern there is repeated here, package by package, pattern by
# pattern - `tests/test_einfrieren_654.py` holds the two lists against
# each other. Without them:
#   g1patchhamster.data  modules.xml, mods-modules.xml (importlib.resources
#                        in modules/catalog.py, modules/audio_out.py) and
#                        categories_reference.json.gz (categorize/reference.py);
#   g1patchhamster.ui    assets/check.svg, check_dim.svg - the tick of the
#                        check boxes, read through Path(__file__) by
#                        ui/theme.py; missing, the boxes are red squares and
#                        nothing says why - and assets/icon/*, the window
#                        icon (ui/branding.py, Path(__file__); Bericht 649 B-12).
PACKAGE_DATA = {
    "g1patchhamster.data": ["*.xml", "*.json.gz"],
    "g1patchhamster.ui": ["assets/*.svg", "assets/icon/*"],
}


def _package_datas():
    datas = []
    for package, patterns in PACKAGE_DATA.items():
        folder = SRC.joinpath(*package.split("."))
        for pattern in patterns:
            target = Path(*package.split("."), pattern).parent
            datas.append((str(folder / pattern), str(target)))
    return datas


# --- Qt's own translations: qtbase_*.qm ---------------------------------
# ui/qt_language.py loads `qtbase_<code>` from QLibraryInfo's
# TranslationsPath, so that Qt's own dialogs speak the window's language.
# pyinstaller's Qt hook collects them for QtCore as well; listed here so
# that they do not hang on a hook default (pyside6-deploy's default is to
# leave them out, Auftrag 175.2). Same target as the hook's.
# Where they lie depends on the wheel (Aufgabe 697, measured on the wheels of
# PySide6-Essentials 6.11.1 and 6.12.0): Linux and macOS keep them under
# PySide6/Qt/translations, Windows under PySide6/translations - the Windows
# wheel has no Qt/ level, and the first build under Windows (run L2,
# 2026-11-18) stopped here. The hook draws the same line (its qt_rel_dir is
# "PySide6" under Windows, "PySide6/Qt" elsewhere); source and target follow
# it. tests/test_qt_uebersetzungen_697.py holds both against stand-in wheels.
PYSIDE6_DIR = Path(find_spec("PySide6").submodule_search_locations[0])
if sys.platform == "win32":
    QT_DIR, QT_TARGET = PYSIDE6_DIR, "PySide6"
else:
    QT_DIR, QT_TARGET = PYSIDE6_DIR / "Qt", "PySide6/Qt"
QT_TRANSLATIONS = [(str(QT_DIR / "translations" / "qtbase_*.qm"),
                    f"{QT_TARGET}/translations")]

# --- the distribution's metadata -----------------------------------------
# buildinfo.py asks importlib.metadata for the version where there is no
# Git tree - in a frozen program always. Taken from the build venv, where
# the project is installed (not editable) with the extra `midi`. One file of
# it, direct_url.json, is taken out again after the analysis (below).
METADATA = copy_metadata("g1patchhamster")

# --- the MIDI module of the platform (pyproject.toml, extra `midi`) ------
# Imported inside a function (midi/ports.py), which pyinstaller follows by
# itself; named here so that a missing one breaks the build, not the first
# connect. Linux: python-rtmidi; macOS and Windows: supriya-midi.
if sys.platform in ("darwin", "win32"):
    MIDI = ["supriya_midi"]
else:
    MIDI = ["rtmidi"]
for module in MIDI:
    if find_spec(module) is None:
        raise SystemExit(f"{NAME}.spec: the MIDI module {module!r} is not in the build venv")

# --- the licence texts of the parts: THIRD-PARTY-LICENSES ---------------------
# Decisions F-1 to F-3 on Bericht 678 (Aufgabe 679): a folder in the package
# with the licence texts of what comes with PatchHamster. In the folder
# (onedir) it lands under _internal/, in the .app under Contents/Resources/
# (BUNDLE puts data there, before it signs); bauen.sh lays a copy beside the
# app for the .dmg. Under Windows it lands in _internal/ as well, and
# PatchHamster.iss (Aufgabe 696) puts a copy beside LICENSE in the program
# folder. Three sources (decision F-2 (a)):
#   - the dist-info of the build venv, the files named like a licence:
#     pyinstaller takes no dist-info but the project's (Bericht 678, B-3);
#   - the collection beside this file, lizenzen/, for what the wheels lack:
#     PySide6-Essentials and shiboken6 carry no text (B-2); RtMidi, nanobind
#     and robin_map stand only in the source archive of supriya-midi (B-4).
#     Where each file comes from: lizenzen/HERKUNFT.md;
#   - LICENSE.txt of the Python the build runs on.
# Which part each file of the package belongs to and which texts that part
# needs: lizenzen/liste.txt. bauen.sh checks the built package against it;
# a text not found here is no error of the recipe - the check reports it.
LICENSES = "THIRD-PARTY-LICENSES"
COLLECTION = Path(SPECPATH).resolve() / "lizenzen"
#: Folders of the collection that go into the package, and with which MIDI
#: module (None: always). lizenzen/vergleich/ stays out.
COLLECTED = {"Qt-PySide6-shiboken6": None, "supriya-midi": "supriya_midi"}
#: Distributions whose licence files come from their dist-info, and with
#: which MIDI module (None: always).
FROM_DIST_INFO = {"pyinstaller": None, "python-rtmidi": "rtmidi", "supriya-midi": "supriya_midi"}
LICENSE_NAME = re.compile(r"licen[cs]e|copying|notice", re.IGNORECASE)


def _license_datas():
    """(source, folder in the package) for each licence text: the collection,
    the dist-info of the build venv, Python's LICENSE.txt."""
    datas = []
    for folder, module in COLLECTED.items():
        if module is None or module in MIDI:
            for text in sorted((COLLECTION / folder).iterdir()):
                datas.append((str(text), f"{LICENSES}/{folder}"))
    for name, module in FROM_DIST_INFO.items():
        if module is None or module in MIDI:
            for file in distribution(name).files or ():
                if file.parts[0].endswith(".dist-info") and LICENSE_NAME.search(file.name):
                    datas.append((str(file.locate()), f"{LICENSES}/{name}"))
    # In a venv the stdlib path is the base Python's; a Python from
    # python.org under Windows keeps LICENSE.txt in its top folder.
    for place in (Path(sysconfig.get_path("stdlib")), Path(sys.base_prefix)):
        if (place / "LICENSE.txt").is_file():
            datas.append((str(place / "LICENSE.txt"), f"{LICENSES}/Python"))
            break
    return datas

# --- the tools behind the switch -------------------------------------------
# weiche.py imports cli.vorhoer_diener and cli.unstick by name inside a
# function. No hiddenimports: the table of contents of the test build on
# Linux holds both without them (Bericht 654, Teil C.2).
HIDDEN = []

# --- the icon of the macOS bundle: made at build time --------------------
# Decision 669 F-2 (a), Aufgabe 670: PatchHamster.icns is made on the Mac
# while building, with iconutil, from the .png under ui/assets/icon/ - one
# source for the window icon and the bundle's; no .icns in the repository.
# The ten places of an .iconset and the .png of that size in pixels:
ICONSET = {
    "icon_16x16.png": 16, "icon_16x16@2x.png": 32,
    "icon_32x32.png": 32, "icon_32x32@2x.png": 64,
    "icon_128x128.png": 128, "icon_128x128@2x.png": 256,
    "icon_256x256.png": 256, "icon_256x256@2x.png": 512,
    "icon_512x512.png": 512, "icon_512x512@2x.png": 1024,
}


def _mac_icon(folder):
    """`<folder>/PatchHamster.icns`, made with iconutil from the .png.

    No fallback: without it pyinstaller would put its own icon on the
    bundle, a package that looks finished and is not. So a missing .png,
    a missing iconutil or one that fails stops the build, before the
    analysis."""
    import shutil
    import subprocess

    iconset = folder / f"{NAME}.iconset"
    icns = folder / f"{NAME}.icns"
    try:
        iconset.mkdir(parents=True, exist_ok=True)
        for name, pixels in ICONSET.items():
            shutil.copyfile(PACKAGE / "ui" / "assets" / "icon" / f"icon-{pixels}.png", iconset / name)
        done = subprocess.run(["iconutil", "-c", "icns", "-o", str(icns), str(iconset)],
                              capture_output=True, text=True, check=False)
    except OSError as error:
        raise SystemExit(f"{NAME}.spec: no {icns.name}: {error}")
    if done.returncode != 0 or not icns.is_file():
        raise SystemExit(f"{NAME}.spec: iconutil made no {icns.name} "
                         f"(rc {done.returncode}): {done.stderr.strip()}")
    return icns


# --- the icon of the Windows program: made at build time ------------------
# Aufgabe 696 (V5 of Bericht 689, table 1.1 #12): PatchHamster.ico is written
# while building, from the same .png under ui/assets/icon/ - no .ico in the
# repository, as for the .icns. An .ico may hold PNG images (Windows Vista and
# later); they go in byte for byte, nothing is scaled, so nothing here needs a
# library. 256 is the largest size an .ico carries. Windows also likes 24 and
# 48; there is no .png of those sizes, so Windows scales from the others.
ICO_SIZES = (16, 32, 64, 128, 256)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _windows_icon(folder):
    """`<folder>/PatchHamster.ico` with the .png of ICO_SIZES as they are.

    No fallback, as for the .icns: without it pyinstaller would put its own
    icon on the program. A missing .png, or one that is not a PNG of its
    size, stops the build before the analysis."""
    import struct

    ico = folder / f"{NAME}.ico"
    images = []
    for pixels in ICO_SIZES:
        source = PACKAGE / "ui" / "assets" / "icon" / f"icon-{pixels}.png"
        try:
            image = source.read_bytes()
        except OSError as error:
            raise SystemExit(f"{NAME}.spec: no {ico.name}: {error}")
        if image[:8] != PNG_SIGNATURE or image[12:16] != b"IHDR" \
                or struct.unpack(">II", image[16:24]) != (pixels, pixels):
            raise SystemExit(f"{NAME}.spec: no {ico.name}: {source.name} is no PNG "
                             f"of {pixels} x {pixels}")
        images.append(image)
    # ICONDIR (reserved, type 1 = icon, count), one ICONDIRENTRY of 16 bytes
    # per image (width, height - 0 means 256 -, colours, reserved, planes,
    # bits per pixel, size, offset), then the images.
    data = struct.pack("<HHH", 0, 1, len(images))
    offset = len(data) + 16 * len(images)
    for pixels, image in zip(ICO_SIZES, images):
        side = 0 if pixels == 256 else pixels
        data += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(image), offset)
        offset += len(image)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        ico.write_bytes(data + b"".join(images))
    except OSError as error:
        raise SystemExit(f"{NAME}.spec: no {ico.name}: {error}")
    return ico


# `workpath` comes from pyinstaller (build/einfrieren/arbeit/PatchHamster
# through bauen.sh); --clean empties it before every build. bauen.sh takes
# the .ico from there for the installer.
if sys.platform == "darwin":
    ICNS = _mac_icon(Path(workpath))
if sys.platform == "win32":
    ICO = _windows_icon(Path(workpath))

a = Analysis(
    [str(SCRIPT)],
    pathex=[str(SRC)],
    datas=_package_datas() + QT_TRANSLATIONS + METADATA + _license_datas(),
    hiddenimports=HIDDEN,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

# --- no path of the build machine in the package --------------------------
# pip writes direct_url.json into the dist-info when it installs from a
# file: the file:// address of the wheel - built after ANLEITUNG.md, a path
# inside the clone, with the home folder and so the account name of whoever
# built it. copy_metadata() hands over the whole dist-info folder, so the
# file is taken out of what the analysis collected; METADATA, RECORD,
# licenses/ and the rest stay. Nothing in the program reads it: buildinfo.py
# asks importlib.metadata for the version, which comes from METADATA. RECORD
# still names the file; nothing reads RECORD either. bauen.sh then checks
# the built folder for the home folder and the account name.
LEFT_OUT = "direct_url.json"


def _without_build_paths(toc):
    """The collected data without `<distribution>.dist-info/direct_url.json`."""
    return [entry for entry in toc
            if not (Path(entry[0]).name == LEFT_OUT
                    and Path(entry[0]).parent.name.endswith(".dist-info"))]


a.datas = _without_build_paths(a.datas)

# --- the Microsoft runtime: not in the package (decision D-96) -------------
# Under Windows pyinstaller collects the DLLs of the Visual C++ runtime that
# Python, Qt and the MIDI module load: vcruntime140.dll and _1 beside
# python3*.dll, and copies that wheels carry (PySide6). D-96: the build
# leaves them out; the installer is to see to the runtime. They are taken out
# of what the analysis collected, in whichever folder they would land;
# bauen.sh then looks for any left in the built folder.
# NOT taken out: the renamed copy supriya_midi.libs/msvcp140-<hash>.dll that
# delvewheel puts into the wheel of supriya-midi - its module asks for the
# DLL by that name, so without it MIDI would not load (Folgerung, Bericht
# 696). It stays, as the wheel brings it (decision of 2026-11-17 on 696 F-2
# (a)); bauen.sh lets exactly that form through and stops at any other.
MICROSOFT_RUNTIME = re.compile(
    r"(msvcp140(_[a-z0-9_]+)?|vcruntime140(_1|_threads)?|concrt140|vccorlib140|ucrtbase"
    r"|api-ms-win-[a-z0-9-]+)\.dll", re.IGNORECASE)


def _without_microsoft_runtime(toc):
    """The collected binaries without the DLLs of the Microsoft runtime."""
    from pathlib import PureWindowsPath

    return [entry for entry in toc
            if not MICROSOFT_RUNTIME.fullmatch(PureWindowsPath(entry[0]).name)]



# --- the least runtime the installer asks for (Aufgabe 698) -----------------
# Decision of 2026-11-18 on Bericht 697, F-1 (b): the installer checks that
# the runtime is recent enough, not only that it is there, and offers
# vc_redist.x64.exe also when it is too old. Microsoft: a Redistributable "at
# least as recent as the build tools used to build your app" (Microsoft
# Learn, "Latest Supported Visual C++ Redistributable Downloads"). Which build
# tools made Python, Qt and the MIDI module is written nowhere the build can
# read; the copies of the runtime that come with them are, in their files'
# version (PySide6 6.12.0: 14.44.35211.0, Bericht 697). So the least version
# is the highest file version among the DLLs of the Visual C++ runtime that
# the build leaves out - it goes along with new wheels by itself.
# Not counted: the UCRT (ucrtbase, api-ms-win-*), a part of Windows with
# versions of its own (10.0...); the renamed copy of supriya-midi, which
# stays in the package. The version is the file version of VS_FIXEDFILEINFO,
# read without a library. A DLL of the runtime without exactly one version,
# or no such DLL at all, stops the build: an installer without a minimum
# would only look whether the runtime is there.
# Written to <workpath>/laufzeit-mindestfassung.txt, as a.b.c.d and LF;
# bauen.sh hands its four parts to ISCC.exe.
VC_RUNTIME = re.compile(
    r"(msvcp140(_[a-z0-9_]+)?|vcruntime140(_1|_threads)?|concrt140|vccorlib140)\.dll", re.IGNORECASE)
RUNTIME_MINIMUM = "laufzeit-mindestfassung.txt"
#: The key of the version resource, then (after padding to 32 bits) the
#: signature of VS_FIXEDFILEINFO.
VERSION_KEY = "VS_VERSION_INFO\0".encode("utf-16-le")
FIXED_SIGNATURE = (0xFEEF04BD).to_bytes(4, "little")


def _file_versions(data):
    """The file versions (major, minor, build, revision) of every
    VS_FIXEDFILEINFO behind the key VS_VERSION_INFO in `data`."""
    import struct

    found = []
    start = data.find(VERSION_KEY)
    while start >= 0:
        # VS_VERSIONINFO: wLength, wValueLength, wType (6 bytes), the key,
        # padding to 32 bits from the start of the structure, the value.
        head = start - 6
        value = head + (6 + len(VERSION_KEY) + 3) // 4 * 4
        if head >= 0 and data[value:value + 4] == FIXED_SIGNATURE:
            high, low = struct.unpack("<II", data[value + 8:value + 16])
            found.append((high >> 16, high & 0xFFFF, low >> 16, low & 0xFFFF))
        start = data.find(VERSION_KEY, start + 1)
    return found


def _runtime_minimum(toc, folder):
    """The highest file version among the DLLs of the Visual C++ runtime in
    `toc`, as a.b.c.d, written to `<folder>/laufzeit-mindestfassung.txt`."""
    from pathlib import PureWindowsPath

    versions = []
    for entry in toc:
        name = PureWindowsPath(entry[0]).name
        if not VC_RUNTIME.fullmatch(name):
            continue
        try:
            found = set(_file_versions(Path(entry[1]).read_bytes()))
        except OSError as error:
            raise SystemExit(f"{NAME}.spec: no {RUNTIME_MINIMUM}: {error}")
        if len(found) != 1:
            raise SystemExit(f"{NAME}.spec: no {RUNTIME_MINIMUM}: {entry[1]} has {len(found)} "
                             "file versions, not one")
        version = found.pop()
        print(f"{NAME}.spec: Microsoft runtime {name}, file version "
              f"{'.'.join(map(str, version))}, from {entry[1]}")
        versions.append(version)
    if not versions:
        raise SystemExit(f"{NAME}.spec: no {RUNTIME_MINIMUM}: no DLL of the Visual C++ runtime "
                         "among the binaries")
    least = ".".join(map(str, max(versions)))
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / RUNTIME_MINIMUM).write_bytes(f"{least}\n".encode("ascii"))
    except OSError as error:
        raise SystemExit(f"{NAME}.spec: no {RUNTIME_MINIMUM}: {error}")
    print(f"{NAME}.spec: the least Microsoft runtime for the installer: {least}")
    return least


if sys.platform == "win32":
    LEAST_RUNTIME = _runtime_minimum(a.binaries, Path(workpath))


if sys.platform == "win32":
    a.binaries = _without_microsoft_runtime(a.binaries)
pyz = PYZ(a.pure)

# --- console --------------------------------------------------------------
# Linux: no difference. macOS and Windows: no console window next to the
# program (`console=False`). The price, open until measured there: nobody
# sees stderr - the one-line messages of upload, of detect.py, of the
# switch (Bericht 653, B-7) - and whether the pre-listen server, started
# by Popen from a windowed program, gets its pipes as stdin and stdout is
# not known (Bericht 654).
CONSOLE = sys.platform not in ("darwin", "win32")

# --- icons ------------------------------------------------------------------
# The Windows program carries PatchHamster.ico, made above (Aufgabe 696; it
# closes the gap of Auftrag 175.10 point 5). The macOS bundle carries
# PatchHamster.icns, made above (Aufgabe 670); on macOS the program file
# itself takes no icon. Linux: none. The window itself wears ours on every
# platform (ui/branding.py, at run time).
ICON = str(ICO) if sys.platform == "win32" else None

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    debug=False,
    strip=False,
    upx=False,
    console=CONSOLE,
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=NAME,
)

if sys.platform == "darwin":
    # A .app around the folder, for a .dmg (way M-b, Bericht 649), signed
    # ad hoc by pyinstaller and not notarised (decision 649 F-5 (a)).
    # bauen.sh checks it and makes the .dmg from it (Aufgabe 670). Started
    # from the Finder: not measured whether macOS still adds arguments
    # (-psn_...); the switch wants its mark as the FIRST argument (Bericht 653).
    # The identifier (decision 669 F-1 (a)) is not the domain of the
    # program's own settings, com.g1patchhamster.g1patchhamster: on macOS a
    # backup takes those key by key, and keys macOS writes under the
    # identifier would go along (Bericht 669, F-1). Chosen once, kept: macOS
    # remembers permissions by it.
    # The sentence (decision 669 F-6 (a)) is what macOS may show when the
    # backup and export dialogs first open in Documents (Bericht 643, B-10).
    from importlib.metadata import version

    app = BUNDLE(
        coll,
        name=f"{NAME}.app",
        icon=str(ICNS),
        bundle_identifier="io.github.alfnot.patchhamster",
        info_plist={
            "CFBundleName": NAME,
            "CFBundleDisplayName": NAME,
            "CFBundleShortVersionString": version("g1patchhamster"),
            "NSHighResolutionCapable": True,
            "NSDocumentsFolderUsageDescription":
                "PatchHamster opens its backup and export dialogs in your Documents folder.",
        },
    )

# Windows: NOT BUILT. The folder dist/PatchHamster is what PatchHamster.iss
# beside this file installs (way W-c, Bericht 649; Aufgabe 696); bauen.sh
# compiles it with Inno Setup 7 after its checks.
