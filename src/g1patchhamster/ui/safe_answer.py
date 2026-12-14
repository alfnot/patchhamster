"""Return never gives an answer that writes (decision of the Auftraggeber
of 2026-10-18, Aufgabe 496, 1: "Enter darf nie zerstören").

At the real program "Abbrechen" was not marked in the question before an
own category is deleted, and Return deleted it (B1). Each question that
writes had "Abbrechen" as its default with the focus - but the other
button was an autoDefault button that could take the focus: after a Tab,
or after a press of the mouse on it let go beside it, the focus and the
gold border were on "Löschen" and Return clicked it (measured in all nine
questions, Bericht 496). So the rule is built to hold whatever the focus
does:

- **A question** (`make_safe`): the safe button - "Abbrechen" - is the
  default and has the focus. Every other button is no autoDefault button
  and takes no focus, neither by Tab nor by a click: the focus stays on the
  safe one, and where it is on no button QDialog clicks its default. A
  click on the other button answers as before. Its default is gold also
  while the question is not the active window (`theme`, `QMessageBox
  QPushButton:default`).
- **The tick box of a question** (`QMessageBox.setCheckBox`, set before
  `make_safe`): Return and Enter on it answer with the safe button, as
  everywhere in the question, and do not tick it; Space and a click tick
  it as before. A Tab takes the focus there (Aufgabe 498, K-1): in
  "Ordner entfernen" Return then ticked "Gleich mitlöschen … Das lässt
  sich nicht rückgängig machen." and the question stayed open - measured
  on the real screen; offscreen the box ignored Return and its question
  clicked "Abbrechen".
- **A window with a row of buttons** (`quiet_return`): no button is a
  default and none is an autoDefault button, and Return and Enter never
  reach a button - so they open nothing and change nothing there; a click
  and Space work as before. Until Aufgabe 496 Qt made the first button
  the default - Return in "Eigene Kategorien…" asked for a new one (B2).

**On the real screen Return presses every button that has the focus**
(measured, Bericht 496): on X11 Qt's platform theme names Return and Enter
among the keys that press a button, autoDefault or not; offscreen - where
the tests and every measurement up to Aufgabe 495 ran - it names Space
alone. That is why the button that writes takes no focus at all, and why
a window swallows Return at its buttons rather than only taking their
autoDefault away. A tick box is such a button too.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QDialog, QMessageBox, QPushButton

#: The keys that answer: Return, and Enter of the number block.
RETURN_KEYS = (Qt.Key.Key_Return, Qt.Key.Key_Enter)


def make_safe(box: QMessageBox, safe: QPushButton) -> None:
    """`safe` is what Return answers in `box`, whatever had the focus - also
    its tick box, which is to be set before."""
    for button in box.buttons():
        if isinstance(button, QPushButton) and button is not safe:
            button.setAutoDefault(False)
            button.setDefault(False)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    box.setDefaultButton(safe)
    tick = box.checkBox()
    if tick is not None:
        tick.installEventFilter(_ReturnAnswers(safe, box))


class _ReturnAnswers(QObject):
    """Return and Enter on a tick box click `safe` instead of ticking it."""

    def __init__(self, safe: QPushButton, parent: QObject) -> None:
        super().__init__(parent)
        self._safe = safe

    def eventFilter(self, watched, event) -> bool:
        if (event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)
                and event.key() in RETURN_KEYS):
            event.accept()
            if event.type() == QEvent.Type.KeyPress and not event.isAutoRepeat():
                self._safe.click()
            return True
        return super().eventFilter(watched, event)


class _SwallowReturn(QObject):
    """Takes Return and Enter away from the buttons it watches."""

    def eventFilter(self, watched, event) -> bool:
        if (event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)
                and event.key() in RETURN_KEYS):
            event.accept()
            return True
        return super().eventFilter(watched, event)


def quiet_return(dialog: QDialog) -> None:
    """Return does nothing in `dialog`: none of its buttons is a default,
    and none takes Return or Enter. Called once its buttons are built."""
    swallow = dialog.findChild(_SwallowReturn) or _SwallowReturn(dialog)
    for button in dialog.findChildren(QPushButton):
        button.setAutoDefault(False)
        button.setDefault(False)
        button.installEventFilter(swallow)


def quiet_buttons(*buttons: QPushButton) -> None:
    """Return and Enter press none of `buttons` - buttons outside a dialog
    that Tab reaches, like those of the notice strip (Aufgabe 536, B6): no
    default, no autoDefault, and the two keys swallowed at each, which on
    the real screen would otherwise press the one with the focus."""
    for button in buttons:
        button.setAutoDefault(False)
        button.setDefault(False)
        button.installEventFilter(_SwallowReturn(button))
