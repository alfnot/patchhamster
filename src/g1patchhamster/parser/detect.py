"""Detect which .pch format variant a file uses.

Two known variants (Auftrag Abschnitt 5):
- 3.0: ASCII with closing section tags ([Header]...[/Header]), no Name=
  field - the patch name lives only in [NameDump] (module names).
- 2.10: INI-style, no closing tags, patch name under Name= in [Header].

Both start with a "Version=Nord Modular patch X.YY" line inside [Header].
The regex searches rather than anchoring to a single line, because at
least one archive file (011_patches/Bradley_Neil/GlassyPad.pch) is missing
the newline after this line and has header parameters appended directly -
a strict line-based check would misdetect it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_VERSION_RE = re.compile(r"Version=Nord Modular patch (\d+)\.(\d+)")

# Only the major version distinguishes the two known grammars.
KNOWN_MAJORS = {3: "3.0", 2: "2.10"}


@dataclass(frozen=True)
class FormatInfo:
    major: int | None
    raw_version: str | None  # e.g. "3.00", "2.10 Beta 4" as it appears after "patch "

    @property
    def family(self) -> str | None:
        """The parser family to use: "3.0", "2.10", or None if undetected."""
        if self.major is None:
            return None
        return KNOWN_MAJORS.get(self.major)


def detect_format(text: str) -> FormatInfo:
    match = _VERSION_RE.search(text[:2000])
    if match is None:
        return FormatInfo(major=None, raw_version=None)
    major = int(match.group(1))
    # Capture the full "X.YY[ ...trailing words like 'Beta 4']" up to end of line,
    # for diagnostics only - not used for family dispatch.
    line_end = text.find("\n", match.start())
    if line_end == -1:
        line_end = len(text)
    raw_version = text[match.start() + len("Version=Nord Modular patch ") : line_end].strip()
    return FormatInfo(major=major, raw_version=raw_version)
