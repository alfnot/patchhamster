"""Content hashing for dedup/hash-abgleich (Auftrag Abschnitt 10, Aufgabe 1).

Two hashes per file, both measured and compared per Auftrag's instruction:
- raw: over the untouched original bytes.
- normalized: over a canonical reconstruction from the Arbeitspaket-1
  parser's own section list, with the v2.10 Name= field removed (a patch
  that differs only in that field or in line endings is sonically
  identical - Auftrag 10 Aufgabe 1). Built from the real parser output
  now, not from a second, independent regex pass over raw text as the
  Schritt-2b ad-hoc script did.

For files the parser could not structurally parse, normalized falls back
to the raw hash - there is nothing meaningful to normalize in, say, a
truncated file or a 404 page saved as .pch (Arbeitspaket 1 found 6 such
files), and a shared fallback keeps every row in the index carrying both
hash columns rather than leaving nulls for callers to special-case.
"""

from __future__ import annotations

import hashlib

from g1patchhamster.parser.scan import ParseResult


def raw_hash(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def normalized_text(result: ParseResult) -> str:
    parts = []
    for name, content in result.sections:
        if result.format_family == "2.10" and name == "Header":
            lines = [line for line in content.split("\n") if not line.startswith("Name=")]
            content = "\n".join(lines)
        parts.append(f"[{name}]\n{content}")
    return "\n".join(parts)


def normalized_hash(result: ParseResult, raw: bytes) -> str:
    if not result.ok:
        return raw_hash(raw)
    text = normalized_text(result)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
