"""ambient_regions: up to three distinct beds; extras fall back with a warning (no crash)."""

from pipeline.ambient_audio import build_piece_specs

MANIFEST = {
    "default_tag": "prairie_wind",
    "tags": {"river": {}, "prairie_wind": {}, "evening_insects": {}, "campfire": {}},
}


def _durations(n):
    return [{"file": f"segments/{i:02d}.mp3", "duration": 1.0} for i in range(1, n + 1)]


def _narration(regions, ep_tag="river"):
    return {"audio_design": {"ambient_tag": ep_tag, "ambient_regions": regions}}


def test_three_distinct_tags_allowed():
    regions = [
        {"segment_indices": [1], "ambient_tag": "river"},
        {"segment_indices": [2], "ambient_tag": "prairie_wind"},
        {"segment_indices": [3], "ambient_tag": "evening_insects"},
    ]
    specs = build_piece_specs(_durations(3), _narration(regions), MANIFEST)
    assert [t for _, t in specs] == ["river", "prairie_wind", "evening_insects"]


def test_fourth_tag_falls_back_to_default_with_warning(capsys):
    regions = [
        {"segment_indices": [1], "ambient_tag": "river"},
        {"segment_indices": [2], "ambient_tag": "prairie_wind"},
        {"segment_indices": [3], "ambient_tag": "evening_insects"},
        {"segment_indices": [4], "ambient_tag": "campfire"},
    ]
    specs = build_piece_specs(_durations(4), _narration(regions), MANIFEST)
    assert [t for _, t in specs] == ["river", "prairie_wind", "evening_insects", "river"]
    assert "campfire" in capsys.readouterr().err
