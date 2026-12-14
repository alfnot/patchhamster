"""Qt's own dialogs, in the language the rest of the window speaks.

"Open" and "Cancel" in a file dialog, the buttons of a message box, the
context menu of a text field: none of those come from `texts.py`. They are
Qt's, and the only thing that changes them is a QTranslator.

Until now none was installed, so a German window opened a file dialog
labelled "&Open" / "Cancel" - measured, and a mixed-language dialog nobody
had noticed because nobody had looked. Installing one fixes that and gives
the English interface its matching half at the same time.

The `.qm` files ship inside PySide6 (32 languages, 223 KB for German).
`qtbase_en.qm` is 33 bytes and empty, because Qt's source strings are
already English - it is loaded anyway, so the code has one path rather
than a special case, and so switching to English visibly removes the
German rather than leaving it in place.

**Arbeitspaket 10 must carry the translations folder into the bundle.**
Without it the file dialogs quietly revert to English while everything
around them is German - the exact state this module exists to end.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QTranslator

#: The installed translators, kept here for as long as they are in use.
#:
#: Qt does not take ownership: `installTranslator` stores a bare pointer,
#: so a QTranslator that only a local variable referred to is collected by
#: Python and the translation disappears again - silently, and not at the
#: moment of the mistake. A module-level list is the simplest thing that
#: outlives every caller.
_installed: list[QTranslator] = []


def install(app: QCoreApplication, code: str) -> bool:
    """Put Qt's own translation for `code` in place of any earlier one.

    Returns whether a catalogue was actually loaded. False is not an
    error the user needs to hear about: it means Qt ships nothing for
    that language, and its dialogs stay in their source language, which
    is English and readable.
    """
    for translator in _installed:
        app.removeTranslator(translator)
    _installed.clear()

    translator = QTranslator()
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if not translator.load(f"qtbase_{code}", folder):
        return False

    app.installTranslator(translator)
    _installed.append(translator)
    return True


def installed_count() -> int:
    """How many translators this module currently holds. Only a test has
    any business asking - it is how "installing twice does not stack them"
    is checked."""
    return len(_installed)
