"""The MIDI end: packets onto a chosen port, and nothing chosen for you.

Step A6, and the first code in this project that can put bytes on a wire
a synthesizer might be listening to. Everything above it - the parser, the
serialiser, the packetiser, `run_transfer` - has been safe by construction
because it produced values and never sent them. That stops here, so this
package is built around the two rules that follow from it:

**The port is always named out loud, never found.** There is no first
port, no default, no guess. `ports.choose` takes what the caller asked
for and either matches exactly one port or refuses with the list. The
reason is that a G1 has no safe slot: every upload overwrites whatever
sits in the target slot, and a port picked by position is a patch
overwritten on whichever device happened to enumerate first.

**A G1 is recognised by listening, never by its name.** Aufgabe 74 settled
that: the port name belongs to the interface, not to the instrument. On
the development machine the port is called "USB Uno MIDI Interface MIDI 1"
and the word Nord appears nowhere in it. `detect.py` therefore listens for
traffic only a G1 emits, and sends not one byte to do it.

The split inside the package follows the two rules:

* `ports.py` - what exists, and choosing exactly one of it.
* `supriya.py` - `supriya-midi` in the shape of `rtmidi`, for the Mac and
  Windows (Aufgabe 620).
* `sender.py` - the callable `run_transfer` wants, with the pacing from
  `AckPolicy`, plus the dry run that prints instead of sending.
* `ack.py` - the other direction: what the synth says back to a packet,
  and the three outcomes a wait can have. Since Aufgabe 83 it is what
  makes `WAIT_FOR_EACH_ACK`, the default policy, executable at all.
* `detect.py` - the recognition, and the gate that consumes it.
* `fake.py` - a backend without hardware, for the tests, in the same
  spirit as `hardware/fake.py`.

The MIDI library is an optional dependency (`pip install
g1patchhamster[midi]`): `python-rtmidi` under Linux, `supriya-midi` on the Mac
and under Windows. Importing this package must not require it, and
does not: the import happens inside `ports.rtmidi()`, so the rest of the
application - indexing, classifying, browsing (Auftrag Abschnitt 8) -
still runs on a machine with no MIDI stack at all.
"""
