"""Arbeitspaket 3 CLI: dump a single patch's module list and derived
properties (Vorschlag Abschnitt 6, Arbeitspaket 3)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from g1patchhamster import archivort, livedata
from g1patchhamster.modules.extract import extract_modules
from g1patchhamster.modules.properties import compute_properties
from g1patchhamster.parser.scan import parse_patch_file


def format_dump(path: Path) -> str:
    result = parse_patch_file(path)
    lines = [f"{path}", f"  Format: {result.format_family or 'unknown'}  ok={result.ok}"]
    if not result.ok:
        lines.append(f"  Error: {result.error}")
        return "\n".join(lines)

    patch = extract_modules(result)
    props = compute_properties(patch)

    lines.append(f"  Module: {props.module_count}  Kabel: {props.cable_count}  "
                 f"Voices: {props.voices if props.voices is not None else '?'}")
    lines.append(
        f"  Eigenschaften: selbstlaufend={props.runs_standalone}  "
        f"Audio-Eingang={props.has_audio_in}  Oszillator={props.has_oscillator}  "
        f"reiner_Effekt={props.likely_pure_effect}  "
        f"polyphon={props.polyphonic if props.polyphonic is not None else '?'}"
    )
    lines.append("  Modulliste:")
    for m in patch.modules:
        # A module of the G1-Mods layer by the layer's name and category
        # since Aufgabe 592 (591 F-1), "??? (???)" up to 591. `m.mods` is set
        # only by the 3.0 reader (`extract._extract_v3`), so a type 6 of a
        # 2.10 file stays Clavia's morph here as everywhere. The category is
        # the layer's as written, "Random (mods)" - which also tells it from
        # Clavia's. Name and category only, as for Clavia's modules.
        described = m.catalog or m.mods
        cat_name = described.name if described else "???"
        cat_cat = described.category if described else "???"
        extra = f"  Name={m.instance_name}" if m.instance_name else ""
        lines.append(f"    #{m.index:>3}  type={m.type_id:<4} {cat_name} ({cat_cat}){extra}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    # First thing in every entry point: this process IS the
    # application, so it may open the user's real index and settings.
    # Anything that does not say this is refused - see livedata.py.
    livedata.unlock(__name__)
    # Installs the write guard before anything can write. Every one of the
    # twelve entry points does this, and none of them decides for itself
    # what to protect - see archivort.install_protection. Until it has run,
    # `guard_write` refuses every path (Aufgabe 320).
    archivort.install_protection()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="path to a .pch file")
    args = parser.parse_args(argv)

    if not args.path.is_file():
        print(f"File not found: {args.path}", file=sys.stderr)
        return 1

    print(format_dump(args.path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
