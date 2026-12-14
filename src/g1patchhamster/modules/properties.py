"""Derived properties from a module list (Auftrag Abschnitt 2, Stufe 1).

Best-effort from the module-type catalog, not exhaustive protocol
semantics - see catalog.py's NOTE_TRIGGER_MODULE_INDICES docstring for the
specific caveat on "runs standalone".
"""

from __future__ import annotations

from dataclasses import dataclass

from g1patchhamster.modules.catalog import AUDIO_IN_MODULE_INDEX, NOTE_TRIGGER_MODULE_INDICES, OSCILLATOR_CATEGORY
from g1patchhamster.modules.extract import PatchModules


@dataclass
class PatchProperties:
    module_count: int
    cable_count: int
    has_note_trigger_module: bool
    has_audio_in: bool
    has_oscillator: bool
    runs_standalone: bool  # no keyboard/gate/note-trigger module present
    likely_pure_effect: bool  # audio input present, no oscillators
    voices: int | None
    polyphonic: bool | None  # None if voices is unknown


def compute_properties(patch: PatchModules) -> PatchProperties:
    type_ids = {m.type_id for m in patch.modules}
    categories = {m.category for m in patch.modules if m.category}

    has_note_trigger = bool(type_ids & NOTE_TRIGGER_MODULE_INDICES)
    has_audio_in = AUDIO_IN_MODULE_INDEX in type_ids
    has_oscillator = OSCILLATOR_CATEGORY in categories

    return PatchProperties(
        module_count=len(patch.modules),
        cable_count=patch.cable_count,
        has_note_trigger_module=has_note_trigger,
        has_audio_in=has_audio_in,
        has_oscillator=has_oscillator,
        runs_standalone=not has_note_trigger,
        likely_pure_effect=has_audio_in and not has_oscillator,
        voices=patch.voices,
        polyphonic=None if patch.voices is None else patch.voices > 1,
    )
