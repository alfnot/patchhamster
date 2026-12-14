"""Split .pch text into named sections.

Two grammars (Auftrag Abschnitt 5), handled by separate functions rather
than one "clever" parser, because guessing which grammar a stray line
belongs to is exactly the kind of substring-matching mistake Auftrag
Abschnitt 5 Punkt 2 warns about.

A section name can repeat (v3.0 has two [ModuleDump] blocks: poly and
common), so sections are returned as an ordered list of (name, content)
pairs, not a dict - a dict would silently drop the first occurrence.
"""

from __future__ import annotations

import re

Section = tuple[str, str]

_V3_SECTION_RE = re.compile(r"\[([A-Za-z]+)\]\r?\n?(.*?)\[/\1\]", re.DOTALL)
_V2_MARKER_RE = re.compile(r"^\[([^\]\r\n]+)\][ \t]*$", re.MULTILINE)


def split_sections_v3(text: str) -> list[Section]:
    """Tag-delimited grammar: [Name]...[/Name], closing tag required."""
    return [(m.group(1), m.group(2).strip("\n")) for m in _V3_SECTION_RE.finditer(text)]


def split_sections_v2(text: str) -> list[Section]:
    """INI-style grammar: [Name] starts a section, the next [...] line or
    EOF ends it. No closing tags."""
    markers = list(_V2_MARKER_RE.finditer(text))
    sections: list[Section] = []
    for i, marker in enumerate(markers):
        start = marker.end()
        end = markers[i + 1].start() if i + 1 < len(markers) else len(text)
        sections.append((marker.group(1), text[start:end].strip("\n")))
    return sections


#: Two files in the archive (`Crosley_Keith_R/DigilogSpace.pch` and
#: `Grandma2001.pch`) spell their flag fields as words - "3 7 0 false 3 1
#: true" for a cable, "true" for an area. Every field is otherwise in
#: place, so these are readable records written by some other tool, not
#: damaged ones. Accepting the two words recovers 100 cables that were
#: being dropped from the patch graph entirely.
WORD_FLAGS = {"true": 1, "false": 0}


def _number(token: str) -> int:
    """`int()`, plus the two word spellings. Raises ValueError like int()."""
    if token in WORD_FLAGS:
        return WORD_FLAGS[token]
    return int(token)


def split_v3_records(content: str, width: int) -> tuple[str, list[tuple[int, ...]]]:
    """Area flag plus fixed-width numeric records from one v3.0 dump section.

    Reads the section as one flat stream of numbers rather than line by
    line, and that is the whole point. Line by line looks obviously right
    and quietly loses data: **2219 of the archive's 50681 files write the
    area flag and the first record on the same line** ("1 1 59 2 0"
    instead of "1" then "1 59 2 0"), and one file has no line breaks at
    all. Skipping the first line there drops a module or a cable that the
    patch really has - measured: 2531 modules and 2571 cables, silently.

    Counting numbers instead is safe because the records are fixed width
    and the file says so: over all 85860 ModuleDump sections in the
    archive the token count after the flag is divisible by 4 without a
    single exception, and 85855 of 85856 CableDump sections are divisible
    by 7 (the one that is not belongs to a file already known to be
    damaged). A trailing part-record is therefore a defect, and is
    dropped rather than guessed at.

    The flag is returned as written. It is "1" for the polyphonic voice
    area and "0" for the common area in all but four sections archive-wide,
    which say "true"/"false" - two hand-made files. Deciding what a flag
    that is neither means is the caller's business, not the grammar's.
    """
    tokens = content.split()
    if not tokens:
        return "", []
    flag, body = tokens[0], tokens[1:]
    starts = range(0, len(body) - width + 1, width)
    try:
        # Converted in one C-level pass rather than per record. This runs
        # over every file in the archive on every index build, and the
        # per-record version measured 40% of the whole extraction - hence
        # the plain `int` here and the slower spellings only on failure.
        numbers = list(map(int, body))
    except ValueError:
        try:
            numbers = list(map(_number, body))
        except ValueError:
            records: list[tuple[int, ...]] = []
            for start in starts:
                try:
                    records.append(tuple(map(_number, body[start:start + width])))
                except ValueError:
                    # Step past the whole group, not past one token:
                    # staying on the record grid is what keeps a single
                    # bad number from shifting every record after it.
                    continue
            return flag, records
    return flag, [tuple(numbers[start:start + width]) for start in starts]


def split_v3_parameter_records(content: str) -> tuple[str, list[tuple[int, int, tuple[int, ...]]]]:
    """`[ParameterDump]` records as (module index, module type, values).

    A parameter record is not fixed width - it says its own length, as
    `index type count value*count` - so it is read by following that count
    rather than by counting tokens. Self-describing means the same flat
    reading as `split_v3_records` works and needs no separate rule for the
    files that put the flag on the first record's line.

    Stops at the first record it cannot follow. Measured over the whole
    archive: 85850 of 85855 sections are consumed to the last token, four
    are the hand-made "true"/"false" files and one is the single-line file
    whose last record is truncated.
    """
    tokens = content.split()
    if not tokens:
        return "", []
    records: list[tuple[int, int, tuple[int, ...]]] = []
    at = 1
    while at + 2 < len(tokens):
        try:
            index, type_id, count = map(_number, tokens[at:at + 3])
        except ValueError:
            break
        if count < 0 or at + 3 + count > len(tokens):
            break
        try:
            values = tuple(map(_number, tokens[at + 3:at + 3 + count]))
        except ValueError:
            break
        records.append((index, type_id, values))
        at += 3 + count
    return tokens[0], records


def parse_v2_keyvalues(section_content: str) -> dict[str, str]:
    """Key=Value lines within one v2.10 section, e.g. [Header] -> Name=..."""
    values: dict[str, str] = {}
    for line in section_content.splitlines():
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return values
