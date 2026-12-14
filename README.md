# PatchHamster G1

Copyright (C) 2026 Fredi Schild

*English · Deutsch unten*

## English

PatchHamster is a patch manager for the Clavia Nord Modular G1.
It reads your patch files, sorts them into categories and finer
subcategories, makes them searchable, finds patches that are built
alike – and sends a patch to your G1 with one click, ready to be
played. You can also create your own categories and your own tags and
assign them to any patch.

### Install

You get the files for Linux, the Mac and Windows on the “Releases” page
of https://github.com/alfnot/patchhamster.

Linux on a 64-bit PC, Python 3.11 or newer. Unpack the archive and run
`bash install.sh` – the steps, sizes and how to remove it again are in
**ANLEITUNG.md** next to `install.sh`. Start PatchHamster from the
applications menu.

Recommended screen resolution: 1920 × 1080 or higher. The window needs
a width of at least about 1200 pixels.

Tested in October 2026 on CachyOS (Arch), Ubuntu 26.04, Linux Mint 22.3,
Fedora 44 and openSUSE Leap 16.0.

**Mac:** PatchHamster for a Mac with Apple silicon and macOS 26 or newer
comes as a disk image (`.dmg`); how to install it and what to do about
the warning at the first start is in the [manual](manual/handbook.md),
sections 2.2.1 and 10.4.

**Windows:** PatchHamster for Windows on a 64-bit PC comes as an
installer (`.exe`); how to install it and what to do about the warning
at the first start is in the [manual](manual/handbook.md), sections
2.3.1 and 10.4.

### First steps

*Edit → Settings…* (on the first start also the button **Add a folder…**
in the empty window) → **Add…** in the *Folders* frame:

![The empty window at the first start, with the button “Add a folder…”](manual/images/first-steps-1-empty-window.png)

1. **Choose…** the folder with your `.pch` files.
2. Tick “The patches from this folder are read in”.

   ![The dialog for a folder: the folder chosen, the tick set](manual/images/first-steps-2-folder.png)

3. **Apply** – reading starts at once; the main window shows the progress.

   ![The main window during the first reading, the progress above](manual/images/first-steps-3-reading.png)

New and changed patches in that folder are picked up at every start.
Up to 20 folders, nested as you like. Your own collection is
enough – no particular archive or folder layout is needed. Many patches
can be found in the
[Nord Modular Classic Archive](https://electro-music.org/nm_classic/).
PatchHamster does not change, move or delete any patch file in your read
folders.

### Listen on your G1 (hardware or G1 emulation)

You need a MIDI interface at the computer, connected with two MIDI
cables to the G1's **PC connector** – the port for the editor (PC IN
and PC OUT).

With the [G1 emulator](https://github.com/animatek/G1-Emu) no interface
is needed: choose the port “G1-Emu:PC Port …” – as a plug-in, for example
“JUCE:G1-Emu PC Port …” – in the dialog, not “G1-Emu:MIDI …”.

1. Click the arrow **▾** in the connect button – grey, it reads
   **disconnected** – or right-click the button, and choose the MIDI
   port of your interface. The button turns blue and reads **connect**;
   a left click connects. Sometimes it takes two or three tries until the
   button shows **connected**. The button turns green, and the display
   beside it shows the interface and the G1's firmware.
2. Choose the **preview slot** (A–D). Listening replaces the patch in
   that slot of the G1.
3. Click the headphones in a patch row: yellow while sending, green when
   the transfer to the G1 worked, red if it did not arrive.

   ![Connected: the green button, the display beside it, a patch sent to the G1](manual/images/first-steps-4-listen.png)

Then play the G1 as usual – from a keyboard or over MIDI.

**With Animatek NME** there are two ways:

- **PatchHamster and NME connected directly:** in the dialog of the
  connect button choose “Animatek NME” instead of a MIDI port.
  PatchHamster then hands the patch to NME, and NME sends it to the G1.
  The MCP bridge must be switched on in NME (the editor's settings).
  This works for 3.0 patches only.
- **Both at the same G1:** NME and PatchHamster can also be connected to
  the same G1 at the same time, each over MIDI. Then NME does not show a
  patch that PatchHamster sent: it keeps showing the old one until NME
  is disconnected from the G1 and connected again. Until then, NME and
  the G1 do not agree, and a control in NME acts on another patch than
  the one NME shows (manual, section 7.5).

**No connection?**

Click the red button once or twice more first. Sometimes it takes two or
three tries until the connection is made. If that does not help, proceed
as follows:

1. Switch the G1 off.
2. Unplug the MIDI interface from the computer, wait at least 5 seconds,
   plug it back in and wait at least 5 seconds again.
3. Switch the G1 on and wait until it has started.
4. Click the red button.

If it does not work, repeat the steps.

### Which patches appear

Patch files of version **2** or **3** (2.00, 2.10, 3.0, 3.03). Patches
without a category are not in the list at first; the tick “Show all
patches (also those without a category)” in the sidebar on the left shows
them.

### Which patches do not appear

Files of the old version 1.10, and files PatchHamster cannot read as a
patch – empty files, broken downloads, web pages saved as `.pch`. They
are left out of the list; the files themselves are not touched.

A patch that can be read but contains corrupt values is listed, but
PatchHamster does not send it to the G1 and reports it as damaged when
you listen to it.

## Deutsch

PatchHamster ist ein Patch-Manager für den Clavia Nord Modular G1.
Er liest Ihre Patchdateien, ordnet sie in Kategorien und feinere
Unterkategorien ein, macht sie durchsuchbar, findet ähnlich aufgebaute
Patches – und schickt einen Patch mit einem Klick in Ihren G1, bereit
zum Spielen. Dazu können Sie eigene Kategorien und eigene Tags anlegen
und jedem Patch zuordnen.

### Installieren

Die Dateien für Linux, Mac und Windows gibt es auf der Seite „Releases“
von https://github.com/alfnot/patchhamster.

Linux auf einem 64-Bit-PC, Python 3.11 oder neuer. Archiv entpacken und
`bash install.sh` ausführen – die Schritte, die Grössen und wie man es
wieder entfernt, stehen in **ANLEITUNG.md** neben `install.sh`.
PatchHamster startet man über das Anwendungsmenü.

Empfohlene Bildschirmauflösung: 1920 × 1080 oder höher. Das Fenster
braucht mindestens rund 1200 Pixel Breite.

Getestet im Oktober 2026 unter CachyOS (Arch), Ubuntu 26.04, Linux Mint
22.3, Fedora 44 und openSUSE Leap 16.0.

**Mac:** PatchHamster für einen Mac mit Apple Silicon und macOS 26 oder
neuer kommt als Disk-Image (`.dmg`); wie man es installiert und was bei
der Warnung beim ersten Start zu tun ist, steht im
[Handbuch](manual/handbuch.md), Abschnitte 2.2.1 und 10.4.

**Windows:** PatchHamster für Windows auf einem 64-Bit-PC kommt als
Installationsprogramm (`.exe`); wie man es installiert und was bei der
Warnung beim ersten Start zu tun ist, steht im
[Handbuch](manual/handbuch.md), Abschnitte 2.3.1 und 10.4.

### Erste Schritte

PatchHamster startet englisch. Auf Deutsch umstellen: *Edit →
Settings…* → im Rahmen *Language* **Deutsch** wählen; das gilt sofort
und bleibt für die nächsten Starts.

*Bearbeiten → Einstellungen…* (solange kein Ordner eingetragen ist, auch
der Knopf **Ordner hinzufügen…** im leeren Fenster) → im Rahmen *Ordner*
auf **Hinzufügen…**:

![Das leere Fenster beim ersten Start, mit dem Knopf „Add a folder…“](manual/images/first-steps-1-empty-window.png)

1. Über **Wählen…** den Ordner mit den `.pch`-Dateien wählen.
2. Den Haken „Die Patches aus diesem Ordner werden eingelesen“ setzen.

   ![Der Dialog für einen Ordner: der Ordner gewählt, der Haken gesetzt](manual/images/first-steps-2-folder.png)

3. **Übernehmen** – das Einlesen beginnt sofort; das Hauptfenster zeigt
   den Fortschritt.

   ![Das Hauptfenster beim ersten Einlesen, der Fortschritt oben](manual/images/first-steps-3-reading.png)

Neue und geänderte Patches in diesem Ordner werden bei jedem Start
übernommen. Bis zu 20 Ordner, beliebig verschachtelt. Ein eigener
Bestand genügt – kein bestimmtes Archiv und keine bestimmte
Ordnerordnung nötig. Viele Patches gibt es im
[Nord Modular Classic Archive](https://electro-music.org/nm_classic/).
PatchHamster ändert, verschiebt und löscht keine Patchdatei in Ihren
Leseordnern.

### Am G1 (Hardware oder G1-Emulation) anhören

Dazu braucht es am Rechner ein MIDI-Interface, mit zwei MIDI-Kabeln
verbunden mit dem **PC-Anschluss** des G1 – dem Anschluss für den
Editor (PC IN und PC OUT).

Beim [G1-Emulator](https://github.com/animatek/G1-Emu) braucht es kein
Interface: im Dialog den Port „G1-Emu:PC Port …“ – als Plugin etwa
„JUCE:G1-Emu PC Port …“ – wählen, nicht „G1-Emu:MIDI …“.

1. Auf den Pfeil **▾** im Verbindungsknopf klicken – grau, Aufschrift
   **disconnected** – oder mit Rechtsklick auf den Knopf, und den
   MIDI-Port des Interfaces wählen. Der Knopf wird blau und zeigt
   **connect**; ein Linksklick verbindet. Manchmal braucht es zwei bis
   drei Versuche, bis der Knopf **connected** zeigt. Der Knopf wird grün,
   und das Display daneben zeigt das Interface und die Firmware des G1.
2. Den **Anhör-Slot** (A–D) wählen. Anhören ersetzt den Patch in diesem
   Slot des G1.
3. Auf den Kopfhörer einer Patch-Zeile klicken: gelb während des
   Sendens, grün, wenn die Übertragung zum G1 geklappt hat, rot, wenn
   er nicht angekommen ist.

   ![Verbunden: der grüne Knopf, das Display daneben, ein an den G1 gesendeter Patch](manual/images/first-steps-4-listen.png)

Danach den G1 wie gewohnt spielen – über eine Tastatur oder über MIDI.

**Mit Animatek NME** gibt es zwei Wege:

- **PatchHamster und NME direkt verbunden:** Im Dialog des
  Verbindungsknopfs statt eines MIDI-Ports „Animatek NME“ wählen. PatchHamster
  gibt den Patch dann an NME, und NME sendet ihn an den G1. Dazu muss in
  NME die MCP-Brücke eingeschaltet sein (Einstellungen des Editors). Das
  geht nur mit 3.0-Patches.
- **Beide am selben G1:** NME und PatchHamster können auch zugleich mit
  demselben G1 verbunden sein, jedes über MIDI. Dann zeigt NME einen
  Patch nicht, den PatchHamster gesendet hat: Es zeigt weiter den alten,
  bis NME vom G1 getrennt und neu verbunden wird. Bis dahin stimmen NME
  und der G1 nicht überein, und ein Regler in NME wirkt auf einen anderen
  Patch als den, den NME zeigt (Handbuch, Abschnitt 7.5).

**Keine Verbindung?**

Klicken Sie zuerst noch ein- oder zweimal auf den roten Knopf. Manchmal
braucht es zwei bis drei Versuche, bis die Verbindung steht. Hilft das
nicht, gehen Sie so vor:

1. Den G1 ausschalten.
2. Das MIDI-Interface vom Rechner abziehen, mindestens 5 Sekunden warten,
   wieder einstecken und nochmals mindestens 5 Sekunden warten.
3. Den G1 einschalten und warten, bis er gestartet ist.
4. Auf den roten Knopf klicken.

Klappt es nicht, die Schritte wiederholen.

### Welche Patches in der Liste erscheinen

Patchdateien der Fassung **2** oder **3** (2.00, 2.10, 3.0, 3.03).
Patches ohne Kategorie stehen anfangs nicht in der Liste; der Haken
„Alle Patches anzeigen (auch die ohne Kategorie)“ in der Leiste links
zeigt sie.

### Welche Patches nicht in der Liste erscheinen

Dateien der alten Fassung 1.10 und Dateien, die PatchHamster nicht als
Patch lesen kann – leere Dateien, abgebrochene Downloads, als `.pch`
gespeicherte Webseiten. Sie erscheinen nicht in der Liste; die Dateien
selbst werden nicht angefasst.

Ein Patch, der sich lesen lässt, aber korrupte Werte enthält, steht in
der Liste; PatchHamster sendet ihn aber nicht an den G1 und meldet ihn
beim Anhören als beschädigt.

## Source code · Quelltext

Source code: https://github.com/alfnot/patchhamster — please report
bugs and wishes as an issue. Pull requests are welcome; changes are
taken over by hand.

Quelltext: https://github.com/alfnot/patchhamster – Fehler und Wünsche
bitte als Issue melden. Pull Requests sind willkommen; Änderungen werden
von Hand übernommen.

## License · Lizenz

GNU General Public License, version 3 only (GPL-3.0-only). The full text
is in [LICENSE](LICENSE). · Der vollständige Lizenztext liegt in LICENSE.

    Copyright (C) 2026 Fredi Schild

    This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, version 3.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with this program.  If not, see <https://www.gnu.org/licenses/>.

## Sources and thanks · Quellen und Dank

The Nord Modular file format and the G1's SysEx protocol are not
officially documented. Part of what PatchHamster knows about them comes
from the source code of **[Animatek NME](https://github.com/animatek/Animatek-NME)**
by Javier Melgar (GPL-3.0). PatchHamster is its own implementation in
Python, not derived from NME's code; NME's output served as a reference
during development. Thank you, Javier, for your support.

Das Dateiformat und das SysEx-Protokoll des G1 sind nicht offiziell
dokumentiert. Ein Teil dessen, was PatchHamster darüber weiss, stammt aus
dem Quelltext von Animatek NME von Javier Melgar (GPL-3.0). PatchHamster
ist eine eigene Umsetzung in Python, keine Ableitung von NMEs Code; NMEs
Ausgabe diente während der Entwicklung als Vergleich.

PatchHamster ships three data files from other sources. The module
catalogue (`modules.xml`) comes from **Nomad** by Christian Schneider
(GPL-2.0-or-later), as distributed with Animatek NME; its module
descriptions are based on Jan Punter's work. One value in it is
changed, and the file says so. The description of the modules that the
modified G1 operating system adds comes from
**[G1-Mods](https://github.com/animatek/G1-Mods)** (`mods-modules.xml`,
GPL-3.0-only). The reference table (`categories_reference.json.gz`) is
derived from two hand-sorted collections in the Nord Modular Classic
Archive: CategoriesArchive (Kristof Middendorf, edited by Wout Blommers)
and the collection by Tony Smyth.

PatchHamster bringt drei Datendateien aus fremden Quellen mit. Der
Modulkatalog (`modules.xml`) stammt aus **Nomad** von Christian Schneider
(GPL-2.0-or-later), wie er Animatek NME beiliegt; seine
Modulbeschreibungen beruhen auf der Arbeit von Jan Punter. Ein Wert
darin ist geändert, und die Datei sagt es. Die Beschreibung der Module,
die das veränderte G1-Betriebssystem hinzufügt, stammt aus **G1-Mods**
(`mods-modules.xml`, GPL-3.0-only). Die Referenztabelle
(`categories_reference.json.gz`) ist aus zwei von Hand sortierten
Sammlungen im Nord Modular Classic Archive abgeleitet: CategoriesArchive
(Kristof Middendorf, bearbeitet von Wout Blommers) und die Sammlung von
Tony Smyth.

The patch files belong to their authors and are not part of this
program. · Die Patchdateien gehören ihren Autoren und sind nicht Teil
dieses Programms.
