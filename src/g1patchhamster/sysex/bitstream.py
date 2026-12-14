"""Reading and writing a stream of bits, which is what a patch is on the wire.

**What a bit stream is, for anyone meeting one for the first.** A file is
a row of bytes, and a byte holds eight bits - eight yes/no answers. Most
formats give each value a whole number of bytes, which wastes room but
keeps everything easy to find: value three starts at byte three.

The Nord Modular does not. A module index can only be 0-127, which needs
seven bits, so the format gives it exactly seven and lets the next value
start in the middle of a byte. A cable record is
`colour:3 source:7 connector:6 direction:1 target:7 input:6` - thirty
bits, not a whole number of bytes, and the next cable begins right after
the thirtieth bit. Nothing is aligned to anything.

So the bytes cannot be read one at a time. They have to be treated as one
long row of bits with a finger moving along it, and that is all this
module is: a finger, and the arithmetic to turn the bits under it back
into numbers.

**And what `align_to_byte` is for.** Sections are chained one after
another, and the format requires each to start on a byte boundary - the
"Section % 8" rule. A section whose fields happen to add up to 30 bits
therefore gets two zero bits of padding, and the next section starts at
bit 32. The padding carries no information; it exists so that a reader
who only wants the fourth section can skip to it by counting bytes
instead of re-reading everything before it.

Getting that wrong is the classic bit-stream failure: everything after
the mistake is still perfectly readable and completely wrong, because
every following value has been shifted by however many bits went missing.
That is the reason this is its own step with its own tests, and why the
tests read Animatek NME's real bytes rather than only their own.

**Order.** Most significant bit first, both within a value and when bits
are packed into bytes. Writing 5 in 4 bits puts down `0101`; the first
bit written becomes the top bit of the first byte. This matches NME's
`BitStreamWriter`, which matches the hardware.

**Eight bits per byte, not seven.** MIDI system-exclusive messages cannot
carry a byte whose top bit is set, so the finished stream is later
re-packed seven bits to a byte. That re-packing belongs to the packet
layer (step A5) and deliberately does not happen here: the sections are
compared against NME at the 8-bit stage, where a difference means "a
field was packed wrong" rather than "the stream was chopped elsewhere".
"""

from __future__ import annotations

#: The widest single value either side will handle, as in NME's own
#: reader and writer. Nothing in the format comes close - the widest
#: field is a 15-bit cable count - but the limit is worth keeping
#: because a width of 0 or 33 is always a bug in the caller.
MAX_WIDTH = 32


class BitWriter:
    """Collects values of arbitrary bit width into a byte string.

    >>> writer = BitWriter()
    >>> writer.write(74, 8)      # section type
    >>> writer.write(1, 1)       # poly area
    >>> writer.write(2, 7)       # two modules follow
    >>> writer.to_bytes().hex()
    '4a82'
    """

    __slots__ = ("_bits",)

    def __init__(self) -> None:
        #: One int per bit, 0 or 1. A bytearray of bits rather than
        #: shifting into an accumulator: values cross byte boundaries
        #: constantly here, and the obvious accumulator version needs a
        #: carry case that is easy to write and hard to see wrong.
        self._bits = bytearray()

    def write(self, value: int, width: int) -> None:
        """Append `value` as `width` bits, most significant first.

        **Refuses a value that does not fit, where NME silently drops the
        high bits.** A deliberate difference. Truncation there is not a
        feature anyone relies on, and the failure it produces - a patch
        that uploads cleanly and sounds wrong - is the worst kind to
        debug. If this ever fires during step A3, it has found a real
        defect rather than caused one.
        """
        if not 1 <= width <= MAX_WIDTH:
            raise ValueError(f"width must be 1..{MAX_WIDTH}, got {width}")
        if value < 0:
            raise ValueError(f"value must not be negative, got {value}")
        if value >> width:
            raise ValueError(f"{value} does not fit in {width} bits")
        self._bits.extend((value >> shift) & 1 for shift in range(width - 1, -1, -1))

    def align_to_byte(self) -> None:
        """Pad with zero bits up to the next byte boundary. See module docstring."""
        if remainder := len(self._bits) % 8:
            self._bits.extend(bytes(8 - remainder))

    def to_bytes(self) -> bytes:
        """The stream so far, padded to whole bytes.

        Aligns first, as NME's `toBytes()` does. Calling it does not end
        the stream - writing may continue afterwards, and then the
        padding written here is part of what follows it.
        """
        self.align_to_byte()
        out = bytearray()
        for at in range(0, len(self._bits), 8):
            byte = 0
            for bit in self._bits[at:at + 8]:
                byte = (byte << 1) | bit
            out.append(byte)
        return bytes(out)

    @property
    def bit_count(self) -> int:
        return len(self._bits)


class BitReader:
    """Walks the bits of a byte string, most significant bit first.

    Takes the plain 8-bit form - what `BitWriter.to_bytes` produces and
    what the reference sections under `tests/reference/` hold. The 7-bit
    MIDI form is a packet-layer concern (step A5).

    >>> reader = BitReader(bytes.fromhex("4a82"))
    >>> reader.read(8), reader.read(1), reader.read(7)
    (74, 1, 2)
    """

    __slots__ = ("_data", "_position")

    def __init__(self, data: bytes) -> None:
        self._data = bytes(data)
        self._position = 0

    def read(self, width: int) -> int:
        """The next `width` bits as an integer, most significant first."""
        if not 1 <= width <= MAX_WIDTH:
            raise ValueError(f"width must be 1..{MAX_WIDTH}, got {width}")
        if width > self.remaining:
            raise EOFError(
                f"asked for {width} bits at position {self._position}, "
                f"{self.remaining} of {self.bit_count} left"
            )
        value = 0
        for _ in range(width):
            byte = self._data[self._position >> 3]
            value = (value << 1) | ((byte >> (7 - (self._position & 7))) & 1)
            self._position += 1
        return value

    def align_to_byte(self) -> None:
        """Skip to the next byte boundary. The bits stepped over are the
        writer's padding and carry nothing - see the module docstring."""
        if remainder := self._position % 8:
            self._position += 8 - remainder

    @property
    def position(self) -> int:
        return self._position

    @property
    def bit_count(self) -> int:
        return len(self._data) * 8

    @property
    def remaining(self) -> int:
        return self.bit_count - self._position


def bit_width(max_value: int) -> int:
    """How many bits a parameter whose largest value is `max_value` takes.

    NME's rule (`pdlBitWidth`), and the one Auftrag 18 named as the whole
    reason parameter extraction is cheap: the width follows from the
    catalog's `maxValue`, so 110 module types need one rule rather than
    110 decisions. 0 and 1 both take one bit; 127 takes seven.

    **There is one documented exception, and it does not live here.**
    MasterOsc's `kbt` is described as a two-state switch but written with
    seven bits (`parameterBitWidth` in NME's `PatchParser.cpp`). That is a
    fact about one module, not about widths, so it belongs to the
    parameter serialiser in step A3 - noted here only so that whoever
    writes it does not have to rediscover it.
    """
    if max_value <= 0:
        return 1
    return max_value.bit_length()
