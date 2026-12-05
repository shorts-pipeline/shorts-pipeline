"""Cast-dialogue b_roll segments anchor the speaker, not a bystander the narration names.

Regression for 18040720 segment 4: Ordway reports Pryor's deer, and the portrait anchor
went to Pryor, so the video showed Pryor while Ordway's voice played.
"""

from __future__ import annotations

import pytest

import pipeline.narration_characters.matching as matching
from pipeline.narration_characters import (
    assign_reference_character_hints,
    character_portrait_asset_exists,
    dialogue_cast_speaker_ids,
    reference_includes_speaker,
)
from pipeline.narration_phase2 import merge_phase1_phase2

DATE_ID = "18040720"
CHAR_CFG = {"enabled": True, "max_per_episode": 6, "max_per_character": 3}

NARRATION = (
    "Ordway answers with the evening's better news—Sergeant Pryor and Joseph Field's "
    "two deer—while voicing quiet worry over Drouillard's fever."
)
DIALOGUE = [
    {
        "speaker_id": "ordway",
        "text": "Sergeant Pryor and Joseph Field bring in two deer this evening, Captain.",
    }
]


@pytest.fixture(autouse=True)
def _require_portraits(monkeypatch):
    if not (character_portrait_asset_exists("ordway") and character_portrait_asset_exists("pryor")):
        pytest.skip("ordway/pryor portraits not present")
    # Make Pryor look "underused" so the old least-used tie-break would pick him.
    monkeypatch.setattr(
        matching, "load_character_usage", lambda: {"totals": {"ordway": 50, "pryor": 0}}
    )


def _segment() -> dict:
    return {
        "segment_index": 1,
        "segment_type": "observation",
        "visual_mode": "b_roll",
        "narration": NARRATION,
        "dialogue": [dict(r) for r in DIALOGUE],
    }


def test_dialogue_cast_speaker_ids_skips_narrator_and_blank():
    seg = {
        "dialogue": [
            {"speaker_id": "narrator", "text": "x"},
            {"speaker_id": "Clark", "text": "a"},
            {"speaker_id": "ordway", "text": "  "},
            {"speaker_id": "clark", "text": "b"},
        ]
    }
    assert dialogue_cast_speaker_ids(seg) == ["clark"]


def test_reference_includes_speaker_composite():
    assert reference_includes_speaker("ordway", ["ordway"])
    assert not reference_includes_speaker("pryor", ["ordway"])
    assert not reference_includes_speaker(None, ["ordway"])


def test_hint_prefers_speaker_over_named_bystander():
    hints = assign_reference_character_hints({"segments": [_segment()]}, DATE_ID, CHAR_CFG)
    assert hints == ["ordway"]


def test_merge_anchors_speaker_not_bystander():
    vs = {
        "primary_visual": (
            "Pryor lowers a heavy provision sack beside the fire as Ordway crouches to "
            "inspect the contents."
        ),
        "secondary_elements": "Tents stand in a row behind the fire.",
        "motion_style": "static",
        "pacing_note": "moderate",
        "opening_frame": "Pryor walking into camp with a provision sack over his shoulder.",
    }
    phase1 = {"segments": [_segment()]}
    phase2 = {"scene_plan": [{"segment_index": 1, "visual_strategy": vs}]}
    merged, used = merge_phase1_phase2(
        phase1, phase2, character_config=CHAR_CFG, date_id=DATE_ID, dialogue_mode=True
    )
    seg = merged["narration_script"][0]
    assert seg.get("reference_character_id") == "ordway"
    assert used.get("pryor", 0) == 0
