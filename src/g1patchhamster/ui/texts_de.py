"""German interface text.

One dict, keyed by the same names the code has always used - `texts.py`
serves them through a module __getattr__, so every one of the 142 call
sites reads `texts.FILTER_TAGS` exactly as before and gets whatever
language is active.

Adding a language means adding a file like this one and one line in
`texts.py`. A test insists that every key here exists there too, and that
every format placeholder matches: a missing key would raise at the moment
someone switches, which is the worst possible time to find out.
"""

from __future__ import annotations

from g1patchhamster import provenance

TEXTS = {
    "WINDOW_TITLE": 'PatchHamster G1 — Patch-Verwaltung für Nord Modular G1',
    "HEADER_BRAND": 'PatchHamster G1',
    # Die Kopfzeile zeigt den Namen in zwei Teilen, hell und kräftig der Name,
    # grau und leichter der Zusatz (Variante D, Entscheid des Auftraggebers vom
    # 2026-10-23; Aufgabe 525, C1). Zusammen mit einem Leerzeichen genau
    # HEADER_BRAND - tests/test_texts.py hält das fest.
    "HEADER_BRAND_NAME": 'PatchHamster',
    "HEADER_BRAND_SUFFIX": 'G1',
    "COL_SELECT": '',
    "COL_NAME": 'Name',
    "COL_AUTHOR": 'Autor',
    "COL_CATEGORIES": 'Kategorien',
    "COL_FORMAT": 'Format',
    # „Tag“ gross seit Aufgabe 422 (B.5); getippt wirkt es wie „tag:“, die
    # Suche vergleicht den Vorsatz ohne Gross- und Kleinschreibung
    # (data.split_query).
    "FILTER_SEARCH_PLACEHOLDER": 'Name, Autor oder Tag:…',
    # Wortlaut des Auftraggebers (Aufgabe 422, B.5); „tag:“ bleibt drin, weil
    # die Suche es kennt (data.TAG_PREFIX).
    "FILTER_SEARCH_TOOLTIP": ('Sucht in Dateiname und Autor.\n'
                              'autor:… nur im Autor · modul:… nur in den Modulen · tag:… nur in den Tags\n'
                              'Kombinierbar, z. B. „modul:Vocoder bass“'),
    # Diese drei ohne den Hinweis auf g1patchhamster-index (Aufgabe 414;
    # Bericht 413, G.1 Frage 7: „alles ohne“) und ohne Satz an seiner Stelle:
    # „Jetzt aktualisieren“ holt es nur teilweise nach (Bericht 414, A.3).
    "SEARCH_NO_MODULE_INDEX": 'Modulnamen sind in diesem Index noch nicht enthalten.',
    "FILTER_CATEGORIES": 'Kategorien',
    # Die letzte Zeile jeder rechten Spalte des Spalten-Browsers (Auftrag
    # Abschnitt 198.3 N6): Patches der Oberkategorie, die in ihr keinen
    # Begriff tragen. Wortlaut aus dem Auftrag; der englische ist ein
    # Vorschlag aus Aufgabe 434.
    "BROWSER_NO_TERM": 'ohne Begriff',
    # In der leeren Begriffsspalte, solange links nichts gewählt ist
    # (Entscheid E-9 vom 2026-10-28, Aufgabe 569; Bericht 568, C1).
    "BROWSER_TERMS_HINT": 'Links eine Kategorie wählen, um ihre Begriffe zu sehen.',
    # Dort, wenn links „ohne Kategorie“ gewählt ist (Entscheid F-2 vom
    # 2026-10-28 zu Bericht 569, Wortlaut des Auftraggebers; 568 F-8).
    "BROWSER_UNDETERMINED_HINT": 'Noch nicht eingeordnet. Doppelklick oder F2 in der Liste ordnet eine Kategorie zu.',
    # Zweite Zeile im Tooltip einer Feinbegriff-Zeile, deren Wort zugleich
    # ein Tag ist (Entscheid vom 2026-10-10 zu Bericht 432, Frage 3 (c):
    # sinngemäss „auch als Tag #bright“). Beide Wortlaute sind Vorschläge
    # aus Aufgabe 434. `tag`, `tags` und `last` kommen mit dem #.
    "BROWSER_ALSO_TAG": 'auch als Tag {tag}',
    "BROWSER_ALSO_TAGS": 'auch als Tags {tags} und {last}',
    # Tooltip einer Zeile der linken Liste, deren Schlüssel nicht ihr Name
    # ist (Aufgabe 534, P6, Wortlaut des Auftraggebers): „Other“ steht für
    # den Archivordner Synth, „Instrumente“ für EmulationsOfInstruments.
    # Bis 533 nannte der Tooltip den Schlüssel allein (Bericht 533, B-5).
    "BROWSER_ARCHIVE_FOLDER": 'Archivordner: {folder}',
    # Letzte Zeile im Tooltip jeder wählbaren Zeile der rechten Liste
    # (Aufgabe 534, P7, Wortlaut des Auftraggebers): was ein Klick und was
    # Strg+Klick tut (Aufgabe 532).
    "BROWSER_CLICK_HINT": 'Klick: nur dieser Begriff · Strg+Klick: dazunehmen',
    # Titel des Rahmens mit den drei Stufen. Bis Aufgabe 442 „Konfidenz“;
    # Entscheid des Auftraggebers vom 2026-10-12 (E3). Die Stufen heissen
    # weiter „hoch“, „mittel“, „niedrig“; englisch bleibt „Confidence“.
    "FILTER_CONFIDENCE": 'Zuverlässigkeit',
    "FILTER_SOURCE": 'Quelle',
    # Die Aufklappzeile im Rahmen „Quelle“ (Aufgabe 443, E2). Sie sagt,
    # was die Einträge darunter sind - die Leseordner (index/roots.py,
    # Root: „label becomes the collection value in the index“) - und wie
    # viele gewählt sind, und nicht noch einmal „Quelle“: das ist der
    # Titel des Rahmens. Entscheid des Auftraggebers vom 2026-10-12 (E5);
    # bis Aufgabe 443 „alle {total}“ und „{shown} von {total}“.
    "FILTER_SOURCE_ALL": 'Leseordner ({total})',
    "FILTER_SOURCE_SOME": 'Leseordner ({shown} von {total})',
    "FILTER_RESET": 'Filter zurücksetzen',
    # Das Häkchen unter dem Spalten-Browser, bei der Zeile „ohne Kategorie“
    # (Auftrag Abschnitt 202.2 (7)): es nimmt die Patches ohne Kategorie
    # ZUSÄTZLICH auf, die Zeile zeigt NUR sie. Wortlaut: Vorschlag des
    # Beraters aus 202.2 (7), vorgelegt mit Aufgabe 435; bis Aufgabe 434
    # „Nicht kategorisierte anzeigen“, bis Aufgabe 446 „Patches ohne
    # Kategorie mitanzeigen“. Seit Aufgabe 447 im Wortlaut des Auftraggebers
    # (Entscheid N13 vom 2026-10-13).
    # Since Aufgabe 490 in the words of decision (18) of 2026-10-17 (after
    # the Sichtprüfung of I1); until then "Auch Patches ohne Kategorie
    # zeigen". It wraps where the panel is too narrow for one line. Since
    # Aufgabe 498 in the words the Auftraggeber gave on 2026-10-19 (B3 (2));
    # in 490 to 497 „Ohne Wahl alle Patches zeigen (auch die ohne Kategorie)“.
    "FILTER_SHOW_UNDETERMINED": 'Alle Patches anzeigen (auch die ohne Kategorie)',
    "CONFIDENCE_LABELS": {
        provenance.CONFIDENCE_HIGH: 'hoch',
        provenance.CONFIDENCE_MEDIUM: 'mittel',
        provenance.CONFIDENCE_LOW: 'niedrig',
    },
    "PROVENANCE_LABELS": {
        provenance.PRESORTED_CATEGORIES_ARCHIVE: 'vorsortiert (CategoriesArchive)',
        provenance.PRESORTED_TONY_SMYTH: 'vorsortiert (Tony Smyth)',
        provenance.HASH_BOTH_TREES: 'Hash-Treffer, beide Bäume',
        provenance.HASH_ONE_TREE: 'Hash-Treffer, ein Baum',
        provenance.HASH_TRANSFER: 'Hash-Treffer',
        provenance.HASH_REFERENCE: 'Referenztabelle',
        provenance.REFERENCE_TAG: 'Referenztabelle (Ordner-Tag)',
        provenance.HEURISTIC_FILENAME: 'Heuristik Dateiname',
        provenance.HEURISTIC_MODULES: 'Heuristik Modul-Signatur',
        provenance.FOLDER_NAME: 'Ordnername (vorsortiert)',
        # „selbst zugeordnet“ (Entscheid N3 vom 2026-10-13, Aufgabe 447): ein
        # Wort für eine Sache - die Überschrift heisst „Selbst zuordnen“, der
        # Streifen „… selbst zugeordnet“. Bis Aufgabe 444 „manuell“, in den
        # Aufgaben 445 und 446 „von Hand“ (Entscheid W1 vom 2026-10-12).
        provenance.MANUAL: 'selbst zugeordnet',
    },
    "UNDETERMINED_LABEL": 'ohne Kategorie',
    # The heading of a group of the left list (categorize/begriffe.GROUPS;
    # Aufgabe 533, E1): no Oberkategorie, takes no click. "Synth" in both
    # languages - the word the Auftraggeber chose.
    "GROUP_LABELS": {
        'Synth': 'Synth',
    },
    "OBERKATEGORIE_LABELS": {
        'EmulationsOfInstruments': 'Instrumente',
        # Shown as "Other" in both languages since Aufgabe 533 (E1): the key
        # stays the archive's folder name, the heading of its group is "Synth"
        # (GROUP_LABELS).
        'Synth': 'Other',
        # The key of the user's own categories (categorize/begriffe.MYPATCHES;
        # decisions (1) and (9) of 2026-10-17 on Bericht 488, Aufgabe 489).
        'MyPatches': 'Eigene Kategorien',
    },
    "COLLECTION_LABELS": {
        'own_patches': 'Eigene Patches',
    },
    "FILTER_TAGS": 'Tags',
    "FILTER_FEATURES": 'Merkmale',
    "FILTER_LEGEND": 'Module',
    "FILTER_FEATURES_MISSING": 'Der Index ist leer. In den Einstellungen einen Ordner hinzufügen und „Jetzt aktualisieren“ drücken.',
    # Während des ersten Einlesens (Aufgabe 406, B6) und solange
    # Leseordner eingetragen sind und noch nichts eingelesen ist (Aufgabe
    # 407, G2-6). Wortlaut mit G2-3 entschieden.
    "FILTER_FEATURES_READING": 'Die Merkmale erscheinen, sobald die Patches eingelesen sind.',
    # Eingelesen, aber keine Datei lesbar (Aufgabe 409, G3-7; Vorschlag).
    "FILTER_FEATURES_UNREADABLE": 'Keine Merkmale: keine der eingelesenen Dateien ist lesbar.',
    # Eingelesen, aber die Leseordner enthalten keine Datei (Aufgabe 413,
    # B33; Vorschlag).
    "FILTER_FEATURES_READ_EMPTY": 'Keine Merkmale: eingelesen, aber keine Patches gefunden.',
    "FEATURE_LABELS": {
        'filter': 'Filtermodul',
        'mono': 'monophon',
        'sequencer': 'Sequencer/Clock',
        'standalone': 'läuft selbständig',
        'audio_in': 'Audio-Eingang',
        'pure_effect': 'reiner Effekt-Patch',
        # Seit Aufgabe 591 (S-3, Entscheid F-4 vom 2026-10-30): der Patch hat
        # ein Modul der G1-Mods-Schicht. Die Pille nur, wo ein Patch es trägt (F-3).
        'g1mods': 'braucht G1-Mods',
    },
    "MODULE_CLASS_LABELS": {
        'oscillator': 'Oszillator',
        'filter': 'Filter',
        'envelope': 'Hüllkurve',
        'lfo': 'LFO/Mod',
        'effect': 'Effekt',
        'sequencer': 'Sequencer/Clock',
        'utility': 'Utility',
        'unknown': 'unbekannt',
    },
    # Aufgabe 542 (E4): am Ende des Tooltips von Sequencer/Clock - die vier
    # Clock-Module, die classes.py aus den Gruppen LFO und Logic holt.
    "LEGEND_CLOCK_MODULES": 'Clock-Module',
    # „ausgewählt" hiess hier „angeklickt" und beim Export-Knopf
    # „angehakt" - zwei Sachen, ein Wort, und der Benutzer las einen
    # Widerspruch (Aufgabe 54). „Auswahl" gehört jetzt allein dem Export;
    # dieser Text sagt stattdessen, was zu tun ist. Seit Aufgabe 494 heissen
    # die Häkchen der Liste selbst „ausgewählt“ (Entscheid vom 2026-10-18,
    # N-1): sie sind die Auswahl, die „Auswahl exportieren“ kopiert. Der
    # angeklickte Patch heisst in keinem Text so - Aufgabe 569 hatte das Wort
    # zurückgebracht („Kein Patch angeklickt“, „den angeklickten in der
    # Liste“, „Einen Patch anklicken …“); seit Aufgabe 570 (B4) wieder in
    # keinem.
    #
    # Ohne angezeigten Patch steht seit Aufgabe 570 (B7) unter dem Block
    # nichts: kein Name, kein Satz, keine Reiter, auch bei einer Auswahl
    # nicht. Bis dahin DETAIL_NO_PATCH, DETAIL_NO_PATCH_BODY und
    # DETAIL_CHECKED_* (Aufgabe 569, E-8).
    "HELD_MORE": '+ {count} weitere ausgewählt',
    "HELD_TOOLTIP": 'Ausgewählt – bleibt sichtbar, obwohl der Patch nicht zum aktuellen Filter passt.',
    # Eine Zeile, die nach dem Zuordnen in „ohne Kategorie“ stehen bleibt
    # (Aufgabe 567, F-5): Randbalken wie die festgehaltenen und dieser
    # Tooltip (Aufgabe 570, B14; 567 F-3 Variante c, Wortlaut des
    # Auftraggebers).
    "KEPT_TOOLTIP": 'Passt nicht mehr zum Filter – verschwindet beim nächsten Filterwechsel.',
    "DETAIL_HEADING_TAGS": 'Tags',
    "DETAIL_TAB_STRUCTURE": 'Aufbau',
    "DETAIL_TAB_BEHAVIOUR": 'Verhalten',
    "DETAIL_TAB_FILE": 'Datei',
    "DETAIL_MODULES_LIST": 'Module',
    "DETAIL_UNKNOWN_MODULE_TYPE": 'Unbekannt (Typ {type_id})',
    # Ein Modul der G1-Mods-Schicht (Aufgabe 591, S-1, Entscheid F-8 vom
    # 2026-10-30): nur der Name, nach derselben Regel wie bei Clavias Modulen.
    "DETAIL_MODS_MODULE": '{name} (G1-Mods)',
    "DETAIL_MODULE_TYPES_MORE": '… und {n} weitere',
    "DETAIL_NO_TAGS": 'keine',
    "DETAIL_FORMAT": 'Format',
    "DETAIL_AUTHOR": 'Autor',
    # „Duplikat“ statt „Kopie“ seit Aufgabe 499 (G-1, W4; ebenso in den
    # Texten der Liste „Zuordnungen ohne Patch“ und von „Ordner entfernen“).
    "DETAIL_AUTHOR_INFERRED": 'aus einem Duplikat',
    # Der Kasten mit dem selbst zugeordneten Autor unter den Tags, nur wo es
    # einen gibt (Aufgabe 464, H4; Setzung zur Abnahme). Seine zweite Zeile
    # ist DETAIL_MANUAL_MARKER „selbst zugeordnet“.
    "DETAIL_HEADING_AUTHOR": 'Autor',
    # Im Reiter „Datei“: der Leseordner, aus dem die Datei stammt - das Wort
    # der Leiste links („Leseordner (3)“). Bis Aufgabe 447 „Sammlung“
    # (Entscheid P3 vom 2026-10-13, Aufgabe 448).
    "DETAIL_COLLECTION": 'Leseordner',
    "DETAIL_MODULES": 'Module',
    "DETAIL_CABLES": 'Kabel',
    "DETAIL_VOICES": 'Stimmen',
    "DETAIL_AREA_SPLIT": '{poly} in der Stimme, {common} gemeinsam',
    "DETAIL_SIGNAL_OTHER": 'sonstige',
    "SIGNAL_LABELS": {
        'audio': 'Audio',
        'control': 'Steuerung',
        'logic': 'Logik',
        'master-slave': 'Master/Slave',
    },
    "DETAIL_STANDALONE": 'läuft selbständig',
    "DETAIL_PURE_EFFECT": 'reiner Effekt-Patch',
    "DETAIL_POLYPHONIC": 'polyphon',
    "DETAIL_HAS_AUDIO_IN": 'Audio-Eingang',
    # Seit Aufgabe 591 (S-2, F-8): eine Zeile im Reiter „Verhalten“, nur bei
    # Patches mit Modulen der G1-Mods-Schicht. Die Einzahl ist eine Setzung.
    "DETAIL_G1MODS": 'G1-Mods',
    "DETAIL_G1MODS_YES": 'ja ({n} Module)',
    "DETAIL_G1MODS_YES_ONE": 'ja (1 Modul)',
    "DETAIL_AUDIO_OUT": 'Audio-Ausgang',
    "DETAIL_AUDIO_OUT_JOIN": ' + ',
    "DETAIL_AUDIO_OUT_NONE": 'kein Output-Modul',
    # Unter dem gestrichelten Kasten „ohne Kategorie“ (Entscheid E-6 vom
    # 2026-10-28, Aufgabe 569): wie man zuordnet. Bis Aufgabe 568 „Patch ohne
    # Kategorie – kann selbst zugeordnet werden.“ (DETAIL_UNDETERMINED_EXPLANATION,
    # Entscheid N8 vom 2026-10-13).
    # Zwischen „ordnet“ und „zu“ ein geschütztes Leerzeichen (U+00A0), damit
    # „zu“ nie allein auf einer Zeile steht (Aufgabe 576; G-1 aus Bericht 572).
    "DETAIL_UNDETERMINED_HINT": 'Doppelklick oder F2 in der Liste ordnet\u00a0zu',
    # Gleich der Herkunft oben (PROVENANCE_LABELS): der Zusatz darf sie
    # nicht wiederholen (ui/detail.py, _provenance).
    "DETAIL_MANUAL_MARKER": 'selbst zugeordnet',
    # Dritte Zeile im Kasten einer automatischen Zuordnung, der eine
    # Zuordnung des Benutzers derselben Oberkategorie vorgeht (Auftrag
    # Abschnitt 202.2 (14); Entscheid F3 (b) zu Bericht 438). Wortlaut des
    # Auftraggebers (Entscheid N6 vom 2026-10-13); im Code und im Auftrag
    # heisst die Regel weiter „verdeckt“.
    "DETAIL_HIDDEN_BY_HAND": 'ersetzt durch die selbst zugeordnete Kategorie',
    # Neben dem gedämpften Kasten einer entfernten automatischen Kategorie,
    # vor ihrer Herkunft (Aufgabe 597, S3 aus Bericht 595; das Wort nach
    # Entscheid E1 vom 2026-10-31, im Code heisst sie weiter „rejected“).
    "DETAIL_REJECTED": 'entfernt',
    # Der Tooltip eines Kastens einer Kategorie (Aufgabe 569, E-6): die
    # Zuverlässigkeit, die im Kasten als drei Punkte steht, und die Herkunft,
    # die daneben steht (Auftrag 14.3) - {level} aus CONFIDENCE_LABELS,
    # {source} aus PROVENANCE_LABELS. Eine eigene Kategorie hat keine
    # Zuverlässigkeit (Entscheid (11) vom 2026-10-17). Wortlaute der Vorlage.
    "DETAIL_CHIP_TOOLTIP": 'Zuverlässigkeit {level}\nHerkunft: {source}',
    "DETAIL_CHIP_TOOLTIP_OWN": 'Herkunft: {source}',
    "DETAIL_UNKNOWN_VALUE": 'unbekannt',
    "DETAIL_PARSE_ERROR": 'Datei konnte nicht gelesen werden',
    "DETAIL_COPY_PATH": 'Pfad kopieren',
    "DETAIL_OPEN_FOLDER": 'Ordner öffnen',
    "DETAIL_PATH_COPIED": 'Pfad kopiert.',
    # Die Meldungen beim Einlesen (Aufgabe 404): vier Fälle, Auftrag
    # Abschnitt 210.4. Die Schlussmeldungen und die Fehlermeldung sind
    # entschieden (Bericht 402, G.1, Fragen 1, 4, 6 und 7, mit Fall 3), der
    # Zusatz L1 ebenso (Entscheid vom 2026-10-07); die Fortschrittstexte
    # sind Vorschläge aus Bericht 402, V, angepasst an L2 - nicht entschieden.
    # „nicht lesbar“ nur, wenn es welche gibt; die Teile des Bestands mit
    # ", " verbunden, Einzahl als eigener Text.
    "READ_DONE_FIRST": '{files} eingelesen: {stock}.',
    "READ_DONE_UPDATE": 'Aktualisiert: {files} neu gelesen. Bestand: {stock}.',
    # Statt „Neue Programmfassung“ (Aufgabe 409; Auftrag Abschnitt 212.3,
    # Vorschlag des Beraters, angenommen). Der Zusatz L1 im Wortlaut des
    # Auftraggebers (Aufgabe 410, Entscheid E4 vom 2026-10-08).
    "READ_DONE_NEW_VERSION": 'PatchHamster wurde aktualisiert: alle Patches wieder einsortiert.',
    # Fall 3 mit demselben Wort wie der Zusatz (Aufgabe 411, Entscheid F3
    # vom 2026-10-08); die übrigen Texte mit „neu einsortiert“ bleiben.
    "READ_DONE_RECLASSIFY": '{files} wieder einsortiert (PatchHamster wurde aktualisiert).',
    # Nur Leseordner entfernt, nichts gelesen (Aufgabe 406, Entscheid G1-6).
    # Deutsch eine Form; der Schlüssel _ONE nur, weil das Englische eine
    # Einzahl hat und beide Sprachen dieselben Schlüssel tragen.
    "READ_DONE_REMOVED": 'Leseordner entfernt. Bestand: {stock}.',
    "READ_DONE_REMOVED_ONE": 'Leseordner entfernt. Bestand: {stock}.',
    "READ_FILES": '{count} Dateien',
    "READ_FILES_ONE": '1 Datei',
    "READ_DIFFERENT": '{count} verschiedene Patches',
    "READ_DIFFERENT_ONE": '1 verschiedener Patch',
    "READ_DUPLICATES": '{count} Duplikate',
    "READ_DUPLICATES_ONE": '1 Duplikat',
    "READ_UNREADABLE": '{count} nicht lesbar',
    "READ_FAILED": 'Einlesen fehlgeschlagen: {reason}',
    "READ_PROGRESS_FIRST": 'Patches werden eingelesen … {percent} % ({done} von {total} Dateien)',
    "READ_PROGRESS_UPDATE": 'Leseordner werden aktualisiert … {percent} % ({done} von {total} Dateien)',
    "READ_CLASSIFYING": 'Eingelesen. Patches werden einsortiert …',
    # Beginn des Einsortierens, wenn nichts gelesen wurde (G1-6; Vorschlag).
    "READ_CLASSIFYING_ONLY": 'Patches werden einsortiert …',
    "READ_CLASSIFY_PROGRESS": 'Patches werden einsortiert … {percent} % ({done} von {total} Dateien)',
    # Fall 3 mit „wieder“ wie seine Schlussmeldung (Aufgabe 413, Entscheid
    # zu Bericht 411, G.1 Frage 3; Auftrag Abschnitt 213.6).
    "READ_RECLASSIFYING": 'Patches werden wieder einsortiert …',
    "READ_RECLASSIFY_PROGRESS": 'Patches werden wieder einsortiert … {percent} % ({done} von {total} Dateien)',
    # Eigener Streifen über der Liste, solange die Tabelle beschädigt ist
    # (Aufgabe 401; Bericht 400, G.1 Frage 1, (b)).
    "REFERENCE_TABLE_DAMAGED": 'Die Referenztabelle ist beschädigt und wird nicht verwendet. Bitte PatchHamster neu installieren.',
    "DETAIL_FOLDER_MISSING": 'Diesen Ordner gibt es nicht mehr.',
    "DETAIL_FOLDER_FAILED": 'Der Ordner konnte nicht geöffnet werden.',
    # Wortlaut des Auftraggebers (Aufgabe 422, B.5).
    "DUPLICATE_TOOLTIP": 'Duplikat – {count} gleiche Dateien.',
    # „Duplikate“ statt „Dubletten“ seit Aufgabe 376, T4 (Entscheid des
    # Auftraggebers). Ohne Tooltip seit Aufgabe 422 (B.4).
    "FILTER_HIDE_DUPLICATES": 'Duplikate ausblenden',
    "HEADER_HITS": '{shown}',
    "HEADER_HITS_TOTAL": 'von {total} Patches',
    # Einzahl seit Aufgabe 576 (A21; Bericht 404, B8: „von 1 Patches“).
    "HEADER_HITS_TOTAL_ONE": 'von 1 Patch',
    # Tausendertrenner jeder Zahl, die über texts.grouped läuft: im
    # Deutschen der Apostroph wie bisher (Entscheid L3 vom 2026-10-07).
    "THOUSANDS_SEPARATOR": '’',
    # Why the total above is smaller than the files on disk - with
    # „Duplikate ausblenden“ on and off the same sentence (Wortlaut des
    # Auftraggebers vom 2026-10-19, Aufgabe 498, B3 (1)): every readable
    # file, the duplicates among them, the patches they make. Each number
    # in its own part, singular and plural as two texts. Until Aufgabe 497
    # „Duplikate zählen einmal ({n} lesbare Dateien).“ (Aufgabe 422, B.5)
    # and, with it off, „Jede Datei zählt, auch Duplikate ({n} Patches).“
    # (Aufgabe 494). Seit Aufgabe 499 „– ohne Duplikate {n} Patches.“ statt
    # „– also {n} verschiedene Patches.“ (Wortlaut des Auftraggebers vom
    # 2026-10-19, W1).
    "HEADER_HITS_TOTAL_TOOLTIP": 'Gesamt {files}, davon {duplicates} – ohne Duplikate {patches}.',
    "HEADER_HITS_TOTAL_TOOLTIP_FILES": '{count} Dateien',
    "HEADER_HITS_TOTAL_TOOLTIP_FILES_ONE": '1 Datei',
    "HEADER_HITS_TOTAL_TOOLTIP_DUPLICATES": '{count} Duplikate',
    "HEADER_HITS_TOTAL_TOOLTIP_DUPLICATES_ONE": '1 Duplikat',
    "HEADER_HITS_TOTAL_TOOLTIP_PATCHES": '{count} Patches',
    "HEADER_HITS_TOTAL_TOOLTIP_PATCHES_ONE": '1 Patch',
    # Bei ausgeschaltetem „Duplikate ausblenden“ zählt die Kopfzeile
    # Dateien (Entscheid vom 2026-10-18 zu Bericht 493, F6 (b); Aufgabe
    # 494, V-3); der Tooltip nennt dann die Patches. Einzahl und Tooltip
    # sind Vorschläge von Aufgabe 494.
    "HEADER_HITS_TOTAL_FILES": 'von {total} Dateien',
    "HEADER_HITS_TOTAL_FILES_ONE": 'von 1 Datei',
    # A37 (Aufgabe 727; Entscheid D-257, Wortlaute des Auftraggebers vom
    # 2026-11-23 zur HALT-Meldung 727, F-1 (c), F-2 (b)): was das Häkchen
    # „Alle Patches anzeigen (auch die ohne Kategorie)“ gerade verbirgt.
    # Der Zusatz steht immer in einer zweiten Zeile unter der Zählung
    # (F-3 (b)), ohne Hauptwort - Ein- und Mehrzahl gleich -, und zählt wie
    # die Zeile darüber, Dateien bei „Duplikate ausblenden“ aus (F-4 (a)).
    "HEADER_HITS_HIDDEN": '{count} ohne Kategorie ausgeblendet',
    # Was „2.10-Patches ausblenden“ draussen hält, in einer eigenen Zeile
    # unter der darüber, gezählt wie sie (Aufgabe 759, F-4 (a)).
    "HEADER_HITS_HIDDEN_210": '{count} im Format 2.10 ausgeblendet',
    # Die Zeile im Tooltip der Gesamtzahl zählt immer Patches (F-4 (a)).
    "HEADER_HITS_TOTAL_TOOLTIP_HIDDEN": 'Ausgeblendet: {count} Patches ohne Kategorie – „{toggle}“ links zeigt sie.',
    "HEADER_HITS_TOTAL_TOOLTIP_HIDDEN_ONE": 'Ausgeblendet: 1 Patch ohne Kategorie – „{toggle}“ links zeigt ihn.',
    # „Anhören“ statt „Vorhören“ seit Aufgabe 422 (B.5), auch in den
    # übrigen Texten dieser Tabelle.
    # Seit Aufgabe 528 der Name der Knöpfe A–D für Bildschirmleser
    # („Anhör-Slot A“); als Beschriftung steht er nicht mehr in der Kopfzeile.
    "PREVIEW_SLOT_LABEL": 'Anhör-Slot',
    # Zeile 1 des Displays (Aufgabe 528, F-1 (a)): Slot und Name ohne den
    # Mittelpunkt der Slot-Liste bis 527 („D · frei“).
    "PREVIEW_SLOT_FREE": '{slot} frei',
    "PREVIEW_SLOT_EMPTY": '{slot} leer',
    "PREVIEW_SLOT_TAKEN": '{slot} {name}',
    "PREVIEW_SLOT_UNKNOWN": '{slot} unbekannt',
    "PREVIEW_SLOT_TOOLTIP": 'Zum Anhören wird der Patch in diesen Slot des G1 geladen – der jetzt geladene Patch wird überschrieben.',
    # Zeile 2 des Displays, wenn nicht verbunden ist (Aufgabe 528, F-1 (a)).
    # Verbunden steht dort der Anschluss mit der Firmware, englisch wie der
    # Knopf („mioXC · NM v3.03“).
    "G1_DISPLAY_SEARCHING": 'sucht …',
    # Seit Aufgabe 553 (F6 (a), Auftraggeber 2026-10-26, Wortlaut aus Bericht
    # 552, B.4): „kein Port“, wenn keiner gewählt ist - bis 552
    # G1_DISPLAY_NOT_CONNECTED „nicht verbunden“ (englisch „not connected“,
    # das Wort der roten Aufschrift, I5).
    "G1_DISPLAY_NO_PORT": 'kein Port',
    # Seit Aufgabe 529 (B1, B2, Auftraggeber 2026-10-23): ein gewählter
    # Anschluss ohne Verbindung steht mit seinem Namen da; beim Trennen
    # „trennt …“ statt „sucht …“. Seit Aufgabe 553 (F6 (a)) „getrennt“ nur
    # noch nach dem Trennen: gewählt und nie verbunden steht der Name allein
    # da, bei Rot „· Fehler“ (536 B-10; bis 552 auch dort „getrennt“).
    "G1_DISPLAY_OFFLINE": '{name} · getrennt',
    "G1_DISPLAY_FAILED": '{name} · Fehler',
    "G1_DISPLAY_DISCONNECTING": 'trennt …',
    # Zeile 2 während des Sendens (Aufgabe 536, B4; F-1 (a) vom 2026-10-23):
    # was bis 535 als Satz in der Meldeleiste stand, steht jetzt hier - für
    # den Slot, an den der Patch ging, verbunden, und angekommen oder nicht
    # angekommen nur, solange das Display hell ist.
    "G1_DISPLAY_SENDING": 'sendet …',
    # Die zwei Schritte des Verbindens (Aufgabe 427, P5) stehen seit 536 im
    # Display statt in der Meldeleiste (B4), wie Bericht 527, F-1 (a) es
    # vorschlug („sucht … 1/2“).
    "G1_DISPLAY_STEP_FIND": 'sucht … (1/2)',
    "G1_DISPLAY_STEP_NAMES": 'liest Namen … (2/2)',
    "G1_DISPLAY_UNCONFIRMED": 'noch nicht bestätigt …',
    "G1_DISPLAY_ARRIVED": 'angekommen',
    "G1_DISPLAY_NOT_CONFIRMED": 'nicht bestätigt',
    "G1_DISPLAY_NOT_ARRIVED": 'nicht angekommen',
    "SIMILAR_ACTION": 'Ähnlich aufgebaute Patches suchen',
    "SIMILAR_CLEAR": 'Ähnlichkeitssuche aufheben',
    # Links unter dem Namen ein Knopf wie „Zuordnen“ (Aufgabe 570, B8;
    # Wortlaut des Auftraggebers), sein Tooltip SIMILAR_ACTION. In Aufgabe
    # 569 ein flacher grauer Verweis rechts, „→ Ähnliche suchen“; bis 568 ein
    # Knopf mit SIMILAR_ACTION.
    "SIMILAR_BUTTON": 'Ähnliche suchen',
    # Im Kontextmenü der Liste, nach SIMILAR_ACTION (Entscheid E-5 vom
    # 2026-10-28, Aufgabe 569; Wortlaut des Auftraggebers): {count} Patches
    # im Ordner der Zeile, {folder} sein Name.
    "FOLDER_SELECT_ACTION": 'Alle {count} im Ordner „{folder}“ auswählen',
    "FOLDER_SELECT_ACTION_ONE": 'Den einzigen im Ordner „{folder}“ auswählen',
    # Kürzer seit Aufgabe 537 (E5).
    "SIMILAR_BANNER": 'Ähnlich aufgebaut wie „{name}“: {count} Vorschläge',
    # Einzahl seit Aufgabe 576 (A21).
    "SIMILAR_BANNER_ONE": 'Ähnlich aufgebaut wie „{name}“: 1 Vorschlag',
    # Ohne den Hinweis auf g1patchhamster-index (Aufgabe 414, wie
    # SEARCH_NO_MODULE_INDEX).
    "SIMILAR_NO_VECTORS": 'Für diesen Index sind noch keine Strukturdaten vorhanden.',
    # Für einen Patch ohne ein einziges Modul: er hat keine Strukturdaten,
    # weil es nichts zu vergleichen gibt, nicht weil sie fehlen (Bericht
    # 414, G.1 Frage 2, „a“; Aufgabe 415, Wortlaut nach dem Beispiel dort).
    "SIMILAR_NO_MODULES": 'Dieser Patch enthält kein Modul – es gibt nichts zu vergleichen.',
    # Während ein Lauf die Leseordner einliest, öffnet die Suche den Index
    # nicht (Entscheid vom 2026-10-14 zu Bericht 456, Frage 1 (a); Aufgabe
    # 457), und hält ein Lauf von aussen ihn gesperrt, sagt sie es (Frage 2
    # (a)). Im Meldungsstreifen. Wortlaute des Auftraggebers vom 2026-10-14
    # (Aufgabe 458; in 457 „eingelesen“ und „in einem Moment“).
    # Kürzer seit Aufgabe 537 (E5). Beide Sätze.
    "SIMILAR_BUSY": 'Nichts gesucht – Leseordner werden aktualisiert. Bitte danach noch einmal versuchen.',
    "SIMILAR_LOCKED": 'Nichts gesucht – Index gesperrt. Bitte später noch einmal versuchen.',
    # Was der Benutzer zuordnet, heisst überall „selbst“ - nicht „von Hand“,
    # „manuell“ oder „eigen“ (Entscheid N1 vom 2026-10-13, Aufgabe 447; er
    # ersetzt W1 vom 2026-10-12). „Eigen“ bleibt frei für „Eigene
    # Kategorien“ (Etappe I).
    # Seit Aufgabe 570 (B1, Wortlaut des Auftraggebers); bis 569 „Selbst
    # zuordnen“.
    "EDIT_HEADING": 'Kategorie, Tag und Autor bearbeiten',
    "EDIT_CATEGORY_PLACEHOLDER": 'Kategorie wählen…',
    # Das zweite Auswahlfeld, solange darin nichts gewählt ist (Auftrag
    # Abschnitt 198.3 N13; Wortlaut des Prototyps, Bericht 438, C.2).
    "EDIT_TERM_PLACEHOLDER": 'Begriff wählen…',
    # Der Rahmen an der Zelle „ohne Kategorie“ (Aufgabe 567, Variante A
    # aus Bericht 564; Entscheide F-3, F-4 und F-6 vom 2026-10-28). Das
    # zweite Feld, in das man tippen kann - Form wie beim Tag-Feld; der Fuss
    # und der Satz bei Häkchen im Wortlaut des Auftraggebers (HALT von 567);
    # {heading} ist die Überschrift rechts, EDIT_HEADING.
    "CELL_TERM_PLACEHOLDER": 'Begriff wählen/eingeben…',
    "CELL_FOOT": 'Enter übernimmt · Esc bricht ab · Strg+Z nimmt zurück',
    "CELL_ONLY_ROW": 'Gilt nur für diesen Patch. Für die {count} ausgewählten: rechts unter „{heading}“.',
    "CELL_ONLY_ROW_ONE": 'Gilt nur für diesen Patch. Für den ausgewählten: rechts unter „{heading}“.',
    # Seit Aufgabe 600 bei jedem Patch (S4 aus Bericht 595, Weg RH aus Bericht
    # 594): „Heute:“ vor den geltenden Kategorien, das × an jeder merkt vor
    # (Wortlaute des Auftraggebers, E7; „Heute:“ und der Fuss aus 594 C,
    # CELL_FOOT_ALL). Bei einem Patch ohne Kategorie bleibt CELL_FOOT.
    "CELL_CURRENT": 'Heute:',
    "CELL_FOOT_ALL": 'Enter übernimmt · Esc bricht ab · Strg+Z nimmt alles zurück',
    # Statt CELL_FOOT_ALL, solange etwas durchgestrichen ist (Aufgabe 615, E1;
    # Wortlaut des Auftraggebers, E2).
    "CELL_FOOT_MARKED": 'Durchgestrichenes wird erst mit Enter entfernt · Esc verwirft alles',
    # Statt des Fusses nach einem Enter, das nichts tat, bis zur nächsten
    # Änderung an Feld oder × (Aufgabe 617, Weg W-b v1 aus Bericht 616;
    # Wortlaute T1 bis T5 des Auftraggebers vom 2026-11-03). {text} ist der
    # getippte Text, {ober} die Oberkategorie, wie das erste Feld sie zeigt.
    "CELL_HINT_TERM": 'Bitte im zweiten Feld einen Begriff wählen, auch „ohne Begriff“ geht',
    "CELL_HINT_TERM_MARKED": 'Begriff fehlt – zum blossen Entfernen das erste Feld leeren',
    "CELL_HINT_OWN": 'Bitte eine eigene Kategorie wählen oder einen Namen eingeben',
    "CELL_HINT_NOT_LISTED": '„{text}“ steht nicht unter {ober} – bitte aus der Liste wählen',
    "CELL_HINT_FIRST": 'Bitte zuerst im ersten Feld eine Kategorie wählen',
    "CELL_MARK_TOOLTIP": 'Vormerken – Enter entfernt',
    # Das Tag-Feld ist seit Aufgabe 445 ein Auswahlfeld, in das man tippen
    # kann (Entscheid F5 (1) (b)); vorher „Eigener Tag…“, in den Aufgaben
    # 445 und 446 „Tag wählen oder tippen…“, nach Entscheid N9 vom
    # 2026-10-13 „Tag wählen…“. Seit Aufgabe 498 nach dem Wortlaut des
    # Auftraggebers vom 2026-10-19 (B3 (11)) in der kürzeren Form: „Tag
    # wählen oder eingeben…“ passt in der Schrift des Desktops (Sans 10)
    # mit dem Rollbalken der Spalte nicht ins Feld (gemessen, Bericht 498).
    "EDIT_TAG_PLACEHOLDER": 'Tag wählen/eingeben…',
    # Das Feld für den Autor unter dem Tag-Feld (Aufgabe 464, H4; Entscheid
    # vom 2026-10-11 zu Bericht 438, Frage 4 (1) (a): „Autor…“), mit
    # Vorschlägen beim Tippen. Sein Knopf „Eintragen“ (Aufgabe 465, Entscheid
    # T16 vom 2026-10-15; in 464 „Setzen“) ist seit Aufgabe 565 der eine
    # Knopf darunter (EDIT_ASSIGN_*).
    "EDIT_AUTHOR_PLACEHOLDER": 'Autor…',
    # Der eine Weg unter „Selbst zuordnen“ seit Aufgabe 565 (Variante C1
    # der Vorlage 564; Entscheide des Auftraggebers vom 2026-10-28, F-1, F-2,
    # F-8): über jedem Feld eine kleine Beschriftung, über dem Knopf ein
    # Satz, für wen er gilt, und ein Knopf, dessen Ziel aus der Lage folgt -
    # nichts ausgewählt: der angeklickte Patch, ohne Rückfrage; etwas
    # ausgewählt: die Auswahl, mit Rückfrage. Er nimmt alles, was ausgefüllt
    # ist. Bis Aufgabe 564 „Hinzufügen“ neben Kategorie und Tag, „Eintragen“
    # neben dem Autor und „Zuordnen…“/„Entfernen…“ in den Rahmen „Patches in
    # diesem Ordner“ und „Ausgewählte Patches“. Wortlaute: Vorschläge von
    # 564 B1, zur Abnahme.
    "EDIT_LABEL_CATEGORY": 'Kategorie',
    "EDIT_LABEL_TAG": 'Tag',
    "EDIT_LABEL_AUTHOR": 'Autor',
    # Bei einer Auswahl ist das Autorfeld grau (M-1): ein Autor gilt der
    # einen Datei. Seit Aufgabe 569 (Entscheid E-3 vom 2026-10-28) sagt es
    # das graue Feld selbst; die Beschriftung bleibt „Autor“. Bis Aufgabe 568
    # „Autor – nicht für ausgewählte Patches“ (EDIT_LABEL_AUTHOR_CHECKED).
    # „Gilt für“ seit Aufgabe 570 (B3, Wortlaute des Auftraggebers): eine
    # Zeile, wem es gilt; die zweite nur für den Zusatz _OUTSIDE - wie viele
    # der aktuelle Filter nicht listet -, sonst bleibt sie leer. {count} sind
    # die ausgewählten Patches, {outside} die davon ausserhalb des Filters.
    # In Aufgabe 569 (E-2) zwei Zeilen, die zweite immer („den angeklickten
    # in der Liste“, „die ausgewählten in der Liste“; _HOW); bis 568 ein Satz.
    # Beim Start steht im Block kein Satz (B2; bis 569 EDIT_START).
    "EDIT_TARGET_ROW": 'Gilt für: diesen Patch',
    "EDIT_TARGET_CHECKED": 'Gilt für: {count} ausgewählte Patches',
    "EDIT_TARGET_CHECKED_ONE": 'Gilt für: 1 ausgewählter Patch',
    "EDIT_TARGET_CHECKED_OUTSIDE": 'davon {outside} nicht im Filter',
    "EDIT_TARGET_CHECKED_ONE_OUTSIDE": 'er ist nicht im Filter',
    # Bei „Duplikate ausblenden“ aus zählt die Auswahl Dateien (Aufgabe 495).
    "EDIT_TARGET_FILES": 'Gilt für: {count} ausgewählte Dateien',
    "EDIT_TARGET_FILES_ONE": 'Gilt für: 1 ausgewählte Datei',
    "EDIT_TARGET_FILES_OUTSIDE": 'davon {outside} nicht im Filter',
    "EDIT_TARGET_FILES_ONE_OUTSIDE": 'sie ist nicht im Filter',
    # Die Knöpfe seit Aufgabe 569 (E-4): immer da, grau, wo sie nicht passen;
    # wem sie gelten, sagt „Gilt für“. Bis Aufgabe 568 nannte der Knopf sein
    # Ziel, „Dem Patch zuordnen“, „Den 3 ausgewählten zuordnen…“, „Bei den 3
    # ausgewählten entfernen…“ (EDIT_ASSIGN_ROW, EDIT_ASSIGN_CHECKED*,
    # EDIT_REMOVE_CHECKED_ONE).
    "EDIT_ASSIGN": 'Zuordnen',
    "EDIT_REMOVE_CHECKED": 'Entfernen…',
    "EDIT_REMOVE": '×',
    # Das × an einem selbst zugeordneten Kasten - Kategorie, Tag, Autor -
    # seit Aufgabe 570 (B9, Wortlaut des Auftraggebers); der Kasten selbst
    # nennt, was geht. Von Aufgabe 447 (Entscheid N5) bis 569 nannte der
    # Tooltip es: „Die selbst zugeordnete Kategorie „{path}“ entfernen“, für
    # Tag und Autor entsprechend.
    "EDIT_REMOVE_TOOLTIP": 'Entfernen',
    # Das × an einem automatischen Kasten (Aufgabe 597, S3 aus Bericht 595,
    # B3; Wort nach Entscheid E1 vom 2026-10-31): es entfernt die Kategorie
    # an der Datei und ihren Duplikaten, und sie kommt beim Einlesen nicht
    # wieder. Am gedämpften Kasten danach „↶“ (F-4, B-b).
    "EDIT_REJECT_TOOLTIP": 'Entfernen – kommt beim Einlesen nicht wieder',
    "EDIT_UNREJECT": '↶',
    "EDIT_UNREJECT_TOOLTIP": 'Wieder gelten lassen',
    # Für einen Tag: er steht schon da, automatisch oder selbst zugeordnet.
    "EDIT_ALREADY_PRESENT": '{what} ist bereits zugeordnet.',
    # Für eine Kategorie: abgewiesen wird nur dieselbe Zuordnung des
    # Benutzers ein zweites Mal - eine automatische gleichen Wortlauts ist
    # kein Hindernis (Bericht 444, B6; Aufgabe 445; Entscheid N7).
    "EDIT_CATEGORY_ALREADY_BY_HAND": '{what} ist bereits selbst zugeordnet.',
    # Für einen Autor: der Patch trägt genau diesen Namen schon selbst
    # zugeordnet (Aufgabe 464).
    "EDIT_AUTHOR_ALREADY_BY_HAND": '{what} ist bereits selbst zugeordnet.',
    # Eine Kategorie, die kein Eintrag der festen Einteilung ist
    # (categorize/begriffe.VOCABULARY) - etwa eine Oberkategorie, die nur
    # ein älterer Index noch führt (Aufgabe 444). „selbst“ nach Entscheid
    # N15 vom 2026-10-13 (Setzung zur Abnahme).
    "EDIT_NOT_IN_VOCABULARY": '{what} gehört nicht zur Einteilung – selbst zuordnen geht nicht.',
    # Rückgängig (Auftrag Abschnitt 196, Entscheid 4 und 12). {count} ist die
    # Zahl der Dateien: die geklickte und ihre Duplikate. „Duplikat“ statt
    # „byteidentische Kopie“ in jedem Text seit Aufgabe 498 (B3 (9); das
    # Wort der Oberfläche seit dem Entscheid vom 2026-10-04).
    "EDIT_UNDO": 'Rückgängig',
    # Die Knöpfe der Meldeleiste (Aufgabe 536, B6) und das Kreuz, das eine
    # Meldung schliesst (B3); „Zur Liste“ in der Zeile der Ähnlichkeitssuche
    # über der Liste (F-10 (a)).
    "NOTICE_CONNECT": 'Verbinden',
    "NOTICE_SEND_AGAIN": 'Noch einmal senden',
    "NOTICE_CHOOSE_PORT": 'Port wählen…',
    "NOTICE_CLOSE": 'Meldung schliessen',
    "SIMILAR_TO_LIST": 'Zur Liste',
    # Meldungsstreifen nach dem Zuordnen und Entfernen, mit „Rückgängig“
    # (seit Aufgabe 565 nach 564 B4; Entscheid F-7 vom 2026-10-28): zuerst
    # die Patches, wie „Gilt für“ und die Rückfrage sie zählen, dann als
    # Zusatz alle geänderten Dateien, wo Duplikate mitgingen; ohne „selbst“ -
    # das sagt der Eintrag in der Leiste. Bei „Duplikate ausblenden“ aus
    # zählen Zeile und Auswahl Dateien. {what} steht schon in
    # Anführungszeichen (EDIT_WHAT_*), mehrere mit EDIT_JOIN und
    # EDIT_JOIN_LAST. Ein Satz ist EDIT_MADE_* und, wo Duplikate mitgingen,
    # EDIT_MADE_TAIL_*, dann ein Punkt. Bis Aufgabe 564 je Art und Weg ein
    # Satz, der Dateien zählte - „Kategorie „…“ an 6 Dateien selbst
    # zugeordnet – ausgewählte Patches mit den Duplikaten.“, wo die Rückfrage
    # 3 Patches zählte (BF-1 von 564). Seit Aufgabe 566 (Entscheid E-3 vom
    # 2026-10-28) mit dem Wort der Art - „Kategorie „…““, „Tag „#…““, „Autor
    # „…““ - in jeder Meldung und Rückfrage dieses Wegs; auch die Hinweise
    # (EDIT_ALREADY_PRESENT, …_ALL_BY_HAND, …) nehmen {what} so, ohne eigene
    # Anführungszeichen. Ein Tag wird ohne Raute gespeichert (B-1).
    "EDIT_WHAT_CATEGORY": 'Kategorie „{what}“',
    "EDIT_WHAT_TAG": 'Tag „#{what}“',
    "EDIT_WHAT_AUTHOR": 'Autor „{what}“',
    "EDIT_JOIN": ', ',
    "EDIT_JOIN_LAST": ' und ',
    "EDIT_MADE_ROW_ADDED": '{what} dem Patch „{name}“ zugeordnet',
    "EDIT_MADE_ROW_REMOVED": '{what} beim Patch „{name}“ entfernt',
    "EDIT_MADE_ROW_FILE_ADDED": '{what} der Datei „{name}“ zugeordnet',
    "EDIT_MADE_ROW_FILE_REMOVED": '{what} bei der Datei „{name}“ entfernt',
    # Eine entfernte automatische Kategorie (Aufgabe 597): entfernt sagt
    # EDIT_MADE_ROW_REMOVED (derselbe Wortlaut, Setzung), „↶“ und Rückgängig
    # sagen dies; Zusatz für Duplikate wie oben, danach EDIT_NOW_UNDETERMINED,
    # wo der Patch beim Entfernen ohne Kategorie bleibt.
    "EDIT_MADE_ROW_UNREJECTED": '{what} beim Patch „{name}“ gilt wieder',
    "EDIT_MADE_ROW_FILE_UNREJECTED": '{what} bei der Datei „{name}“ gilt wieder',
    "EDIT_NOW_UNDETERMINED": ' – jetzt ohne Kategorie',
    # Der Rahmen mit Vorgemerktem (Aufgabe 600, E7): ein Satz für den Schritt,
    # {parts} sind seine Teile mit EDIT_PARTS_JOIN - erst das Zugeordnete,
    # dann das Entfernte, von Hand und automatisch mit einem Wort. Rückgängig
    # sagt die Gegenrichtung mit denselben Teilen: das Zugeordnete entfernt,
    # das Entfernte gilt wieder (Setzung). Zusatz für Duplikate wie oben,
    # danach EDIT_NOW_UNDETERMINED, wo der Patch ohne Kategorie bleibt.
    "EDIT_MADE_ROW_CHANGED": 'beim Patch „{name}“: {parts}',
    "EDIT_MADE_ROW_FILE_CHANGED": 'bei der Datei „{name}“: {parts}',
    "EDIT_PART_ADDED": '{what} zugeordnet',
    "EDIT_PART_REMOVED": '{what} entfernt',
    "EDIT_PART_BACK_ONE": '{what} gilt wieder',
    "EDIT_PART_BACK": '{what} gelten wieder',
    "EDIT_PARTS_JOIN": '; ',
    "EDIT_MADE_CHECKED_ADDED_ONE": '{what} dem ausgewählten Patch zugeordnet',
    "EDIT_MADE_CHECKED_ADDED": '{what} den {count} ausgewählten Patches zugeordnet',
    "EDIT_MADE_CHECKED_REMOVED_ONE": '{what} beim ausgewählten Patch entfernt',
    "EDIT_MADE_CHECKED_REMOVED": '{what} bei den {count} ausgewählten Patches entfernt',
    "EDIT_MADE_CHECKED_FILE_ADDED_ONE": '{what} der ausgewählten Datei zugeordnet',
    "EDIT_MADE_CHECKED_FILE_ADDED": '{what} den {count} ausgewählten Dateien zugeordnet',
    "EDIT_MADE_CHECKED_FILE_REMOVED_ONE": '{what} bei der ausgewählten Datei entfernt',
    "EDIT_MADE_CHECKED_FILE_REMOVED": '{what} bei den {count} ausgewählten Dateien entfernt',
    # Der Ordner zählt die Patches direkt in ihm, wie seine Überschrift.
    # „allen {count}“ (Entscheid E-2 vom 2026-10-28, Aufgabe 566), wo alle
    # Patches im Ordner geändert wurden; _ONE ist dann der einzige. Wo nur ein
    # Teil sich änderte - die übrigen trugen es schon -, _PART mit {whole},
    # den Patches im Ordner (Setzung).
    # Der Zusatz: {files} sind alle Dateien, an denen sich etwas änderte.
    # „seinem“ für einen Patch, „ihrem“ für eine Datei, „ihren“ für mehrere.
    "EDIT_MADE_TAIL_PATCH_ONE": ' – mit seinem Duplikat 2 Dateien',
    "EDIT_MADE_TAIL_PATCH": ' – mit seinen Duplikaten {files} Dateien',
    "EDIT_MADE_TAIL_FILE_ONE": ' – mit ihrem Duplikat 2 Dateien',
    "EDIT_MADE_TAIL_FILE": ' – mit ihren Duplikaten {files} Dateien',
    "EDIT_MADE_TAIL_MANY": ' – mit ihren Duplikaten {files} Dateien',
    # Der Autor im selben Schritt wie Kategorie oder Tag (Entscheid E-3,
    # Aufgabe 566; BF-1 von 565): ein eigener Satz, denn er gilt nur der einen
    # Datei bzw. den Dateien im Ordner, nicht den Duplikaten.
    "EDIT_MADE_AUTHOR_ROW_ADDED": '{what} nur bei diesem Patch.',
    "EDIT_MADE_AUTHOR_ROW_REMOVED": '{what} nur bei diesem Patch entfernt.',
    "EDIT_MADE_AUTHOR_ROW_FILE_ADDED": '{what} nur bei dieser Datei.',
    "EDIT_MADE_AUTHOR_ROW_FILE_REMOVED": '{what} nur bei dieser Datei entfernt.',
    # Der Autor neben anderem bei einer Auswahl, eigener Satz (Aufgabe 569,
    # F-1; bis 568 EDIT_MADE_AUTHOR_FOLDER_* für einen Ordner). Vorschläge.
    "EDIT_MADE_AUTHOR_CHECKED_ADDED": '{what} nur bei den {count} ausgewählten Patches.',
    "EDIT_MADE_AUTHOR_CHECKED_ADDED_ONE": '{what} nur beim ausgewählten Patch.',
    "EDIT_MADE_AUTHOR_CHECKED_REMOVED": '{what} bei {count} ausgewählten Patches entfernt.',
    "EDIT_MADE_AUTHOR_CHECKED_REMOVED_ONE": '{what} bei 1 ausgewählten Patch entfernt.',
    # Bei „Duplikate ausblenden“ aus zählt die Auswahl Dateien (Aufgabe 569, F-1; Befund B-1 des Teilagenten).
    "EDIT_MADE_AUTHOR_CHECKED_FILE_ADDED": '{what} nur bei den {count} ausgewählten Dateien.',
    "EDIT_MADE_AUTHOR_CHECKED_FILE_ADDED_ONE": '{what} nur bei der ausgewählten Datei.',
    "EDIT_MADE_AUTHOR_CHECKED_FILE_REMOVED": '{what} bei {count} ausgewählten Dateien entfernt.',
    "EDIT_MADE_AUTHOR_CHECKED_FILE_REMOVED_ONE": '{what} bei 1 ausgewählten Datei entfernt.',
    # Ein selbst zugeordneter Autor ersetzt einen anderen selbst
    # zugeordneten; {before} ist der ersetzte (Aufgabe 465, Entscheid T4 vom
    # 2026-10-15). Ohne Zahl - es ist immer die eine Datei.
    "EDIT_AUTHOR_REPLACED": '{what} dem Patch „{name}“ zugeordnet – ersetzt „{before}“.',
    # Die _FILE-Formen bei „Duplikate ausblenden“ aus (Aufgabe 566, BF-2
    # von 565), wie EDIT_MADE_ROW_FILE_*.
    "EDIT_AUTHOR_REPLACED_FILE": '{what} der Datei „{name}“ zugeordnet – ersetzt „{before}“.',
    # Nach × am Autor (Aufgabe 465, Entscheid T5 vom 2026-10-15): {before}
    # ist der Autor, der jetzt wieder gilt - aus dem Pfad oder von einem
    # Zwilling -; ohne ihn der zweite Wortlaut. Nur die Einzahl: × gilt der
    # einen Datei. Bis Aufgabe 464 „Autor „{what}“ an 1 Datei entfernt.“
    # (EDIT_AUTHOR_REMOVED_ONE, mit EDIT_AUTHOR_REMOVED entfernt). Der erste
    # nach dem Entscheid vom 2026-10-16 (Aufgabe 468, A1); in 465 bis 467
    # „… entfernt – es gilt wieder „{before}“.“
    "EDIT_AUTHOR_REMOVED_BACK_ONE": '{what} beim Patch „{name}“ entfernt – jetzt wieder „{before}“.',
    "EDIT_AUTHOR_REMOVED_BARE_ONE": '{what} beim Patch „{name}“ entfernt – jetzt ohne Autor.',
    "EDIT_AUTHOR_REMOVED_BACK_FILE_ONE": '{what} bei der Datei „{name}“ entfernt – jetzt wieder „{before}“.',
    "EDIT_AUTHOR_REMOVED_BARE_FILE_ONE": '{what} bei der Datei „{name}“ entfernt – jetzt ohne Autor.',
    # Rückgängig (Entscheid E-6 vom 2026-10-28, Aufgabe 566): {text} ist die
    # Meldung der Gegenrichtung - Patches zuerst, Dateien als Zusatz, wie
    # EDIT_MADE_*. Bis Aufgabe 565 „Rückgängig: {what} an {count} Dateien
    # wieder entfernt.“ (EDIT_UNDONE_ADDED/_REMOVED[_ONE]).
    "EDIT_UNDONE": 'Rückgängig: {text}',
    # Während ein Lauf die Leseordner einliest, lässt sich nichts selbst
    # zuordnen (Entscheid vom 2026-10-14 zu Bericht 456, Frage 1 (a);
    # Aufgabe 457): EDIT_BUSY steht in der Detailansicht unter „Selbst
    # zuordnen“, solange Felder, Knöpfe und × grau sind; die übrigen im
    # Meldungsstreifen, wenn ein Weg abgewiesen wird - _BUSY für einen
    # eigenen Lauf, _LOCKED für einen Lauf von aussen (Frage 2 (a)), wie
    # ORPHANS_BUSY und ORPHANS_LOCKED. Wortlaute des Auftraggebers vom
    # 2026-10-14 (Aufgabe 458): „aktualisiert“ statt „eingelesen“, weil in
    # der letzten Phase eines Laufs der Streifen sonst „Eingelesen.“ und
    # „werden gerade eingelesen“ zugleich sagte; „später“ statt „in einem
    # Moment“.
    # Seit Aufgabe 569 (Entscheid F-3 vom 2026-10-28) kurz, an der Stelle von
    # „Gilt für“ in dessen zwei Zeilen - der Block bleibt so hoch (E-1). Bis
    # 568 unter der Überschrift: „Die Leseordner werden gerade aktualisiert.
    # Solange lässt sich nichts selbst zuordnen und nichts entfernen; danach
    # geht es wieder.“ Vorschlag.
    "EDIT_BUSY": 'Die Leseordner werden aktualisiert. Solange lässt sich nichts zuordnen.',
    # Kürzer seit Aufgabe 537 (E5). Die vier Sätze bis EDIT_UNDO_LOCKED.
    "EDIT_BUSY_REFUSED": 'Nichts geändert – Leseordner werden aktualisiert. Bitte danach noch einmal versuchen.',
    "EDIT_LOCKED": 'Nichts geändert – Index gesperrt. Bitte später noch einmal versuchen.',
    # Mehrere Felder in einem Schritt (Aufgabe 565, F-8): ein Teil ist
    # geschrieben, der nächste fand den Index gesperrt, und das Zurücknehmen
    # des ersten auch. Der geschriebene Teil ist ein Schritt für Rückgängig.
    "EDIT_LOCKED_PARTLY": 'Nur zum Teil geändert – Index gesperrt. Strg+Z nimmt den geänderten Teil zurück.',
    "EDIT_UNDO_BUSY": ('Nichts rückgängig gemacht – Leseordner werden aktualisiert. Bitte danach noch einmal versuchen.'),
    "EDIT_UNDO_LOCKED": 'Nichts rückgängig gemacht – Index gesperrt. Bitte später noch einmal versuchen.',
    # The user's own categories (Etappe I, Bau I2, Aufgabe 490; decisions
    # (3) and (12) of 2026-10-17 on Bericht 488). Every German wording here
    # is accepted (decisions of 2026-10-17 on Bericht 490, C.5); the ones
    # marked "T…" are in the words the Auftraggeber gave then (Aufgabe 491).
    # Only the two notices of Aufgabe 491 below (S-6) are proposals.
    "EDIT_NEW_USER_CATEGORY": '+ Neue eigene Kategorie…',
    # The second drop-down below "Eigene Kategorien" (Aufgabe 491, S-1); a
    # proposal of the Auftraggeber's, decided.
    "EDIT_USER_CATEGORY_PLACEHOLDER": 'Eigene Kategorie wählen…',
    "USER_CATEGORIES_MENU": 'Eigene &Kategorien…',
    "USER_CATEGORIES_TITLE": 'Eigene Kategorien',
    # T1; until Aufgabe 491 it named the box of the detail panel ({heading})
    # and said that the number counts the patches.
    "USER_CATEGORIES_INTRO": 'Eigene Kategorien können in der Detailansicht angelegt und zugeordnet werden.',
    "USER_CATEGORIES_EMPTY": 'Noch keine eigene Kategorie.',
    "USER_CATEGORIES_NEW": 'Neu…',
    "USER_CATEGORIES_RENAME": 'Umbenennen…',
    "USER_CATEGORIES_DELETE": 'Löschen…',
    # T2
    "USER_CATEGORIES_BUSY": 'Die Leseordner werden gerade aktualisiert. Solange lässt sich hier nichts ändern.',
    "USER_CATEGORY_NEW_TITLE": 'Neue eigene Kategorie',
    "USER_CATEGORY_NEW_LABEL": 'Name der neuen eigenen Kategorie:',
    # Only where it is made from the second drop-down of the detail panel
    # (P-c): {name} is the patch, which it is assigned to at once.
    # T3
    "USER_CATEGORY_NEW_FOR": '„{name}“ wird ihr sofort zugeordnet – mit allen Duplikaten.',
    "USER_CATEGORY_NEW_FOR_CHECKED": 'Danach wird sie den {count} ausgewählten Patches zugeordnet – nach einer Rückfrage.',
    "USER_CATEGORY_NEW_FOR_CHECKED_ONE": 'Danach wird sie dem ausgewählten Patch zugeordnet – nach einer Rückfrage.',
    "USER_CATEGORY_NEW_FOR_CHECKED_FILES": 'Danach wird sie den {count} ausgewählten Dateien zugeordnet – nach einer Rückfrage.',
    "USER_CATEGORY_NEW_FOR_CHECKED_FILES_ONE": 'Danach wird sie der ausgewählten Datei zugeordnet – nach einer Rückfrage.',
    "USER_CATEGORY_NEW_YES": 'Anlegen',
    "USER_CATEGORY_RENAME_TITLE": 'Eigene Kategorie umbenennen',
    "USER_CATEGORY_RENAME_LABEL": 'Neuer Name für „{name}“:',
    "USER_CATEGORY_RENAME_YES": 'Umbenennen',
    "USER_CATEGORY_CANCEL": 'Abbrechen',
    # A name refused by decision (14), said in the field's window, which
    # stays open. {name} is the own category that has it already.
    "USER_CATEGORY_EMPTY": 'Bitte einen Namen eingeben.',
    "USER_CATEGORY_TAKEN": 'Es gibt schon eine eigene Kategorie „{name}“.',
    "USER_CATEGORY_SEPARATOR": 'Das Zeichen „›“ ist in einem Namen nicht erlaubt.',
    # The question before deleting. {patches} counts the patches (groups),
    # {files} the files with their byte-identical copies, {count} the
    # assignments without a patch, {menu} where their list is.
    "USER_CATEGORY_DELETE_TITLE": 'Eigene Kategorie löschen',
    "USER_CATEGORY_DELETE_ASK": 'Die eigene Kategorie „{name}“ löschen?',
    # T7, T4, T5 - the decided sentence of Bericht 488, C3 changed by T7.
    "USER_CATEGORY_DELETE_PATCHES": ('Ihr sind {patches} Patches zugeordnet ({files} Dateien mit den '
                                     'Duplikaten). Die Patches und ihre Duplikate verlieren diese '
                                     'Zuordnung.'),
    "USER_CATEGORY_DELETE_PATCHES_ONE": ('Ihr ist 1 Patch zugeordnet ({files} Dateien mit den Duplikaten). '
                                         'Der Patch und seine Duplikate verlieren diese Zuordnung.'),
    "USER_CATEGORY_DELETE_PATCHES_ONE_FILE": 'Ihr ist 1 Patch zugeordnet (1 Datei). Der Patch verliert diese Zuordnung.',
    "USER_CATEGORY_DELETE_EMPTY": 'Ihr ist kein Patch zugeordnet.',
    # T6
    "USER_CATEGORY_DELETE_LOOSE": ('Dazu werden {count} Zuordnungen mitgelöscht, deren Datei nicht mehr '
                                   'gefunden wird ({menu}).'),
    "USER_CATEGORY_DELETE_LOOSE_ONE": 'Dazu wird 1 Zuordnung mitgelöscht, deren Datei nicht mehr gefunden wird ({menu}).',
    "USER_CATEGORY_DELETE_UNDO": 'Rückgängig mit Strg+Z.',
    "USER_CATEGORY_DELETE_YES": 'Löschen',
    # The notice strip after each of the three, and after Rückgängig.
    # {count} counts files, as every notice of a change by hand does.
    "USER_CATEGORY_CREATED": 'Eigene Kategorie „{name}“ angelegt.',
    # Aus dem zweiten Auswahlfeld an einem Patch, ohne Häkchen (Aufgabe 570,
    # B13; 567 F-2): der Patch zuerst, mit seinem Namen {patch} wie
    # EDIT_MADE_ROW_*, die Dateien als Zusatz EDIT_MADE_TAIL_*, dann ein
    # Punkt; _FILE bei „Duplikate ausblenden“ aus. Bis Aufgabe 569 „…
    # angelegt und an 2 Dateien zugeordnet (mit den Duplikaten).“
    # (USER_CATEGORY_CREATED_ASSIGNED[_ONE]).
    "USER_CATEGORY_CREATED_ROW": 'Eigene Kategorie „{name}“ angelegt und dem Patch „{patch}“ zugeordnet',
    "USER_CATEGORY_CREATED_ROW_FILE": 'Eigene Kategorie „{name}“ angelegt und der Datei „{patch}“ zugeordnet',
    # Für die Ausgewählten, Patches zuerst und Dateien als Zusatz wie die
    # Meldungen von „Selbst zuordnen“ (Bericht 566, G-1 und F-2; Aufgabe 567;
    # Vorschlag). Der Zusatz „ – mit ihren Duplikaten …“ ist EDIT_MADE_TAIL_*.
    "USER_CATEGORY_CREATED_CHECKED": 'Eigene Kategorie „{name}“ angelegt und den {count} ausgewählten Patches zugeordnet',
    "USER_CATEGORY_CREATED_CHECKED_ONE": 'Eigene Kategorie „{name}“ angelegt und dem ausgewählten Patch zugeordnet',
    "USER_CATEGORY_CREATED_CHECKED_FILE": 'Eigene Kategorie „{name}“ angelegt und den {count} ausgewählten Dateien zugeordnet',
    "USER_CATEGORY_CREATED_CHECKED_FILE_ONE": 'Eigene Kategorie „{name}“ angelegt und der ausgewählten Datei zugeordnet',
    "USER_CATEGORY_RENAMED": 'Eigene Kategorie „{before}“ umbenannt in „{name}“.',
    "USER_CATEGORY_DELETED": 'Eigene Kategorie „{name}“ gelöscht.',
    "USER_CATEGORY_DELETED_ONE": 'Eigene Kategorie „{name}“ gelöscht – an 1 Datei entfernt.',
    # T9
    "USER_CATEGORY_DELETED_MANY": ('Eigene Kategorie „{name}“ gelöscht – an {count} Dateien entfernt (mit '
                                   'den Duplikaten).'),
    # After the notice of a deletion, where assignments whose file is no
    # longer found went with it (Aufgabe 491, S-6; in the style of T6). A
    # proposal of Aufgabe 491.
    # Kürzer seit Aufgabe 537 (E5). „ohne Patch“ wie das Menü.
    "USER_CATEGORY_DELETED_LOOSE": 'Dazu {count} Zuordnungen ohne Patch mitgelöscht.',
    "USER_CATEGORY_DELETED_LOOSE_ONE": 'Dazu 1 Zuordnung ohne Patch mitgelöscht.',
    "USER_CATEGORY_UNDONE_CREATED": 'Rückgängig: eigene Kategorie „{name}“ wieder entfernt.',
    "USER_CATEGORY_UNDONE_CREATED_ASSIGNED_ONE": ('Rückgängig: eigene Kategorie „{name}“ wieder entfernt, auch an 1 Datei.'),
    "USER_CATEGORY_UNDONE_CREATED_ASSIGNED": ('Rückgängig: eigene Kategorie „{name}“ wieder entfernt, auch an {count} Dateien.'),
    # Mit Häkchen angelegt, rückgängig gemacht: die Patches zuerst, die
    # Dateien als Zusatz EDIT_MADE_TAIL_*, dann ein Punkt (Aufgabe 570, B12;
    # 567 F-1) - wie USER_CATEGORY_CREATED_CHECKED_*. Vorschlag.
    "USER_CATEGORY_UNDONE_CREATED_CHECKED": 'Rückgängig: eigene Kategorie „{name}“ wieder entfernt, auch bei den {count} ausgewählten Patches',
    "USER_CATEGORY_UNDONE_CREATED_CHECKED_ONE": 'Rückgängig: eigene Kategorie „{name}“ wieder entfernt, auch beim ausgewählten Patch',
    "USER_CATEGORY_UNDONE_CREATED_CHECKED_FILE": 'Rückgängig: eigene Kategorie „{name}“ wieder entfernt, auch bei den {count} ausgewählten Dateien',
    "USER_CATEGORY_UNDONE_CREATED_CHECKED_FILE_ONE": 'Rückgängig: eigene Kategorie „{name}“ wieder entfernt, auch bei der ausgewählten Datei',
    "USER_CATEGORY_UNDONE_RENAMED": 'Rückgängig: eigene Kategorie „{name}“ heisst wieder „{before}“.',
    "USER_CATEGORY_UNDONE_DELETED": 'Rückgängig: eigene Kategorie „{name}“ wieder angelegt.',
    "USER_CATEGORY_UNDONE_DELETED_ONE": ('Rückgängig: eigene Kategorie „{name}“ wieder angelegt, an 1 Datei wieder gesetzt.'),
    "USER_CATEGORY_UNDONE_DELETED_MANY": ('Rückgängig: eigene Kategorie „{name}“ wieder angelegt, an {count} Dateien wieder gesetzt.'),
    # Die Rückfrage vor dem Schreiben bei einer Auswahl (ui/folder_ask.py):
    # die Sätze, die der Weg für den ganzen Ordner zuerst brauchte (Etappe
    # H3, Aufgaben 446 bis 448; Autor: Aufgabe 465, R1 und R2, Wortlaut des
    # Auftraggebers vom 2026-10-15) und die die Auswahl seitdem mit ihm teilt.
    # Der Weg für den ganzen Ordner ist seit Aufgabe 569 weg (Entscheid E-5
    # vom 2026-10-28): ein Ordner wird ausgewählt; mit ihm gingen seine
    # Überschrift „Ganzer Ordner „{folder}“ ({count})“, seine Knöpfe, seine
    # Meldungen und die Sätze seiner Rückfrage, die die Auswahl nicht nennt
    # (Ordner mit Pfad, Patches im Ordner, Unterordner).
    "FOLDER_ASK_AUTHOR_ADD_AFTER": 'Wird „{what}“ wieder entfernt, gilt der bisherige Autor.',
    "FOLDER_ASK_AUTHOR_REMOVE_AFTER": 'Danach gilt wieder der bisherige Autor.',
    "FOLDER_ASK_AUTHOR_UNDO": 'Rückgängig: Strg+Z oder der Knopf im Meldungsstreifen.',
    "FOLDER_ASK_AUTHOR_ADD_YES": 'Eintragen',
    # Die Rückfrage für einen Autor bei einer Auswahl (Entscheid F-1 vom
    # 2026-10-28 zu Bericht 569; ui/folder_ask._author_question), nach
    # der für einen ganzen Ordner bis Aufgabe 568 (FOLDER_ASK_AUTHOR_*):
    # an jeder ausgewählten Datei, nicht an Kopien. Vorschläge.
    "CHECKED_ASK_AUTHOR_TITLE": 'Autor für die ausgewählten Patches',
    "CHECKED_ASK_AUTHOR_ADD": '„{what}“ als Autor bei den {count} ausgewählten Patches eintragen?',
    "CHECKED_ASK_AUTHOR_ADD_ONE": '„{what}“ als Autor beim ausgewählten Patch eintragen?',
    "CHECKED_ASK_AUTHOR_REMOVE": '„{what}“ als Autor bei {count} ausgewählten Patches entfernen?',
    "CHECKED_ASK_AUTHOR_REMOVE_ONE": '„{what}“ als Autor bei 1 ausgewählten Patch entfernen?',
    "CHECKED_ASK_AUTHOR_ONLY": 'Nur an den ausgewählten Patches, nicht an ihren Duplikaten.',
    # Bei „Duplikate ausblenden“ aus zählt die Auswahl Dateien (Aufgabe 569, F-1; Befund B-1 des Teilagenten).
    "CHECKED_ASK_AUTHOR_ADD_FILES": '„{what}“ als Autor bei den {count} ausgewählten Dateien eintragen?',
    "CHECKED_ASK_AUTHOR_ADD_FILES_ONE": '„{what}“ als Autor bei der ausgewählten Datei eintragen?',
    "CHECKED_ASK_AUTHOR_REMOVE_FILES": '„{what}“ als Autor bei {count} ausgewählten Dateien entfernen?',
    "CHECKED_ASK_AUTHOR_REMOVE_FILES_ONE": '„{what}“ als Autor bei 1 ausgewählten Datei entfernen?',
    "CHECKED_ASK_AUTHOR_ONLY_FILES": 'Nur an den ausgewählten Dateien, nicht an ihren Duplikaten.',
    "FOLDER_ASK_ADD_REACH": 'Betroffen: {patches}, {copies}.',
    # Nur, wo ein Teil der Dateien die Zuordnung schon selbst zugeordnet trägt.
    # Wortlaut des Auftraggebers vom 2026-10-15 (Aufgabe 465, R3); bis dahin
    # „… – daran ändert sich nichts.“
    "FOLDER_ASK_ADD_BY_HAND": 'Schon zugeordnet: {count} davon – bei ihnen ändert sich nichts.',
    # Nur beim Zuordnen einer Kategorie, und nur wo es welche gibt: die
    # automatischen Zuordnungen derselben Oberkategorie an den erreichten
    # Dateien, die heute gelten und danach verdeckt sind (Auftrag Abschnitt
    # 202.2 (14); Entscheid N12 vom 2026-10-13). {category} ist die
    # Oberkategorie, wie die Liste sie nennt.
    "FOLDER_ASK_ADD_REPLACES_ONE": 'Ersetzt wird dabei 1 automatische Zuordnung in „{category}“.',
    "FOLDER_ASK_ADD_REPLACES": 'Ersetzt werden dabei {count} automatische Zuordnungen in „{category}“.',
    # Beim Entfernen zählen die Dateien, die die Zuordnung des Benutzers tragen.
    "FOLDER_ASK_REMOVE_REACH": 'Betroffen: {patches}, {copies}.',
    # Nur, wo der Index unter dem Ordner weitere Patches führt. Wortlaut des
    # Auftraggebers vom 2026-10-15 (Aufgabe 465, R3); bis dahin „Patches in
    # Unterordnern sind nicht dabei.“
    "FOLDER_ASK_ADD_UNDO": 'Ein Schritt „Rückgängig“ – der Knopf im Meldungsstreifen oder Strg+Z – nimmt alles wieder zurück.',
    "FOLDER_ASK_REMOVE_UNDO": 'Automatische Zuordnungen bleiben. Ein Schritt „Rückgängig“ – der Knopf im Meldungsstreifen oder Strg+Z – setzt alles wieder.',
    "FOLDER_ASK_ADD_YES": 'Zuordnen',
    "FOLDER_ASK_REMOVE_YES": 'Entfernen',
    "FOLDER_ASK_NO": 'Abbrechen',
    # Die Rückfrage, wenn der eine Knopf mehr als ein Feld übernimmt
    # (Aufgabe 565, F-8; ui/folder_ask.many_question): ein Satz nennt alles,
    # darunter je Feld seine Zeilen aus der Rückfrage für ein Feld. {what}
    # wie im Meldungsstreifen (EDIT_WHAT_*). Für den Autor im Ordner eigene
    # Zeilen: er gilt nur den Dateien im Ordner. Vorschläge, zur Abnahme.
    # Seit Aufgabe 566 (B-3, ohne „selbst“) ist der erste Satz derselbe wie
    # für ein Feld (FOLDER_ASK_ADD, FOLDER_ASK_REMOVE, CHECKED_ASK_*); die
    # ASK_MANY_FOLDER_*/_CHECKED_* sind entfallen.
    "ASK_MANY_PART": '{what}:',
    "ASK_MANY_AUTHOR_ADD_REACH": 'Nur an den {count} ausgewählten Patches, nicht an ihren Duplikaten.',
    "ASK_MANY_AUTHOR_ADD_REACH_ONE": 'Nur an dem 1 ausgewählten Patch, nicht an seinen Duplikaten.',
    "ASK_MANY_AUTHOR_REMOVE_REACH": 'Eingetragen bei {count} ausgewählten Patches.',
    "ASK_MANY_AUTHOR_REMOVE_REACH_ONE": 'Eingetragen bei 1 ausgewählten Patch.',
    # Bei „Duplikate ausblenden“ aus zählt die Auswahl Dateien (Aufgabe 569, F-1; Befund B-1 des Teilagenten).
    "ASK_MANY_AUTHOR_ADD_REACH_FILES": 'Nur an den {count} ausgewählten Dateien, nicht an ihren Duplikaten.',
    "ASK_MANY_AUTHOR_ADD_REACH_FILES_ONE": 'Nur an der 1 ausgewählten Datei, nicht an ihren Duplikaten.',
    "ASK_MANY_AUTHOR_REMOVE_REACH_FILES": 'Eingetragen bei {count} ausgewählten Dateien.',
    "ASK_MANY_AUTHOR_REMOVE_REACH_FILES_ONE": 'Eingetragen bei 1 ausgewählten Datei.',
    # Die ausgewählten Patches (Aufgabe 491, M1; Entscheid vom 2026-10-18,
    # N-1: „Auswahl aufheben“). Seit Aufgabe 570 (B5, B6) kein Knopf mehr im
    # Block - unter den Feldern las er sich, als leere er sie -, sondern der
    # Tooltip der Häkchen-Box im Kopf der Liste, solange sie einen Haken
    # zeigt; HEADER_CHECK_ALL, solange sie leer ist (Wortlaute des
    # Auftraggebers). Seit Aufgabe 422 (B.4) bis 569 hatte die Box keinen.
    "CHECKED_CLEAR": 'Auswahl aufheben',
    "HEADER_CHECK_ALL": 'Alle sichtbaren auswählen',
    # Meldungsstreifen, ohne Rückfrage. CHECKED_EMPTY seit Aufgabe 498 im
    # Wortlaut des Auftraggebers vom 2026-10-19 (B3 (4)). CHECKED_EITHER
    # („Bitte nur ein Feld ausfüllen“) ist seit Aufgabe 565 entfallen (F-8).
    "CHECKED_EMPTY": 'Die Dateien der ausgewählten Patches werden nicht mehr gefunden.',
    "CHECKED_ALL_BY_HAND": '{what} ist an allen ausgewählten Patches schon selbst zugeordnet.',
    "CHECKED_NONE_BY_HAND": '{what} ist an keinem ausgewählten Patch selbst zugeordnet.',
    # Die Rückfrage (ui/folder_ask.checked_question), nach dem Muster der
    # Ordner-Rückfrage; wo sie dasselbe sagt, nimmt sie deren Sätze
    # (FOLDER_ASK_ADD_REACH, _ADD_BY_HAND, _ADD_REPLACES, _REMOVE_REACH,
    # _ADD_UNDO, _REMOVE_UNDO, die Knöpfe).
    "CHECKED_ASK_ADD_TITLE": 'Ausgewählten Patches zuordnen',
    "CHECKED_ASK_REMOVE_TITLE": 'Bei ausgewählten Patches entfernen',
    "CHECKED_ASK_ADD": '{what} allen ausgewählten Patches zuordnen?',
    "CHECKED_ASK_REMOVE": '{what} bei allen ausgewählten Patches entfernen?',
    "CHECKED_ASK_PATCHES": '{count} ausgewählte Patches',
    "CHECKED_ASK_PATCHES_ONE": '1 ausgewählter Patch',
    # Bei aus (Aufgabe 495, Punkt 2).
    "CHECKED_ASK_FILES": '{count} ausgewählte Dateien',
    "CHECKED_ASK_FILES_ONE": '1 ausgewählte Datei',
    "CHECKED_ASK_COPIES_NONE": 'keine weiteren Duplikate',
    "CHECKED_ASK_COPIES_ONE": 'dazu 1 Duplikat, das nicht ausgewählt ist',
    "CHECKED_ASK_COPIES": 'dazu {count} Duplikate, die nicht ausgewählt sind',
    # Bei an (Aufgabe 495, Punkt 1): gezählt sind Patches, die Kopien sind
    # die übrigen Dateien ihrer Gruppen - ausgewählt oder nicht.
    "CHECKED_ASK_COPIES_GROUPED_ONE": 'dazu 1 Duplikat',
    "CHECKED_ASK_COPIES_GROUPED": 'dazu {count} Duplikate',
    # Die Zeile steht direkt unter „Betroffen: …“ bzw. „Selbst zugeordnet:
    # …“, und „davon“ meint diese Zeile; beim Entfernen zählen nur die, die
    # die Zuordnung tragen (Wortlaut und Entscheid des Auftraggebers vom
    # 2026-10-19, Aufgabe 498, B3 (6)). Bis Aufgabe 497 „{count} der
    # ausgewählten Patches passen nicht zum aktuellen Filter – sie zählen
    # trotzdem mit.“, unter allen anderen Zeilen.
    "CHECKED_ASK_OUTSIDE": '{count} davon passen nicht zum aktuellen Filter – sie werden trotzdem mitbearbeitet.',
    "CHECKED_ASK_OUTSIDE_ONE": '1 davon passt nicht zum aktuellen Filter – er wird trotzdem mitbearbeitet.',
    "CHECKED_ASK_OUTSIDE_FILES": '{count} davon passen nicht zum aktuellen Filter – sie werden trotzdem mitbearbeitet.',
    "CHECKED_ASK_OUTSIDE_FILES_ONE": '1 davon passt nicht zum aktuellen Filter – sie wird trotzdem mitbearbeitet.',
    # Nach „Auswahl aufheben“ (M-5).
    "CHECKED_CLEARED_ONE": 'Auswahl bei 1 Patch aufgehoben.',
    "CHECKED_CLEARED": 'Auswahl bei {count} Patches aufgehoben.',
    "CHECKED_CLEARED_ONE_OUTSIDE": 'Auswahl bei 1 Patch aufgehoben – er passte nicht zum aktuellen Filter.',
    "CHECKED_CLEARED_OUTSIDE": 'Auswahl bei {count} Patches aufgehoben, davon {outside} nicht im aktuellen Filter.',
    "CHECKED_CLEARED_FILES_ONE": 'Auswahl bei 1 Datei aufgehoben.',
    "CHECKED_CLEARED_FILES": 'Auswahl bei {count} Dateien aufgehoben.',
    "CHECKED_CLEARED_FILES_ONE_OUTSIDE": 'Auswahl bei 1 Datei aufgehoben – sie passte nicht zum aktuellen Filter.',
    "CHECKED_CLEARED_FILES_OUTSIDE": 'Auswahl bei {count} Dateien aufgehoben, davon {outside} nicht im aktuellen Filter.',
    # Die Rückfrage vor „Auswahl aufheben“, nur wenn Auswahlen mitgehen,
    # die nicht zum Filter passen (Aufgabe 494, N-3; Vorschläge). Knöpfe:
    # CHECKED_CLEAR und FOLDER_ASK_NO, Vorgabe „Abbrechen“.
    "CHECKED_CLEAR_ASK_ONE": 'Die Auswahl bei 1 Patch aufheben? Er passt nicht zum aktuellen Filter.',
    "CHECKED_CLEAR_ASK": 'Die Auswahl bei allen {count} Patches aufheben?',
    "CHECKED_CLEAR_ASK_OUTSIDE_ONE": 'Davon passt 1 nicht zum aktuellen Filter.',
    "CHECKED_CLEAR_ASK_OUTSIDE": 'Davon passen {outside} nicht zum aktuellen Filter.',
    # Passen alle nicht, ohne „bei allen … Davon passen …“ (Aufgabe 495,
    # Punkt 5, Vorschlag des Beraters); die Einzahl ist CHECKED_CLEAR_ASK_ONE.
    # Seit Aufgabe 498 „passt/passen nicht zum (aktuellen) Filter“, in
    # Aufzählungen „nicht im (aktuellen) Filter“, statt „ausserhalb des
    # (aktuellen) Filters“: ausgewählte Patches, die nicht passen, bleiben
    # sichtbar - bis zu zehn oben in der Liste (Entscheid des Auftraggebers
    # vom 2026-10-19, B3 (8)).
    "CHECKED_CLEAR_ASK_ALL_OUTSIDE": 'Die Auswahl bei {count} Patches aufheben? Sie passen alle nicht zum aktuellen Filter.',
    # Bei aus (Aufgabe 495, Punkt 2).
    "CHECKED_CLEAR_ASK_FILES_ONE": 'Die Auswahl bei 1 Datei aufheben? Sie passt nicht zum aktuellen Filter.',
    "CHECKED_CLEAR_ASK_FILES": 'Die Auswahl bei allen {count} Dateien aufheben?',
    "CHECKED_CLEAR_ASK_FILES_ALL_OUTSIDE": 'Die Auswahl bei {count} Dateien aufheben? Sie passen alle nicht zum aktuellen Filter.',
    "CHECKED_CLEAR_ASK_NO_UNDO": 'Das lässt sich nicht rückgängig machen.',
    "PREVIEW_ACTION": 'Auf dem G1 anhören',
    # Die Ampel am Kopfhörer (Aufgabe 508; Wortlaut nach Bericht 505, D3
    # und D4, zur Abnahme): gelb nach 7 s noch ohne Ergebnis, rot mit
    # Grund. Die Gründe enden mit Punkt und stehen hinter einem
    # Doppelpunkt - im Streifen hinter PREVIEW_NOT_ARRIVED_REASON, im
    # Tooltip hinter „Nicht angekommen“ (PREVIEW_TIP_FAILED; ohne Grund
    # steht dort nur der Punkt).
    "PREVIEW_UNCONFIRMED": '„{name}“ ist noch nicht bestätigt – er kommt vielleicht noch. PatchHamster wartet weiter…',
    "PREVIEW_NOT_ARRIVED_REASON": '„{name}“ ist nicht angekommen: {reason}',
    "REASON_NO_ANSWER": 'der Synth hat nicht geantwortet.',
    "REASON_REFUSED": 'der Synth hat ihn abgelehnt.',
    "REASON_CONNECTION_LOST": 'die Verbindung ist abgebrochen.',
    # Rot nach 15 s (Entscheid vom 2026-10-21; 505 schlug 30 s vor) sagt
    # „nicht bestätigt“, nicht „nicht angekommen“: ein aufgegebener Patch
    # kann danach doch ankommen (Bericht 509, BF-1; Entscheid zu Frage 1,
    # (b), Aufgabe 510, B3). Ein eigener Satz für Streifen und Tooltip
    # statt bis 509 REASON_TIMEOUT hinter „nicht angekommen“. Die 15 muss
    # GIVE_UP_AFTER_S sein - ein Test hält es fest.
    "PREVIEW_NOT_CONFIRMED": '„{name}“ ist nicht bestätigt: nach 15 Sekunden keine Antwort.',
    "PREVIEW_TIP_LOCKED": 'Es wird gerade ein anderer Patch gesendet.',
    "PREVIEW_TIP_SENDING": 'Wird gesendet…',
    "PREVIEW_TIP_UNCONFIRMED": 'Noch nicht bestätigt – kommt vielleicht noch.',
    "PREVIEW_TIP_ARRIVED": 'Angekommen im Anhör-Slot {slot}. Ein Klick sendet ihn noch einmal.',
    "PREVIEW_TIP_FAILED": 'Nicht angekommen{reason} Ein Klick versucht es noch einmal.',
    "PREVIEW_TIP_NOT_CONFIRMED": 'Nicht bestätigt – nach 15 Sekunden keine Antwort. Ein Klick versucht es noch einmal.',
    # Ohne Zitat seit Aufgabe 534 (P2): der Tooltip steht auch neben dem
    # roten Knopf („not connected“), nicht nur neben dem grauen
    # („disconnected“); bis 533 „mit „connect“ verbinden“.
    "PREVIEW_TIP_OFFLINE": 'Nicht verbunden – zuerst mit dem Knopf rechts vom Display verbinden.',
    # Der Weg über Animatek NME (Aufgabe 509, W14; Bericht 505, D2 und D4;
    # Wortlaut zur Abnahme). Die einzigen Texte beim Anhören, die NME
    # nennen dürfen - die Wache in tests/test_ui_export_target_choice.py
    # führt sie als Liste.
    # Seit Aufgabe 553 (F4 (a), Auftraggeber 2026-10-26, Wortlaut aus Bericht
    # 552, B.4) ohne „Dann auf „not connected“ klicken.“ - der einzige Satz,
    # der bis 552 eine Aufschrift zitierte (552 B3) und neben grauem
    # „disconnected“ stehen blieb (I1). Dafür steht der Knopf „Verbinden“
    # daneben (main_window.PREVIEW_NOTICES), wie seit 537 bei den vier Sätzen
    # zur Verbindung.
    "PREVIEW_NME_SILENT": 'Animatek NME antwortet nicht. Läuft NME? Sonst in NME unter Editor Options → „Enable MCP bridge“ einschalten (anfangs aus).',
    # Kürzer seit Aufgabe 537 (E5). PORT_OFF ohne „oder einen anderen Port wählen“
    # (Knopf „Anschluss wählen…“), BUSY ohne „ist beschäftigt“, SILENT nur
    # „(anfangs aus)“. PORT_UNKNOWN ist seit Aufgabe 539 entfallen: der Port
    # wird aus NMEs Ereignissen gefunden (E1).
    "PREVIEW_NME_PORT_OFF": 'In Animatek NME ist an Port {port} kein Synth verbunden. Nichts gesendet. Bitte in NME verbinden.',
    # Seit Aufgabe 539 (E1, Wortlaut D2 aus Bericht 538, F4): kein Synth,
    # mehrere Synths ({ports} über PREVIEW_NME_PORTS_JOIN), Ring abgeschnitten.
    "PREVIEW_NME_NO_SYNTH": 'NME hat keinen Synth verbunden. In NME unter MIDI Setup einen Port einschalten oder den G1-Emu starten.',
    "PREVIEW_NME_MANY_SYNTHS": 'NME hat Synths an Port {ports}. In der Portliste einen wählen.',
    "PREVIEW_NME_PORTS_JOIN": '{rest} und {last}',
    "PREVIEW_NME_PORT_FORGOTTEN": 'Welcher Port in NME den G1 hat, ist nicht mehr bekannt. In der Portliste den Port wählen.',
    # Wortlaut des Auftraggebers seit Aufgabe 510 (B4): die Anleitung
    # „Zum Anhören einen MIDI-Anschluss wählen …“ ist entfallen.
    # Kürzer seit Aufgabe 537 (E5). Die Klammer bleibt wörtlich.
    "PREVIEW_210_VIA_NME": 'Ein 2.10-Patch: über Animatek NME gehen nur 3.0-Patches (2.10-Patches werden momentan falsch verarbeitet).',
    "PREVIEW_NME_BUSY": 'Animatek NME überträgt gerade selbst. Nichts gesendet – bitte gleich noch einmal versuchen.',
    "PREVIEW_TIP_210_NME": '2.10-Patch – über Animatek NME nicht möglich.',
    # Die zwei Schritte des Verbindens (Aufgabe 427, P5, Wortlaut des
    # Auftraggebers; ersetzen PREVIEW_COLD_START mit seiner Zeitangabe).
    # (1/2) bei jedem Verbinden, (2/2) sobald der Diener steht und die
    # Patchnamen gelesen werden; beide gehen bei Grün, bei Rot ersetzt sie
    # das Banner.
    "PREVIEW_STEP_FIND": 'Der G1 wird gesucht… (1/2)',
    "PREVIEW_STEP_NAMES": 'Die Patchnamen werden gelesen… (2/2)',
    # Wortlaut des Auftraggebers (Aufgabe 427, P4; vorher 425, T1 mit
    # Nachtrag „b“, 424, E7, und 422, B.3). Seit Aufgabe 537 (E1) ohne
    # „dann auf „not connected“ klicken“: in der Leiste steht der Knopf
    # „Verbinden“ daneben (main_window.PREVIEW_NOTICES), der wie ein Klick
    # auf den Verbindungsknopf wirkt; ein Test hält, dass keine Aufschrift
    # zitiert ist. Der Grund, den der Diener nennt, steht nicht im Banner,
    # sondern als eine Zeile auf stderr (preview.UNREACHABLE_LOG_LINE).
    # **Seit Aufgabe 662** (D-18, Auftrag 257.4; Wortlaut aus dem
    # Beraterchat vom 2026-11-10) die Schritte aus Handbuch 10.1 in einem
    # Satz; bis 661 fragte er, ob der G1 an ist, und sonst nach einem
    # Neustart des G1. Seit Aufgabe 663 (662 B-1, Entscheid des Beraterchats
    # vom 2026-11-10) mit geschütztem Bindestrich (U+2011) in
    # „MIDI-Interface“, damit der Begriff in der Leiste nicht umbricht; sonst
    # zeichengleich. Handbuch und README zitieren ihn mit dem gewöhnlichen.
    "PREVIEW_UNREACHABLE": 'Keine Verbindung zum G1. G1 ausschalten, MIDI\u2011Interface abziehen, 5 Sekunden warten, wieder einstecken, G1 einschalten und neu verbinden.',
    # Nach dem Wortlaut des Auftraggebers (Aufgabe 424, E3): ALSA gibt
    # keinen Client mehr her. Die stderr-Zeile bleibt. Seit Aufgabe 537
    # (E5) gleich PORT_ALSA_FULL (Wortlaut des Auftraggebers, 425 T2).
    "PREVIEW_ALSA_FULL": 'Das MIDI-System von Linux ist voll belegt. Bitte PatchHamster neu starten.',
    # Seit Aufgabe 588 (F-1 aus Bericht 581): der Diener findet kein
    # python-rtmidi. Wortlaut als Setzung des Aufgabentexts, vom
    # Auftraggeber noch abzunehmen. Kein Neustart nötig: der nächste Klick
    # startet einen neuen Diener, der neu importiert. Die stderr-Zeile bleibt.
    "PREVIEW_NO_RTMIDI": 'MIDI-Unterstützung fehlt. Bitte python-rtmidi installieren.',
    # Aufgabe 621 (Entscheid 618 F-3 (a), Auftrag 244.7): dasselbe am Mac und
    # unter Windows, wo supriya-midi fehlt. Gleicher Wortlaut wie
    # PORT_NO_SUPRIYA, Setzung dort: zwei Schlüssel.
    "PREVIEW_NO_SUPRIYA": 'MIDI-Unterstützung fehlt. Bitte PatchHamster neu installieren.',
    # Aufgabe 630 (628 F-2 (a), Wortlaut 630 F-3 (a)): das Interface steht nicht
    # in der Liste, abgezogen zwischen zwei Aufträgen oder beim Verbinden nicht
    # da. „Verbinden“ steht daneben (main_window.PREVIEW_NOTICES). Die
    # stderr-Zeile bleibt.
    "PREVIEW_INTERFACE_MISSING": 'Das MIDI-Interface wurde nicht gefunden. Ist es eingesteckt?',
    # Ohne Zitat seit Aufgabe 534 (P2): der Satz kommt, wann immer kein
    # Diener verbunden ist (sysex_client._require_connected), auch neben
    # dem roten Knopf. Bis 533 der Wortlaut des Auftraggebers aus Aufgabe
    # 427, P4, mit der grauen Aufschrift „connect“ im Zitat (ein Test hält
    # jetzt, dass keine Aufschrift zitiert ist). Seit Aufgabe 537 (E5) ohne
    # „– mit dem Knopf rechts vom Display“: „Verbinden“ steht daneben.
    "PREVIEW_NOT_CONNECTED": 'Noch keine Verbindung zum G1. Bitte zuerst verbinden.',
    # Wortlaute des Auftraggebers (Aufgabe 427, P4; vorher 425, T1 und T3,
    # und 424, E7). Ohne den Klick seit Aufgabe 537 (E1), wie
    # PREVIEW_UNREACHABLE. **Seit Aufgabe 662** (D-18, Auftrag 257.4;
    # Wortlaut aus dem Beraterchat vom 2026-11-10) ohne „richtig“.
    "PREVIEW_NO_SLOT_NAMES": 'Der G1 antwortet nicht. Bitte den G1 neu starten.',
    "PREVIEW_TIMEOUT": 'Die Verbindung zum G1 ist abgebrochen.',
    # Seit Aufgabe 553 (F8 (a), Auftraggeber 2026-10-26, Wortlaut aus Bericht
    # 552, B.4): die Zeitgrenze beim Verbinden - dort stand noch keine
    # Verbindung, die abbrechen konnte (547 B3). PREVIEW_TIMEOUT bleibt fürs
    # Senden.
    "PREVIEW_CONNECT_TIMEOUT": 'Der G1 hat beim Verbinden nicht geantwortet. Bitte noch einmal verbinden.',
    # Seit Aufgabe 553 (F7 (a), Auftraggeber 2026-10-26): die Verbindung geht
    # verloren, ohne dass ein Auftrag läuft - bis 552 wurde der Knopf rot, und
    # die Leiste sagte nichts (Bericht 552, a14). Wortlaut von PREVIEW_TIMEOUT
    # (552 B.4); hier stimmt „abgebrochen“.
    "PREVIEW_CONNECTION_LOST": 'Die Verbindung zum G1 ist abgebrochen.',
    # Der G1 ist zu hören (Ruhestrom), hat aber weder auf IAm noch auf die
    # erste Slot-Anfrage geantwortet (Aufgabe 534, P4, Vorschlag aus
    # Bericht 534, vom Auftraggeber gewählt; preview.no_names_message).
    # Ohne den Klick seit Aufgabe 537 (E1) wie die drei Sätze oben, und ohne
    # „vom MIDI-Interface“ (E5).
    "PREVIEW_HEARD_NO_ANSWER": 'Der G1 ist zu hören, antwortet aber nicht. Bitte das Kabel zu PC IN am G1 prüfen.',
    "PREVIEW_FILE_MISSING": 'Die Patch-Datei ist nicht auffindbar. Ist das Archiv eingehängt?',
    "PREVIEW_UNPLAYABLE": 'Diese Datei ist kein lesbarer Patch und wurde nicht gesendet.',
    # Ohne Fachtext seit Aufgabe 457 (Entscheid vom 2026-10-14 zu Bericht
    # 456, Frage 4 (a)): was der Diener sagt, geht als eine Zeile auf stderr
    # (preview.REFUSED_LOG_LINE), wie seit Aufgabe 422 der Grund einer
    # fehlenden Verbindung. Ein Satz für jede Ablehnung und für „keine
    # Antwort“ - der Client erfährt nicht, welche es war. Wortlaut des
    # Auftraggebers vom 2026-10-14 (Aufgabe 458; in 457 ohne den zweiten
    # Satz).
    # Kürzer seit Aufgabe 537 (E5). Ohne „und noch einmal versuchen“: der Knopf
    # „Noch einmal senden“ steht daneben.
    "PREVIEW_REFUSED": 'Die Übertragung an den G1 schlug fehl. Bitte die Verbindung prüfen.',
    # Ein Modul, das der Katalog nicht beschreibt: der Diener lehnt vor dem
    # Senden ab und sagt es im Feld `failure`. Bis Aufgabe 509 stand hier
    # PREVIEW_REFUSED, obwohl der Grund im Patch liegt (Aufgabe 510, B6).
    # Seit Aufgabe 512 trifft es das Morph-Modul der Fassung 2.10 nicht
    # mehr - das wird ohne Wort weggelassen - und bleibt die Wache für
    # einen anderen Typ. Wortlaut des Auftraggebers vom 2026-10-21: der
    # Grund ist, dass das Modul nicht zu Clavias Referenz gehört, nicht,
    # dass PatchHamster es nicht kennt. Kein NME (Auftrag 220.3 (5)); im
    # Tooltip kein „angekommen“ - nichts wurde gesendet.
    # Kürzer seit Aufgabe 537 (E5). Gleich PREVIEW_TIP_UNKNOWN_MODULE.
    "PREVIEW_UNKNOWN_MODULE": 'Nicht gesendet – ein Modul steht nicht in Clavias Modulliste für den G1.',
    "PREVIEW_TIP_UNKNOWN_MODULE": 'Nicht gesendet – ein Modul steht nicht in Clavias Modulliste für den G1.',
    # Seit Aufgabe 591 (S-4, Entscheid F-4 vom 2026-10-30): der Diener
    # verweigert, und jedes abgelehnte Modul ist eines der G1-Mods-Schicht.
    # „noch“, weil Stufe 2 (Senden) geplant ist. Gemischt mit einer Nummer,
    # die niemand kennt, bleibt PREVIEW_UNKNOWN_MODULE. Seit Aufgabe 592 auch
    # der Tooltip des Lichts (BF-5 aus Bericht 591): ein Schlüssel für beide.
    "PREVIEW_MODS_MODULE": 'Nicht gesendet – der Patch enthält G1-Mods-Module. Die kann PatchHamster noch nicht senden.',
    # Seit Aufgabe 747 (S7; Antwort zu HALT 747, F-2 (a)): über NME geht ein
    # Patch mit G1-Mods-Modul nur an einen G1, für den NME das OS von G1-Mods
    # nennt. NME nennt ein anderes: der Satz S-5 aus Bericht 590 (abgenommen
    # mit 590 F-4). NME nennt keins (es bearbeitet einen anderen Port): der
    # neue Satz der HALT-Meldung. Je auch der Tooltip des Lichts.
    # Seit Aufgabe 749 (Antwort zu HALT 749): NO_OS sagt nur die Regel, ohne
    # Version, Port und Ausweg (die stehen auf stderr); UNKNOWN_OS ohne
    # Du-Form (747 F-2 (b)).
    "PREVIEW_NME_MODS_NO_OS": 'Nicht gesendet – ein Patch mit G1-Mods-Modulen kann nur an einen G1 mit G1-Mods-OS gesendet werden.',
    "PREVIEW_NME_MODS_UNKNOWN_OS": 'Nicht gesendet – der Patch enthält G1-Mods-Module, und NME nennt das Betriebssystem des G1 nicht. In NME den Port des G1 wählen und noch einmal senden.',
    # Ein gespeicherter Wert, für den das Format oder der Katalog keinen
    # Platz hat (ValueOutOfRange): der Diener lehnt vor dem Senden ab und
    # sagt es im Feld `failure` (Aufgabe 512, B4; bis 511 PREVIEW_REFUSED).
    # Wortlaut des Auftraggebers vom 2026-10-21. Welcher Wert, steht nur
    # auf stderr. Kein NME; im Tooltip kein „Ein Klick versucht es noch
    # einmal“ - derselbe Patch wird wieder abgelehnt.
    "PREVIEW_DAMAGED": 'Dieser Patch ist beschädigt und wird nicht an den G1 gesendet.',
    "PREVIEW_TIP_DAMAGED": 'Nicht gesendet – der Patch ist beschädigt.',
    # Die Tooltips des Verbindungsknopfs, ein Satz je Lage seit Aufgabe 553
    # (F5 (a), F9 (a) und B.4 aus Bericht 552, Auftraggeber 2026-10-26). Die
    # Aufschriften des Knopfs bleiben englisch und stehen in
    # connect_button.CAPTIONS. Bis 552 stand auf Rot und während
    # „checking…“ der lange Satz über beide Maustasten,
    # CONNECT_BUTTON_TOOLTIP (Aufgabe 427, P6).
    # Grün (Aufgabe 530, B4, Wortlaut des Auftraggebers): „connected“, ein
    # Klick trennt.
    "CONNECT_BUTTON_TOOLTIP_CONNECTED": 'Klicken zum Trennen',
    # Blau „connect“: gewählt und nie verbunden; und seit Aufgabe 554 grau
    # „disconnected“ nach dem Trennen (in 553 blau) (Aufgabe 534, P1,
    # Wortlaut des Auftraggebers; bis 552 auf grauem „disconnected“, auch
    # ohne Port).
    "CONNECT_BUTTON_TOOLTIP_DISCONNECTED": 'Klicken zum Verbinden',
    # Der Pfeil ▾ im Knopf (Aufgabe 554, Wortlaut des Auftraggebers): er
    # öffnet den Portdialog. Während „checking…“ zeigt der Pfeil WAIT.
    "CONNECT_BUTTON_TOOLTIP_ARROW": 'Port wählen',
    # Grau „disconnected“ ohne Port: der Klick öffnet den Portdialog (I4).
    "CONNECT_BUTTON_TOOLTIP_NO_PORT": 'Klicken, um einen Port zu wählen',
    # Rot „not connected“.
    "CONNECT_BUTTON_TOOLTIP_FAILED": 'Klicken, um neu zu verbinden. Rechtsklick: Port wählen.',
    # „checking…“: der Knopf nimmt keinen Klick.
    "CONNECT_BUTTON_TOOLTIP_WAIT": 'Bitte warten …',
    "SETTINGS_TITLE": 'Einstellungen',
    # Die Menüleiste (Aufgabe 450; Entscheide vom 2026-10-13 zu Bericht 449,
    # Teil E, Frage 10 (a) und 11 (a)): Datei, Bearbeiten, Hilfe. Sie steht
    # anstelle des Zahnrads oben rechts; dessen Tooltip SETTINGS_OPEN
    # („Einstellungen öffnen“) ist mit ihm entfallen. Das „&“ steht vor dem
    # Buchstaben, der mit Alt gewählt wird. Der Eintrag heisst „Über
    # PatchHamster“, das Fenster nennt das Programm mit HEADER_BRAND
    # (Bericht 449, Setzung S14).
    "MENU_FILE": '&Datei',
    "MENU_EDIT": '&Bearbeiten',
    "MENU_HELP": '&Hilfe',
    # Sicherung erstellen und zurückspielen (Aufgabe 575; Entscheide vom
    # 2026-10-29 zu Bericht 573, C6: ohne Tastenkürzel, Alt-Buchstaben wie
    # im Prototyp). Vor „Beenden“, mit einer Trennlinie dazwischen.
    "MENU_BACKUP_CREATE": 'Sicherung &erstellen…',
    "MENU_BACKUP_RESTORE": 'Sicherung &zurückspielen…',
    "MENU_QUIT": '&Beenden',
    "MENU_UNDO": '&Rückgängig',
    "MENU_SETTINGS": '&Einstellungen…',
    # Das Handbuch auf GitHub (Aufgabe 652; Entscheid 650 F-1 (a)): vor
    # „Über PatchHamster“, öffnet den Ordner manual/ des öffentlichen
    # Repos im Browser (about.MANUAL_URL). „(online)“ sagt, dass es kein
    # Fenster des Programms ist.
    "MENU_MANUAL": '&Handbuch (online)',
    "MENU_ABOUT": 'Ü&ber PatchHamster',
    # Der Eintrag im Menü „Bearbeiten“, zwischen „Rückgängig“ und
    # „Einstellungen…“ (Aufgabe 451; Entscheid vom 2026-10-14 zu Bericht 449,
    # Frage 1 (a)). Ohne „selbst“: ohne Patch kann nur dastehen, was selbst
    # zugeordnet ist (Bericht 449, Setzung S1). „ohne Patch“ seit Aufgabe
    # 465 (Entscheid des Auftraggebers vom 2026-10-15); bis dahin
    # „Zuordnungen ohne Datei…“. Der Menüweg in REMOVE_CONFIRM_OWN* wird
    # hieraus gebildet (orphans.menu_path).
    "ORPHANS_MENU": 'Zuordnungen &ohne Patch…',
    # Zählwörter (Aufgabe 452): Kategorien und Tags getrennt, ein Teil mit 0 entfällt (texts.counted).
    "COUNT_CATEGORY_ONE": '1 Kategorie',
    "COUNT_CATEGORIES": '{count} Kategorien',
    "COUNT_TAG_ONE": '1 Tag',
    "COUNT_TAGS": '{count} Tags',
    # Seit Aufgabe 464 auch die selbst zugeordneten Autoren, getrennt gezählt.
    "COUNT_AUTHOR_ONE": '1 Autor',
    "COUNT_AUTHORS": '{count} Autoren',
    # Seit Aufgabe 596 die entfernten automatischen Kategorien, getrennt
    # gezählt (Liste ohne Patch, Meldung nach dem Mitlöschen). Wortlaut seit
    # Aufgabe 597 nach Entscheid E2 vom 2026-10-31; in 596 „1 Verwerfung“.
    "COUNT_REJECTED_ONE": '1 entfernte Kategorie',
    "COUNT_REJECTED": '{count} entfernte Kategorien',
    "COUNT_AND": '{first} und {second}',
    # Eine Zuordnung beim Namen (orphans._named): ohne Artikel im Meldungsstreifen, mit Artikel in der Rückfrage.
    "NAME_CATEGORY": 'Kategorie „{what}“',
    "NAME_TAG": 'Tag „{what}“',
    "NAME_CATEGORY_ARTICLE": 'die Kategorie „{what}“',
    "NAME_TAG_ARTICLE": 'den Tag „{what}“',
    # Ein selbst zugeordneter Autor (Aufgabe 464); so steht er auch in der
    # Spalte „Selbst zugeordnet“ der Liste ohne Datei.
    "NAME_AUTHOR": 'Autor „{what}“',
    "NAME_AUTHOR_ARTICLE": 'den Autor „{what}“',
    # Eine entfernte automatische Kategorie (Aufgabe 596, F-5 aus Bericht
    # 595). In der Spalte „Selbst zugeordnet / entfernt“ der Liste ohne
    # Patch steht sie als SHOWN_REJECTED, {what} die Kategorie. Wortlaut seit
    # Aufgabe 597 nach Entscheid E2 vom 2026-10-31; in 596 „Verwerfung
    # „{what}““, „die Verwerfung „{what}““ und „verworfen: {what}“.
    "NAME_REJECTED": 'entfernte Kategorie „{what}“',
    "NAME_REJECTED_ARTICLE": 'die entfernte Kategorie „{what}“',
    "SHOWN_REJECTED": 'entfernt: {what}',
    # Das Fenster „Über PatchHamster“ (ui/about.py; Bericht 449, C.5). Es
    # zeigt dazu HEADER_BRAND, den Teil von WINDOW_TITLE nach dem
    # Gedankenstrich, die Kennung des Baus wie im Einstellungsdialog,
    # SETTINGS_REFERENCE_TABLE_NOTE (Auftrag 208.3, Frage 11) und den Knopf
    # SETTINGS_CLOSE. Der Lizenzsatz fasst README.md, „Lizenz“; „liegt dem
    # Programm … bei“ ist am gebauten Rad geprüft
    # (doku/messung-aufgabe450/l_lizenz.py).
    #
    # Die Herkunft der Formatkenntnis (README.md) steht NICHT im Fenster:
    # der Satz nennte den Editor, aus dessen Quelltext sie stammt, und kein
    # sichtbarer Text nennt ihn (Entscheid vom 2026-09-25; die Wache ist
    # test_the_interface_names_no_editor_any_more in
    # tests/test_ui_export_target_choice.py). Bericht 450 meldet das als
    # Widerspruch.
    "ABOUT_TITLE": 'Über PatchHamster',
    "ABOUT_LICENSE": ('Dieses Programm steht unter der GNU General Public License, Version 3. '
                      'Es wird OHNE JEDE GEWÄHRLEISTUNG weitergegeben. Der vollständige '
                      'Lizenztext liegt dem Programm in der Datei LICENSE bei.'),
    # Seit Aufgabe 679 (Entscheid F-1 (c) vom 2026-11-14 zu Bericht 678): die
    # Teile, auf denen PatchHamster baut, mit ihren Lizenzen, und der Ordner
    # mit ihren Lizenztexten - der dritte Absatz, nach der Lizenz. Den Ordner
    # tragen nur die fertigen Pakete; mit pip installiert stehen die Texte in
    # der dist-info jedes Teils, wo er eine hat. Vorschlag, vom Auftraggeber
    # abzunehmen.
    "ABOUT_THIRD_PARTY": ('PatchHamster baut auf Qt und PySide6 mit shiboken6 (GNU LGPL '
                          'Version 3), Python (PSF-Lizenz) und einer MIDI-Bibliothek auf: '
                          'python-rtmidi unter Linux, supriya-midi unter macOS und Windows, '
                          'beide mit RtMidi (MIT-Lizenz). In den fertigen Programmpaketen '
                          'liegen ihre Lizenztexte im Ordner THIRD-PARTY-LICENSES.'),
    # Seit Aufgabe 608 (Entscheid F-2 (a) vom 2026-11-01 zu Bericht 607): die
    # Herkunft der beiden Modulkataloge, als Absatz vor
    # SETTINGS_REFERENCE_TABLE_NOTE. Belegt in den Dateien selbst (Kopf von
    # data/modules.xml und data/mods-modules.xml); ohne den Editor, aus dem
    # sie übernommen sind (siehe oben, und F-1 aus Bericht 608).
    "ABOUT_SOURCES": ('Der Modulkatalog stammt aus Nomad (Christian Schneider, GPL Version 2 '
                      'oder später), die Beschreibung der G1-Mods-Module aus G1-Mods '
                      '(GPL Version 3).'),
    # Die Liste „Zuordnungen ohne Patch“ (ui/orphans.py; Auftrag Abschnitt
    # 196, L4; Aufgabe 451). Wortlaute nach Bericht 449, B.7 - kein „eigen“,
    # kein „von Hand“; alle zur Abnahme. Der Knopf „Schliessen“ ist
    # SETTINGS_CLOSE. Seit Aufgabe 452 (Sichtprüfung vom 2026-10-14):
    # Kategorien und Tags getrennt gezählt (COUNT_*), „Patch“ statt „Datei“.
    # Titel und Absatz seit Aufgabe 464 mit den Autoren (Vorschlag zur
    # Abnahme). Bis dahin „Selbst zugeordnete Kategorien und Tags ohne
    # Datei“ und der Absatz nach Auftrag 219.3 (23), der mit „Diese
    # Kategorien und Tags haben Sie selbst zugeordnet.“ beginnt und mit
    # „…, gilt die Zuordnung wieder.“ endet. Ein Autor kommt nur am gleichen
    # Ort zurück, nicht über den Inhalt (Entscheid E6 vom 2026-10-15).
    # Titel und Absatz seit Aufgabe 465 im Wortlaut des Auftraggebers vom
    # 2026-10-15 (T9, T10); in 464 „Selbst zugeordnete Kategorien, Tags und
    # Autoren ohne Datei“ und der Absatz mit „…, gilt die Zuordnung wieder;
    # ein Autor nur am gleichen Ort.“
    # Titel, erster Satz des Absatzes und die Spalte seit Aufgabe 597 mit den
    # entfernten Kategorien (Entscheid E3 vom 2026-10-31); bis 596 „…
    # Kategorien, Tags und Autoren, deren Patch fehlt“, „Diese Kategorien,
    # Tags und Autoren haben Sie selbst zugeordnet.“ und „Selbst zugeordnet“.
    # Der Absatz seit Aufgabe 598 ein Satz (Entscheid F-3 vom 2026-10-31 zu
    # Bericht 597: die Regeln gehören ins Handbuch); bis dahin „Diese
    # Kategorien, Tags und Autoren haben Sie selbst zugeordnet oder entfernt.
    # PatchHamster findet die Patches dazu nicht mehr – zum Beispiel, weil ein
    # USB-Stick fehlt oder ein Ordner nicht mehr eingelesen wird. Sind die
    # Patches wieder da – am gleichen Ort oder mit gleichem Inhalt in einem
    # Leseordner –, gilt die Zuordnung wieder. Ein Autor gilt nur wieder, wenn
    # der Patch am gleichen Ort liegt.“
    "ORPHANS_TITLE": 'Selbst zugeordnete Kategorien, Tags, Autoren und entfernte Kategorien ohne Patch',
    "ORPHANS_COUNT": '{what} an {files} Patches, die PatchHamster nicht mehr findet.',
    "ORPHANS_COUNT_ONE_FILE": '{what} an 1 Patch, den PatchHamster nicht mehr findet.',
    "ORPHANS_NONE": 'Alles in Ordnung.',
    "ORPHANS_INTRO": 'Diese Kategorien, Tags und Autoren gehören zu Patches, die PatchHamster nicht mehr findet.',
    "ORPHANS_COL_NAME": 'Name',
    "ORPHANS_COL_FOLDER": 'Ordner',
    "ORPHANS_COL_ASSIGNED": 'Selbst zugeordnet / entfernt',
    "ORPHANS_COL_REASON": 'Grund',
    "ORPHANS_COL_NOTE": 'Vermerk',
    "ORPHANS_COL_SET": 'Zugeordnet am',
    # Die sechs Gründe (Bericht 449, B.2), in der Reihenfolge der Liste: d,
    # a, e, b, c, g. Seit Aufgabe 452 lauten d und e gleich.
    "ORPHANS_REASON_UNLISTED": 'Der Patch ist nicht mehr in einem Ordner, der eingelesen wird.',
    "ORPHANS_REASON_FILE": 'Der Patch wurde nicht gefunden.',
    "ORPHANS_REASON_NOT_READ": 'Der Patch ist nicht mehr in einem Ordner, der eingelesen wird.',
    "ORPHANS_REASON_FOLDER_MISSING": 'Ordner „{folder}“ nicht gefunden.',
    "ORPHANS_REASON_FOLDER_EMPTY": 'Ordner „{folder}“ enthält keine Patches.',
    "ORPHANS_REASON_NOT_INDEXED": 'Der Patch liegt da, ist aber nicht eingelesen.',
    # Der Vermerk nach Auftrag Abschnitt 196.6 Nr. 20.
    "ORPHANS_NOTE_COPY": 'Es gibt noch ein Duplikat',
    "ORPHANS_NOTE_COPY_TOOLTIP": ('Ein Duplikat dieser Datei trägt dieselbe Zuordnung. Löschen entfernt nur'
                                  ' diesen Eintrag; am Duplikat ändert sich nichts, und kehrt die Datei '
                                  'zurück, bekommt sie die Zuordnung vom Duplikat wieder.'),
    # An einer Zeile mit Duplikat und Autor (Aufgabe 467, B-b aus Bericht 466;
    # Entscheid des Auftraggebers vom 2026-10-15): ein Autor hängt an keinem
    # Duplikat und kommt nicht über es zurück.
    "ORPHANS_NOTE_COPY_TOOLTIP_AUTHOR": ('Ein Duplikat dieser Datei trägt dieselben Kategorien und Tags, '
                                         'nicht aber den Autor. Löschen entfernt nur diesen Eintrag; am '
                                         'Duplikat ändert sich nichts, und kehrt die Datei zurück, bekommt '
                                         'sie Kategorien und Tags vom Duplikat wieder, den Autor nicht.'),
    "ORPHANS_SELECT_REASON": 'Alle mit diesem Grund wählen',
    "ORPHANS_SELECTED": '{count} von {total} ausgewählt',
    "ORPHANS_DELETE": 'Ausgewählte endgültig löschen…',
    # Solange ein Einlesen läuft, ist der Knopf ausgegraut (Bericht 449,
    # Setzung S3); der Satz sagt, warum.
    "ORPHANS_BUSY": ('Die Leseordner werden gerade eingelesen. Solange lässt sich nichts löschen; danach '
                     'zeigt die Liste den neuen Stand.'),
    # Die Rückfrage vor dem endgültigen Löschen (Aufgabe 452, A.2): {what}
    # ist gezählt (COUNT_*) oder beim Namen (NAME_*_ARTICLE); {reasons} sind
    # Zeilen nach ORPHANS_DELETE_REASON_LINE, je Satz eine, gezählt in
    # Patches; zuletzt ORPHANS_DELETE_FINAL. Dass der Verlauf danach geleert
    # wird, sagt sie seit Aufgabe 452 nicht mehr - er wird es weiter.
    "ORPHANS_DELETE_TITLE": 'Endgültig löschen',
    "ORPHANS_DELETE_CONFIRM": '{what} von {files} Patches endgültig löschen?\n{reasons}',
    "ORPHANS_DELETE_CONFIRM_ONE_FILE": '{what} von „{name}“ endgültig löschen?\n{reason}',
    "ORPHANS_DELETE_FINAL": 'Das lässt sich nicht rückgängig machen.',
    # Steht vor dem letzten Satz, wenn eine gewählte Zeile den Vermerk trägt (Setzung des Beraters, Aufgabe 452).
    "ORPHANS_DELETE_COPIES_KEEP": 'Duplikate in anderen Ordnern behalten sie.',
    "ORPHANS_DELETE_COPIES_KEEP_TAG": 'Duplikate in anderen Ordnern behalten ihn.',
    "ORPHANS_DELETE_COPIES_KEEP_CATEGORY": 'Duplikate in anderen Ordnern behalten sie.',
    # Statt der drei darüber, wenn unter den gewählten Einträgen ein Autor ist
    # (Aufgabe 467, B-a aus Bericht 466; Entscheid des Auftraggebers vom
    # 2026-10-15): ein Autor hängt an keinem Duplikat. Zwischen „Autoren“ und
    # „nicht“ ein geschütztes Leerzeichen (U+00A0), damit „nicht.“ nie allein
    # auf einer Zeile steht (Aufgabe 468, A3; B-b aus Bericht 467).
    "ORPHANS_DELETE_COPIES_KEEP_AUTHORS": 'Duplikate in anderen Ordnern behalten Kategorien und Tags, Autoren\u00a0nicht.',
    "ORPHANS_DELETE_REASON_LINE": '{count} × {reason}',
    "ORPHANS_DELETE_YES": 'Endgültig löschen',
    "ORPHANS_DELETE_NO": 'Abbrechen',
    # Der Meldungsstreifen danach.
    "ORPHANS_DELETED": '{what} von {files} Patches gelöscht.',
    "ORPHANS_DELETED_ONE_FILE": '{what} von „{name}“ gelöscht.',
    # Ein Teil der gewählten Dateien ist zwischen Anzeige und Löschen zurückgekehrt.
    # Kürzer seit Aufgabe 537 (E5).
    "ORPHANS_DELETED_PART": 'Nicht alles gelöscht: ein Teil der gewählten Patches wird wieder gefunden.',
    # Jede gewählte Datei ist zwischen Anzeige und Löschen zurückgekehrt
    # (Bericht 449, B.5, S5) - ihr Eintrag bleibt.
    "ORPHANS_DELETED_NONE": 'Nichts gelöscht: PatchHamster findet die gewählten Patches wieder.',
    # Der Index war gesperrt - ein Lauf von aussen (g1patchhamster-index)
    # schreibt ihn. Für beide Wege des endgültigen Löschens.
    # Kürzer seit Aufgabe 537 (E5).
    "ORPHANS_LOCKED": 'Nichts gelöscht – Index gesperrt. Bitte später noch einmal versuchen.',
    "EMPTY_NO_FOLDERS_TITLE": 'Noch keine Ordner',
    "EMPTY_NO_FOLDERS_TEXT": 'Diese Anwendung liest Patches aus Ordnern, die Sie selbst wählen – ein Original-Archiv, eigene Sammlungen, beides oder keines von beiden. Eine bestimmte Ordnung wird nicht vorausgesetzt.',
    "EMPTY_NO_FOLDERS_ACTION": 'Ordner hinzufügen…',
    "EMPTY_NOTHING_READ_TITLE": 'Noch nichts eingelesen',
    # Der Titel im Mischfall - einige Leseordner eingelesen, mindestens einer
    # noch nicht (Aufgabe 418; Bericht 417, G.1 Frage 1, „b“, Befund B61):
    # „Noch nichts eingelesen“ war dort falsch. Wortlaut des Auftraggebers.
    "EMPTY_NOTHING_READ_MIXED_TITLE": 'Noch nicht alles eingelesen',
    # Zählt nur Leseordner; ohne „eigene“ (Aufgabe 406, B6 und B7).
    # Wortlaut des Auftraggebers, ohne den Hinweis auf g1patchhamster-index
    # (Aufgabe 413; Auftrag Abschnitt 213.6, Frage 2, „a“); die Mehrzahl ein
    # Vorschlag des Beraters, mit derselben Wahl angenommen.
    "EMPTY_NOTHING_READ_TEXT": '{count} Leseordner sind eingetragen, aber noch nicht eingelesen. „Jetzt aktualisieren“ in den Einstellungen liest sie ein.',
    "EMPTY_NOTHING_READ_TEXT_ONE": '1 Leseordner ist eingetragen, aber noch nicht eingelesen. „Jetzt aktualisieren“ in den Einstellungen liest ihn ein.',
    # Einige Leseordner eingelesen, mindestens einer noch nicht (Aufgabe 417;
    # Bericht 416, G.1 Frage 1, „b“, Befund B56): {count} alle eingetragenen
    # Leseordner, {unread} die noch nicht eingelesenen. Wortlaut nach dem
    # Vorschlag aus Bericht 416, vom Auftraggeber übernommen.
    "EMPTY_NOTHING_READ_MIXED_TEXT": '{count} Leseordner sind eingetragen, {unread} davon sind noch nicht eingelesen. „Jetzt aktualisieren“ in den Einstellungen liest sie ein.',
    "EMPTY_NOTHING_READ_MIXED_TEXT_ONE": '{count} Leseordner sind eingetragen, 1 davon ist noch nicht eingelesen. „Jetzt aktualisieren“ in den Einstellungen liest ihn ein.',
    "EMPTY_NOTHING_READ_ACTION": 'Einstellungen öffnen',
    # Während des ersten Einlesens, statt der Einladung (B6; Wortlaut mit
    # G2-3 entschieden, Aufgabe 407).
    "EMPTY_READING_TITLE": 'Patches werden eingelesen',
    "EMPTY_READING_TEXT": 'Die eingetragenen Leseordner werden zum ersten Mal eingelesen und einsortiert. Die Liste erscheint, sobald das fertig ist – den Fortschritt zeigt die Zeile oben.',
    # Eingelesen, aber keine Datei lesbar - das Modell hält nur lesbare
    # Zeilen (Aufgabe 409, G3-7, Befund B20; Wortlaut ein Vorschlag).
    "EMPTY_UNREADABLE_TITLE": 'Keine lesbaren Patches',
    "EMPTY_UNREADABLE_TEXT": '{count} Dateien sind eingelesen, aber keine davon ist lesbar. Die Liste zeigt nur lesbare Patches – weitere Leseordner lassen sich in den Einstellungen eintragen.',
    "EMPTY_UNREADABLE_TEXT_ONE": '1 Datei ist eingelesen, aber sie ist nicht lesbar. Die Liste zeigt nur lesbare Patches – weitere Leseordner lassen sich in den Einstellungen eintragen.',
    # Eingelesen, aber in den Leseordnern liegt keine Datei - statt der
    # Einladung, die zum Einlesen von schon Gelesenem riet (Aufgabe 413,
    # Befund B33; Wortlaut ein Vorschlag).
    "EMPTY_READ_EMPTY_TITLE": 'Keine Patches gefunden',
    "EMPTY_READ_EMPTY_TEXT": '{count} Leseordner sind eingelesen, aber sie enthalten keine Patches. Weitere Leseordner lassen sich in den Einstellungen eintragen.',
    "EMPTY_READ_EMPTY_TEXT_ONE": '1 Leseordner ist eingelesen, aber er enthält keine Patches. Weitere Leseordner lassen sich in den Einstellungen eintragen.',
    # Die Liste zeigt 0 Zeilen, der Index hat aber Patches – „0 von N“
    # (Aufgabe 525, C5; Bericht 516, B-4 und C6). Gezeichnet in die leere
    # Liste, nicht als Einladung: die Liste bleibt, nur ihr Inhalt fehlt.
    # Der erste Satz, wenn das Häkchen „Alle Patches anzeigen“ Zeilen zeigte,
    # der zweite sonst. {toggle} und {reset} sind die Wortlaute von Häkchen
    # und Knopf (FILTER_SHOW_UNDETERMINED, FILTER_RESET). Wortlaut nach
    # Setzung S-6 in Bericht 525, abgenommen; der zweite Satz nach dem
    # Entscheid des Auftraggebers vom 2026-10-23 (Aufgabe 526, B2).
    "EMPTY_FILTER_UNDETERMINED_TITLE": 'Nur Patches ohne Kategorie',
    "EMPTY_FILTER_UNDETERMINED_TEXT": 'Die passenden Patches haben noch keine Kategorie. Mit dem Häkchen bei „{toggle}“ links erscheinen sie in der Liste.',
    # Überschrift und Satz seit Aufgabe 537 (E2): Wortlaut des
    # Auftraggebers, das Satzende nach der Antwort des Auftraggebers zu F2.
    "EMPTY_FILTER_NONE_TITLE": 'Keine Treffer',
    "EMPTY_FILTER_NONE_TEXT": 'Weniger auswählen oder den Suchbegriff ändern – „{reset}“ links setzt Filter und Suche zurück.',
    # Seit Aufgabe 500 im Wortlaut des Auftraggebers (Entscheid vom 2026-10-20
    # zur Sichtprüfung von 499, Punkt 3); bis dahin „Ordner entfernen“.
    "REMOVE_CONFIRM_TITLE": 'Ordner aus dem Index entfernen',
    # Der Satz über die Zuordnungen des Benutzers in beiden Rückfragen im
    # Wortlaut des Auftraggebers (Entscheid N10 vom 2026-10-13, Aufgabe 447);
    # bis dahin „Eigene Zuordnungen (von Hand gesetzte Kategorien und Tags)
    # bleiben erhalten und kehren zurück, wenn der Ordner wieder eingetragen
    # wird.“ (Auftrag Abschnitt 196.6 Nr. 13, Stufe 1).
    #
    # Seit Aufgabe 451 ist der Satz der Platzhalter {own}: was im Ordner
    # selbst zugeordnet ist, mit Zahl, und dass ein Haken es mitlöscht
    # (Entscheide vom 2026-10-13/14 zu Bericht 449, Teil E, Fragen 5 bis 9).
    # `SettingsDialog` setzt ihn aus den Schlüsseln REMOVE_CONFIRM_OWN*
    # zusammen, samt der Leerzeile davor; ohne selbst Zugeordnetes ist er
    # leer (Aufgabe 452, A.4).
    #
    # Seit Aufgabe 500 im Wortlaut des Auftraggebers (Entscheid vom
    # 2026-10-20, Punkt 3), eine Frage für jeden Leseordner: „Das ist das
    # Original-Archiv.“ und „nur von Hand“ entfallen, und damit sagte
    # REMOVE_CONFIRM_PROTECTED dasselbe - zusammengelegt. Bis dahin „Leseordner
    # „{label}“ entfernen?“ mit „Der Ordner und seine Dateien werden nicht
    # gelöscht.“, für gewöhnliche Leseordner ohne Zahl. {listed} ist einer
    # der Sätze REMOVE_CONFIRM_LISTED*.
    "REMOVE_CONFIRM_TEXT": '„{label}“ nicht mehr als Leseordner führen?\n\n{listed} Der Ordner kann später von Hand wieder als Leseordner angelegt werden.{own}',
    # Was PatchHamster nicht mehr listet (Aufgabe 500, Punkt 2 (a)): bei
    # „Duplikate ausblenden“ an die Patches (Gruppen), bei aus die Dateien -
    # die Regel aus Aufgabe 495. Einzahl und ohne Zahl (nicht bekannt, oder
    # 0) Vorschlag zur Abnahme; ohne Zahl der Satz von bisher.
    "REMOVE_CONFIRM_LISTED": 'PatchHamster listet die {n} Patches aus diesem Ordner nicht mehr.',
    "REMOVE_CONFIRM_LISTED_ONE": 'PatchHamster listet den 1 Patch aus diesem Ordner nicht mehr.',
    "REMOVE_CONFIRM_LISTED_FILES": 'PatchHamster listet die {n} Dateien aus diesem Ordner nicht mehr.',
    "REMOVE_CONFIRM_LISTED_FILES_ONE": 'PatchHamster listet die 1 Datei aus diesem Ordner nicht mehr.',
    "REMOVE_CONFIRM_LISTED_UNCOUNTED": 'PatchHamster listet die Patches aus diesem Ordner nicht mehr.',
    # Bei „an“ nur, was nicht mehr gelistet wird: ein Patch mit einem Duplikat
    # in einem anderen Leseordner bleibt (Antwort des Auftraggebers in der
    # Sitzung vom 2026-10-20 auf den Befund an „011_patches“: 33’037 Patches,
    # 29’425 davon mit einem Duplikat anderswo). REMOVE_CONFIRM_LISTED_ONLY_HERE
    # im Wortlaut des Vorschlags, den der Auftraggeber gewählt hat; {kept} ist
    # REMOVE_CONFIRM_KEPT_ELSEWHERE*. Einzahl und „alle bleiben“ Vorschlag.
    "REMOVE_CONFIRM_LISTED_ONLY_HERE": 'PatchHamster listet die {n} Patches nicht mehr, die nur in diesem Ordner liegen; {kept}.',
    "REMOVE_CONFIRM_LISTED_ONLY_HERE_ONE": 'PatchHamster listet den 1 Patch nicht mehr, der nur in diesem Ordner liegt; {kept}.',
    "REMOVE_CONFIRM_KEPT_ELSEWHERE": '{kept} bleiben über Duplikate in anderen Leseordnern gelistet',
    "REMOVE_CONFIRM_KEPT_ELSEWHERE_ONE": '1 bleibt über ein Duplikat in einem anderen Leseordner gelistet',
    "REMOVE_CONFIRM_LISTED_ALL_KEPT": 'Die {n} Patches aus diesem Ordner bleiben über Duplikate in anderen Leseordnern gelistet.',
    "REMOVE_CONFIRM_LISTED_ALL_KEPT_ONE": 'Der 1 Patch aus diesem Ordner bleibt über ein Duplikat in einem anderen Leseordner gelistet.',
    "REMOVE_CONFIRM_YES": 'Entfernen',
    "REMOVE_CONFIRM_NO": 'Abbrechen',
    # Was {own} sagt, wo etwas selbst zugeordnet ist (Aufgabe 452, A.4 (b)):
    # {what} getrennt gezählt (COUNT_*), {copies} die Duplikate in anderen
    # Ordnern oder nichts; Einzahl je nach Tag oder Kategorie. {where} ist
    # der Weg durchs Menü, aus MENU_EDIT und ORPHANS_MENU gebildet.
    # Seit Aufgabe 500 zählt {what} verschiedene Kategorien, Tags und Autoren,
    # nicht Zuordnungen (Punkt 2 (b)), und „werden nicht gelöscht“ statt
    # „bleiben erhalten“ (Punkt 3; REMOVE_CONFIRM_OWN wörtlich, die übrigen
    # sinngemäss, Vorschlag zur Abnahme).
    # Seit Aufgabe 598 ohne die Zahl der Duplikate (Entscheid F-2 vom
    # 2026-10-31 zu Bericht 597: Erklärungen zu Duplikaten gehören ins
    # Handbuch); bis dahin {copies} nach „selbst zugeordnet“ mit „, auch an
    # {copies} Duplikaten“ bzw. „, auch an 1 Duplikat“.
    "REMOVE_CONFIRM_OWN": 'Hier sind {what} selbst zugeordnet. Sie werden nicht gelöscht und lassen sich später unter {where} löschen.',
    "REMOVE_CONFIRM_OWN_ONE_TAG": 'Hier ist {what} selbst zugeordnet. Er wird nicht gelöscht und lässt sich später unter {where} löschen.',
    "REMOVE_CONFIRM_OWN_ONE_CATEGORY": 'Hier ist {what} selbst zugeordnet. Sie wird nicht gelöscht und lässt sich später unter {where} löschen.',
    # Ein einzelner selbst zugeordneter Autor (Aufgabe 464), wie der Tag „Er“.
    "REMOVE_CONFIRM_OWN_ONE_AUTHOR": 'Hier ist {what} selbst zugeordnet. Er wird nicht gelöscht und lässt sich später unter {where} löschen.',
    # Seit Aufgabe 599 zählt {what} die Autoren mit den Kategorien und Tags:
    # „Hier sind 2 Tags und 1 Autor selbst zugeordnet.“ (Entscheid F-2 vom
    # 2026-10-31 zu Bericht 598). Von Aufgabe 465 (B5 aus Bericht 464) bis 598
    # standen sie in eigenen Sätzen danach, „…, dazu {authors} nur hier.“
    # (REMOVE_CONFIRM_OWN_AUTHORS_HERE und _ONE).
    # Entfernte automatische Kategorien im Ordner (Aufgabe 596, F-5 aus
    # Bericht 595). {what} zählt die verschiedenen entfernten Kategorien
    # (COUNT_CATEGOR*: „1 Kategorie“, „2 Kategorien“). Wortlaut seit Aufgabe
    # 597 nach Entscheid E2 vom 2026-10-31; in 596 mit „verworfen“ und
    # „Verwerfung“. Seit Aufgabe 598 (F-2) ohne {copies} und mit „Sie bleibt“
    # / „Sie bleiben“ statt „Das bleibt“.
    "REMOVE_CONFIRM_OWN_REJECTED": 'Hier sind {what} entfernt. Sie bleiben gespeichert und lassen sich später unter {where} löschen.',
    "REMOVE_CONFIRM_OWN_REJECTED_ONE": 'Hier ist {what} entfernt. Sie bleibt gespeichert und lässt sich später unter {where} löschen.',
    # Selbst Zugeordnetes und entfernte Kategorien im selben Ordner: ein Satz
    # mit „gibt es“ (Aufgabe 599, Entscheid F-4 vom 2026-10-31 zu Bericht 598,
    # Muster des Auftraggebers). {what} setzt `settings_dialog._mixed` aus den
    # Teilen darunter zusammen: nur Kategorien von Hand „1 selbst zugeordnete
    # und 3 entfernte Kategorien“ (REMOVE_CONFIRM_MIXED_SHARED, {removed} ist
    # COUNT_REJECTED*), nur Tags oder nur Autoren „2 selbst zugeordnete Tags
    # und 1 entfernte Kategorie“. **Ab zwei Arten von Hand die Klammer**
    # (Aufgabe 604, Entscheid E2 vom 2026-11-01 zu Bericht 599, F-2 (b)):
    # „selbst Zugeordnetes (1 Kategorie und 2 Tags) und 3 entfernte
    # Kategorien“ (REMOVE_CONFIRM_MIXED_OWN, {own} ist COUNT_*). Von 599 bis
    # 603 dort jeder Teil mit seinem Wort, „1 selbst zugeordnete Kategorie, 2
    # selbst zugeordnete Tags und 3 entfernte Kategorien“
    # (REMOVE_CONFIRM_MIXED_CATEGORY_ONE und _CATEGORIES, mit 604 entfallen).
    # Die Teile stehen nach „gibt es“ im Akkusativ: „1 selbst zugeordneten
    # Tag“. Immer „Sie bleiben“: es sind mindestens zwei.
    # In Aufgabe 598 „Hier sind {what} selbst zugeordnet und {removed}
    # entfernt. …“ und mit Autoren „…, dazu {authors} nur hier, und …“
    # (REMOVE_CONFIRM_OWN_AUTHORS_HERE_ALSO_REJECTED); bis 597 zwei Sätze.
    "REMOVE_CONFIRM_OWN_ALSO_REJECTED": 'Hier gibt es {what}. Sie bleiben gespeichert und lassen sich später unter {where} löschen.',
    "REMOVE_CONFIRM_MIXED_SHARED": '{own} selbst zugeordnete und {removed}',
    "REMOVE_CONFIRM_MIXED_OWN": 'selbst Zugeordnetes ({own}) und {removed}',
    "REMOVE_CONFIRM_MIXED_TAG_ONE": '1 selbst zugeordneten Tag',
    "REMOVE_CONFIRM_MIXED_TAGS": '{count} selbst zugeordnete Tags',
    "REMOVE_CONFIRM_MIXED_AUTHOR_ONE": '1 selbst zugeordneten Autor',
    "REMOVE_CONFIRM_MIXED_AUTHORS": '{count} selbst zugeordnete Autoren',
    # Nicht bekannt, was im Ordner selbst zugeordnet ist (kein Index, Index
    # gesperrt): kein Haken.
    "REMOVE_CONFIRM_OWN_KEPT": 'Selbst Zugeordnetes wird nicht gelöscht.',
    # Während eines Einlesens: kein Haken, und der Satz sagt, warum.
    "REMOVE_CONFIRM_OWN_BUSY": 'Selbst Zugeordnetes wird nicht gelöscht; mitlöschen geht erst, wenn das Einlesen fertig ist.',
    # Der Haken.
    "REMOVE_CONFIRM_ALSO": 'Gleich mitlöschen. Das lässt sich nicht rückgängig machen.',
    # Auch wo im Ordner entfernte Kategorien sind und keine Autoren (Aufgabe
    # 598, Entscheid F-5 vom 2026-10-31); in 597 dort ein eigener Haken
    # „Gleich mitlöschen – auch die entfernten Kategorien und auch an den
    # Duplikaten. …“ (REMOVE_CONFIRM_ALSO_COPIES_REJECTED).
    "REMOVE_CONFIRM_ALSO_COPIES": 'Gleich mitlöschen – auch an den Duplikaten. Das lässt sich nicht rückgängig machen.',
    # Der Haken, wo Duplikate und Autoren im Ordner sind (Aufgabe 465, B5;
    # Vorschlag zur Abnahme; bis Aufgabe 598 neben
    # REMOVE_CONFIRM_OWN_AUTHORS_HERE): ein Autor steht an keinem Duplikat. Seit Aufgabe
    # 597 mit „(auch entfernte)“ (Entscheid E4 vom 2026-10-31, BF-3 aus
    # Bericht 596); bis dahin „– Kategorien und Tags auch an den Duplikaten.“
    "REMOVE_CONFIRM_ALSO_COPIES_AUTHORS": 'Gleich mitlöschen – Kategorien (auch entfernte) und Tags auch an den Duplikaten. Das lässt sich nicht rückgängig machen.',
    # Der Meldungsstreifen danach (Aufgabe 452, A.5): {what} zählt, was im
    # Ordner gelöscht ist, die Autoren und die entfernten Kategorien mit
    # (COUNT_*). Seit Aufgabe 599 der einzige Satz, ohne Duplikate und ohne
    # „nur hier“ (Entscheid F-3 vom 2026-10-31 zu Bericht 598); bis dahin
    # dazu „…, auch an {copies} Duplikaten.“ / „…, auch an 1 Duplikat.“ und
    # mit Autoren „…, auch an {copies} Duplikaten, dazu {authors} nur hier.“
    # (REMOVE_ALSO_DELETED_COPIES*, seit Aufgabe 466). Seit Aufgabe 604
    # zählt {what} wie die Rückfrage die verschiedenen (Entscheid E1 vom
    # 2026-11-01 zu Bericht 599, F-1), „1 Tag“ für einen Tag an zwei Dateien,
    # bis dahin die Einträge, „2 Tags“; neben entfernten Kategorien nennt es
    # das selbst Zugeordnete wie die Rückfrage (E5, BF-2 aus 599): „1 selbst
    # zugeordnete und 2 entfernte Kategorien“, „selbst Zugeordnetes (1
    # Kategorie und 1 Tag) und 1 entfernte Kategorie“ (Setzung), bis dahin „1
    # Kategorie und 2 entfernte Kategorien“. Die Teile aus REMOVE_CONFIRM_MIXED_*,
    # die im Nominativ gleich lauten; ein Tag, ein Autor im Nominativ darunter.
    "REMOVE_ALSO_DELETED": 'Ordner „{label}“: {what} gelöscht.',
    "REMOVE_ALSO_DELETED_TAG_ONE": '1 selbst zugeordneter Tag',
    "REMOVE_ALSO_DELETED_AUTHOR_ONE": '1 selbst zugeordneter Autor',
    "SETTINGS_FOLDERS_GROUP": 'Ordner',
    "SETTINGS_FOLDERS_SAFETY": 'Hier legen Sie fest, aus welchen Ordnern PatchHamster Patches einliest und in welche Ordner PatchHamster exportiert. Möglich sind bis zu 20 Ordner. PatchHamster schreibt nur in Ordner, die als Exportziel gewählt sind. Dort legt es Kopien der exportierten Patches ab. Gibt es schon eine Datei mit demselben Namen, bekommt die Kopie einen neuen Namen.',
    "SETTINGS_FOLDERS_EMPTY": 'Noch keine Ordner. Über „Hinzufügen…“ den ersten wählen.',
    "SETTINGS_FOLDERS_ADD": 'Hinzufügen…',
    "SETTINGS_FOLDERS_EDIT": 'Bearbeiten…',
    "SETTINGS_FOLDERS_REMOVE": 'Entfernen',
    # Lesbare Dateien des Ordners, Kopien mitgezählt - darum „Dateien“
    # (Bericht 402, G.1 Frage 8; vorher „Patches“).
    "SETTINGS_FOLDERS_COUNT": '{count} Dateien',
    "SETTINGS_FOLDERS_COUNT_ONE": '1 Datei',
    # Nur für einen Leseordner, den noch kein Lauf gelesen hat - dieselbe
    # Grundlage wie die Einladung in der Mitte (Aufgabe 416; Bericht 415,
    # G.1 Frage 1, „a“). Ein reines Exportziel sagt nichts.
    "SETTINGS_FOLDERS_COUNT_UNKNOWN": 'noch nicht eingelesen',
    # Gelesen, und keine Datei darin (Aufgabe 416, Vorschlag des
    # Auftraggebers; „Patches“ wie „Keine Patches gefunden“ in der Mitte).
    "SETTINGS_FOLDERS_COUNT_READ_EMPTY": 'eingelesen, keine Patches',
    # Gelesen, aber keine Datei lesbar: alle Dateien des Ordners im Index,
    # wie „… Dateien sind eingelesen, aber keine davon ist lesbar“ in der
    # Mitte (Aufgabe 416).
    "SETTINGS_FOLDERS_COUNT_UNREADABLE": '{count} Dateien, keine lesbar',
    "SETTINGS_FOLDERS_COUNT_UNREADABLE_ONE": '1 Datei, nicht lesbar',
    # Abschnitt „Ordner“, unter der Liste (Auftrag 208.3, Frage 11, Teile 1
    # und 2: die Quelle, ohne Dank; Aufgabe 401).
    "SETTINGS_REFERENCE_TABLE_NOTE": ('PatchHamster bringt eine Referenztabelle mit: Sie ordnet Patches ein, '
                                      'deren Inhalt in zwei von Hand sortierten Sammlungen vorkommt — auch wenn '
                                      'diese Sammlungen nicht eingelesen sind. Quelle: CategoriesArchive '
                                      '(Kristof Middendorf, bearbeitet von Wout Blommers) und Sammlung von '
                                      'Tony Smyth, Nord Modular Classic Archive.'),
    "SETTINGS_ROLE_READ": 'lesen',
    "SETTINGS_ROLE_WRITE": 'Exportziel',
    # Wortlaut des Auftraggebers (Aufgabe 422, B.5; vorher Aufgabe 376, T3).
    "SETTINGS_ROLE_DUPLICATES": ('Leseordner und Exportziel:\n'
                                 'Ein exportierter Patch liegt danach zweimal vor – am alten Ort und hier. '
                                 'Nach dem nächsten Einlesen gilt er darum als Duplikat.'),
    # Aufgabe 377, U2, Wortlaut des Auftraggebers: „liest“ und „Export“,
    # aber nicht der dritte Haken. SETTINGS_ROLE_DUPLICATES gilt
    # seitdem nur noch mit allen drei Haken (folder_list.role_hint). Zwei
    # Zeilen seit Aufgabe 422 (B.5); die zweite im Wortlaut des
    # Auftraggebers seit Aufgabe 424 (E8). Das Zitat darin nennt Kästchen 3
    # bei seiner Aufschrift seit Aufgabe 429 (Entscheid des Auftraggebers
    # vom 2026-10-10, Aufgabe 430, A2; bis dahin die alte Aufschrift).
    # Die erste Zeile im Wortlaut des Auftraggebers vom 2026-10-10
    # (Schlussrückfrage zu Aufgabe 430, G1): „übernommen“ wie das Kästchen,
    # bis dahin „wird aber nicht bei jedem Start geprüft“.
    "SETTINGS_ROLE_NOT_CHECKED": ('Dieser Ordner ist Exportziel, aber neue Patches darin werden nicht bei jedem Start übernommen:\n'
                                  'Damit exportierte Patches hier sicher erscheinen, „bei jedem Start übernommen“ wählen.'),
    "SETTINGS_ROOT_TITLE": 'Ordner',
    "SETTINGS_ROOT_PATH": 'Ordner',
    # „Anzeigename“ statt „Name“, und die Zeile darunter („Wie dieser Ordner
    # in Filtern und Spalten heisst.“) entfällt (Entscheid des Auftraggebers
    # vom 2026-09-23; gebaut in Aufgabe 429, D4).
    "SETTINGS_ROOT_LABEL": 'Anzeigename',
    # Aufgabe 306 nannte in jedem Kästchen PatchHamster als den, der
    # handelt. Aufgabe 324 hat Kästchen 2 und 3 auf Wunsch des
    # Auftraggebers umformuliert: sie sagen, was mit dem Ordner geschieht.
    # Kästchen 1 und 3 im Wortlaut des Auftraggebers seit Aufgabe 429 (D4;
    # Kästchen 3 entschieden am 2026-09-25). Kästchen 1 stimmt, seit ohne
    # den Haken die Patches des Ordners aus dem Index kommen (D1) - bis
    # dahin blieben eingelesene Patches sichtbar (Bericht 324, B.1).
    "SETTINGS_ROOT_READ": 'Die Patches aus diesem Ordner werden eingelesen',
    "SETTINGS_ROOT_WRITE": 'In diesen Ordner darf exportiert werden (Exportziel)',
    "SETTINGS_ROOT_RESCAN": 'Neue und geänderte Patches in diesem Ordner werden bei jedem Start übernommen',
    # Aufgabe 429, D4, Wortlaute des Auftraggebers vom 2026-10-10.
    # Unter Kästchen 1, sobald bei einem Eintrag, der gelesen wurde,
    # „lesen“ weggenommen ist. Der zweite Satz seit Aufgabe 447 wie in der
    # Rückfrage „Ordner entfernen“ (Entscheid N10 vom 2026-10-13); bis dahin
    # „Eigene Kategorien und Tags bleiben erhalten.“ Seit Aufgabe 464 mit den
    # Autoren (Vorschlag zur Abnahme); bis dahin „Selbst zugeordnete
    # Kategorien und Tags werden nicht gelöscht.“ (Auftrag 218.3 (32)).
    "SETTINGS_ROOT_READ_OFF_HINT": ('Ohne diesen Haken werden die Patches dieses Ordners aus der Liste entfernt. '
                                    'Selbst zugeordnete Kategorien, Tags und Autoren werden nicht gelöscht.'),
    # Solange weder „lesen“ noch „Exportziel“ gewählt ist; „Übernehmen“
    # ist bis dahin grau.
    "SETTINGS_ROOT_CHOOSE_ROLE": 'Bitte wählen, was PatchHamster mit diesem Ordner tun soll.',
    # Unter der Zeile mit dem Ordner (D3): welche der beiden Sammlungen
    # darin erkannt sind - am Namen oder an ihren inneren Ordnern -, und
    # wo. {found} sind die Teile SETTINGS_ROOT_COLLECTION_AT, mit ", "
    # verbunden; {places} die Orte in SETTINGS_ROOT_COLLECTION_PLACE,
    # ebenso verbunden (eine Sammlung, die zweimal da ist, hat zwei).
    "SETTINGS_ROOT_COLLECTIONS": 'Erkannte Sammlungen: {found}. Ihre Ordner bestimmen die Kategorien.',
    "SETTINGS_ROOT_COLLECTION_AT": '{name} (in {places})',
    "SETTINGS_ROOT_COLLECTION_PLACE": '„{place}“',
    # Der gewählte Ordner ist selbst die Sammlung - dann gibt es keinen Ort
    # darin zu nennen (Vorschlag aus Aufgabe 429, vom Auftraggeber
    # abgenommen am 2026-10-10).
    "SETTINGS_ROOT_COLLECTION_HERE": '{name} (dieser Ordner)',
    "SETTINGS_ROOT_COLLECTIONS_NONE": ('In diesem Ordner wurde keine bekannte Sammlung gefunden. '
                                       'Die Patches werden nach Name und Inhalt eingeordnet.'),
    # Solange der Ordner noch durchgegangen wird (Vorschlag aus Aufgabe
    # 429, A.4, vom Auftraggeber abgenommen am 2026-10-10). Wie die Zeile
    # der Sammlungen nur, solange „lesen“ angehakt ist (Aufgabe 430, A1).
    "SETTINGS_ROOT_COLLECTIONS_SEARCHING": 'Sammlungen werden gesucht …',
    # Aufgabe 377, U1: der Tooltip des ausgegrauten Hakens, solange
    # „liest“ nicht angehakt ist. Der bedienbare Haken hat keinen
    # (Entscheid des Auftraggebers, 2026-10-04, Aufgabe 378, K1). Wortlaut
    # des Auftraggebers seit Aufgabe 422 (B.5).
    "SETTINGS_ROOT_RESCAN_OFF_TOOLTIP": ('Nur wählbar, wenn dieser Ordner gelesen wird:\n'
                                         'Ein Ordner, der nicht gelesen wird, wird auch nicht geprüft.'),
    "SETTINGS_ROOT_OK": 'Übernehmen',
    "SETTINGS_ROOT_CANCEL": 'Abbrechen',
    "SETTINGS_ROOT_REFUSED": {
        'too_many_roots': 'Mehr als {max} Ordner werden nicht verwaltet.',
        'duplicate_label': 'Diesen Namen trägt bereits ein anderer Ordner.',
        'reserved_label': 'Dieser Name ist für das Archiv vergeben.',
        'overlapping_roots': 'Dieser Ordner liegt in einem anderen der Liste – dann würde alles doppelt eingelesen.',
        'not_a_folder': 'Diesen Ordner gibt es nicht.',
        'no_role': 'Ein Ordner muss gelesen oder beschrieben werden.',
        'inside_archive': 'Dieser Ordner liegt im Archiv oder in einem Ordner, aus dem PatchHamster liest.',
        'inside_export': 'Dieser Ordner liegt im Exportordner.',
        # Aufgabe 375, O2; Wortlaut des Auftraggebers seit Aufgabe 376, T1.
        'entry_gone': 'Dieser Eintrag steht nicht mehr in der Liste. Die Änderung lässt sich darum nicht übernehmen; „Hinzufügen…“ nimmt den Ordner neu auf.',
        'entry_changed': 'Dieser Eintrag wurde inzwischen geändert. Übernehmen würde das überschreiben; bitte abbrechen und den Eintrag neu bearbeiten.',
        # Aufgabe 376, T1, Wortlaut des Auftraggebers: derselbe Ordner noch
        # einmal. 'overlapping_roots' bleibt für einen, der in einem
        # anderen liegt oder einen enthält.
        'same_folder': 'Dieser Ordner steht schon in der Liste.',
    },
    "PORT_TITLE": 'Port',
    # Wortlaut des Auftraggebers (Aufgabe 510, B1; Sichtprüfung vom
    # 2026-10-21). Der Satz über das Merken des Namens ist ersatzlos
    # entfallen; das Verhalten bleibt (Auftrag 126.6).
    "PORT_HINT": 'Bitte einen Port wählen',
    "PORT_NONE": 'Zurzeit meldet dieser Rechner keinen MIDI-Ausgang. Interface einstecken und den Dialog erneut öffnen.',
    # Wortlaut des Auftraggebers (Aufgabe 425, T2): statt PORT_NONE, wenn
    # das Auflisten `SequencerFull` meldet - einstecken hilft dann nicht.
    "PORT_ALSA_FULL": 'Das MIDI-System von Linux ist voll belegt. Bitte PatchHamster neu starten.',
    # Aufgabe 581 (Auftraggeber, 2026-10-30): statt PORT_NONE, wenn
    # `import rtmidi` scheitert (`RtMidiMissing`). Vorschlag des
    # Auftraggebers, „und PatchHamster neu starten“ gekürzt zu „und diesen
    # Dialog neu öffnen“: das nächste Auflisten importiert neu (Bericht
    # 581, A.1).
    "PORT_NO_RTMIDI": 'MIDI-Unterstützung fehlt. Bitte python-rtmidi installieren und diesen Dialog neu öffnen.',
    # Aufgabe 621 (Entscheid 618 F-3 (a), Auftrag 244.7): statt PORT_NO_RTMIDI
    # am Mac und unter Windows, wo supriya-midi fehlt; „und diesen Dialog neu
    # öffnen“ entfällt.
    "PORT_NO_SUPRIYA": 'MIDI-Unterstützung fehlt. Bitte PatchHamster neu installieren.',
    # Der Eintrag „Animatek NME“ in der Anschlusswahl (Aufgabe 509, B2 und
    # B3; Bericht 505, D1 mit der Anmerkung dort: ein Eintrag und ein
    # Portfeld). Der letzte Satz des Hinweises ist die Setzung B9 des
    # Beraters zur Abnahme. Die zwei Zustände im Wortlaut des Auftraggebers
    # (Aufgabe 510, B2; bis 509 „· antwortet“ / „· antwortet nicht“).
    # Seit Aufgabe 539 ohne Portfeld (PORT_NME_PORT_LABEL entfallen), und
    # der Hinweis sagt „den NME verbunden hat“ statt „der in NME an diesem
    # Port verbunden ist“.
    "PORT_NME_ENTRY": 'Animatek NME',
    "PORT_NME_ANSWERS": '{entry} – bereit',
    "PORT_NME_SILENT": '{entry} – nicht erreichbar',
    "PORT_NME_HINT": 'Nur für 3.0-Patches. NME lädt den Patch in den Anhör-Slot des Synth, den NME verbunden hat, und sendet ihn dorthin. Der Patch im Anhör-Slot von NME wird dabei ersetzt – nicht gespeicherte Änderungen dort gehen verloren.',
    "PORT_OK": 'Übernehmen',
    "PORT_CANCEL": 'Abbrechen',
    "SETTINGS_CHOOSE": 'Wählen…',
    "SETTINGS_CHOOSE_TITLE": 'Zielordner für den Export wählen',
    "SETTINGS_LANGUAGE_GROUP": 'Sprache',
    "SETTINGS_LANGUAGE_HINT": 'Gilt sofort. Suche, Filter und Export-Auswahl bleiben erhalten.',
    "SETTINGS_LANGUAGE_CHANGED": 'Sprache umgestellt.',
    # Die Gruppe „Liste“ mit „Duplikate ausblenden“ (FILTER_HIDE_DUPLICATES),
    # bis Aufgabe 493 in der Leiste (Aufgabe 494, V-1; Vorschläge). Der
    # Hinweis seit Aufgabe 498 im Wortlaut des Auftraggebers vom 2026-10-19
    # (B3 (3)).
    "SETTINGS_LIST_GROUP": 'Liste',
    "SETTINGS_HIDE_DUPLICATES_HINT": 'Gilt sofort. Ohne den Haken sind alle Patches in der Liste, auch die Duplikate.',
    # „Tooltips anzeigen“ unter der Sprache (Aufgabe 757; Wortlaut der
    # HALT-Meldung, Abschnitt 5, F-4 (a); Ort: Antwort vom 2026-11-28 (b), ohne Rahmen).
    "SETTINGS_SHOW_TOOLTIPS": 'Tooltips anzeigen',
    # Im Rahmen „Liste“ unter dem Satz zu den Duplikaten, ohne eigenen Satz
    # (Aufgabe 759, F-1 (a), F-2 (a)).
    "SETTINGS_HIDE_210": '2.10-Patches ausblenden',
    "SETTINGS_CLOSE": 'Schliessen',
    # Fünf ganze Zeilen statt eines Rumpfs mit angehängten Schnipseln:
    # „Version {commit}" plus je nach Lage ein Anhängsel liesse sich zwar
    # kürzer schreiben, wäre aber in einer Sprache mit anderer Wortstellung
    # nicht mehr übersetzbar, ohne den Code zu ändern.
    # Seit Aufgabe 663 (D-17, Auftrag 257.4): „Version“ statt „Stand“.
    "SETTINGS_BUILD": 'Version {commit} · {date}',
    # Seit Aufgabe 663 (D-17): „Version“ statt „Stand“.
    "SETTINGS_BUILD_MODIFIED": 'Version {commit} · {date} · geändert',
    # Seit Aufgabe 663 (D-17): „Version“ statt „Stand“.
    "SETTINGS_BUILD_UNSURE": 'Version {commit} · Änderungen unbekannt',
    # Seit Aufgabe 663 (D-17): „Version“ statt „Fassung“.
    "SETTINGS_BUILD_INSTALLED": 'Version {version}',
    # Seit Aufgabe 663 (D-17): „Version“ statt „Fassung“.
    "SETTINGS_BUILD_UNKNOWN": 'Version unbekannt',
    # Wortlaut des Auftraggebers (Aufgabe 422, B.5). Seit Aufgabe 663 (D-17;
    # Wortlaut der Korrekturliste, Baunotiz B): „Version“ statt „Stand“.
    "SETTINGS_BUILD_TOOLTIP": 'Version des Programms – bei einer Fehlermeldung bitte mitschicken.',
    "SETTINGS_OWN_REFRESH": 'Jetzt aktualisieren',
    # Wortlaut des Auftraggebers (Aufgabe 422, B.5; vorher Aufgaben 409,
    # 410 und 415). Zeile 2: der Knopf liest einen Ordner ohne Haken, solange
    # er noch nicht eingelesen ist (Bericht 414, G.1 Frage 3, „a“). Das
    # Zitat nennt Kästchen 3 bei seiner Aufschrift seit Aufgabe 429
    # (Entscheid des Auftraggebers vom 2026-10-10, Aufgabe 430, A2).
    "SETTINGS_OWN_REFRESH_TOOLTIP": ('Liest die Leseordner neu ein und sortiert alle Patches neu.\n'
        'Ordner ohne „bei jedem Start übernommen“ werden nur neu einsortiert – ausser sie sind noch nicht eingelesen.'),
    "READ_REFRESHING": 'Leseordner werden eingelesen und einsortiert …',
    # Das geordnete Ende (Aufgabe 163). Wird nur gezeigt, wenn die
    # Obergrenze abgelaufen ist - im gewöhnlichen Fall sieht das niemand.
    "SHUTDOWN_STILL_RUNNING_TITLE": 'Beenden dauert noch',
    "SHUTDOWN_WORK_RESCAN": 'das erneute Einlesen der Ordner',
    "SHUTDOWN_WORK_PREVIEW": 'das Anhören',
    "SHUTDOWN_WORK_CONNECT": 'die Verbindung zum G1',
    "SHUTDOWN_STILL_RUNNING": ('Das Fenster schliesst sich jetzt, aber im Hintergrund läuft noch: {what}.\n\n'
        'Das Programm kann noch einen Moment brauchen, bis es wirklich weg ist. Das ist kein Fehler — '
        'es wird etwas zu Ende geführt, das sich nicht abbrechen lässt.'),
    "EXPORT_BUTTON": 'Auswahl exportieren',
    "EXPORT_BUTTON_COUNT": 'Auswahl exportieren ({count})',
    # Aufgabe 371 (Auftrag Abschnitt 198.3 N12, 202.2 (16)) - Wortlaut als
    # Vorschlag zur Abnahme: das Kontextmenü der Spaltenköpfe, und der
    # Tooltip der Kategorien-Spalte über einer Zeile mit "+N".
    # Das Kontextmenü im Wortlaut des Auftraggebers, 2026-10-03 (Aufgabe
    # 373, S3; vorher "... auf Vorgabe zurücksetzen"); der Ort bleibt.
    "VIEW_RESET_WIDTHS": 'Breiten von Leiste und Spalten zurücksetzen',
    "CATEGORIES_HIDDEN_TOOLTIP": 'Nicht angezeigt: {chips}',
    # Der Tooltip am Stift-Knopf der Kategorien-Zelle (Aufgabe 611, H-9 (a)
    # vom 2026-11-01): der Rahmen bearbeitet nur Kategorien (Bericht 611, A5).
    "CATEGORIES_EDIT_TOOLTIP": 'Kategorien bearbeiten (auch Doppelklick oder F2)',
    # Einzahl und Mehrzahl als zwei Texte (Aufgabe 471; Bericht 470, H-1,
    # Frage 5; vorher „1 sichtbare Zeilen angehakt“). Die Einzahl im
    # Wortlaut des Auftraggebers vom 2026-10-16; seit Aufgabe 494
    # „ausgewählt“ statt „angehakt“ (Entscheid vom 2026-10-18, N-1). Seit
    # Aufgabe 498 ohne „(nur die aktuell gefilterte(n))“ und „bei“ statt
    # „für“ (Wortlaut des Auftraggebers vom 2026-10-19, B3 (10)).
    "EXPORT_SELECTED_ALL_ONE": '1 sichtbare Zeile ausgewählt.',
    "EXPORT_SELECTED_ALL": '{count} sichtbare Zeilen ausgewählt.',
    # Einzahl und Mehrzahl als zwei Texte wie bei EDIT_ADDED_ONE und
    # SETTINGS_FOLDERS_COUNT_ONE (Aufgabe 378, K2; vorher „1 Patches“).
    # Seit Aufgabe 537 (E3) mit dem Ordnernamen in Anführung statt des
    # ganzen Pfades.
    "EXPORT_DONE_ONE": '1 Patch nach „{folder}“ kopiert.',
    "EXPORT_DONE": '{count} Patches nach „{folder}“ kopiert.',
    # Wortlaut des Auftraggebers seit Aufgabe 377, U3.
    # Kürzer seit Aufgabe 537 (E5). Beide Sätze.
    "EXPORT_DONE_DUPLICATES": '{count} Duplikat(e) übersprungen.',
    "EXPORT_DONE_RENAMED": '{count} umbenannt (Name schon vergeben).',
    "EXPORT_FAILED": '{count} Datei(en) konnten nicht kopiert werden: {reason}',
    # Einzahl seit Aufgabe 576 (A21).
    "EXPORT_FAILED_ONE": '1 Datei konnte nicht kopiert werden: {reason}',
    "EXPORT_NOTHING": 'Nichts ausgewählt – es wurde nichts kopiert.',
    # Kürzer seit Aufgabe 537 (E5).
    "EXPORT_INTO_ARCHIVE": 'Nichts kopiert – der Zielordner liegt im Archiv. Bitte in den Einstellungen einen anderen Ordner wählen.',
    "EXPORT_TARGET_TITLE": 'Exportziel wählen',
    "EXPORT_TARGET_HINT": 'In welchen Ordner sollen die ausgewählten Patches kopiert werden?',
    "EXPORT_TARGET_OK": 'Exportieren',
    "EXPORT_TARGET_CANCEL": 'Abbrechen',
    # Without an export target (A9, Schritt 3): the hint before the folder
    # chooser, the refusals of a chosen folder, and the question for a
    # folder that is already listed. Decisions of the Auftraggeber,
    # 2026-09-27 (Bericht 340).
    "EXPORT_NO_TARGET_TITLE": 'Kein Exportziel',
    "EXPORT_NO_TARGET_HINT": 'Es ist noch kein Exportziel festgelegt. Bitte einen Ordner wählen – er wird als Exportziel in die Ordnerliste eingetragen.',
    "EXPORT_NO_TARGET_OK": 'Weiter',
    "EXPORT_NO_TARGET_CANCEL": 'Abbrechen',
    "EXPORT_TARGET_REFUSED_TITLE": 'Ordner nicht verwendbar',
    "EXPORT_TARGET_REFUSED": {
        'inside_protected': 'In diesen Ordner wird nichts geschrieben – er liegt im Archiv oder in einem Ordner, aus dem PatchHamster liest. Bitte einen Ordner ausserhalb wählen.',
        'overlapping_roots': 'Dieser Ordner enthält einen Ordner der Liste oder liegt in einem. Bitte einen Ordner ausserhalb wählen.',
        'not_a_folder': 'Diesen Ordner gibt es nicht mehr.',
        'not_writable': 'In diesen Ordner darf PatchHamster nicht schreiben. Bitte einen anderen wählen.',
        'too_many_roots': 'Die Ordnerliste ist voll ({max} Ordner). Bitte in den Einstellungen einen Ordner entfernen.',
    },
    "EXPORT_TARGET_ALSO_READ_TITLE": 'Ordner schon in der Liste',
    "EXPORT_TARGET_ALSO_READ": 'Dieser Ordner steht schon in der Ordnerliste und wird gelistet. Soll er zusätzlich Exportziel werden? Exportierte Patches können dann hier wieder eingelesen werden und zählen als Duplikate.',
    "EXPORT_TARGET_ALSO_READ_OK": 'Als Exportziel eintragen',
    "EXPORT_TARGET_ALSO_READ_CANCEL": 'Abbrechen',
    # Der Start neben einem Lauf von aussen (Aufgabe 458; Entscheid vom
    # 2026-10-14 zu Bericht 457, Frage F1 (a)): cli/gui.py zeigt den Satz in
    # einem Dialog und endet ohne Fenster. Wortlaut des Auftraggebers.
    "START_INDEX_LOCKED": 'Der Index wird gerade von einem anderen Programm beschrieben. Bitte später noch einmal starten.',
    # Sicherung erstellen und zurückspielen (Aufgabe 575, E1 bis E22 aus
    # Bericht 574, Teil E). Wortlaute des Auftraggebers vom 2026-10-29 nach
    # dem HALT von 575: eine Hauptaussage, höchstens ein, zwei Sätze, keine
    # Technik. ui/backup_flow.py setzt sie zusammen. BACKUP_DATE ist ein
    # strftime-Muster aus Ziffern allein: Monatsnamen kämen aus der Sprache
    # des Systems, nicht aus dieser Tabelle.
    "BACKUP_READING_TIP": 'Erst möglich, wenn die Leseordner aktualisiert sind.',
    "BACKUP_FILTER": 'PatchHamster-Sicherung (*.zip)',
    "BACKUP_SIZE": '{mb} MB',
    "BACKUP_SIZE_KB": '{kb} KB',
    "BACKUP_DECIMAL_SEPARATOR": ',',
    "BACKUP_DATE": '%d.%m.%Y, %H:%M',
    "BACKUP_FOLDER_LINE": '• {folder}',
    "BACKUP_SYSTEM_SAID": 'Meldung des Systems: {detail}',
    "BACKUP_AS_BEFORE": 'Es ist alles wie vorher.',
    "BACKUP_CREATE_TITLE": 'Sicherung erstellen',
    "BACKUP_CREATED_TITLE": 'Sicherung erstellt',
    "BACKUP_CREATED_TEXT": 'Sicherung gespeichert ({size}).',
    "BACKUP_CREATED_INFO": '{path}\n\nGesichert sind Index, Einstellungen und Archivort, nicht die Patches selbst.',
    "BACKUP_CREATED_INFO_NO_ARCHIVE": '{path}\n\nGesichert sind Index und Einstellungen, nicht die Patches selbst.',
    "BACKUP_CREATE_BUSY": 'Sicherung nicht erstellt: Der Index wird gerade von einem anderen Programm benutzt.',
    "BACKUP_TRY_LATER": 'Bitte später noch einmal versuchen.',
    "BACKUP_CREATE_SPACE": 'Sicherung nicht erstellt: In „{folder}“ ist zu wenig Platz (nötig {needed}, frei {free}).',
    "BACKUP_CREATE_SPACE_RAN_OUT": 'Sicherung nicht erstellt: Beim Schreiben ging der Platz aus.',
    "BACKUP_CREATE_FAILED": 'Sicherung nicht erstellt.',
    "BACKUP_CREATE_PROTECTED": 'In diesem Ordner speichert PatchHamster nicht, weil er eingelesen wird.',
    "BACKUP_CREATE_PROTECTED_INFO": 'Bitte einen anderen Ordner wählen.',
    "BACKUP_RESTORE_TITLE": 'Sicherung zurückspielen',
    "BACKUP_NOT_A_BACKUP": '„{name}“ ist keine Sicherung von PatchHamster.',
    "BACKUP_DAMAGED": '„{name}“ ist beschädigt und lässt sich nicht zurückspielen.',
    # Seit Aufgabe 663 (D-17): „Version“ statt „Fassung“.
    "BACKUP_NEWER": '„{name}“ stammt aus einer neueren Version von PatchHamster.',
    "BACKUP_NEWER_INFO": 'Bitte zuerst PatchHamster aktualisieren.',
    "BACKUP_RESTORE_SPACE": 'Nicht genug Platz zum Zurückspielen (nötig {needed}, frei {free}).',
    "BACKUP_RESTORE_FAILED": 'Zurückspielen nicht möglich.',
    "BACKUP_CONFIRM_TEXT": 'Sicherung vom {date} zurückspielen?',
    "BACKUP_CONFIRM_INFO": 'Sie ersetzt Index, Einstellungen und Archivort. Der jetzige Stand wird vorher gesichert. PatchHamster beendet sich danach; zurückgespielt wird beim nächsten Start.',
    "BACKUP_CONFIRM_INFO_NO_ARCHIVE": 'Sie ersetzt Index und Einstellungen. Der jetzige Stand wird vorher gesichert. PatchHamster beendet sich danach; zurückgespielt wird beim nächsten Start.',
    "BACKUP_CONFIRM_MISSING": '{missing} von {total} Leseordnern gibt es hier nicht:\n{folders}\nBitte danach in den Einstellungen neu wählen.',
    # Einzahl seit Aufgabe 576 (GZ-1 aus Bericht 575): ein Leseordner, der fehlt.
    "BACKUP_CONFIRM_MISSING_ONE": '1 von 1 Leseordner gibt es hier nicht:\n{folders}\nBitte danach in den Einstellungen neu wählen.',
    "BACKUP_CONFIRM_YES": 'Zurückspielen',
    "BACKUP_CONFIRM_NO": 'Abbrechen',
    "BACKUP_PREPARED_TITLE": 'Sicherung vorgemerkt',
    "BACKUP_PREPARED_TEXT": 'Die Sicherung wird beim nächsten Start zurückgespielt.',
    "BACKUP_PREPARED_INFO": 'PatchHamster beendet sich jetzt.',
    "BACKUP_PREPARED_QUIT": 'Beenden',
    "BACKUP_PENDING_TEXT": 'Vorgemerkt ist die Sicherung vom {date}.',
    "BACKUP_PENDING_UNMARK": 'Vormerkung aufheben',
    "BACKUP_PENDING_OTHER": 'Andere Sicherung wählen…',
    "BACKUP_UNMARKED": 'Vormerkung aufgehoben.',
    "BACKUP_RESTORED_TITLE": 'Sicherung zurückgespielt',
    "BACKUP_RESTORED_TEXT": 'Sicherung vom {date} zurückgespielt.',
    "BACKUP_RESTORED_TEXT_UNDATED": 'Die vorgemerkte Sicherung ist zurückgespielt.',
    "BACKUP_RESTORED_BEFORE": 'Der vorherige Stand ist gesichert in: {folder}',
    # Seit Aufgabe 663 (661 F-1 (a), Wortlaut des Beraterchats vom
    # 2026-11-10) nach der Ordnerliste, was nach dem neuen Wählen
    # zurückkommt und was bis dahin nicht zu löschen ist; der Menüname wie
    # ORPHANS_MENU ohne das &. Bis 662 hiess es, die eigenen Zuordnungen
    # kämen zurück - ein selbst gesetzter Autor kommt am neuen Ort nicht
    # zurück (Bericht 661, B-3).
    "BACKUP_RESTORED_MISSING": '{missing} von {total} Leseordnern gibt es hier nicht:\n{folders}\nBitte Leseordner neu wählen. Danach sind Ihre Kategorien und Tags wieder da. Bis dahin bitte nichts unter „Zuordnungen ohne Patch…“ löschen.',
    # Einzahl seit Aufgabe 576 (GZ-1 aus Bericht 575). Seit Aufgabe 663
    # (661 F-1 (a)) nach der Ordnerliste derselbe Satz wie die Mehrzahl.
    "BACKUP_RESTORED_MISSING_ONE": '1 von 1 Leseordner gibt es hier nicht:\n{folders}\nBitte Leseordner neu wählen. Danach sind Ihre Kategorien und Tags wieder da. Bis dahin bitte nichts unter „Zuordnungen ohne Patch…“ löschen.',
    "BACKUP_ARCHIVE_MISSING": 'Den Archivort „{folder}“ gibt es hier nicht.',
    "BACKUP_RESTORED_SETTINGS": 'Einstellungen öffnen',
    "BACKUP_NOT_RESTORED_TITLE": 'Sicherung nicht zurückgespielt',
    "BACKUP_STILL_PENDING_TEXT": 'Sicherung vom {date} nicht zurückgespielt, sie bleibt vorgemerkt.',
    "BACKUP_STILL_PENDING_TEXT_UNDATED": 'Die vorgemerkte Sicherung wurde nicht zurückgespielt, sie bleibt vorgemerkt.',
    "BACKUP_STILL_PENDING_BUSY": 'Der Index war belegt.',
    "BACKUP_STILL_PENDING_SPACE": 'Zu wenig Platz in „{folder}“.',
    "BACKUP_STILL_PENDING_AGAIN": 'Beim nächsten Start wird es noch einmal versucht.',
    "BACKUP_EXCHANGE_FAILED_TEXT": 'Sicherung vom {date} konnte nicht zurückgespielt werden.',
    "BACKUP_EXCHANGE_FAILED_TEXT_UNDATED": 'Die vorgemerkte Sicherung konnte nicht zurückgespielt werden.',
    "BACKUP_ROLLED_BACK_TEXT": 'Ein früheres Zurückspielen wurde unterbrochen.',
    "BACKUP_STAGED_DAMAGED": 'Die vorgemerkte Sicherung ist beschädigt und wurde nicht zurückgespielt.',
    # Seit Aufgabe 663 (D-17): „Version“ statt „Fassung“.
    "BACKUP_STAGED_NEWER": 'Die vorgemerkte Sicherung stammt aus einer neueren Version und wurde nicht zurückgespielt.',

    # Ein Index aus einer neueren Programmfassung beim Start (Aufgabe 575,
    # E23; Befund B-d aus Bericht 574): cli/gui.py zeigt ihn statt eines
    # Tracebacks und endet ohne Fenster; die Fassungen stehen nur auf stderr.
    # Seit Aufgabe 663 (D-17): „Version“ statt „Fassung“.
    "START_INDEX_TOO_NEW": 'Dieser Index stammt aus einer neueren Version von PatchHamster und lässt sich hier nicht öffnen.',
    "START_INDEX_TOO_NEW_INFO": 'Bitte PatchHamster aktualisieren oder eine passende Sicherung zurückspielen.',

    "YES": 'ja',
    "NO": 'nein',
}
