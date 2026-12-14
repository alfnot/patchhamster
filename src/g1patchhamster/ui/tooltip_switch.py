"""Whether tooltips are shown - all of them, in one place (Aufgabe 757).

The Auftraggeber wished for a setting that switches the tooltips off
(2026-11-28). Decided on the HALT of 757: **all of them**, Qt's own too
(F-1 (a)); **centrally**, by one event filter on the application, taking
effect at once (F-2 (a)).

How: every tooltip of the program comes up through an event of type
`QEvent.Type.ToolTip` - a widget with `setToolTip` shows it in its own
`event()`, an item view asks its delegate (`helpEvent`) and its model
(`ToolTipRole`) from its viewport's, a menu from its own, and the four
places that call `QToolTip.showText` themselves do it inside such an event
(`delegates.py`, `connect_button.py`; held so by
`tests/test_tooltips_757.py`). A filter installed on the application sees
every event before the object it is meant for, so swallowing that one type
there stops all of them. **The texts stay set**: nothing that writes a
tooltip changes, and what reads one - a screen reader, a test - still finds
it.

The switch is read at every event, so it takes effect at once; switching
off also hides a tooltip that is on show.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QEvent, QObject
from PySide6.QtWidgets import QToolTip


class _Gate(QObject):
    """The filter: swallows `ToolTip` events while `shown` is False."""

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self.shown = True

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's name
        if not self.shown and event.type() == QEvent.Type.ToolTip:
            event.ignore()
            return True
        return False


#: The one filter, kept for as long as the application lives - for the same
#: reason `qt_language` keeps its translators: Qt holds only a pointer.
_gate: _Gate | None = None
#: The application it is installed on; another one (a test that builds its
#: own) gets a filter of its own.
_app: QCoreApplication | None = None


def install(app: QCoreApplication, shown: bool) -> None:
    """Show tooltips or not, from now on, everywhere in `app`.

    Installs the filter once per application and only sets the switch on
    later calls. Switching off hides a tooltip that is on show now.
    """
    global _gate, _app
    if _gate is None or _app is not app:
        _gate = _Gate()
        _app = app
        app.installEventFilter(_gate)
    _gate.shown = bool(shown)
    if not shown:
        QToolTip.hideText()


def shown() -> bool:
    """Whether tooltips are shown at present: True while no filter is
    installed, as Qt has it."""
    return _gate is None or _gate.shown
