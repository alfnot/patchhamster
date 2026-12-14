"""Detail panel for one selected patch.

Auftrag 14.3: for every assignment, Oberkategorie and Unterkategorie
together, with confidence and Herkunft directly beside them - never in a
tooltip or a collapsed section. Since Aufgabe 569 the confidence stands in
the box of the category as three dots (decision E-6 of 2026-10-28), and the
Herkunft beside the box, one category to a line (the Auftraggeber's answer
of 2026-10-28 to the question of Aufgabe 569, which set 14.3 above the
tooltip E-6 had named); the tooltip says both once more.

**One fixed shape** (decision E-1 of 2026-10-28, Aufgabe 569; Bericht 568,
Entwurf S): the block "Kategorie, Tag und Autor bearbeiten" first, on a
ground of its own and as tall in every state, then the name of the patch,
the button "Ähnliche suchen", the table of its categories, tags and author,
and the tabs. **Without a patch on show only the block stands** (Aufgabe
570, B7): below it the panel is empty until a patch is shown, whose name
then stands at its fixed place. Up to 569 the same parts stood without a
patch, saying why they were empty. What follows the name may move down from
patch to patch.

Module/cable/voice properties are parsed from the .pch on selection rather
than stored in the index. One file parses in well under a millisecond
(Arbeitspaket 1 measured 50681 files in ~2 s), so this keeps the index
schema focused on what indexing actually needs.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, QStringListModel, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster import provenance
from g1patchhamster.categorize.begriffe import (
    MYPATCHES,
    OHNE_BEGRIFF,
    VOCABULARY,
    Term,
    Vocabulary,
)
from g1patchhamster.index.db import KIND_AUTHOR, KIND_CATEGORY, KIND_TAG
from g1patchhamster.modules.audio_out import AudioOutputs, audio_outputs
from g1patchhamster.modules.extract import AREA_COMMON, extract_modules, is_legacy_morph
from g1patchhamster.modules.properties import compute_properties
from g1patchhamster.parser.scan import parse_patch_file
from g1patchhamster.ui import texts, theme, wheel_guard
from g1patchhamster.ui.data import PatchRow, manual_entry, rejection_entry
from g1patchhamster.ui.edits import author_value, tag_value
from g1patchhamster.ui.delegates import CHIP_PADDING_X
from g1patchhamster.ui.pills import FlowLayout

# Compaction is pure geometry: padding, height and spacing are not ratios
# of two colours, so none of the measured contrasts move. The one lever
# that would have been contrast-relevant is the font size, and it is
# deliberately untouched - chip text sits at 15px, already below WCAG's
# 18.66px boundary and therefore already held to 4.5:1, which it meets at
# 5.91:1. Going smaller would not change the threshold but would be a
# legibility question beyond the standard, in a 320px column.
#
# Since Aufgabe 569 the line below the name, what stands beside a box and
# the legend below the tabs are one point smaller (`_smaller`; the sizes of
# the Vorlage) - all of them in TEXT_MUTED, 5.97:1 on SURFACE, above 4.5:1
# at any size. The boxes keep the panel's size.
PANEL_SPACING = 6
#: The margins of a tab page (`DetailPanel._page`). Up to Aufgabe 568 the
#: audio-output line above the tabs was set in by the same amount (Aufgabe
#: 474, E1); since 569 it is the first row of the tab "Aufbau" (E-7).
PAGE_MARGIN = 8
#: The gap between the names and the values of the tab pages' tables
#: (`PropertyTable`; Aufgaben 475 and 476, E1), in spaces of its font: two, as in
#: the example of the decision - "Stimmen:  16" after the widest name.
TABLE_GAP_SPACES = 2

# The boxes of the categories, the tags and the author by hand repeat the
# list view's chips (decision E-6 of 2026-10-28, Aufgabe 569): ui/theme.py
# colours them by their object names (`Chip`), as it colours the rest of
# the panel. Up to Aufgabe 568 each box carried a style of its own here, of
# two lines - the name, and below it the level and the Herkunft.

#: The level of a category in its box (E-6): three dots, as many filled as
#: the level is high - in the box, so that it is read with the name
#: (Auftrag 14.3). The Herkunft stands beside the box (`_source_text`).
#: Since Aufgabe 570 (B9) the three buttons below "Zuverlässigkeit" in the
#: filter panel carry them too, "●●● hoch" - in the place of the legend
#: below the table, which is gone.
CONFIDENCE_DOTS = {
    provenance.CONFIDENCE_HIGH: "●●●",
    provenance.CONFIDENCE_MEDIUM: "●●○",
    provenance.CONFIDENCE_LOW: "●○○",
}

#: How much of the module list to show, in characters rather than in
#: entries - because the list is one word-wrapped paragraph, and it is
#: characters that turn into lines. Twenty short names take four lines;
#: sixteen long ones take five.
#:
#: **Was 20 entries until Aufgabe 36's follow-up, and that number came
#: from a distribution the change had just replaced.** It was chosen when
#: the list held module *types*, which collapse hard: median 11 distinct
#: types per patch, 90% at or below 17, so a cap of 20 fired for 5% of
#: the archive. Names barely collapse - median 12, but 90% at 30 and up
#: to 91 - so the same 20 began cutting 17.1% of patches, and cutting
#: them while the panel below still showed empty space.
#:
#: Measured over 4000 patches, share of patches cut:
#:
#:   ===========  ======  ======  ======
#:   by entries       20      30      40
#:                 17.1%    7.9%    0.9%
#:   by characters   300     450     600
#:                 12.0%    1.2%    0.3%
#:   ===========  ======  ======  ======
#:
#: 450 restores what 20 used to mean - a limit that rarely fires - and
#: bounds the worst case at about eleven lines in a 300px column. The
#: panel scrolls, so the limit is about not burying the tabs below, not
#: about fitting; `g1patchhamster-dump` still shows every module.
_MAX_MODULE_CHARS = 450

#: However long the names, show at least this many. A patch whose author
#: wrote an essay into one module name must not end up with a list that
#: is nothing but "… and 40 more".
_MIN_MODULE_ENTRIES = 6

#: Signal types in the order they are listed, most common first over the
#: archive (778088 audio, 738517 control, 402956 logic, 155383
#: master-slave). Fixed, not sorted per patch - see `_signal_split`.
_SIGNAL_ORDER = ("audio", "control", "logic", "master-slave")

#: What holds an entry of the two lines of the structure page together
#: (Aufgabe 474, E4; Auftraggeber 2026-10-16): a space that does not
#: break, U+00A0, for every space inside an entry, and a word joiner,
#: U+2060, after every slash. Qt keeps to both - measured: with the
#: spaces alone it still broke "1 master/" from "slave)", at the slash.
#: The joiner has no width (73 px for "master/slave" with and without).
_NO_BREAK_SPACE = "\u00a0"
_WORD_JOINER = "\u2060"
#: Where a name in the tab "Datei" may break when it is too wide for its
#: column (Aufgabe 476; Entscheid des Auftraggebers 2026-10-16): after an
#: underscore, by a space of no width, U+200B. Measured: since the names
#: stand in a column of their own (E1) the values of that tab have 206 px,
#: and "NordLead_Emulation_by_Martinez_Ken" - one word of 219 px, 2366 of
#: 85701 rows - was cut off at the column's right edge.
_ZERO_WIDTH_SPACE = "\u200b"


def _heading(text: str) -> QLabel:
    # Object names rather than inline colours: the stylesheet in theme.py
    # is then the single place a colour is written down.
    label = QLabel(text)
    label.setObjectName("sectionHeading")
    return label


# A box whose herkunft is the reference table carries no tooltip since
# Aufgabe 422 (B.4, Auftraggeber 2026-10-09; it named the table's source
# since Aufgabe 401, Auftrag 208.3, Frage 11, Ort 1). The source is named
# in the settings, under the folder list (SETTINGS_REFERENCE_TABLE_NOTE).


def _provenance(confidence: str, herkunft: str, manual: bool) -> str:
    """"hoch · manuell", not "hoch · manuell · manuell".

    The marker exists to flag a hand-made row whose Herkunft says something
    else - it must not repeat a Herkunft that already reads "manuell".
    """
    text = f"{texts.confidence_label(confidence)} · {texts.provenance_label(herkunft)}"
    # Compared against the identifier, not against the German word it is
    # displayed as: the two were the same string until 2026-08-11, and a
    # label comparison would have started passing silently in English.
    if manual and herkunft != provenance.MANUAL:
        text = f"{text} · {texts.DETAIL_MANUAL_MARKER}"
    return text


def _assignment_provenance(assignment) -> str:
    """The second line of a category box: level and Herkunft
    (`_provenance`) - **for an own category the Herkunft alone**,
    "selbst zugeordnet": it is the user's order, not a guess about the
    sound, and the Zuverlässigkeit does not judge it (decision (11) of
    2026-10-17 on Bericht 488; `ui/data.counting`)."""
    if assignment.oberkategorie == MYPATCHES:
        return texts.provenance_label(assignment.herkunft)
    return _provenance(assignment.confidence, assignment.herkunft, assignment.manual)


def _source_text(assignment) -> str:
    """What stands beside the box of a category (Auftrag 14.3; Aufgabe
    569): its Herkunft - the level is in the box, as dots -, and "selbst
    zugeordnet" where it was made by hand and its Herkunft says something
    else (as `_provenance`). An own category has no level (decision (11) of
    2026-10-17): its Herkunft alone, as `_assignment_provenance`."""
    text = texts.provenance_label(assignment.herkunft)
    if (assignment.oberkategorie != MYPATCHES and assignment.manual
            and assignment.herkunft != provenance.MANUAL):
        text = f"{text} · {texts.DETAIL_MANUAL_MARKER}"
    return text


def _chip_tooltip(assignment) -> str:
    """The tooltip of the box of a category (E-6): "Zuverlässigkeit
    niedrig", "Herkunft: Heuristik Dateiname" - what the dots and the words
    beside the box say, in words."""
    source = texts.provenance_label(assignment.herkunft)
    if assignment.oberkategorie == MYPATCHES:
        return texts.DETAIL_CHIP_TOOLTIP_OWN.format(source=source)
    return texts.DETAIL_CHIP_TOOLTIP.format(
        level=texts.confidence_label(assignment.confidence), source=source)


def _audio_out_text(outputs: AudioOutputs) -> str:
    """Where the patch sends its sound, in words.

    No output module at all is a fact about the patch (0.3% of the
    archive), not a failure to read one - so it is said plainly rather than
    left blank. An output whose stored value the catalog does not cover
    still counts: dropping it silently would claim a patch has fewer
    outputs than it does.
    """
    parts = list(outputs.labels)
    if outputs.unreadable:
        parts.append(texts.DETAIL_UNKNOWN_VALUE)
    if not parts:
        return texts.DETAIL_AUDIO_OUT_NONE
    return texts.DETAIL_AUDIO_OUT_JOIN.join(parts)


def _empty(layout) -> None:
    """Take everything out of a layout, including nested layouts.

    setParent(None) as well as deleteLater(): taking a widget out of a
    layout does not unparent it, so until the deferred delete is processed
    it keeps painting at its old position - visible as the previous
    panel's text showing through behind the new content. Caught on an
    offscreen screenshot while building Arbeitspaket 5.

    Everything this panel adds is a widget, never a bare nested layout -
    a row of buttons goes into a carrier widget (see `_add_file_info`), the
    way `_boxed` already does it. That is not decoration: a widget inside a
    nested layout is not reached by `takeAt` on the outer one, so it would
    stay parented and keep painting. The test above caught exactly that
    when the file section first grew its buttons.

    **hide() before setParent(None)** (Aufgabe 354). A widget added to a
    visible layout is shown later, by a queued call, not at once. If the
    panel is emptied again before that call runs - a hand-made change
    rebuilds it up to three times in one pass: `_edit`, `_apply_filter`,
    `_select_row` - the call finds a widget without a parent and shows it
    as a window of its own, until `deleteLater` takes it away. Measured
    offscreen: twelve such windows for 0 to 2 ms on every add and every
    `×`, before Etappe 1 as after it - the window the Auftraggeber saw
    flash when adding a tag. An explicit hide() is what the queued call
    respects.
    """
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()


class _EnterInSuggestions(QObject):
    """Enter while the suggestions of the author field are open (Aufgabe
    465, B1 of Bericht 464). A suggestion chosen with ↓: Enter sets exactly
    that name. None chosen: Enter only closes the list and sets nothing -
    a second Enter, at the field then, sets what is typed. Until Aufgabe
    465 the completer passed the key on to the field, and "brow" and Enter
    set "brow", half a name, as the author.

    Installed on the list after the completer's own filter, so it is asked
    first and the completer never sees the key. Escape is the completer's:
    it closes the list. The button sets what is in the field, always.

    **The name is handed on after the key, not during it**: setting it
    builds the panel anew, and the field - and the list with it - would be
    deleted while the list is still handling the key. The field is the
    timer's context, so a field that is gone by then hands on nothing."""

    def __init__(self, field: QLineEdit, hand_on: Callable[[], None]):
        super().__init__(field)
        self._field = field
        self._hand_on = hand_on

    def eventFilter(self, watched, event) -> bool:
        if (event.type() != QEvent.Type.KeyPress
                or event.key() not in (Qt.Key.Key_Return, Qt.Key.Key_Enter)):
            return False
        index = watched.currentIndex()
        watched.hide()
        if index.isValid():
            self._field.setText(index.data(self._field.completer().completionRole()))
            QTimer.singleShot(0, self._field, self._hand_on)
        return True


def _author_text(row: PatchRow) -> str:
    """The author, and where it came from if it was not this file's path:
    a twin, or the user (Etappe H4, Aufgabe 464)."""
    if not row.author:
        return "—"
    # The note in brackets is one piece (Aufgabe 477, `_held_together`; the
    # one "by hand" since Aufgabe 478); the line may still break before its
    # bracket.
    if row.author_by_hand:
        return f"{row.author} ({_held_together(texts.DETAIL_MANUAL_MARKER)})"
    if row.author_inferred:
        return f"{row.author} ({_held_together(texts.DETAIL_AUTHOR_INFERRED)})"
    return row.author


#: A module name that is just its type with a number - "OscA1", "Mixer 2"
#: - is the editor's default and repeats what the type column already
#: says. Measured over 3000 patches: 66.7% of all names are exactly this,
#: and suppressing them is what keeps the list the length it was.
#:
#: Deliberately an exact match after stripping digits and punctuation,
#: not a fuzzy one. A near-match rule would have caught another 9.5%, and
#: would sooner or later have hidden a real name behind a resemblance -
#: showing "OscA1" beside type OscA is untidy, hiding "FilterEnv" is a
#: loss.
_TRAILING_NUMBER = re.compile(r"[\s_-]*\d*$")


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _shown_modules(patch) -> list:
    """The modules the structure page names and counts: all of them but
    the morph module of a 2.10 patch (`extract.is_legacy_morph`, Aufgabe
    512, B7). Its four values are the patch's morphs, which 3.0 and the
    G1 keep apart from the modules; any other module the catalog does not
    describe stays, as "Unbekannt (Typ N)"."""
    return [m for m in patch.modules if not is_legacy_morph(patch, m)]


def _module_label(module) -> str:
    """What to call this module: the author's word for it, or its type.

    The fallback is the point - a module the file never named still has
    to appear, and its type is what the editor itself shows for it.
    Since Aufgabe 512 the morph module of a 2.10 patch is not passed in
    (`_shown_modules`); `DETAIL_UNKNOWN_MODULE_TYPE` is for any other.

    **A module of the G1-Mods layer since Aufgabe 591** (S-1; decision F-8
    of 2026-10-30): named by the same rule from the layer's description,
    with " (G1-Mods)" behind it - "Random (G1-Mods)". Only its name, as
    for Clavia's modules; `DETAIL_UNKNOWN_MODULE_TYPE` stays for a number
    neither describes.
    """
    if module.catalog is None:
        if module.mods is not None:
            return texts.DETAIL_MODS_MODULE.format(name=_named(module, module.mods))
        return texts.DETAIL_UNKNOWN_MODULE_TYPE.format(type_id=module.type_id)
    return _named(module, module.catalog)


#: The name in the mark behind a module of the G1-Mods layer, " (G1-Mods)"
#: in both languages (`DETAIL_MODS_MODULE`).
_G1MODS = "G1-Mods"


def _mods_unbroken(entry: str) -> str:
    """`entry` of the module list with no break after the hyphen of
    "G1-Mods" (Aufgabe 592, BF-2 of Bericht 591): "Level (G1-" / "Mods)"
    up to 591. U+2060 behind the hyphen, as `_held_together` keeps a note:
    the hyphen stays the font's own, the joiner has no width. **Only in
    what the label shows** - `_module_label`, which the counts and the tests
    read, is unchanged, and the search works on types (`_add_module_types`).
    The line may still break before "(G1-Mods)", at the space.
    """
    return entry.replace(_G1MODS, _G1MODS.replace("-", "-" + _WORD_JOINER))


def _named(module, described) -> str:
    """The author's name for `module`, or the name of its type
    `described` where the author's is only that with a number."""
    name = (module.instance_name or "").strip()
    if not name:
        return described.name
    stem = _plain(_TRAILING_NUMBER.sub("", name))
    if stem in (_plain(described.name), _plain(described.fullname)):
        return described.name
    return name


def _unbroken(entry: str) -> str:
    """`entry` as one piece that a line cannot break inside: "1 Master/Slave"
    stays on one line, number, word and both halves of the slash.

    The two lines of the structure page break only after a comma or before
    the opening bracket (Aufgabe 474, E4): "Kabel: 15 (10 Audio, 1
    Steuerung, 3 Logik," / "1 Master/Slave)". Up to 473 a narrow column
    broke them anywhere - "1" at the end of one line and "Master/Slave)"
    on the next, or "master/" / "slave)" in English (Bericht 473, B-1).
    Done here, where the line is put together, not in the text tables:
    they keep their ordinary spaces. Since Aufgabe 475 the name stands in
    a column of its own (`PropertyTable`), and only the value is a line
    that breaks.
    """
    return entry.replace(" ", _NO_BREAK_SPACE).replace("/", "/" + _WORD_JOINER)


def _breakable(name: str) -> str:
    """`name` - an author, a read folder - with a place to break after
    every underscore: "NordLead_Emulation_by_" / "Martinez_Ken" rather
    than cut off at the column's edge (Aufgabe 476).

    Only a name too wide for its line breaks there: a line breaks at the
    last place that still fits, and a name that fits keeps its line as
    before - "FM_for_Xmas" / "(aus inhaltsgleicher Kopie)" as without the
    marks. Nothing visible is added; U+200B has no width."""
    return name.replace("_", "_" + _ZERO_WIDTH_SPACE)


def _held_together(note: str) -> str:
    """`note` - the Herkunft of an author, "aus einem Duplikat" since Aufgabe
    499 (W4; "aus inhaltsgleicher Kopie" until then, the wording measured
    below) - as one piece that a line cannot break inside (Aufgabe 477, E1;
    Auftraggeber 2026-10-16): "FM_for_Xmas" / "(aus inhaltsgleicher
    Kopie)", as a long author already stood, rather than "FM_for_Xmas (aus
    inhaltsgleicher" / "Kopie)" (Bericht 476, B-5; 18218 rows).

    U+00A0 for every space, and U+2060 after every hyphen: measured, with
    the spaces alone English still broke "(from a content-" / "identical
    copy)", at the hyphen - as 474 found at the slash. The text stays the
    same character for character and as wide: U+00A0 is as wide as the
    space it stands for, U+2060 has no width (measured, 3 and 0 px).
    The whole note is narrower than the column of the values at the
    panel's least width (148 px in German, 172 px in English, against 206
    and 205 px; Bericht 477), so it never has to be cut off.

    Since Aufgabe 478 (B-1 of Bericht 477) the note of an author set by
    hand too: "InConstruction_Wout" / "(selbst zugeordnet)" rather than
    "InConstruction_Wout (selbst" / "zugeordnet)"; 108 and 98 px wide.
    """
    return note.replace(" ", _NO_BREAK_SPACE).replace("-", "-" + _WORD_JOINER)


def _entries(entries: Iterable[str]) -> str:
    """The entries of a bracket, each kept together, one after another
    with ", " - the line breaks after the comma, if it must."""
    return ", ".join(_unbroken(entry) for entry in entries)


def _area_split(patch) -> str:
    """" (19 in der Stimme, 2 gemeinsam)", or nothing at all.

    Only when the patch really has both halves. A patch entirely in the
    voice area has nothing to split, and saying "0 gemeinsam" would be
    noise; a v2.10 patch would say the same thing without meaning it,
    because that format names no areas and this program reads it as
    all-poly by convention (see `extract.AREA_POLY`). Staying silent is
    the honest answer for both.

    **In brackets since Aufgabe 473** (E3, Auftraggeber 2026-10-16):
    `Module: 15 (12 in der Stimme, 3 gemeinsam)`; up to 472 the split
    stood behind ` - `. Nothing to split means no brackets either - the
    line stays `Module: 5`, never `Module: 5 ()`.

    Each of the two entries is kept together since Aufgabe 474
    (`_unbroken`). The text table writes them as one text with a comma
    between them, so it is taken apart at ", " - a wording without a
    comma would be kept together whole.
    """
    common = sum(1 for module in patch.modules if module.area == AREA_COMMON)
    if not common:
        return ""
    poly = len(patch.modules) - common
    split = texts.DETAIL_AREA_SPLIT.format(poly=poly, common=common)
    return f" ({_entries(split.split(', '))})"


def _signal_split(patch) -> str:
    """" (12 Audio, 20 Steuerung, 6 Logik)", or nothing at all.

    What the cables carry, which a bare total does not say. The Nord
    Modular draws each signal type in its own colour, so this is the
    number the editor shows as four colours of cable - a patch that is
    mostly control cables is a modulation study, one that is mostly audio
    is a signal chain, and the totals alone cannot tell them apart.

    In `_SIGNAL_ORDER`, not by frequency: a fixed order means two patches
    can be compared by eye without reading the labels each time.

    In brackets since Aufgabe 473, like `_area_split`: `Kabel: 20 (12
    Audio, 6 Steuerung, 2 Logik)`, and a patch without cables keeps
    `Kabel: 0` with no brackets. Each entry kept together since Aufgabe
    474 (`_unbroken`).
    """
    counted = Counter(cable.signal for cable in patch.cables)
    if not counted:
        return ""
    known = [
        f"{counted[name]} {texts.signal_label(name)}"
        for name in _SIGNAL_ORDER if counted[name]
    ]
    rest = sum(count for name, count in counted.items() if name not in _SIGNAL_ORDER)
    if rest:
        known.append(f"{rest} {texts.DETAIL_SIGNAL_OTHER}")
    return f" ({_entries(known)})"


def _muted(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("mutedText")
    label.setWordWrap(True)
    return label


def category_path(assignment) -> str:
    """How the panel names one assignment: by the path the column browser
    files it under - "Keys › Organ", "Instrumente › Bell › Clear"
    (decision of 2026-10-10 on Bericht 432, Frage 9 (c); Aufgabe 435).
    The wording is the browser's own (`texts.term_path`).

    Up to Aufgabe 434 the raw folder name stood here after an arrow:
    whoever chose "Keys › Organ / Clav" in the browser read "Keys → ORGAN
    and CLAV 3.03" beside the list. The folder name is no longer shown in
    this panel - not in a tooltip either: no box carries one since Aufgabe
    422 (B.4).

    An assignment without a Begriff is named by its Oberkategorie alone,
    not as "› ohne Begriff". That entry of the browser is a statement
    about the whole file - it carries the Oberkategorie and no Begriff in
    it at all (rule D1, `carried_terms` in ui/data.py) - and a bare
    assignment beside one that names a Begriff does not make it true.

    **Also when it names a Feinbegriff** (decision of 2026-10-11 on
    Bericht 439, Frage 4 (3) (β); Aufgabe 442): up to then it read "Synth
    › ohne Begriff › Bright", a path the browser no longer offers
    (ui/browser.py, W-e). The character stands in the tag box below,
    "#bright" - every folder that gives such a Feinbegriff gives a tag for
    it (tests/test_begriffe.py keeps that). A Feinbegriff below a Begriff
    is named as before.
    """
    if assignment.begriff is None:
        return texts.oberkategorie_label(assignment.oberkategorie)
    return texts.term_path(assignment.oberkategorie, assignment.begriff, assignment.feinbegriff)


def removal_entry(assignment) -> tuple[str, str, str]:
    """What `×` beside a category made by hand takes back: (Oberkategorie,
    Begriff, Feinbegriff) as the correction behind it names them
    (`ui/data.manual_entry`), '' for none - a signal carries no None."""
    oberkategorie, begriff, feinbegriff = manual_entry(assignment)
    return oberkategorie, begriff or "", feinbegriff or ""


def category_boxes(assignments) -> list[tuple[str, str, object]]:
    """The category boxes of one patch: (first line, second line, the
    assignment), one for each assignment - but boxes that would read the
    same word for word are one (decision of 2026-10-12, E1; Aufgabe 443).

    Since Aufgabe 442 an assignment without a Begriff is named by its
    Oberkategorie alone, and a patch filed in "Synth" through two folders
    showed "Synth / hoch · Hash-Treffer" twice, up to five times - 1674
    files of the asus index, which read as a fault of the display
    (Bericht 442, B1). Compared is what is displayed: the name
    (`category_path`) and the line below it, Konfidenz and Herkunft
    (`_provenance`). Boxes that differ in either stay apart. The first of
    its wording stands for the rest, at its place.

    **An assignment made by hand is never taken together** with another,
    not with one made by hand either: its box carries the × that removes
    exactly that one (Etappe H, F8).

    So there may be fewer boxes than the index holds assignments.
    """
    boxes: list[tuple[str, str, object]] = []
    seen: set[tuple[str, str]] = set()
    for assignment in assignments:
        wording = (category_path(assignment), _assignment_provenance(assignment))
        if not assignment.manual:
            if wording in seen:
                continue
            seen.add(wording)
        boxes.append((*wording, assignment))
    return boxes


def hidden_boxes(row: PatchRow) -> list[tuple[str, str, object]]:
    """The boxes of the automatic assignments an assignment made by hand
    takes precedence over (`PatchRow.hidden`), as `category_boxes` gives
    them - those that read the same word for word are one (decision of
    2026-10-11 on Bericht 438, Frage 3 (b); Etappe H2, Aufgabe 445).

    **What names the same as an assignment made by hand is not shown**: a
    box "Instrumente › Guitar - verdeckt" below "Instrumente › Guitar -
    von Hand" would say that the same hides the same (Bericht 438, C.3).
    Compared is the name alone (`category_path`); the line below it always
    differs."""
    by_hand = {category_path(a) for a in row.assignments if a.manual}
    return category_boxes([assignment for _position, assignment in row.hidden
                           if category_path(assignment) not in by_hand])


def panel_boxes(row: PatchRow) -> list[tuple[str, str, object, bool]]:
    """Every category box of the panel, top to bottom: (first line, second
    line, the assignment, whether it is hidden).

    The assignments that count stand as `category_boxes` gives them. The
    hidden ones of an Oberkategorie stand **below the last one made by
    hand of that Oberkategorie**: what holds comes first, and what it
    replaced is read below it."""
    shown = category_boxes(row.assignments)
    hidden = hidden_boxes(row)
    last_by_hand = {assignment.oberkategorie: position
                    for position, (_line, _below, assignment) in enumerate(shown)
                    if assignment.manual}
    boxes: list[tuple[str, str, object, bool]] = []
    for position, (line, below, assignment) in enumerate(shown):
        boxes.append((line, below, assignment, False))
        if last_by_hand.get(assignment.oberkategorie) == position:
            boxes.extend((*box, True) for box in hidden
                         if box[2].oberkategorie == assignment.oberkategorie)
    return boxes


def rejected_boxes(row: PatchRow) -> list[tuple[str, str, object]]:
    """The boxes of the automatic assignments removed by hand
    (`PatchRow.rejected`; Aufgabe 597, S3 of Bericht 595), as
    `category_boxes` gives them - those that read the same word for word
    are one. The panel shows them below everything that counts, muted and
    struck through, each with "↶" (decision B-b of 2026-10-31 on Bericht
    595, F-4)."""
    return category_boxes([assignment for _position, assignment in row.rejected])


def term_choices(oberkategorie: str,
                 vocabulary: Vocabulary = VOCABULARY) -> list[tuple[str, Term]]:
    """What the second drop-down of "Selbst zuordnen" offers below one
    Oberkategorie: (wording, entry), top to bottom (Auftrag Abschnitt
    198.3 N13; decision of 2026-10-11 on Bericht 438, Frage 1 (b)).

    The Begriffe by name, each followed by its Feinbegriffe as a path -
    "Organ", "Organ › Distorted", "Organ › Leslie" -, and last "ohne
    Begriff" - where the vocabulary has it: below MyPatches there is none
    (decision (10) of 2026-10-17 on Bericht 488). By name and not by how
    often the index carries them, as the column browser orders its rows:
    in a drop-down one looks for a name one knows, and an index without a
    patch has no counts.

    **Exactly the entries a category by hand may name** (`ui/edits.py`):
    from the vocabulary, whether or not a patch carries them (Auftrag
    Abschnitt 204.4 E6), and no Feinbegriff below "ohne Begriff" - that is
    a sound character, set by hand as a tag. 119 with the vocabulary of
    `categorize/begriffe.py`."""
    choices: list[tuple[str, Term]] = []
    for begriff in sorted(vocabulary.begriffe.get(oberkategorie, ()), key=str.casefold):
        choices.append((begriff, Term(begriff)))
        choices.extend(
            (f"{begriff}{texts.PATH_SEPARATOR}{feinbegriff}", Term(begriff, feinbegriff))
            for feinbegriff in sorted(vocabulary.feinbegriffe.get((oberkategorie, begriff), ()),
                                      key=str.casefold))
    if oberkategorie not in vocabulary.without_ohne_begriff:
        choices.append((texts.BROWSER_NO_TERM, OHNE_BEGRIFF))
    return choices


#: Whom the one button of "Selbst zuordnen" hands on to (Aufgabe 565;
#: `DetailPanel.assign_requested`): the patch on show, the ticked patches.
#: Up to Aufgabe 568 also the whole folder of the patch on show
#: (`TARGET_FOLDER`), whose way is gone (E-5).
TARGET_ROW = "row"
TARGET_CHECKED = "checked"

#: An open drop-down of "Selbst zuordnen" shows this many rows and
#: scrolls for the rest (Bericht 438, P6 and B14).
CHOOSER_ROWS = 14


class Chooser(QComboBox):
    """A drop-down of "Selbst zuordnen".

    **It scrolls after `CHOOSER_ROWS` rows.** `setMaxVisibleItems` alone
    does nothing in the style of the program: Fusion opens a drop-down
    like a menu, in its whole length - 28 Begriffe below Instrumente
    reached 28 px below the window (measured, Bericht 438, B14). The rule
    `combobox-popup: 0` in ui/theme.py, by this widget's object name,
    makes it a list that honours the number.

    **The open list shows its scroll bar.** Qt switches it off for a
    drop-down it opens like a menu and puts arrows at both ends instead;
    as a list it has neither, and fourteen rows stood there with nothing
    to say that more follow (seen on the first picture of Aufgabe 445).

    **It never reaches below the window.** Qt keeps an open list on the
    screen, not in the window; where it would end below the window's
    lower edge it is moved above the field, and where it fits on neither
    side it takes the larger one and scrolls.

    As wide as the layout makes it, whatever it holds: a long tag of the
    user's own would otherwise widen the panel.

    **A guarded row is passed over by the wheel and the arrow keys**
    (`guarded`; Aufgabe 491, S-2): "+ Neue eigene Kategorie…" is no entry
    but a way to make one, and a turn of the wheel over the closed field
    reached it and opened the window of a name. It is chosen only in the
    open list - a click, or Enter on it. While the wheel or a key moves
    the closed field, `stepping` is True; a move that lands on the guarded
    row is taken back."""

    def __init__(self, name: str):
        super().__init__()
        self.setObjectName(name)
        # The wheel only with the focus or the list open (Aufgabe 495,
        # Punkt 9); with it, `wheelEvent` below as before.
        wheel_guard.guard(self)
        self.setMaxVisibleItems(CHOOSER_ROWS)
        self.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)
        #: The row the wheel and the arrow keys pass over; None for none.
        self.guarded: int | None = None
        #: True while the wheel or a key moves the closed field.
        self.stepping = False

    def setEditable(self, editable: bool) -> None:
        """As QComboBox's - and the focus by click and Tab again after it.

        **On the Mac, Qt sets the focus policy anew here** (Aufgabe 644;
        Bericht 559, B5; Bericht 643, B-9): `QComboBoxPrivate::
        updateFocusPolicy`, under `Q_OS_MACOS` only, gives an editable field
        `Qt::WheelFocus`. That took back what `wheel_guard.guard` set in
        `__init__`, and at the Mac the tag field and the author field
        changed their entry on a turn of the wheel that was meant for the
        panel. Under Linux and Windows the line below changes nothing.
        tests/test_ui_wheel_mac_644.py sets the rule of the Mac."""
        super().setEditable(editable)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event) -> None:
        self._step(lambda: super(Chooser, self).wheelEvent(event))

    def keyPressEvent(self, event) -> None:
        self._step(lambda: super(Chooser, self).keyPressEvent(event))

    def _step(self, qt_step: Callable[[], None]) -> None:
        """Let Qt move the closed field, and take a move back that ends on
        the guarded row - the guarded row is the last, so "back" is where
        the field stood. The open list does not come here: its keys and
        clicks go to the list."""
        before = self.currentIndex()
        self.stepping = True
        try:
            qt_step()
        finally:
            self.stepping = False
        if self.guarded is not None and self.currentIndex() == self.guarded:
            self.setCurrentIndex(before)

    def showPopup(self) -> None:
        self.view().setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        super().showPopup()
        popup = self.view().window()
        window = self.window().geometry()
        rect = popup.geometry()
        if rect.bottom() <= window.bottom():
            return
        # Above the field the list ends where Qt itself lets it end when
        # it runs out of screen: on the field's upper edge.
        field_top = self.mapToGlobal(QPoint(0, 0)).y()
        above = field_top + 1 - window.top()
        below = window.bottom() + 1 - rect.top()
        if rect.height() <= above:
            rect.moveBottom(field_top)
        elif below >= above:
            rect.setHeight(below)
        else:
            rect.setHeight(above)
            rect.moveBottom(field_top)
        popup.setGeometry(rect)


def mnemonic_safe(text: str) -> str:
    """`text` for a button: Qt reads "&" in the text of a button as the
    mark of a shortcut and shows the next letter underlined, and the "&"
    itself not at all - "Off&3adding" stood as "Off3adding" with the 3
    underlined (Bericht 564, BF-3). "&&" is one "&" (Aufgabe 565, B7)."""
    return text.replace("&", "&&")


def target_line(count: int, outside: int, files: bool = False) -> tuple[str, str]:
    """"Gilt für" above the fields of the block, as its two lines (`TargetLine`):
    whom the fields apply to, on one line - "Gilt für: diesen Patch" while
    nothing is selected, else "Gilt für: 3 ausgewählte Patches" - and on the
    second **only an addition** (decision B3 of 2026-10-28, Aufgabe 570): how
    many of them the current filter does not list, "davon 1 nicht im Filter",
    where there are any (M-6) - they count, though the list does not show them
    among its hits. Else the second is "", and its place stays empty. In
    Aufgabe 569 (E-2) the second line always said which those are, "den
    angeklickten in der Liste", "die ausgewählten in der Liste"; up to 568 one
    sentence (Aufgabe 565, B2).

    **`files`: counted in files** - "Gilt für: 3 ausgewählte Dateien" - while
    "Duplikate ausblenden" is off and the list shows every file (decision of
    2026-10-18, Punkt 2; Aufgabe 495)."""
    if not count:
        return texts.EDIT_TARGET_ROW, ""
    stem = "EDIT_TARGET_FILES" if files else "EDIT_TARGET_CHECKED"
    one = count == 1
    first = (getattr(texts, stem + "_ONE") if one
             else getattr(texts, stem).format(count=texts.grouped(count)))
    if not outside:
        return first, ""
    second = (getattr(texts, stem + "_ONE_OUTSIDE") if one
              else getattr(texts, stem + "_OUTSIDE").format(outside=texts.grouped(outside)))
    return first, second


def _field_label(text: str) -> QLabel:
    """The label of a field of "Selbst zuordnen" - on its left since
    Aufgabe 569 (E-3), above it since Aufgabe 565 (B1)."""
    label = QLabel(text)
    label.setObjectName("fieldLabel")
    return label


def _smaller(widget: QWidget) -> None:
    """One point smaller than the panel's text: the second line of "Gilt
    für", the line below the name, what stands beside a box and below the
    tabs (Aufgabe 569; the sizes of the Vorlage, 12 px against 13)."""
    font = widget.font()
    font.setPointSizeF(font.pointSizeF() - 1)
    widget.setFont(font)


def _chip_height(widget: QWidget) -> int:
    """How tall a box of the table below the name is (`Chip`): a line of
    its text, a pixel above and below, and its frame."""
    return widget.fontMetrics().height() + 4


class ElidedLabel(QLabel):
    """One line of text, shortened where it does not fit (Aufgabe 569) -
    the name of the patch in its middle (decision E-6 of 2026-10-28), the
    name in a box at its end (`Chip`). As wide as the whole text asks and as
    narrow as the layout makes it: a long name never widens the panel, like
    a long tag (`Chooser`).

    `tooltip`: the whole text is the tooltip, always (the name, E-6). Else
    the tooltip is `extra`, with the whole text above it where it is cut."""

    def __init__(self, text: str, mode: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle, *,
                 tooltip: bool = False, extra: str = ""):
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._mode = mode
        self._tooltip = tooltip
        self._extra = extra
        self._full = ""
        self.set_full(text)

    def full_text(self) -> str:
        """The text before it is shortened."""
        return self._full

    def set_full(self, text: str) -> None:
        self._full = text
        self.updateGeometry()
        self._fit()

    def sizeHint(self) -> QSize:
        metrics = self.fontMetrics()
        margins = self.contentsMargins()
        return QSize(metrics.horizontalAdvance(self._full) + margins.left() + margins.right() + 1,
                     metrics.height() + margins.top() + margins.bottom())

    def minimumSizeHint(self) -> QSize:
        hint = self.sizeHint()
        hint.setWidth(min(hint.width(), 3 * self.fontMetrics().horizontalAdvance("…")))
        return hint

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self.updateGeometry()
            self._fit()

    def _fit(self) -> None:
        shown = self.fontMetrics().elidedText(self._full, self._mode,
                                              max(self.contentsRect().width(), 0))
        if shown != self.text():
            self.setText(shown)
        if self._tooltip:
            tip = self._full
        else:
            tip = "\n".join(part for part in (self._full if shown != self._full else "",
                                                self._extra) if part)
        if tip != self.toolTip():
            self.setToolTip(tip)


class Chip(QFrame):
    """A category, a tag or the author by hand as a box in the table below
    the name (decision E-6 of 2026-10-28, Aufgabe 569), drawn as the list
    draws them (`ui/delegates`): ui/theme.py colours it by its object name -
    `categoryChip`, `ownChip` for an own category, `hiddenAssignment` for
    one replaced by a category made by hand, `undeterminedChip` for "ohne
    Kategorie", dashed, `tagChip` and `authorByHand`.

    The words in it are cut at their end where the column is too narrow;
    the whole of them then stands in the tooltip, above what the box says
    there. The level of a category stands in it as dots (`dots`), and `×` -
    for what was made by hand, since Aufgabe 597 for an automatic category
    too - at its end (`remover`); "↶" there at a removed one. Its words are
    struck through where it is removed (`struck`). Up to Aufgabe 568 a box of
    two lines, as wide as the panel."""

    def __init__(self, kind: str, text: str, *, dots: str = "", tooltip: str = "",
                 remover: QPushButton | None = None, struck: bool = False):
        super().__init__()
        self.setObjectName(kind)
        bar = QHBoxLayout(self)
        bar.setContentsMargins(CHIP_PADDING_X, 1, 2 if remover is not None else CHIP_PADDING_X, 1)
        bar.setSpacing(4)
        self._label = ElidedLabel(text, Qt.TextElideMode.ElideRight, extra=tooltip)
        self._label.setObjectName("chipText")
        if struck:
            self.set_struck(True)
        bar.addWidget(self._label, 1)
        if dots:
            mark = QLabel(dots)
            mark.setObjectName("chipDots")
            mark.setToolTip(tooltip)
            bar.addWidget(mark)
        if remover is not None:
            remover.setFixedSize(16, 16)
            bar.addWidget(remover)
        self.setToolTip(tooltip)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

    def text(self) -> str:
        """What the box names, whole."""
        return self._label.full_text()

    def set_struck(self, struck: bool) -> None:
        """Its words struck through, or no longer - a removed category on
        the right, one marked in the frame at the cell (Aufgabe 600). In the
        font, not the stylesheet: a QLabel draws no text-decoration of a
        style sheet."""
        font = self._label.font()
        font.setStrikeOut(struck)
        self._label.setFont(font)

    def is_struck(self) -> bool:
        return self._label.font().strikeOut()


class ChipLine(QWidget):
    """A box and, small and muted, what it says of itself - the Herkunft
    of a category (Auftrag 14.3; Aufgabe 569), "selbst zugeordnet" of the
    author by hand: **beside the box where both fit on one line, else
    below it.** So the box is not cut for the words nor the words for the
    box. On the first pictures of Aufgabe 569 the words stood beside the
    box at any width: "Bass › Bass Car…" beside "selbst zugeordnet" in two
    lines, and with the box kept whole the words were cut at the panel's
    edge. Below the box they wrap."""

    def __init__(self, chip: Chip, words: str):
        super().__init__()
        self.setObjectName("chipLine")
        self.chip = chip
        self.words = QLabel(words)
        self.words.setObjectName("chipSource")
        self.words.setTextFormat(Qt.TextFormat.PlainText)
        self.words.setWordWrap(True)
        _smaller(self.words)
        # Never wider than what is left: the box decides, the words follow.
        self.words.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(8)
        self._grid.setVerticalSpacing(2)
        self._grid.setColumnStretch(1, 1)
        self._grid.addWidget(chip, 0, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._beside: bool | None = None
        self._place(True)

    def is_beside(self) -> bool:
        return bool(self._beside)

    def _fits(self) -> bool:
        return (self.chip.sizeHint().width() + self._grid.horizontalSpacing()
                + self.words.fontMetrics().horizontalAdvance(self.words.text())) <= self.width()

    def _place(self, beside: bool) -> None:
        if beside == self._beside:
            return
        self._beside = beside
        self._grid.removeWidget(self.words)
        if beside:
            self.words.setMinimumHeight(_chip_height(self.chip))
            self.words.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self._grid.addWidget(self.words, 0, 1)
        else:
            self.words.setMinimumHeight(0)
            self.words.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            self._grid.addWidget(self.words, 1, 0, 1, 2)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._place(self._fits())


class TargetLine(QWidget):
    """"Gilt für" below the heading of the block (decision B3 of 2026-10-28,
    Aufgabe 570): in bold on one line whom the fields apply to, "Gilt für:
    diesen Patch" or "Gilt für: 3 ausgewählte Patches", and below it, small
    and muted, only an addition - "davon 1 nicht im Filter" (`target_line`);
    without one its place stays empty. At the start, while nothing is shown
    or selected, both stay empty (B2; up to 569 a grey sentence, `EDIT_START`).
    While a run reads the folders, the sentence why everything is grey stands
    over both lines (`show_note`; F-3 of Aufgabe 569).

    **Always as tall as two lines**, also where one would do or none is
    needed, so that the fields below never move (E-1). Up to Aufgabe 568 one
    line above the button, which wrapped where it was long; in 569 the second
    line always said which patches those are ("den angeklickten in der
    Liste")."""

    def __init__(self):
        super().__init__()
        self.setObjectName("assignTargetLine")
        self.first = ElidedLabel("", Qt.TextElideMode.ElideRight)
        self.first.setObjectName("assignTarget")
        self.second = ElidedLabel("", Qt.TextElideMode.ElideRight)
        self.second.setObjectName("assignTargetHow")
        _smaller(self.second)
        self.note = QLabel()
        self.note.setObjectName("assignNote")
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        self.note.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        lines = QVBoxLayout(self)
        lines.setContentsMargins(0, 0, 0, 0)
        lines.setSpacing(0)
        lines.addWidget(self.first)
        lines.addWidget(self.second)
        lines.addWidget(self.note)
        lines.addStretch(1)
        self.setFixedHeight(max(self.first.fontMetrics().height() + self.second.fontMetrics().height(),
                                2 * self.note.fontMetrics().lineSpacing()) + 2)

    def show_target(self, first: str, second: str) -> None:
        """Whom the fields apply to and the addition; "" leaves a line empty."""
        self.note.hide()
        self.first.set_full(first)
        self.second.set_full(second)
        self.first.show()
        self.second.show()

    def show_note(self, sentence: str) -> None:
        self.first.hide()
        self.second.hide()
        self.note.setText(sentence)
        self.note.show()

    def text(self) -> str:
        """What it says, its lines one below the other; "" where it is empty."""
        if not self.note.isHidden():
            return self.note.text()
        return "\n".join(line for line in (self.first.full_text(), self.second.full_text())
                         if line)


class PropertyTable(QWidget):
    """"Module:", "Kabel:" and "Stimmen:" on the tab "Aufbau", as a table
    of two columns (Aufgabe 475, E1; Auftraggeber 2026-10-16, on the
    program where "1 Master/Slave)" - the second line of the cables -
    began at the left edge, under "Kabel:"). Since Aufgabe 476 (E1) the
    rows of the tabs "Verhalten" and "Datei" too, a table on each page,
    so the values of a page begin behind the widest name of that page:

        Module:   13 (10 in der Stimme, 3 gemeinsam)
        Kabel:    15 (10 Audio, 1 Steuerung, 3 Logik,
                  1 Master/Slave)
        Stimmen:  16

    **A grid with a label of its own for every name and every value.**
    The names' column is as wide as the widest name of the language, so
    the three values begin in one column, and a value that wraps wraps
    inside its own label - its second line begins under its first. The
    names do not wrap and stand at the top of their row, on the value's
    first line. A table in rich text was the other way (as
    `orphans.note_tooltip`); it breaks by Qt's rules for documents, not by
    those of a word-wrapped label (Bericht 467), and the column of the
    values would be a number in its markup rather than a widget's edge.

    The gap after the widest name is `TABLE_GAP_SPACES` spaces of the
    font. No margin of its own: the table begins where the text of the tab
    begins, as the one label did up to 474. No gap between the rows: one
    row is one line of the label, so the block is as tall as before. In
    `mutedText`, like the label was. The wording is the tables'; the
    entries of a value are kept together as in 474 (`_unbroken`), the name
    and the value no longer need to be - they are two labels.
    """

    def __init__(self, rows: Iterable[tuple[str, str]]):
        super().__init__()
        self.setObjectName("propertyTable")
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setVerticalSpacing(0)
        grid.setColumnStretch(1, 1)
        self._cells: list[tuple[QLabel, QLabel]] = []
        for index, (name, value) in enumerate(rows):
            name_label = _muted(f"{name}:")
            name_label.setWordWrap(False)
            value_label = _muted(value)
            value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            grid.addWidget(name_label, index, 0,
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            grid.addWidget(value_label, index, 1)
            self._cells.append((name_label, value_label))
        self._grid = grid
        self._fit_gap()

    def cells(self) -> list[tuple[QLabel, QLabel]]:
        """The name and the value of every row, top to bottom."""
        return list(self._cells)

    def _fit_gap(self) -> None:
        self._grid.setHorizontalSpacing(
            TABLE_GAP_SPACES * self.fontMetrics().horizontalAdvance(" "))

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._fit_gap()


class DetailPanel(QWidget):
    """The selected patch, and - since Arbeitspaket 9 - a way to correct it.

    The panel does not write anything itself. It emits what the user asked
    for and lets MainWindow own the database, so the correction path stays
    testable without a window and the panel stays a view.
    """

    #: The patch whose structural neighbours the user wants to see.
    similar_requested = Signal(object)

    #: Path to the clipboard, and the containing folder to the file
    #: manager. Signals rather than done here, like every other side
    #: effect in this panel: MainWindow owns them, so a test can watch
    #: what was asked for without a clipboard or a file manager taking
    #: part.
    path_copy_requested = Signal(object)
    folder_open_requested = Signal(object)

    #: A category by its whole entry - (row, Oberkategorie, Begriff,
    #: Feinbegriff), '' for none: a signal carries no None -, a tag as
    #: (row, tag); for adding and removing. Several categories by hand may
    #: stand in one Oberkategorie, and `×` takes the one it stands beside
    #: (`removal_entry`; Etappe H, Aufgaben 444 and 445).
    category_added = Signal(object, str, str, str)
    category_removed = Signal(object, str, str, str)
    #: An automatic category removed with `×` at its box (Aufgabe 597, S3 of
    #: Bericht 595; decision (c) of 2026-10-31 on Bericht 594, F-2) as (row,
    #: the assignment) - `ui/edits.reject_category` takes the entry shown
    #: (K1), at a second place the assignment it is made from (F-6). "↶" at a
    #: removed one lets it count again: (row, Oberkategorie, Begriff,
    #: Feinbegriff) of the entry, '' for none (F-4, B-b).
    category_rejected = Signal(object, object)
    category_unrejected = Signal(object, str, str, str)
    tag_added = Signal(object, str)
    tag_removed = Signal(object, str)

    #: The author by hand (Etappe H4, Aufgabe 464): set as (row, the name as
    #: typed), taken away with `×` as (row, the name). Up to Aufgabe 568 the
    #: folded section of the folder had signals of its own for all three
    #: (`folder_*_requested`; Etappe H3), whose way is gone (E-5).
    author_set = Signal(object, str)
    author_removed = Signal(object, str)
    #: A sentence for the window's notice strip: the panel has no place of
    #: its own to say why a click led to nothing.
    notice = Signal(str)
    #: "+ Neue eigene Kategorie…" was chosen in the second drop-down below
    #: "Eigene Kategorien" (P-c, Aufgabe 490), with the row shown. The
    #: window asks for the name, makes it and assigns it to the row - one
    #: step; with ticks (the row None) to the ticked patches, after a
    #: question (Aufgabe 566, E-4).
    user_category_requested = Signal(object)
    #: "Zuordnen" and "Entfernen…" with a selection (Aufgabe 491, M1;
    #: Aufgabe 565; the wording since 569, E-4): what one field names, for
    #: every ticked patch of the list - a category as (row, Oberkategorie,
    #: Begriff, Feinbegriff, whether to set it), a tag as (row, tag, whether
    #: to set it), an author as (row, the name as typed, whether to set it)
    #: since Aufgabe 569 (decision F-1 of 2026-10-28; up to 568 no author
    #: for the ticks, M-1); the row is the one on show, None for none. The
    #: window asks before it writes.
    checked_category_requested = Signal(object, str, str, str, bool)
    checked_tag_requested = Signal(object, str, bool)
    checked_author_requested = Signal(object, str, bool)
    #: More than one field filled in (Aufgabe 565, F-8): (row, TARGET_*,
    #: the parts, whether to set them) - each part (kind, value as typed,
    #: Begriff, Feinbegriff), '' for none -, written in one step.
    assign_requested = Signal(object, str, object, bool)
    # "Auswahl aufheben" is no button of this panel since Aufgabe 570 (B5):
    # below the fields it read as if it emptied them. The tick box in the
    # head of the list takes it (`MainWindow._on_toggle_all_visible`, B6).
    # Up to 569 `checked_clear_requested` (M-5).

    def __init__(self, parent=None, vocabulary: Vocabulary = VOCABULARY,
                 tags: Iterable[str] = (),
                 checked_count: Callable[[], tuple[int, int, bool] | None] | None = None,
                 carried: Callable[[str, PatchRow | None], frozenset] | None = None):
        super().__init__(parent)
        self.setObjectName("detailPanel")
        # No Oberkategorie remembered any more (decision of 2026-10-29 on
        # B11, Aufgabe 570): the first drop-down starts on its placeholder,
        # always. From Aufgabe 561 to 569 the window handed in the one last
        # given to one patch (`remembered`), and a start read "Bass".
        #: (ticked patches, of them outside the current filter, counted in
        #: files?) - whom the one button applies to and the sentence above
        #: it (Aufgabe 491, M-3; Aufgabe 565). The window hands it in, which
        #: holds the ticks. Without it, or where it answers None - no index
        #: at hand -, nothing counts as ticked.
        self._checked_count = checked_count
        #: What the ticked patches (TARGET_CHECKED) carry by hand, as (kind,
        #: value, Begriff, Feinbegriff) - a button that removes is greyed out while
        #: the fields name none of it (Aufgabe 566, B-2). The window hands it
        #: in. Without it, a button that removes is free once anything is
        #: filled in, as up to Aufgabe 565.
        self._carried = carried
        #: Brings "Gilt für", the buttons, the author field and the place of
        #: the name in line with the selection - rebuilt with the panel
        #: (`refresh_checked`); None while no fields stand.
        self._sync_editor: Callable[[], None] | None = None
        #: The patch on show.
        self._row: PatchRow | None = None
        #: The block "Kategorie, Tag und Autor bearbeiten" with all it holds -
        #: first in the panel, in every state (E-1, Aufgabe 569).
        self._assign_block: QWidget | None = None
        #: The name of the patch on show (`_add_head`); None without one.
        self._head_name: ElidedLabel | None = None
        #: True while an Enter in a field is being handled (`_enter`).
        self._entered = False
        #: What the two drop-downs of "Selbst zuordnen" offer: the
        #: Oberkategorien of the vocabulary in its order - eleven, and
        #: MyPatches after them where the window hands in the vocabulary
        #: of its index (Aufgabe 489) - and the entries below each
        #: (`term_choices`). The whole vocabulary,
        #: whatever the index at hand carries (Auftrag Abschnitt 204.4
        #: E6). Until Aufgabe 445 the window handed in the Oberkategorien
        #: its rows carried, and a user with sixteen patches was offered
        #: six of the eleven (Bericht 438, B1).
        self._vocabulary = vocabulary
        #: What the tag drop-down offers (`set_tags`).
        self._tags = tuple(tags)
        #: What the author field offers and suggests while one types
        #: (`set_authors`) - one model for every author field the panel
        #: builds, so that thousands of names are not copied at each patch.
        self._authors: tuple[str, ...] = ()
        self._author_model = QStringListModel(self)
        self._editable = True
        #: A run of the window is reading the folders (`set_busy`): the
        #: ways of assigning by hand are greyed out, and a sentence says why.
        self._busy = False
        #: What `set_busy` greys out in the patch on show beyond the fields
        #: and the buttons of "Selbst zuordnen", which `sync` greys out: each
        #: `×`; rebuilt with the panel.
        self._lockable: list[QWidget] = []
        #: Set by the window while a tag or an author handed on is with it:
        #: it could not be written (`not_written`), and the field keeps what
        #: was typed.
        self._not_written = False
        #: The tag or author field that kept its text just now, until the
        #: key press is over (`_emit_tag`, `_emit_author`).
        self._kept_by: QComboBox | None = None
        #: Which tab was last looked at. Remembered across patches so
        #: clicking through a list does not throw you back to the first.
        self._tab_index = 0
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(12, 12, 12, 12)
        self._layout.setSpacing(PANEL_SPACING)
        self.setMinimumWidth(280)
        self.show_row(None)

    def set_tags(self, tags: Iterable[str]) -> None:
        """The tags the tag drop-down offers, in this order: the window
        hands in those of its tag pills - the controlled vocabulary and
        what the rows carry beyond it, a tag of the user's own. Read when
        a patch is next shown."""
        self._tags = tuple(tags)

    def set_vocabulary(self, vocabulary: Vocabulary) -> None:
        """What the two drop-downs of "Selbst zuordnen" offer, anew - the
        vocabulary of the index once its list of own categories changed
        (Etappe I, Aufgabe 489). Read when a patch is next shown."""
        self._vocabulary = vocabulary

    def set_authors(self, authors: Iterable[str]) -> None:
        """The names the author field suggests: every author the list
        knows, from the paths, the twins and the user (Etappe H4, Aufgabe
        464). Read when a patch is next shown."""
        self._authors = tuple(authors)
        self._author_model.setStringList(list(self._authors))

    def set_busy(self, busy: bool) -> None:
        """While a run of the window reads the folders, nothing can be
        assigned or taken back by hand here (decision of 2026-10-14 on
        Bericht 456, Frage 1 (a); Aufgabe 457): every `×`, the fields,
        "Zuordnen" and "Entfernen…" are greyed out, and in the place of
        "Gilt für" a sentence says why (decision F-3 of 2026-10-28, Aufgabe
        569; up to 568 a longer one below the heading, which made the block
        taller) - as the list "Zuordnungen ohne Patch" does (`ORPHANS_BUSY`,
        Aufgabe 451). The run holds the
        index until it is done, and every way of these would wait for it
        five seconds with the window standing still and then fail
        (Bericht 456, A.3).

        Greyed out, not rebuilt: what is typed or chosen stays, and once
        the run is over it can be set. The carriers are greyed out rather
        than the fields one by one, so what they enable of their own - the
        button once something is filled in - comes back as it was."""
        self._busy = busy
        self._follow_busy()

    def not_written(self) -> None:
        """The window could not write what was handed on - a run holds the
        index (Aufgabe 457, A.4). The tag field keeps what was typed
        (`_emit_tag`)."""
        self._not_written = True

    def _follow_busy(self) -> None:
        for widget in self._lockable:
            widget.setEnabled(not self._busy)
        # The fields and the buttons that write follow the run in `sync`,
        # where they also follow the selection, and "Gilt für" says why
        # they are grey (F-3).
        if self._sync_editor is not None:
            self._sync_editor()

    def show_row(self, row: PatchRow | None) -> None:
        """The panel for `row`, or for no patch: **one fixed shape** (E-1 of
        2026-10-28, Aufgabe 569) - the block, the name, the button "Ähnliche
        suchen", the table of categories, tags and author, the tabs.
        **Without a patch the block alone** (decision B7 of 2026-10-28,
        Aufgabe 570): no name, no sentence, no tabs - with a selection too;
        below the block the panel stays empty. In Aufgabe 569 the same parts
        stood then, saying why they were empty ("Kein Patch angeklickt", "3
        Patches ausgewählt", the tabs grey); up to 568 only "Detailansicht
        für Patches", or with ticks the block alone."""
        self._clear()
        self._lockable = []
        self._sync_editor = None
        self._assign_block = None
        self._head_name = None
        self._row = row

        if self._editable:
            self._add_editor(row)
        if row is not None:
            self._add_head(row)
            # No legend below the table since Aufgabe 570 (B9): the three
            # buttons below "Zuverlässigkeit" in the filter panel say what the
            # dots mean ("●●● hoch"), and the tooltip of a box says it in
            # words. Up to 569 "●●● hoch · ●●○ mittel · ●○○ niedrig — × nur
            # bei selbst Zugeordnetem" stood here (F-4 of Aufgabe 569).
            self._add_assignments(row)
            # Parsed once and shared: the tabs all want the same file, and
            # it is read on every selection.
            result = parse_patch_file(Path(row.path))
            patch = extract_modules(result) if result.ok else None
            self._add_tabs(row, result, patch)
        self._layout.addStretch(1)
        self._follow_busy()
        # show_row has just replaced every widget in the panel, and until
        # the layout is activated it still answers questions about the
        # content it had before. The scroll area asks exactly such a
        # question - how tall must this widget be - and got the old answer,
        # so a busy patch was sized as if it were the previous, shorter
        # one: labels squeezed below the height they asked for, text gone
        # with no scrollbar (measured: 67px given for 136px of text).
        # Nothing else needs doing; the panel then reports its real height
        # and the scroll area follows.
        self._layout.activate()

    # --- sections -----------------------------------------------------

    def _add_head(self, row: PatchRow) -> None:
        """The name of the patch (decision E-6 of 2026-10-28, Aufgabe 569):
        large and bold, on one line, shortened in its middle where it is too
        long - the whole name in its tooltip; up to Aufgabe 568 two points
        larger, in the muted colour, wrapping. Its place is the same for
        every patch: the block above is as tall in every state (E-1).

        **Below it on the left the button "Ähnliche suchen"** (decision B8 of
        2026-10-28, Aufgabe 570), a button like "Zuordnen", with "Ähnlich
        aufgebaute Patches suchen" as its tooltip - what the context menu of
        the list does. In Aufgabe 569 a line "Ordner · Format" stood there
        (both are in the tab "Datei") with a flat grey link "→ Ähnliche
        suchen" on its right (E-6); up to 568 a button "Ähnlich aufgebaute
        Patches suchen".

        Not disabled for a file that cannot be read, as up to 568:
        MainWindow's notice names the real reason."""
        name = ElidedLabel(row.name, tooltip=True)
        name.setObjectName("detailTitle")
        # Size and weight here, relative to whatever the platform font
        # happens to be; the colour in theme.py.
        font = QFont()
        font.setPointSizeF(font.pointSizeF() + 3)
        font.setBold(True)
        name.setFont(font)
        self._layout.addWidget(name)
        self._head_name = name
        similar = QPushButton(texts.SIMILAR_BUTTON)
        similar.setObjectName("similarButton")
        similar.setToolTip(texts.SIMILAR_ACTION)
        similar.clicked.connect(lambda: self.similar_requested.emit(row))
        # In a carrier of its own, on the left: a bare nested layout would
        # not be emptied by `_empty`.
        carrier = QWidget()
        bar = QHBoxLayout(carrier)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.addWidget(similar)
        bar.addStretch(1)
        self._layout.addWidget(carrier)

    def _add_assignments(self, row: PatchRow) -> None:
        """Kategorie, Tags and Autor of the patch as a small table (decision
        E-6 of 2026-10-28, Aufgabe 569): the names on the left, the boxes on
        the right, coloured as the list's chips. Up to Aufgabe 568 a heading
        and a box of two lines for each.

        **One category to a line**: its box, with the level as dots, and
        beside it its Herkunft (Auftrag 14.3; the Auftraggeber's answer of
        2026-10-28) - also for the automatic ones a category made by hand
        replaced, which are dashed and say so (`panel_boxes`; Etappe H2). The
        boxes of what was made by hand carry `×`, as before, and since
        Aufgabe 597 those of the automatic ones that count too; below all of
        them the removed ones, dashed and struck through, with "↶"
        (`rejected_boxes`). "ohne Kategorie" is a dashed box with the way to
        assign one below it.

        The tags side by side, as in the list, each with its level and
        Herkunft in its tooltip - Auftrag 14.3 speaks of the categories. The
        author always, as the tab "Datei" names it; set by hand, a box with
        `×` and "selbst zugeordnet" beside it (Etappe H4)."""
        table = QWidget()
        table.setObjectName("assignmentTable")
        grid = QGridLayout(table)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(1, 1)
        cells = ((texts.EDIT_LABEL_CATEGORY, self._category_cell(row)),
                 (texts.DETAIL_HEADING_TAGS, self._tag_cell(row)),
                 (texts.DETAIL_HEADING_AUTHOR, self._author_cell(row)))
        for line, (wording, cell) in enumerate(cells):
            label = QLabel(wording)
            label.setObjectName("tableLabel")
            label.setFixedHeight(_chip_height(label))
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(label, line, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            grid.addWidget(cell, line, 1)
        self._layout.addWidget(table)

    def _category_cell(self, row: PatchRow) -> QWidget:
        cell = QWidget()
        column = QVBoxLayout(cell)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(4)
        if row.is_undetermined:
            column.addWidget(Chip("undeterminedChip", texts.UNDETERMINED_LABEL),
                             0, Qt.AlignmentFlag.AlignLeft)
            hint = QLabel(texts.DETAIL_UNDETERMINED_HINT)
            hint.setObjectName("undeterminedHint")
            hint.setWordWrap(True)
            _smaller(hint)
            column.addWidget(hint)
            self._add_rejected(row, column)
            return cell
        # The Oberkategorie through the label table, like the list chip and
        # the drop-down; below it Begriff and Feinbegriff as the column
        # browser names them. One box for each wording, not for each
        # assignment (`category_boxes`), and below the ones made by hand of
        # an Oberkategorie the automatic ones they take precedence over
        # (`panel_boxes`), with no `×`: they return when the last one by
        # hand of the Oberkategorie goes. An automatic one that counts has
        # its `×` since Aufgabe 597: it removes it (`_reject_button`).
        for category_line, _provenance_line, assignment, hidden in panel_boxes(row):
            own = assignment.oberkategorie == MYPATCHES
            source, tip = _source_text(assignment), _chip_tooltip(assignment)
            if hidden:
                source = f"{source} · {texts.DETAIL_HIDDEN_BY_HAND}"
                tip = f"{tip}\n{texts.DETAIL_HIDDEN_BY_HAND}"
            if not self._editable or hidden:
                remover = None
            elif assignment.manual:
                remover = self._removal_button(row, removal_entry(assignment),
                                               self.category_removed)
            else:
                remover = self._reject_button(row, assignment)
            kind = "hiddenAssignment" if hidden else "ownChip" if own else "categoryChip"
            dots = "" if own else CONFIDENCE_DOTS.get(assignment.confidence, "")
            chip = Chip(kind, category_line, dots=dots, tooltip=tip, remover=remover)
            column.addWidget(ChipLine(chip, source))
        self._add_rejected(row, column)
        return cell

    def _add_rejected(self, row: PatchRow, column: QVBoxLayout) -> None:
        """The automatic categories removed by hand, below all that counts -
        below "ohne Kategorie" where none is left (Aufgabe 597, S3 of
        Bericht 595, B1): in the manner of the hidden ones (`hiddenAssignment`),
        dashed and muted, and struck through; beside each "entfernt ·" and
        its Herkunft, and in it "↶", which lets it count again."""
        for category_line, _provenance_line, assignment in rejected_boxes(row):
            source = f"{texts.DETAIL_REJECTED} · {_source_text(assignment)}"
            tip = f"{_chip_tooltip(assignment)}\n{texts.DETAIL_REJECTED}"
            back = self._unreject_button(row, assignment) if self._editable else None
            chip = Chip("hiddenAssignment", category_line,
                        dots=CONFIDENCE_DOTS.get(assignment.confidence, ""), tooltip=tip,
                        remover=back, struck=True)
            column.addWidget(ChipLine(chip, source))

    def _tag_cell(self, row: PatchRow) -> QWidget:
        if not row.tags:
            none = QLabel(texts.DETAIL_NO_TAGS)
            none.setObjectName("mutedText")
            none.setMinimumHeight(_chip_height(none))
            return none
        cell = QWidget()
        flow = FlowLayout(cell, spacing=4)
        for tag in row.tags:
            remover = (
                self._removal_button(row, (tag.tag,), self.tag_removed)
                if tag.manual and self._editable else None
            )
            flow.addWidget(Chip("tagChip", f"#{tag.tag}",
                                tooltip=_provenance(tag.confidence, tag.herkunft, tag.manual),
                                remover=remover))
        return cell

    def _author_cell(self, row: PatchRow) -> QWidget:
        if row.author_by_hand:
            remover = (
                self._removal_button(row, (row.author,), self.author_removed)
                if self._editable else None
            )
            return ChipLine(Chip("authorByHand", row.author, tooltip=texts.DETAIL_MANUAL_MARKER,
                                 remover=remover), texts.DETAIL_MANUAL_MARKER)
        author = ElidedLabel(_author_text(row), tooltip=True)
        author.setObjectName("authorText")
        author.setMinimumHeight(_chip_height(author))
        return author

    def _add_editor(self, row: PatchRow | None) -> None:
        """**The block "Kategorie, Tag und Autor bearbeiten" in one fixed
        shape** (decisions E-1 to E-4 of 2026-10-28, Aufgabe 569; Bericht 568,
        Entwurf S; "Selbst zuordnen" up to 569, B1 of 570): a block on a quiet
        ground of its own, with a frame, first in the panel in every state -
        a patch clicked or none, patches selected or none -, always as tall
        and with the same parts; only what they say and whether they are grey
        changes, never their place or how many there are (E-1). Up to
        Aufgabe 568 it stood below the patch's sections while nothing was
        ticked and first while anything was (B-6 of Aufgabe 566), two of its
        buttons were hidden without ticks and the folder's section stood only
        with a row; the block, the name and the tabs moved at every change
        (Bericht 568, A3).

        From the top: the heading, which wraps where the column is too
        narrow for it - the same in every state, for its words never change
        (B1 of Aufgabe 570); **"Gilt für" on one line and an addition below
        it** (`TargetLine`; B3 of 570, E-2 of 569) - at the start, while
        nothing is shown or selected, both lines empty and the block simply
        grey (B2; up to 569 a sentence, `EDIT_START`); **the fields, each with
        its label on the left** (E-3): pick a category - its Oberkategorie,
        then the entry below it -, pick or type a tag, pick or type an author;
        **the buttons** "Zuordnen" and "Entfernen…" (E-4) - always there, grey
        where they do not fit. Up to 569 "Auswahl aufheben" stood below them;
        since 570 (B5) the tick box in the head of the list does it.

        **The target follows from the selection** (`_ticked`; C1 of Aufgabe
        565), and "Gilt für" says it: with nothing selected "Gilt für: diesen
        Patch" - "Zuordnen" sets what is filled in on the patch on show and
        its duplicates, without a question, as "Hinzufügen" did up to
        Aufgabe 564; with a selection "Gilt für: 3 ausgewählte Patches" -
        with the question of the selected patches (Aufgabe 491, M1).
        "Entfernen…" is free only then, and only where a selected patch
        carries by hand what the fields name (decision B-2 of 2026-10-28,
        Aufgabe 566; `carried`). The selection changes without the panel
        being built anew; `refresh_checked` follows it. Up to Aufgabe 568 the
        button named its target - "Dem Patch zuordnen", "Den 3 ausgewählten
        zuordnen…".

        **The button takes all that is filled in** (F-8 of Aufgabe 565): a
        category, a tag and an author, in one step and undone with one
        Strg+Z. One field alone goes the way it went before
        (`category_added`, `tag_added`, `author_set`, `checked_*`), more
        than one by `assign_requested`. **An author for the selected patches
        too** (decision F-1 of 2026-10-28): at each ticked file, not at its
        copies, after the question - as the way of a whole folder set it up
        to Aufgabe 568. Up to 568 the field was grey while anything was
        selected (M-1), and on the pictures of the HALT of 569 it said "nur
        für einen Patch" (E-3).

        **Two drop-downs one after the other** for the category (Auftrag
        Abschnitt 198.3 N13; Etappe H2, Aufgabe 445). The first holds the
        Oberkategorien, the second the entries below the one chosen
        (`term_choices`). The second is greyed out until an Oberkategorie is
        chosen and starts on "Begriff wählen…"; "ohne Begriff" is a choice
        too, made and not fallen into. Another Oberkategorie puts the second
        back on its placeholder. **All fields start on their placeholders**,
        "Kategorie wählen…" too, at every patch shown and at every change of
        the selection (decision of 2026-10-29 on B11, Aufgabe 570; `refresh`):
        from Aufgabe 561 to 569 the first started on the Oberkategorie last
        given to one patch, remembered across restarts, and at the
        Auftraggeber's every start read "Bass". **Below "Eigene
        Kategorien" the second ends with "+ Neue eigene Kategorie…"**
        (Etappe I, Aufgabe 490): chosen, it hands the row to the window
        (`user_category_requested`), which asks for a name, makes the own
        category and assigns it to this patch in one step - with a selection
        to the selected patches, after the question of the button (decision
        E-4 of 2026-10-28, Aufgabe 566).

        **The tag field is a drop-down one can type into** (decision of
        2026-10-11 on Bericht 438, Frage 5 (1) (b)): every tag the tag pills
        show, in their order, and a word of one's own is still taken. It
        does not complete what is typed: "mel" and Enter would otherwise
        set "mellow". **The author field is built the same way** since
        Aufgabe 565 (B1; Bericht 563, BF-2) - every author the list knows -,
        and it still suggests while one types: every name that holds what is
        typed, whatever its case (Aufgabe 464). While the suggestions are
        open, Enter takes the one chosen with ↓, or only closes the list
        where none is (`_EnterInSuggestions`; Aufgabe 465). **Enter in
        either field presses the button** (`_enter`), once.

        **The whole folder is no longer a way of this block** (decision E-5
        of 2026-10-28): "Alle 19 im Ordner … auswählen" in the context menu
        of the list selects its patches, and this block then applies to them
        as to any selection. Up to Aufgabe 568 a folded section "▸ Ganzer
        Ordner …" below the button (`FolderToggle`; F-9 of Aufgabe 565).

        A run of the window greys the fields and the two buttons out, and in
        the place of "Gilt für" a short sentence says why (`set_busy`; F-3 of
        Aufgabe 569) - over both lines, for it needs two in this column."""
        block = QFrame()
        block.setObjectName("assignBlock")
        inner = QVBoxLayout(block)
        # Two pixels less above and below than in the first build of
        # Aufgabe 569, and no extra gap after the block nor above the table:
        # with the block always first and the legend below the table an
        # ordinary patch needed 666 px in the window of 1400 x 760, 12 more
        # than the column has, and had to scroll again (measured by
        # `test_the_panel_no_longer_has_to_scroll_for_an_ordinary_patch`).
        inner.setContentsMargins(10, 6, 10, 8)
        inner.setSpacing(PANEL_SPACING)
        heading = QLabel(texts.EDIT_HEADING)
        heading.setObjectName("assignHeading")
        heading_font = QFont()
        heading_font.setPointSizeF(heading_font.pointSizeF() + 1)
        heading_font.setBold(True)
        heading.setFont(heading_font)
        # "Kategorie, Tag und Autor bearbeiten" may not fit the narrowest
        # column (B1, Aufgabe 570): it wraps then, in every state alike.
        heading.setWordWrap(True)
        inner.addWidget(heading)
        target = TargetLine()
        inner.addWidget(target)

        chooser = Chooser("categoryChooser")
        chooser.addItem(texts.EDIT_CATEGORY_PLACEHOLDER, userData=None)
        for name in self._vocabulary.oberkategorien:
            chooser.addItem(texts.oberkategorie_label(name), userData=name)
        terms = Chooser("termChooser")
        #: The entries behind the rows of `terms` after its placeholder.
        choices: list[Term] = []

        def chosen() -> Term | None:
            index = terms.currentIndex() - 1
            return choices[index] if 0 <= index < len(choices) else None

        def fill_terms() -> None:
            oberkategorie = chooser.currentData()
            terms.blockSignals(True)
            terms.clear()
            # Below "Eigene Kategorien" the field asks for one of them
            # (Aufgabe 491, S-1); a Begriff is a word of the eleven.
            terms.addItem(texts.EDIT_USER_CATEGORY_PLACEHOLDER if oberkategorie == MYPATCHES
                          else texts.EDIT_TERM_PLACEHOLDER)
            choices.clear()
            if oberkategorie is not None:
                for wording, entry in term_choices(oberkategorie, self._vocabulary):
                    terms.addItem(wording)
                    choices.append(entry)
            terms.guarded = None
            if oberkategorie == MYPATCHES:
                terms.addItem(texts.EDIT_NEW_USER_CATEGORY)
                terms.guarded = terms.count() - 1
            terms.setEnabled(oberkategorie is not None)
            terms.blockSignals(False)

        def new_own(index: int) -> None:
            """"+ Neue eigene Kategorie…", the last row below "Eigene
            Kategorien" (P-c; decision (3) of 2026-10-17 on Bericht 488):
            not an entry to be added but a way to make one - the field goes
            back to its placeholder, and the window asks for the name. Behind
            the entries, so `chosen` never names it. Not on a turn of the
            wheel or an arrow key (S-2, Aufgabe 491): `Chooser` takes such a
            move back."""
            if (chooser.currentData() != MYPATCHES or index != len(choices) + 1
                    or terms.stepping):
                return
            terms.blockSignals(True)
            terms.setCurrentIndex(0)
            terms.blockSignals(False)
            sync()
            self.user_category_requested.emit(None if self._ticked() else row)

        tags = Chooser("tagChooser")
        tags.setEditable(True)
        tags.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        tags.setCompleter(None)
        tags.addItems(self._tags)
        tags.setCurrentIndex(-1)
        tags.lineEdit().setPlaceholderText(texts.EDIT_TAG_PLACEHOLDER)

        author = Chooser("authorField")
        author.setEditable(True)
        author.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        # The panel's model, not one made here: it is shared by every author
        # field the panel builds, and a model made here without a parent is
        # freed by Python at once - the completer suggested nothing
        # (measured, Aufgabe 464).
        author.setModel(self._author_model)
        author.setCurrentIndex(-1)
        author.lineEdit().setPlaceholderText(texts.EDIT_AUTHOR_PLACEHOLDER)
        suggestions = QCompleter(self._author_model, author)
        suggestions.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        suggestions.setFilterMode(Qt.MatchFlag.MatchContains)
        suggestions.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        suggestions.setMaxVisibleItems(CHOOSER_ROWS)
        author.setCompleter(suggestions)

        fields = QWidget()
        grid = QGridLayout(fields)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(1, 1)
        # The labels on the left (E-3): four lines less than above the
        # fields (Bericht 568, B2). The second field of the category has none.
        for line, (wording, field) in enumerate(((texts.EDIT_LABEL_CATEGORY, chooser),
                                                 ("", terms), (texts.EDIT_LABEL_TAG, tags),
                                                 (texts.EDIT_LABEL_AUTHOR, author))):
            if wording:
                grid.addWidget(_field_label(wording), line, 0, Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(field, line, 1)
        inner.addWidget(fields)

        assign = QPushButton(texts.EDIT_ASSIGN)
        assign.setObjectName("assignButton")
        remove = QPushButton(texts.EDIT_REMOVE_CHECKED)
        remove.setObjectName("checkedRemove")
        writers = QWidget()
        bar = QHBoxLayout(writers)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(8)
        bar.addWidget(assign)
        bar.addWidget(remove)
        bar.addStretch(1)
        inner.addWidget(writers)

        #: What the selected patches carry by hand, read anew when the
        #: selection changes (`recount`).
        carried: list[frozenset] = [frozenset()]

        def recount() -> None:
            carried[0] = (self._carried(TARGET_CHECKED, row)
                          if self._carried is not None and self._ticked() else frozenset())

        def filled() -> list[tuple[str, str, str, str]]:
            """What the fields name, as `carried` holds it - the tag and the
            author in the form they are stored in."""
            keys = []
            entry, oberkategorie = chosen(), chooser.currentData()
            if oberkategorie and entry is not None:
                keys.append((KIND_CATEGORY, oberkategorie, entry.begriff or "",
                             entry.feinbegriff or ""))
            tag = tag_value(tags.currentText())
            if tag:
                keys.append((KIND_TAG, tag, "", ""))
            name = author_value(author.currentText())
            if name:
                keys.append((KIND_AUTHOR, name, "", ""))
            return keys

        def removable(keys) -> bool:
            if self._carried is None:
                return bool(keys)
            return any(key in carried[0] for key in keys)

        def handed(target_of: str, *, added: bool = True) -> None:
            self._assign(row, target_of, chooser.currentData(), chosen(), tags, author,
                         added=added)

        assign.clicked.connect(
            lambda: handed(TARGET_CHECKED if self._ticked() else TARGET_ROW))
        remove.clicked.connect(lambda: handed(TARGET_CHECKED, added=False))
        tags.lineEdit().returnPressed.connect(lambda: self._enter(assign))
        author.lineEdit().returnPressed.connect(lambda: self._enter(assign))
        # `popup()` makes the list and the completer's filter on it first;
        # this one, installed after, is asked before it.
        suggestions.popup().installEventFilter(
            _EnterInSuggestions(author.lineEdit(), lambda: self._enter(assign)))

        def sync() -> None:
            known = self._known_ticks()
            count, outside, files = known if known is not None else (0, 0, False)
            ticked = bool(count)
            # Nothing shown and nothing selected: everything grey, and no
            # sentence (B2, Aufgabe 570; up to 569 "Gilt für" said why).
            start = row is None and not ticked
            # While a run reads the folders, in the place of "Gilt für" why
            # all is grey (decision F-3 of 2026-10-28): the block keeps its
            # height. Up to Aufgabe 568 a longer sentence below the heading.
            if self._busy:
                target.show_note(texts.EDIT_BUSY)
            elif start:
                target.show_target("", "")
            else:
                target.show_target(*target_line(count, outside, files))
            free = not start and not self._busy
            fields.setEnabled(free)
            # A "#" alone names no tag (Aufgabe 566, B-1: `tag_value`).
            keys = filled()
            assign.setEnabled(free and bool(keys))
            # Only where a selected patch carries by hand what the fields
            # name (B-2).
            remove.setEnabled(free and ticked and removable(keys))

        # The first field starts on its placeholder (B11, Aufgabe 570), the
        # row the drop-down is filled with first; `fill_terms` below fills
        # the second for it.
        chooser.currentIndexChanged.connect(lambda _index: (fill_terms(), sync()))
        terms.currentIndexChanged.connect(lambda _index: sync())
        terms.currentIndexChanged.connect(new_own)
        tags.editTextChanged.connect(lambda _text: sync())
        author.editTextChanged.connect(lambda _text: sync())
        fill_terms()

        #: How many were selected when the category was last put back.
        known = self._known_ticks()
        selected = [known[0] if known is not None else 0]

        def follow() -> None:
            # **A change of the selection puts the category back on its
            # placeholder** (decisions of 2026-10-29 on B11 and F-4, Aufgabe
            # 570) - the first field, and the second with it. A typed tag and
            # author stay and go to the selected patches (566 B-6, 569 F-1).
            # Showing another patch builds the panel anew, every field on its
            # placeholder. A change of the filter, a run or "Duplikate
            # ausblenden" that leaves the number as it was changes nothing.
            known = self._known_ticks()
            count = known[0] if known is not None else 0
            if count != selected[0]:
                selected[0] = count
                chooser.setCurrentIndex(0)
            recount()
            sync()

        self._sync_editor = follow
        follow()
        self._layout.addWidget(block)
        self._assign_block = block

    def _known_ticks(self) -> tuple[int, int, bool] | None:
        """(ticked, of them outside the filter, counted in files?) as the
        window says, or None without an index."""
        return self._checked_count() if self._checked_count is not None else None

    def _ticked(self) -> bool:
        known = self._known_ticks()
        return bool(known and known[0])

    def refresh_checked(self) -> None:
        """Follow the selection: "Gilt für", the buttons, and the fields -
        back on their placeholders where the number selected changed (B11,
        Aufgabe 570). The window calls it whenever the selection changes.
        **Nothing is built anew and nothing moves** (E-1): up to Aufgabe 568
        the block went first with the first tick and back with the last (B-6
        of Aufgabe 566, `_place_block`), and without a patch on show the
        panel was built anew then."""
        if self._sync_editor is not None:
            self._sync_editor()

    def _enter(self, button: QPushButton) -> None:
        """Enter in the tag or the author field: what the button does, once.

        **One Enter, one try.** An editable drop-down says `returnPressed`
        twice for one Enter - its line, then itself (measured, Aufgabe 457,
        D.2); with ticks the second would ask the question a second time.
        Forgotten once the key press is over. A grey button - nothing
        filled in, or a run reading the folders - does nothing."""
        if self._entered or not button.isEnabled():
            return
        self._entered = True
        try:
            button.click()
        finally:
            QTimer.singleShot(0, self._forget_entered)

    def _forget_entered(self) -> None:
        self._entered = False

    def _emit_category(self, row: PatchRow, oberkategorie: str | None,
                       entry: Term | None) -> None:
        if oberkategorie and entry is not None:
            self.category_added.emit(row, oberkategorie, entry.begriff or "",
                                     entry.feinbegriff or "")

    def _assign(self, row: PatchRow | None, target: str, oberkategorie: str | None,
                entry: Term | None, tags: QComboBox, author: QComboBox, *,
                added: bool = True) -> None:
        """Hand on what the fields name, for `target` - the patch on show
        or the ticked patches (Aufgabe 565, B2 and B3; up to 568 also the
        whole folder).

        **All that is filled in, in one step** (F-8): the category, as far
        as both drop-downs name one, the tag, and the author - also for the
        ticked patches since Aufgabe 569 (decision F-1 of 2026-10-28; up to
        568 not while anything was ticked, M-1). **One of them alone goes
        the way it went before**, by the signal of its own
        (`_emit_category`, `_emit_tag`, `_emit_author`,
        `checked_*_requested`); more than one by `assign_requested`, (row,
        target, the parts, whether to set them), each part (kind, value as
        typed, Begriff, Feinbegriff), '' for none. Up to Aufgabe 564 more
        than one was refused with "Bitte nur ein Feld ausfüllen" for a
        folder and the ticked patches.
        The fields are left as they are: where the window writes, it builds
        the panel anew; where it asks first, whoever says no finds the
        choice still there."""
        parts: list[tuple[str, str, str, str]] = []
        if oberkategorie and entry is not None:
            parts.append((KIND_CATEGORY, oberkategorie, entry.begriff or "",
                          entry.feinbegriff or ""))
        tag = tags.currentText().strip()
        if tag_value(tag):
            parts.append((KIND_TAG, tag, "", ""))
        name = author.currentText()
        if name.strip():
            parts.append((KIND_AUTHOR, name, "", ""))
        if not parts:
            return
        if len(parts) > 1:
            self.assign_requested.emit(row, target, tuple(parts), added)
            return
        kind, value, begriff, feinbegriff = parts[0]
        if target == TARGET_ROW:
            if kind == KIND_CATEGORY:
                self._emit_category(row, oberkategorie, entry)
            elif kind == KIND_TAG:
                self._emit_tag(row, tags)
            else:
                self._emit_author(row, author)
        elif kind == KIND_CATEGORY:
            self.checked_category_requested.emit(row, value, begriff, feinbegriff, added)
        elif kind == KIND_TAG:
            self.checked_tag_requested.emit(row, value, added)
        else:
            self.checked_author_requested.emit(row, value, added)

    def _emit_tag(self, row: PatchRow, field: QComboBox) -> None:
        """Hand the tag in the field on, and put the field back on its
        placeholder then (decision N9 of 2026-10-13, Aufgabe 447) - as
        the two drop-downs above stand on theirs once a category is set.

        Back on the placeholder means nothing chosen and nothing typed;
        taking the choice away empties the line as well. Emptying the text
        alone, as until Aufgabe 446, left a tag chosen from the list as
        the field's current entry where the window does not build the
        panel anew - a tag refused because the patch carries it already.
        With the field empty a second Enter finds nothing to set.

        **Not where it could not be written** (Aufgabe 457, A.4): a run
        held the index, and the window said so (`not_written`). Until
        then the field was emptied before the tag was handed on, and what
        was typed was gone (Bericht 456, B2). Refused for what it is - the
        patch carries it already - the field is emptied as before."""
        text = field.currentText().strip()
        if not tag_value(text) or field is self._kept_by:
            return
        self._not_written = False
        self.tag_added.emit(row, text)
        if not self._not_written:
            field.setCurrentIndex(-1)
            return
        # **One Enter, one try.** An editable drop-down says `returnPressed`
        # twice for one Enter - its line, then itself (measured, Aufgabe
        # 457, D.2). The second found the field empty as long as it was
        # emptied first; with the tag kept it would try again, and the
        # window would stand five seconds more. Forgotten once the key
        # press is over.
        self._kept_by = field
        QTimer.singleShot(0, self._forget_kept)

    def _emit_author(self, row: PatchRow, field: QComboBox) -> None:
        """Hand the name in the author field on, and empty the field then -
        as the tag field (`_emit_tag`): **not where it could not be
        written** (a run holds the index; Aufgabe 457 and V10 of Aufgabe
        464), and one Enter is one try. The blanks at either end are the
        window's to take away (`edits.author_value`); a field of blanks
        hands nothing on. Since Aufgabe 565 the field is a drop-down one can
        type into, like the tag field; emptied, it is back on its
        placeholder."""
        text = field.currentText()
        if not text.strip() or field is self._kept_by:
            return
        self._not_written = False
        self.author_set.emit(row, text)
        if not self._not_written:
            field.setCurrentIndex(-1)
            field.clearEditText()
            return
        self._kept_by = field
        QTimer.singleShot(0, self._forget_kept)

    def _forget_kept(self) -> None:
        self._kept_by = None

    def _removal_button(self, row: PatchRow, what: tuple[str, ...], signal) -> QPushButton:
        """The × beside an assignment made by hand. `what` is what the
        signal names after the row: the tag, or the three values of a
        category (`removal_entry`).

        Its tooltip is "Entfernen" since Aufgabe 570 (B9) - the box it
        stands in names what goes. From Aufgabe 447 to 569 it named it,
        "Die selbst zugeordnete Kategorie „Instrumente › Guitar“ entfernen"
        (decision N5 of 2026-10-13)."""
        return self._box_button(texts.EDIT_REMOVE, "removeButton", texts.EDIT_REMOVE_TOOLTIP,
                                lambda: signal.emit(row, *what))

    def _reject_button(self, row: PatchRow, assignment) -> QPushButton:
        """The × at an automatic category that counts (Aufgabe 597, S3 of
        Bericht 595): the same button as beside one made by hand - its name,
        its focus, greyed out during a run -, with a tooltip of its own,
        since what it removes does not come back at the next read."""
        return self._box_button(texts.EDIT_REMOVE, "removeButton", texts.EDIT_REJECT_TOOLTIP,
                                lambda: self.category_rejected.emit(row, assignment))

    def _unreject_button(self, row: PatchRow, assignment) -> QPushButton:
        """"↶" at a removed automatic category (Aufgabe 597; decision B-b of
        2026-10-31 on Bericht 595, F-4): the entry it names counts again."""
        oberkategorie, begriff, feinbegriff = rejection_entry(assignment)
        return self._box_button(
            texts.EDIT_UNREJECT, "unrejectButton", texts.EDIT_UNREJECT_TOOLTIP,
            lambda: self.category_unrejected.emit(row, oberkategorie, begriff or "",
                                                  feinbegriff or ""))

    def _box_button(self, text: str, name: str, tooltip: str, emit) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(name)
        button.setToolTip(tooltip)
        button.setFixedWidth(22)
        button.clicked.connect(emit)
        self._lockable.append(button)
        return button

    def _add_tabs(self, row: PatchRow, result, patch) -> None:
        """AUFBAU, VERHALTEN, DATEI - the uncritical 63%.

        Measured before building this: the panel needed 745px against a
        714px viewport, so every one of 40 sampled patches had to be
        scrolled. These three blocks were 467px of it; showing one at a
        time brings the panel to about 505px. Compacting the geometry
        alone reached 670px and would not have been enough.

        **Nothing that carries a Konfidenz or a Herkunft is in here.**
        Auftrag 14.3 wants those beside every single assignment, and a tab
        is a place things go to be not read. Categories, tags and the
        by-hand editor stay above the bar.
        """
        tabs = QTabWidget()
        tabs.setObjectName("detailTabs")
        tabs.addTab(self._structure_page(result, patch), texts.DETAIL_TAB_STRUCTURE)
        tabs.addTab(self._behaviour_page(result, patch), texts.DETAIL_TAB_BEHAVIOUR)
        tabs.addTab(self._file_page(row), texts.DETAIL_TAB_FILE)
        # Remembered across patches: it resets to the first tab otherwise,
        # and clicking through a list would throw you back every time.
        tabs.setCurrentIndex(min(self._tab_index, tabs.count() - 1))
        tabs.currentChanged.connect(self._remember_tab)
        self._layout.addWidget(tabs)
        self._tabs = tabs

    def _remember_tab(self, index: int) -> None:
        self._tab_index = index

    @staticmethod
    def _page() -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(PAGE_MARGIN, PAGE_MARGIN, PAGE_MARGIN, PAGE_MARGIN)
        layout.setSpacing(PANEL_SPACING)
        return page, layout

    def _structure_page(self, result, patch) -> QWidget:
        """What the patch is made of. Module counts and the module types -
        they answered the same question from two sides and were two
        sections before."""
        page, layout = self._page()
        if patch is None:
            layout.addWidget(_muted(f"{texts.DETAIL_PARSE_ERROR}: {result.error or ''}"))
            layout.addStretch(1)
            return page

        props = compute_properties(patch)
        voices = props.voices if props.voices is not None else texts.DETAIL_UNKNOWN_VALUE
        # Without the morph module of a 2.10 patch (Aufgabe 512, B7): it is
        # left out on the way to the G1 as by Clavia's editor, and showed as
        # "Unbekannt (Typ 6)" up to 511. Counted here and not in
        # `compute_properties`, which the index and the categoriser read too.
        shown = _shown_modules(patch)
        # A table since Aufgabe 475 (E1): the name in one column, the value
        # in the next. Up to 474 one label of three lines, with "Module: 13"
        # and "Kabel: 15" kept together by U+00A0 (E4) - name and value are
        # two labels now, and nothing can break between them.
        #
        # "Audio-Ausgang" is its first row since Aufgabe 569 (decision E-7 of
        # 2026-10-28): up to 568 a line of its own above the tabs, with a
        # speaker in front (`AudioOutLine`). No output module at all is said,
        # "kein Output-Modul" (`_audio_out_text`).
        layout.addWidget(PropertyTable([
            (texts.DETAIL_AUDIO_OUT, _audio_out_text(audio_outputs(result))),
            (texts.DETAIL_MODULES, f"{len(shown)}{_area_split(patch)}"),
            (texts.DETAIL_CABLES, f"{props.cable_count}{_signal_split(patch)}"),
            (texts.DETAIL_VOICES, f"{voices}"),
        ]))
        self._add_module_types(patch, layout)
        layout.addStretch(1)
        return page

    def _behaviour_page(self, result, patch) -> QWidget:
        """How the patch behaves when played. Split off from the structure
        because "Eigenschaften" mixed the two - how many modules a patch
        has and whether it runs without a keyboard are different questions
        that happened to share a heading."""
        page, layout = self._page()
        if patch is None:
            layout.addWidget(_muted(f"{texts.DETAIL_PARSE_ERROR}: {result.error or ''}"))
            layout.addStretch(1)
            return page

        props = compute_properties(patch)

        def yes_no(value: bool | None) -> str:
            if value is None:
                return texts.DETAIL_UNKNOWN_VALUE
            return texts.YES if value else texts.NO

        # A table since Aufgabe 476 (E1), like the structure page's; up to
        # 475 one label of four lines "Bezeichnung: Wert".
        rows = [
            (texts.DETAIL_POLYPHONIC, yes_no(props.polyphonic)),
            (texts.DETAIL_STANDALONE, yes_no(props.runs_standalone)),
            (texts.DETAIL_PURE_EFFECT, yes_no(props.likely_pure_effect)),
            (texts.DETAIL_HAS_AUDIO_IN, yes_no(props.has_audio_in)),
        ]
        # "G1-Mods: ja (N Module)" since Aufgabe 591 (S-2, F-8): only for a
        # patch with modules of the G1-Mods layer - which an unmodified G1
        # cannot play. No row, rather than "nein", for every other patch.
        mods = sum(1 for m in patch.modules if m.mods is not None)
        if mods:
            rows.append((texts.DETAIL_G1MODS, texts.DETAIL_G1MODS_YES_ONE if mods == 1
                         else texts.DETAIL_G1MODS_YES.format(n=mods)))
        layout.addWidget(PropertyTable(rows))
        layout.addStretch(1)
        return page

    def _add_module_types(self, patch, layout) -> None:
        """What the patch is made of, by the name each module goes by.

        **Author's name where there is one, module type otherwise**, and
        the two collapse into one list rather than two (Aufgabe 36). A
        second list would have repeated most of this one and cost the
        panel height it does not have: 76% of the archive's module names
        are the editor's own default, which says nothing the type does
        not - see `_module_label`.

        The trade-off, stated because it is real: a patch whose author
        named everything now reads as a list of their words rather than
        of module types, which is worse for comparing two patches at a
        glance and better for understanding one. The fingerprint strip
        and the module search both still work on types, so nothing that
        compares patches lost its footing.

        Counts where a label occurs more than once. Measured over 400 random patches: median 11
        distinct types, 90% at or below 17, worst case 38 - hence the cap,
        which keeps the panel from growing unbounded on the rare monster
        patch while g1patchhamster-dump still shows everything."""
        counts = Counter(_module_label(m) for m in _shown_modules(patch))
        if not counts:
            return

        ordered = counts.most_common()
        shown: list[str] = []
        budget = _MAX_MODULE_CHARS
        for position, (name, count) in enumerate(ordered):
            entry = f"{name} ×{count}" if count > 1 else name
            if position >= _MIN_MODULE_ENTRIES and len(entry) + 3 > budget:
                break
            shown.append(entry)
            budget -= len(entry) + 3

        text = " · ".join(_mods_unbroken(entry) for entry in shown)
        if len(shown) < len(ordered):
            text += "\n" + texts.DETAIL_MODULE_TYPES_MORE.format(
                n=len(ordered) - len(shown))

        layout.addWidget(_heading(texts.DETAIL_MODULES_LIST))
        layout.addWidget(_muted(text))

    def _file_page(self, row: PatchRow) -> QWidget:
        """Where the file is and how to get at it. Nothing here needs a
        second glance while browsing, which is what makes it a tab."""
        page, layout = self._page()
        # A table since Aufgabe 476 (E1), like the structure page's; up to
        # 475 one label of three lines. A missing value keeps its row:
        # "Autor: —", "Format: unbekannt". Author and read folder may break
        # after an underscore where they do not fit (`_breakable`).
        layout.addWidget(PropertyTable([
            (texts.DETAIL_FORMAT, row.format_family or texts.DETAIL_UNKNOWN_VALUE),
            (texts.DETAIL_AUTHOR, _breakable(_author_text(row))),
            (texts.DETAIL_COLLECTION, _breakable(texts.collection_label(row.collection))),
        ]))

        path_label = _muted(row.path)
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(path_label)

        # Selecting the path by mouse already worked, but only for someone
        # who thinks to try it - and a 90-character archive path is
        # miserable to drag over. Two named buttons instead.
        buttons = QWidget()
        row_layout = QHBoxLayout(buttons)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(6)
        copy = QPushButton(texts.DETAIL_COPY_PATH)
        copy.setObjectName("copyPath")
        copy.clicked.connect(lambda: self.path_copy_requested.emit(row))
        row_layout.addWidget(copy)

        folder = QPushButton(texts.DETAIL_OPEN_FOLDER)
        folder.setObjectName("openFolder")
        folder.clicked.connect(lambda: self.folder_open_requested.emit(row))
        row_layout.addWidget(folder)
        row_layout.addStretch(1)
        layout.addWidget(buttons)
        layout.addStretch(1)
        return page

    # --- helpers ------------------------------------------------------

    def _clear(self) -> None:
        _empty(self._layout)
