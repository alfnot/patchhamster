"""All user-visible text, in every language the interface speaks.

Auftrag Abschnitt 4 asked for the texts to be *externalisable* from the
start; since 2026-08-11 they are actually external, because the people who
would use this are reachable through the English-speaking Nord Modular
forums and the language stopped being a side issue.

**Nothing at the 142 call sites changed.** They read `texts.FILTER_TAGS`
as they always did; a module-level `__getattr__` (PEP 562) answers from
whichever language is active. That was worth choosing over Qt's own
`tr()`/`.ts`/`.qm` machinery for four reasons:

1. The expensive half of translating an application - getting the strings
   out of the code - was done years before it was needed. 130 named
   constants in one place, and no German literal anywhere else in `ui/`.
2. `tr()` would mean touching all 142 sites and trading named constants
   for source-string literals. A typo in a literal then falls back to the
   untranslated text in silence, where a typo in a name raises.
3. `.ts`/`.qm` puts `pylupdate6` and `lrelease` into the build, and
   Arbeitspaket 10 would have to ship binary artefacts and keep them in
   step. A dict is simply part of the package.
4. No plural machinery is needed here.

Measured cost of the indirection: 184 ns per lookup against 18 ns for a
module global. At roughly a hundred lookups per repaint that is 0.02 ms -
below anything a person can perceive, and far below the 26 ms a single
filter click already takes.

**Qt's own dialogs are a separate matter.** "Open"/"Cancel" in a file
dialog come from Qt, not from here, and only a QTranslator can change
them - see `cli/gui.py`.
"""

from __future__ import annotations

from g1patchhamster.ui import texts_de, texts_en

#: Code -> table. The code is what lands in the settings file, so it stays
#: a short ISO tag rather than a display name.
LANGUAGES = {
    "de": texts_de.TEXTS,
    "en": texts_en.TEXTS,
}

#: What the interface speaks until somebody chooses otherwise. English
#: since Aufgabe 556: the archive goes to people outside the German-speaking
#: world, and a first start should be readable for them; German stays one
#: choice away in the settings, and a stored choice wins. Deliberately not
#: the system language: the Auftraggeber asked to choose consciously rather
#: than be guessed at.
DEFAULT_LANGUAGE = "en"

#: Shown in the settings drop-down. In each language's own name, not
#: translated - "Deutsch" is what a German speaker looks for in a list,
#: whatever language the surrounding dialog happens to be in.
LANGUAGE_NAMES = {
    "de": "Deutsch",
    "en": "English",
}

_active = DEFAULT_LANGUAGE


def set_language(code: str) -> None:
    """Switch the language for every later lookup.

    Raises on an unknown code rather than falling back: a silent fallback
    would mean a settings file with a typo in it quietly showing the
    default language forever, and the one thing worse than the wrong
    language is not being told which one you are getting.
    """
    if code not in LANGUAGES:
        raise ValueError(f"unknown language: {code!r}")
    global _active
    _active = code


def language() -> str:
    return _active


def available() -> list[str]:
    """Codes in a stable order, for the settings drop-down."""
    return list(LANGUAGES)


def _text(name: str):
    return LANGUAGES[_active][name]


def __getattr__(name: str):
    """Serve `texts.SOME_NAME` from the active language.

    Only reached when normal attribute lookup fails, so the functions
    below and the module's own globals are unaffected.
    """
    try:
        return LANGUAGES[_active][name]
    except KeyError:
        raise AttributeError(f"no text named {name!r}") from None


def __dir__() -> list[str]:
    # So that dir(texts) and tab-completion still list the texts.
    return sorted({*globals(), *LANGUAGES[_active]})


# --- lookups that take a key ------------------------------------------
# These read the active table rather than closing over one, or a language
# switch would leave them answering in the previous language.


def oberkategorie_label(key: str) -> str:
    """Display name for an Oberkategorie.

    The keys are the archive's own folder names (Auftrag Abschnitt 1) and
    already English - `Bass`, `Synth`, `Pad`. `EmulationsOfInstruments`
    gets a reading, in both languages, because it is a run-on identifier
    rather than a word, and so does `MyPatches`, the fixed key of the
    user's own categories - "Eigene Kategorien" / "My categories" (Etappe
    I, Aufgabe 489). `Synth` is shown as "Other" since Aufgabe 533 (E1),
    the key unchanged. Anything unlisted shows unchanged.
    """
    return _text("OBERKATEGORIE_LABELS").get(key, key)


def group_label(key: str) -> str:
    """The heading of a group of the column browser's left list
    (categorize/begriffe.GROUPS, Aufgabe 533): "Synth" in both languages."""
    return _text("GROUP_LABELS").get(key, key)


#: Between the steps of a path: "Keys › Organ › Leslie".
PATH_SEPARATOR = " › "


def term_path(oberkategorie: str, begriff: str | None = None,
              feinbegriff: str | None = None) -> str:
    """An entry of the column browser as a path from its Oberkategorie:
    "Synth › Moog", "Keys › Organ › Leslie", "Synth › ohne Begriff ›
    Bright" - and "Synth › ohne Begriff" for the entry without a Begriff.

    One wording for the places that name an entry away from its row:
    the tooltip of a Feinbegriff (ui/browser.py) and the detail panel
    (ui/detail.py; decision of 2026-10-10 on Bericht 432, Frage 9 (c)) -
    and the filter line under the browser up to Aufgabe 498.
    """
    steps = [oberkategorie_label(oberkategorie),
             _text("BROWSER_NO_TERM") if begriff is None else begriff]
    if feinbegriff is not None:
        steps.append(feinbegriff)
    return PATH_SEPARATOR.join(steps)


def counted(categories: int, tags: int, authors: int = 0, rejected: int = 0) -> str:
    """Categories, tags and authors by hand counted apart, in words: "1
    Kategorie", "3 Tags", "2 Kategorien und 3 Tags", "1 Kategorie, 2 Tags
    und 1 Autor" - a part that is 0 is left out (decision of 2026-10-14
    after the visual check of Aufgabe 451; the authors since Aufgabe 464;
    the rejections of automatic categories since Aufgabe 596, "1
    entfernte Kategorie" since 597). Thousands as `grouped` writes them. All 0 gives the
    categories' wording with 0."""
    parts = []
    if categories or not (tags or authors or rejected):
        parts.append(_text("COUNT_CATEGORY_ONE") if categories == 1
                     else _text("COUNT_CATEGORIES").format(count=grouped(categories)))
    if tags:
        parts.append(_text("COUNT_TAG_ONE") if tags == 1
                     else _text("COUNT_TAGS").format(count=grouped(tags)))
    if authors:
        parts.append(_text("COUNT_AUTHOR_ONE") if authors == 1
                     else _text("COUNT_AUTHORS").format(count=grouped(authors)))
    if rejected:
        parts.append(_text("COUNT_REJECTED_ONE") if rejected == 1
                     else _text("COUNT_REJECTED").format(count=grouped(rejected)))
    return joined(parts)


def joined(parts: list[str]) -> str:
    """"A", "A und B", "A, B und C" - in the active language."""
    if len(parts) < 2:
        return "".join(parts)
    return _text("COUNT_AND").format(first=", ".join(parts[:-1]), second=parts[-1])


def collection_label(key: str) -> str:
    return _text("COLLECTION_LABELS").get(key, key)


def confidence_label(key: str) -> str:
    return _text("CONFIDENCE_LABELS").get(key, key)


def provenance_label(key: str) -> str:
    return _text("PROVENANCE_LABELS").get(key, key)


def grouped(n: int) -> str:
    """50681 -> 50’681 in German, 50,681 in English (Entscheid L3 of
    2026-10-07, Aufgabe 404).

    The separator belongs to the language, not to the system. Until
    Aufgabe 404 it was `f"{n:n}".replace(",", "'")`, which asks the C
    library's LC_NUMERIC - set from the system by QApplication - and so
    gave "’" under de_CH in both languages, "'" under en_US, and nothing
    at all without Qt (measured, Bericht 404, B.1).
    """
    return f"{n:,}".replace(",", _text("THOUSANDS_SEPARATOR"))


def signal_label(key: str | None) -> str:
    """Display name for a cable's signal type.

    The keys are the catalog's own (`catalog.signal_types()`), so this
    table names the four that carry patches - audio, control, logic,
    master-slave - and folds the rest together. The rest is 0.4% of the
    archive's cables: user1, user2, none, and four cables whose colour is
    outside the table altogether.
    """
    return _text("SIGNAL_LABELS").get(key or "", _text("DETAIL_SIGNAL_OTHER"))
