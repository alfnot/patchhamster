"""Hardware conversation, behind one interface (Auftrag Abschnitt 3).

Nothing outside this package may import `socket` to talk to NME, and
nothing inside the rest of the application may assume hardware is present:
Auftrag Abschnitt 8 requires indexing, classifying, searching and browsing
to work without the G1 or a running NME.
"""
