"""narration-to-video: a gated talking_head anchor renders via the B-roll fallback, not lip sync."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from pipeline.conversation_scene_anchor import TalkingHeadAnchorResolution
from pipeline.run_report import RunReportDocument
from pipeline.talking_head_mouth_gate import MouthVisibility

_REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "narration_to_video", _REPO / "narration-to-video.py"
)
assert _spec and _spec.loader
_ntv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ntv)


class _Episode:
    def __len__(self) -> int:
        return 3

    def talking_head_indices(self, _segments):
        return {3}


@pytest.fixture
def harness(tmp_path, monkeypatch):
    anchor = tmp_path / "anchors" / "03_clark.png"
    anchor.parent.mkdir()
    anchor.write_bytes(b"png")
    # Stand-in portrait so the test doesn't depend on character-portraits/ (absent in the public export).
    portrait = tmp_path / "clark.png"
    portrait.write_bytes(b"png")
    monkeypatch.setattr(
        _ntv.FalVendor, "_portrait_path_for_character", staticmethod(lambda *_: portrait)
    )
    narr = {
        "narration_script": [
            {},
            {},
            {"visual_mode": "talking_head", "talking_head_subject": "clark"},
        ]
    }
    calls: dict[str, list] = {"lip_sync": [], "fallback": []}

    monkeypatch.setattr(_ntv, "load_narration", lambda _d: narr)
    monkeypatch.setattr(
        _ntv,
        "build_episode_segment_plans",
        lambda *_a, **_k: _Episode(),
    )
    monkeypatch.setattr(_ntv, "load_narration_config", lambda: {})
    monkeypatch.setattr(_ntv, "talking_head_mouth_gate_enabled", lambda: True)
    monkeypatch.setattr(
        _ntv,
        "resolve_talking_head_scene_anchor",
        lambda **_k: TalkingHeadAnchorResolution(image_path=anchor, standalone=True),
    )
    monkeypatch.setattr(_ntv, "generate_talking_head_clip", lambda **k: calls["lip_sync"].append(k))

    def fallback(idx, anchor_char):
        calls["fallback"].append((idx, anchor_char))
        out = tmp_path / f"{idx:02d}.mp4"
        out.write_bytes(b"mp4")
        return out

    def run(vis: MouthVisibility):
        monkeypatch.setattr(_ntv, "assess_mouth_visibility", lambda _p: vis)
        report = RunReportDocument(date_id="18040711", vendor="fal")
        paths = _ntv._generate_fal_talking_head_clips(
            date_id="18040711",
            output_dir=tmp_path,
            modes=["b_roll", "b_roll", "talking_head"],
            segment_indices=None,
            repo_root=_REPO,
            prompts=["", "", "FAL_IMAGE_CHAR=clark FAL_SCENE_ANCHOR=1 Clark speaks."],
            fal_openings=[None, None, "Clark at the picket line."],
            fal_world_segments=["", "", ""],
            fal_core_overrides=[None, None, None],
            aspect_ratio="9:16",
            reuse_scene_anchor_stills=True,
            run_report=report,
            broll_fallback=fallback,
        )
        return paths, report

    return run, calls


def test_profile_anchor_uses_broll_fallback(harness):
    run, calls = harness
    paths, report = run(MouthVisibility(False, "profile", {"eye_face_ratio": 0.2}))
    assert calls["fallback"] == [(3, "clark")]
    assert calls["lip_sync"] == []
    assert [p.name for p in paths] == ["03.mp4"]
    (row,) = report.talking_head_rows
    assert row.action == "downgraded_to_b_roll"
    assert row.reason_code == "mouth_not_visible:profile"


def test_visible_mouth_goes_to_lip_sync(harness):
    run, calls = harness
    run(MouthVisibility(True, None, {"eye_face_ratio": 0.42}))
    assert calls["fallback"] == []
    assert len(calls["lip_sync"]) == 1
