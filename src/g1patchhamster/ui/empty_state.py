"""What the middle column shows when there is nothing to list.

Until now "no rows" meant one of two things and looked like neither: an
empty table with column headers over a grey expanse, and - if the index
file was missing altogether - no window at all, just an exit code and a
line on stderr. For the first start of someone who has just installed
this, that is the wrong answer twice over. They own no archive and have
done nothing wrong.

**Two empty states, not one**, because they call for opposite advice:

* no folders listed at all -> add one
* folders listed, index still empty -> read them

Telling somebody to add a folder when they already added three would be
worse than saying nothing.

**And a third while the first read runs** (Aufgabe 406, B6): no advice at
all - inviting someone to read what is being read for them was what the
window said before.

**And a fourth when everything read was unreadable** (Aufgabe 409, G3-7):
the list holds readable patches only, so it is empty, but "nothing read
yet" would be untrue.

**And a fifth when the read folders were read and hold no file**
(Aufgabe 413, Befund B33): the invitation said "not read yet" and sent
the user to a button that reads them again - to the same nothing.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from g1patchhamster.ui import texts

#: How wide the sentence is allowed to be.
TEXT_WIDTH = 420


class EmptyState(QWidget):
    """A heading, a sentence and one button, centred in the space a list
    would have used."""

    #: The button was pressed. Both states lead to the same place - the
    #: settings - so the window needs one signal rather than two.
    settings_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("emptyState")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(10)
        layout.addStretch(1)

        self._title = QLabel()
        self._title.setObjectName("emptyTitle")
        title_font = QFont()
        title_font.setPointSizeF(title_font.pointSizeF() + 3)
        title_font.setBold(True)
        self._title.setFont(title_font)
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._title)

        self._text = QLabel()
        self._text.setObjectName("mutedText")
        self._text.setWordWrap(True)
        self._text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Wide enough to read, narrow enough that the eye does not have to
        # track back across the whole window between lines. Fixed rather
        # than maximum: a wrapped label reports the height it needs only
        # for a width it actually has, and with a maximum the layout asked
        # about some other width and clipped the sentence to two and a half
        # lines - seen in the first render, not in any test.
        self._text.setFixedWidth(TEXT_WIDTH)
        layout.addWidget(self._text, alignment=Qt.AlignmentFlag.AlignHCenter)

        self._action = QPushButton()
        self._action.setObjectName("emptyAction")
        self._action.clicked.connect(self.settings_requested.emit)
        layout.addWidget(self._action, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(2)

    def _say(self, title: str, text: str, action: str | None) -> None:
        self._title.setText(title)
        self._text.setText(text)
        # No button while there is nothing to do but wait.
        self._action.setText(action or "")
        self._action.setVisible(action is not None)
        # The height a wrapped label needs depends on the text in it, so it
        # is asked for again whenever the text changes rather than once at
        # construction. Both languages differ in length here, and so do the
        # two states.
        self._text.setMinimumHeight(self._text.heightForWidth(TEXT_WIDTH))

    def show_no_folders(self) -> None:
        self._say(texts.EMPTY_NO_FOLDERS_TITLE, texts.EMPTY_NO_FOLDERS_TEXT,
                  texts.EMPTY_NO_FOLDERS_ACTION)

    def show_nothing_read(self, folders: int, unread: int) -> None:
        """`folders` the read folders listed - one has its own sentence -,
        `unread` how many of them no run has read. With some read and some
        not, a sentence of its own says both (Aufgabe 417; Bericht 416,
        G.1 Frage 1, "b"): the invitation counting all of them said every
        one was unread, while the folder list named one read. And a title
        of its own (Aufgabe 418; Bericht 417, G.1 Frage 1, "b"): "nothing
        read yet" above it was untrue."""
        if unread < folders:
            title = texts.EMPTY_NOTHING_READ_MIXED_TITLE
            text = (texts.EMPTY_NOTHING_READ_MIXED_TEXT_ONE.format(count=folders) if unread == 1
                    else texts.EMPTY_NOTHING_READ_MIXED_TEXT.format(count=folders, unread=unread))
        else:
            title = texts.EMPTY_NOTHING_READ_TITLE
            text = (texts.EMPTY_NOTHING_READ_TEXT_ONE if folders == 1
                    else texts.EMPTY_NOTHING_READ_TEXT.format(count=folders))
        self._say(title, text, texts.EMPTY_NOTHING_READ_ACTION)

    def show_reading(self) -> None:
        """The first read is under way; the strip above says how far."""
        self._say(texts.EMPTY_READING_TITLE, texts.EMPTY_READING_TEXT, None)

    def show_unreadable(self, files: int) -> None:
        """Read, but not one file readable (Aufgabe 409, G3-7): "nothing
        read yet" would be untrue. `files` the files read - one has its
        own sentence. The settings are where another folder is added."""
        text = (texts.EMPTY_UNREADABLE_TEXT_ONE if files == 1
                else texts.EMPTY_UNREADABLE_TEXT.format(count=texts.grouped(files)))
        self._say(texts.EMPTY_UNREADABLE_TITLE, text, texts.EMPTY_NOTHING_READ_ACTION)

    def show_read_empty(self, folders: int) -> None:
        """Read, and no file in them (Aufgabe 413, B33): "not read yet"
        would be untrue. `folders` the read folders listed - one has its
        own sentence. The settings are where another folder is added."""
        text = (texts.EMPTY_READ_EMPTY_TEXT_ONE if folders == 1
                else texts.EMPTY_READ_EMPTY_TEXT.format(count=folders))
        self._say(texts.EMPTY_READ_EMPTY_TITLE, text, texts.EMPTY_NOTHING_READ_ACTION)
