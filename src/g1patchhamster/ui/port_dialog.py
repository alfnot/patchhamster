"""Choosing the one MIDI port this app may talk to.

Built and laid out after `root_dialog.py`, which is the other dialog that
asks one question and writes one answer: same margins and spacing, the
same Cancel-then-Apply button row, the same `objectName`s so the tests can
find the parts, and the same rule that nothing is stored unless the user
confirms.

**It shows the names and does nothing else.** The list is handed in - this
dialog neither reads the sequencer nor opens a port nor sends a byte
(Aufgabe 165). What happens *after* a port is chosen is Aufgabe 166's, and
the connect button of Auftrag Abschnitt 126.2 is where it will happen.
**PatchHamster's own inputs are left out** (Aufgabe 510, B5): a running
pre-listen server holds two that every listing of outputs shows -
`ports.is_own_port`, by the name.

**Nothing is ever preselected**, not even a port already remembered, and
`Apply` stays dead until a row is clicked. A preselected row in a list of
two is a decision the app made looking like one the user made, and the one
decision this app is not allowed to make is which instrument gets a SysEx
block (Abschnitt 126.6).

**And that is why the choice hangs on the *selection* and not on the
current row**, which is a distinction Qt makes and a first version of this
file did not. Measured while taking the screenshot for Aufgabe 165: a
`QListWidget` that is given focus sets its current row to 0 on its own,
so a dialog that read `currentRow()` reported `Midi Through` as chosen the
moment it appeared, with nothing selected and nobody having clicked. The
tests missed it because none of them called `show()`; one does now. The
initial focus therefore goes to `Cancel` as well - a focus rectangle on
the first row is Qt's and harmless, but it is one less thing that looks
like a choice.

**Since Aufgabe 509 one more entry can stand above the ports: "Animatek
NME"** (W14, decisions B1 to B3 of 2026-10-20 and 2026-10-21). Chosen,
a preview goes through NME's bridge instead of a MIDI port. It stands
there **always** when the window has a way to NME, with what the bridge
said when the dialog opened ("bereit" / "nicht erreichbar" since
Aufgabe 510 - the window asks, as it lists the ports, and hands the
answer in), and it can be chosen either way. Under it the hint, shown
only while an NME entry is selected.

**Since Aufgabe 539 the entry needs no port**: PatchHamster finds it from
NME's events (Weg A of Bericht 538, D1). Up to 538 a port field 1-8 stood
under the entry and `Apply` needed a port. Entries `Animatek NME · Port N`
stand under the first one only when the window found several synths in
NME, one for each, or when NME's events no longer tell (the "Rückfall"
of D1) - then ports 1 to 8 (the Auftraggeber's answer to F2). What is
written: the way and the port, 0 for the first entry
(`Settings.set_preview_route`); the remembered MIDI port stays as it was.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from g1patchhamster.hardware.nme import NME_PORTS, SynthPorts
from g1patchhamster.midi.ports import Port, is_own_port
from g1patchhamster.ui import connect_button, texts, theme
from g1patchhamster.ui.settings import ROUTE_MIDI, ROUTE_NME, Settings


def nme_ports_to_offer(found: SynthPorts | None) -> tuple[int, ...]:
    """The NME ports the dialog lists under "Animatek NME" (Aufgabe 539).

    >>> nme_ports_to_offer(SynthPorts(((2, "connected"),)))
    ()
    >>> nme_ports_to_offer(SynthPorts(((2, "connected"), (3, "connected"))))
    (2, 3)
    >>> nme_ports_to_offer(SynthPorts((), gaps=True))
    (1, 2, 3, 4, 5, 6, 7, 8)
    >>> nme_ports_to_offer(SynthPorts((), gaps=True, active=2))
    ()

    Several synths: each of them. NME's events no longer telling, and no
    synth at the port NME edits (`SynthPorts.forgotten`, the "Rückfall"
    of Bericht 538, D1): every port, 1 to 8 (the Auftraggeber's answer
    to F2). Otherwise none - one synth, or none at all, is the entry's.
    """
    if found is None:
        return ()
    if len(found.connected) > 1:
        return found.connected
    if found.forgotten:
        return tuple(NME_PORTS)
    return ()


class PortDialog(QDialog):
    """Ask which port, and remember the answer on `Apply`.

    `ports` is what `ports.output_ports` returned; `settings` is where the
    answer goes. Both are handed in rather than fetched, for the reason
    every dialog in this package is: otherwise the suite would read the
    machine's sequencer and write the settings of whoever runs it.

    `empty_text` is the sentence for an empty list, `PORT_NONE` unless
    the caller knows better - the window hands in `PORT_ALSA_FULL` when
    the listing said the sequencer is full (Aufgabe 425, T2), and
    `PORT_NO_RTMIDI` when `python-rtmidi` would not import (Aufgabe 581), and
    `PORT_NO_SUPRIYA` when `supriya-midi` would not on the Mac and under Windows
    (Aufgabe 621).
    Handed in for the same reason as the list: this dialog does not ask
    why.

    `nme_answers` is whether NME's bridge answered as the window opened
    this (Aufgabe 509): `None` - the window has no way to NME - shows no
    entry; `True` or `False` shows it, with that state. Handed in for the
    same reason again: this dialog opens no socket. `nme_ports` are the
    NME ports to offer under it (Aufgabe 539), the window's reading of
    NME's events; none in the ordinary case of one synth.
    """

    def __init__(self, settings: Settings, ports: tuple[Port, ...],
                 parent=None, *, empty_text: str | None = None,
                 nme_answers: bool | None = None,
                 nme_ports: tuple[int, ...] = ()):
        super().__init__(parent)
        self._settings = settings
        # Not our own inputs (B5): they lead to no synth.
        self._ports = tuple(port for port in ports if not is_own_port(port.name))
        # The NME port of each NME row: 0 for the entry, then its ports.
        self._nme_rows = () if nme_answers is None else (0, *nme_ports)
        # The list rows before the first port.
        self._offset = len(self._nme_rows)
        self.setWindowTitle(texts.PORT_TITLE)
        self.setStyleSheet(theme.stylesheet())
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        hint = QLabel(texts.PORT_HINT)
        hint.setObjectName("mutedText")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self._list = QListWidget()
        self._list.setObjectName("portList")
        if self._offset:
            # Above the ports, always there, always choosable (B3).
            state = texts.PORT_NME_ANSWERS if nme_answers else texts.PORT_NME_SILENT
            self._list.addItem(state.format(entry=texts.PORT_NME_ENTRY))
            for number in self._nme_rows[1:]:
                self._list.addItem(connect_button.nme_port_name(number))
        for port in self._ports:
            # **The whole name, unshortened.** It is what gets stored and
            # what `ports.choose` matches against, so a row that showed
            # less than it stores would be a confirmation of something
            # else - the same reason `ports.Port` keeps the client and
            # port numbers in the first place.
            self._list.addItem(port.name)
        self._list.itemSelectionChanged.connect(self._sync_buttons)
        layout.addWidget(self._list, 1)

        # The hint (B2, Bericht 505, D1), shown while an NME entry is
        # selected. The port field that stood above it up to 538 is gone
        # (Aufgabe 539): the port is found, or chosen as a row.
        self._nme_part = QWidget()
        self._nme_part.setObjectName("nmePart")
        part = QVBoxLayout(self._nme_part)
        part.setContentsMargins(0, 0, 0, 0)
        part.setSpacing(6)
        nme_hint = QLabel(texts.PORT_NME_HINT)
        nme_hint.setObjectName("mutedText")
        nme_hint.setWordWrap(True)
        part.addWidget(nme_hint)
        self._nme_part.setVisible(False)
        layout.addWidget(self._nme_part)

        # Said out loud rather than left as an empty box: "no ports" and
        # "the list has not loaded" look identical otherwise, and on this
        # machine the first is a real state - a sandbox without /dev/snd
        # reaches it, and so does an unplugged interface.
        self._empty = QLabel(texts.PORT_NONE if empty_text is None
                             else empty_text)
        self._empty.setObjectName("mutedText")
        self._empty.setWordWrap(True)
        self._empty.setVisible(not self._ports)
        layout.addWidget(self._empty)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton(texts.PORT_CANCEL)
        cancel.setObjectName("portCancel")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self._ok = QPushButton(texts.PORT_OK)
        self._ok.setObjectName("portOk")
        self._ok.clicked.connect(self.accept)
        buttons.addWidget(self._ok)
        layout.addLayout(buttons)

        # **Not on the list.** A focused QListWidget makes its first row
        # current all by itself - see the module docstring - and a
        # highlighted first row in the opening picture is exactly the
        # preselection this dialog must not show.
        cancel.setFocus()
        self._sync_buttons()

    # --- the fields ----------------------------------------------------

    def _sync_buttons(self, *_args: object) -> None:
        nme = self.chosen_route() == ROUTE_NME
        self._nme_part.setVisible(nme)
        self._ok.setEnabled(self.chosen() is not None or nme)

    def select(self, index: int) -> None:
        """Pick row `index` - also the way a test picks one.

        Nothing calls this at construction time. The list opens with
        nothing selected, and that is the point: see the module docstring.
        """
        self._list.setCurrentRow(index)

    def chosen(self) -> str | None:
        """The name of the selected port, or `None` if none is selected.

        **Selection, not current row.** Qt gives a focused list a current
        row whether or not anybody chose one; only a selection is a
        choice. The two look alike right up to the moment the difference
        stores a port nobody picked.

        The stored string exactly, taken from the `Port` rather than from
        the list item, so that the round trip through the widget cannot
        change so much as a space.
        """
        row = self._selected_row()
        if row is None or row < self._offset:
            return None
        return self._ports[row - self._offset].name

    def chosen_route(self) -> str | None:
        """`ROUTE_NME` with the NME entry selected, `ROUTE_MIDI` with a
        port, `None` with nothing (Aufgabe 509)."""
        row = self._selected_row()
        if row is None:
            return None
        return ROUTE_NME if row < self._offset else ROUTE_MIDI

    def chosen_nme_port(self) -> int | None:
        """The NME port of the selected NME row - 0 for "Animatek NME",
        whose port is found (Aufgabe 539) -, or `None` without one."""
        row = self._selected_row()
        if row is None or row >= self._offset:
            return None
        return self._nme_rows[row]

    def _selected_row(self) -> int | None:
        rows = [index.row() for index in self._list.selectedIndexes()]
        return rows[0] if len(rows) == 1 else None

    # --- the result ----------------------------------------------------

    def accept(self) -> None:
        """Store the chosen name, then close.

        Written on confirmation, not as the row is clicked - unlike
        `settings_dialog.py`, which has no cancel at all. This one has
        one, and a cancel that has already written is a lie.
        """
        if self.chosen_route() == ROUTE_NME:
            port = self.chosen_nme_port()
            # The way and its port, 0 for none; `midi_port` keeps what it
            # holds.
            self._settings.set_preview_route(ROUTE_NME, port)
            super().accept()
            return
        name = self.chosen()
        if name is None:
            # Reachable only if something called `accept` directly; the
            # button is disabled without a selection. Refused rather than
            # storing an empty name, because an empty key means "never
            # chosen" and pressing Apply is not that.
            return
        self._settings.set_midi_port(name)
        # Back from NME to a port: the way is written only when it
        # changes, so a settings file that never saw NME stays as it was.
        if self._settings.preview_route() != ROUTE_MIDI:
            self._settings.set_preview_route(ROUTE_MIDI)
        super().accept()

    def reject(self) -> None:
        """Close and change nothing.

        Explicit, although `QDialog.reject` would do it: nothing is
        written anywhere but in `accept`, and this override is where a
        reader looks to check that.
        """
        super().reject()
