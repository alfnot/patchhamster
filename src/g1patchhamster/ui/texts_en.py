"""English interface text.

The reason this exists: the people who would use this are reachable
through the English-speaking Nord Modular forums, so the language stopped
being a side issue (Auftraggeber, 2026-08-11).

Same keys as `texts_de.py`, and a test insists on that - along with
matching format placeholders, because a `{count}` that survives in one
language and not the other fails only when that message is finally shown.

Two things are deliberately NOT translated:

* **Tag names** (`mellow`, `phat`, `gated`, `sweep`). They are the
  vocabulary of synthesizer talk and are already English; a German
  rendering would be worse than the original, and they were never
  translated in the German interface either.
* **Category names** (`Bass`, `Synth`, `Pad`). They are the archive's own
  folder names and already English. Only `EmulationsOfInstruments` gets a
  reading, in both languages, because it is a run-on identifier rather
  than a word - and `Synth` is shown as "Other" in both since Aufgabe
  533, below the heading "Synth" of its group.
"""

from __future__ import annotations

from g1patchhamster import provenance

TEXTS = {
    "WINDOW_TITLE": "PatchHamster G1 — Patch Manager for Nord Modular G1",
    "HEADER_BRAND": "PatchHamster G1",
    # The header shows the name in two parts, the name light and strong,
    # the addition grey and lighter (variant D, the Auftraggeber's decision
    # of 2026-10-23; Aufgabe 525, C1). Joined by one space they are exactly
    # HEADER_BRAND - tests/test_texts.py holds that.
    "HEADER_BRAND_NAME": "PatchHamster",
    "HEADER_BRAND_SUFFIX": "G1",
    "COL_SELECT": "",
    "COL_NAME": "Name",
    "COL_AUTHOR": "Author",
    "COL_CATEGORIES": "Categories",
    "COL_FORMAT": "Format",

    "FILTER_SEARCH_PLACEHOLDER": "Name, author or tag:…",
    # After the Auftraggeber's German (Aufgabe 422, B.5). Looked through in
    # Aufgabe 470, built in Aufgabe 471.
    "FILTER_SEARCH_TOOLTIP": (
        "Searches file name and author.\n"
        "author:… author only · module:… modules only · tag:… tags only\n"
        "Combinable, e.g. “module:Vocoder bass”"
    ),
    # These three without the pointer to g1patchhamster-index (Aufgabe
    # 414; Bericht 413, G.1 Frage 7), and no sentence in its place: "Refresh
    # now" makes up for it only in part (Bericht 414, A.3).
    "SEARCH_NO_MODULE_INDEX": "This index does not hold module names yet.",
    "FILTER_CATEGORIES": "Categories",
    # The last row of every right-hand column of the column browser: the
    # patches of the Oberkategorie that carry no term in it. From Aufgabe
    # 434, shaped like UNDETERMINED_LABEL ("no category"). Looked through
    # in Aufgabe 470, built in Aufgabe 471.
    "BROWSER_NO_TERM": "no term",
    # The empty column of terms while nothing is chosen on the left (E-9,
    # Aufgabe 569).
    "BROWSER_TERMS_HINT": "Choose a category on the left to see its terms.",
    # There while "no category" is chosen on the left (F-2 of
    # 2026-10-28, the Auftraggeber's wording).
    "BROWSER_UNDETERMINED_HINT": "Not sorted yet. Double-click or F2 in the list assigns a category.",
    # Second line of the tooltip on a Feinbegriff's row whose word is a
    # tag as well. The Auftraggeber's wording of 2026-10-11 on Bericht 434
    # ("also a tag: #bright", "also tags: #analog and #phat"); Aufgabe 434
    # had proposed "also as tag ...". The German ones stay.
    # Looked through in Aufgabe 470, built in Aufgabe 471.
    "BROWSER_ALSO_TAG": "also a tag: {tag}",
    "BROWSER_ALSO_TAGS": "also tags: {tags} and {last}",
    # The tooltip of a left row whose key is not its name (Aufgabe 534, P6,
    # the Auftraggeber's wording): "Other" stands for the archive folder
    # Synth, "Instruments" for EmulationsOfInstruments. Up to 533 the
    # tooltip was the key alone (Bericht 533, B-5).
    "BROWSER_ARCHIVE_FOLDER": "Archive folder: {folder}",
    # The last line of the tooltip of every row of the right list that
    # takes a click (Aufgabe 534, P7, the Auftraggeber's wording): what a
    # click and what Ctrl+click does (Aufgabe 532).
    "BROWSER_CLICK_HINT": "Click: this term only · Ctrl+click: add",
    "FILTER_CONFIDENCE": "Confidence",
    "FILTER_SOURCE": "Source",
    # The fold-away row in the box "Source" (Aufgabe 443, E2). It says
    # what the entries below it are - the read folders - and how many of
    # them are chosen, and not "Source" again: that is the title of the
    # box. Decision of 2026-10-12 (E5), with the word this file uses for
    # "Leseordner"; up to Aufgabe 443 "all {total}" and "{shown} of {total}".
    "FILTER_SOURCE_ALL": "Read folders ({total})",
    "FILTER_SOURCE_SOME": "Read folders ({shown} of {total})",
    "FILTER_RESET": "Reset filters",
    # The toggle under the column browser, beside its row "no category":
    # it takes the patches without a category in AS WELL, the row lists
    # them ALONE. From Aufgabe 435, in the words of the row; up to Aufgabe
    # 434 "Show uncategorised". Looked through in Aufgabe 470, built in
    # Aufgabe 471. Since Aufgabe 490 in the words of decision (18) of
    # 2026-10-17; it wraps where the panel is too narrow for one line.
    "FILTER_SHOW_UNDETERMINED": "Show all patches (also those without a category)",

    "CONFIDENCE_LABELS": {
        provenance.CONFIDENCE_HIGH: "high",
        provenance.CONFIDENCE_MEDIUM: "medium",
        provenance.CONFIDENCE_LOW: "low",
    },
    "PROVENANCE_LABELS": {
        provenance.PRESORTED_CATEGORIES_ARCHIVE: "pre-sorted (CategoriesArchive)",
        provenance.PRESORTED_TONY_SMYTH: "pre-sorted (Tony Smyth)",
        provenance.HASH_BOTH_TREES: "hash match, both trees",
        provenance.HASH_ONE_TREE: "hash match, one tree",
        provenance.HASH_TRANSFER: "hash match",
        provenance.HASH_REFERENCE: "reference table",
        provenance.REFERENCE_TAG: "reference table (folder tag)",
        provenance.HEURISTIC_FILENAME: "file-name heuristic",
        provenance.HEURISTIC_MODULES: "module-signature heuristic",
        provenance.FOLDER_NAME: "folder name (pre-sorted)",
        # "assigned by you" (decisions N3 and N14 of 2026-10-13, Aufgabe 447;
        # the English by the Berater, looked through in Aufgabe 470, built in
        # Aufgabe 471); "by hand" until then.
        provenance.MANUAL: "assigned by you",
    },

    # Auftrag 14.2: must not read like a real catch-all category. "no
    # category" says the absence outright, which a category name cannot.
    "UNDETERMINED_LABEL": "no category",
    # The heading of a group of the left list (categorize/begriffe.GROUPS;
    # Aufgabe 533, E1): no Oberkategorie, takes no click. "Synth" in both
    # languages - the word the Auftraggeber chose.
    "GROUP_LABELS": {
        "Synth": "Synth",
    },
    "OBERKATEGORIE_LABELS": {
        "EmulationsOfInstruments": "Instruments",
        # Shown as "Other" in both languages since Aufgabe 533 (E1): the key
        # stays the archive's folder name, the heading of its group is "Synth"
        # (GROUP_LABELS).
        "Synth": "Other",
        # The key of the user's own categories (categorize/begriffe.MYPATCHES;
        # decisions (1) and (9) of 2026-10-17 on Bericht 488, Aufgabe 489).
        "MyPatches": "My categories",
    },
    "COLLECTION_LABELS": {
        "own_patches": "My patches",
    },

    "FILTER_TAGS": "Tags",
    "FILTER_FEATURES": "Properties",
    "FILTER_LEGEND": "Modules",
    "FILTER_FEATURES_MISSING": "The index is empty. Add a folder in the "
        "settings and press “Refresh now”.",
    # While the first read runs (Aufgabe 406, B6), and while read folders
    # are listed and nothing is read yet (Aufgabe 407, G2-6). Wording
    # decided with G2-3.
    "FILTER_FEATURES_READING": "The properties appear once the patches have been read.",
    # Read, but no file readable (Aufgabe 409, G3-7; looked through in
    # Aufgabe 470, built in Aufgabe 471).
    "FILTER_FEATURES_UNREADABLE": "No properties: none of the files read in is readable.",
    # Read, but the read folders hold no file (Aufgabe 413, B33; looked
    # through in Aufgabe 470, built in Aufgabe 471).
    "FILTER_FEATURES_READ_EMPTY": "No properties: read, but no patches found.",

    # "Filter module", not "Filter": the word already names the whole
    # panel, and a pill reading "Filter" inside the filter bar looks like a
    # control rather than a property of the patch.
    "FEATURE_LABELS": {
        "filter": "Filter module",
        "mono": "Monophonic",
        "sequencer": "Sequencer/clock",
        "standalone": "Runs standalone",
        "audio_in": "Audio input",
        "pure_effect": "Pure effect patch",
        # Since Aufgabe 591 (S-3, decision F-4 of 2026-10-30): the patch has
        # a module of the G1-Mods layer. The pill only where a patch has it (F-3).
        # Capital N since Aufgabe 592 (BF-6 of Bericht 591), like the others.
        "g1mods": "Needs G1-Mods",
    },
    "MODULE_CLASS_LABELS": {
        "oscillator": "Oscillator",
        "filter": "Filter",
        "envelope": "Envelope",
        "lfo": "LFO/mod",
        "effect": "Effect",
        "sequencer": "Sequencer/clock",
        "utility": "Utility",
        "unknown": "Unknown",
    },
    # Aufgabe 542 (E4): the end of the Sequencer/clock tooltip - the four
    # clock modules classes.py takes from the LFO and Logic groups.
    "LEGEND_CLOCK_MODULES": "clock modules",

    # "selected" meant "clicked" here and "ticked" on the export button -
    # one word for two things, and the user read a contradiction (Aufgabe
    # 54). "Selection" now belongs to the export alone; this text says what
    # to do instead. Since Aufgabe 494 the ticks of the list are called
    # "selected" themselves (N-1): they are the selection the export
    # copies. The clicked patch is called so in no text - again since
    # Aufgabe 570 (B4), after 569 had brought "clicked" back.
    #
    # Without a patch on show nothing stands below the block since Aufgabe
    # 570 (B7); up to 569 DETAIL_NO_PATCH, DETAIL_NO_PATCH_BODY and
    # DETAIL_CHECKED_* (E-8).
    "HELD_MORE": "+ {count} more selected",
    "HELD_TOOLTIP": "Selected – stays visible although the patch does not match the current filter.",
    # A row kept in "no category" after an assignment (Aufgabe 570, B14).
    # A proposal, after the German.
    "KEPT_TOOLTIP": "No longer matches the filter – disappears at the next filter change.",
    "DETAIL_HEADING_TAGS": "Tags",
    "DETAIL_TAB_STRUCTURE": "Structure",
    "DETAIL_TAB_BEHAVIOUR": "Behaviour",
    "DETAIL_TAB_FILE": "File",
    "DETAIL_MODULES_LIST": "Modules",
    "DETAIL_UNKNOWN_MODULE_TYPE": "Unknown (type {type_id})",
    # A module of the G1-Mods layer (Aufgabe 591, S-1, decision F-8 of
    # 2026-10-30): its name only, by the same rule as Clavia's modules.
    "DETAIL_MODS_MODULE": "{name} (G1-Mods)",
    "DETAIL_MODULE_TYPES_MORE": "… and {n} more",
    "DETAIL_NO_TAGS": "none",
    "DETAIL_FORMAT": "Format",
    "DETAIL_AUTHOR": "Author",
    "DETAIL_AUTHOR_INFERRED": "from a duplicate",
    # Aufgabe 464 (H4): the box with the author you assigned, below the tags.
    # Looked through in Aufgabe 470, built in Aufgabe 471.
    "DETAIL_HEADING_AUTHOR": "Author",
    # In the tab "File": the read folder the file comes from - the word of
    # the panel on the left ("Read folders (3)"), here for one. "Collection"
    # until Aufgabe 447 (decision P3 of 2026-10-13, Aufgabe 448).
    "DETAIL_COLLECTION": "Read folder",
    "DETAIL_MODULES": "Modules",
    "DETAIL_CABLES": "Cables",
    "DETAIL_VOICES": "Voices",
    "DETAIL_AREA_SPLIT": "{poly} in the voice, {common} common",
    "DETAIL_SIGNAL_OTHER": "other",
    "SIGNAL_LABELS": {
        'audio': "audio",
        'control': "control",
        'logic': "logic",
        'master-slave': "master/slave",
    },
    "DETAIL_STANDALONE": "Runs standalone",
    "DETAIL_PURE_EFFECT": "Pure effect patch",
    "DETAIL_POLYPHONIC": "Polyphonic",
    "DETAIL_HAS_AUDIO_IN": "Audio input",
    # Since Aufgabe 591 (S-2, F-8): a row on the tab "Behaviour", only for
    # patches with modules of the G1-Mods layer. The singular is a Setzung.
    "DETAIL_G1MODS": "G1-Mods",
    "DETAIL_G1MODS_YES": "yes ({n} modules)",
    "DETAIL_G1MODS_YES_ONE": "yes (1 module)",
    "DETAIL_AUDIO_OUT": "Audio output",
    "DETAIL_AUDIO_OUT_JOIN": " + ",
    "DETAIL_AUDIO_OUT_NONE": "no output module",
    # Below the dashed box "no category" (E-6, Aufgabe 569). Up to Aufgabe
    # 568 "Patch without a category – you can assign one yourself."
    # A no-break space (U+00A0) between "assigns" and "one", so that "one"
    # never stands alone on a line (Aufgabe 576; G-1 of Bericht 572).
    "DETAIL_UNDETERMINED_HINT": "Double-click or F2 in the list assigns\u00a0one",
    # The same as the provenance above (PROVENANCE_LABELS): the marker must
    # not repeat it (ui/detail.py, _provenance).
    "DETAIL_MANUAL_MARKER": "assigned by you",
    # Third line in the box of an automatic assignment that an assignment
    # of the user's in the same category takes precedence over (Auftrag
    # Abschnitt 202.2 (14); decision F3 (b) on Bericht 438). Wording after
    # N6 and N14; in the code and in the Auftrag the rule is still "hidden".
    "DETAIL_HIDDEN_BY_HAND": "replaced by the category you assigned",
    # Beside the muted box of an automatic category removed by the user,
    # before its Herkunft (Aufgabe 597, S3 of Bericht 595; the word after
    # decision E1 of 2026-10-31 - "removed", a setting; in the code it is
    # still "rejected").
    "DETAIL_REJECTED": "removed",
    # The tooltip of a category box (Aufgabe 569, E-6); "Confidence" and
    # "Source" as the filter's boxes name them. After the German.
    "DETAIL_CHIP_TOOLTIP": "Confidence {level}\nSource: {source}",
    "DETAIL_CHIP_TOOLTIP_OWN": "Source: {source}",
    "DETAIL_UNKNOWN_VALUE": "unknown",
    "DETAIL_PARSE_ERROR": "File could not be read",

    "DETAIL_COPY_PATH": "Copy path",
    "DETAIL_OPEN_FOLDER": "Open folder",
    "DETAIL_PATH_COPIED": "Path copied.",
    "DETAIL_FOLDER_MISSING": "That folder no longer exists.",
    "DETAIL_FOLDER_FAILED": "The folder could not be opened.",

    # The messages when reading (Aufgabe 404), four cases, Auftrag
    # Abschnitt 210.4. The wordings of Bericht 402, V, fitted to L1 and L2
    # of 2026-10-07 - see texts_de.py for which of the German ones are
    # decided. Looked through in Aufgabe 470, built in Aufgabe 471.
    "READ_DONE_FIRST": "{files} read: {stock}.",
    "READ_DONE_UPDATE": "Updated: {files} re-read. In total: {stock}.",
    # Instead of "New program version" (Aufgabe 409; Auftrag Abschnitt
    # 212.3, the Berater's proposal, accepted). The addition L1 fitted to
    # the German one of Aufgabe 410 (Entscheid E4). Looked through in
    # Aufgabe 470, built in Aufgabe 471.
    "READ_DONE_NEW_VERSION": "PatchHamster was updated: all patches re-categorised.",
    "READ_DONE_RECLASSIFY": "{files} re-categorised (PatchHamster was updated).",
    # Only read folders removed, nothing read (Aufgabe 406, Entscheid G1-6).
    "READ_DONE_REMOVED": "Read folders removed. In total: {stock}.",
    "READ_DONE_REMOVED_ONE": "Read folder removed. In total: {stock}.",
    "READ_FILES": "{count} files",
    "READ_FILES_ONE": "1 file",
    "READ_DIFFERENT": "{count} different patches",
    "READ_DIFFERENT_ONE": "1 different patch",
    "READ_DUPLICATES": "{count} duplicates",
    "READ_DUPLICATES_ONE": "1 duplicate",
    "READ_UNREADABLE": "{count} unreadable",
    "READ_FAILED": "Reading failed: {reason}",
    "READ_PROGRESS_FIRST": "Reading patches … {percent}% ({done} of {total} files)",
    "READ_PROGRESS_UPDATE": "Updating read folders … {percent}% ({done} of {total} files)",
    "READ_CLASSIFYING": "Reading done. Categorising patches …",
    # The classification begins with nothing read (G1-6; looked through in
    # Aufgabe 470, built in Aufgabe 471).
    "READ_CLASSIFYING_ONLY": "Categorising patches …",
    "READ_CLASSIFY_PROGRESS": "Categorising patches … {percent}% ({done} of {total} files)",
    "READ_RECLASSIFYING": "Re-categorising patches …",
    "READ_RECLASSIFY_PROGRESS": "Re-categorising patches … {percent}% ({done} of {total} files)",
    # A strip of its own above the list while the table is damaged
    # (Aufgabe 401; Bericht 400, G.1 Frage 1, (b)).
    "REFERENCE_TABLE_DAMAGED": "The reference table is damaged and is not used. Please reinstall PatchHamster.",

    # After the Auftraggeber's German (Aufgabe 422, B.5). Looked through in
    # Aufgabe 470, built in Aufgabe 471.
    "DUPLICATE_TOOLTIP": "Duplicate – {count} identical files.",
    # No tooltip since Aufgabe 422 (B.4).
    "FILTER_HIDE_DUPLICATES": "Hide duplicates",

    "HEADER_HITS": "{shown}",
    "HEADER_HITS_TOTAL": "of {total} patches",
    # Singular since Aufgabe 576 (A21).
    "HEADER_HITS_TOTAL_ONE": "of 1 patch",
    # Thousands separator of every number that goes through texts.grouped:
    # the comma in English (Entscheid L3 of 2026-10-07; before, the
    # system's own, an apostrophe on a Swiss system).
    "THOUSANDS_SEPARATOR": ",",
    # After the Auftraggeber's German (Aufgabe 422, B.5). {n} is the
    # readable files, not the groups. Looked through in Aufgabe 470, built
    # in Aufgabe 471.
    "HEADER_HITS_TOTAL_TOOLTIP": "In total {files}, of which {duplicates} – without duplicates {patches}.",
    "HEADER_HITS_TOTAL_TOOLTIP_FILES": "{count} files",
    "HEADER_HITS_TOTAL_TOOLTIP_FILES_ONE": "1 file",
    "HEADER_HITS_TOTAL_TOOLTIP_DUPLICATES": "{count} duplicates",
    "HEADER_HITS_TOTAL_TOOLTIP_DUPLICATES_ONE": "1 duplicate",
    "HEADER_HITS_TOTAL_TOOLTIP_PATCHES": "{count} patches",
    "HEADER_HITS_TOTAL_TOOLTIP_PATCHES_ONE": "1 patch",
    "HEADER_HITS_TOTAL_FILES": "of {total} files",
    "HEADER_HITS_TOTAL_FILES_ONE": "of 1 file",
    # A37 (Aufgabe 727; decision D-257, the Auftraggeber's wordings of
    # 2026-11-23 on the HALT of 727, F-1 (c), F-2 (b)): what the toggle
    # "Show all patches (also those without a category)" hides right now.
    # Always on a second line below the count (F-3 (b)), without a noun -
    # singular and plural alike -, counted like the line above it, files
    # with "Hide duplicates" off (F-4 (a)).
    "HEADER_HITS_HIDDEN": "{count} hidden (no category)",
    # What "Hide 2.10 patches" keeps out, on a line of its own below the one
    # above, counted like it (Aufgabe 759, F-4 (a)).
    "HEADER_HITS_HIDDEN_210": "{count} hidden (2.10)",
    # The line in the total's tooltip counts patches, always (F-4 (a)).
    # Worded in the tone of the line above, "hidden (no category)", rather
    # than the proposal's "Hidden: 12 patches without a category" (Setzung
    # of Aufgabe 727, asked for in the answer to its HALT).
    "HEADER_HITS_TOTAL_TOOLTIP_HIDDEN": "{count} patches hidden (no category) – “{toggle}” on the left lists them.",
    "HEADER_HITS_TOTAL_TOOLTIP_HIDDEN_ONE": "1 patch hidden (no category) – “{toggle}” on the left lists it.",

    # The name of the buttons A-D for screen readers since Aufgabe 528
    # ("Preview slot A"); no longer a label in the header.
    "PREVIEW_SLOT_LABEL": "Preview slot",
    # Line 1 of the display (Aufgabe 528, F-1 (a)): slot and name without
    # the middle dot of the slot list up to 527 ("D · free").
    "PREVIEW_SLOT_FREE": "{slot} free",
    "PREVIEW_SLOT_EMPTY": "{slot} empty",
    "PREVIEW_SLOT_TAKEN": "{slot} {name}",
    "PREVIEW_SLOT_UNKNOWN": "{slot} unknown",
    # Line 2 of the display when not connected (Aufgabe 528, F-1 (a)).
    # Connected, it carries the interface and the firmware, in English like
    # the button ("mioXC · NM v3.03").
    "G1_DISPLAY_SEARCHING": "searching …",
    # Since Aufgabe 553 (F6 (a), Auftraggeber 2026-10-26, wording of Bericht
    # 552, B.4): "no port" when none is chosen - up to 552
    # G1_DISPLAY_NOT_CONNECTED "not connected", the word of the red caption
    # (I5).
    "G1_DISPLAY_NO_PORT": "no port",
    # Since Aufgabe 529 (B1, B2, Auftraggeber 2026-10-23): a chosen
    # interface without a connection is named; "disconnecting …" while the
    # line is freed, where "searching …" stood. Since Aufgabe 553 (F6 (a))
    # "offline" only after a disconnect: chosen and never connected shows
    # the name alone, red "· error" (536 B-10; "offline" there too up to
    # 552).
    "G1_DISPLAY_OFFLINE": "{name} · offline",
    "G1_DISPLAY_FAILED": "{name} · error",
    "G1_DISPLAY_DISCONNECTING": "disconnecting …",
    # Line 2 while a patch is sent (Aufgabe 536, B4; F-1 (a) of
    # 2026-10-23): what stood in the notice strip up to 535 as a sentence
    # stands here now - for the slot the patch went to, while connected, and
    # arrived or not arrived only for as long as the display is lit.
    "G1_DISPLAY_SENDING": "sending …",
    # The two steps of a connect (Aufgabe 427, P5) stand in the display
    # since 536 instead of the notice strip (B4), as Bericht 527, F-1 (a)
    # proposed ("sucht … 1/2").
    "G1_DISPLAY_STEP_FIND": "searching … (1/2)",
    "G1_DISPLAY_STEP_NAMES": "reading names … (2/2)",
    "G1_DISPLAY_UNCONFIRMED": "not confirmed yet …",
    "G1_DISPLAY_ARRIVED": "arrived",
    "G1_DISPLAY_NOT_CONFIRMED": "not confirmed",
    "G1_DISPLAY_NOT_ARRIVED": "did not arrive",
    # After the Auftraggeber's German (Aufgabe 422, B.5). "Preview" stays
    # the English word for "Anhören". Looked through in Aufgabe 470, built
    # in Aufgabe 471.
    "PREVIEW_SLOT_TOOLTIP": (
        "The patch is loaded into this slot of the G1 for listening – "
        "the patch loaded there now is overwritten."
    ),

    "SIMILAR_ACTION": "Find similarly built patches",
    "SIMILAR_CLEAR": "Clear similarity search",
    # A button on the left below the name (Aufgabe 570, B8); in 569 a flat
    # link on the right, "→ Find similar". After the German.
    "SIMILAR_BUTTON": "Find similar",
    # The context menu of the list (E-5, Aufgabe 569; the wording of the
    # Auftraggeber).
    "FOLDER_SELECT_ACTION": "Select all {count} in folder “{folder}”",
    "FOLDER_SELECT_ACTION_ONE": "Select the only one in folder “{folder}”",
    # Shorter since Aufgabe 537 (E5).
    "SIMILAR_BANNER": "Built similarly to “{name}”: {count} suggestions",
    # Singular since Aufgabe 576 (A21).
    "SIMILAR_BANNER_ONE": "Built similarly to “{name}”: 1 suggestion",
    # Without the pointer to g1patchhamster-index (Aufgabe 414, as
    # SEARCH_NO_MODULE_INDEX).
    "SIMILAR_NO_VECTORS": "This index holds no structural data yet.",
    # For a patch without a single module: it has no structural data
    # because there is nothing to compare, not because they are missing
    # (Bericht 414, G.1 Frage 2, "a"; Aufgabe 415).
    "SIMILAR_NO_MODULES": "This patch contains no module – there is nothing to compare.",
    # While a run reads the folders the search does not open the index
    # (decision of 2026-10-14 on Bericht 456, Frage 1 (a); Aufgabe 457), and
    # where a run from outside holds it locked it says so (Frage 2 (a)). In
    # the notice strip. The English of Aufgabe 458 after the German of
    # 2026-10-14, looked through in Aufgabe 470, built in Aufgabe 471.
    # Shorter since Aufgabe 537 (E5). Both sentences.
    "SIMILAR_BUSY": "Nothing searched – read folders are being updated. Please try again afterwards.",
    "SIMILAR_LOCKED": "Nothing searched – index locked. Please try again later.",

    # What the user assigns is said with "you" / "yourself" everywhere -
    # not "by hand", "manual" or "own" (decisions N1 and N14 of 2026-10-13,
    # Aufgabe 447; they replace W1 of 2026-10-12). Every English wording
    # here is by the Berater, looked through in Aufgabe 470, built in
    # Aufgabe 471. "Own" stays free for "Own categories" (Etappe I).
    # Since Aufgabe 570 (B1); up to 569 "Assign it yourself".
    "EDIT_HEADING": "Edit category, tag and author",
    "EDIT_CATEGORY_PLACEHOLDER": "Choose a category…",
    # The second drop-down while nothing is chosen in it (Auftrag Abschnitt
    # 198.3 N13; the wording of the prototype, Bericht 438, C.2).
    "EDIT_TERM_PLACEHOLDER": "Choose a term…",
    # The frame at the cell "ohne Kategorie" (Aufgabe 567). The foot after
    # the prototype of Bericht 564, the line with ticks in the Auftraggeber's
    # words (HALT of 567); {heading} is the heading on the right, EDIT_HEADING.
    "CELL_TERM_PLACEHOLDER": "Choose/type a term…",
    "CELL_FOOT": "Enter assigns · Esc cancels · Ctrl+Z takes back",
    "CELL_ONLY_ROW": "Applies to this patch only. For the {count} selected: “{heading}” on the right.",
    "CELL_ONLY_ROW_ONE": "Applies to this patch only. For the selected patch: “{heading}” on the right.",
    # At every patch since Aufgabe 600 (S4 of Bericht 595, way RH of Bericht
    # 594): "Current:" before the categories that count, `×` at each marks
    # (settings after the German of E7; "Current:" and the foot after 594 C).
    # A patch without a category keeps CELL_FOOT.
    "CELL_CURRENT": "Current:",
    "CELL_FOOT_ALL": "Enter applies · Esc cancels · Ctrl+Z takes it all back",
    # In place of CELL_FOOT_ALL while anything is struck through (Aufgabe 615,
    # E1; the Auftraggeber's wording, E2, its end shortened by F-1 (a) of
    # Bericht 615: "discards everything" wrapped in Sans 10, 446 of 426 px).
    "CELL_FOOT_MARKED": "Struck-through items are removed only on Enter · Esc discards all",
    # In place of the foot after an Enter that did nothing, until the next
    # change at a field or a `×` (Aufgabe 617, way W-b v1 of Bericht 616; the
    # Auftraggeber's wordings T1 to T5 of 2026-11-03). {text} is what was
    # typed, {ober} the Oberkategorie as the first field shows it.
    "CELL_HINT_TERM": "Please choose a term in the second field; “no term” is one too",
    "CELL_HINT_TERM_MARKED": "Term missing – to remove only, clear the first field",
    "CELL_HINT_OWN": "Please choose one of your categories or type a new name",
    "CELL_HINT_NOT_LISTED": "“{text}” is not listed under {ober} – please choose from the list",
    "CELL_HINT_FIRST": "Please choose a category in the first field first",
    "CELL_MARK_TOOLTIP": "Mark – Enter removes",
    # The tag field is a drop-down one can type into since Aufgabe 445
    # (decision F5 (1) (b)); "Your own tag…" before, "Choose or type a
    # tag…" in Aufgaben 445 and 446 (decisions N9 and N14).
    "EDIT_TAG_PLACEHOLDER": "Choose/type a tag…",
    # Aufgabe 464 (H4): the author field. Its button "Apply" (Aufgabe 465,
    # decision T16 of 2026-10-15; "Set" until then) is the one button below
    # since Aufgabe 565 (EDIT_ASSIGN_*).
    "EDIT_AUTHOR_PLACEHOLDER": "Author…",
    # The one way below "Assign it yourself" since Aufgabe 565 (variant
    # C1 of the proposal 564; decisions of 2026-10-28, F-1, F-2, F-8): a
    # small label above each field, above the button a sentence that says
    # whom it applies to, and one button whose target follows from the
    # situation - nothing selected: the patch clicked, without a question;
    # something selected: the selection, with a question. It takes all that
    # is filled in. Until Aufgabe 564 "Add" beside category and tag,
    # "Apply" beside the author and "Assign…"/"Remove…" in the boxes
    # "Patches in this folder" and "Selected patches". After the German.
    "EDIT_LABEL_CATEGORY": "Category",
    "EDIT_LABEL_TAG": "Tag",
    "EDIT_LABEL_AUTHOR": "Author",
    # With a selection the author field is grey (M-1); since Aufgabe 569
    # (E-3) the field itself says so.
    # "Applies to" on one line since Aufgabe 570 (B3; the Auftraggeber's
    # wordings); the second line only for _OUTSIDE, else empty. No sentence
    # at the start (B2; EDIT_START up to 569).
    "EDIT_TARGET_ROW": "Applies to: this patch",
    "EDIT_TARGET_CHECKED": "Applies to: {count} selected patches",
    "EDIT_TARGET_CHECKED_ONE": "Applies to: 1 selected patch",
    "EDIT_TARGET_CHECKED_OUTSIDE": "{outside} of them not in the filter",
    "EDIT_TARGET_CHECKED_ONE_OUTSIDE": "it is not in the filter",
    # "Hide duplicates" off: the selection counts files (Aufgabe 495).
    "EDIT_TARGET_FILES": "Applies to: {count} selected files",
    "EDIT_TARGET_FILES_ONE": "Applies to: 1 selected file",
    "EDIT_TARGET_FILES_OUTSIDE": "{outside} of them not in the filter",
    "EDIT_TARGET_FILES_ONE_OUTSIDE": "it is not in the filter",
    # The buttons since Aufgabe 569 (E-4): always there, grey where they do
    # not fit; whom they apply to, "Applies to" says.
    "EDIT_ASSIGN": "Assign",
    "EDIT_REMOVE_CHECKED": "Remove…",
    "EDIT_REMOVE": "×",
    # The × on a box the user assigned - category, tag, author - since
    # Aufgabe 570 (B9); from Aufgabe 447 to 569 it named what it removes.
    "EDIT_REMOVE_TOOLTIP": "Remove",
    # The × on an automatic box, and "↶" at the muted box afterwards
    # (Aufgabe 597, S3 of Bericht 595, B3; F-4, B-b). Settings, accepted on
    # 2026-10-31 (F-4 of Bericht 597) but the tooltip of "↶": "Restore" since
    # Aufgabe 598, "Let it count again" in 597.
    "EDIT_REJECT_TOOLTIP": "Remove – it does not come back when the folders are read",
    "EDIT_UNREJECT": "↶",
    "EDIT_UNREJECT_TOOLTIP": "Restore",
    # For a tag: it is there already, automatically or assigned by the user.
    "EDIT_ALREADY_PRESENT": "{what} is already assigned.",
    # For a category: only the same assignment of the user's a second time
    # is refused - an automatic one in the same words is no obstacle
    # (Bericht 444, B6; Aufgabe 445; decisions N7 and N14).
    "EDIT_CATEGORY_ALREADY_BY_HAND": "{what} is already assigned by you.",
    # Aufgabe 464; looked through in Aufgabe 470, built in Aufgabe 471.
    "EDIT_AUTHOR_ALREADY_BY_HAND": "{what} is already assigned by you.",
    # A category that is no entry of the fixed classification
    # (categorize/begriffe.VOCABULARY) - a category only an older index
    # still holds, say (Aufgabe 444). "yourself" after decision N15 of
    # 2026-10-13; looked through in Aufgabe 470, built in Aufgabe 471.
    "EDIT_NOT_IN_VOCABULARY": "{what} is not in the classification – you cannot assign it yourself.",
    # Undo (Auftrag Abschnitt 196, Entscheid 4 and 12). {count} is the
    # number of files: the one clicked and its byte-identical copies.
    "EDIT_UNDO": "Undo",
    # The buttons of the notice strip (Aufgabe 536, B6) and the cross that
    # closes a notice (B3); "Back to the list" in the line of the similarity
    # search above the list (F-10 (a)).
    "NOTICE_CONNECT": "Connect",
    "NOTICE_SEND_AGAIN": "Send again",
    "NOTICE_CHOOSE_PORT": "Choose port…",
    "NOTICE_CLOSE": "Close this message",
    "SIMILAR_TO_LIST": "Back to the list",
    # Notice strip after assigning and removing, with "Undo" (since
    # Aufgabe 565 after 564 B4; decision F-7 of 2026-10-28): the patches
    # first, as "Applies to" and the question count them, then all files
    # changed, where duplicates went along; without "by you". {what} is
    # quoted already (EDIT_WHAT_*). A sentence is EDIT_MADE_* and, where
    # duplicates went along, EDIT_MADE_TAIL_*, then a full stop. After the
    # German.
    "EDIT_WHAT_CATEGORY": "category “{what}”",
    "EDIT_WHAT_TAG": "tag “#{what}”",
    "EDIT_WHAT_AUTHOR": "author “{what}”",
    "EDIT_JOIN": ", ",
    "EDIT_JOIN_LAST": " and ",
    "EDIT_MADE_ROW_ADDED": "{what} assigned to the patch “{name}”",
    "EDIT_MADE_ROW_REMOVED": "{what} removed from the patch “{name}”",
    "EDIT_MADE_ROW_FILE_ADDED": "{what} assigned to the file “{name}”",
    "EDIT_MADE_ROW_FILE_REMOVED": "{what} removed from the file “{name}”",
    # An automatic category removed (Aufgabe 597): removing it says
    # EDIT_MADE_ROW_REMOVED (the same wording, a setting), "↶" and undoing it
    # say this; EDIT_NOW_UNDETERMINED after the tail of the duplicates where
    # the patch is left without a category. Settings, accepted on 2026-10-31
    # (F-4 of Bericht 597) but these two: "restored" since Aufgabe 598,
    # "counts again for" in 597.
    "EDIT_MADE_ROW_UNREJECTED": "{what} restored for the patch “{name}”",
    "EDIT_MADE_ROW_FILE_UNREJECTED": "{what} restored for the file “{name}”",
    "EDIT_NOW_UNDETERMINED": " – now without a category",
    # The frame with something marked (Aufgabe 600, E7): one sentence for
    # the step, {parts} its parts joined by EDIT_PARTS_JOIN - what was
    # assigned first, then what was removed, by hand and automatic in one
    # word. Undone, the other way round with the same parts (settings).
    "EDIT_MADE_ROW_CHANGED": "for the patch “{name}”: {parts}",
    "EDIT_MADE_ROW_FILE_CHANGED": "for the file “{name}”: {parts}",
    "EDIT_PART_ADDED": "{what} assigned",
    "EDIT_PART_REMOVED": "{what} removed",
    "EDIT_PART_BACK_ONE": "{what} restored",
    "EDIT_PART_BACK": "{what} restored",
    "EDIT_PARTS_JOIN": "; ",
    "EDIT_MADE_CHECKED_ADDED_ONE": "{what} assigned to the selected patch",
    "EDIT_MADE_CHECKED_ADDED": "{what} assigned to the {count} selected patches",
    "EDIT_MADE_CHECKED_REMOVED_ONE": "{what} removed from the selected patch",
    "EDIT_MADE_CHECKED_REMOVED": "{what} removed from the {count} selected patches",
    "EDIT_MADE_CHECKED_FILE_ADDED_ONE": "{what} assigned to the selected file",
    "EDIT_MADE_CHECKED_FILE_ADDED": "{what} assigned to the {count} selected files",
    "EDIT_MADE_CHECKED_FILE_REMOVED_ONE": "{what} removed from the selected file",
    "EDIT_MADE_CHECKED_FILE_REMOVED": "{what} removed from the {count} selected files",
    "EDIT_MADE_TAIL_PATCH_ONE": " – 2 files with its duplicate",
    "EDIT_MADE_TAIL_PATCH": " – {files} files with its duplicates",
    "EDIT_MADE_TAIL_FILE_ONE": " – 2 files with its duplicate",
    "EDIT_MADE_TAIL_FILE": " – {files} files with its duplicates",
    "EDIT_MADE_TAIL_MANY": " – {files} files with their duplicates",
    "EDIT_MADE_AUTHOR_ROW_ADDED": "{what} for this patch only.",
    "EDIT_MADE_AUTHOR_ROW_REMOVED": "{what} removed from this patch only.",
    "EDIT_MADE_AUTHOR_ROW_FILE_ADDED": "{what} for this file only.",
    "EDIT_MADE_AUTHOR_ROW_FILE_REMOVED": "{what} removed from this file only.",
    # The author among other fields on a selection (F-1, Aufgabe 569).
    "EDIT_MADE_AUTHOR_CHECKED_ADDED": "{what} for the {count} selected patches only.",
    "EDIT_MADE_AUTHOR_CHECKED_ADDED_ONE": "{what} for the selected patch only.",
    "EDIT_MADE_AUTHOR_CHECKED_REMOVED": "{what} removed from {count} selected patches.",
    "EDIT_MADE_AUTHOR_CHECKED_REMOVED_ONE": "{what} removed from 1 selected patch.",
    # "Hide duplicates" off: the selection counts files (Aufgabe 569, F-1).
    "EDIT_MADE_AUTHOR_CHECKED_FILE_ADDED": "{what} for the {count} selected files only.",
    "EDIT_MADE_AUTHOR_CHECKED_FILE_ADDED_ONE": "{what} for the selected file only.",
    "EDIT_MADE_AUTHOR_CHECKED_FILE_REMOVED": "{what} removed from {count} selected files.",
    "EDIT_MADE_AUTHOR_CHECKED_FILE_REMOVED_ONE": "{what} removed from 1 selected file.",
    # Aufgabe 465 (T4, T5 of 2026-10-15): an author by hand replacing
    # another, and × at the author - the one that holds again, or none.
    # Until Aufgabe 464 "Author “{what}” removed from 1 file." Looked
    # through in Aufgabe 470, built in Aufgabe 471.
    "EDIT_AUTHOR_REPLACED": "{what} assigned to the patch “{name}” – replaces “{before}”.",
    "EDIT_AUTHOR_REPLACED_FILE": "{what} assigned to the file “{name}” – replaces “{before}”.",
    # After the German wording of 2026-10-16 (Aufgabe 468, A1); in 465 to
    # 467 "… – “{before}” holds again." Looked through in Aufgabe 470,
    # built in Aufgabe 471.
    "EDIT_AUTHOR_REMOVED_BACK_ONE": "{what} removed from the patch “{name}” – now “{before}” again.",
    "EDIT_AUTHOR_REMOVED_BARE_ONE": "{what} removed from the patch “{name}” – now without an author.",
    "EDIT_AUTHOR_REMOVED_BACK_FILE_ONE": "{what} removed from the file “{name}” – now “{before}” again.",
    "EDIT_AUTHOR_REMOVED_BARE_FILE_ONE": "{what} removed from the file “{name}” – now without an author.",
    "EDIT_UNDONE": "Undone: {text}",
    # While a run reads the folders nothing can be assigned by hand
    # (decision of 2026-10-14 on Bericht 456, Frage 1 (a); Aufgabe 457):
    # EDIT_BUSY stands in the detail panel below "Assign it yourself" while
    # fields, buttons and × are grey; the others in the notice strip when a
    # way is refused - _BUSY for a run of the window, _LOCKED for a run from
    # outside (Frage 2 (a)), like ORPHANS_BUSY and ORPHANS_LOCKED. The
    # English of Aufgabe 458 after the German of 2026-10-14 ("updated",
    # "later"), looked through in Aufgabe 470, built in Aufgabe 471.
    # Short since Aufgabe 569 (F-3), in the two lines of "Applies to". Up
    # to 568: "The read folders are being updated. Until that is done
    # nothing can be assigned or removed here; afterwards it works again."
    "EDIT_BUSY": "The read folders are being updated. Until then nothing can be assigned.",
    # Shorter since Aufgabe 537 (E5). The four sentences up to EDIT_UNDO_LOCKED.
    "EDIT_BUSY_REFUSED": "Nothing changed – read folders are being updated. Please try again afterwards.",
    "EDIT_LOCKED": "Nothing changed – index locked. Please try again later.",
    # Several fields in one step (Aufgabe 565, F-8), written only in part.
    "EDIT_LOCKED_PARTLY": "Changed only in part – index locked. Ctrl+Z takes the changed part back.",
    "EDIT_UNDO_BUSY": "Nothing undone – read folders are being updated. Please try again afterwards.",
    "EDIT_UNDO_LOCKED": "Nothing undone – index locked. Please try again later.",
    # The user's own categories (Etappe I, Bau I2, Aufgabe 490). Proposals
    # throughout, revised after the German of Aufgabe 491 (E-1).
    "EDIT_NEW_USER_CATEGORY": "+ New custom category…",
    # The English word for "eigene Kategorie" is "custom category" since
    # Aufgabe 491 (E-2, a proposal; until then "category in My categories").
    # The row on the left and the window keep "My categories" (decision (1)).
    "EDIT_USER_CATEGORY_PLACEHOLDER": "Choose a custom category…",
    "USER_CATEGORIES_MENU": "My &categories…",
    "USER_CATEGORIES_TITLE": "My categories",
    "USER_CATEGORIES_INTRO": "Custom categories can be created and assigned in the detail panel.",
    "USER_CATEGORIES_EMPTY": "No custom category yet.",
    "USER_CATEGORIES_NEW": "New…",
    "USER_CATEGORIES_RENAME": "Rename…",
    "USER_CATEGORIES_DELETE": "Delete…",
    "USER_CATEGORIES_BUSY": "The read folders are being updated. Until then, nothing can be changed here.",
    "USER_CATEGORY_NEW_TITLE": "New custom category",
    "USER_CATEGORY_NEW_LABEL": "Name of the new custom category:",
    "USER_CATEGORY_NEW_FOR": "“{name}” is assigned to it straight away – with all duplicates.",
    "USER_CATEGORY_NEW_FOR_CHECKED": "It is then assigned to the {count} selected patches – after a question.",
    "USER_CATEGORY_NEW_FOR_CHECKED_ONE": "It is then assigned to the selected patch – after a question.",
    "USER_CATEGORY_NEW_FOR_CHECKED_FILES": "It is then assigned to the {count} selected files – after a question.",
    "USER_CATEGORY_NEW_FOR_CHECKED_FILES_ONE": "It is then assigned to the selected file – after a question.",
    "USER_CATEGORY_NEW_YES": "Create",
    "USER_CATEGORY_RENAME_TITLE": "Rename custom category",
    "USER_CATEGORY_RENAME_LABEL": "New name for “{name}”:",
    "USER_CATEGORY_RENAME_YES": "Rename",
    "USER_CATEGORY_CANCEL": "Cancel",
    "USER_CATEGORY_EMPTY": "Please enter a name.",
    "USER_CATEGORY_TAKEN": "There is already a custom category “{name}”.",
    "USER_CATEGORY_SEPARATOR": "The character “›” is not allowed in a name.",
    "USER_CATEGORY_DELETE_TITLE": "Delete custom category",
    "USER_CATEGORY_DELETE_ASK": "Delete the custom category “{name}”?",
    "USER_CATEGORY_DELETE_PATCHES": (
        "{patches} patches are assigned to it ({files} files with the duplicates). The patches and their "
        "duplicates lose this assignment."
    ),
    "USER_CATEGORY_DELETE_PATCHES_ONE": (
        "1 patch is assigned to it ({files} files with the duplicates). The patch and its duplicates lose"
        " this assignment."
    ),
    "USER_CATEGORY_DELETE_PATCHES_ONE_FILE": "1 patch is assigned to it (1 file). The patch loses this assignment.",
    "USER_CATEGORY_DELETE_EMPTY": "No patch is assigned to it.",
    "USER_CATEGORY_DELETE_LOOSE": (
        "{count} assignments whose file can no longer be found are deleted with it ({menu})."
    ),
    "USER_CATEGORY_DELETE_LOOSE_ONE": "1 assignment whose file can no longer be found is deleted with it ({menu}).",
    "USER_CATEGORY_DELETE_UNDO": "Undo with Ctrl+Z.",
    "USER_CATEGORY_DELETE_YES": "Delete",
    "USER_CATEGORY_CREATED": "Custom category “{name}” created.",
    # At one patch, without ticks: the patch first (Aufgabe 570, B13; 567
    # F-2), the tail EDIT_MADE_TAIL_*. A proposal, after the German.
    "USER_CATEGORY_CREATED_ROW": "Custom category “{name}” created and assigned to the patch “{patch}”",
    "USER_CATEGORY_CREATED_ROW_FILE": "Custom category “{name}” created and assigned to the file “{patch}”",
    # For the ticked patches, the patches first (Bericht 566, G-1 and F-2;
    # Aufgabe 567; proposals). The tail is EDIT_MADE_TAIL_*.
    "USER_CATEGORY_CREATED_CHECKED": "Custom category “{name}” created and assigned to the {count} selected patches",
    "USER_CATEGORY_CREATED_CHECKED_ONE": "Custom category “{name}” created and assigned to the selected patch",
    "USER_CATEGORY_CREATED_CHECKED_FILE": "Custom category “{name}” created and assigned to the {count} selected files",
    "USER_CATEGORY_CREATED_CHECKED_FILE_ONE": "Custom category “{name}” created and assigned to the selected file",
    "USER_CATEGORY_RENAMED": "Custom category “{before}” renamed to “{name}”.",
    "USER_CATEGORY_DELETED": "Custom category “{name}” deleted.",
    "USER_CATEGORY_DELETED_ONE": "Custom category “{name}” deleted – removed from 1 file.",
    "USER_CATEGORY_DELETED_MANY": (
        "Custom category “{name}” deleted – removed from {count} files (with the duplicates)."
    ),
    # Shorter since Aufgabe 537 (E5). "without a patch" as the menu says.
    "USER_CATEGORY_DELETED_LOOSE": "{count} assignments without a patch deleted with it.",
    "USER_CATEGORY_DELETED_LOOSE_ONE": "1 assignment without a patch deleted with it.",
    "USER_CATEGORY_UNDONE_CREATED": "Undone: custom category “{name}” removed again.",
    "USER_CATEGORY_UNDONE_CREATED_ASSIGNED_ONE": "Undone: custom category “{name}” removed again, from 1 file too.",
    "USER_CATEGORY_UNDONE_CREATED_ASSIGNED": (
        "Undone: custom category “{name}” removed again, from {count} files too."
    ),
    # Made with ticks, undone: the patches first (Aufgabe 570, B12; 567
    # F-1), the tail EDIT_MADE_TAIL_*. Proposals, after the German.
    "USER_CATEGORY_UNDONE_CREATED_CHECKED": "Undone: custom category “{name}” removed again, also from the {count} selected patches",
    "USER_CATEGORY_UNDONE_CREATED_CHECKED_ONE": "Undone: custom category “{name}” removed again, also from the selected patch",
    "USER_CATEGORY_UNDONE_CREATED_CHECKED_FILE": "Undone: custom category “{name}” removed again, also from the {count} selected files",
    "USER_CATEGORY_UNDONE_CREATED_CHECKED_FILE_ONE": "Undone: custom category “{name}” removed again, also from the selected file",
    "USER_CATEGORY_UNDONE_RENAMED": "Undone: custom category “{name}” is called “{before}” again.",
    "USER_CATEGORY_UNDONE_DELETED": "Undone: custom category “{name}” created again.",
    "USER_CATEGORY_UNDONE_DELETED_ONE": "Undone: custom category “{name}” created again, set again on 1 file.",
    "USER_CATEGORY_UNDONE_DELETED_MANY": (
        "Undone: custom category “{name}” created again, set again on {count} files."
    ),
    # The question before writing on a selection (ui/folder_ask.py): the
    # sentences the way for the whole folder needed first (Etappe H3; the
    # author: Aufgabe 465, R1 and R2) and the selection shares with it. The
    # way for the whole folder is gone since Aufgabe 569 (E-5). After the
    # German.
    "FOLDER_ASK_AUTHOR_ADD_AFTER": "If “{what}” is removed again, the previous author applies.",
    "FOLDER_ASK_AUTHOR_REMOVE_AFTER": "Then the previous author applies again.",
    "FOLDER_ASK_AUTHOR_UNDO": "Undo: Ctrl+Z or the button in the notice strip.",
    "FOLDER_ASK_AUTHOR_ADD_YES": "Apply",
    # The question for an author on a selection (F-1, Aufgabe 569). After
    # the German.
    "CHECKED_ASK_AUTHOR_TITLE": "Author for the selected patches",
    "CHECKED_ASK_AUTHOR_ADD": "Make “{what}” the author of the {count} selected patches?",
    "CHECKED_ASK_AUTHOR_ADD_ONE": "Make “{what}” the author of the selected patch?",
    "CHECKED_ASK_AUTHOR_REMOVE": "Remove “{what}” as the author of {count} selected patches?",
    "CHECKED_ASK_AUTHOR_REMOVE_ONE": "Remove “{what}” as the author of 1 selected patch?",
    "CHECKED_ASK_AUTHOR_ONLY": "Only the selected patches, not their duplicates.",
    # "Hide duplicates" off: the selection counts files (Aufgabe 569, F-1).
    "CHECKED_ASK_AUTHOR_ADD_FILES": "Make “{what}” the author of the {count} selected files?",
    "CHECKED_ASK_AUTHOR_ADD_FILES_ONE": "Make “{what}” the author of the selected file?",
    "CHECKED_ASK_AUTHOR_REMOVE_FILES": "Remove “{what}” as the author of {count} selected files?",
    "CHECKED_ASK_AUTHOR_REMOVE_FILES_ONE": "Remove “{what}” as the author of 1 selected file?",
    "CHECKED_ASK_AUTHOR_ONLY_FILES": "Only the selected files, not their duplicates.",
    "FOLDER_ASK_ADD_REACH": "Affected: {patches}, {copies}.",
    # Only where some of the files already carry the assignment of the user's.
    # Since Aufgabe 465 after the German wording of 2026-10-15 (R3); "…
    # – nothing changes there." until then. Looked through in Aufgabe 470,
    # built in Aufgabe 471.
    "FOLDER_ASK_ADD_BY_HAND": "Already assigned: {count} of them – nothing changes for them.",
    # Only when a category is assigned, and only where there are any: the
    # automatic assignments of the same category on the files reached that
    # hold today and are hidden afterwards (Auftrag Abschnitt 202.2 (14);
    # decision N12 of 2026-10-13). {category} is the category as the list
    # names it.
    "FOLDER_ASK_ADD_REPLACES_ONE": "This will replace 1 automatic assignment in “{category}”.",
    "FOLDER_ASK_ADD_REPLACES": "This will replace {count} automatic assignments in “{category}”.",
    # When removing, the files that carry the assignment of the user's are counted.
    "FOLDER_ASK_REMOVE_REACH": "Affected: {patches}, {copies}.",
    # Only where the index holds further patches below the folder.
    # Since Aufgabe 465 after the German wording of 2026-10-15 (R3); "…
    # are not included." until then. Looked through in Aufgabe 470, built in
    # Aufgabe 471.
    "FOLDER_ASK_ADD_UNDO": "One “Undo” – the button in the notice strip or Ctrl+Z – takes it all back.",
    "FOLDER_ASK_REMOVE_UNDO": "Automatic assignments stay. One “Undo” – the button in the notice strip or Ctrl+Z – puts it all back.",
    "FOLDER_ASK_ADD_YES": "Assign",
    "FOLDER_ASK_REMOVE_YES": "Remove",
    "FOLDER_ASK_NO": "Cancel",
    # The question when the one button takes more than one field (Aufgabe
    # 565, F-8; ui/folder_ask.many_question). After the German.
    "ASK_MANY_PART": "{what}:",
    "ASK_MANY_AUTHOR_ADD_REACH": "Only the {count} selected patches, not their duplicates.",
    "ASK_MANY_AUTHOR_ADD_REACH_ONE": "Only the 1 selected patch, not its duplicates.",
    "ASK_MANY_AUTHOR_REMOVE_REACH": "Entered on {count} selected patches.",
    "ASK_MANY_AUTHOR_REMOVE_REACH_ONE": "Entered on 1 selected patch.",
    # "Hide duplicates" off: the selection counts files (Aufgabe 569, F-1).
    "ASK_MANY_AUTHOR_ADD_REACH_FILES": "Only the {count} selected files, not their duplicates.",
    "ASK_MANY_AUTHOR_ADD_REACH_FILES_ONE": "Only the 1 selected file, not its duplicates.",
    "ASK_MANY_AUTHOR_REMOVE_REACH_FILES": "Entered on {count} selected files.",
    "ASK_MANY_AUTHOR_REMOVE_REACH_FILES_ONE": "Entered on 1 selected file.",
    # The selected patches (Aufgabe 491, M1; "selected" since Aufgabe 494,
    # N-1, N-7). Since Aufgabe 565 the button stands below the one assign
    # button, only while something is selected; the box "Selected patches"
    # is gone (EDIT_TARGET_*, EDIT_ASSIGN_*). Since Aufgabe 570 (B5, B6) no
    # button in the block but the tooltip of the header's tick box while it
    # shows a tick; HEADER_CHECK_ALL while it is empty.
    "CHECKED_CLEAR": "Clear selection",
    "HEADER_CHECK_ALL": "Select all visible",
    # Shorter since Aufgabe 537 (E5).
    "CHECKED_EMPTY": "The files of the selected patches are no longer found.",
    "CHECKED_ALL_BY_HAND": "{what} is already assigned by you to every selected patch.",
    "CHECKED_NONE_BY_HAND": "{what} is not assigned by you to any selected patch.",
    "CHECKED_ASK_ADD_TITLE": "Assign to the selected patches",
    "CHECKED_ASK_REMOVE_TITLE": "Remove from the selected patches",
    "CHECKED_ASK_ADD": "Assign {what} to every selected patch?",
    "CHECKED_ASK_REMOVE": "Remove {what} from every selected patch?",
    "CHECKED_ASK_PATCHES": "{count} selected patches",
    "CHECKED_ASK_PATCHES_ONE": "1 selected patch",
    "CHECKED_ASK_FILES": "{count} selected files",
    "CHECKED_ASK_FILES_ONE": "1 selected file",
    "CHECKED_ASK_COPIES_NONE": "no further duplicates",
    "CHECKED_ASK_COPIES_ONE": "plus 1 duplicate that is not selected",
    "CHECKED_ASK_COPIES": "plus {count} duplicates that are not selected",
    "CHECKED_ASK_COPIES_GROUPED_ONE": "plus 1 duplicate",
    "CHECKED_ASK_COPIES_GROUPED": "plus {count} duplicates",
    "CHECKED_ASK_OUTSIDE": "{count} of them do not match the current filter – they are included all the same.",
    "CHECKED_ASK_OUTSIDE_ONE": "1 of them does not match the current filter – it is included all the same.",
    "CHECKED_ASK_OUTSIDE_FILES": "{count} of them do not match the current filter – they are included all the same.",
    "CHECKED_ASK_OUTSIDE_FILES_ONE": "1 of them does not match the current filter – it is included all the same.",
    "CHECKED_CLEARED_ONE": "Selection cleared for 1 patch.",
    "CHECKED_CLEARED": "Selection cleared for {count} patches.",
    "CHECKED_CLEARED_ONE_OUTSIDE": "Selection cleared for 1 patch – it did not match the current filter.",
    "CHECKED_CLEARED_OUTSIDE": "Selection cleared for {count} patches, {outside} of them not in the current filter.",
    "CHECKED_CLEARED_FILES_ONE": "Selection cleared for 1 file.",
    "CHECKED_CLEARED_FILES": "Selection cleared for {count} files.",
    "CHECKED_CLEARED_FILES_ONE_OUTSIDE": "Selection cleared for 1 file – it did not match the current filter.",
    "CHECKED_CLEARED_FILES_OUTSIDE": "Selection cleared for {count} files, {outside} of them not in the current filter.",
    "CHECKED_CLEAR_ASK_ONE": "Clear the selection of 1 patch? It does not match the current filter.",
    "CHECKED_CLEAR_ASK": "Clear the selection of all {count} patches?",
    "CHECKED_CLEAR_ASK_OUTSIDE_ONE": "1 of them does not match the current filter.",
    "CHECKED_CLEAR_ASK_OUTSIDE": "{outside} of them do not match the current filter.",
    "CHECKED_CLEAR_ASK_ALL_OUTSIDE": "Clear the selection of {count} patches? None of them matches the current filter.",
    "CHECKED_CLEAR_ASK_FILES_ONE": "Clear the selection of 1 file? It does not match the current filter.",
    "CHECKED_CLEAR_ASK_FILES": "Clear the selection of all {count} files?",
    "CHECKED_CLEAR_ASK_FILES_ALL_OUTSIDE": "Clear the selection of {count} files? None of them matches the current filter.",
    "CHECKED_CLEAR_ASK_NO_UNDO": "This cannot be undone.",

    "PREVIEW_ACTION": "Preview on the G1",
    # The light at the headphones (Aufgabe 508; after Bericht 505, D3 and
    # D4, for acceptance): yellow still without an outcome after 7 s, red
    # with a reason. The reasons end in a full stop and follow a colon -
    # in the strip after PREVIEW_NOT_ARRIVED_REASON, in the tooltip after
    # "Did not arrive" (PREVIEW_TIP_FAILED; with no reason only the full
    # stop stands there).
    "PREVIEW_UNCONFIRMED": "“{name}” is not confirmed yet – it may still arrive. PatchHamster keeps waiting…",
    "PREVIEW_NOT_ARRIVED_REASON": "“{name}” did not arrive: {reason}",
    "REASON_NO_ANSWER": "the synth did not answer.",
    "REASON_REFUSED": "the synth refused it.",
    "REASON_CONNECTION_LOST": "the connection was lost.",
    # Red after 15 s (decision of 2026-10-21; 505 proposed 30 s) says "not
    # confirmed", not "did not arrive": a patch given up may arrive after
    # all (Bericht 509, BF-1; decision on Frage 1, (b), Aufgabe 510, B3).
    # A sentence of its own for strip and tooltip instead of, up to 509,
    # REASON_TIMEOUT behind "did not arrive". The 15 must be
    # GIVE_UP_AFTER_S - a test keeps them equal.
    "PREVIEW_NOT_CONFIRMED": "“{name}” is not confirmed: no answer after 15 seconds.",
    "PREVIEW_TIP_LOCKED": "Another patch is being sent right now.",
    "PREVIEW_TIP_SENDING": "Sending…",
    "PREVIEW_TIP_UNCONFIRMED": "Not confirmed yet – it may still arrive.",
    "PREVIEW_TIP_ARRIVED": "Arrived in preview slot {slot}. A click sends it again.",
    "PREVIEW_TIP_FAILED": "Did not arrive{reason} A click tries again.",
    "PREVIEW_TIP_NOT_CONFIRMED": "Not confirmed – no answer after 15 seconds. A click tries again.",
    # Without a quote since Aufgabe 534 (P2): the tooltip stands beside
    # the red button ("not connected") as well as the grey one
    # ("disconnected"); up to 533 "click “connect”".
    "PREVIEW_TIP_OFFLINE": "Not connected – connect first with the button to the right of the display.",
    # The way through Animatek NME (Aufgabe 509, W14; Bericht 505, D2 and
    # D4; for acceptance). The only preview texts that may name NME - the
    # guard in tests/test_ui_export_target_choice.py lists them.
    # Since Aufgabe 553 (F4 (a), Auftraggeber 2026-10-26, wording of Bericht
    # 552, B.4) without "Then click “not connected”." - up to 552 the one
    # sentence that quoted a caption (552 B3), and it stayed beside a grey
    # "disconnected" (I1). The button "Connect" stands beside it instead
    # (main_window.PREVIEW_NOTICES), as beside the four connection sentences
    # since 537.
    "PREVIEW_NME_SILENT": "Animatek NME is not answering. Is NME running? Otherwise switch on Editor Options → “Enable MCP bridge” in NME (off at first).",
    # Shorter since Aufgabe 537 (E5). PORT_OFF without "or choose another port"
    # (button "Choose port…"), BUSY without "is busy", SILENT only "(off at
    # first)". PORT_UNKNOWN is gone since Aufgabe 539: the port is found
    # from NME's events (E1).
    "PREVIEW_NME_PORT_OFF": "No synth is connected to port {port} in Animatek NME. Nothing was sent. Please connect it in NME.",
    # Since Aufgabe 539 (E1, the wording of D2 in Bericht 538, F4): no
    # synth, several synths ({ports} through PREVIEW_NME_PORTS_JOIN), the
    # ring cut short.
    "PREVIEW_NME_NO_SYNTH": "NME has no synth connected. Switch a port on in NME's MIDI Setup, or start the G1-Emu.",
    "PREVIEW_NME_MANY_SYNTHS": "NME has synths on ports {ports}. Choose one in the port list.",
    "PREVIEW_NME_PORTS_JOIN": "{rest} and {last}",
    "PREVIEW_NME_PORT_FORGOTTEN": "NME no longer tells which port has the G1. Choose the port in the port list.",
    # The wording since Aufgabe 510 (B4; English for acceptance): the
    # advice "To preview it, choose a MIDI port …" is gone.
    # Shorter since Aufgabe 537 (E5). The bracket stays as it was.
    "PREVIEW_210_VIA_NME": "A 2.10 patch: only 3.0 patches go through Animatek NME (2.10 patches are currently processed incorrectly).",
    "PREVIEW_NME_BUSY": "Animatek NME is transferring something itself. Nothing was sent – please try again in a moment.",
    "PREVIEW_TIP_210_NME": "2.10 patch – not possible through Animatek NME.",
    # The two steps of connecting (Aufgabe 427, P5, the Auftraggeber's
    # English; they replace PREVIEW_COLD_START and its time). (1/2) at
    # every connect, (2/2) once the server stands and the patch names are
    # read; both go with green, and on red the banner replaces them.
    "PREVIEW_STEP_FIND": "Looking for the G1… (1/2)",
    "PREVIEW_STEP_NAMES": "Reading the patch names… (2/2)",
    # The Auftraggeber's English (Aufgabe 427, P4; before, proposals after
    # 425, T1 with addendum "b", 424, E7, and 422, B.3). Since Aufgabe 537
    # (E1) without "then click “not connected”": the strip shows the button
    # "Connect" beside it (main_window.PREVIEW_NOTICES), which acts as a
    # click on the connect button; a test holds that no caption is quoted.
    # The server's reason goes to stderr (preview.UNREACHABLE_LOG_LINE).
    # Looked through in Aufgabe 470, built in Aufgabe 471. **Since Aufgabe
    # 662** (D-18, Auftrag 257.4; wording of the Beraterchat of 2026-11-10)
    # the steps of the manual, 10.1, in one sentence; up to 661 it asked
    # whether the G1 is on and otherwise to restart it. Since Aufgabe 663
    # (662 B-1, decision of the Beraterchat of 2026-11-10) a no-break space
    # (U+00A0) in "MIDI interface", so the term does not break in the strip;
    # otherwise the same characters. The manual and the README quote it
    # with an ordinary space.
    "PREVIEW_UNREACHABLE": (
        "No connection to the G1. Switch the G1 off, unplug the MIDI\u00a0interface, "
        "wait 5 seconds, plug it back in, switch the G1 on and connect again."
    ),
    # After the Auftraggeber's German (Aufgabe 424, E3). ALSA has no client
    # left; the stderr line stays. Looked through in Aufgabe 470, built in
    # Aufgabe 471. Since Aufgabe 537 (E5) equal to PORT_ALSA_FULL.
    "PREVIEW_ALSA_FULL": (
        "The Linux MIDI system is fully occupied. Please restart PatchHamster."
    ),
    # Since Aufgabe 588 (F-1 of Bericht 581): the server finds no
    # python-rtmidi. Wording set by the task text, still to be accepted by
    # the Auftraggeber. No restart needed: the next click starts a new
    # server, which imports afresh. The stderr line stays.
    "PREVIEW_NO_RTMIDI": "MIDI support is missing. Please install python-rtmidi.",
    # Aufgabe 621 (decision 618 F-3 (a), Auftrag 244.7): the same on the Mac and
    # under Windows, where supriya-midi is missing. Same wording as
    # PORT_NO_SUPRIYA; two keys is the setting there.
    "PREVIEW_NO_SUPRIYA": "MIDI support is missing. Please reinstall PatchHamster.",
    # Aufgabe 630 (628 F-2 (a), wording 630 F-3 (a)): the interface is not in
    # the list, pulled between two orders or absent at the connect. "Connect"
    # stands beside it (main_window.PREVIEW_NOTICES). The stderr line stays.
    "PREVIEW_INTERFACE_MISSING": "The MIDI interface cannot be found. Is it plugged in?",
    # The Auftraggeber's English (Aufgabe 427, P4; before, 425, T3 and a
    # proposal after T1). Without the click since Aufgabe 537 (E1), as
    # PREVIEW_UNREACHABLE. Looked through in Aufgabe 470, built in Aufgabe
    # 471. **Since Aufgabe 662** (D-18, Auftrag 257.4; wording of the
    # Beraterchat of 2026-11-10) without "properly".
    "PREVIEW_NO_SLOT_NAMES": (
        "The G1 is not answering. Please restart the G1."
    ),
    "PREVIEW_TIMEOUT": "The connection to the G1 was lost.",
    # Since Aufgabe 553 (F8 (a), Auftraggeber 2026-10-26, wording of Bericht
    # 552, B.4): the time limit while connecting - no connection stood yet
    # that could be lost (547 B3). PREVIEW_TIMEOUT stays for sending.
    "PREVIEW_CONNECT_TIMEOUT": "The G1 did not answer while connecting. Please connect again.",
    # Since Aufgabe 553 (F7 (a), Auftraggeber 2026-10-26): the connection is
    # lost while no order runs - up to 552 the button turned red and the
    # strip said nothing (Bericht 552, a14). The wording of PREVIEW_TIMEOUT
    # (552 B.4); here "lost" is true.
    "PREVIEW_CONNECTION_LOST": "The connection to the G1 was lost.",
    # The G1 can be heard (idle stream) but answered neither the IAm nor the
    # first slot request (Aufgabe 534, P4, proposed in Bericht 534 and
    # chosen by the Auftraggeber; preview.no_names_message). Without the
    # click since Aufgabe 537 (E1) like the three above, and without "from
    # the MIDI interface" (E5).
    "PREVIEW_HEARD_NO_ANSWER": "The G1 can be heard but does not answer. Please check the cable to PC IN on the G1.",
    # Without a quote since Aufgabe 534 (P2): the sentence comes whenever
    # no server is connected (sysex_client._require_connected), beside the
    # red button too. Up to 533 the Auftraggeber's English of Aufgabe 427,
    # P4, quoting the grey caption "connect" (a test now holds that no
    # caption is quoted). Since Aufgabe 537 (E5) without "– with the button
    # to the right of the display": "Connect" stands beside it.
    "PREVIEW_NOT_CONNECTED": "Not connected to the G1 yet. Please connect first.",
    "PREVIEW_FILE_MISSING": "The patch file cannot be found. Is the archive mounted?",
    "PREVIEW_UNPLAYABLE": "This file is not a readable patch and was not sent.",
    # Without the technical text since Aufgabe 457 (decision of 2026-10-14
    # on Bericht 456, Frage 4 (a)): what the server says goes to stderr as
    # one line (preview.REFUSED_LOG_LINE), as the reason of a missing
    # connection has since Aufgabe 422. One sentence for every refusal and
    # for "no answer" - the client is not told which it was. The English of
    # Aufgabe 458 after the German of 2026-10-14, looked through in Aufgabe
    # 470, built in Aufgabe 471.
    # Shorter since Aufgabe 537 (E5). Without "and try again": the button "Send
    # again" stands beside it.
    "PREVIEW_REFUSED": "The transfer to the G1 failed. Please check the connection.",
    # A module the catalog does not describe: the server refuses before
    # sending and says so in `failure`. Up to Aufgabe 509 this was
    # PREVIEW_REFUSED, although the cause lies in the patch (Aufgabe 510,
    # B6). Since Aufgabe 512 not the morph module of a 2.10 patch - that one
    # is left out without a word - and kept as the guard for another type.
    # The Auftraggeber's wording of 2026-10-21: the cause is that the module
    # is not part of Clavia's reference, not that PatchHamster does not know
    # it. No NME (Auftrag 220.3 (5)); no "arrive" in the tooltip - nothing
    # was sent.
    # Shorter since Aufgabe 537 (E5). Equal to PREVIEW_TIP_UNKNOWN_MODULE.
    "PREVIEW_UNKNOWN_MODULE": "Not sent – a module is not in Clavia's module list for the G1.",
    "PREVIEW_TIP_UNKNOWN_MODULE": "Not sent – a module is not in Clavia's module list for the G1.",
    # Since Aufgabe 591 (S-4, decision F-4 of 2026-10-30): the server
    # refuses, and every module it refused is one of the G1-Mods layer.
    # "yet", because stage 2 (sending) is planned. Mixed with a number
    # nobody knows, it stays PREVIEW_UNKNOWN_MODULE. Since Aufgabe 592 also
    # the tooltip of the light (BF-5 of Bericht 591): one key for both.
    "PREVIEW_MODS_MODULE": "Not sent – the patch contains G1-Mods modules. PatchHamster cannot send those yet.",
    # Since Aufgabe 747 (S7; answer to HALT 747, F-2 (a)): through NME a
    # patch with a G1-Mods module goes only to a G1 for which NME names the
    # OS of G1-Mods. NME names another: sentence S-5 of Bericht 590
    # (accepted with 590 F-4). NME names none (it edits another port): the
    # new sentence of the HALT-Meldung. Each also the light's tooltip.
    # Since Aufgabe 749 (answer to HALT 749): NO_OS says only the rule, no
    # version, port or way out (those are on stderr).
    "PREVIEW_NME_MODS_NO_OS": "Not sent – a patch with G1-Mods modules can only be sent to a G1 with the G1-Mods OS.",
    "PREVIEW_NME_MODS_UNKNOWN_OS": "Not sent – the patch contains G1-Mods modules, and NME does not name the G1's operating system. Choose the G1's port in NME and try again.",
    # A stored value the format or the catalog has no room for
    # (ValueOutOfRange): the server refuses before sending and says so in
    # `failure` (Aufgabe 512, B4; PREVIEW_REFUSED up to 511). The
    # Auftraggeber's wording of 2026-10-21. Which value, on stderr only. No
    # NME; no "a click tries again" in the tooltip - the same patch is
    # refused again.
    "PREVIEW_DAMAGED": "This patch is damaged and is not sent to the G1.",
    "PREVIEW_TIP_DAMAGED": "Not sent – the patch is damaged.",

    # The connect button's tooltips, one sentence per face since Aufgabe
    # 553 (F5 (a), F9 (a) and B.4 of Bericht 552, Auftraggeber 2026-10-26).
    # Its captions stay English in both languages, in
    # connect_button.CAPTIONS. Up to 552 red and "checking…" carried the
    # long sentence about both mouse buttons, CONNECT_BUTTON_TOOLTIP
    # (Aufgabe 427, P6).
    # Green (Aufgabe 530, B4, the Auftraggeber's wording): "connected", a
    # click disconnects.
    "CONNECT_BUTTON_TOOLTIP_CONNECTED": "Click to disconnect",
    # Blue "connect": chosen and never connected; and grey "disconnected"
    # after a disconnect, since Aufgabe 554 (blue in 553) (Aufgabe 534, P1,
    # the Auftraggeber's wording; up to 552 on a grey "disconnected",
    # without a port too).
    "CONNECT_BUTTON_TOOLTIP_DISCONNECTED": "Click to connect",
    # The arrow ▾ in the button (Aufgabe 554, the Auftraggeber's wording):
    # it opens the port dialog. While "checking…" the arrow shows WAIT.
    "CONNECT_BUTTON_TOOLTIP_ARROW": "Choose port",
    # Grey "disconnected" without a port: the click opens the port dialog
    # (I4).
    "CONNECT_BUTTON_TOOLTIP_NO_PORT": "Click to choose a port",
    # Red "not connected".
    "CONNECT_BUTTON_TOOLTIP_FAILED": "Click to connect again. Right-click: choose the port.",
    # "checking…": the button takes no click.
    "CONNECT_BUTTON_TOOLTIP_WAIT": "Please wait …",
    "SETTINGS_TITLE": "Settings",
    # The menu bar (Aufgabe 450; decisions of 2026-10-13 on Bericht 449,
    # Teil E, Frage 10 (a) and 11 (a)): File, Edit, Help. It stands in the
    # place of the gear at the top right, whose tooltip SETTINGS_OPEN
    # ("Open settings") went with it. The "&" stands before the letter
    # chosen with Alt. The entry reads "About PatchHamster", the window
    # names the program by HEADER_BRAND (Bericht 449, Setzung S14).
    # Looked through in Aufgabe 470, built in Aufgabe 471.
    "MENU_FILE": "&File",
    "MENU_EDIT": "&Edit",
    "MENU_HELP": "&Help",
    # Create and restore a backup (Aufgabe 575; decisions of 2026-10-29 on
    # Bericht 573, C6: no key, Alt letters as in the prototype). Before
    # "Quit", with a separator between.
    "MENU_BACKUP_CREATE": "Create &backup…",
    "MENU_BACKUP_RESTORE": "&Restore backup…",
    "MENU_QUIT": "&Quit",
    "MENU_UNDO": "&Undo",
    "MENU_SETTINGS": "&Settings…",
    # The manual on GitHub (Aufgabe 652; decision 650 F-1 (a)): before
    # "About PatchHamster", it opens the folder manual/ of the public
    # repository in the browser (about.MANUAL_URL). "(online)" says it is no
    # window of the program.
    "MENU_MANUAL": "&Manual (online)",
    "MENU_ABOUT": "&About PatchHamster",
    # The entry in the menu "Edit", between "Undo" and "Settings…" (Aufgabe
    # 451; decision of 2026-10-14 on Bericht 449, Frage 1 (a)). Without
    # "yourself": only what was assigned by the user can stand without a
    # patch (Bericht 449, Setzung S1). "without a patch" since Aufgabe 465
    # (German „Zuordnungen ohne Patch…“, decision of 2026-10-15); "without
    # a file" until then. Looked through in Aufgabe 470, built in Aufgabe 471.
    "ORPHANS_MENU": "Assignments &without a patch…",
    # Counting words (Aufgabe 452): categories and tags apart, a part of 0 left out (texts.counted).
    "COUNT_CATEGORY_ONE": "1 category",
    "COUNT_CATEGORIES": "{count} categories",
    "COUNT_TAG_ONE": "1 tag",
    "COUNT_TAGS": "{count} tags",
    # Aufgabe 464; looked through in Aufgabe 470, built in Aufgabe 471.
    "COUNT_AUTHOR_ONE": "1 author",
    "COUNT_AUTHORS": "{count} authors",
    # Aufgabe 596: the removed automatic categories, counted apart (the list
    # without a patch, the notice after deleting along). Since Aufgabe 597
    # after decision E2 of 2026-10-31 (English a setting); in 596 "1
    # rejection".
    "COUNT_REJECTED_ONE": "1 removed category",
    "COUNT_REJECTED": "{count} removed categories",
    "COUNT_AND": "{first} and {second}",
    # One assignment by name (orphans._named): without an article in the notice strip, with one in the question.
    "NAME_CATEGORY": "category “{what}”",
    "NAME_TAG": "tag “{what}”",
    "NAME_CATEGORY_ARTICLE": "the category “{what}”",
    "NAME_TAG_ARTICLE": "the tag “{what}”",
    # Aufgabe 464; looked through in Aufgabe 470, built in Aufgabe 471.
    "NAME_AUTHOR": "author “{what}”",
    "NAME_AUTHOR_ARTICLE": "the author “{what}”",
    # A removed automatic category (Aufgabe 596, F-5 of Bericht 595). In the
    # column "Assigned / removed by you" of the list without a patch it reads
    # SHOWN_REJECTED, {what} the category. Since Aufgabe 597 after decision
    # E2 of 2026-10-31 (English a setting); in 596 "rejection “{what}”".
    "NAME_REJECTED": "removed category “{what}”",
    "NAME_REJECTED_ARTICLE": "the removed category “{what}”",
    "SHOWN_REJECTED": "removed: {what}",
    # The window "About PatchHamster" (ui/about.py; Bericht 449, C.5). It
    # also shows HEADER_BRAND, the part of WINDOW_TITLE after the dash, the
    # build's identifier as in the settings dialog,
    # SETTINGS_REFERENCE_TABLE_NOTE (Auftrag 208.3, Frage 11) and the
    # button SETTINGS_CLOSE. The licence sentence sums up README.md; "comes
    # with the program" is checked on the built wheel
    # (doku/messung-aufgabe450/l_lizenz.py). The wording is that of Bericht
    # 449, C.5 (Setzung S1); looked through in Aufgabe 470, built in
    # Aufgabe 471.
    #
    # Where the knowledge of the format comes from (README.md) is NOT in
    # the window: the sentence would name the editor whose source it comes
    # from, and no visible text names it (decision of 2026-09-25; the
    # guard is test_the_interface_names_no_editor_any_more in
    # tests/test_ui_export_target_choice.py). Bericht 450 reports the
    # contradiction.
    "ABOUT_TITLE": "About PatchHamster",
    "ABOUT_LICENSE": (
        "This program is licensed under the GNU General Public License, version 3. "
        "It is distributed WITHOUT ANY WARRANTY. The full licence text comes with "
        "the program in the file LICENSE."
    ),
    # Since Aufgabe 679 (decision F-1 (c) of 2026-11-14 on Bericht 678): the
    # parts PatchHamster is built on, with their licences, and the folder
    # their licence texts are in - the third paragraph, after the licence.
    # Only the ready-made packages carry that folder; installed with pip,
    # the texts are in the dist-info of each part where it has one. A
    # proposal, to be accepted by the Auftraggeber.
    "ABOUT_THIRD_PARTY": (
        "PatchHamster is built on Qt and PySide6 with shiboken6 (GNU LGPL "
        "version 3), Python (PSF License) and a MIDI library: python-rtmidi on "
        "Linux, supriya-midi on macOS and Windows, both with RtMidi (MIT License). "
        "In the ready-made program packages their licence texts are in the folder "
        "THIRD-PARTY-LICENSES."
    ),
    # Since Aufgabe 608 (decision F-2 (a) of 2026-11-01 on Bericht 607): where
    # the two module catalogues come from, as the paragraph before
    # SETTINGS_REFERENCE_TABLE_NOTE. Taken from the files themselves (the
    # heads of data/modules.xml and data/mods-modules.xml); without the
    # editor they were taken from (see above, and F-1 of Bericht 608).
    "ABOUT_SOURCES": (
        "The module catalogue comes from Nomad (Christian Schneider, GPL version 2 "
        "or later), the description of the G1-Mods modules from G1-Mods "
        "(GPL version 3)."
    ),
    # The list "Assignments without a patch" (ui/orphans.py; Auftrag
    # Abschnitt 196, L4; Aufgabe 451). Wordings after Bericht 449, B.7.
    # The button "Close" is SETTINGS_CLOSE. Since Aufgabe 452 (visual
    # check of 2026-10-14): categories and tags counted apart (COUNT_*),
    # "patch" for "file".
    # Title and paragraph with the authors since Aufgabe 464; until then
    # "Categories and tags you assigned yourself, without a file" and the
    # paragraph beginning "You assigned these categories and tags
    # yourself." and ending "... the assignment holds again." An author
    # comes back in the same place only (E6).
    # Title and paragraph since Aufgabe 465 after the German wordings of
    # 2026-10-15 (T9, T10); in 464 "…, without a file" and "… the
    # assignment holds again; an author only in the same place." Looked
    # through in Aufgabe 470, built in Aufgabe 471.
    # Title, the first sentence of the paragraph and the column since Aufgabe
    # 597 with the removed categories (decision E3 of 2026-10-31; English a
    # setting); up to 596 "… you assigned yourself, whose patch is missing",
    # "You assigned these categories, tags and authors yourself." and
    # "Assigned by you".
    # The paragraph one sentence since Aufgabe 598 (decision F-3 of
    # 2026-10-31 on Bericht 597: the rules belong in the manual; English a
    # setting); up to then "You assigned or removed these categories, tags
    # and authors yourself. PatchHamster no longer finds the patches they
    # belong to – for example because a USB stick is missing or a folder is
    # no longer read in. Once the patches are back – in the same place, or
    # with the same content in a read folder – the assignment applies again.
    # An author only applies again if the patch is in the same place."
    "ORPHANS_TITLE": "Categories, tags and authors you assigned and categories you removed, without a patch",
    "ORPHANS_COUNT": "{what} on {files} patches that PatchHamster no longer finds.",
    "ORPHANS_COUNT_ONE_FILE": "{what} on 1 patch that PatchHamster no longer finds.",
    "ORPHANS_NONE": "All in order.",
    "ORPHANS_INTRO": "These categories, tags and authors belong to patches that PatchHamster no longer finds.",
    "ORPHANS_COL_NAME": "Name",
    "ORPHANS_COL_FOLDER": "Folder",
    "ORPHANS_COL_ASSIGNED": "Assigned / removed by you",
    "ORPHANS_COL_REASON": "Reason",
    "ORPHANS_COL_NOTE": "Note",
    "ORPHANS_COL_SET": "Assigned on",
    # The six reasons (Bericht 449, B.2), in the order of the list: d, a,
    # e, b, c, g. Since Aufgabe 452 d and e read the same.
    "ORPHANS_REASON_UNLISTED": "The patch is no longer in a folder that is read in.",
    "ORPHANS_REASON_FILE": "The patch was not found.",
    "ORPHANS_REASON_NOT_READ": "The patch is no longer in a folder that is read in.",
    "ORPHANS_REASON_FOLDER_MISSING": "Folder “{folder}” not found.",
    "ORPHANS_REASON_FOLDER_EMPTY": "Folder “{folder}” holds no patches.",
    "ORPHANS_REASON_NOT_INDEXED": "The patch is there but has not been read in.",
    # The note of Auftrag Abschnitt 196.6 Nr. 20.
    "ORPHANS_NOTE_COPY": "A duplicate still exists",
    "ORPHANS_NOTE_COPY_TOOLTIP": (
        "A duplicate of this file carries the same assignment. Deleting removes only this entry; the "
        "duplicate is not affected, and if the file comes back it gets the assignment again from the "
        "duplicate."
    ),
    # At a row with a copy and an author (Aufgabe 467, B-b of Bericht 466;
    # German wording of 2026-10-15): an author hangs on no copy and does not
    # come back by one. Looked through in Aufgabe 470, built in Aufgabe 471.
    "ORPHANS_NOTE_COPY_TOOLTIP_AUTHOR": (
        "A duplicate of this file carries the same categories and tags, but not the author. Deleting "
        "removes only this entry; the duplicate is not affected, and if the file comes back it gets the "
        "categories and tags again from the duplicate, not the author."
    ),
    "ORPHANS_SELECT_REASON": "Select all with this reason",
    "ORPHANS_SELECTED": "{count} of {total} selected",
    "ORPHANS_DELETE": "Delete selected permanently…",
    # While a read runs the button is grey (Bericht 449, Setzung S3); the
    # sentence says why. Looked through in Aufgabe 470, built in Aufgabe 471.
    "ORPHANS_BUSY": (
        "The read folders are being read. Until that is done nothing can be deleted; "
        "afterwards the list shows the new state."
    ),
    # The question before the deletion (Aufgabe 452, A.2): {what} counted
    # (COUNT_*) or by name (NAME_*_ARTICLE); {reasons} are lines after
    # ORPHANS_DELETE_REASON_LINE, one per sentence, counted in patches;
    # last ORPHANS_DELETE_FINAL. That the history is emptied afterwards it
    # no longer says since Aufgabe 452 - it still is.
    "ORPHANS_DELETE_TITLE": "Delete permanently",
    "ORPHANS_DELETE_CONFIRM": "Permanently delete {what} from {files} patches?\n{reasons}",
    "ORPHANS_DELETE_CONFIRM_ONE_FILE": "Permanently delete {what} from “{name}”?\n{reason}",
    "ORPHANS_DELETE_FINAL": "This cannot be undone.",
    # Before the last sentence where a chosen row carries the note (by the adviser, Aufgabe 452;
    # looked through in Aufgabe 470, built in Aufgabe 471).
    "ORPHANS_DELETE_COPIES_KEEP": "Duplicates in other folders keep them.",
    "ORPHANS_DELETE_COPIES_KEEP_TAG": "Duplicates in other folders keep it.",
    "ORPHANS_DELETE_COPIES_KEEP_CATEGORY": "Duplicates in other folders keep it.",
    # Instead of the three above where an author is among the chosen entries
    # (Aufgabe 467, B-a of Bericht 466; German wording of 2026-10-15): an
    # author hangs on no copy. Looked through in Aufgabe 470, built in Aufgabe 471.
    # A no-break space (U+00A0) holds the last two words together, as the
    # German one does (Aufgabe 468, A3).
    "ORPHANS_DELETE_COPIES_KEEP_AUTHORS": "Duplicates in other folders keep categories and tags, not\u00a0authors.",
    "ORPHANS_DELETE_REASON_LINE": "{count} × {reason}",
    "ORPHANS_DELETE_YES": "Delete permanently",
    "ORPHANS_DELETE_NO": "Cancel",
    # The notice strip afterwards.
    "ORPHANS_DELETED": "{what} deleted from {files} patches.",
    "ORPHANS_DELETED_ONE_FILE": "{what} deleted from “{name}”.",
    # Some of the chosen files came back between the showing and the deleting.
    # Shorter since Aufgabe 537 (E5).
    "ORPHANS_DELETED_PART": "Not everything deleted: some of the selected patches are found again.",
    # Every file chosen came back between the showing and the deleting
    # (Bericht 449, B.5, S5) - its entry stays.
    "ORPHANS_DELETED_NONE": "Nothing deleted: PatchHamster finds the selected patches again.",
    # The index was locked - a run from outside (g1patchhamster-index) is
    # writing it. For both ways of deleting for good.
    # Shorter since Aufgabe 537 (E5).
    "ORPHANS_LOCKED": "Nothing deleted – index locked. Please try again later.",
    "EMPTY_NO_FOLDERS_TITLE": "No folders yet",
    "EMPTY_NO_FOLDERS_TEXT": "This program reads patches from folders you choose "
        "yourself – an original archive, collections of your own, both or "
        "neither. No particular arrangement is assumed.",
    "EMPTY_NO_FOLDERS_ACTION": "Add a folder…",
    "EMPTY_NOTHING_READ_TITLE": "Nothing read yet",
    # The title in the mixed case - some read folders read, at least one not
    # yet (Aufgabe 418; Bericht 417, G.1 Frage 1, "b", Befund B61): "Nothing
    # read yet" was untrue there. As decided, with the German.
    "EMPTY_NOTHING_READ_MIXED_TITLE": "Not everything read yet",
    # Read folders only, and no "your own" (Aufgabe 406, B6 and B7). Without
    # the pointer to g1patchhamster-index, as the German one (Aufgabe 413;
    # Auftrag Abschnitt 213.6, Frage 2). Looked through in Aufgabe 470,
    # built in Aufgabe 471.
    "EMPTY_NOTHING_READ_TEXT": "{count} read folders are listed, but not read yet. "
        "“Refresh now” in the settings reads them.",
    "EMPTY_NOTHING_READ_TEXT_ONE": "1 read folder is listed, but not read yet. "
        "“Refresh now” in the settings reads it.",
    # Some read folders read, at least one not yet (Aufgabe 417; Bericht 416,
    # G.1 Frage 1, "b", Befund B56): {count} every listed read folder,
    # {unread} those not read yet. After the German; looked through in
    # Aufgabe 470, built in Aufgabe 471.
    "EMPTY_NOTHING_READ_MIXED_TEXT": "{count} read folders are listed; {unread} of them are not read yet. "
        "“Refresh now” in the settings reads them.",
    "EMPTY_NOTHING_READ_MIXED_TEXT_ONE": "{count} read folders are listed; 1 of them is not read yet. "
        "“Refresh now” in the settings reads it.",
    "EMPTY_NOTHING_READ_ACTION": "Open settings",
    # While the first read runs, instead of the invitation (B6; the text
    # as decided with G2-3, Aufgabe 407).
    "EMPTY_READING_TITLE": "Reading patches",
    "EMPTY_READING_TEXT": "PatchHamster is reading and categorising the read folders "
        "for the first time. The list appears once this is done – the line above "
        "shows the progress.",
    # Read, but no file readable - the model holds the readable rows only
    # (Aufgabe 409, G3-7, Befund B20; looked through in Aufgabe 470, built
    # in Aufgabe 471).
    "EMPTY_UNREADABLE_TITLE": "No readable patches",
    "EMPTY_UNREADABLE_TEXT": "{count} files have been read, but none of them is "
        "readable. The list shows readable patches only – more read folders can be "
        "added in the settings.",
    "EMPTY_UNREADABLE_TEXT_ONE": "1 file has been read, but it is not readable. The "
        "list shows readable patches only – more read folders can be added in the "
        "settings.",
    # Read, but the read folders hold no file - instead of the invitation,
    # which advised reading what had been read (Aufgabe 413, Befund B33;
    # looked through in Aufgabe 470, built in Aufgabe 471).
    "EMPTY_READ_EMPTY_TITLE": "No patches found",
    "EMPTY_READ_EMPTY_TEXT": "{count} read folders have been read, but they hold no "
        "patches. More read folders can be added in the settings.",
    "EMPTY_READ_EMPTY_TEXT_ONE": "1 read folder has been read, but it holds no "
        "patches. More read folders can be added in the settings.",
    # The list shows 0 rows although the index holds patches - "0 of N"
    # (Aufgabe 525, C5; Bericht 516, B-4 and C6). Drawn into the empty list,
    # not as an invitation: the list stays, only its rows are missing. The
    # first when the toggle "Show all patches" would list rows, the second
    # otherwise. {toggle} and {reset} are the wordings of the toggle and the
    # button (FILTER_SHOW_UNDETERMINED, FILTER_RESET). After Setzung S-6 in
    # Bericht 525, accepted; the second text after the Auftraggeber's
    # decision of 2026-10-23 (Aufgabe 526, B2). "Turn on", not "Tick":
    # "tick" is kept for the settings (tests/test_ui_selection_494.py).
    "EMPTY_FILTER_UNDETERMINED_TITLE": "Only patches without a category",
    "EMPTY_FILTER_UNDETERMINED_TEXT": "The matching patches have no category yet. "
        "Turn on “{toggle}” on the left to list them.",
    # Heading and sentence since Aufgabe 537 (E2), after the
    # Auftraggeber's German and the Auftraggeber's answer to F2.
    "EMPTY_FILTER_NONE_TITLE": "No matches",
    "EMPTY_FILTER_NONE_TEXT": "Choose less or change the search term – “{reset}” on the left resets filters and search.",
    # Since Aufgabe 500 after the Auftraggeber's German wording (decision of
    # 2026-10-20, Punkt 3); "Remove folder" until then. A proposal.
    "REMOVE_CONFIRM_TITLE": "Remove folder from the index",
    # The sentence about the user's assignments in both questions after
    # decisions N10 and N14 of 2026-10-13 (Aufgabe 447); "Your own
    # assignments (categories and tags set by hand) are kept and come back
    # when the folder is added to the list again." until then (Auftrag
    # Abschnitt 196.6 Nr. 13, Stufe 1).
    #
    # Since Aufgabe 451 the sentence is the placeholder {own}: what was
    # assigned by the user in the folder, with numbers, and that a tick
    # deletes it along with the entry (decisions of 2026-10-13/14 on
    # Bericht 449, Teil E, Fragen 5 to 9). `SettingsDialog` puts it
    # together from the keys REMOVE_CONFIRM_OWN*, with the empty line
    # before it; without anything assigned it is empty (Aufgabe 452, A.4).
    #
    # Since Aufgabe 500 one question for every read folder (decision of
    # 2026-10-20, Punkt 3): "This is the original archive." and "only by
    # hand" are gone, and REMOVE_CONFIRM_PROTECTED said the same - merged.
    # {listed} is one of the sentences REMOVE_CONFIRM_LISTED*. A proposal.
    "REMOVE_CONFIRM_TEXT": "Stop using “{label}” as a read folder?\n\n{listed} The folder can be added again as a read folder by hand later.{own}",
    # What PatchHamster no longer lists (Aufgabe 500, Punkt 2 (a)): with
    # "Hide duplicates" on the patches (groups), off the files - the rule of
    # Aufgabe 495. Without a number where it is not known, or 0.
    "REMOVE_CONFIRM_LISTED": "PatchHamster will no longer list the {n} patches from this folder.",
    "REMOVE_CONFIRM_LISTED_ONE": "PatchHamster will no longer list the 1 patch from this folder.",
    "REMOVE_CONFIRM_LISTED_FILES": "PatchHamster will no longer list the {n} files from this folder.",
    "REMOVE_CONFIRM_LISTED_FILES_ONE": "PatchHamster will no longer list the 1 file from this folder.",
    "REMOVE_CONFIRM_LISTED_UNCOUNTED": "PatchHamster will no longer list the patches from this folder.",
    # With "Hide duplicates" on only what is no longer listed: a patch with a
    # duplicate in another read folder stays (the Auftraggeber's answer in
    # the session of 2026-10-20). {kept} is REMOVE_CONFIRM_KEPT_ELSEWHERE*.
    # Proposals.
    "REMOVE_CONFIRM_LISTED_ONLY_HERE": "PatchHamster will no longer list the {n} patches that are in this folder only; {kept}.",
    "REMOVE_CONFIRM_LISTED_ONLY_HERE_ONE": "PatchHamster will no longer list the 1 patch that is in this folder only; {kept}.",
    "REMOVE_CONFIRM_KEPT_ELSEWHERE": "{kept} stay listed through duplicates in other read folders",
    "REMOVE_CONFIRM_KEPT_ELSEWHERE_ONE": "1 stays listed through a duplicate in another read folder",
    "REMOVE_CONFIRM_LISTED_ALL_KEPT": "The {n} patches from this folder stay listed through duplicates in other read folders.",
    "REMOVE_CONFIRM_LISTED_ALL_KEPT_ONE": "The 1 patch from this folder stays listed through a duplicate in another read folder.",
    "REMOVE_CONFIRM_YES": "Remove",
    "REMOVE_CONFIRM_NO": "Cancel",
    # What {own} says where something was assigned (Aufgabe 452, A.4 (b)):
    # {what} counted apart (COUNT_*), {copies} the copies in other folders
    # or nothing. {where} is the way through the menu, made of MENU_EDIT
    # and ORPHANS_MENU. Since Aufgabe 500 {what} counts different
    # categories, tags and authors, not assignments (Punkt 2 (b)), and
    # "are not deleted" stands for "are kept" (Punkt 3). Proposals.
    # Since Aufgabe 598 without the number of duplicates (decision F-2 of
    # 2026-10-31 on Bericht 597: what duplicates are belongs in the manual);
    # up to then {copies} after "yourself", ", also on {copies} duplicates" or
    # ", also on 1 duplicate". "can be deleted later" since Aufgabe 599
    # (decision F-1 of 2026-10-31 on Bericht 598), as for the removed ones;
    # up to then "can be removed later".
    "REMOVE_CONFIRM_OWN": "Here you assigned {what} yourself. They are not deleted and can be deleted later under “{where}”.",
    "REMOVE_CONFIRM_OWN_ONE_TAG": "Here you assigned {what} yourself. It is not deleted and can be deleted later under “{where}”.",
    "REMOVE_CONFIRM_OWN_ONE_CATEGORY": "Here you assigned {what} yourself. It is not deleted and can be deleted later under “{where}”.",
    # Aufgabe 464; looked through in Aufgabe 470, built in Aufgabe 471.
    "REMOVE_CONFIRM_OWN_ONE_AUTHOR": "Here you assigned {what} yourself. It is not deleted and can be deleted later under “{where}”.",
    # Since Aufgabe 599 {what} counts the authors with the categories and
    # tags: "Here you assigned 2 tags and 1 author yourself." (decision F-2 of
    # 2026-10-31 on Bericht 598). From Aufgabe 465 (B5 of Bericht 464) to 598
    # they stood after them in sentences of their own, "…, and {authors} here
    # only." (REMOVE_CONFIRM_OWN_AUTHORS_HERE and _ONE).
    # Removed automatic categories in the folder (Aufgabe 596, F-5 of Bericht
    # 595). {what} counts the different removed categories (COUNT_CATEGOR*).
    # Since Aufgabe 597 after decision E2 of 2026-10-31 (English a setting;
    # "deleted", not "removed", for what the list "without a patch" does).
    # Since Aufgabe 598 (F-2) without {copies}, and "They stay" / "It stays"
    # for "That stays", as the German.
    "REMOVE_CONFIRM_OWN_REJECTED": "Here {what} are removed. They stay saved and can be deleted later under “{where}”.",
    "REMOVE_CONFIRM_OWN_REJECTED_ONE": "Here {what} is removed. It stays saved and can be deleted later under “{where}”.",
    # What was assigned and removed categories in the same folder: one
    # sentence, as the German "Hier gibt es …" (Aufgabe 599, decision F-4 of
    # 2026-10-31 on Bericht 598; English a setting). {what} is put together
    # by `settings_dialog._mixed` from the parts below: categories alone by
    # hand "1 self-assigned and 3 removed categories"
    # (REMOVE_CONFIRM_MIXED_SHARED, {removed} is COUNT_REJECTED*), tags or
    # authors alone "2 self-assigned tags and 1 removed category". **From two
    # kinds by hand in brackets** (Aufgabe 604, decision E2/E3 of 2026-11-01
    # on Bericht 599; English a setting): "self-assigned items (1 category
    # and 2 tags) and 3 removed categories" (REMOVE_CONFIRM_MIXED_OWN, {own}
    # is COUNT_*). From 599 to 603 there every part with its word, "1
    # self-assigned category, 2 self-assigned tags and 3 removed categories"
    # (REMOVE_CONFIRM_MIXED_CATEGORY_ONE and _CATEGORIES, gone with 604).
    # "This folder has": the same for one and more. In Aufgabe 598 "Here you assigned {what}
    # yourself and removed {removed}. …" and with authors "…, and {authors}
    # here only, and removed …" (REMOVE_CONFIRM_OWN_AUTHORS_HERE_ALSO_REJECTED);
    # up to 597 two sentences.
    "REMOVE_CONFIRM_OWN_ALSO_REJECTED": "This folder has {what}. They stay saved and can be deleted later under “{where}”.",
    "REMOVE_CONFIRM_MIXED_SHARED": "{own} self-assigned and {removed}",
    "REMOVE_CONFIRM_MIXED_OWN": "self-assigned items ({own}) and {removed}",
    "REMOVE_CONFIRM_MIXED_TAG_ONE": "1 self-assigned tag",
    "REMOVE_CONFIRM_MIXED_TAGS": "{count} self-assigned tags",
    "REMOVE_CONFIRM_MIXED_AUTHOR_ONE": "1 self-assigned author",
    "REMOVE_CONFIRM_MIXED_AUTHORS": "{count} self-assigned authors",
    # Not known what was assigned in the folder (no index, index locked): no
    # tick.
    "REMOVE_CONFIRM_OWN_KEPT": "What you assigned yourself is not deleted.",
    # While the folders are being read: no tick, and the sentence says why.
    "REMOVE_CONFIRM_OWN_BUSY": "What you assigned yourself is not deleted; deleting it along with the folder is possible once the reading is done.",
    # The tick.
    "REMOVE_CONFIRM_ALSO": "Delete them right away as well. This cannot be undone.",
    # Also where removed categories are in the folder and no authors (Aufgabe
    # 598, decision F-5 of 2026-10-31); in 597 a tick of its own there,
    # "Delete them right away as well – the removed categories too, and on
    # the duplicates too. …" (REMOVE_CONFIRM_ALSO_COPIES_REJECTED).
    "REMOVE_CONFIRM_ALSO_COPIES": "Delete them right away as well – on the duplicates too. This cannot be undone.",
    # Aufgabe 465 (B5): the tick where copies and authors are in the folder
    # (up to Aufgabe 598 beside REMOVE_CONFIRM_OWN_AUTHORS_HERE) - an
    # author stands on no copy. Looked through in Aufgabe 470, built in Aufgabe 471.
    # Since Aufgabe 597 with "(removed ones too)" (decision E4 of 2026-10-31,
    # BF-3 of Bericht 596); up to then "– categories and tags on the
    # duplicates too."
    "REMOVE_CONFIRM_ALSO_COPIES_AUTHORS": "Delete them right away as well – categories (removed ones too) and tags on the duplicates too. This cannot be undone.",
    # The notice strip afterwards (Aufgabe 452, A.5): {what} counts what
    # went in the folder, the authors and the removed categories with it
    # (COUNT_*). Since Aufgabe 599 the only sentence, without duplicates and
    # without "here only" (decision F-3 of 2026-10-31 on Bericht 598); up to
    # then also "…, also on {copies} duplicates." / "…, also on 1
    # duplicate." and with authors "…, also on {copies} duplicates, and
    # {authors} here only." (REMOVE_ALSO_DELETED_COPIES*, since Aufgabe 466).
    # Since Aufgabe 604 {what} counts the different ones, as the question
    # does (decision E1 of 2026-11-01 on Bericht 599, F-1): "1 tag" for one
    # tag on two files, up to then the entries, "2 tags"; beside removed
    # categories it names what was assigned as the question does (E5, BF-2
    # of 599): "1 self-assigned and 2 removed categories", "self-assigned
    # items (1 category and 1 tag) and 1 removed category" (a setting), up
    # to then "1 category and 2 removed categories". The single tag and
    # author below as the German has them (nominative); in English the same.
    "REMOVE_ALSO_DELETED": "Folder “{label}”: {what} deleted.",
    "REMOVE_ALSO_DELETED_TAG_ONE": "1 self-assigned tag",
    "REMOVE_ALSO_DELETED_AUTHOR_ONE": "1 self-assigned author",
    "SETTINGS_FOLDERS_GROUP": "Folders",
    "SETTINGS_FOLDERS_SAFETY": 'Here you choose which folders PatchHamster reads patches from and which folders PatchHamster exports into. You can add up to 20 folders. PatchHamster only writes into folders chosen as an export target. There it places copies of the exported patches. If a file of the same name is already there, the copy is given a new name.',
    "SETTINGS_FOLDERS_EMPTY": "No folders yet. Choose the first one with “Add…”.",
    "SETTINGS_FOLDERS_ADD": "Add…",
    "SETTINGS_FOLDERS_EDIT": "Edit…",
    "SETTINGS_FOLDERS_REMOVE": "Remove",
    # Readable files of the folder, copies included - hence "files"
    # (Bericht 402, G.1 Frage 8; before: "patches").
    "SETTINGS_FOLDERS_COUNT": "{count} files",
    "SETTINGS_FOLDERS_COUNT_ONE": "1 file",
    # Only for a read folder no run has read - the same ground as the
    # invitation in the middle (Aufgabe 416; Bericht 415, G.1 Frage 1,
    # "a"). A plain export target says nothing.
    "SETTINGS_FOLDERS_COUNT_UNKNOWN": "not read yet",
    # Read, and no file in it (Aufgabe 416; "patches" as in "No patches
    # found" in the middle).
    "SETTINGS_FOLDERS_COUNT_READ_EMPTY": "read, no patches",
    # Read, but no file readable: every file of the folder in the index, as
    # "... files have been read, but none of them is readable" in the
    # middle (Aufgabe 416).
    "SETTINGS_FOLDERS_COUNT_UNREADABLE": "{count} files, none readable",
    "SETTINGS_FOLDERS_COUNT_UNREADABLE_ONE": "1 file, not readable",
    # Section "Folders", below the list (Auftrag 208.3, Frage 11, Teile 1
    # and 2: the source, without thanks; Aufgabe 401).
    "SETTINGS_REFERENCE_TABLE_NOTE": (
        "PatchHamster ships a reference table: it categorises patches whose content "
        "appears in two hand-sorted collections — even if those collections are not "
        "among your read folders. Source: CategoriesArchive (Kristof Middendorf, "
        "edited by Wout Blommers) and the collection by Tony Smyth, "
        "Nord Modular Classic Archive."
    ),
    "SETTINGS_ROLE_READ": "read",
    "SETTINGS_ROLE_WRITE": "export target",
    # After the Auftraggeber's German (Aufgabe 422, B.5). Looked through in
    # Aufgabe 470, built in Aufgabe 471.
    "SETTINGS_ROLE_DUPLICATES": (
        "Read folder and export target:\n"
        "An exported patch then exists twice – in its old place and here. "
        "After the next read it therefore counts as a duplicate."
    ),
    # Aufgabe 377, U2 - after the Auftraggeber's German:
    # "read" and "export", but not "checked at every start". Two lines
    # since Aufgabe 422 (B.5); the second after the Auftraggeber's German
    # of Aufgabe 424 (E8). The quote in it names box 3 by
    # what it has said since Aufgabe 429 (the Auftraggeber's decision of
    # 2026-10-10, Aufgabe 430, A2; the old caption until then). The first
    # line in the Auftraggeber's own English of 2026-10-10 (Aufgabe 430,
    # G1): "picked up" like the box, until then "is not checked at every
    # start". Looked through in Aufgabe 470, built in Aufgabe 471.
    "SETTINGS_ROLE_NOT_CHECKED": (
        "This folder is an export target, but new patches in it are not picked up at every start:\n"
        "To make sure exported patches show up here, choose “picked up at every start”."
    ),
    "SETTINGS_ROOT_TITLE": "Folder",
    "SETTINGS_ROOT_PATH": "Folder",
    # "Display name" for "Anzeigename", and the line below it ("What this
    # folder is called in filters and columns.") is gone (the
    # Auftraggeber's decision of 2026-09-23; built in Aufgabe 429, D4).
    # Proposed with Aufgabe 429, like every English text of that Aufgabe
    # below, and accepted by the Auftraggeber on 2026-10-10 - the German
    # ones are the Auftraggeber's wording. Looked through in Aufgabe 470, built in Aufgabe 471.
    "SETTINGS_ROOT_LABEL": "Display name",
    # Aufgabe 306 named PatchHamster as the one acting in every box.
    # Aufgabe 324 reworded boxes 2 and 3 at the Auftraggeber's request:
    # they now say what happens to the folder. Boxes 1 and 3 after the
    # Auftraggeber's German wording since Aufgabe 429 (D4). Box 1 is true
    # since the patches of a folder leave the index without the tick (D1) -
    # until then patches already read stayed visible (Bericht 324, B.1).
    "SETTINGS_ROOT_READ": "The patches from this folder are read in",
    "SETTINGS_ROOT_WRITE": "Exporting to this folder is allowed (export target)",
    "SETTINGS_ROOT_RESCAN": "New and changed patches in this folder are picked up at every start",
    # Aufgabe 429, D4. Under box 1, once "read" is taken away from an
    # entry that was read. The second sentence as in the question "Remove
    # folder" since Aufgabe 447 (decisions N10 and N14); "Your own
    # categories and tags are kept." until then. With the authors since
    # Aufgabe 464; until then "Categories and tags you assigned yourself are
    # not deleted." Looked through in Aufgabe 470, built in Aufgabe 471.
    "SETTINGS_ROOT_READ_OFF_HINT": (
        "Without this tick, the patches of this folder are removed from the list. "
        "Categories, tags and authors you assigned yourself are not deleted."
    ),
    # While neither "read" nor "export target" is chosen; "Apply" is
    # greyed out until then.
    "SETTINGS_ROOT_CHOOSE_ROLE": "Please choose what PatchHamster should do with this folder.",
    # Under the row with the folder (D3): which of the two collections
    # are recognised in it - by name or by their inner folders - and
    # where. {found} are the parts SETTINGS_ROOT_COLLECTION_AT joined
    # with ", "; {places} the places in SETTINGS_ROOT_COLLECTION_PLACE,
    # joined the same way (a collection that is there twice has two).
    "SETTINGS_ROOT_COLLECTIONS": "Collections found: {found}. Their folders determine the categories.",
    "SETTINGS_ROOT_COLLECTION_AT": "{name} (in {places})",
    "SETTINGS_ROOT_COLLECTION_PLACE": "“{place}”",
    # The chosen folder is itself the collection - there is no place in
    # it to name.
    "SETTINGS_ROOT_COLLECTION_HERE": "{name} (this folder)",
    "SETTINGS_ROOT_COLLECTIONS_NONE": (
        "No known collection was found in this folder. "
        "The patches are categorised by name and content."
    ),
    # While the folder is still being walked (Aufgabe 429, A.4). Like the
    # line about the collections only while "read" is ticked (Aufgabe 430,
    # A1).
    "SETTINGS_ROOT_COLLECTIONS_SEARCHING": "Looking for collections …",
    # Aufgabe 377, U1: the tooltip of the greyed-out box while
    # "reads" is not ticked. The usable box has none (the Auftraggeber's
    # decision of 2026-10-04, Aufgabe 378, K1). After the Auftraggeber's
    # German of Aufgabe 422 (B.5). Looked through in Aufgabe 470, built in
    # Aufgabe 471.
    "SETTINGS_ROOT_RESCAN_OFF_TOOLTIP": (
        "Only available when this folder is read:\n"
        "A folder that is not read is not checked either."
    ),
    "SETTINGS_ROOT_OK": "Apply",
    "SETTINGS_ROOT_CANCEL": "Cancel",
    "SETTINGS_ROOT_REFUSED": {
        "too_many_roots": "No more than {max} folders are managed.",
        "duplicate_label": "Another folder already has that name.",
        "reserved_label": "That name belongs to the archive.",
        "overlapping_roots": "That folder lies inside another one in the list – everything would be read twice.",
        "not_a_folder": "That folder does not exist.",
        "no_role": "A folder has to be read from or written to.",
        "inside_archive": "That folder lies inside the archive, or inside a folder PatchHamster reads from.",
        "inside_export": "That folder lies inside the export folder.",
        # Aufgabe 375, O2; Aufgabe 376, T1 - wording by the Berater,
        # following the German of the Auftraggeber. `entry_gone` in the
        # Auftraggeber's wording since Aufgabe 377, U4. Looked through in
        # Aufgabe 470, built in Aufgabe 471.
        "entry_gone": "This entry is no longer in the list. The change cannot be applied; “Add…” adds the folder again.",
        "entry_changed": "This entry has been changed in the meantime. Applying would overwrite that; please cancel and edit the entry again.",
        # Aufgabe 376, T1 - the same folder again; looked through in
        # Aufgabe 470, built in Aufgabe 471. "overlapping_roots" stays for
        # one inside another, or around one.
        "same_folder": "This folder is already in the list.",
    },
    "PORT_TITLE": "Port",
    # The Auftraggeber's wording (Aufgabe 510, B1; looked through on
    # 2026-10-21). The sentence about remembering the name is gone without
    # a replacement; the behaviour stays (Auftrag 126.6).
    "PORT_HINT": "Please choose a port.",
    "PORT_NONE": "This machine is offering no MIDI output at the moment. Plug the interface in and open this dialog again.",
    # The Auftraggeber's English (Aufgabe 425, T2): instead of PORT_NONE
    # when listing says `SequencerFull`.
    "PORT_ALSA_FULL": "The Linux MIDI system is fully occupied. Please restart PatchHamster.",
    # Aufgabe 581 (Auftraggeber, 2026-10-30): instead of PORT_NONE when
    # `import rtmidi` failed (`RtMidiMissing`). The Auftraggeber's proposal
    # with "and restart PatchHamster" shortened to "and open this dialog
    # again": the next listing imports again (Bericht 581, A.1).
    "PORT_NO_RTMIDI": "MIDI support is missing. Please install python-rtmidi and open this dialog again.",
    # Aufgabe 621 (decision 618 F-3 (a), Auftrag 244.7): instead of PORT_NO_RTMIDI
    # on the Mac and under Windows, where supriya-midi is missing; "and open this
    # dialog again" is gone.
    "PORT_NO_SUPRIYA": "MIDI support is missing. Please reinstall PatchHamster.",
    # The entry "Animatek NME" in the port dialog (Aufgabe 509, B2 and B3;
    # Bericht 505, D1 with its note: one entry and a port field). The last
    # sentence of the hint is the Berater's setting B9, for acceptance. The
    # two states in the Auftraggeber's wording (Aufgabe 510, B2; up to 509
    # "· answering" / "· not answering"). Since Aufgabe 539 without the
    # port field (PORT_NME_PORT_LABEL is gone), and the hint says "the
    # synth NME has connected" instead of "connected to this port".
    "PORT_NME_ENTRY": "Animatek NME",
    "PORT_NME_ANSWERS": "{entry} – ready",
    "PORT_NME_SILENT": "{entry} – not reachable",
    "PORT_NME_HINT": "3.0 patches only. NME loads the patch into the preview slot of the synth NME has connected, and sends it there. The patch in NME's preview slot is replaced – unsaved changes there are lost.",
    "PORT_OK": "Apply",
    "PORT_CANCEL": "Cancel",
    "SETTINGS_CHOOSE": "Choose…",
    "SETTINGS_CHOOSE_TITLE": "Choose the export target folder",
    "SETTINGS_LANGUAGE_GROUP": "Language",
    "SETTINGS_LANGUAGE_HINT": "Takes effect at once. Search, filters and the export selection are kept.",
    "SETTINGS_LANGUAGE_CHANGED": "Language changed.",
    "SETTINGS_LIST_GROUP": "List",
    "SETTINGS_HIDE_DUPLICATES_HINT": "Takes effect at once. Without the tick, every patch is in the list, duplicates too.",
    # "Tooltips anzeigen" below the language (Aufgabe 757; wording of the
    # HALT, section 5, F-4 (a); place: answer of 2026-11-28 (b), no frame).
    "SETTINGS_SHOW_TOOLTIPS": "Show tooltips",
    # In the frame "List" below the sentence on duplicates, without a
    # sentence of its own (Aufgabe 759, F-1 (a), F-2 (a)).
    "SETTINGS_HIDE_210": "Hide 2.10 patches",
    "SETTINGS_CLOSE": "Close",
    # Five whole lines rather than a stem with appended fragments: "Version
    # {commit}" plus a suffix per case would be shorter to write and
    # untranslatable into a language with different word order without
    # touching the code.
    # Since Aufgabe 663 (D-17, Auftrag 257.4): "Version" instead of "Build".
    "SETTINGS_BUILD": "Version {commit} · {date}",
    # Since Aufgabe 663 (D-17): "Version" instead of "Build".
    "SETTINGS_BUILD_MODIFIED": "Version {commit} · {date} · modified",
    # Since Aufgabe 663 (D-17): "Version" instead of "Build".
    "SETTINGS_BUILD_UNSURE": "Version {commit} · changes unknown",
    "SETTINGS_BUILD_INSTALLED": "Version {version}",
    "SETTINGS_BUILD_UNKNOWN": "Version unknown",
    # After the Auftraggeber's German (Aufgabe 422, B.5). Looked through in
    # Aufgabe 470, built in Aufgabe 471. Since Aufgabe 663 (D-17; wording of
    # the correction list, Baunotiz B): "version" instead of "build".
    "SETTINGS_BUILD_TOOLTIP": "The program’s version – please include it when reporting a problem.",

    "SETTINGS_OWN_REFRESH": "Refresh now",
    # After the Auftraggeber's German of Aufgabe 422 (B.5);
    # before, Aufgaben 409, 411 and 415. The name of the tick written out,
    # no quotes, as decided for this tooltip with F4 of Aufgabe 411 - by
    # what box 3 says since Aufgabe 429, "picked up", not "checked" (the
    # Auftraggeber's decision of 2026-10-10, Bericht 430, Frage 1).
    # Looked through in Aufgabe 470, built in Aufgabe 471.
    "SETTINGS_OWN_REFRESH_TOOLTIP": (
        "Reads the read folders again and re-categorises every patch.\n"
        "Folders not picked up at every start are only re-categorised – "
        "unless they are not read yet."
    ),
    "READ_REFRESHING": "Reading and categorising the read folders …",
    # The ordered end (Aufgabe 163). Only ever seen when the limit ran
    # out, which in ordinary use is never.
    "SHUTDOWN_STILL_RUNNING_TITLE": "Still finishing",
    "SHUTDOWN_WORK_RESCAN": "the re-reading of the folders",
    "SHUTDOWN_WORK_PREVIEW": "the preview",
    "SHUTDOWN_WORK_CONNECT": "the G1 connection",
    "SHUTDOWN_STILL_RUNNING": (
        "The window is closing now, but this is still running in the background: {what}.\n\n"
        "The program may take a moment longer to disappear. That is not a fault — something "
        "is being finished that cannot be cut short."
    ),

    "EXPORT_BUTTON": "Export selection",
    "EXPORT_BUTTON_COUNT": "Export selection ({count})",
    # Aufgabe 371, see texts_de.py. The context menu entry since Aufgabe
    # 373 (S3): the Berater's English for the Auftraggeber's German wording;
    # looked through in Aufgabe 470, built in Aufgabe 471.
    "VIEW_RESET_WIDTHS": "Reset panel and column widths",
    "CATEGORIES_HIDDEN_TOOLTIP": "Not shown: {chips}",
    # The tooltip of the pencil button, Aufgabe 611 (H-9 (a)), see texts_de.py.
    "CATEGORIES_EDIT_TOOLTIP": "Edit categories (also double-click or F2)",
    # Singular and plural as two texts (Aufgabe 471; Bericht 470, H-1,
    # Frage 5; "1 visible rows ticked" until then). The singular follows
    # the plural word for word. "selected" rather than "ticked" since
    # Aufgabe 494 (N-1, N-7).
    "EXPORT_SELECTED_ALL_ONE": "1 visible row selected.",
    "EXPORT_SELECTED_ALL": "{count} visible rows selected.",
    # Singular and plural as two texts, as for EDIT_ADDED_ONE and
    # SETTINGS_FOLDERS_COUNT_ONE (Aufgabe 378, K2; before: "1 patches").
    # Since Aufgabe 537 (E3) the folder's name in quotes instead of the
    # whole path.
    "EXPORT_DONE_ONE": "1 patch copied to “{folder}”.",
    "EXPORT_DONE": "{count} patches copied to “{folder}”.",
    # Aufgabe 377, U3 - after the Auftraggeber's German; looked through in
    # Aufgabe 470, built in Aufgabe 471.
    # Shorter since Aufgabe 537 (E5). Both sentences.
    "EXPORT_DONE_DUPLICATES": "{count} duplicate(s) skipped.",
    "EXPORT_DONE_RENAMED": "{count} renamed (name already taken).",
    "EXPORT_FAILED": "{count} file(s) could not be copied: {reason}",
    # Singular since Aufgabe 576 (A21).
    "EXPORT_FAILED_ONE": "1 file could not be copied: {reason}",
    "EXPORT_NOTHING": 'Nothing selected – nothing was copied.',
    # Shorter since Aufgabe 537 (E5).
    "EXPORT_INTO_ARCHIVE": (
        "Nothing was copied – the target folder is inside the archive. Please choose a different folder in the settings."
    ),

    "EXPORT_TARGET_TITLE": "Choose export target",
    "EXPORT_TARGET_HINT": "Which folder should the selected patches be copied into?",
    "EXPORT_TARGET_OK": "Export",
    "EXPORT_TARGET_CANCEL": "Cancel",
    # Without an export target (A9, Schritt 3); accepted by the
    # Auftraggeber on 2026-09-27 (Bericht 340, A.5).
    "EXPORT_NO_TARGET_TITLE": "No export target",
    "EXPORT_NO_TARGET_HINT": "No export target has been set yet. Please choose a folder – it will be added to the folder list as an export target.",
    "EXPORT_NO_TARGET_OK": "Continue",
    "EXPORT_NO_TARGET_CANCEL": "Cancel",
    "EXPORT_TARGET_REFUSED_TITLE": "Folder cannot be used",
    "EXPORT_TARGET_REFUSED": {
        "inside_protected": "Nothing is written into that folder – it lies inside the archive, or inside a folder PatchHamster reads from. Please choose a folder outside it.",
        "overlapping_roots": "That folder contains a folder of the list, or lies inside one. Please choose a folder outside it.",
        "not_a_folder": "That folder is no longer there.",
        "not_writable": "PatchHamster is not allowed to write into that folder. Please choose another one.",
        "too_many_roots": "The folder list is full ({max} folders). Please remove one in the settings.",
    },
    "EXPORT_TARGET_ALSO_READ_TITLE": "Folder already in the list",
    "EXPORT_TARGET_ALSO_READ": "That folder is already in the folder list and is listed. Should it also become an export target? Exported patches could then be read back in from it and count as duplicates.",
    "EXPORT_TARGET_ALSO_READ_OK": "Make it an export target",
    "EXPORT_TARGET_ALSO_READ_CANCEL": "Cancel",

    # A start beside a run from outside (Aufgabe 458; decision F1 (a) of
    # 2026-10-14 on Bericht 457): cli/gui.py shows it in a dialog and ends
    # without a window. The English of Aufgabe 458 after the German, looked
    # through in Aufgabe 470, built in Aufgabe 471.
    "START_INDEX_LOCKED": "The index is currently being written by another program. Please start again later.",

    # Creating and restoring a backup (Aufgabe 575, E1 to E22 of Bericht
    # 574, Teil E). The German wordings of the Auftraggeber of 2026-10-29
    # after the HALT of 575, in the same style: one statement, one or two
    # sentences, nothing technical. Put together in ui/backup_flow.py.
    # BACKUP_DATE is a strftime pattern of digits only: month names would
    # come from the language of the system, not from this table.
    "BACKUP_READING_TIP": "Possible once the read folders are updated.",
    "BACKUP_FILTER": "PatchHamster backup (*.zip)",
    "BACKUP_SIZE": "{mb} MB",
    "BACKUP_SIZE_KB": "{kb} KB",
    "BACKUP_DECIMAL_SEPARATOR": ".",
    "BACKUP_DATE": "%Y-%m-%d, %H:%M",
    "BACKUP_FOLDER_LINE": "• {folder}",
    "BACKUP_SYSTEM_SAID": "The system said: {detail}",
    "BACKUP_AS_BEFORE": "Everything is as before.",
    "BACKUP_CREATE_TITLE": "Create backup",
    "BACKUP_CREATED_TITLE": "Backup created",
    "BACKUP_CREATED_TEXT": "Backup saved ({size}).",
    "BACKUP_CREATED_INFO": "{path}\n\nSaved are the index, the settings and the archive location, not the patches themselves.",
    "BACKUP_CREATED_INFO_NO_ARCHIVE": "{path}\n\nSaved are the index and the settings, not the patches themselves.",
    "BACKUP_CREATE_BUSY": "Backup not created: the index is being used by another program right now.",
    "BACKUP_TRY_LATER": "Please try again later.",
    "BACKUP_CREATE_SPACE": "Backup not created: not enough space in “{folder}” ({needed} needed, {free} free).",
    "BACKUP_CREATE_SPACE_RAN_OUT": "Backup not created: the space ran out while writing.",
    "BACKUP_CREATE_FAILED": "Backup not created.",
    "BACKUP_CREATE_PROTECTED": "PatchHamster does not save into this folder, because it is read in.",
    "BACKUP_CREATE_PROTECTED_INFO": "Please choose another folder.",
    "BACKUP_RESTORE_TITLE": "Restore backup",
    "BACKUP_NOT_A_BACKUP": "“{name}” is not a PatchHamster backup.",
    "BACKUP_DAMAGED": "“{name}” is damaged and cannot be restored.",
    "BACKUP_NEWER": "“{name}” comes from a newer version of PatchHamster.",
    "BACKUP_NEWER_INFO": "Please update PatchHamster first.",
    "BACKUP_RESTORE_SPACE": "Not enough space to restore ({needed} needed, {free} free).",
    "BACKUP_RESTORE_FAILED": "Restoring is not possible.",
    "BACKUP_CONFIRM_TEXT": "Restore the backup of {date}?",
    "BACKUP_CONFIRM_INFO": "It replaces the index, the settings and the archive location. The current state is backed up first. PatchHamster then quits; the backup is restored at the next start.",
    "BACKUP_CONFIRM_INFO_NO_ARCHIVE": "It replaces the index and the settings. The current state is backed up first. PatchHamster then quits; the backup is restored at the next start.",
    "BACKUP_CONFIRM_MISSING": "{missing} of {total} read folders do not exist here:\n{folders}\nPlease choose them again in the settings afterwards.",
    # Singular since Aufgabe 576 (GZ-1 of Bericht 575): the one read folder missing.
    "BACKUP_CONFIRM_MISSING_ONE": "1 of 1 read folder does not exist here:\n{folders}\nPlease choose it again in the settings afterwards.",
    "BACKUP_CONFIRM_YES": "Restore",
    "BACKUP_CONFIRM_NO": "Cancel",
    "BACKUP_PREPARED_TITLE": "Backup scheduled",
    "BACKUP_PREPARED_TEXT": "The backup will be restored at the next start.",
    "BACKUP_PREPARED_INFO": "PatchHamster quits now.",
    "BACKUP_PREPARED_QUIT": "Quit",
    "BACKUP_PENDING_TEXT": "The backup of {date} is scheduled.",
    "BACKUP_PENDING_UNMARK": "Unschedule",
    "BACKUP_PENDING_OTHER": "Choose another backup…",
    "BACKUP_UNMARKED": "Backup unscheduled.",
    "BACKUP_RESTORED_TITLE": "Backup restored",
    "BACKUP_RESTORED_TEXT": "Backup of {date} restored.",
    "BACKUP_RESTORED_TEXT_UNDATED": "The scheduled backup has been restored.",
    "BACKUP_RESTORED_BEFORE": "The previous state is backed up in: {folder}",
    # Since Aufgabe 663 (661 F-1 (a), wording of the Beraterchat of
    # 2026-11-10) after the list of folders: what comes back once they are
    # chosen again, and what not to delete until then; the menu name as
    # ORPHANS_MENU without the &. Up to 662 it said the user's own
    # assignments come back - an author set by hand does not come back at a
    # new place (Bericht 661, B-3).
    "BACKUP_RESTORED_MISSING": "{missing} of {total} read folders do not exist here:\n{folders}\nPlease choose the read folders again. Your categories and tags will then be back. Until then, please do not delete anything under “Assignments without a patch…”.",
    # Singular since Aufgabe 576 (GZ-1 of Bericht 575). Since Aufgabe 663
    # (661 F-1 (a)) the same sentence after the list as the plural.
    "BACKUP_RESTORED_MISSING_ONE": "1 of 1 read folder does not exist here:\n{folders}\nPlease choose the read folders again. Your categories and tags will then be back. Until then, please do not delete anything under “Assignments without a patch…”.",
    "BACKUP_ARCHIVE_MISSING": "The archive location “{folder}” does not exist here.",
    "BACKUP_RESTORED_SETTINGS": "Open settings",
    "BACKUP_NOT_RESTORED_TITLE": "Backup not restored",
    "BACKUP_STILL_PENDING_TEXT": "Backup of {date} not restored; it stays scheduled.",
    "BACKUP_STILL_PENDING_TEXT_UNDATED": "The scheduled backup was not restored; it stays scheduled.",
    "BACKUP_STILL_PENDING_BUSY": "The index was busy.",
    "BACKUP_STILL_PENDING_SPACE": "Not enough space in “{folder}”.",
    "BACKUP_STILL_PENDING_AGAIN": "The next start tries again.",
    "BACKUP_EXCHANGE_FAILED_TEXT": "The backup of {date} could not be restored.",
    "BACKUP_EXCHANGE_FAILED_TEXT_UNDATED": "The scheduled backup could not be restored.",
    "BACKUP_ROLLED_BACK_TEXT": "An earlier restore was interrupted.",
    "BACKUP_STAGED_DAMAGED": "The scheduled backup is damaged and was not restored.",
    "BACKUP_STAGED_NEWER": "The scheduled backup comes from a newer version and was not restored.",

    # An index of a newer program version at the start (Aufgabe 575, E23;
    # Befund B-d of Bericht 574): cli/gui.py shows it instead of a
    # traceback and ends without a window; the versions go to stderr only.
    "START_INDEX_TOO_NEW": "This index comes from a newer version of PatchHamster and cannot be opened here.",
    "START_INDEX_TOO_NEW_INFO": "Please update PatchHamster or restore a backup that fits.",

    "YES": "yes",
    "NO": "no",
}
