"""The callable `run_transfer` hands its packets to.

`run_transfer(transfer, send)` from A5.3 says nothing about where the
bytes go; `send` is the seam, and this is what fits into it. Three
implementations, one interface:

* `PortSender` - onto an opened ALSA port, paced by the transfer's
  `AckPolicy`.
* `DryRunSender` - printed and counted, never sent. The mode to use when
  the question is "what would go out" rather than "send it".
* the fake port in `fake.py`, for the tests.

**The pacing is the policy's, not this module's.**
`AckPolicy.gap_after_ms` computes the number and `packets` carries the
reasoning - Abschnitt 44.5 wants pacing to be one declared value, so that
a late correction from the other side costs a line. What is here is only
the sleeping.

**And the number now depends on the message.** Until Aufgabe 81 the gap
was one constant, 2 ms, for every packet. Aufgabe 80 measured that on
real DIN-MIDI against a 197-byte packet, which occupies the line for
63 ms: **none of 60 packets arrived, and not one send raised anything**
(96.1). The gap is therefore computed from the length of the message
being sent, which is why `__call__` passes `len(message)` instead of
reading a field.

**Waiting for ACKs is now implemented - in `ack.py`, and still not
here.** `WAIT_FOR_EACH_ACK` is the default policy and always should have
been: it is what NME does. What this module owns is the *seam*:
`await_ack` is injected, exactly like `sleep` and the port, so that a
sender can be built with no reader at all and refuse the policy at
construction time.

That refusal stays, and it is not a leftover. A `PortSender` built
without a reader can still be handed `WAIT_FOR_EACH_ACK` by any caller -
`plan_packets` hands out that policy by default - and refusing *early* is
the part that matters. A transfer that failed halfway because of a
missing ACK reader would leave the synth parked in bulk-receive state,
which is the one outcome all of A5.3 was built to avoid. Raising before
the first packet leaves the wire untouched.

**The three outcomes of a wait are declared here**, next to
`AckWaitingUnavailable`, and not in `ack.py`. Two reasons, and the
second is the real one: they are part of the contract between the
`await_ack` seam and `run_transfer` - the bad two have to *raise*,
because a `finally` is the only thing that sends the closing packet - and
`ack.py` reads its wire filter out of `detect.py`, which imports this
module, so the exceptions could not live there without a cycle.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable

from g1patchhamster.sysex.packets import (
    AckPolicy,
    Transfer,
    WAIT_FOR_EACH_ACK,
    is_closing_packet,
    slot_label,
)


class AckWaitingUnavailable(Exception):
    """The policy wants ACKs and nothing here can read one.

    Raised when the sender is built, not when a packet is sent.
    """


class AckFailure(Exception):
    """A wait for an ACK ended badly. Raised, never returned.

    `run_transfer` learns that the closing packet is due by catching
    something (`packets.py:535-547`); a wait that reported its failure in
    a return value would end the transfer with the synth still parked in
    bulk-receive state.
    """

    def __init__(self, *args: object) -> None:
        super().__init__(*args)
        #: Which packet of the transfer was waiting, 1-based. Filled in
        #: by `PortSender`, which is the only party that knows: the reader
        #: counts frames, not packets, and after 83.1 it cannot honestly
        #: do anything else - an ACK carries no packet number.
        self.packet: int | None = None


class AckTimeout(AckFailure):
    """Nothing came back in time."""


class UploadRejected(AckFailure):
    """The synth said no - `NMInfo sc=0x7e`, not an ACK (83.4)."""

    def __init__(self, *args: object, rejection: object = None) -> None:
        super().__init__(*args)
        #: The `ack.Rejection` that ended it, for a caller that wants the
        #: code rather than the sentence.
        self.rejection = rejection


class PortSender:
    """Puts one packet on an opened output port, then waits its gap.

    `sleep` and the port are injected so the tests can measure the gap
    without spending it, and so a fake port can stand in for hardware.

    The gap follows *every* message, the last one included, and it is
    measured from the length of *that* message. Following the last one
    looks like waste and is not: the closing packet of an aborted
    transfer is sent from inside `run_transfer`'s `finally`, immediately
    after whatever went wrong, and it is the one message that must not be
    crowded into the tail of the message before it - which on DIN-MIDI is
    a real 63 ms of line time, not a formality.
    """

    def __init__(self, port, policy: AckPolicy = WAIT_FOR_EACH_ACK, *,
                 sleep: Callable[[float], object] = time.sleep,
                 await_ack: Callable[[int], object] | None = None) -> None:
        if policy.wait_for_ack and await_ack is None:
            raise AckWaitingUnavailable(
                f"policy {policy.name!r} waits for the synth's ACK, and "
                "nothing here reads ACKs - that is B1, not A6. Pass "
                "`await_ack=`, or send with SEND_STRAIGHT_THROUGH. "
                "Refused before the first packet, so the wire is untouched "
                "and no synth is left parked."
            )
        if policy.safety_factor < 1.0:
            # Not clamped silently. A policy built to send faster than the
            # line carries is a decision somebody made, and quietly
            # correcting it would hide the one setting Aufgabe 80 was
            # about. Below 1.0 the gap is shorter than the wire time, so
            # every packet leaves a debt behind it (see
            # `packets.gap_after_ms`).
            raise ValueError(
                f"policy {policy.name!r} asks for a safety factor of "
                f"{policy.safety_factor}, below the wire time itself - the "
                "gap would be shorter than the message it follows (see "
                "packets.gap_after_ms for why that loses packets silently)"
            )
        if policy.minimum_gap_ms <= 0:
            raise ValueError(
                f"policy {policy.name!r} asks for a "
                f"{policy.minimum_gap_ms} ms floor; the gap must never be "
                "zero (see packets.MINIMUM_GAP_MS for why there is a floor "
                "at all)"
            )
        self.port = port
        self.policy = policy
        self.sent = 0
        self._sleep = sleep
        self._await_ack = await_ack

    def __call__(self, message: list[int]) -> None:
        self.port.send(message)
        self.sent += 1
        # **The closing packet is never waited for**, and this is the one
        # place in the sender where a decision was needed rather than a
        # transcription (Aufgabe 83, Teil 2, Punkt 2.c).
        #
        # Nobody knows whether the G1 answers the empty `last` packet.
        # NME cannot say: it sends that packet through `sendRawSysEx`
        # from `closeUploadTransfer` (`ConnectionManager.cpp:634`) after
        # it has already given up on the transfer, so it is not waiting
        # for anything by then, and its own tests do not reach the path
        # (83.5). It is the seventh open question of 83.7.
        #
        # What settles it here is *where that packet is sent from*: the
        # `finally` of `run_transfer`, on the way out of a transfer that
        # has already failed. Waiting there would spend the full five
        # seconds on the abort path of every timeout - the case where
        # something is already wrong and somebody is waiting for a
        # verdict - and would then report a second failure that is not
        # one. And there is nothing the answer could be used for: no
        # packet follows it, so it cannot pace anything.
        #
        # A short grace window instead of no wait at all was the
        # alternative and was rejected: it would be an invented number,
        # and this project has one rule about numbers with no source.
        # If the capture at the device shows the G1 does answer, the wait
        # can come back with a measured limit behind it.
        if self._await_ack is not None and not is_closing_packet(message):
            try:
                self._await_ack(self.policy.timeout_ms)
            except AckFailure as exc:
                # NME's own report says "Upload timeout at packet N"
                # (`ConnectionManager.cpp:714`) and it is the right thing
                # to say: it is the only number that tells the person how
                # far the patch got.
                exc.packet = self.sent
                raise
        self._sleep(self.policy.gap_after_ms(len(message)) / 1000.0)


class DryRunSender:
    """Prints what would go out. Sends nothing, opens nothing.

    Deliberately not a flag on `PortSender`: a sender that decides per
    call whether this is the real thing has a code path in which the
    decision can come out wrong. This one has no port to send to.

    It keeps the messages as well as printing them, because the caller
    that wants to check what a transfer produces should not have to parse
    its own output back.
    """

    def __init__(self, out=None, width: int = 12) -> None:
        self.messages: list[tuple[int, ...]] = []
        self._out = out if out is not None else sys.stdout
        self._width = width

    def __call__(self, message: list[int]) -> None:
        self.messages.append(tuple(message))
        head = " ".join(f"{b:02X}" for b in message[:self._width])
        tail = f" ... {message[-1]:02X}" if len(message) > self._width else ""
        print(f"[{len(self.messages):3d}] {len(message):4d} bytes  {head}{tail}",
              file=self._out)

    @property
    def sent(self) -> int:
        return len(self.messages)


def describe(transfer: Transfer) -> str:
    """One line saying what is about to happen, for the confirmation.

    It reports the *total* pacing rather than a single gap, because since
    Aufgabe 81 there is no single gap: a 197-byte packet is followed by
    79 ms and the closing packet by 3 ms.

    **Under an ACK policy the pacing is no longer most of the wait**, and
    the line says so instead of quietly under-reporting: 19 packets come
    to 0.76 s of gap and about 2.0 s of transfer, because each packet is
    also 63 ms of line time and a round trip (83.6). The round trip is
    named and not added up - the ACK's own travel is 2.9 ms *if* the G1
    appends a checksum, and how long the instrument takes to answer has
    never been measured (83.7, Punkt 4). A total assembled out of those
    would be an invented figure in a line whose job is to be trusted.

    **The slot goes through `slot_label`** (118.5.5). This line and the
    overwrite warning two lines below it are the same confirmation block,
    and until Aufgabe 141 they named the slot two different ways - the
    warning with the letter the front panel carries, this one with the
    bare number that is nowhere on the box.
    """
    wire = sum(len(m) for m in transfer.messages)
    pacing = sum(transfer.policy.gap_after_ms(len(m))
                 for m in transfer.messages)
    waiting = (", plus one ACK round trip per packet"
               if transfer.policy.wait_for_ack else "")
    return (f"{len(transfer.messages)} packets, {wire} bytes on the wire, "
            f"{slot_label(transfer.slot)}, policy {transfer.policy.name}, "
            f"gap {pacing / 1000.0:.2f} s in total{waiting}")
