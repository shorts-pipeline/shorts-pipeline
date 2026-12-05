"""
Mouth-visibility gate for talking_head scene anchors.

An audio-driven lip-sync model (HeyGen / OmniHuman / SadTalker) needs the speaker's mouth facing
the camera. When the i2i anchor still comes back in profile, or the face is too small to animate,
the sync reads as broken however well the audio matches. This gate inspects the anchor with
OpenCV's YuNet face detector (five landmarks: eyes, nose tip, mouth corners) so the caller can
render the segment as closed-mouth B-roll over the dialogue audio instead.

Calibrated 2026-10-09 against every on-disk talking_head anchor (92 stills): eye spacing / face-box
width is >= ~0.34 for frontal / mild three-quarter faces, 0.25-0.30 for strong three-quarter
(both mouth corners still visible -- left on lip sync), and < 0.25 for profiles with an edge-on
mouth. ``18040711`` seg 3 (confirmed bad sync) passes the profile test but its face is ~5.8% of
frame width. Not detected: a hand over a frontal mouth (landmarks don't see occlusion).

Config (``config/narration_config.json``)::

    "talking_head_mouth_gate": {"enabled": true, "min_face_width_ratio": 0.07,
                                "min_eye_face_ratio": 0.25, "min_score": 0.6}

Env ``TALKING_HEAD_MOUTH_GATE=0|1`` overrides ``enabled``. Fails open (passes the anchor) when
OpenCV or the model file is unavailable.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
YUNET_MODEL_PATH = _REPO_ROOT / "models" / "face_detection_yunet_2023mar.onnx"

DEFAULT_MIN_FACE_WIDTH_RATIO = 0.07
DEFAULT_MIN_EYE_FACE_RATIO = 0.25
DEFAULT_MIN_SCORE = 0.6

REASON_NO_FACE = "no_face"
REASON_PROFILE = "profile"
REASON_FACE_TOO_SMALL = "face_too_small"
REASON_MOUTH_OUT_OF_FRAME = "mouth_out_of_frame"


@dataclass
class MouthVisibility:
    ok: bool
    reason: str | None = None
    metrics: dict[str, float] = field(default_factory=dict)
    unavailable: bool = False


def _gate_config() -> dict[str, Any]:
    from pipeline.narration_common import load_narration_config

    block = (load_narration_config() or {}).get("talking_head_mouth_gate")
    return block if isinstance(block, dict) else {}


def talking_head_mouth_gate_enabled() -> bool:
    raw = (os.environ.get("TALKING_HEAD_MOUTH_GATE") or "").strip().lower()
    if raw in ("0", "false", "no", "off"):
        return False
    if raw in ("1", "true", "yes", "on"):
        return True
    return bool(_gate_config().get("enabled", True))


def classify_face(
    face: Any,
    *,
    image_width: int,
    image_height: int,
    min_face_width_ratio: float = DEFAULT_MIN_FACE_WIDTH_RATIO,
    min_eye_face_ratio: float = DEFAULT_MIN_EYE_FACE_RATIO,
) -> MouthVisibility:
    """Classify one YuNet detection row (x, y, w, h, 5 landmark x/y pairs, score)."""
    fw = float(face[2])
    rex, rey, lex, ley, nx, _ny, rmx, rmy, lmx, lmy = (float(v) for v in face[4:14])
    iod = ((lex - rex) ** 2 + (ley - rey) ** 2) ** 0.5
    metrics = {
        "score": round(float(face[14]), 3),
        "face_width_ratio": round(fw / max(image_width, 1), 3),
        "eye_face_ratio": round(iod / max(fw, 1.0), 3),
        "yaw": round((nx - (rex + lex) / 2) / max(iod, 1.0), 3),
    }
    if metrics["face_width_ratio"] < min_face_width_ratio:
        return MouthVisibility(False, REASON_FACE_TOO_SMALL, metrics)
    if metrics["eye_face_ratio"] < min_eye_face_ratio:
        return MouthVisibility(False, REASON_PROFILE, metrics)
    for mx, my in ((rmx, rmy), (lmx, lmy)):
        if not (0 <= mx < image_width and 0 <= my < image_height):
            return MouthVisibility(False, REASON_MOUTH_OUT_OF_FRAME, metrics)
    return MouthVisibility(True, None, metrics)


def assess_mouth_visibility(image_path: Path) -> MouthVisibility:
    """Run YuNet on ``image_path`` and judge whether the main face's mouth is lip-syncable."""
    try:
        import cv2
    except ImportError:
        return MouthVisibility(True, "opencv_unavailable", unavailable=True)
    if not YUNET_MODEL_PATH.is_file():
        return MouthVisibility(True, "model_missing", unavailable=True)
    img = cv2.imread(str(image_path))
    if img is None:
        return MouthVisibility(True, "unreadable_image", unavailable=True)

    cfg = _gate_config()
    min_score = float(cfg.get("min_score", DEFAULT_MIN_SCORE))
    h, w = img.shape[:2]
    detector = cv2.FaceDetectorYN.create(str(YUNET_MODEL_PATH), "", (w, h), min_score, 0.3, 5000)
    _, faces = detector.detect(img)
    if faces is None or len(faces) == 0:
        return MouthVisibility(False, REASON_NO_FACE)
    # The speaker is the largest confident face; background crew are small.
    main = max(faces, key=lambda f: float(f[2]) * float(f[3]) * float(f[14]))
    return classify_face(
        main,
        image_width=w,
        image_height=h,
        min_face_width_ratio=float(cfg.get("min_face_width_ratio", DEFAULT_MIN_FACE_WIDTH_RATIO)),
        min_eye_face_ratio=float(cfg.get("min_eye_face_ratio", DEFAULT_MIN_EYE_FACE_RATIO)),
    )


# Appended to the segment's video prompt when it is re-rendered as B-roll: Kling/Wan otherwise
# animate an open, talking mouth with no connection to the dialogue audio.
CLOSED_MOUTH_BROLL_CLAUSE = (
    " The on-screen figure is not speaking: mouth closed and still for the whole clip, no lip "
    "or jaw movement; the dialogue is heard as voice-over. Keep motion to breathing, a slight "
    "head or eye movement, and the scene around them."
)
