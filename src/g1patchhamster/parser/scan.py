"""Per-file parsing and archive-wide scanning.

Arbeitspaket 1 scope (Vorschlag Abschnitt 6): prove the archive's files can
be read and structurally parsed, in both known formats, without aborting
on the malformed cases documented in Auftrag Abschnitt 1. Semantic
interpretation of section content (module IDs, parameters) is Arbeitspaket 3.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from .decode import decode_defensive
from .detect import detect_format
from .sections import Section, split_sections_v2, split_sections_v3


@dataclass
class ParseResult:
    path: Path
    ok: bool
    encoding: str | None = None
    format_family: str | None = None  # "3.0", "2.10", or None
    raw_version: str | None = None
    sections: list[Section] = field(default_factory=list)
    error: str | None = None


def parse_patch_bytes(path: Path, raw: bytes) -> ParseResult:
    """Parse one .pch file's raw bytes. Never raises - failures are
    reported in the returned ParseResult so one bad file cannot abort a
    full-archive scan (Auftrag Abschnitt 5 Punkt 1)."""
    try:
        if len(raw) == 0:
            return ParseResult(path=path, ok=False, error="empty file")

        text, encoding = decode_defensive(raw)
        fmt = detect_format(text)

        if fmt.family is None:
            return ParseResult(
                path=path,
                ok=False,
                encoding=encoding,
                raw_version=fmt.raw_version,
                error=f"no recognized Version= line (major={fmt.major!r})",
            )

        if fmt.family == "3.0":
            sections = split_sections_v3(text)
        else:
            sections = split_sections_v2(text)

        if not sections:
            return ParseResult(
                path=path,
                ok=False,
                encoding=encoding,
                format_family=fmt.family,
                raw_version=fmt.raw_version,
                error="version line found but no sections parsed",
            )

        return ParseResult(
            path=path,
            ok=True,
            encoding=encoding,
            format_family=fmt.family,
            raw_version=fmt.raw_version,
            sections=sections,
        )
    except Exception as exc:  # noqa: BLE001 - deliberately broad, see docstring
        return ParseResult(path=path, ok=False, error=f"{type(exc).__name__}: {exc}")


def parse_patch_file(path: Path) -> ParseResult:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return ParseResult(path=path, ok=False, error=f"OSError: {exc}")
    return parse_patch_bytes(path, raw)


def iter_pch_files(collection_root: Path) -> Iterator[Path]:
    """Yield every .pch file under a collection root, case-insensitive
    extension match (archive contains mixed-case extensions)."""
    for path in collection_root.rglob("*"):
        if path.is_file() and path.suffix.lower() == ".pch":
            yield path
