"""Everything the G1 needs to be told a patch in its own language.

Built in the order Aufgabe 29 laid out, one commissioned step at a time:

* **A4a** (done, Aufgabe 31): `tools/nme_reference` dumps what Animatek
  NME would upload, so the rest can be checked against something real
  instead of against its own idea of the format.
* **A1** (this, `bitstream.py`): the bit-level reading and writing every
  section is made of.
* **A3**: the sixteen section serialisers.
* **A5**: packetisation and the SysEx envelope.

Nothing in here talks to hardware, and nothing in here sends anything.
"""
