"""Regressions from the 18040720 anchor preview (mask shown as a still, letterboxed i2i)."""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

from pipeline.scene_anchor_quality import detect_composite_seam_anchor
from video_vendors.fal import FalVendor


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_segment_anchor_lookup_skips_speaker_masks(tmp_path):
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    Image.new("L", (8, 8), 255).save(anchors / "03_ordway_mask.png")
    assert FalVendor._existing_segment_anchor_path(tmp_path, 3) is None
    assert FalVendor._existing_scene_anchor_path(tmp_path, 3, "ordway") is None

    Image.new("RGB", (8, 8), "green").save(anchors / "03_ordway.png")
    assert FalVendor._existing_scene_anchor_path(tmp_path, 3, "ordway").name == "03_ordway.png"


def _textured_scene(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h), (90, 110, 70))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 9):
        d.line([(x, 0), (x, h)], fill=(40 + x % 120, 80, 60), width=3)
    return img


def test_letterboxed_anchor_is_rejected():
    w, h = 768, 1280
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    canvas.paste(_textured_scene(w, h - 420), (0, 210))
    bad, reason = detect_composite_seam_anchor(_png(canvas))
    assert bad and reason == "letterbox_bands"


def test_full_bleed_anchor_passes_letterbox_check():
    bad, reason = detect_composite_seam_anchor(_png(_textured_scene(768, 1280)))
    assert reason != "letterbox_bands"
