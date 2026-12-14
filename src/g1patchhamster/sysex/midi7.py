"""Re-packing a byte stream into 7-bit values, and back.

Step A5.1. MIDI system-exclusive messages cannot carry a byte whose top
bit is set, so everything that goes to the G1 has to be re-packed seven
bits to a byte first. `bitstream.py` deliberately stops at the 8-bit
stage; this is the step after it.

**This is not the usual MIDI scheme, and that is the whole point.**
The common arrangement - one leading byte carrying the high bits of the
seven that follow - is what `RESEARCH.md` describes and what the G1 does
*not* do. Javier Melgar (Animatek NME) corrected that page after
re-reading his own encoder; the note is in AUFTRAG.md Abschnitt 57.1,
and his warning is worth repeating here rather than in a commit message
nobody re-reads:

    "Implement the MSB scheme and you get data that looks almost right
    and is quietly corrupt."

What the G1 does instead is a straight re-grouping of one continuous bit
stream:

1. The stream is padded to a multiple of 8 bits before packing. Coming
   from `BitWriter.to_bytes()` it already is.
2. It is cut into groups of **7 bits, most significant first**, one
   group per MIDI byte.
3. A final group of fewer than 7 bits is **left-justified** - shifted up,
   so its bits sit at the top of the byte and the padding is at the
   bottom. This is the step where the MSB scheme and this one part
   company visibly, and `tests/test_midi7.py` holds one such case.
4. Decoding takes the lower 7 bits of every value, concatenates them and
   **truncates to a whole number of bytes**, which is what discards the
   padding from step 3.

Both directions are pure functions over plain data: bytes in, values
out. No MIDI, no device, no state - the same shape as the serialiser in
A3, and for the same reason: it can be tested without either.

**Where the cut happens.** Packing is done per *packet*, after the
166-byte split, not per section - so a group of 7 bits regularly
straddles a section boundary. Nothing here knows about sections or
packets; it is given a byte string and re-packs exactly that. Choosing
what to hand it belongs to A5.2.

Verified against NME's own `BitStream.h`, which unpacks what this packs:
`tests/test_midi7.py` compiles that header and pushes real section data
through it. The header needs no JUCE at all - only `<vector>`,
`<cstdint>`, `<cstring>` and `<stdexcept>`.
"""

from __future__ import annotations

from collections.abc import Iterable

#: The largest value a MIDI data byte may carry. A value above this is
#: the caller's bug, not something to mask away quietly - masking is how
#: a wrong width stays invisible until the synth answers with nonsense.
MAX_VALUE = 0x7F


def to_midi_bytes(data: bytes) -> list[int]:
    """The byte string as 7-bit values, ready for a SysEx message.

    >>> to_midi_bytes(b"")
    []
    >>> to_midi_bytes(bytes([0xFF]))
    [127, 64]

    The second example is the whole scheme in one line: eight bits go in,
    the first seven become 127, and the eighth is left-justified into
    0x40 rather than trailing at the bottom as 0x01.

    A list rather than `bytes`, because that is what the MIDI libraries
    take and because "7-bit value" is not a byte - keeping the type
    different makes it harder to hand un-packed data to a sender.
    """
    out: list[int] = []
    buffer = held = 0
    for byte in data:
        buffer = (buffer << 8) | byte
        held += 8
        while held >= 7:
            held -= 7
            out.append((buffer >> held) & MAX_VALUE)
            buffer &= (1 << held) - 1
    if held:
        # **Left-justified**, and this shift is the whole difference to
        # the scheme in RESEARCH.md. `held` is 1..6 here.
        out.append((buffer << (7 - held)) & MAX_VALUE)
    return out


def from_midi_bytes(values: Iterable[int]) -> bytes:
    """The inverse: 7-bit values back to the byte string they carried.

    >>> from_midi_bytes([127, 64])
    b'\\xff'

    Bits that do not fill a whole byte are dropped, which is how the
    left-justified padding of the last group disappears - NME's
    `BitStream` truncates the same way, and this is why the round trip
    is exact rather than merely close.
    """
    out = bytearray()
    buffer = held = 0
    for position, value in enumerate(values):
        if not 0 <= value <= MAX_VALUE:
            raise ValueError(
                f"value {value} at position {position} is not a 7-bit value; "
                f"MIDI would refuse it"
            )
        buffer = (buffer << 7) | value
        held += 7
        while held >= 8:
            held -= 8
            out.append((buffer >> held) & 0xFF)
            buffer &= (1 << held) - 1
    return bytes(out)


def midi_length(byte_count: int) -> int:
    """How many MIDI bytes `byte_count` bytes will become.

    Its own function because A5.2 has to budget packet sizes before it
    has the data, and because `ceil` written out by hand is where an
    off-by-one gets in.
    """
    if byte_count < 0:
        raise ValueError(f"negative length {byte_count}")
    return (byte_count * 8 + 6) // 7
