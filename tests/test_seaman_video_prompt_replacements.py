"""Seaman video_prompt expansion must not double the 'the Newfoundland dog' appositive."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.narration_common import apply_prompt_replacements

_CONFIG = Path(__file__).resolve().parent.parent / "config" / "narration_config.json"
_RULES = json.loads(_CONFIG.read_text(encoding="utf-8"))["video_prompt_replacements"]


def _apply(prompt: str, tmp_path: Path) -> str:
    cues = tmp_path / "cues.json"
    cues.write_text('{"enabled": false, "cues": []}', encoding="utf-8")
    parsed = {"narration_script": [{"video_prompt": prompt}]}
    apply_prompt_replacements(parsed, [], _RULES, video_prompt_cues_path=cues)
    return parsed["narration_script"][0]["video_prompt"]


@pytest.mark.parametrize(
    ("prompt", "expected"),
    [
        ("Seaman lies by the fire.", "Seaman, the Newfoundland dog lies by the fire."),
        ("seaman's coat is wet.", "Seaman, the Newfoundland dog's coat is wet."),
        ("Seaman the Newfoundland lies nearby.", "Seaman, the Newfoundland dog lies nearby."),
        ("Seaman the Newfoundland dog trots on.", "Seaman, the Newfoundland dog trots on."),
        ("Seaman, the Newfoundland dog, wades in.", "Seaman, the Newfoundland dog, wades in."),
        (
            "Seaman, the Newfoundland dog, the Newfoundland dog, is visible.",
            "Seaman, the Newfoundland dog, is visible.",
        ),
    ],
)
def test_seaman_expansion_is_idempotent(prompt: str, expected: str, tmp_path: Path) -> None:
    once = _apply(prompt, tmp_path)
    assert once == expected
    assert _apply(once, tmp_path) == expected
