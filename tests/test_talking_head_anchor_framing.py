"""Talking-head scene anchors must keep the face toward camera (lip-sync needs a visible mouth)."""

from video_vendors.fal_scene_anchor_i2i import (
    _FAL_I2I_NEGATIVE_MAX_LEN,
    build_scene_anchor_i2i_prompt,
    compose_fal_i2i_negative_for_human,
)

_OPENING = "Clark stands at the picket line, gazing at a gray horse in the middle distance."


def _build(*, talking_head: bool, character_id: str = "clark", opening: str | None = _OPENING):
    return build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized="Clark at the picket line.",
        character_id=character_id,
        segment_index=1,
        opening_frames=[opening],
        world_prefix_for_i2i="Photorealistic period scene set in early 1800's.",
        aggressive=False,
        sanitize=lambda text, aggressive=False: text,
        talking_head=talking_head,
    )


def test_talking_head_framing_precedes_opening_frame():
    prompt = _build(talking_head=True)
    assert "LIP-SYNC FRAMING" in prompt
    assert "never side profile" in prompt
    # Early tokens weigh more: the constraint must land before the gaze-target sentence.
    assert prompt.index("LIP-SYNC FRAMING") < prompt.index(_OPENING)


def test_framing_absent_for_b_roll_anchor():
    assert "LIP-SYNC FRAMING" not in _build(talking_head=False)


def test_framing_on_fallback_path_without_opening_frame():
    assert "LIP-SYNC FRAMING" in _build(talking_head=True, opening=None)


def test_framing_skipped_for_animal_anchor():
    assert "LIP-SYNC FRAMING" not in _build(talking_head=True, character_id="seaman")


def test_talking_head_negative_adds_profile_terms_within_limit():
    neg = compose_fal_i2i_negative_for_human(prompt=_OPENING, talking_head=True)
    assert "side profile" in neg
    assert "extra limbs" in neg  # human limb-safety suffix is still kept
    assert len(neg) <= _FAL_I2I_NEGATIVE_MAX_LEN
    assert "side profile" not in compose_fal_i2i_negative_for_human(prompt=_OPENING)
