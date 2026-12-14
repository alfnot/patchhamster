"""What the four slots are called where a person can see them.

Aufgabe 132. The G1 has four slots. Internally they are `0-3`, and that is
what `--slot` takes, what the packet header carries in its two lowest bits
and what every function in this tree passes around. **The instrument uses
none of those numbers: its front panel is lettered `A B C D`** - looked at
on the device by the Auftraggeber, AUFTRAG.md Abschnitt 120.

**The letters are not new here, only newly reachable.** They have been in
this tree since 2026-08-06, in `hardware/nme.py`, because NME's control
socket names its slots the same way and its own refusal reads `slot must
be 0-3 (A-D)`. That is the accident this module undoes. The letters sat
inside the socket client, so the second place that needed them -
`sysex/packets.py`, which talks to the instrument over MIDI and knows
nothing about NME - could not reach them without the SysEx layer depending
on a TCP client it has no other use for. Two independent ways to the same
box; neither should have to import the other. The letters belong to the
instrument, not to the protocol that happened to mention them first, so
they sit one level up where both paths can see them.

**One list, and never a second.** That is the whole reason for moving it
rather than copying it: a second tuple of four letters somewhere else
would agree with this one right up until the day it did not.
"""

from __future__ import annotations

#: Slot `0-3` to the letter on the front panel.
#:
#: **This replaces a constant that added one instead** (`FRONT_PANEL_OFFSET`
#: in `sysex/packets.py`, removed by Aufgabe 132), and AUFTRAG.md 120.3
#: separates what that constant knew from what it assumed. Measured, twice,
#: at the instrument on 2026-08-23 (105.4): sent with `--slot 3`, and the
#: **fourth** slot of the G1 showed `error` afterwards; the second run
#: finished cleanly, so it was not a side effect of the crash. That
#: *ordinal* still holds and is what `SLOT_NAMES[3] == "D"` rests on. Only
#: the *name* was assumed - the note called that fourth slot "4", and the
#: next sentence read it back as a front-panel legend.
SLOT_NAMES = ("A", "B", "C", "D")
