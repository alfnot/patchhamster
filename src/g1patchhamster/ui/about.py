"""The window "Über PatchHamster" (Aufgabe 450; Bericht 449, C.5).

What the program is, which build is running and under which terms it is
passed on - and the source of the reference table it ships. Everything in
it is taken from what the repository says: the name and the subtitle from
the window title, the build from `buildinfo` in the words of the settings
dialog, the copyright line and the sentence on the licence from README.md.
Where the two module catalogues come from - Nomad and G1-Mods, as their
own heads say - since Aufgabe 608 (decision F-2 (a) of 2026-11-01; README.md
names them too). Since Aufgabe 679 (decision F-1 (c) on Bericht 678) the
parts it is built on - Qt, PySide6 with shiboken6, Python, the MIDI
library - with their licences, and the folder THIRD-PARTY-LICENSES the
ready-made packages carry their texts in. Since Aufgabe 739 (D-307 with
Bericht 736, F-6 (a); D-309) the copyright notice of Qt as a line of its
own, right below the program's own copyright line. The source of the reference
table is the paragraph the settings dialog shows below its folder list,
unchanged: a window "Über
PatchHamster" names it (Auftrag Abschnitt 208.3, Frage 11).

**Not in it: where the knowledge of the file format comes from**, which
README.md says. That sentence names the editor whose source it comes from,
and no visible text names that editor
(tests/test_ui_export_target_choice.py,
`test_the_interface_names_no_editor_any_more`; decision of 2026-09-25).

**Not modal, shown with `show()`**, like the settings dialog and for its
reason (`MainWindow._notice`): a modal box waits for a click, and headless
there is nobody to click it. Nothing in here has to be answered before the
work goes on. One at a time (`MainWindow.open_about`).

**As wide as it is, as high as its text.** The paragraphs wrap at a fixed
width; the height follows them and differs between the languages, so it
is fitted again when the language changes (`_fit`). Qt puts a dialog over
the middle of its parent, and it stays where it is put.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from g1patchhamster.ui import texts, theme
from g1patchhamster.ui.branding import app_icon
from g1patchhamster.ui.settings_dialog import build_text

#: README.md, line 3 - a name and a year, the same in every language, so
#: it is not in the language tables. tests/test_ui_menu_bar.py holds the
#: two together.
COPYRIGHT = "Copyright (C) 2026 Fredi Schild"

#: The copyright notice of Qt, PySide6 and shiboken6 (Aufgabe 739; D-307 with
#: Bericht 736, F-6 (a), and D-309: the wording of Bericht 736, C.2, character
#: for character). LGPLv3 4 c) asks for the copyright notice of the library
#: among the notices; the words are the ones Qt shows in its own "About Qt"
#: (Bericht 736, C.2), without a year. English in every language, as Qt's
#: German translation keeps it and like COPYRIGHT, so not in the language
#: tables. tests/test_ui_menu_bar.py holds it.
QT_COPYRIGHT = "Qt, PySide6 and shiboken6: Copyright (C) The Qt Company Ltd. and other contributors."

#: Where "Manual (online)" in the menu "Help" points (Aufgabe 652; decision
#: 650 F-1 (a)): the folder manual/ of the public repository on GitHub,
#: branch main, which shows its README. One address for both languages -
#: the folder holds both. Until the publication the repository is private
#: and empty, and the address leads nowhere (Bericht 652). Not in the
#: language tables, like COPYRIGHT; tests/test_ui_menu_bar.py holds it.
MANUAL_URL = "https://github.com/alfnot/patchhamster/tree/main/manual"

#: The hamster beside the name: a size that ships as a file of its own
#: (`branding.ICON_SIZES`).
ICON_PX = 64

#: Wide enough for the longest unbroken line - the build's identifier with
#: " · geändert" beside the picture - and narrow enough for the paragraphs
#: to read as paragraphs.
WIDTH = 540


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(theme.stylesheet())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 14)
        layout.setSpacing(10)

        head = QHBoxLayout()
        mark = QLabel()
        mark.setObjectName("aboutMark")
        mark.setPixmap(app_icon().pixmap(ICON_PX, ICON_PX))
        head.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        beside = QVBoxLayout()
        self._name = QLabel()
        self._name.setObjectName("aboutName")
        font = self._name.font()
        font.setPointSizeF(font.pointSizeF() * 1.5)
        font.setBold(True)
        self._name.setFont(font)
        beside.addWidget(self._name)
        self._subtitle = QLabel()
        self._subtitle.setObjectName("aboutSubtitle")
        beside.addWidget(self._subtitle)
        # The same information as at the bottom of the settings dialog, in
        # the same style rule and to be marked like there: it is wanted
        # when it has to go into a report of a fault.
        self._build_info = QLabel()
        self._build_info.setObjectName("buildInfo")
        self._build_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        beside.addWidget(self._build_info)
        head.addLayout(beside, 1)
        layout.addLayout(head)

        # Six paragraphs - the copyright line, the copyright notice of Qt
        # (Aufgabe 739), the licence, the parts it is built on and their
        # licences (Aufgabe 679), where the module catalogues come from
        # (Aufgabe 608), the source of the reference table -, set back like
        # the hints of the settings dialog (`mutedText`): the name above
        # them is what the window is about.
        self._paragraphs: list[QLabel] = []
        for _ in range(6):
            paragraph = QLabel()
            paragraph.setObjectName("mutedText")
            paragraph.setWordWrap(True)
            layout.addWidget(paragraph)
            self._paragraphs.append(paragraph)

        # A button of the program's own wording - Qt's standard button
        # would write "Schließen".
        self._close = QPushButton()
        self._close.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self._close)
        layout.addLayout(buttons)

        self.retranslate()

    def retranslate(self) -> None:
        """Every text again, from the active language - called by the
        window after a switch (`MainWindow.change_language`), as for the
        settings dialog."""
        self.setWindowTitle(texts.ABOUT_TITLE)
        _name, _, subtitle = texts.WINDOW_TITLE.partition(" — ")
        self._name.setText(texts.HEADER_BRAND)
        self._subtitle.setText(subtitle)
        self._build_info.setText(build_text())
        self._build_info.setToolTip(texts.SETTINGS_BUILD_TOOLTIP)
        for paragraph, text in zip(self._paragraphs, (
                COPYRIGHT, QT_COPYRIGHT, texts.ABOUT_LICENSE, texts.ABOUT_THIRD_PARTY,
                texts.ABOUT_SOURCES, texts.SETTINGS_REFERENCE_TABLE_NOTE)):
            paragraph.setText(text)
        self._close.setText(texts.SETTINGS_CLOSE)
        self._fit()

    def _fit(self) -> None:
        """The fixed width, and the height the text needs at it. Asked of
        the layout for that width: `adjustSize` asks the paragraphs how
        high they would like to be without saying how wide they are, and
        after a switch to a language with longer paragraphs one of them
        was cut by a line (measured, Aufgabe 450). A window does not hold
        its layout to a height for a width by itself either, so the size
        is fixed."""
        self.layout().activate()
        self.setFixedSize(WIDTH, self.layout().totalHeightForWidth(WIDTH))
