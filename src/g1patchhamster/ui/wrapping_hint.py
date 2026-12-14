"""A word-wrapped label that keeps room for every line it has.

Its own module since Aufgabe 375, when the "Ordner" sub-dialog needed it as
well: `settings_dialog` imports `root_dialog`, so the class could not stay
in the first and be used by the second.
"""

from __future__ import annotations

from PySide6.QtWidgets import QLabel


class WrappingHint(QLabel):
    """A wrapped explanation that keeps room for every line it has.

    Qt asks a word-wrapped `QLabel` for a size hint before it knows how
    wide the label will be, and the hint it gets back is computed from a
    width Qt guesses. When the real width turns out narrower, the label
    has fewer pixels than its text needs and the last lines are simply
    not drawn - measured in Aufgabe 334 at 68px of label for 85px of
    paragraph, which is the same way the detail panel once squeezed a
    136px label into 67px. A dialog that is a window of its own grows to
    its layout's minimum and no further, and there a plain wrapped label
    counts as one line: the "Ordner" sub-dialog gave its read-and-written
    warning 26px of the 51px it needs (Bericht 374, C.4).

    Asking again at the width the label actually got is the whole fix.
    It is a widget rather than a call at build time because the width is
    only known once, and again after every resize.
    """

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def setText(self, text: str) -> None:
        # A new text at the same width is a new number of lines - the
        # language switch changes it without any resize (Aufgabe 373, S2).
        super().setText(text)
        self._fit()

    def _fit(self) -> None:
        # The old minimum goes first: `heightForWidth` never answers less
        # than it (measured, Aufgabe 373). Set only from `setText` it was
        # cleared there, and a label made wider in `resizeEvent` kept the
        # height of the narrowest width it had had - 85px for 51px of
        # paragraph (Aufgabe 375, O4).
        self.setMinimumHeight(0)
        self.setMinimumHeight(self.heightForWidth(self.width()))
