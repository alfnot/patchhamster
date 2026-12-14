"""Re-reading the listed folders at startup, off the drawing thread.

The window has to be usable the moment it appears. Re-reading the second
root costs ~0.17 ms per file, which is nothing, but the classification
that has to follow costs 2.5 s over the whole index - and it has to be
the whole index, because the hash transfer (Auftrag Abschnitt 10) needs
the archive as donor. On the drawing thread that is 2.5 s of frozen
window on every start.

So: a worker asks the cheap question first (has anything changed at all -
~2 ms for 500 files, 38 ms for 7455), and only pays the 2.5 s when the
answer is yes. Nothing at all happens when no folder is configured.

**One fingerprint per folder** (step 8). A single one over the whole list
would have meant re-reading five folders because one of them gained a
file. They are stored under one meta key as a mapping, so adding or
removing a folder does not leave orphaned keys behind - and a folder that
leaves the list simply stops appearing in it.

**Folders with `rescan` off are not re-read here.** The archive is
indexed by `g1patchhamster-index`, which takes minutes over 50681 files;
doing that on every window start would be a different program. Until
Aufgabe 306 this was keyed on `protected`; since β makes every read
folder protected, it is a property of its own (index/roots.Root). Two
exceptions: such a folder with no rows, and another VECTOR_FORMAT (`_work`).

**The worker opens its own database connection.** SQLite connections
belong to the thread that created them; handing MainWindow's across would
work until it silently did not. The worker also does the row loading
(0.46 s for 50681 rows) so the drawing thread only swaps a finished list
into the model.

This is the one place the application writes to the index without the
user having asked for something specific. It writes only to the index -
never to a patch file, in either folder (Auftrag Abschnitt 7: saving
belongs to NME).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from shiboken6 import isValid

from g1patchhamster.categorize.pipeline import CLASSIFICATION_FORMAT, run_pipeline
from g1patchhamster.categorize.reference import table_checksum, table_damage
from g1patchhamster.index.build import (
    THIRD_LEVEL_FORMAT,
    TREE_FORMAT,
    adopt_third_level,
    adopt_trees,
    index_roots,
)
from g1patchhamster.index.db import (
    META_CLASSIFICATION_FORMAT,
    META_OWN_FINGERPRINT,
    META_REFERENCE_TABLE,
    META_THIRD_LEVEL_FORMAT,
    META_TREE_FORMAT,
    META_VECTOR_FORMAT,
    drop_unlisted_collections,
    get_meta,
    open_db,
    rows_per_collection,
    set_meta,
)
from g1patchhamster.index.roots import Root, folder_fingerprint
from g1patchhamster.modules.similarity import VECTOR_FORMAT
from g1patchhamster.ui.data import load_rows


#: What a run that did something was (Auftrag Abschnitt 210.4: the four
#: cases; the fourth, "nothing to do", is the signal `unchanged`). Carried
#: by `progress`, `classifying`, `classify_progress` and `rows_ready`, so
#: the window can say which of them it is from the first message on.
#: The first read: the index held no row before the run.
FIRST_READ = "first_read"
#: Folders read into an index that held rows already - a folder changed,
#: was added or removed, "refresh now" was pressed, or the structure
#: vectors are of another VECTOR_FORMAT.
UPDATE = "update"
#: Only classified again, nothing read: the rules (CLASSIFICATION_FORMAT,
#: or adopt_trees took that stamp) or the reference table (N3) differ, and
#: nothing else does (Bericht 402, G.1 Frage 2). Also a run that read and
#: found no file while they, or the VECTOR_FORMAT, differ (Aufgabe 409,
#: Entscheid G3-2) - when nothing changed in the folders: nothing removed,
#: no row gone (Aufgabe 410, Entscheide E1 and E2).
RECLASSIFY = "reclassify"
#: Read folders were taken out of the list - or are listed and no longer
#: read (Aufgabe 429, Entscheid D1) - and nothing else changed:
#: nothing read, their rows dropped, the rest classified again - the
#: classification of a row depends on its twins in other folders (Aufgabe
#: 406, Entscheid G1-6; Bericht 406, B.3). Also when a read at once found
#: no file (Aufgabe 409, Entscheid G3-5) - with other rules, a table or a
#: VECTOR_FORMAT too, then with the addition (Aufgabe 410, Entscheid E1).
#: And when read folders were removed, the index is empty and the read
#: found no file - a first read by the index, but not by what happened:
#: without the addition, rules or no rules (Aufgabe 411, Entscheid F1).
REMOVED = "removed"


@dataclass(frozen=True)
class RunOutcome:
    """What `rows_ready` says about the run besides the rows and the count."""

    kind: str
    #: A new program version or table was one reason for a run that read
    #: (Entscheid L1 of 2026-10-07): another VECTOR_FORMAT, or folders to
    #: read and another CLASSIFICATION_FORMAT or table at once. Never for
    #: a first read - an empty index has no older version to differ from.
    #: Always true of RECLASSIFY, whose message says so in any case.
    new_version: bool
    #: How many read folders left the list or are no longer read, for
    #: REMOVED - its English message has a singular (Entscheid G1-6).
    removed: int = 0


def _stored_fingerprints(conn) -> dict[str, str]:
    """What the last run recorded, or nothing it can use.

    A mapping under one key rather than a key per folder: adding and
    removing folders would otherwise leave orphaned keys nobody deletes.
    Anything unreadable - a value from before step 8, when this held a
    single fingerprint string - counts as "no record", which makes the
    first run after the change do the work once and then settle.
    """
    raw = get_meta(conn, META_OWN_FINGERPRINT)
    if not raw:
        return {}
    try:
        stored = json.loads(raw)
    except ValueError:
        return {}
    return stored if isinstance(stored, dict) else {}


def _row_count(conn) -> int:
    """Every row of the index, readable or not."""
    return conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]


def read_folder_key(root: Root) -> tuple[str, str]:
    """A read folder as `RescanController.read_folders` names it: label and
    path, so a folder listed again under the same label elsewhere is
    another one."""
    return root.label, str(root.path)


class RescanController(QObject):
    """Starts the re-read and reports what came of it.

    Three outcomes, deliberately distinct: `rows_ready` when the folder
    changed and the list must be replaced, `unchanged` when the cheap
    check said nothing to do - or a run read no file and dropped no row,
    which leaves the list as it is too (Aufgabe 407, G2-1/2) - and
    `failed` when something went wrong (`nothing_read` is the quiet case
    after "refresh now", Aufgabe 409) -
    which must never take the window with it, because the archive part of
    the app works perfectly well without the second folder.
    """

    #: The complete new row list, loaded in the worker; the files read in
    #: this run, readable or not (0 when it only classified); and the
    #: RunOutcome. A slot taking two arguments still gets the first two.
    rows_ready = Signal(object, int, object)
    unchanged = Signal()
    #: "Refresh now" read no file, dropped no row and met no new rules or
    #: table: nothing classified, the list stays - but the press is
    #: answered, unlike a start that comes to the same (Aufgabe 409,
    #: Entscheid G3-1; the quiet rule G2-1/2 stays for every other run).
    nothing_read = Signal()
    failed = Signal(str)
    #: (kind, files done, files total) while the folders are being read -
    #: one count over every file of every folder this run reads (Aufgabe
    #: 404, Entscheid L2), `kind` FIRST_READ or UPDATE. Only for runs big
    #: enough to be worth saying anything about - see
    #: index/build.PROGRESS_FLOOR. Queued across the thread boundary like
    #: every other signal here, and capped at 100 emissions per run, so it
    #: costs the worker nothing measurable.
    progress = Signal(str, int, int)
    #: The reading has begun, with the kind (FIRST_READ or UPDATE) - sent
    #: whatever the size of the run, before its first file, so the window
    #: knows a first read is under way even below the progress floor
    #: (Aufgabe 406, B6: the invitation must not say "nothing read yet"
    #: while it is being read).
    reading = Signal(str)
    #: The classification has begun - after the reading, or instead of it
    #: (RECLASSIFY, REMOVED); carries the kind. Its own signal because that stretch
    #: would be silent otherwise: the percentage of the reading would stand
    #: at 100 and look stuck, and below the floor nothing else is said.
    classifying = Signal(str)
    #: (kind, rows done, rows total) while classifying - the readable rows
    #: (Bericht 402, G.1 Frage 3). Same floor and cap as `progress`.
    classify_progress = Signal(str, int, int)
    #: The reference table in the package cannot be read (Aufgabe 401),
    #: with the reason. Not `failed`: nothing failed - the classification
    #: goes on without the table (categorize/pipeline.run_pipeline). Sent
    #: at every start while it lasts, `unchanged` ones included, before
    #: the outcome: the index keeps the damaged table's checksum (N3), so
    #: a start that classifies nothing would otherwise say nothing.
    reference_damaged = Signal(str)

    def __init__(self, db_path: Path, roots: Sequence[Root] = (), parent=None):
        super().__init__(parent)
        self._db_path = db_path
        # Only what this controller is allowed to re-read: listed, read,
        # and `rescan` on. Filtered once here rather than at each of the
        # three places below that would otherwise have to remember.
        # Everything configured, for two jobs the filtered list cannot do:
        # deciding which collections still belong in the index at all, and
        # deriving authors (the archive is not re-read, and leaving it out
        # here cost every one of its 42533 authors - measured).
        self._all = tuple(roots)
        self._roots = tuple(
            root for root in roots if root.read and root.rescan
        )
        #: The read folders of the list this run was given. Once it ends
        #: without failing - `rows_ready`, `unchanged` or `nothing_read` -
        #: each of them has been read, by it or, unchanged since, by an
        #: earlier one: `_work` reads every one at a first read, every one
        #: with "refresh now" or another VECTOR_FORMAT, otherwise those
        #: whose fingerprint changed and those with `rescan` off and no
        #: rows; what is left kept its rows or its fingerprint. What the
        #: window tells "read, and no file in them" from "not read yet" by
        #: (Aufgabe 413, Befund B33) - an index has no record of a folder
        #: with `rescan` off, which is read but never fingerprinted.
        self.read_folders = frozenset(read_folder_key(root) for root in roots if root.read)
        self._forced = False
        self._pool = QThreadPool.globalInstance()

    def start(self, force: bool = False, clearing: bool = False) -> bool:
        """Begin, unless there is nothing to begin. Returns whether it did.

        No folder configured means no work and no message: an archive-only
        setup is the normal one and must not be told about a feature it is
        not using.

        `clearing` begins also when no folder is read (Aufgabe 429, B.3):
        the window asks for it when the read folders of the list have just
        changed - the last one may have been taken out or unticked, and
        its rows have to leave the index (Entscheid D1), which only a run
        does. A start of the program does not ask for it.

        `force` skips the fingerprint check. The startup run wants it -
        that is the whole point of the fingerprint - but somebody pressing
        "refresh now" has a reason we cannot see: a file the fingerprint
        cannot notice (same size, same mtime, different bytes), or simply
        wanting to be certain. Answering "nothing changed" to a deliberate
        press would be arguing with the user.
        """
        # Asked of the whole list, not of the re-readable part. A setup
        # whose only readable folders are not re-read - the archive on its
        # own, which is the ordinary case here - would otherwise never
        # start a run at all, and could therefore never notice that one of
        # them has no rows. The worker decides what there is to do.
        if self._db_path is None or not (clearing or any(root.read for root in self._all)):
            return False
        self._forced = force
        self._pool.start(_RescanTask(self))
        return True

    # Run in the worker thread; nothing here touches a widget.
    def _work(self) -> None:
        try:
            # First, and whatever comes of the rest: about 45 ms here in
            # the worker (Aufgabe 401), and the run below goes on either way.
            damage = table_damage()
            if damage is not None:
                self._emit(self.reference_damaged, damage)
            conn = open_db(Path(self._db_path))
            try:
                # First, and cheaply: rows of folders that are no longer
                # listed. Before the fingerprint check, because a removed
                # folder changes no fingerprint - its entry is simply gone,
                # and nothing else would ever walk it again.
                #
                # Listed to be read, that is (Aufgabe 429, Entscheid D1 of
                # 2026-10-10): an entry whose "read" was taken away keeps
                # its place in the list - as an export target, say - and
                # its patches leave the index like those of a removed one.
                # Until then its rows stayed, in the index and in the list
                # (Bericht 394, F.2). Not `self._roots`: that leaves out
                # the folders with `rescan` off, and the archive's rows
                # would go at every start (index/db.py).
                listed = {root.label for root in self._all if root.read}
                # Counted before the drop, to know which collections it
                # takes - the message after a removal says how many (G1-6).
                # What is left is exactly what the drop leaves.
                before = rows_per_collection(conn)
                gone = {label for label in before if label not in listed}
                drop_unlisted_collections(conn, listed)
                # Where the two collections sit (Aufgabe 386: at any
                # depth) is derived from the stored paths too, and the
                # same way: no walk, no file opened. Unlike the third
                # level below, a change here may move categories - so
                # adopt_trees drops the classification stamp when it
                # changes a row, and `outdated` below takes it from there.
                # When it changes none, which is the case of every index
                # whose collections sit directly in a read folder, the
                # start stays as light as it was. First, so that it still
                # sees the old third level: run second, it would find
                # that column already rewritten and not report the change.
                if get_meta(conn, META_TREE_FORMAT) != TREE_FORMAT:
                    adopt_trees(conn, self._all)
                # The third level of CategoriesArchive (Aufgabe 383) has a
                # stamp too, but unlike the two below it is no reason to
                # walk: it is derived from the stored paths alone, so an
                # index from before the column gets it here without a
                # single patch file being opened. After the drop, so only
                # listed collections are derived, and against every root,
                # because the archive is never re-read.
                #
                # Deliberately no `rows_ready` for it: the window shows
                # nothing of the third level yet, and that signal rebuilds
                # the filter panel and announces patches as "re-read and
                # classified", which none were. The rows the window holds
                # lack the value until the next load.
                if get_meta(conn, META_THIRD_LEVEL_FORMAT) != THIRD_LEVEL_FORMAT:
                    adopt_third_level(conn, self._all)
                # A folder with `rescan` off is normally never walked again: the
                # archive is 50681 files and 12.7s, it does not change, and
                # it is indexed once by `g1patchhamster-index`. That is the
                # rule, and this is one of its two exceptions - such a folder
                # that is LISTED but has no rows at all. The other is another
                # VECTOR_FORMAT, below (Aufgabe 420).
                #
                # Without it, removing the archive entry and adding it back
                # is a one-way door for the data: `drop_unlisted_collections`
                # takes its 49924 rows out the moment it leaves the list,
                # and nothing in the program ever puts them back. The
                # Auftraggeber hit exactly that on 2026-08-14 - counter
                # stuck at 254 of 773, "Jetzt aktualisieren" pressed
                # repeatedly, no error anywhere, because from the rescan's
                # point of view there was nothing to do.
                #
                # Empty, not "changed": a folder that has been read and is
                # genuinely empty stays at zero and is walked once per run
                # at the cost of one os.walk, which is what an empty folder
                # costs. It is the *never read* case this catches.
                counted = {label: n for label, n in before.items() if label in listed}
                # Asked here, after the unlisted are gone: an index whose
                # only rows were of folders no longer listed starts over.
                first = not any(counted.values())
                unread = tuple(
                    root for root in self._all
                    if root.read and not root.rescan and not counted.get(root.label)
                )
                current = {
                    root.label: folder_fingerprint(root.path)
                    for root in self._roots
                }
                stored = _stored_fingerprints(conn)
                # A fourth reason to walk, and the only one that is about
                # this program rather than about the folders: the stored
                # structure vectors were built by a particular version of
                # the feature code, and a change there invalidates every
                # one of them. Nothing else notices - the fingerprints ask
                # whether the *files* changed, and they did not, so the
                # rescan would report "nothing to do" while half the index
                # held vectors that share no keys with the other half and
                # therefore score zero against everything.
                #
                # Found on 2026-08-15 (Auftrag 20): rebuilding the archive
                # gave its 50681 rows the new keys and left the 36072 own
                # rows on the old ones, silently.
                #
                # The same holds for the classification rules (Aufgabe
                # 380): the Oberkategorie Arp was dropped without a single
                # file changing, so without its own stamp the rows of an
                # existing index would keep Arp until somebody pressed
                # "refresh now". The pipeline writes the stamp itself.
                #
                # And for the reference table in the package (N3, Aufgabe
                # 400): step 2b stores Begriff and Feinbegriff from it on
                # its rows, so a different table - a new release - has to
                # classify once more, though no file and no rule changed.
                # The pipeline stores the checksum of the table it used.
                vectors_outdated = get_meta(conn, META_VECTOR_FORMAT) != VECTOR_FORMAT
                rules_outdated = (
                    get_meta(conn, META_CLASSIFICATION_FORMAT) != CLASSIFICATION_FORMAT
                    or get_meta(conn, META_REFERENCE_TABLE) != table_checksum()
                )
                # Only the folders whose own fingerprint changed are read
                # (Aufgabe 406, Entscheid G1-7) - a new folder has none
                # stored, so it is among them. A folder that lost files has
                # another fingerprint too, so `drop_vanished` still walks it;
                # the others are as they were when last read, and reading
                # them puts back exactly their rows (measured, Bericht 406,
                # B.1). What comes after a read works on the whole index
                # either way: `attach_corrections` (index_roots) and the
                # classification below.
                changed = tuple(
                    root for root in self._roots
                    if stored.get(root.label) != current[root.label]
                )
                # Taken out of the list, or no longer read: rows dropped
                # above, or a folder with a stored fingerprint that is no
                # longer listed to be read (one that was empty has no rows
                # to drop). A stored one of a folder still read but no
                # longer re-read is neither.
                gone |= {label for label in stored if label not in listed}
                # Every folder with "refresh now": the press is for what a
                # fingerprint cannot see (`start`). And every folder at a
                # first read: an empty index has nothing to keep, whatever
                # is stored.
                #
                # With another VECTOR_FORMAT every read folder, those with
                # `rescan` off too: every vector in the index is stale, and
                # only a read makes new ones. Until Aufgabe 420 it read the
                # folders with `rescan` on and stamped the format anyway,
                # which would have left the archive's 49924 rows on the old
                # vectors (Bericht 404, B2, measured on a copy; Entscheid
                # des Auftraggebers vom 2026-10-09: read them all). Same
                # order as at a first read.
                everything = self._forced or vectors_outdated or first
                if vectors_outdated:
                    to_read = self._roots + tuple(
                        root for root in self._all if root.read and not root.rescan
                    )
                else:
                    to_read = self._roots + unread if everything else changed + unread
                read = everything or bool(to_read)
                if not read and not gone and not rules_outdated:
                    self._emit(self.unchanged)
                    return

                # Only the rules or the table differ: classify again and
                # read nothing (Bericht 402, G.1 Frage 2, decided "ja" on
                # 2026-10-07). No file changed - every fingerprint is as
                # stored, nothing was dropped or is unread, nobody pressed
                # "refresh now" - so a read would put back exactly the rows
                # that are there; the classification reads only the index
                # (since Aufgabe 421 the module heuristic too, from the
                # stored Merkmale, categorize/pipeline.py). The structure
                # vectors are the one thing only a read makes, so another
                # VECTOR_FORMAT still reads.
                #
                # Only read folders removed: read nothing either, but
                # classify - a row's categories and tags come from its
                # twins, and some of them have just left (G1-6; measured,
                # Bericht 406, B.3). Removed and something to read at once
                # is an update like any other.
                removed = 0
                if read:
                    kind = FIRST_READ if first else UPDATE
                    new_version = not first and (vectors_outdated or rules_outdated)
                elif gone:
                    kind, new_version, removed = REMOVED, rules_outdated, len(gone)
                else:
                    kind, new_version = RECLASSIFY, True

                count = 0
                if read:
                    # The not-re-read strays go along, once, for the reason
                    # above. They are deliberately absent from `current`: their
                    # fingerprint is not what decides whether they are read, so
                    # storing it would only invite the next reader to think it
                    # is.
                    self._emit(self.reading, kind)
                    counts = index_roots(
                        conn, to_read,
                        progress=lambda _label, done, total:
                            self._emit(self.progress, kind, done, total),
                    )
                    count = sum(counts.values())
                # Read, but no file: with other rules, a table or a
                # VECTOR_FORMAT at once it is the case of "only classified
                # again" and says so (Aufgabe 409, Entscheid G3-2) - also
                # after "refresh now" - but only when nothing changed in
                # the folders (Aufgabe 410, Entscheide E1 and E2 of
                # 2026-10-08). Read folders removed: the removal with the
                # addition, as G2-7 says when nothing was read (E1). Rows
                # gone with nothing removed - a folder that lost every
                # file: the update of 0 files with the addition (E2). Not
                # at a first read, which has no older version to differ
                # from (RunOutcome.new_version) - unless read folders were
                # removed: then the index is empty because they left it,
                # and the run says the removal, without the addition, as
                # it does with the rules as they were (Aufgabe 411,
                # Entscheid F1 of 2026-10-08; Bericht 409, S7). And not
                # when nothing was read: a removal alone keeps its own
                # message with the addition (Entscheid G2-7).
                # `new_version` is already set here, from the reading
                # above - true, or false at a first read.
                if count == 0 and read and (gone or not first) and (vectors_outdated or rules_outdated):
                    if gone:
                        kind, removed = REMOVED, len(gone)
                    elif _row_count(conn) == sum(before.values()):
                        kind, new_version, removed = RECLASSIFY, True, 0
                # No file read and no row gone - an empty folder listed,
                # taken out, or the only one read: the index is as it was,
                # so nothing is classified and nothing said; only the
                # fingerprints are stored, and the next start finds
                # nothing to do (Aufgabe 407, Entscheid G2-1/2; Bericht
                # 406, B13). Not with another program version or table at
                # once: that run classifies and says so, as before. With no
                # file read no row came in, so an equal count means none
                # went - neither by the drop above nor by `drop_vanished`.
                # "Refresh now" is answered though, still without
                # classifying (Entscheid G3-1).
                elif count == 0 and not vectors_outdated and not rules_outdated:
                    if _row_count(conn) == sum(before.values()):
                        set_meta(conn, META_OWN_FINGERPRINT, json.dumps(current, sort_keys=True))
                        conn.commit()
                        self._emit(self.nothing_read if self._forced else self.unchanged)
                        return
                    # Rows went and no file came: when read folders left
                    # the list, that is what the message says - also with
                    # an empty folder read at once (Entscheid G3-5, Befund
                    # B23). A read that found files stays an update.
                    if gone:
                        kind, removed = REMOVED, len(gone)
                # The whole index, not only the new files: step 2 of the
                # pipeline carries categories across byte-identical twins,
                # and an own patch saved unchanged out of the G1 inherits
                # its archive original's category exactly that way.
                self._emit(self.classifying, kind)
                run_pipeline(conn, progress=lambda done, total:
                             self._emit(self.classify_progress, kind, done, total))
                # The folders not read keep their fingerprint: `current`
                # holds the same value for them as `stored` did. After a
                # removal the removed one leaves the record.
                if read or gone:
                    set_meta(conn, META_OWN_FINGERPRINT, json.dumps(current, sort_keys=True))
                # The stamp once this run has read every read folder - which
                # with another VECTOR_FORMAT it does (above). A run that
                # fails or is cut off before this commit keeps the old
                # stamp, and the next start reads them all again (Aufgabe
                # 420). A folder that was not there does not hold it back
                # (Aufgabe 421; Entscheid des Auftraggebers vom 2026-10-09
                # zu Bericht 420, Frage 1 "b"): index_roots emptied its
                # collection, so no row is left on an old vector, and when
                # it comes back it is read anyway - by its fingerprint, or,
                # with `rescan` off, because it has no rows. Holding the
                # stamp made every start read everything again and say
                # "updated" (Befund B66). With the format as stored there
                # is nothing to set.
                if vectors_outdated:
                    set_meta(conn, META_VECTOR_FORMAT, VECTOR_FORMAT)
                conn.commit()
                # Every root, not only the re-read ones: authors are
                # derived per root and the archive is not re-read, so the
                # filtered list would silently drop all of its authors.
                rows = load_rows(conn, self._all)
            finally:
                conn.close()
        except Exception as error:  # noqa: BLE001 - reported, never raised at the UI
            self._emit(self.failed, str(error))
            return
        self._emit(self.rows_ready, rows, count, RunOutcome(kind, new_version, removed))

    def _emit(self, signal, *args) -> bool:
        """Emit, unless there is no longer anyone to emit to.

        **The lifetime bug this exists for.** The controller is parented to
        the window; closing the window destroys it while its worker is
        still going, and the worker then emits into a dead C++ object. On a
        good day PySide6 raises "Signal source has been deleted" and prints
        a traceback nobody reads - that message has been in every test run
        of this project for weeks, dismissed as noise. On a bad day the
        process takes a segmentation fault instead: reproduced three times
        out of three on 2026-08-12, in the worker thread, mid
        garbage-collection.

        Closing the window inside the 2.5 s a rescan takes is not an exotic
        thing to do; it is what someone does when they open the program and
        change their mind.
        """
        if not isValid(self):
            return False
        signal.emit(*args)
        return True


class _RescanTask(QRunnable):
    def __init__(self, controller: RescanController):
        super().__init__()
        self._controller = controller

    def run(self) -> None:
        self._controller._work()
