# PatchHamster G1 – Manual

*English · [Deutsch](handbuch.md)*

**Contents**

- [1 What PatchHamster is](#1-what-patchhamster-is)
  - [1.1 What PatchHamster can do](#11-what-patchhamster-can-do)
  - [1.2 What PatchHamster does not do](#12-what-patchhamster-does-not-do)
  - [1.3 Platforms and requirements](#13-platforms-and-requirements)
- [2 Installation](#2-installation)
  - [2.1 Linux](#21-linux)
  - [2.2 Mac](#22-mac)
  - [2.3 Windows](#23-windows)
- [3 First steps](#3-first-steps)
- [4 Read folders and reading](#4-read-folders-and-reading)
  - [4.1 Read folders](#41-read-folders)
  - [4.2 What is read at start, and “Refresh now”](#42-what-is-read-at-start-and-refresh-now)
  - [4.3 Which patches appear, which do not](#43-which-patches-appear-which-do-not)
  - [4.4 `archive.zip` and the collections](#44-archivezip-and-the-collections)
  - [4.5 Renaming and moving](#45-renaming-and-moving)
  - [4.6 Removing a read folder](#46-removing-a-read-folder)
- [5 Searching, filtering, categories](#5-searching-filtering-categories)
  - [5.1 The window at a glance](#51-the-window-at-a-glance)
  - [5.2 The search field](#52-the-search-field)
  - [5.3 The sidebar: categories, terms, tags, properties, modules](#53-the-sidebar-categories-terms-tags-properties-modules)
  - [5.4 The detail panel](#54-the-detail-panel)
  - [5.5 Editing category, tag and author; the frame at the cell](#55-editing-category-tag-and-author-the-frame-at-the-cell)
  - [5.6 Custom categories](#56-custom-categories)
  - [5.7 Assignments without a patch](#57-assignments-without-a-patch)
  - [5.8 Similarly built patches](#58-similarly-built-patches)
  - [5.9 Undo](#59-undo)
  - [5.10 Where the automatic categories come from](#510-where-the-automatic-categories-come-from)
- [6 Duplicates](#6-duplicates)
  - [6.1 What a duplicate is](#61-what-a-duplicate-is)
  - [6.2 Hiding duplicates](#62-hiding-duplicates)
  - [6.3 A correction applies to all copies](#63-a-correction-applies-to-all-copies)
  - [6.4 The total above the detail panel](#64-the-total-above-the-detail-panel)
- [7 Listening on the G1 and with the G1-Emu](#7-listening-on-the-g1-and-with-the-g1-emu)
  - [7.1 What you need](#71-what-you-need)
  - [7.2 The connect button and the display](#72-the-connect-button-and-the-display)
  - [7.3 The preview slot](#73-the-preview-slot)
  - [7.4 G1-Emu](#74-g1-emu)
  - [7.5 With NME: connected directly or at the same G1](#75-with-nme-connected-directly-or-at-the-same-g1)
  - [7.6 With Clavia's editor at the same G1 (Windows)](#76-with-clavias-editor-at-the-same-g1-windows)
  - [7.7 No connection](#77-no-connection)
- [8 Working with your own patches and NME](#8-working-with-your-own-patches-and-nme)
  - [8.1 Editing in NME, saving under a new name](#81-editing-in-nme-saving-under-a-new-name)
  - [8.2 The same name in another folder](#82-the-same-name-in-another-folder)
  - [8.3 What NME can change in a file](#83-what-nme-can-change-in-a-file)
- [9 Backup](#9-backup)
  - [9.1 Creating a backup](#91-creating-a-backup)
  - [9.2 Restoring a backup](#92-restoring-a-backup)
  - [9.3 What a backup contains](#93-what-a-backup-contains)
- [10 Common problems](#10-common-problems)
  - [10.1 No connection](#101-no-connection)
  - [10.2 A patch is missing from the list](#102-a-patch-is-missing-from-the-list)
  - [10.3 “damaged” when listening](#103-damaged-when-listening)
  - [10.4 Mac and Windows: the warning at the first start](#104-mac-and-windows-the-warning-at-the-first-start)
- [11 Feedback](#11-feedback)
  - [11.1 An issue on GitHub](#111-an-issue-on-github)
  - [11.2 The version from “About”](#112-the-version-from-about)
- [12 Sources, licence, thanks](#12-sources-licence-thanks)

## 1 What PatchHamster is

### 1.1 What PatchHamster can do

PatchHamster is a patch manager for the Clavia Nord Modular G1. It
reads your patch files, sorts them into categories and finer
subcategories, makes them searchable and finds patches that are built
alike. You can create your own categories and your own tags and assign
them to any patch. And it sends a patch to your G1, or to the emulator
G1-Emu by Animatek, with one click, ready to be played (chapter 7).

### 1.2 What PatchHamster does not do

- **It does not change your patch files.** PatchHamster does not change,
  move or delete any patch file in your read folders. Categories and your
  own assignments are kept in an index of its own, not in the files.
- **It is not an editor.** To change a patch, open it in an editor such
  as Animatek NME.

### 1.3 Platforms and requirements

- **Linux:** a 64-bit PC (x86_64) and Python 3.11 or newer. Tested in
  October 2026 on CachyOS (Arch), Ubuntu 26.04, Linux Mint 22.3, Fedora 44
  and openSUSE Leap 16.0.
- **Mac:** a Mac with Apple silicon and macOS 26 or newer; it does not run
  on Intel Macs. See section 2.2.1.
- **Windows:** a 64-bit PC (x64). Tested in November 2026 on Windows 11
  (build 26300) with a G1. Other versions of Windows have not been tested.
  See section 2.3.1.
- **Screen:** 1920 × 1080 or higher is recommended. The window needs a
  width of at least about 1200 pixels.
- **To listen on the G1:** a MIDI interface connected to the G1's PC
  connector, or the G1 emulator (chapter 7).

## 2 Installation

This chapter is arranged by operating system: Linux (2.1), Mac (2.2),
Windows (2.3).

### 2.1 Linux

#### 2.1.1 Installing

PatchHamster for Linux comes as an archive,
`patchhamster-<version>-<commit>.tar.gz`, with the installation script
`install.sh`. You get it on the “Releases” page of
https://github.com/alfnot/patchhamster. Unpack it, change into the
unpacked folder in a terminal and run `bash install.sh`. The script
installs for the logged-in user only. It needs an internet connection
because it downloads about 90 MB while installing, mostly PySide6, the
Qt user interface. It asks for root rights only if packages that
PatchHamster needs are missing, and only after your consent (section
2.1.2). Afterwards, start PatchHamster from the applications menu, or in a
terminal with `~/.local/bin/patchhamster`.

Details on the steps, the disk space needed and troubleshooting are in
[ANLEITUNG.md](../packaging/ANLEITUNG.md); in the archive the file lies
next to `install.sh`.

#### 2.1.2 If the installation does not work

If packages that PatchHamster needs are missing, `install.sh` names the
command that installs them and asks whether to run it. With **y** it runs
it – the system asks for your password – and the installation continues.
With **n** you can run the command yourself later and then start
`bash install.sh` again.

`install.sh` writes a log: `install-protokoll.txt` next to `install.sh`.
If it cannot write there, it creates `patchhamster-install-protokoll.txt`
in your home folder. Attach it to your issue (section 11.1). It contains
your user name and your home folder; replace them first if you do not want
them to be public.

#### 2.1.3 AUR

There is no AUR package yet; one is planned.

#### 2.1.4 Removing

Open a terminal in the folder with `install.sh` and run
`bash install.sh --remove`. This removes the program, its launcher and
its menu entry. The index, the settings and the recordings stay.

`bash install.sh --remove --all` deletes the index and the settings as
well – and with the folder of the index also the automatic backups
(section 9.2) and the recordings (section 11.1) in it. The script lists
the folders first and deletes them only when you type `yes`. Your patch
files and backups you saved yourself somewhere else are not touched.

#### 2.1.5 Where the index and the settings are

| | Folder |
|---|---|
| Index (`g1patchhamster_index.sqlite`) | `~/.local/share/g1patchhamster/` |
| Automatic backups (section 9.2) | `~/.local/share/g1patchhamster/Sicherungen/` |
| Settings (`g1patchhamster.conf`) | `~/.config/g1patchhamster/` |

If the variable `XDG_DATA_HOME` is set, the folder of the index lies
there instead of in `~/.local/share`; if `XDG_CONFIG_HOME` is set, the
folder of the settings lies there instead of in `~/.config`. PatchHamster
creates these folders
itself. Where `install.sh` puts the program itself is listed in
[ANLEITUNG.md](../packaging/ANLEITUNG.md).

### 2.2 Mac

#### 2.2.1 Installing

PatchHamster for the Mac comes as a disk image,
`PatchHamster-<version>.dmg`. It needs a Mac with Apple silicon and
macOS 26 or newer; it does not run on Intel Macs, whatever the version of
macOS. Tested in November 2026 on macOS 27.2 and 27.2.1 (on 27.2.1 also
with a G1). You get the disk image on the “Releases” page of
https://github.com/alfnot/patchhamster.

Open the `.dmg` and drag PatchHamster onto “Applications” as usual. If
your user account is not an administrator account, macOS asks for the
name and password of an administrator. If you have no access to an
administrator account, drag PatchHamster into the folder
`~/Applications` in your home folder instead. Create it if it does not
exist yet. At the first start, macOS shows a warning. How to get past it
is described in section 10.4.

#### 2.2.2 Removing

Quit PatchHamster, then drag PatchHamster from the folder it is in
(`~/Applications` or `/Applications`, section 2.2.1) to the Trash. This
removes the program. The index, the settings and the recordings stay.

To remove the index as well, delete the folder
`~/Library/Application Support/g1patchhamster/` – and with it the
automatic backups (section 9.2) and the recordings (section 11.1) in it.
To delete the settings, type in a terminal
`defaults delete com.g1patchhamster.g1patchhamster`; if the file
`com.g1patchhamster.g1patchhamster.plist` is still in
`~/Library/Preferences/` afterwards, delete it. Your patch files and
backups you saved yourself somewhere else (for example in the folder
Documents) are not touched.

In `~/Library/Preferences/`, macOS also creates the file
`io.github.alfnot.patchhamster.plist` for PatchHamster; it holds settings
of macOS itself, not of PatchHamster. `io.github.alfnot.patchhamster` is
the identifier of the program. If the file is there, delete it the same
way, with `defaults delete io.github.alfnot.patchhamster`. The file
`com.qtproject.plist` there comes from Qt, a library PatchHamster is
built on. Leave this file where it is.

#### 2.2.3 Where the index and the settings are

| | Folder |
|---|---|
| Index (`g1patchhamster_index.sqlite`) | `~/Library/Application Support/g1patchhamster/` |
| Automatic backups (section 9.2) | `~/Library/Application Support/g1patchhamster/Sicherungen/` |
| Settings (`com.g1patchhamster.g1patchhamster.plist`) | `~/Library/Preferences/` |

Saving a backup (section 9.1) into the folder Documents needs no
permission: macOS does not ask for it.

### 2.3 Windows

#### 2.3.1 Installing

PatchHamster for Windows comes as an installer,
`PatchHamster-<version>-setup.exe`. It installs PatchHamster for the
logged-in user only and does not ask for administrator rights. You get
the installer on the “Releases” page of
https://github.com/alfnot/patchhamster.

Double-click the installer. Windows may first show a warning; what to do
then is described in section 10.4. The installer asks for its language
and shows the licence, which you accept (chapter 12). PatchHamster goes
into the folder `%LOCALAPPDATA%\Programs\PatchHamster` – for example
`C:\Users\<name>\AppData\Local\Programs\PatchHamster` – and gets an
entry in the Start menu. Start PatchHamster from there.

PatchHamster needs the Microsoft Visual C++ Runtime (x64). After copying,
the installer checks whether it is there and recent enough. If not, it
says so and offers to download it from Microsoft and install it; Windows
then asks for the consent of an administrator – on an account without
administrator rights, for that administrator's password. Without an
internet connection, or if you say no, it shows the link to the runtime.
PatchHamster is installed in either case, but it does not start without
the runtime.

The installer puts no icon on the desktop and does not change the
settings of PatchHamster; your patch files are not touched. The
installation has been tested in an account with administrator rights
and in a standard user account without them.

#### 2.3.2 Removing

Quit PatchHamster, then uninstall it in the settings of Windows, in the
list of installed apps. This removes the program, its folder and its
entry in the Start menu. The index, the settings and the recordings
stay.

To remove the index as well, delete the folder
`%LOCALAPPDATA%\g1patchhamster` – and with it the automatic backups
(section 9.2) and the recordings (section 11.1) in it. The settings are
in the registry, under `HKEY_CURRENT_USER\Software\g1patchhamster`; to
remove them, delete this key. Your patch files and backups you saved
yourself somewhere else are not touched.

#### 2.3.3 Where the index and the settings are

| | Folder |
|---|---|
| Index (`g1patchhamster_index.sqlite`) | `%LOCALAPPDATA%\g1patchhamster\` |
| Automatic backups (section 9.2) | `%LOCALAPPDATA%\g1patchhamster\Sicherungen\` |
| Settings | in the registry, under `HKEY_CURRENT_USER\Software\g1patchhamster\g1patchhamster` |

`%LOCALAPPDATA%` is the folder `AppData\Local` in your user folder, for
example `C:\Users\<name>\AppData\Local`. The program itself lies in
`%LOCALAPPDATA%\Programs\PatchHamster` (section 2.3.1).

## 3 First steps

1. **Add a read folder:** Open *Edit → Settings…* and press **Add…** in
   the *Folders* frame. As long as no folder is listed, the button
   **Add a folder…** in the empty window does this too. Then choose the
   folder with your `.pch` files with **Choose…**.
2. **Read it:** tick “The patches from this folder are read in” and press
   **Apply**. Reading starts at once.
3. **Switch to German** if you like: under *Edit → Settings…*, choose
   **Deutsch** in the *Language* frame; it takes effect at once.
4. **Listen to the first patch:** click the arrow **▾** in the connect
   button, choose the MIDI port of your interface and click the button to
   connect. Sometimes it takes two or three tries until the button shows
   **connected**. If it still does not work then, see section 10.1. After
   that, click the headphones in the row of a patch.

**On the Mac** the entry *Settings…* is in the menu *PatchHamster*, also
with ⌘, (Command and comma) – wherever this manual says *Edit →
Settings…*.

The details are in chapter 4 (read folders and reading) and chapter 7
(listening). The README shows these steps with pictures, from
[First steps](../README.md#first-steps) on.

## 4 Read folders and reading

### 4.1 Read folders

PatchHamster reads patches from folders you choose yourself – for example
the original archive, collections of your own, or both. No particular
arrangement is assumed. You manage the folders under *Edit → Settings…*,
in the *Folders* frame, with **Add…**, **Edit…** and **Remove**. You can
add up to 20 folders.

When you add a folder, nothing is ticked yet. Tick “The patches from this
folder are read in”; the tick “New and changed patches in this folder are
picked up at every start” then sets itself (section 4.2). *Display name*
is the name PatchHamster uses for the folder, for example in its
questions; two folders cannot have the same one.

PatchHamster reads a folder with all its subfolders, nested as deeply as
you like.

### 4.2 What is read at start, and “Refresh now”

When you add a read folder and press **Apply**, reading starts at once;
the main window shows the progress.

If the folder has the tick “New and changed patches in this folder are
picked up at every start”, PatchHamster checks it at every start: new and
changed patches are added to the list, deleted ones disappear. Without the
tick, the folder is read only once, when you add it.

**Refresh now** (below the list of folders) reads the folders with the
tick again and sorts all patches into the categories again. Folders
without the tick are not read again. You rarely need it – for example if
PatchHamster missed a change at start.

### 4.3 Which patches appear, which do not

- **Read** are all files ending in `.pch` – in any mix of upper and lower
  case – in a read folder and its subfolders.
- **Listed** are patch files of version **2** or **3** (2.00, 2.10, 3.0,
  3.03). Patches without a category are not in the list at first; the
  tick “Show all patches (also those without a category)” in the
  sidebar shows them (section 5.3).
- **Hidden** can be the patches of version 2 (“2.10” in the *Format*
  column): under *Edit → Settings…*, in the *List* frame, **Hide 2.10
  patches**. It is not ticked at the start.
- **In the list, but cannot be sent:** a patch that can be read but
  contains corrupt values. PatchHamster does not send it to the G1 and
  reports it as damaged when you listen to it.

### 4.4 `archive.zip` and the collections

PatchHamster comes without patches. Many patches can be found in the
[Nord Modular Classic Archive](https://electro-music.org/nm_classic/),
which also offers the whole archive as one file, `archive.zip`. Download
the file, unpack it and add the unpacked folder `archive` as a read
folder.

The archive contains two hand-sorted collections. PatchHamster recognises
them in a read folder at any depth – by their name or by the folders
inside them – and their folders then determine the categories.

### 4.5 Renaming and moving

**Before reading,** you can name and arrange your folders as you like,
the folders of the two collections included.

**After reading:**

- A renamed or moved patch file is picked up at the next start (if its
  folder has the tick from section 4.2) or with **Refresh now**. The
  categories and tags you assigned yourself, and the automatic categories
  you removed, go with it – PatchHamster finds them by the file's content,
  also when the file was moved into another read folder.
- An **author you set yourself** does not go with it. It belongs to the
  file at its old place and is then listed under *Edit → Assignments
  without a patch…*.
- If a file disappears – moved out of the read folders, or on a drive that
  is not plugged in –, its patch leaves the list. What you assigned to it
  is kept and applies again when the file is back: at the same place, or
  with the same content elsewhere (an author only at the same place).
- A patch you edit and save under the same name at the same place keeps
  what you assigned to it.
- Leave the folders **inside** the two collections as they are: their
  names are the categories.

### 4.6 Removing a read folder

Select the folder in the *Folders* frame and press **Remove**. After a
question, the patches of this folder leave the list.

What you assigned yourself in this folder is not deleted. It applies again
if you add the folder again later, and until then it is listed under
*Edit → Assignments without a patch…*, where you can delete it. To delete
it at once, tick “Delete them right away as well” in the question. The
categories (removed ones too) and tags you assigned yourself are then
deleted on duplicates in other folders too. This cannot be undone.

## 5 Searching, filtering, categories

### 5.1 The window at a glance

The window has three columns. On the left is the sidebar with the filters
(section 5.3), in the middle the list of patches with the search field
above it (section 5.2), and on the right the detail panel of the patch you
click in the list (section 5.4). Above the columns stand the display of
the G1 and the connect button (section 7.2).

![The main window: the sidebar on the left, the list in the middle, the detail panel of the chosen patch on the right.](images/handbook-main-window.png)

*The main window: the sidebar on the left, the list in the middle, the detail panel of the chosen patch on the right.*

You can drag the borders of the sidebar and of the detail panel, and the
width of the columns *Name* and *Author* in the list. PatchHamster keeps
these widths for the next start. To restore the default widths,
right-click the column headings of the list and choose “Reset panel and
column widths”.

When the pointer rests on a button, a number or a row, a short
explanation appears (a tooltip). To switch the tooltips off, untick
**Show tooltips** under *Edit → Settings…* in the *Language* frame. The
change takes effect at once.

### 5.2 The search field

The search field above the list searches the file names and the authors.
Upper and lower case do not matter. Several words count as one piece of
text: “ADD Atmo” finds the names that contain exactly “ADD Atmo”.

A word with a prefix searches one thing only:

- `author:` – only the author;
- `module:` – only the modules of the patch;
- `tag:` – only the tags.

The German spellings `autor:` and `modul:` work as well, in either
language of the program. Write the term directly after the colon, without
a space. Part of a word is enough: `tag:mel` also finds “mellow”. Two
terms with the same prefix must both match: `module:mixer module:vocoder`
finds the patches that contain both. Prefixes and free text can be
combined, for example “module:Vocoder bass”.

The search works together with the filters in the sidebar: the list shows
the patches that match all of them.

### 5.3 The sidebar: categories, terms, tags, properties, modules

The sidebar narrows the list. Its boxes work together with the search
(section 5.2): the list shows the patches that match all of them. **Reset
filters** at its foot sets every box back to its initial state and empties
the search field.

**Categories.** The left list holds the **main categories** – Bass, Lead,
Pad, Drum, Keys and so on; “Synth” above some of them is a heading, not a
main category. “Other” in this group, however, is a main category: in the
archive its folder is called “Synth”, and its tooltip says so too. A click
chooses a main category, a second click unchooses it. Several main
categories can be chosen; the list then shows the patches that carry all
the chosen categories.

The right list shows the terms of a chosen main category, each with its
finer terms below it – for example Instruments › Voice › Choir. A click
chooses one entry, Ctrl+click adds one or takes it away. Several entries
of one main category count as either–or, and a term includes its finer
terms. “no term” lists the patches of the main category that carry no
term in it.

![The sidebar with the main category Keys chosen: on the right its terms, each with its finer terms below it.](images/handbook-sidebar-categories.png)

*The sidebar with the main category Keys chosen: on the right its terms, each with its finer terms below it.*

“no category” lists only the patches without any category. Choosing it
unchooses the main categories, and choosing a main category unchooses it.
As long as no main category is chosen, the patches without a category are
not listed – unless “Show all patches (also those without a category)” is
ticked. “My categories”, your custom categories (section 5.6), is the last
row.

The number beside a row shows how many patches a click on it would list,
with the search and the other boxes as they are. With “Hide duplicates”
ticked, duplicates count once; without the tick, every file counts
(chapter 6).

**Tags** and **Properties.** A chosen tag or property must be present in
the patch; several chosen must all be present. The properties are
measured in the patch, not guessed.

**Confidence.** Every automatic category and every tag carries a
confidence (section 5.10). Take a level away, and the categories and tags
of that level no longer count: a patch whose categories all have such a
level leaves the list. A tag of that level is not shown, and `tag:` does
not find it (section 5.2); its patch stays. Your custom categories always
count.

**Source** lists the read folders (section 4.1). Untick one, and its
patches leave the list.

**Modules** is not a filter. It explains the colours of the strip in front
of every name in the list: the strip shows the modules of the patch, one
colour for each kind of module.

### 5.4 The detail panel

The detail panel shows the patch you click in the list. The block for
editing at its top is described in section 5.5, **Find similar** in
section 5.8.

Each category of the patch shows its confidence as dots and, beside or
below it, where it comes from (section 5.10); the box *Confidence* in the
sidebar says what the dots mean (section 5.3). With a category, you may
see:

- “assigned by you” – you assigned it yourself (section 5.5);
- “replaced by the category you assigned” – an automatic category that
  does not count, because you assigned one in the same main category
  (section 5.5);
- “removed” – an automatic category you removed with its × (section 5.5).

![A patch with three categories: the dots show the confidence, the line below where the category comes from.](images/handbook-detail-categories.png)

*A patch with three categories: the dots show the confidence, the line below where the category comes from.*

An author marked “from a duplicate” is not named by the file's own path:
PatchHamster took it from a duplicate of the file (chapter 6).

### 5.5 Editing category, tag and author; the frame at the cell

If an automatic category is wrong or missing, assign one yourself. Under
“Edit category, tag and author”, choose a category and then a term below
it – “no term” is a choice too. You can also choose a tag or type one of
your own, and enter an author. **Assign** sets everything you filled in,
in one step. Enter in the tag or the author field does the same.

Without a selection it applies to the patch on show and to its duplicates
(chapter 6). If you have selected patches in the list, it applies to
them, after a question. **Remove…** then takes away from the selected
patches what the fields name. The context menu of a patch can select all
patches of its folder.

A category you assign comes first within its main category: the automatic
categories of the same main category no longer count. They are hidden,
not deleted. If you remove the last one you assigned there, they count
again.

A wrong automatic category can be removed with its ×. It does not come
back when the folders are read, and this applies to all duplicates. **↶**
makes it count again.

An author you set applies to that one file only (section 6.3).

**The frame at the cell.** A double click on the categories or the author
of a patch, F2, or the pencil button in the categories cell opens a frame
below the row. It is for categories only, and it applies to this one patch
and its duplicates, even if other patches are selected. Typing into the
second field searches all terms of all main categories, your custom
categories included; a hit fills both fields. The × at a category marks it
for removal; a second × takes the mark back. Enter writes everything in
one step. Esc closes the frame and writes nothing, and so does a click
elsewhere. Ctrl+Z takes the step back (section 5.9).

![The frame at the cell, open below the row: the × at a category marks it for removal.](images/handbook-cell-frame.png)

*The frame at the cell, open below the row: the × at a category marks it for removal.*

While the read folders are being read, nothing can be assigned.

### 5.6 Custom categories

Besides the fixed categories you can create your own, for example for a
live set. They are listed under “My categories” and are assigned like any
other category (section 5.5).

To create one, choose “My categories” in the first field under “Edit
category, tag and author” and “+ New custom category…” in the second.
PatchHamster asks for the name, creates the category and assigns it to
the patch on show – or, after a question, to the selected patches. In the
frame at the cell, choose “My categories”, type a new name into the
second field and press Enter.

*Edit → My categories…* lists your custom categories, with **New…**,
**Rename…** and **Delete…**.

Creating, renaming and deleting are each one step of Undo (section 5.9).

### 5.7 Assignments without a patch

What you assigned or removed yourself stays in the index when
PatchHamster no longer finds the patch – for example because a drive is
not plugged in, or a folder is no longer read in. It applies again when
the patch is back (section 4.5).

*Edit → Assignments without a patch…* lists these entries, each with its
reason. There you can delete them: select the rows – “Select all with this
reason” helps – and press **Delete selected permanently…**. A duplicate in
another folder keeps its categories and tags.

After such a deletion, Ctrl+Z no longer takes back the changes made
before it.

### 5.8 Similarly built patches

Right-click a patch and choose “Find similarly built patches”, or press
**Find similar** in the detail panel. PatchHamster then orders the
patches by how similarly they are built: which modules they contain and
how these are wired. The values of the parameters are not compared.

The list then shows up to 50 suggestions, the most similar first.
Duplicates of the patch, and duplicates among the suggestions, are left
out. Only the patches that pass the search and the filters are compared:
to find similar basses, choose that category first. **Back to the list**
ends the suggestions.

A patch without a single module has nothing to compare.

### 5.9 Undo

*Edit → Undo*, or Ctrl+Z, takes back the last change you made yourself:
an assignment, a removal, an Enter in the frame at the cell, or creating,
renaming or deleting a custom category. A change on several selected
patches is one step. You can go back step by step, as far as the start
of the program; when PatchHamster quits, the steps are gone. There is no
redo. The message after a change has a button **Undo** as well. On the Mac
the key is ⌘Z (Command and Z), here and wherever this manual says Ctrl+Z.

Deleting for good cannot be undone: in *Edit → Assignments without a
patch…* (section 5.7), and with the tick “Delete them right away as well”
when a read folder is removed (section 4.6). Afterwards, the changes made
before it can no longer be undone either.

### 5.10 Where the automatic categories come from

PatchHamster sorts every patch it reads. It asks in this order:

1. Does the patch lie in one of the two hand-sorted collections (section
   4.4)? Then its folder there gives the category.
2. Does such a collection in your read folders hold a patch with the same
   content? Then its category applies.
3. Does the reference table know the content? Then the table's category
   applies.
4. Otherwise PatchHamster guesses from the file name and the modules.
5. Otherwise the patch stays without a category – “no category”.

The reference table comes with PatchHamster. For every content in the two
collections it holds the categories and tags it was sorted into, in
PatchHamster's own words. That is why patches are sorted even if you do
not have the collections. If you do have them in a read folder, they
answer first.

Every automatic category carries a confidence – high, medium or low.
Categories from the collections and from the table are high or medium; a
guess is low and often wrong. Correct it yourself (section 5.5).

Where the collections and the table come from: chapter 12.

## 6 Duplicates

### 6.1 What a duplicate is

Two files are duplicates when they are the same byte for byte – whatever
their names, and wherever they lie. Files that differ in a single byte are
not duplicates, even if they sound the same: for example a copy with other
line endings, or a patch that was edited and saved again.

### 6.2 Hiding duplicates

Under *Edit → Settings…*, in the *List* frame: **Hide duplicates**. It is
ticked from the start, and the list then shows each patch once, however
many identical files there are. If you set an author yourself on one of
the copies, the list shows that copy.

Without the tick, every file is in the list, duplicates too, and a
duplicate carries a small mark at the right end of its name.

### 6.3 A correction applies to all copies

Whatever you assign to a patch or remove from it applies to all its
copies, including copies added later. The exception: an author you set
yourself applies to that one file only.

### 6.4 The total above the detail panel

The number on the right, above the detail panel, counts patches, not
files, while “Hide duplicates” is ticked: each duplicate counts only
once. That is why it is then smaller than the number of files in your
read folders. Without the tick, it counts files. Hover over the number to
see both (with tooltips switched on).

## 7 Listening on the G1 and with the G1-Emu

### 7.1 What you need

- **A G1 and a MIDI interface:** the interface at the computer, connected
  with two MIDI cables to the G1's PC connector – the port for the editor.
  Both cables are needed, PC IN and PC OUT.
- **Or the emulator G1-Emu** instead of a G1 (section 7.4).

How to choose the port and connect is described with a picture in section
7.2 and in the [README](../README.md), section “Listen on your G1
(hardware or G1 emulation)”.

### 7.2 The connect button and the display

The connect button says in one word what state the connection is in:
**disconnected**, **connect**, **checking…**, **connected** or **not
connected**. These words are English in both languages of the program.

You choose the port with the arrow **▾** in the button, with a right
click on it, or with F4: the MIDI port of your interface, the PC port of
the G1-Emu (section 7.4) or “Animatek NME” (section 7.5). PatchHamster
keeps the port for the next start, but it does not connect by itself:
after a start the button is blue, **connect**, and a click connects. A
click on green **connected** disconnects. If the button turns red, **not
connected**, see section 10.1.

![Connected: the button is green, and the display shows the preview slot with its patch and the interface with the firmware of the G1.](images/first-steps-4-listen.png)

*Connected: the button is green, and the display shows the preview slot with its patch and the interface with the firmware of the G1.*

The display has two lines: the preview slot with the patch it holds, and
the connection – the interface and the firmware of the G1, or “G1-Mods
v3.09” if the G1 runs the operating system of G1-Mods. On the way through
NME (section 7.5), the second line names the port of NME and the version
of the operating system that NME names for the synth at that port, for
example “NME 2 · NM v3.03”, or “NME 2 · G1-Mods v3.09” with the
operating system of G1-Mods. If NME names no version for that port, the
line says “Animatek NME · Port 2”.

PatchHamster reads the names of the slots when it connects and after
every patch that arrived. A patch you load on the G1 itself appears in
the display only at the next of these moments. “unknown” means that
PatchHamster does not know what the slot holds – for example before it is
connected, or on the way through NME (section 7.5); “empty” means that the
G1 reported the slot as empty.

### 7.3 The preview slot

The G1 holds four patches at a time, in the slots A to D. Listening loads
the patch into one of them, the preview slot, and overwrites the patch
loaded there. So choose a slot whose patch you do not need.

You choose the slot with the buttons A to D beside the display. After
every start, D is chosen. A slot chosen on the G1 itself does not change
the preview slot.

Then click the headphones in the row of a patch, or choose “Preview on the
G1” in its context menu. The headphones turn yellow while the patch is
sent, green when it arrived and red when it did not. Then play the G1 as
usual – from a keyboard or over MIDI. One patch is sent at a time.

A patch that PatchHamster does not send is described in section 10.3.

### 7.4 G1-Emu

G1-Emu is an emulator of the G1 that runs on the computer; the README
links to it. With it you need neither a G1 nor an interface.

Start G1-Emu before you choose the port: the dialog lists only the ports
that exist when it opens. Choose the emulator's PC port, for example
“G1-Emu:PC Port …” – as a plug-in, for example “JUCE:G1-Emu PC Port …” –,
not its MIDI port “G1-Emu:MIDI …”. Listening then works as with a G1
(section 7.3).

### 7.5 With NME: connected directly or at the same G1

In the dialog for the port, choose “Animatek NME” instead of a MIDI
port. PatchHamster then hands the patch to NME, and NME sends it to the
synth it has connected – a G1 or the G1-Emu –, into the preview slot you
chose (section 7.3). The patch NME holds in that slot is replaced; unsaved
changes to it in NME are lost.

- NME must be running, and its MCP bridge must be switched on in NME's
  settings; it is off at first.
- 2.10 patches do not go this way.
- A patch with G1-Mods modules goes this way only to a synth for which
  NME names the operating system of G1-Mods, version 3.09. Otherwise
  PatchHamster does not send it. If NME names another version, it says
  “Not sent – a patch with G1-Mods modules can only be sent to a G1 with
  the G1-Mods OS.” If NME names none – for example because another port
  is chosen in NME –, it says “Not sent – the patch contains G1-Mods
  modules, and NME does not name the G1's operating system. Choose the
  G1's port in NME and try again.” Without NME, PatchHamster does not
  send such a patch at all (section 10.3).
- NME reads the version of the operating system only when it connects
  to the synth: if you change the operating system of the G1 or of the
  G1-Emu, disconnect the synth in NME and connect it again. If
  reconnecting fails, quit NME and start it again.
- PatchHamster finds out by itself to which port of NME the synth is
  connected. If NME has several synths connected, it asks you to choose.
- The display shows no names of slots on this way (section 7.2).
- If the file name contains umlauts or other special characters,
  PatchHamster hands NME a copy under a plain name, so that the name
  arrives readable. Your file stays as it is.

NME and PatchHamster can also be connected to the same G1 at the same
time, each over MIDI. Then NME does not show a patch that PatchHamster
sent: it keeps showing the old one until NME is disconnected from the G1
and connected again. Until then, NME and the G1 do not agree, and a
control in NME acts on another patch than the one NME shows.

### 7.6 With Clavia's editor at the same G1 (Windows)

On Windows, Clavia's editor and PatchHamster can be connected to the
same G1 at the same time: the editor reads the patches from the G1, and
PatchHamster sends a patch into the preview slot beside it (section 7.3).

- The editor does not show a patch that PatchHamster sent by itself.
  After a send from PatchHamster, reload in the editor before you go on
  working there.
- This was seen only with the Windows MIDI service (`midisrv`) running.

### 7.7 No connection

What to do when there is no connection is described in section 10.1.

## 8 Working with your own patches and NME

### 8.1 Editing in NME, saving under a new name

PatchHamster is not an editor (section 1.2). To change a patch, open its
file in Animatek NME, change it there and save it **under a new name** in
a folder of your own. The original then stays as it was.

Saving under the old name overwrites the original file. PatchHamster
cannot prevent that: it protects your patch files only from itself.

If your folder is a read folder with the tick “New and changed patches in
this folder are picked up at every start”, the new patch appears at the
next start, or with **Refresh now** (section 4.2).

The new file is a patch of its own, with another name and another
content. What you assigned to the original does not go with it.

### 8.2 The same name in another folder

If you save an edited patch under its old name into another read folder,
the list shows two patches with the same name. PatchHamster does not stop
this. They are not duplicates, because their files are not the same byte
for byte (section 6.1). Save under a new name, and you can tell them
apart.

### 8.3 What NME can change in a file

NME can change a file when it opens and saves it, even if you change
nothing yourself. It may, for example, limit a value that lies outside
the range it knows, leave out a part of the file it cannot read, or put
the file into a different order. The saved file then differs from the
original, and NME does not show you where.

**2.10 patches:** NME saves them in the newer format and loses parts of
them on the way – the morph settings and the assignments to knobs and
controllers –, without a warning. Look at 2.10 patches in NME, but do not
save them. Which patches these are, the column *Format* of the list shows:
“2.10”.

Keep the original file in any case.

## 9 Backup

### 9.1 Creating a backup

What you assign yourself (categories, tags, authors, removed automatic
categories, your own categories) is kept only in PatchHamster's index,
not in the patch files. A backup preserves it.

*File → Create backup…* saves the backup as a .zip file wherever you
like, also on a USB stick or in a cloud folder. Just not in a read folder,
because that is read in.

### 9.2 Restoring a backup

*File → Restore backup…*, then choose the backup file. If it is not a
valid backup or comes from a newer version of PatchHamster, it is
rejected.

The backup replaces the index and the settings; the current state is
backed up first. PatchHamster then quits, and the backup is restored at
the next start.

This lets you undo a restore: PatchHamster keeps the previous state as a
backup in the folder `Sicherungen` (sections 2.1.5, 2.2.3 and 2.3.3);
the last three are kept.

**From another computer:** A backup brings its read folders along. If one
of them does not exist here, choose it again in the settings afterwards;
your assignments then come back, except an author you set yourself
(section 4.5). Until then they may be listed under *Edit → Assignments
without a patch…* (section 5.7); do not delete them there. The MIDI port
you have chosen stays.

**If something goes wrong:** If PatchHamster cannot back up the current
state at start, for example because the index is busy, the backup stays
scheduled and the next start tries again. If restoring fails for another
reason or is interrupted, everything stays as before. A scheduled backup
can be unscheduled under *File → Restore backup…*.

**Index from a newer version:** If a newer version of PatchHamster created
the index, this version does not open it. Restore a backup that fits.

### 9.3 What a backup contains

A backup is one zip file. It holds:

- the index – the list of your patches, with everything you assigned
  yourself;
- the settings, the list of read folders among them;
- the archive location, where there is one;
- a note that says when, with which version of PatchHamster and on which
  computer the backup was made.

The patch files themselves are not in the backup.

## 10 Common problems

### 10.1 No connection

Click the red button once or twice more first. Sometimes it takes two or
three tries until the connection is made. If that does not help, proceed
as follows:

1. Switch the G1 off.
2. Unplug the MIDI interface from the computer, wait at least 5 seconds,
   plug it back in and wait at least 5 seconds again.
3. Switch the G1 on and wait until it has started.
4. Click the red button.

If it does not work, repeat the steps.

Where PatchHamster can tell more, it says so in a strip above the list,
for example:

- “The MIDI interface cannot be found. Is it plugged in?”
- “The G1 can be heard but does not answer. Please check the cable to PC
  IN on the G1.” – the G1's PC connector needs both cables, PC IN and PC
  OUT.
- “No connection to the G1. Switch the G1 off, unplug the MIDI interface,
  wait 5 seconds, plug it back in, switch the G1 on and connect again.”

Beside these three stands a button **Connect**. In the dialog for choosing
the port, PatchHamster may say: “This machine is offering no MIDI output at
the moment. Plug the interface in and open this dialog again.”

**Linux:** “The Linux MIDI system is fully occupied. Please restart
PatchHamster.”

### 10.2 A patch is missing from the list

- Is the file a patch of version 2 or 3? Files of version 1.10 and files
  PatchHamster cannot read as a patch are not listed (section 4.3).
- Does its name end in `.pch`? Only such files are read (section 4.3).
- Is its folder in the list of read folders, with the tick “The patches
  from this folder are read in” (sections 4.1 and 4.6)?
- Is the patch new or changed? In a folder without the tick “New and
  changed patches in this folder are picked up at every start”, it is not
  picked up by itself. In a folder with the tick, a change that kept the
  size and the modification time exactly the same is not noticed at
  start; **Refresh now** reads it (section 4.2).
- Is the drive with the patch available?
- Is a search or a filter active? Then the list shows only the patches
  that match. Patches without a category are not in the list at first;
  the tick “Show all patches (also those without a category)” in the
  sidebar shows them (section 5.3).
- If “Hide duplicates” is on, the list shows only one patch of each set of
  duplicates (section 6.2).

### 10.3 “damaged” when listening

When you listen to a patch that PatchHamster does not send, it says so
with one of these messages:

- “This patch is damaged and is not sent to the G1.”
- “Not sent – a module is not in Clavia's module list for the G1.”
- “Not sent – the patch contains G1-Mods modules. PatchHamster cannot
  send those yet.”

The last one comes only without NME. On the way through NME, a patch
with G1-Mods modules can go to a G1 with the operating system of G1-Mods
(section 7.5).

What “damaged” means is described in section 4.3.

### 10.4 Mac and Windows: the warning at the first start

**Mac:** At the first start after the download, macOS shows a warning
that PatchHamster was not opened. This version of PatchHamster is not
signed with a developer certificate from Apple and not notarized by
Apple. The warning comes from macOS and speaks the language of macOS.

1. Click the lower of its two buttons, which closes the warning – **not**
   the upper one, which moves PatchHamster to the Trash. The upper one is
   preselected, so do not press Return either.
2. Open System Settings, the section on privacy and security. There, a
   button lets you open PatchHamster anyway.
3. macOS asks for the password of an administrator of this Mac. If your
   own user account is not an administrator account, someone with such
   an account must enter it.
4. Confirm the warning that follows once more. PatchHamster then starts,
   and from then on without a warning.

**Windows:** When you start the installer after the download, Windows
may show a blue warning of Microsoft Defender SmartScreen: it has
stopped an unknown app from starting. This version of PatchHamster is
not signed with a certificate, so Windows does not know its publisher.
The warning comes from Windows and speaks the language of Windows; in
English it is titled “Windows protected your PC”.

1. Click “More info” below the text. At first, the warning shows only
   the button that closes it; after the click, it names the installer
   and “Publisher: Unknown publisher”.
2. Click the left of the two buttons, “Run anyway” – **not** the right
   one, “Don’t run”, which closes the warning without starting the
   installer. The installer then starts (section 2.3.1).

In a trial in November 2026 Safari did not warn while downloading.
Edge warned that the file “isn't commonly downloaded”; the three dots
next to the download offer Keep.

## 11 Feedback

### 11.1 An issue on GitHub

Please report bugs and wishes as an issue on GitHub:

https://github.com/alfnot/patchhamster/issues

Please state:

- the operating system and its version (e.g. Ubuntu 26.04, macOS 26,
  Windows 11)
- the version of PatchHamster from *Help → About PatchHamster* (on the
  Mac *PatchHamster → About PatchHamster*; section 11.2)
- G1 or G1-Emu, and which MIDI interface
- what you did, what happened and what you expected
- on Linux, for installation problems, the log (chapter 2)
- for problems with listening on the G1, the newest of the recordings
  PatchHamster makes when it sends a patch to the G1 – on Windows in
  `%LOCALAPPDATA%\g1patchhamster\mitschnitte\g1_vorhoer\`, on the Mac in
  `~/Library/Application Support/g1patchhamster/mitschnitte/g1_vorhoer/`,
  on Linux in `~/.local/share/g1patchhamster/mitschnitte/g1_vorhoer/`
  (if `XDG_DATA_HOME` is set, there instead of in `~/.local/share`)

Pull requests are welcome; changes are taken over by hand.

### 11.2 The version from “About”

*Help → About PatchHamster* shows under the name which version of
PatchHamster is running. You can select the line with the mouse and copy
it. The settings (*Edit → Settings…*) show the same line. On the Mac,
*About PatchHamster* and *Settings…* are both in the menu *PatchHamster*.

## 12 Sources, licence, thanks

PatchHamster is free software under the GNU General Public License,
version 3 only (GPL-3.0-only), and comes without any warranty. The full
text is in [LICENSE](../LICENSE).

PatchHamster is built on parts by others: Qt and PySide6 with shiboken6
(GNU LGPL version 3), Python (PSF License) and a MIDI library –
python-rtmidi on Linux, supriya-midi on macOS and Windows, both with
RtMidi (MIT License). In the ready-made package for the Mac, their
licence texts are in the folder `THIRD-PARTY-LICENSES`: inside the app,
under `PatchHamster.app/Contents/Resources/`, and in the window of the
`.dmg` next to it (section 2.2.1). In the package for Windows, the
folder lies next to `PatchHamster.exe` in the folder of the program
(section 2.3.1).

*About PatchHamster* also shows the copyright notice of Qt, PySide6 and
shiboken6, in English in both languages:

> Qt, PySide6 and shiboken6: Copyright (C) The Qt Company Ltd. and other contributors.

The Nord Modular file format and the G1's SysEx protocol are not
officially documented. Part of what PatchHamster knows about them comes
from the source code of **Animatek NME** (GPL-3.0). PatchHamster is its
own implementation in Python, not derived from NME's code; NME's output
served as a reference during development. Clavia's original editor
(version 3.03) also served for comparison.

PatchHamster ships three data files from other sources:

- the module catalogue (`modules.xml`) from **Nomad** by Christian
  Schneider (GPL-2.0-or-later), as distributed with Animatek NME – one value
  in it is changed, and the file says so; its module descriptions are based
  on Jan Punter's work;
- the description of the modules that the modified G1 operating system
  adds, from **G1-Mods by Animatek** (`mods-modules.xml`, GPL-3.0-only);
- the reference table (`categories_reference.json.gz`), derived from two
  hand-sorted collections in the Nord Modular Classic Archive:
  CategoriesArchive (Kristof Middendorf, edited by Wout Blommers) and the
  collection by Tony Smyth.

Animatek NME is by Javier Melgar. Thank you, Javier, for your support.
Thanks also to everyone else named here for their work.

The patch files belong to their authors and are not part of this program.
