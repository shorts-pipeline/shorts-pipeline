"""Mouth-visibility gate: profile / tiny / cut-off faces fall back to closed-mouth B-roll."""

import numpy as np
import pytest

from pipeline import talking_head_mouth_gate as gate


def _face(*, x=300, y=200, w=100, iod=40, nose_dx=0.0, mouth_y=270, mouth_x0=None, score=0.93):
    """Synthetic YuNet row: x, y, w, h, re(x,y), le(x,y), nose(x,y), rm(x,y), lm(x,y), score."""
    cx = x + w / 2
    rex, lex = cx - iod / 2, cx + iod / 2
    mx0 = cx - iod / 2 if mouth_x0 is None else mouth_x0
    return np.array(
        [x, y, w, w * 1.2, rex, 240, lex, 240, cx + nose_dx * iod, 255, mx0, mouth_y]
        + [mx0 + iod, mouth_y, score],
        dtype=np.float32,
    )


def _classify(face, w=768, h=1280):
    return gate.classify_face(face, image_width=w, image_height=h)


def test_frontal_face_passes():
    v = _classify(_face(iod=42))
    assert v.ok and v.reason is None
    assert v.metrics["eye_face_ratio"] == pytest.approx(0.42, abs=0.01)


def test_strong_three_quarter_still_passes():
    # 0.25-0.30 band: both mouth corners visible; lip sync handles it.
    assert _classify(_face(iod=28, nose_dx=0.6)).ok


def test_profile_rejected():
    v = _classify(_face(iod=18, nose_dx=-1.2))
    assert not v.ok and v.reason == gate.REASON_PROFILE


def test_tiny_face_rejected_before_profile_check():
    # 18040711 seg 3: ~5.8% of frame width, eye ratio fine.
    v = _classify(_face(w=45, iod=14))
    assert not v.ok and v.reason == gate.REASON_FACE_TOO_SMALL


def test_mouth_cut_off_by_frame_edge_rejected():
    v = _classify(_face(x=650, w=68, iod=33, mouth_x0=706), w=720)
    assert not v.ok and v.reason == gate.REASON_MOUTH_OUT_OF_FRAME


def test_fails_open_without_model(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "YUNET_MODEL_PATH", tmp_path / "missing.onnx")
    v = gate.assess_mouth_visibility(tmp_path / "any.png")
    assert v.ok and v.unavailable and v.reason == "model_missing"


def test_no_face_rejected(tmp_path):
    cv2 = pytest.importorskip("cv2")
    if not gate.YUNET_MODEL_PATH.is_file():
        pytest.skip("YuNet model not present")
    blank = tmp_path / "blank.png"
    cv2.imwrite(str(blank), np.full((640, 360, 3), 128, np.uint8))
    v = gate.assess_mouth_visibility(blank)
    assert not v.ok and v.reason == gate.REASON_NO_FACE


@pytest.mark.parametrize(
    ("env", "expected"),
    [("0", False), ("off", False), ("1", True)],
)
def test_env_override(monkeypatch, env, expected):
    monkeypatch.setenv("TALKING_HEAD_MOUTH_GATE", env)
    assert gate.talking_head_mouth_gate_enabled() is expected
