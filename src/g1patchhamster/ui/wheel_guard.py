"""The mouse wheel and the drop-downs (Aufgabe 495, Punkt 9; decision of the
Auftraggeber of 2026-10-18).

**A drop-down changes its value by the wheel only when it is meant**: when
it has the keyboard focus - it was clicked, or reached by Tab - or its list
is open. Anywhere else the wheel goes on to the view around it, which
scrolls: a turn of the wheel over the detail panel changed the category of
a patch whenever the pointer passed over the field on its way down.

Every drop-down of the program is handed to `guard` where it is made - the
four of today: `ui/detail.py` `Chooser` (categoryChooser, termChooser,
tagChooser), `ui/settings_dialog.py` languageChoice; the fifth,
`ui/main_window.py` slotBox, gave way to the slot buttons in Aufgabe 528.
Two parts:

* **No focus from the wheel.** A QComboBox has `Qt.WheelFocus`: the wheel
  itself gives it the focus before the event reaches it, and the field would
  then take the very turn that was meant for the view. `guard` gives it
  `Qt.StrongFocus` - Tab and click, as every other field. A drop-down made
  without `guard` keeps `WheelFocus`, and
  tests/test_ui_wheel_495.py finds it.
* **Without the focus, and with the list closed, the wheel is passed on**:
  an event filter on the field leaves the event unaccepted, so Qt hands it
  to the parent widgets until one takes it - the scroll area of the panel,
  the list of the dialog.

**On the field, not on the application.** The first build of Aufgabe 495
filtered every event of the application: a Python call for each, and
tests/test_ui_gui.py took 19.0 s instead of 9.1 s (measured, Bericht 495).

With the focus, the field's own wheel handling runs as before - the
guarded row of `Chooser` (Aufgabe 491, S-2) included. The open list is a
window of its own and never comes here.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QApplication, QComboBox

#: The one filter every guarded field shares; made with the first field.
_filter: "WheelGuard | None" = None


def takes_wheel(box: QComboBox) -> bool:
    """Whether a turn of the wheel over `box` is meant for it: it has the
    keyboard focus (or its line edit has), or its list is open."""
    return box.hasFocus() or box.view().isVisible()


class WheelGuard(QObject):
    """The event filter `guard` puts on a drop-down."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (event.type() == QEvent.Type.Wheel and isinstance(watched, QComboBox)
                and not takes_wheel(watched)):
            # Unaccepted and not delivered: Qt passes it to the parent.
            event.ignore()
            return True
        return False


def guard(box: QComboBox) -> QComboBox:
    """Let `box` take the wheel only with the focus or its list open, and
    the focus only by click and Tab. Returns `box`."""
    global _filter
    if _filter is None:
        _filter = WheelGuard(QApplication.instance())
    box.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    box.installEventFilter(_filter)
    return box
