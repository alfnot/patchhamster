# PatchHamster G1 – Handbuch

*[English](handbook.md) · Deutsch*

**Inhalt**

- [1 Was PatchHamster ist](#1-was-patchhamster-ist)
  - [1.1 Was PatchHamster kann](#11-was-patchhamster-kann)
  - [1.2 Was PatchHamster nicht macht](#12-was-patchhamster-nicht-macht)
  - [1.3 Plattformen und Voraussetzungen](#13-plattformen-und-voraussetzungen)
- [2 Installation](#2-installation)
  - [2.1 Linux](#21-linux)
  - [2.2 Mac](#22-mac)
  - [2.3 Windows](#23-windows)
- [3 Erste Schritte](#3-erste-schritte)
- [4 Leseordner und Einlesen](#4-leseordner-und-einlesen)
  - [4.1 Leseordner](#41-leseordner)
  - [4.2 Was beim Start gelesen wird, und „Jetzt aktualisieren“](#42-was-beim-start-gelesen-wird-und-jetzt-aktualisieren)
  - [4.3 Welche Patches erscheinen, welche nicht](#43-welche-patches-erscheinen-welche-nicht)
  - [4.4 `archive.zip` und die Sammlungen](#44-archivezip-und-die-sammlungen)
  - [4.5 Umbenennen und Verschieben](#45-umbenennen-und-verschieben)
  - [4.6 Einen Leseordner entfernen](#46-einen-leseordner-entfernen)
- [5 Suchen, Filtern, Kategorien](#5-suchen-filtern-kategorien)
  - [5.1 Das Fenster im Überblick](#51-das-fenster-im-überblick)
  - [5.2 Suchfeld](#52-suchfeld)
  - [5.3 Die Leiste: Kategorien, Begriffe, Tags, Merkmale, Module](#53-die-leiste-kategorien-begriffe-tags-merkmale-module)
  - [5.4 Die Detailansicht](#54-die-detailansicht)
  - [5.5 Kategorie, Tag und Autor bearbeiten; der Rahmen an der Zelle](#55-kategorie-tag-und-autor-bearbeiten-der-rahmen-an-der-zelle)
  - [5.6 Eigene Kategorien](#56-eigene-kategorien)
  - [5.7 Zuordnungen ohne Patch](#57-zuordnungen-ohne-patch)
  - [5.8 Ähnlich aufgebaute Patches](#58-ähnlich-aufgebaute-patches)
  - [5.9 Rückgängig](#59-rückgängig)
  - [5.10 Woher die automatischen Kategorien kommen](#510-woher-die-automatischen-kategorien-kommen)
- [6 Duplikate](#6-duplikate)
  - [6.1 Was ein Duplikat ist](#61-was-ein-duplikat-ist)
  - [6.2 Duplikate ausblenden](#62-duplikate-ausblenden)
  - [6.3 Eine Korrektur gilt an allen Kopien](#63-eine-korrektur-gilt-an-allen-kopien)
  - [6.4 Die Gesamtzahl über der Detailansicht](#64-die-gesamtzahl-über-der-detailansicht)
- [7 Anhören am G1 und mit dem G1-Emu](#7-anhören-am-g1-und-mit-dem-g1-emu)
  - [7.1 Was man braucht](#71-was-man-braucht)
  - [7.2 Der Verbindungsknopf und das Display](#72-der-verbindungsknopf-und-das-display)
  - [7.3 Der Anhör-Slot](#73-der-anhör-slot)
  - [7.4 G1-Emu](#74-g1-emu)
  - [7.5 Mit NME: direkt verbunden oder am selben G1](#75-mit-nme-direkt-verbunden-oder-am-selben-g1)
  - [7.6 Mit Clavias Editor am selben G1 (Windows)](#76-mit-clavias-editor-am-selben-g1-windows)
  - [7.7 Keine Verbindung](#77-keine-verbindung)
- [8 Arbeitsweg mit eigenen Patches und NME](#8-arbeitsweg-mit-eigenen-patches-und-nme)
  - [8.1 Bearbeiten in NME, speichern unter neuem Namen](#81-bearbeiten-in-nme-speichern-unter-neuem-namen)
  - [8.2 Gleicher Name in anderem Ordner](#82-gleicher-name-in-anderem-ordner)
  - [8.3 Was NME an einer Datei ändern kann](#83-was-nme-an-einer-datei-ändern-kann)
- [9 Sicherung](#9-sicherung)
  - [9.1 Sicherung erstellen](#91-sicherung-erstellen)
  - [9.2 Sicherung zurückspielen](#92-sicherung-zurückspielen)
  - [9.3 Was eine Sicherung enthält](#93-was-eine-sicherung-enthält)
- [10 Häufige Probleme](#10-häufige-probleme)
  - [10.1 Keine Verbindung](#101-keine-verbindung)
  - [10.2 Ein Patch fehlt in der Liste](#102-ein-patch-fehlt-in-der-liste)
  - [10.3 „beschädigt“ beim Anhören](#103-beschädigt-beim-anhören)
  - [10.4 Mac und Windows: die Warnung beim ersten Start](#104-mac-und-windows-die-warnung-beim-ersten-start)
- [11 Rückmeldungen](#11-rückmeldungen)
  - [11.1 Ein Issue auf GitHub](#111-ein-issue-auf-github)
  - [11.2 Die Version aus „Über“](#112-die-version-aus-über)
- [12 Quellen, Lizenz, Dank](#12-quellen-lizenz-dank)

## 1 Was PatchHamster ist

### 1.1 Was PatchHamster kann

PatchHamster ist ein Patch-Manager für den Clavia Nord Modular G1. Es
liest Ihre Patchdateien, ordnet sie in Kategorien und Unterkategorien
ein, macht sie durchsuchbar und findet Patches, die ähnlich aufgebaut
sind. Sie können eigene Kategorien und Tags anlegen und jedem Patch
zuordnen. Mit einem Klick schicken Sie einen Patch in Ihren G1 oder in den
Emulator G1-Emu von Animatek und können ihn gleich spielen (Kapitel 7).

### 1.2 Was PatchHamster nicht macht

- **Es verändert Ihre Patchdateien nicht.** PatchHamster ändert,
  verschiebt und löscht keine Patchdatei in Ihren Leseordnern. Kategorien
  und Ihre eigenen Zuordnungen stehen in einem eigenen Index, nicht in den
  Dateien.
- **Es ist kein Editor.** Um einen Patch zu ändern, öffnen Sie ihn in
  einem Editor wie Animatek NME.

### 1.3 Plattformen und Voraussetzungen

- **Linux:** ein 64-Bit-PC (x86_64) und Python 3.11 oder neuer. Getestet
  im Oktober 2026 unter CachyOS (Arch), Ubuntu 26.04, Linux Mint 22.3,
  Fedora 44 und openSUSE Leap 16.0.
- **Mac:** ein Mac mit Apple Silicon und macOS 26 oder neuer; auf
  Intel-Macs läuft es nicht. Siehe Abschnitt 2.2.1.
- **Windows:** ein 64-Bit-PC (x64). Getestet im November 2026 unter
  Windows 11 (Build 26300) mit einem G1. Andere Windows-Versionen sind
  nicht getestet. Siehe Abschnitt 2.3.1.
- **Bildschirm:** Empfohlen sind 1920 × 1080 oder mehr. Das Fenster
  braucht mindestens rund 1200 Pixel Breite.
- **Zum Anhören am G1:** ein MIDI-Interface am PC-Anschluss des G1, oder
  der G1-Emulator (Kapitel 7).

## 2 Installation

Dieses Kapitel ist nach Betriebssystem gegliedert: Linux (2.1), Mac (2.2),
Windows (2.3).

### 2.1 Linux

#### 2.1.1 Installieren

Für Linux gibt es PatchHamster als Archiv,
`patchhamster-<version>-<commit>.tar.gz`, in dem auch das
Installationsskript `install.sh` liegt. Sie finden es auf der Seite
„Releases“ von https://github.com/alfnot/patchhamster. Entpacken Sie es,
öffnen Sie ein Terminal im entpackten Ordner und führen Sie
`bash install.sh` aus. Das Skript installiert nur für den angemeldeten
Benutzer. Es braucht eine Internetverbindung, weil es beim Installieren
rund 90 MB herunterlädt, vor allem PySide6, die Qt-Oberfläche.
Root-Rechte verlangt es nur, wenn Pakete fehlen, die PatchHamster braucht,
und erst nach Ihrer Zustimmung (Abschnitt 2.1.2). Danach starten Sie
PatchHamster über das Anwendungsmenü oder im Terminal mit
`~/.local/bin/patchhamster`.

Einzelheiten zu den Schritten, zum Platzbedarf und zur Fehlersuche stehen
in [ANLEITUNG.md](../packaging/ANLEITUNG.md). Im Archiv liegt diese Datei
neben `install.sh`.

#### 2.1.2 Wenn die Installation nicht klappt

Fehlen Pakete, die PatchHamster braucht, nennt `install.sh` den Befehl,
der sie installiert, und fragt, ob es ihn ausführen soll. Mit **j** führt
es ihn aus (das System fragt dabei nach Ihrem Passwort) und macht dann mit
der Installation weiter. Mit **n** können Sie den Befehl später selbst
ausführen und `bash install.sh` danach noch einmal starten.

`install.sh` schreibt ein Protokoll: `install-protokoll.txt` neben
`install.sh`. Kann es dort nicht schreiben, legt es
`patchhamster-install-protokoll.txt` im Heimordner an. Hängen Sie es an
Ihr Issue an (Abschnitt 11.1). Es enthält Ihren Benutzernamen und
Heimordner. Ersetzen Sie beides vorher, wenn es nicht öffentlich werden
soll.

#### 2.1.3 AUR

Ein AUR-Paket gibt es noch nicht; es ist geplant.

#### 2.1.4 Entfernen

Öffnen Sie ein Terminal im Ordner mit `install.sh` und führen Sie
`bash install.sh --entfernen` aus. Das entfernt das Programm, seinen
Starter und seinen Menüeintrag. Index, Einstellungen und die Mitschnitte
bleiben.

`bash install.sh --entfernen --alles` löscht auch Index und
Einstellungen. Weil die automatischen Sicherungen (Abschnitt 9.2) und
die Mitschnitte (Abschnitt 11.1) im Ordner des Index liegen, sind sie
dann ebenfalls weg. Das Skript nennt die Ordner zuerst und löscht sie
erst, wenn Sie `ja` tippen. Ihre Patchdateien und Sicherungen, die Sie
selbst anderswo gespeichert haben, bleiben unberührt.

#### 2.1.5 Wo Index und Einstellungen liegen

| | Ordner |
|---|---|
| Index (`g1patchhamster_index.sqlite`) | `~/.local/share/g1patchhamster/` |
| Automatische Sicherungen (Abschnitt 9.2) | `~/.local/share/g1patchhamster/Sicherungen/` |
| Einstellungen (`g1patchhamster.conf`) | `~/.config/g1patchhamster/` |

Ist die Variable `XDG_DATA_HOME` gesetzt, liegt der Ordner des Index
dort statt in `~/.local/share`. Dasselbe gilt für `XDG_CONFIG_HOME` und
den Ordner der Einstellungen, der sonst in `~/.config` liegt.
PatchHamster legt diese Ordner selbst an. Wohin `install.sh` das
Programm legt, steht in [ANLEITUNG.md](../packaging/ANLEITUNG.md).

### 2.2 Mac

#### 2.2.1 Installieren

Für den Mac gibt es PatchHamster als Disk-Image,
`PatchHamster-<version>.dmg`. Es braucht einen Mac mit Apple Silicon
und macOS 26 oder neuer. Auf Intel-Macs läuft es nicht, unabhängig von der
macOS-Version. Getestet im November 2026 unter macOS 27.2 und 27.2.1
(unter 27.2.1 auch mit einem G1). Sie finden das Disk-Image auf der Seite
„Releases“ von https://github.com/alfnot/patchhamster.

Öffnen Sie das `.dmg` und ziehen Sie PatchHamster wie gewohnt auf
„Applications“ (im Finder „Programme“). Ist Ihr Benutzerkonto kein
Administratorkonto, verlangt macOS dafür Name und Passwort eines
Administrators. Haben Sie keinen Zugang zu einem Administratorkonto,
ziehen Sie PatchHamster stattdessen in den Ordner `~/Applications` in
Ihrem Heimordner. Legen Sie ihn an, falls es ihn noch nicht gibt. Beim
ersten Start zeigt macOS eine Warnung. Wie Sie daran vorbeikommen, steht
in Abschnitt 10.4.

#### 2.2.2 Entfernen

Beenden Sie PatchHamster und ziehen Sie es aus dem Ordner, in dem es liegt
(`~/Applications` oder `/Applications`, Abschnitt 2.2.1), in den
Papierkorb. Damit ist das Programm entfernt. Index, Einstellungen und die
Mitschnitte bleiben.

Um auch den Index zu entfernen, löschen Sie den Ordner
`~/Library/Application Support/g1patchhamster/`. Darin liegen auch die
automatischen Sicherungen (Abschnitt 9.2) und die Mitschnitte
(Abschnitt 11.1), sie sind dann ebenfalls weg. Um die Einstellungen zu
löschen, geben Sie im Terminal
`defaults delete com.g1patchhamster.g1patchhamster` ein. Liegt die
Datei `com.g1patchhamster.g1patchhamster.plist` danach noch in
`~/Library/Preferences/`, löschen Sie sie. Ihre Patchdateien und
Sicherungen, die Sie selbst anderswo gespeichert haben (etwa im Ordner
Dokumente), bleiben unberührt.

In `~/Library/Preferences/` legt macOS für PatchHamster ausserdem die
Datei `io.github.alfnot.patchhamster.plist` an. Darin stehen
Einstellungen von macOS selbst, nicht von PatchHamster;
`io.github.alfnot.patchhamster` ist die Kennung des Programms. Liegt
die Datei dort, löschen Sie sie auf dieselbe Weise, mit
`defaults delete io.github.alfnot.patchhamster`. Die Datei
`com.qtproject.plist` im selben Ordner stammt von Qt, einer Bibliothek,
auf der PatchHamster aufbaut. Lassen Sie diese Datei liegen.

#### 2.2.3 Wo Index und Einstellungen liegen

| | Ordner |
|---|---|
| Index (`g1patchhamster_index.sqlite`) | `~/Library/Application Support/g1patchhamster/` |
| Automatische Sicherungen (Abschnitt 9.2) | `~/Library/Application Support/g1patchhamster/Sicherungen/` |
| Einstellungen (`com.g1patchhamster.g1patchhamster.plist`) | `~/Library/Preferences/` |

Eine Sicherung (Abschnitt 9.1) können Sie im Ordner Dokumente
speichern, ohne dass macOS nach einer Erlaubnis fragt.

### 2.3 Windows

#### 2.3.1 Installieren

Für Windows gibt es PatchHamster als Installationsprogramm,
`PatchHamster-<version>-setup.exe`. Es installiert PatchHamster nur für
den angemeldeten Benutzer und fragt nicht nach Administratorrechten.
Sie finden es auf der Seite „Releases“ von
https://github.com/alfnot/patchhamster.

Doppelklicken Sie auf das Installationsprogramm. Es kann sein, dass
Windows zuerst eine Warnung zeigt. Wie Sie daran vorbeikommen, steht in
Abschnitt 10.4. Das Installationsprogramm fragt, in welcher Sprache es
laufen soll, und zeigt die Lizenz, der Sie zustimmen (Kapitel 12).
PatchHamster kommt in den Ordner `%LOCALAPPDATA%\Programs\PatchHamster`
(zum Beispiel `C:\Users\<Name>\AppData\Local\Programs\PatchHamster`)
und bekommt einen Eintrag im Startmenü. Von dort starten Sie es.

PatchHamster braucht die Microsoft Visual C++ Runtime (x64). Nach dem
Kopieren prüft das Installationsprogramm, ob sie vorhanden und neu
genug ist. Wenn nicht, sagt es das und bietet an, sie bei Microsoft
herunterzuladen und zu installieren. Windows fragt dann nach der
Zustimmung eines Administrators, bei einem Konto ohne
Administratorrechte nach dessen Passwort. Haben Sie keine
Internetverbindung oder lehnen Sie ab, zeigt das Installationsprogramm
den Link zur Laufzeit. Installiert wird PatchHamster so oder so, es
startet aber nicht ohne die Laufzeit.

Das Installationsprogramm legt kein Symbol auf den Desktop, lässt die
Einstellungen von PatchHamster in Ruhe und rührt Ihre Patchdateien
nicht an. Getestet ist die Installation in einem Konto mit
Administratorrechten und in einem Standardkonto ohne diese Rechte.

#### 2.3.2 Entfernen

Beenden Sie PatchHamster und deinstallieren Sie es in den Einstellungen
von Windows unter Apps > Installierte Apps. Das entfernt das Programm,
seinen Ordner und seinen Eintrag im Startmenü. Index, Einstellungen und
die Mitschnitte bleiben.

Um auch den Index zu entfernen, löschen Sie den Ordner
`%LOCALAPPDATA%\g1patchhamster`. Darin liegen auch die automatischen
Sicherungen (Abschnitt 9.2) und die Mitschnitte (Abschnitt 11.1), sie
sind dann ebenfalls weg. Die Einstellungen liegen in der Registry unter
`HKEY_CURRENT_USER\Software\g1patchhamster`. Löschen Sie diesen Schlüssel,
um sie zu entfernen. Ihre Patchdateien und Sicherungen, die Sie selbst
anderswo gespeichert haben, bleiben unberührt.

#### 2.3.3 Wo Index und Einstellungen liegen

| | Ordner |
|---|---|
| Index (`g1patchhamster_index.sqlite`) | `%LOCALAPPDATA%\g1patchhamster\` |
| Automatische Sicherungen (Abschnitt 9.2) | `%LOCALAPPDATA%\g1patchhamster\Sicherungen\` |
| Einstellungen | in der Registry unter `HKEY_CURRENT_USER\Software\g1patchhamster\g1patchhamster` |

`%LOCALAPPDATA%` ist der Ordner `AppData\Local` in Ihrem
Benutzerordner, zum Beispiel `C:\Users\<Name>\AppData\Local`. Das
Programm selbst liegt in `%LOCALAPPDATA%\Programs\PatchHamster`
(Abschnitt 2.3.1).

## 3 Erste Schritte

1. **Auf Deutsch umstellen:** PatchHamster startet englisch. Wählen Sie
   unter *Edit → Settings…* im Rahmen *Language* **Deutsch**. Die
   Umstellung gilt sofort.
2. **Leseordner eintragen:** Öffnen Sie *Bearbeiten → Einstellungen…* und
   klicken Sie im Rahmen *Ordner* auf **Hinzufügen…**. Solange noch kein
   Ordner eingetragen ist, geht das auch mit dem Knopf
   **Ordner hinzufügen…** im leeren Fenster. Suchen Sie dann über
   **Wählen…** den Ordner mit Ihren `.pch`-Dateien aus.
3. **Einlesen:** Setzen Sie den Haken „Die Patches aus diesem Ordner
   werden eingelesen“ und klicken Sie auf **Übernehmen**. Das Einlesen
   beginnt sofort.
4. **Den ersten Patch anhören:** Klicken Sie auf den Pfeil **▾** im
   Verbindungsknopf, wählen Sie den MIDI-Port Ihres Interfaces und klicken
   Sie auf den Knopf, um zu verbinden. Manchmal braucht es zwei bis drei
   Versuche, bis der Knopf **connected** zeigt. Klappt es dann noch nicht,
   hilft Abschnitt 10.1. Klicken Sie danach auf den Kopfhörer in der Zeile
   eines Patches.

**Am Mac** steht der Eintrag *Einstellungen…* (englisch *Settings…*) im
Menü *PatchHamster* und lässt sich auch mit ⌘, (Befehlstaste und Komma)
öffnen. Das gilt überall, wo dieses Handbuch *Bearbeiten →
Einstellungen…* oder *Edit → Settings…* nennt.

Mehr dazu steht in Kapitel 4 (Leseordner und Einlesen) und Kapitel 7
(Anhören). Die README zeigt dieselben Schritte mit Bildern, ab
[Erste Schritte](../README.md#erste-schritte).

## 4 Leseordner und Einlesen

### 4.1 Leseordner

PatchHamster liest Patches aus Ordnern, die Sie selbst wählen: zum
Beispiel das Original-Archiv, eigene Sammlungen oder beides. Wie die
Ordner aufgebaut sind, spielt keine Rolle. Sie verwalten sie unter
*Bearbeiten → Einstellungen…* im Rahmen *Ordner*, mit **Hinzufügen…**,
**Bearbeiten…** und **Entfernen**. Möglich sind bis zu 20 Ordner.

Bei einem neuen Ordner ist noch kein Haken gesetzt. Setzen Sie den Haken
„Die Patches aus diesem Ordner werden eingelesen“. Der Haken „Neue und
geänderte Patches in diesem Ordner werden bei jedem Start übernommen“
setzt sich dann von selbst (Abschnitt 4.2). Der *Anzeigename* ist der
Name, unter dem PatchHamster den Ordner führt, zum Beispiel in seinen
Rückfragen. Zwei Ordner können nicht denselben Anzeigenamen haben.

PatchHamster liest einen Ordner mit allen Unterordnern, egal wie tief
sie verschachtelt sind.

### 4.2 Was beim Start gelesen wird, und „Jetzt aktualisieren“

Wenn Sie einen Leseordner hinzufügen und auf **Übernehmen** klicken,
beginnt das Einlesen sofort. Das Hauptfenster zeigt den Fortschritt.

Ist beim Ordner der Haken „Neue und geänderte Patches in diesem Ordner
werden bei jedem Start übernommen“ gesetzt, prüft PatchHamster den Ordner
bei jedem Start. Neue und geänderte Patches kommen in die Liste, gelöschte
verschwinden. Ohne Haken wird der Ordner nur einmal eingelesen, nämlich
beim Hinzufügen.

**Jetzt aktualisieren** (unter der Ordnerliste) liest die Ordner mit
Haken neu ein und ordnet alle Patches neu in die Kategorien ein. Ordner
ohne Haken werden dabei nicht gelesen. Sie brauchen das selten, am ehesten
dann, wenn PatchHamster beim Start eine Änderung nicht bemerkt hat.

### 4.3 Welche Patches erscheinen, welche nicht

- **Gelesen** werden alle Dateien mit der Endung `.pch`, gross oder
  klein geschrieben, in einem Leseordner und seinen Unterordnern.
- **In der Liste** stehen Patchdateien der Fassung **2** oder **3**
  (2.00, 2.10, 3.0, 3.03). Patches ohne Kategorie stehen anfangs nicht
  in der Liste. Mit dem Haken „Alle Patches anzeigen (auch die ohne
  Kategorie)“ in der Leiste sehen Sie sie (Abschnitt 5.3).
- **Ausblenden** lassen sich die Patches der Fassung 2 (in der Spalte
  *Format* „2.10“): unter *Bearbeiten → Einstellungen…* im Rahmen *Liste*
  mit **2.10-Patches ausblenden**. Der Haken ist anfangs nicht gesetzt.
- **In der Liste, aber nicht sendbar:** ein Patch, der sich lesen lässt,
  aber korrupte Werte enthält. PatchHamster sendet ihn nicht an den G1 und
  meldet ihn beim Anhören als beschädigt.

### 4.4 `archive.zip` und die Sammlungen

PatchHamster bringt keine Patches mit. Eine gute Quelle ist das
[Nord Modular Classic Archive](https://electro-music.org/nm_classic/),
das auch das ganze Archiv als eine Datei anbietet, `archive.zip`. Laden
Sie die Datei herunter, entpacken Sie sie und tragen Sie den entpackten
Ordner `archive` als Leseordner ein.

Im Archiv liegen zwei von Hand sortierte Sammlungen. PatchHamster
erkennt sie in einem Leseordner, egal wie tief sie dort liegen, an
ihrem Namen oder an den Ordnern darin. Ihre Ordner bestimmen dann die
Kategorien.

### 4.5 Umbenennen und Verschieben

**Vor dem Einlesen** dürfen Ihre Ordner heissen und liegen, wie Sie
wollen. Das gilt auch für die Ordner der beiden Sammlungen.

**Nach dem Einlesen:**

- Eine umbenannte oder verschobene Patchdatei wird beim nächsten Start
  übernommen (wenn ihr Ordner den Haken aus Abschnitt 4.2 hat) oder mit
  **Jetzt aktualisieren**. Die Kategorien und Tags, die Sie selbst
  zugeordnet haben, und die automatischen Kategorien, die Sie entfernt
  haben, gehen mit. PatchHamster findet sie über den Inhalt der Datei,
  auch wenn sie in einen anderen Leseordner verschoben wurde.
- Ein **selbst gesetzter Autor** geht nicht mit. Er gehört zur Datei an
  ihrem alten Ort und steht danach unter *Bearbeiten → Zuordnungen ohne
  Patch…*.
- Verschwindet eine Datei, weil sie aus den Leseordnern verschoben
  wurde oder ihr Laufwerk nicht eingesteckt ist, verschwindet auch ihr
  Patch aus der Liste. Was Sie ihm zugeordnet haben, bleibt erhalten
  und gilt wieder, sobald die Datei zurück ist: am selben Ort, oder mit
  gleichem Inhalt an einem anderen (ein Autor nur am selben Ort).
- Ein Patch, den Sie bearbeiten und unter demselben Namen am selben Ort
  speichern, behält, was Sie ihm zugeordnet haben.
- Lassen Sie die Ordner **in** den beiden Sammlungen, wie sie sind.
  Ihre Namen sind die Kategorien.

### 4.6 Einen Leseordner entfernen

Wählen Sie den Ordner im Rahmen *Ordner* und klicken Sie auf
**Entfernen**. PatchHamster fragt einmal nach, dann verschwinden die
Patches dieses Ordners aus der Liste.

Was Sie in diesem Ordner selbst zugeordnet haben, wird nicht gelöscht.
Es gilt wieder, wenn Sie den Ordner später erneut eintragen. Bis dahin
steht es unter *Bearbeiten → Zuordnungen ohne Patch…*, und dort können
Sie es auch löschen. Soll es sofort gelöscht werden, setzen Sie in der
Rückfrage den Haken „Gleich mitlöschen“. Achtung: Die selbst zugeordneten
Kategorien (auch die entfernten) und Tags werden dann auch an
Duplikaten in anderen Ordnern gelöscht. Das lässt sich nicht rückgängig
machen.

## 5 Suchen, Filtern, Kategorien

### 5.1 Das Fenster im Überblick

Das Fenster hat drei Spalten. Links steht die Leiste mit den Filtern
(Abschnitt 5.3). In der Mitte steht die Liste der Patches mit dem
Suchfeld darüber (Abschnitt 5.2). Rechts sehen Sie die Detailansicht
des Patches, den Sie in der Liste anklicken (Abschnitt 5.4). Über den
Spalten finden Sie das Display des G1 und den Verbindungsknopf
(Abschnitt 7.2).

![Das Hauptfenster: links die Leiste, in der Mitte die Liste, rechts die Detailansicht des gewählten Patches.](images/handbook-main-window.png)

*Das Hauptfenster: links die Leiste, in der Mitte die Liste, rechts die Detailansicht des gewählten Patches.*

Die Ränder der Leiste und der Detailansicht können Sie mit der Maus
verschieben, ebenso die Breite der Spalten *Name* und *Autor* in der
Liste. PatchHamster merkt sich diese Breiten für den nächsten Start.
Um die voreingestellten Breiten wiederherzustellen, klicken Sie mit der
rechten Maustaste auf die Spaltenköpfe der Liste und wählen „Breiten von
Leiste und Spalten zurücksetzen“.

Bleibt der Mauszeiger auf einem Knopf, einer Zahl oder einer Zeile
stehen, erscheint eine kurze Erklärung (ein Tooltip). Stört Sie das,
schalten Sie die Tooltips unter *Bearbeiten → Einstellungen…* im Rahmen
*Sprache* mit **Tooltips anzeigen** ab. Die Änderung gilt sofort.

### 5.2 Suchfeld

Das Suchfeld über der Liste sucht in den Dateinamen und den Autoren.
Gross- und Kleinschreibung spielen keine Rolle. Mehrere Wörter gelten als
ein zusammenhängender Text: „ADD Atmo“ findet die Namen, die genau „ADD
Atmo“ enthalten.

Mit einem Vorsatz sucht ein Wort nur an einer Stelle:

- `autor:` sucht nur im Autor;
- `modul:` sucht nur in den Modulen des Patches;
- `tag:` sucht nur in den Tags.

Die englischen Schreibweisen `author:` und `module:` funktionieren
genauso, in beiden Sprachen des Programms. Schreiben Sie den Suchbegriff
direkt hinter den Doppelpunkt, ohne Leerzeichen. Ein Teil des Wortes
genügt: `tag:mel` findet auch „mellow“. Zwei Begriffe mit demselben
Vorsatz müssen beide passen, `modul:mixer modul:vocoder` findet also die
Patches, die beides enthalten. Vorsatz und freien Text können Sie
mischen, zum Beispiel „modul:Vocoder bass“.

Die Suche wirkt zusammen mit den Filtern der Leiste. Die Liste zeigt
die Patches, die zu allem passen.

### 5.3 Die Leiste: Kategorien, Begriffe, Tags, Merkmale, Module

Die Leiste grenzt die Liste ein. Ihre Rahmen wirken zusammen mit der
Suche (Abschnitt 5.2), die Liste zeigt also die Patches, die zu allem
passen. **Filter zurücksetzen** ganz unten setzt alle Rahmen auf den
Anfangszustand zurück und leert das Suchfeld.

**Kategorien.** In der linken Liste stehen die **Hauptkategorien**:
Bass, Lead, Pad, Drum, Keys und so weiter. „Synth“ über einigen davon ist
nur eine Überschrift, keine Hauptkategorie. „Other“ in dieser Gruppe ist
dagegen eine Hauptkategorie: Im Archiv heisst ihr Ordner „Synth“, und so
nennt ihn auch ihr Tooltip. Ein Klick wählt eine Hauptkategorie, ein
zweiter hebt die Wahl wieder auf. Sie können mehrere wählen, die Liste
zeigt dann die Patches, die alle gewählten Kategorien tragen.

Die rechte Liste zeigt die Begriffe einer gewählten Hauptkategorie,
jeden mit seinen feineren Begriffen darunter, zum Beispiel Instrumente
› Voice › Choir. Ein Klick wählt einen Eintrag, Strg+Klick fügt einen
hinzu oder nimmt ihn weg. Mehrere Einträge einer Hauptkategorie gelten
als entweder–oder, und ein Begriff schliesst seine feineren Begriffe
ein. „ohne Begriff“ listet die Patches der Hauptkategorie, die darin
keinen Begriff tragen.

![Die Leiste mit der gewählten Hauptkategorie Keys: rechts ihre Begriffe, jeder mit seinen feineren Begriffen darunter.](images/handbook-sidebar-categories.png)

*Die Leiste mit der gewählten Hauptkategorie Keys: rechts ihre Begriffe, jeder mit seinen feineren Begriffen darunter.*

„ohne Kategorie“ listet nur die Patches ohne jede Kategorie. Wenn Sie
es wählen, ist die Wahl der Hauptkategorien aufgehoben, und umgekehrt
hebt die Wahl einer Hauptkategorie „ohne Kategorie“ auf. Solange keine
Hauptkategorie gewählt ist, stehen die Patches ohne Kategorie nicht in
der Liste, es sei denn, der Haken „Alle Patches anzeigen (auch die ohne
Kategorie)“ ist gesetzt. „Eigene Kategorien“, also Ihre eigenen
Kategorien (Abschnitt 5.6), ist die letzte Zeile.

Die Zahl neben einer Zeile zeigt, wie viele Patches ein Klick darauf
listen würde, wenn die Suche und die anderen Rahmen so bleiben, wie sie
gerade sind. Mit „Duplikate ausblenden“ zählen Duplikate einmal, ohne
den Haken zählt jede Datei (Kapitel 6).

**Tags** und **Merkmale.** Ein gewählter Tag oder ein gewähltes Merkmal
muss im Patch vorkommen. Wählen Sie mehrere, müssen alle vorkommen. Die
Merkmale sind am Patch gemessen, nicht geschätzt.

**Zuverlässigkeit.** Jede automatische Kategorie und jeder Tag hat eine
Zuverlässigkeit (Abschnitt 5.10). Nehmen Sie eine Stufe weg, zählen die
Kategorien und Tags dieser Stufe nicht mehr. Ein Patch, dessen
Kategorien alle eine solche Stufe haben, verschwindet aus der Liste.
Ein Tag dieser Stufe wird nicht mehr gezeigt, und `tag:` findet ihn
nicht (Abschnitt 5.2), sein Patch bleibt aber. Ihre eigenen Kategorien
zählen immer.

**Quelle** listet die Leseordner (Abschnitt 4.1). Nehmen Sie bei einem
den Haken weg, verschwinden seine Patches aus der Liste.

**Module** ist kein Filter. Der Rahmen erklärt die Farben des Streifens
vor jedem Namen in der Liste. Der Streifen zeigt die Module des
Patches, mit einer Farbe für jede Art von Modul.

### 5.4 Die Detailansicht

Die Detailansicht zeigt den Patch, den Sie in der Liste anklicken. Der
Block zum Bearbeiten ganz oben ist in Abschnitt 5.5 beschrieben,
**Ähnliche suchen** in Abschnitt 5.8.

Jede Kategorie des Patches zeigt ihre Zuverlässigkeit als Punkte und
daneben oder darunter, woher sie kommt (Abschnitt 5.10). Was die Punkte
bedeuten, erklärt der Rahmen *Zuverlässigkeit* in der Leiste (Abschnitt
5.3). Bei einer Kategorie kann stehen:

- „selbst zugeordnet“: Sie haben sie selbst zugeordnet (Abschnitt 5.5);
- „ersetzt durch die selbst zugeordnete Kategorie“: eine automatische
  Kategorie, die nicht zählt, weil Sie in derselben Hauptkategorie eine
  zugeordnet haben (Abschnitt 5.5);
- „entfernt“: eine automatische Kategorie, die Sie mit ihrem × entfernt
  haben (Abschnitt 5.5).

![Ein Patch mit drei Kategorien: Die Punkte zeigen die Zuverlässigkeit, die Zeile darunter, woher die Kategorie kommt.](images/handbook-detail-categories.png)

*Ein Patch mit drei Kategorien: Die Punkte zeigen die Zuverlässigkeit, die Zeile darunter, woher die Kategorie kommt.*

Ein Autor mit dem Vermerk „aus einem Duplikat“ stammt nicht aus dem
Pfad der Datei selbst. PatchHamster hat ihn von einem Duplikat der
Datei übernommen (Kapitel 6).

### 5.5 Kategorie, Tag und Autor bearbeiten; der Rahmen an der Zelle

Ist eine automatische Kategorie falsch oder fehlt sie, ordnen Sie
selbst eine zu. Unter „Kategorie, Tag und Autor bearbeiten“ wählen Sie
eine Kategorie und darunter einen Begriff. Auch „ohne Begriff“ ist eine
gültige Wahl. Dazu können Sie einen Tag wählen oder einen eigenen
tippen und einen Autor eintragen. **Zuordnen** setzt alles, was Sie
ausgefüllt haben, in einem Schritt. Die Eingabetaste im Feld für den
Tag oder den Autor tut dasselbe.

Ist nichts ausgewählt, gilt das für den angezeigten Patch und seine
Duplikate (Kapitel 6). Haben Sie in der Liste Patches ausgewählt, gilt
es nach einer Rückfrage für diese. **Entfernen…** nimmt den
ausgewählten Patches dann weg, was in den Feldern steht. Über das
Kontextmenü eines Patches können Sie alle Patches seines Ordners
auswählen.

Eine Kategorie, die Sie zuordnen, hat in ihrer Hauptkategorie Vorrang.
Die automatischen Kategorien derselben Hauptkategorie zählen dann nicht
mehr. Sie sind nur ausgeblendet, nicht gelöscht. Entfernen Sie die
letzte, die Sie dort selbst zugeordnet haben, gelten sie wieder.

Eine falsche automatische Kategorie können Sie mit ihrem × entfernen.
Sie kommt beim Einlesen nicht wieder, und das gilt an allen Duplikaten.
Mit **↶** gilt sie wieder.

Ein selbst gesetzter Autor gilt nur an dieser einen Datei (Abschnitt
6.3).

**Der Rahmen an der Zelle.** Ein Doppelklick auf die Kategorien oder
den Autor eines Patches, F2 oder der Stift-Knopf in der Zelle der
Kategorien öffnet unter der Zeile einen Rahmen. Er ist nur für
Kategorien da und gilt für diesen einen Patch und seine Duplikate, auch
wenn andere Patches ausgewählt sind. Wenn Sie ins zweite Feld tippen,
sucht es in allen Begriffen aller Hauptkategorien, auch in Ihren
eigenen Kategorien, und ein Treffer füllt beide Felder. Das × an einer
Kategorie merkt sie zum Entfernen vor, ein zweites × hebt das wieder
auf. Die Eingabetaste schreibt alles in einem Schritt. Esc schliesst
den Rahmen, ohne etwas zu schreiben, und ein Klick daneben auch. Strg+Z
nimmt den Schritt zurück (Abschnitt 5.9).

![Der Rahmen an der Zelle, offen unter der Zeile: Das × an einer Kategorie merkt sie zum Entfernen vor.](images/handbook-cell-frame.png)

*Der Rahmen an der Zelle, offen unter der Zeile: Das × an einer Kategorie merkt sie zum Entfernen vor.*

Solange die Leseordner eingelesen werden, können Sie nichts zuordnen.

### 5.6 Eigene Kategorien

Zusätzlich zu den festen Kategorien können Sie eigene anlegen, zum
Beispiel für ein Live-Set. Sie stehen unter „Eigene Kategorien“ und
werden wie jede andere Kategorie zugeordnet (Abschnitt 5.5).

Zum Anlegen wählen Sie unter „Kategorie, Tag und Autor bearbeiten“ im
ersten Feld „Eigene Kategorien“ und im zweiten „+ Neue eigene
Kategorie…“. PatchHamster fragt nach dem Namen, legt die Kategorie an
und ordnet sie dem angezeigten Patch zu, oder nach einer Rückfrage den
ausgewählten Patches. Im Rahmen an der Zelle wählen Sie „Eigene
Kategorien“, tippen den neuen Namen ins zweite Feld und drücken die
Eingabetaste.

*Bearbeiten → Eigene Kategorien…* listet Ihre eigenen Kategorien, mit
**Neu…**, **Umbenennen…** und **Löschen…**.

Anlegen, Umbenennen und Löschen sind je ein Schritt von Rückgängig
(Abschnitt 5.9).

### 5.7 Zuordnungen ohne Patch

Was Sie selbst zugeordnet oder entfernt haben, bleibt im Index, auch
wenn PatchHamster den Patch nicht mehr findet, zum Beispiel weil ein
Laufwerk nicht eingesteckt ist oder ein Ordner nicht mehr eingelesen
wird. Es gilt wieder, wenn der Patch zurück ist (Abschnitt 4.5).

*Bearbeiten → Zuordnungen ohne Patch…* listet diese Einträge, jeden mit
seinem Grund. Dort können Sie sie löschen: Wählen Sie die Zeilen („Alle
mit diesem Grund wählen“ hilft dabei) und drücken Sie **Ausgewählte
endgültig löschen…**. Ein Duplikat in einem anderen Ordner behält seine
Kategorien und Tags.

Nach einem solchen Löschen nimmt Strg+Z auch die Änderungen davor nicht
mehr zurück.

### 5.8 Ähnlich aufgebaute Patches

Klicken Sie mit der rechten Maustaste auf einen Patch und wählen Sie
„Ähnlich aufgebaute Patches suchen“, oder drücken Sie **Ähnliche
suchen** in der Detailansicht. PatchHamster ordnet die Patches dann
danach, wie ähnlich sie aufgebaut sind, also welche Module sie
enthalten und wie diese verkabelt sind. Die Werte der Parameter werden
nicht verglichen.

Die Liste zeigt bis zu 50 Vorschläge, die ähnlichsten zuerst. Duplikate
des Patches und Duplikate unter den Vorschlägen fallen weg. Verglichen
werden nur die Patches, die zur Suche und zu den Filtern passen. Wenn
Sie ähnliche Bässe suchen, wählen Sie also zuerst diese Kategorie.
**Zur Liste** beendet die Vorschläge.

Bei einem Patch ohne ein einziges Modul gibt es nichts zu vergleichen.

### 5.9 Rückgängig

*Bearbeiten → Rückgängig* oder Strg+Z nimmt die letzte Änderung zurück,
die Sie selbst gemacht haben: eine Zuordnung, ein Entfernen, eine
Eingabetaste im Rahmen an der Zelle, oder das Anlegen, Umbenennen oder
Löschen einer eigenen Kategorie. Eine Änderung an mehreren ausgewählten
Patches ist ein Schritt. Sie können Schritt für Schritt zurückgehen,
bis zum Start des Programms. Wenn Sie PatchHamster beenden, sind die
Schritte weg. Wiederholen gibt es nicht. Auch die Meldung nach einer
Änderung hat einen Knopf **Rückgängig**. Am Mac ist die Taste ⌘Z
(Befehlstaste und Z), hier und überall, wo dieses Handbuch Strg+Z
nennt.

Endgültiges Löschen lässt sich nicht rückgängig machen. Das betrifft
*Bearbeiten → Zuordnungen ohne Patch…* (Abschnitt 5.7) und den Haken
„Gleich mitlöschen“ beim Entfernen eines Leseordners (Abschnitt 4.6).
Danach lassen sich auch die Änderungen davor nicht mehr rückgängig
machen.

### 5.10 Woher die automatischen Kategorien kommen

PatchHamster ordnet jeden Patch ein, den es liest. Dabei geht es diese
Fragen der Reihe nach durch:

1. Liegt der Patch in einer der beiden von Hand sortierten Sammlungen
   (Abschnitt 4.4)? Dann gibt sein Ordner dort die Kategorie.
2. Liegt in einer solchen Sammlung in Ihren Leseordnern ein Patch mit
   gleichem Inhalt? Dann gilt dessen Kategorie.
3. Kennt die Referenztabelle den Inhalt? Dann gilt die Kategorie der
   Tabelle.
4. Wenn nicht, schätzt PatchHamster nach dem Dateinamen und den
   Modulen.
5. Hilft auch das nicht, bleibt der Patch ohne Kategorie: „ohne
   Kategorie“.

Die Referenztabelle wird mit PatchHamster mitgeliefert. Sie hält für
jeden Inhalt der beiden Sammlungen fest, in welche Kategorien und Tags
er sortiert wurde, in PatchHamsters eigenen Worten. Darum werden
Patches auch dann eingeordnet, wenn Sie die Sammlungen nicht haben.
Liegen sie in einem Leseordner, werden sie zuerst gefragt.

Jede automatische Kategorie hat eine Zuverlässigkeit: hoch, mittel oder
niedrig. Kategorien aus den Sammlungen und aus der Tabelle sind hoch
oder mittel. Eine Schätzung ist niedrig und oft falsch, korrigieren Sie
sie dann selbst (Abschnitt 5.5).

Woher Sammlungen und Tabelle stammen, steht in Kapitel 12.

## 6 Duplikate

### 6.1 Was ein Duplikat ist

Zwei Dateien sind Duplikate, wenn sie Byte für Byte gleich sind, egal
wie sie heissen und wo sie liegen. Dateien, die sich in einem einzigen
Byte unterscheiden, sind keine Duplikate, auch wenn sie gleich klingen.
Das trifft zum Beispiel auf eine Kopie mit anderen Zeilenenden zu oder
auf einen Patch, der bearbeitet und neu gespeichert wurde.

### 6.2 Duplikate ausblenden

**Duplikate ausblenden** finden Sie unter *Bearbeiten →
Einstellungen…*, im Rahmen *Liste*. Der Haken ist von Anfang an
gesetzt, und die Liste zeigt dann jeden Patch einmal, egal wie viele
gleiche Dateien es gibt. Haben Sie an einer der Kopien selbst einen
Autor gesetzt, zeigt die Liste diese Kopie.

Ohne den Haken steht jede Datei in der Liste, auch die Duplikate, und
ein Duplikat trägt am rechten Ende seines Namens eine kleine Marke.

### 6.3 Eine Korrektur gilt an allen Kopien

Was Sie einem Patch zuordnen oder bei ihm entfernen, gilt für alle
seine Kopien, auch für solche, die später dazukommen. Die einzige
Ausnahme ist ein selbst gesetzter Autor, er gilt nur an dieser einen
Datei.

### 6.4 Die Gesamtzahl über der Detailansicht

Solange „Duplikate ausblenden“ gesetzt ist, zählt die Zahl rechts über
der Detailansicht Patches, nicht Dateien, und jedes Duplikat zählt nur
einmal. Darum ist sie dann kleiner als die Zahl der Dateien in Ihren
Leseordnern. Ohne den Haken zählt sie Dateien. Fahren Sie mit der Maus
über die Zahl, sehen Sie beide (bei eingeschalteten Tooltips).

## 7 Anhören am G1 und mit dem G1-Emu

### 7.1 Was man braucht

- **Einen G1 und ein MIDI-Interface:** das Interface am Rechner, mit
  zwei MIDI-Kabeln verbunden mit dem PC-Anschluss des G1, also dem
  Anschluss für den Editor. Sie brauchen beide Kabel, PC IN und PC OUT.
- **Oder den Emulator G1-Emu** statt eines G1 (Abschnitt 7.4).

Wie Sie den Port wählen und verbinden, steht mit einem Bild in Abschnitt
7.2 und in der [README](../README.md), Abschnitt „Am G1 (Hardware oder
G1-Emulation) anhören“.

### 7.2 Der Verbindungsknopf und das Display

Der Verbindungsknopf sagt mit einem Wort, wie es um die Verbindung
steht: **disconnected**, **connect**, **checking…**, **connected** oder
**not connected**. Diese Wörter sind in beiden Sprachen des Programms
englisch.

Den Port wählen Sie mit dem Pfeil **▾** im Knopf, mit einem Rechtsklick
darauf oder mit F4. Zur Wahl stehen der MIDI-Port Ihres Interfaces, der
PC-Port des G1-Emu (Abschnitt 7.4) oder „Animatek NME“ (Abschnitt 7.5).
PatchHamster merkt sich den Port für den nächsten Start, verbindet aber
nicht von selbst. Nach dem Start ist der Knopf blau, **connect**, und
ein Klick verbindet. Ein Klick auf grünes **connected** trennt. Wird
der Knopf rot, **not connected**, hilft Abschnitt 10.1 weiter.

![Verbunden: Der Knopf ist grün, das Display zeigt den Anhör-Slot mit seinem Patch und das Interface mit der Firmware des G1.](images/first-steps-4-listen.png)

*Verbunden: Der Knopf ist grün, das Display zeigt den Anhör-Slot mit seinem Patch und das Interface mit der Firmware des G1.*

Das Display hat zwei Zeilen. Die erste zeigt den Anhör-Slot mit dem
Patch darin. Die zweite zeigt die Verbindung: das Interface und die
Firmware des G1, oder „G1-Mods v3.09“, wenn auf dem G1 das
Betriebssystem von G1-Mods läuft. Senden Sie über NME (Abschnitt 7.5),
nennt die zweite Zeile den Port von NME und die Version des
Betriebssystems, die NME für den Synth an diesem Port nennt, zum
Beispiel „NME 2 · NM v3.03“, oder „NME 2 · G1-Mods v3.09“ mit dem
Betriebssystem von G1-Mods. Nennt NME für diesen Port keine Version,
steht dort „Animatek NME · Port 2“.

PatchHamster liest die Namen der Slots beim Verbinden und jedes Mal,
wenn ein Patch angekommen ist. Einen Patch, den Sie am G1 selbst laden,
zeigt das Display deshalb erst beim nächsten dieser Zeitpunkte.
„unbekannt“ heisst, dass PatchHamster nicht weiss, was im Slot liegt,
zum Beispiel vor dem Verbinden oder wenn Sie über NME senden (Abschnitt
7.5). „leer“ heisst, dass der G1 den Slot als leer gemeldet hat.

### 7.3 Der Anhör-Slot

Der G1 hält vier Patches zugleich, in den Slots A bis D. Anhören lädt
den Patch in einen davon, den Anhör-Slot, und überschreibt den Patch,
der dort geladen ist. Nehmen Sie also einen Slot, dessen Patch Sie
nicht brauchen.

Den Slot wählen Sie mit den Knöpfen A bis D neben dem Display. Nach
jedem Start ist D gewählt. Wenn Sie am G1 selbst einen Slot wählen,
ändert das den Anhör-Slot nicht.

Klicken Sie dann auf den Kopfhörer in der Zeile eines Patches, oder
wählen Sie im Kontextmenü „Auf dem G1 anhören“. Der Kopfhörer wird
gelb, während der Patch gesendet wird, grün, wenn er angekommen ist,
und rot, wenn nicht. Danach spielen Sie den G1 wie gewohnt, über eine
Tastatur oder über MIDI. Gesendet wird immer ein Patch nach dem
anderen.

Was mit einem Patch ist, den PatchHamster nicht sendet, steht in
Abschnitt 10.3.

### 7.4 G1-Emu

G1-Emu ist ein Emulator des G1, der auf dem Rechner läuft. Die README
verweist darauf. Damit brauchen Sie weder einen G1 noch ein Interface.

Starten Sie G1-Emu, bevor Sie den Port wählen, denn der Dialog zeigt
nur die Ports, die es in dem Moment gibt, in dem er sich öffnet. Wählen
Sie den PC-Port des Emulators, zum Beispiel „G1-Emu:PC Port …“, oder
als Plugin „JUCE:G1-Emu PC Port …“. Seinen MIDI-Port „G1-Emu:MIDI …“
wählen Sie nicht. Anhören geht dann wie mit einem G1 (Abschnitt 7.3).

### 7.5 Mit NME: direkt verbunden oder am selben G1

Wählen Sie im Dialog für den Port statt eines MIDI-Ports „Animatek
NME“. PatchHamster gibt den Patch dann an NME, und NME sendet ihn an
den Synth, den es verbunden hat (einen G1 oder den G1-Emu), in den
Anhör-Slot, den Sie gewählt haben (Abschnitt 7.3). Der Patch, den NME
in diesem Slot hält, wird ersetzt. Ungespeicherte Änderungen daran
gehen in NME verloren.

- NME muss laufen, und seine MCP-Brücke muss in den Einstellungen von
  NME eingeschaltet sein. Anfangs ist sie aus.
- 2.10-Patches lassen sich auf diesem Weg nicht senden.
- Ein Patch mit G1-Mods-Modulen geht auf diesem Weg nur an einen Synth,
  für den NME das Betriebssystem von G1-Mods nennt, Version 3.09. Sonst
  sendet PatchHamster ihn nicht. Nennt NME eine andere Version, meldet
  es „Nicht gesendet – ein Patch mit G1-Mods-Modulen kann nur an einen
  G1 mit G1-Mods-OS gesendet werden.“ Nennt NME keine, zum Beispiel
  weil in NME ein anderer Port gewählt ist, meldet es „Nicht gesendet –
  der Patch enthält G1-Mods-Module, und NME nennt das Betriebssystem
  des G1 nicht. In NME den Port des G1 wählen und noch einmal senden.“
  Ohne NME sendet PatchHamster einen solchen Patch gar nicht (Abschnitt
  10.3).
- NME liest die Version des Betriebssystems nur beim Verbinden mit dem
  Synth. Wechseln Sie das Betriebssystem des G1 oder des G1-Emu,
  trennen Sie den Synth in NME und verbinden Sie ihn neu. Klappt das
  nicht, beenden Sie NME und starten Sie es neu.
- An welchem Port von NME der Synth hängt, findet PatchHamster selbst
  heraus. Hat NME mehrere Synths verbunden, bittet es Sie, einen zu
  wählen.
- Das Display zeigt auf diesem Weg keine Namen der Slots (Abschnitt
  7.2).
- Enthält der Dateiname Umlaute oder andere Sonderzeichen, gibt
  PatchHamster NME eine Kopie unter einem einfachen Namen, damit der
  Name lesbar ankommt. Ihre Datei bleibt, wie sie ist.

NME und PatchHamster können auch gleichzeitig mit demselben G1
verbunden sein, jedes über MIDI. Dann zeigt NME einen Patch nicht, den
PatchHamster gesendet hat. Es zeigt weiter den alten, bis Sie NME vom
G1 trennen und neu verbinden. Bis dahin stimmen NME und der G1 nicht
überein, und ein Regler in NME wirkt auf einen anderen Patch als den,
den NME zeigt.

### 7.6 Mit Clavias Editor am selben G1 (Windows)

Unter Windows können Clavias Editor und PatchHamster gleichzeitig mit
demselben G1 verbunden sein. Der Editor liest die Patches aus dem G1,
und PatchHamster sendet daneben einen Patch in den Anhör-Slot
(Abschnitt 7.3).

- Einen Patch, den PatchHamster gesendet hat, zeigt der Editor nicht
  von selbst. Laden Sie nach dem Senden aus PatchHamster im Editor neu,
  bevor Sie dort weiterarbeiten.
- Beobachtet wurde das nur mit laufendem MIDI-Dienst von Windows
  (`midisrv`).

### 7.7 Keine Verbindung

Kommt keine Verbindung zustande, hilft Abschnitt 10.1 weiter.

## 8 Arbeitsweg mit eigenen Patches und NME

### 8.1 Bearbeiten in NME, speichern unter neuem Namen

PatchHamster ist kein Editor (Abschnitt 1.2). Um einen Patch zu ändern,
öffnen Sie seine Datei in Animatek NME, ändern ihn dort und speichern
ihn **unter einem neuen Namen** in einem eigenen Ordner. So bleibt das
Original, wie es war.

Speichern unter dem alten Namen überschreibt die Originaldatei.
PatchHamster kann das nicht verhindern. Es schützt Ihre Patchdateien
nur vor sich selbst.

Ist Ihr Ordner ein Leseordner mit dem Haken „Neue und geänderte Patches
in diesem Ordner werden bei jedem Start übernommen“, erscheint der neue
Patch beim nächsten Start oder mit **Jetzt aktualisieren** (Abschnitt
4.2).

Die neue Datei ist ein eigener Patch, mit anderem Namen und anderem
Inhalt. Was Sie dem Original zugeordnet haben, geht nicht mit.

### 8.2 Gleicher Name in anderem Ordner

Speichern Sie einen bearbeiteten Patch unter seinem alten Namen in
einen anderen Leseordner, zeigt die Liste zwei Patches mit demselben
Namen. PatchHamster hindert Sie nicht daran. Es sind keine Duplikate,
denn ihre Dateien sind nicht Byte für Byte gleich (Abschnitt 6.1).
Speichern Sie unter einem neuen Namen, dann können Sie die beiden
auseinanderhalten.

### 8.3 Was NME an einer Datei ändern kann

NME kann eine Datei schon beim Öffnen und Speichern ändern, auch wenn
Sie selbst nichts ändern. Es kann zum Beispiel einen Wert begrenzen,
der ausserhalb des Bereichs liegt, den es kennt, einen Teil der Datei
auslassen, den es nicht lesen kann, oder die Datei neu ordnen. Die
gespeicherte Datei unterscheidet sich dann vom Original, und NME zeigt
nicht, wo.

**2.10-Patches:** NME speichert sie im neueren Format und verliert
dabei ohne Warnung Teile davon, nämlich die Morph-Einstellungen und die
Zuweisungen an Knöpfe und Controller. Sie können sich 2.10-Patches in
NME ansehen, sollten sie aber nicht speichern. Welche Patches das sind,
zeigt die Spalte *Format* der Liste: „2.10“.

Bewahren Sie die Originaldatei in jedem Fall auf.

## 9 Sicherung

### 9.1 Sicherung erstellen

Was Sie selbst zuordnen (Kategorien, Tags, Autoren, entfernte
automatische Kategorien, eigene Kategorien), steht nur im Index von
PatchHamster, nicht in den Patchdateien. Mit einer Sicherung geht es
nicht verloren.

*Datei → Sicherung erstellen…* speichert die Sicherung als .zip-Datei,
wo Sie wollen, auch auf einem USB-Stick oder in einem Cloud-Ordner. Nur
einen Leseordner sollten Sie nicht nehmen, weil der eingelesen wird.

### 9.2 Sicherung zurückspielen

Wählen Sie *Datei → Sicherung zurückspielen…* und dann die
Sicherungsdatei. Ist sie keine gültige Sicherung oder stammt sie aus
einer neueren Version von PatchHamster, wird sie abgewiesen.

Die Sicherung ersetzt Index und Einstellungen. Der jetzige Stand wird
vorher gesichert. PatchHamster beendet sich danach, und zurückgespielt
wird beim nächsten Start.

Deshalb können Sie das Zurückspielen auch rückgängig machen.
PatchHamster legt den vorherigen Stand als Sicherung im Ordner
`Sicherungen` ab (Abschnitte 2.1.5, 2.2.3 und 2.3.3) und behält die
letzten drei.

**Von einem anderen Rechner:** Eine Sicherung bringt ihre Leseordner
mit. Gibt es einen davon auf diesem Rechner nicht, wählen Sie ihn
danach in den Einstellungen neu. Ihre Zuordnungen kommen dann zurück,
ausser einem selbst gesetzten Autor (Abschnitt 4.5). Bis dahin können
sie unter *Bearbeiten → Zuordnungen ohne Patch…* stehen (Abschnitt
5.7). Löschen Sie sie dort nicht. Der gewählte MIDI-Port bleibt.

**Wenn etwas schiefgeht:** Kann PatchHamster beim Start den jetzigen
Stand nicht vorher sichern, zum Beispiel weil der Index belegt ist,
bleibt die Sicherung vorgemerkt und wird beim nächsten Start noch
einmal versucht. Klappt das Zurückspielen aus einem anderen Grund nicht
oder wird es unterbrochen, bleibt alles wie vorher. Eine Vormerkung
können Sie unter *Datei → Sicherung zurückspielen…* aufheben.

**Index aus einer neueren Version:** Hat eine neuere Version von
PatchHamster den Index angelegt, öffnet diese Version ihn nicht.
Spielen Sie dann eine passende Sicherung zurück.

### 9.3 Was eine Sicherung enthält

Eine Sicherung ist eine einzige Zip-Datei. Darin liegen:

- der Index, also die Liste Ihrer Patches mit allem, was Sie selbst
  zugeordnet haben;
- die Einstellungen, darunter die Liste der Leseordner;
- der Archivort, wo es einen gibt;
- ein Begleitzettel, der sagt, wann, mit welcher Version von
  PatchHamster und auf welchem Rechner die Sicherung entstand.

Die Patchdateien selbst sind nicht in der Sicherung.

## 10 Häufige Probleme

### 10.1 Keine Verbindung

Klicken Sie zuerst noch ein- oder zweimal auf den roten Knopf. Manchmal
braucht es zwei bis drei Versuche, bis die Verbindung steht. Hilft das
nicht, gehen Sie so vor:

1. Schalten Sie den G1 aus.
2. Ziehen Sie das MIDI-Interface vom Rechner ab, warten Sie mindestens
   5 Sekunden, stecken Sie es wieder ein und warten Sie nochmals
   mindestens 5 Sekunden.
3. Schalten Sie den G1 ein und warten Sie, bis er gestartet ist.
4. Klicken Sie auf den roten Knopf.

Klappt es nicht, wiederholen Sie die Schritte.

Wo PatchHamster mehr weiss, sagt es das in der Meldeleiste über der
Liste, zum Beispiel:

- „Das MIDI-Interface wurde nicht gefunden. Ist es eingesteckt?“
- „Der G1 ist zu hören, antwortet aber nicht. Bitte das Kabel zu PC IN am
  G1 prüfen.“ Der PC-Anschluss des G1 braucht beide Kabel, PC IN und
  PC OUT.
- „Keine Verbindung zum G1. G1 ausschalten, MIDI-Interface abziehen,
  5 Sekunden warten, wieder einstecken, G1 einschalten und neu
  verbinden.“

Neben diesen dreien steht ein Knopf **Verbinden**. Im Dialog, in dem
Sie den Port wählen, sagt PatchHamster unter Umständen: „Zurzeit meldet dieser
Rechner keinen MIDI-Ausgang. Interface einstecken und den Dialog erneut
öffnen.“

**Linux:** „Das MIDI-System von Linux ist voll belegt. Bitte PatchHamster
neu starten.“

### 10.2 Ein Patch fehlt in der Liste

- Ist die Datei ein Patch der Fassung 2 oder 3? Dateien der Fassung
  1.10 und Dateien, die PatchHamster nicht als Patch lesen kann, stehen
  nicht in der Liste (Abschnitt 4.3).
- Endet ihr Name auf `.pch`? Nur solche Dateien werden gelesen
  (Abschnitt 4.3).
- Steht ihr Ordner in der Liste der Leseordner, mit dem Haken „Die Patches
  aus diesem Ordner werden eingelesen“ (Abschnitte 4.1 und 4.6)?
- Ist der Patch neu oder geändert? In einem Ordner ohne den Haken „Neue
  und geänderte Patches in diesem Ordner werden bei jedem Start
  übernommen“ wird er nicht von selbst übernommen. In einem Ordner mit
  dem Haken bemerkt der Start eine Änderung nicht, wenn Grösse und
  Änderungszeit genau gleich geblieben sind. **Jetzt aktualisieren**
  liest sie dann ein (Abschnitt 4.2).
- Ist das Laufwerk mit dem Patch verfügbar?
- Ist eine Suche oder ein Filter aktiv? Dann zeigt die Liste nur die
  Patches, die passen. Patches ohne Kategorie stehen anfangs nicht in
  der Liste. Mit dem Haken „Alle Patches anzeigen (auch die ohne
  Kategorie)“ in der Leiste sehen Sie sie (Abschnitt 5.3).
- Ist „Duplikate ausblenden“ eingeschaltet, zeigt die Liste von
  Duplikaten nur einen Patch (Abschnitt 6.2).

### 10.3 „beschädigt“ beim Anhören

Wenn Sie einen Patch anhören wollen, den PatchHamster nicht sendet,
erscheint eine dieser Meldungen:

- „Dieser Patch ist beschädigt und wird nicht an den G1 gesendet.“
- „Nicht gesendet – ein Modul steht nicht in Clavias Modulliste für den
  G1.“
- „Nicht gesendet – der Patch enthält G1-Mods-Module. Die kann
  PatchHamster noch nicht senden.“

Die letzte kommt nur ohne NME. Über NME kann ein Patch mit
G1-Mods-Modulen an einen G1 mit dem Betriebssystem von G1-Mods gehen
(Abschnitt 7.5).

Was „beschädigt“ heisst, steht in Abschnitt 4.3.

### 10.4 Mac und Windows: die Warnung beim ersten Start

**Mac:** Beim ersten Start nach dem Herunterladen zeigt macOS eine
Warnung, PatchHamster sei nicht geöffnet worden. Der Grund: PatchHamster
ist in dieser Version nicht mit einem Entwicklerzertifikat von Apple
signiert und nicht von Apple notarisiert. Die Warnung kommt von macOS
und erscheint in der Sprache von macOS. Auf Deutsch heissen ihre zwei
Knöpfe „In den Papierkorb legen“ und „Fertig“.

1. Klicken Sie auf den unteren Knopf, „Fertig“, der die Warnung
   schliesst, und **nicht** auf den oberen, „In den Papierkorb legen“.
   Der obere ist vorgewählt, drücken Sie deshalb auch nicht die
   Return-Taste.
2. Öffnen Sie die Systemeinstellungen und dort den Bereich Datenschutz
   und Sicherheit. Dort finden Sie einen Knopf, der PatchHamster
   trotzdem öffnet.
3. macOS verlangt das Passwort eines Administrators dieses Macs. Ist
   Ihr eigenes Benutzerkonto kein Administratorkonto, muss jemand mit
   einem solchen Konto es eingeben.
4. Bestätigen Sie die Warnung, die dann noch einmal kommt. PatchHamster
   startet, und von da an ohne Warnung.

**Windows:** Wenn Sie das Installationsprogramm nach dem Herunterladen
starten, zeigt Windows möglicherweise eine blaue Warnung von Microsoft
Defender SmartScreen: Es habe den Start einer unbekannten App
verhindert. PatchHamster ist in dieser Version nicht mit einem
Zertifikat signiert, darum kennt Windows seinen Herausgeber nicht. Die
Warnung kommt von Windows und erscheint in der Sprache von Windows. Auf
Deutsch heisst sie „Der Computer wurde durch Windows geschützt“.

1. Klicken Sie unter dem Text auf „Weitere Informationen“. Zuerst zeigt
   die Warnung nur den Knopf, der sie schliesst. Nach dem Klick nennt
   sie das Installationsprogramm und „Herausgeber: Unbekannter
   Herausgeber“.
2. Klicken Sie auf den linken der zwei Knöpfe, „Trotzdem ausführen“,
   und **nicht** auf den rechten, „Nicht ausführen“, der die Warnung
   schliesst, ohne das Installationsprogramm zu starten. Das
   Installationsprogramm startet dann (Abschnitt 2.3.1).

Bei einem Versuch im November 2026 warnte Safari beim Herunterladen
nicht. Edge warnte, die Datei werde selten heruntergeladen. Über die
drei Punkte neben dem Download können Sie sie behalten.

## 11 Rückmeldungen

### 11.1 Ein Issue auf GitHub

Fehler und Wünsche melden Sie bitte als Issue auf GitHub:

https://github.com/alfnot/patchhamster/issues

Es hilft sehr, wenn Sie Folgendes angeben:

- Betriebssystem und Version (z. B. Ubuntu 26.04, macOS 26, Windows 11)
- die Version von PatchHamster aus *Hilfe → Über PatchHamster* (am Mac
  *PatchHamster → Über PatchHamster*; Abschnitt 11.2)
- G1 oder G1-Emu, und welches MIDI-Interface
- was Sie getan haben, was geschah und was Sie erwartet haben
- unter Linux bei Installationsproblemen das Protokoll (Kapitel 2)
- bei Problemen mit dem Anhören am G1 den neuesten der Mitschnitte, die
  PatchHamster beim Senden eines Patches an den G1 anlegt. Sie liegen
  unter Windows in
  `%LOCALAPPDATA%\g1patchhamster\mitschnitte\g1_vorhoer\`, am Mac in
  `~/Library/Application Support/g1patchhamster/mitschnitte/g1_vorhoer/`,
  unter Linux in `~/.local/share/g1patchhamster/mitschnitte/g1_vorhoer/`
  (ist `XDG_DATA_HOME` gesetzt, dort statt in `~/.local/share`)

Pull Requests sind willkommen; Änderungen werden von Hand übernommen.

### 11.2 Die Version aus „Über“

*Hilfe → Über PatchHamster* zeigt unter dem Namen, welche Version von
PatchHamster läuft. Sie können die Zeile mit der Maus markieren und
kopieren. Die Einstellungen (*Bearbeiten → Einstellungen…*) zeigen
dieselbe Zeile. Am Mac stehen *Über PatchHamster* und *Einstellungen…*
beide im Menü *PatchHamster*.

## 12 Quellen, Lizenz, Dank

PatchHamster ist freie Software unter der GNU General Public License,
nur Version 3 (GPL-3.0-only), und kommt ohne jede Gewährleistung. Der
vollständige Lizenztext liegt in [LICENSE](../LICENSE).

PatchHamster baut auf Teilen anderer auf: Qt und PySide6 mit shiboken6
(GNU LGPL Version 3), Python (PSF-Lizenz) und einer MIDI-Bibliothek –
python-rtmidi unter Linux, supriya-midi unter macOS und Windows, beide
mit RtMidi (MIT-Lizenz). Im fertigen Paket für den Mac liegen ihre
Lizenztexte im Ordner `THIRD-PARTY-LICENSES`: in der App, unter
`PatchHamster.app/Contents/Resources/`, und im Fenster des `.dmg`
neben ihr (Abschnitt 2.2.1). Im Paket für Windows liegt der Ordner neben
`PatchHamster.exe` im Ordner des Programms (Abschnitt 2.3.1).

*Über PatchHamster* zeigt auch den Copyright-Hinweis von Qt, PySide6 und
shiboken6, in beiden Sprachen englisch:

> Qt, PySide6 and shiboken6: Copyright (C) The Qt Company Ltd. and other contributors.

Das Dateiformat und das SysEx-Protokoll des G1 sind nicht offiziell
dokumentiert. Ein Teil dessen, was PatchHamster darüber weiss, stammt aus
dem Quelltext von **Animatek NME** (GPL-3.0). PatchHamster ist eine
eigene Umsetzung in Python, keine Ableitung von NMEs Code; NMEs Ausgabe
diente während der Entwicklung als Vergleich. Zum Vergleich diente auch
der Original-Editor von Clavia (Version 3.03).

PatchHamster bringt drei Datendateien aus fremden Quellen mit:

- den Modulkatalog (`modules.xml`) aus **Nomad** von Christian Schneider
  (GPL-2.0-or-later), wie er Animatek NME beiliegt – ein Wert darin ist
  geändert, und die Datei sagt es; seine Modulbeschreibungen beruhen auf
  der Arbeit von Jan Punter;
- die Beschreibung der Module, die das veränderte G1-Betriebssystem
  hinzufügt, aus **G1-Mods von Animatek** (`mods-modules.xml`,
  GPL-3.0-only);
- die Referenztabelle (`categories_reference.json.gz`), abgeleitet aus
  zwei von Hand sortierten Sammlungen im Nord Modular Classic Archive:
  CategoriesArchive (Kristof Middendorf, bearbeitet von Wout Blommers) und
  die Sammlung von Tony Smyth.

Animatek NME stammt von Javier Melgar. Danke, Javier, für deine
Unterstützung. Dank gilt auch allen anderen, die hier genannt sind, für
ihre Arbeit.

Die Patchdateien gehören ihren Autoren und sind nicht Teil dieses
Programms.
