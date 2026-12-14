"""Defensive byte-to-text decoding for .pch files.

Measured in Auftrag Abschnitt 1: 787 of 50681 files (1.55%) are not valid
UTF-8, typically Latin-1/CP1252 bytes in name/comment fields. latin-1 never
raises UnicodeDecodeError (every byte value 0x00-0xFF maps to a codepoint),
so it is used as the fallback rather than a codec that could itself fail.
"""

from __future__ import annotations

from pathlib import Path


def decode_defensive(raw: bytes) -> tuple[str, str]:
    """Decode raw .pch bytes to text. Returns (text, encoding_used).

    Line endings are normalized to '\\n' here (files are a CRLF/LF mix -
    Schritt 2 measured stray carriage returns from inconsistent line
    endings within the same archive), so every downstream regex only has
    to deal with one line-ending convention.
    """
    try:
        text = raw.decode("utf-8")
        encoding = "utf-8"
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
        encoding = "latin-1"
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, encoding


def read_text_defensive(path: Path) -> tuple[str, str]:
    """Read a .pch file and decode it defensively. Returns (text, encoding_used)."""
    raw = path.read_bytes()
    return decode_defensive(raw)
