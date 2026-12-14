# Installing PatchHamster · PatchHamster installieren

*English · Deutsch unten*

## English

**Requirements:** Linux on a 64-bit PC (x86_64), Python 3.11 or newer, an
internet connection while installing. The script installs for the logged-in
user only. It asks for root rights only if packages that PatchHamster needs
are missing – and only with your consent (see below).

**MIDI:** PatchHamster uses the MIDI system of Linux (ALSA), which is present
on every common desktop installation. It runs alongside PipeWire or
PulseAudio; JACK is not needed, and it does not take the MIDI port for itself.
If the ALSA library is missing, `install.sh` names the package for it.

**Size:** The downloaded archive (program, manual and installation script) is
about 2.9 MB. While installing, the script downloads about 90 MB (PySide6, the Qt user
interface); afterwards the program takes about 177 MB on disk. After
installing, the script deletes what it only needed for installing, and from Qt
the parts that PatchHamster does not use.

**No compiler needed** for Python 3.11 to 3.14: the MIDI connection
(python-rtmidi) comes ready-made for them, in the archive or from PyPI. Only
with a newer Python does it have to be compiled; then `install.sh` names the
packages that are missing for that.

1. **Download** the file `patchhamster-<version>-<commit>.tar.gz` from the
   “Releases” page of https://github.com/alfnot/patchhamster.
2. **Unpack** in a terminal:
   `tar -xzf patchhamster-*.tar.gz`, then `cd patchhamster-*/`
3. **Install:** `bash install.sh`
4. **Start:** “PatchHamster” in the applications menu, or in a terminal
   `~/.local/bin/patchhamster`
5. **Remove:** `bash install.sh --remove` — the program goes; the index (the
   list of the patches you have read in) and the settings stay. With
   `bash install.sh --remove --all` these go as well, and with the folder of
   the index also the automatic backups and the recordings in it; the script
   asks first. Your patch files themselves are never touched.

### If something goes wrong

**`install.sh` reports a missing package:** It names the missing packages and
the exact command for your distribution, for example
`sudo apt-get install libxcb-cursor0`, explains **y** and **n** in two lines
and asks “Run it now? (y/n)”. With **y**
it runs exactly this command; the system asks for your password and, depending
on the distribution, once more for confirmation (with apt-get only if more than
the named packages are installed), and then the installation continues. With
**n** nothing happens: you can run the command
yourself later and then start `bash install.sh` again. The script installs
only the packages it named and can run any number of times; whatever is
already there is reused.

**`install.sh` reports “The installation is incomplete”:** Please start
`bash install.sh` again. If that does not help, please send the log to the
developer: `install-protokoll.txt` next to `install.sh` – every run is
recorded there.

### Where things go

| | Location |
|---|---|
| Program (its own Python environment) | `~/.local/lib/patchhamster/` |
| Launcher | `~/.local/bin/patchhamster` |
| Menu entry | `~/.local/share/applications/patchhamster.desktop` |
| Index (created by the program) | `~/.local/share/g1patchhamster/` |
| Settings (created by the program) | `~/.config/g1patchhamster/` |

### For the curious: measurements and the bundled packages

The sizes were measured on 2026-12-11 under CachyOS with Python 3.14 and 3.13
and PySide6-Essentials 6.12.1: 90.6 and 90.7 MB received, 177.3 and 176.2 MB
on disk (`du -sb`; `du -sh` counts occupied blocks in MiB and shows 174M and
173M). After installing, the script deletes pip's cache and, from Qt, the
translations other than German and English and the parts QML, Quick and
Designer.

The folder `raeder/` holds `python_rtmidi-1.5.8-cp313-…whl` and
`…-cp314-…whl`: python-rtmidi 1.5.8, compiled from the source package on PyPI
for Python 3.13 and 3.14, with ALSA only (without JACK). Their checksums are in
`raeder/SHA256SUMS`. For Python 3.11 and 3.12 pip downloads the ready-made
package from PyPI. License: python-rtmidi is under the MIT license, the RtMidi
inside it under an MIT license with a non-binding request (“modified MIT”);
both texts are in every package under
`python_rtmidi-1.5.8.dist-info/LICENSE.md`.

## Deutsch

**Voraussetzungen:** Linux auf einem 64-Bit-PC (x86_64), Python 3.11 oder
neuer, eine Internetverbindung für die Installation. Das Skript installiert
nur für den angemeldeten Benutzer. Root-Rechte verlangt es nur, wenn Pakete
fehlen, die PatchHamster braucht – und nur nach Ihrer Zustimmung (siehe
unten).

**MIDI:** PatchHamster benutzt das MIDI-System von Linux (ALSA), das auf
jeder üblichen Desktop-Installation vorhanden ist. Es läuft neben PipeWire
oder PulseAudio; JACK ist nicht nötig, und den MIDI-Anschluss belegt es
nicht für sich allein. Fehlt die ALSA-Bibliothek, nennt `install.sh` das
Paket dafür.

**Grösse:** Das heruntergeladene Archiv (Programm, Handbuch und
Installationsskript) hat rund 2,9 MB. Beim Installieren lädt das Skript ca. 90 MB (PySide6, die
Qt-Oberfläche); auf der Platte belegt das Programm danach rund 177 MB.
Nach der Installation löscht das Skript, was es nur zum Installieren
brauchte, und aus Qt die Teile, die PatchHamster nicht benutzt.

**Kein Compiler nötig** für Python 3.11 bis 3.14: Die MIDI-Anbindung
(python-rtmidi) liegt dafür fertig bei bzw. kommt fertig von PyPI. Nur mit
einem neueren Python muss sie übersetzt werden; dann nennt `install.sh` die
Pakete, die dafür fehlen.

1. **Herunterladen:** die Datei `patchhamster-<version>-<commit>.tar.gz` von
   der Seite „Releases“ von https://github.com/alfnot/patchhamster.
2. **Entpacken** in einem Terminal:
   `tar -xzf patchhamster-*.tar.gz` und dann `cd patchhamster-*/`
3. **Installieren:** `bash install.sh`
4. **Starten:** im Anwendungsmenü „PatchHamster“, oder im Terminal
   `~/.local/bin/patchhamster`
5. **Entfernen:** `bash install.sh --entfernen` — das Programm geht, der Index
   (die Liste Ihrer eingelesenen Patches) und die Einstellungen bleiben.
   Mit `bash install.sh --entfernen --alles` gehen auch diese, und mit dem
   Ordner des Index auch die automatischen Sicherungen und die Mitschnitte
   darin; das Skript fragt vorher nach. Ihre Patchdateien selbst berührt es
   nie.

### Wenn etwas nicht klappt

**`install.sh` meldet ein fehlendes Paket:** Es nennt die fehlenden Pakete
und den genauen Befehl für Ihre Distribution, zum Beispiel
`sudo apt-get install libxcb-cursor0`, erklärt in zwei Zeilen **j** und **n**
und fragt „Jetzt ausführen? (j/n)“.
Mit **j** führt es genau diesen Befehl aus; das System fragt dabei nach
Ihrem Passwort und je nach Distribution noch einmal nach einer
Bestätigung (mit apt-get nur, wenn mehr als die genannten Pakete
installiert werden), danach läuft die Installation weiter. Mit **n**
geschieht nichts: Sie können den Befehl später selbst ausführen und dann
`bash install.sh` noch einmal starten. Das Skript installiert nur die
genannten Pakete und kann beliebig oft laufen; was schon da ist, wird
wiederverwendet.

**`install.sh` meldet „Die Installation ist unvollständig“:** Bitte
`bash install.sh` noch einmal starten. Hilft das nicht, bitte das Protokoll
an den Entwickler schicken: `install-protokoll.txt` neben `install.sh` –
dort steht jeder Lauf.

### Wohin was kommt

| | Ort |
|---|---|
| Programm (eigene Python-Umgebung) | `~/.local/lib/patchhamster/` |
| Starter | `~/.local/bin/patchhamster` |
| Menüeintrag | `~/.local/share/applications/patchhamster.desktop` |
| Index (vom Programm angelegt) | `~/.local/share/g1patchhamster/` |
| Einstellungen (vom Programm angelegt) | `~/.config/g1patchhamster/` |

### Für Interessierte: Messwerte und die mitgelieferten Pakete

Die Grössen sind gemessen am 2026-12-11 unter CachyOS mit Python 3.14 und
3.13 und PySide6-Essentials 6.12.1: 90,6 bzw. 90,7 MB empfangen, 177,3 bzw.
176,2 MB auf der Platte (`du -sb`; `du -sh` zählt belegte Blöcke in MiB und
zeigt 174M bzw. 173M). Gelöscht werden nach der Installation der
Zwischenspeicher von pip sowie aus Qt die Übersetzungen ausser Deutsch und
Englisch und die Teile QML, Quick und Designer.

Im Ordner `raeder/` liegen `python_rtmidi-1.5.8-cp313-…whl` und
`…-cp314-…whl`: python-rtmidi 1.5.8, aus dem Quellpaket von PyPI für Python
3.13 und 3.14 übersetzt, nur mit ALSA (ohne JACK). Ihre Prüfsummen stehen in
`raeder/SHA256SUMS`. Für Python 3.11 und 3.12 lädt pip das fertige Paket von
PyPI. Lizenz: python-rtmidi steht unter der MIT-Lizenz, das darin enthaltene
RtMidi unter einer MIT-Lizenz mit einer unverbindlichen Bitte („modified
MIT“); beide Texte liegen in jedem Paket unter
`python_rtmidi-1.5.8.dist-info/LICENSE.md`.
