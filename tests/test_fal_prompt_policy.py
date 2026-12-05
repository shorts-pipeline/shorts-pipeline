"""Weapon and animal-focal policy helpers for FAL prompts."""

from video_vendors.fal import _sanitize_fal_prompt
from video_vendors.fal_prompt_policy import (
    prompt_has_empty_hands_policy,
    prompt_is_animal_focal,
    prompt_is_hunt_or_armed,
    prompt_mentions_weapon_prop,
    should_apply_aggressive_weapon_softening,
    should_apply_weapon_to_longarms_rewrite,
)
from video_vendors.fal_scene_anchor_i2i import (
    _fal_i2i_policy_suffix,
    build_scene_anchor_i2i_prompt,
)


def test_empty_hands_policy_detected():
    assert prompt_has_empty_hands_policy("Hands empty at his side.")
    assert not prompt_has_empty_hands_policy("Shouldered longarm on the prairie.")


def test_hunt_or_armed_detected():
    assert prompt_is_hunt_or_armed("Stalking elk through timber with a longarm.")
    assert not prompt_is_hunt_or_armed("Campfire near the tents.")


def test_prompt_mentions_weapon_prop():
    assert prompt_mentions_weapon_prop("Musket resting by the tent.")
    assert prompt_mentions_weapon_prop("Stalking elk through timber.")
    assert not prompt_mentions_weapon_prop("Keelboat crew poles through sand bars.")


def test_animal_focal_for_seaman_character():
    assert prompt_is_animal_focal("Riverbank at dusk.", character_id="seaman")


def test_sanitizer_skips_weapon_rewrite_for_empty_hands():
    text = "Council scene with empty hands and no musket."
    out = _sanitize_fal_prompt(text, aggressive=False)
    assert "weapons" not in text.lower() or "longarms" not in out.lower()
    assert "empty hands" in out


def test_sanitizer_aggressive_skips_weapons_when_empty_hands():
    text = "Empty hands; men draw their weapons."
    out = _sanitize_fal_prompt(text, aggressive=True)
    assert "walking sticks" not in out


def test_sanitizer_aggressive_softens_generic_weapons():
    text = "Men draw their weapons on the trail."
    out = _sanitize_fal_prompt(text, aggressive=True)
    assert "walking sticks" in out


def test_should_apply_weapon_rewrite_flags():
    assert not should_apply_weapon_to_longarms_rewrite("Hands empty at camp.")
    assert should_apply_weapon_to_longarms_rewrite("Men ready their weapons.")
    assert not should_apply_aggressive_weapon_softening("Priming powder on the musket.")


def test_i2i_policy_suffix_only_when_explicit():
    assert (
        _fal_i2i_policy_suffix(
            "Photorealistic camp scene. Clark checks lashings.",
            "clark",
        )
        == ""
    )
    suffix = _fal_i2i_policy_suffix(
        "Camp scene with empty hands at his side.",
        "clark",
    )
    assert "do not copy musket" in suffix.lower()


def test_i2i_prompt_includes_policy_suffix():
    prompt = build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized="Camp scene with empty hands.",
        character_id="clark",
        segment_index=1,
        opening_frames=["Clark stands with empty hands."],
        world_prefix_for_i2i="Period scene.",
        aggressive=False,
        sanitize=lambda text, aggressive=False: text,
    )
    assert "do not copy musket" in prompt.lower()


def test_i2i_animal_anchor_blocks_anthropomorphic_hybrid():
    """Seaman anchors must not inherit the human 'clothing / held objects' intro."""
    prompt = build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized=(
            "Keep this breed and build: A large black Newfoundland dog with a thick coat. "
            "Seaman, the Newfoundland dog sits alert beside the men."
        ),
        character_id="seaman",
        segment_index=4,
        opening_frames=[None, None, None, "Seaman seated, watching intently."],
        world_prefix_for_i2i="Photorealistic early-1800s expedition riverbank, period dress and gear.",
        aggressive=False,
        sanitize=lambda text, aggressive=False: text,
    )
    low = prompt.lower()
    # Breed grounding is retained on the opening-frame path.
    assert "newfoundland" in low
    # Anti-anthropomorphism guard is present.
    assert "not anthropomorphic" in low
    assert "four-legged animal" in low
    # The human intro line that invites clothing/held objects is not used.
    assert "held objects follow the opening frame" not in low


def test_i2i_animal_anchor_uses_breed_line_not_motion_timeline():
    """18040717 seg 7: the full multi-pose video prompt in the still produced two Seamans."""
    prompt = build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized=(
            "Photorealistic period scene. "
            "Keep this breed and build: A large black Newfoundland dog with a thick coat. "
            "Seaman lies near the fire ring with his head raised; a gust scatters the haze, "
            "and Seaman lowers his head back onto his paws. By the end of the shot, "
            "Seaman lies still again with his head resting on his paws."
        ),
        character_id="seaman",
        segment_index=1,
        opening_frames=["Seaman lying near the fire ring, head up, ears alert."],
        world_prefix_for_i2i="Prairie camp at dusk.",
        aggressive=False,
        sanitize=lambda text, aggressive=False: text,
    )
    low = prompt.lower()
    assert "keep this breed and build: a large black newfoundland dog" in low
    assert "by the end of the shot" not in low
    assert "lowers his head" not in low
    assert "exactly one of this animal" in low
    assert "lying" in low


def test_animal_anchor_i2i_negative_blocks_duplicate():
    from video_vendors.fal_scene_anchor_i2i import compose_fal_i2i_negative_for_animal_anchor

    neg = compose_fal_i2i_negative_for_animal_anchor()
    assert "two dogs" in neg and "duplicate animal" in neg
    assert len(neg) <= 500


def test_i2i_animal_anchor_fallback_has_anatomy_guard():
    prompt = build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized="Seaman the Newfoundland dog on the riverbank.",
        character_id="seaman",
        segment_index=1,
        opening_frames=None,
        world_prefix_for_i2i="Period scene.",
        aggressive=False,
        sanitize=lambda text, aggressive=False: text,
    )
    assert "not anthropomorphic" in prompt.lower()
    # No "Keep this breed and build:" sentence: the animal description is kept, not dropped.
    assert "seaman the newfoundland dog on the riverbank" in prompt.lower()


def test_human_swim_detected_and_gated():
    from video_vendors.fal_prompt_policy import prompt_is_human_swim

    assert prompt_is_human_swim("Clark swims across the creek.", character_id="clark")
    assert prompt_is_human_swim("Two boatmen swim the line ashore.")
    assert not prompt_is_human_swim("Squirrels swimming across the river.")
    assert not prompt_is_human_swim("Seaman swims after a duck.", character_id="seaman")
    assert not prompt_is_human_swim("Warm light bathing the river.", character_id="clark")
    assert not prompt_is_human_swim("Clark wades the shallow ford.", character_id="clark")


def test_swim_by_someone_else_does_not_tag_the_anchor():
    """18040720 seg 1: Bratton swims behind a sick, anchored Drouillard."""
    from video_vendors.fal_prompt_policy import prompt_is_human_swim

    vp = (
        "George Drouillard, pale and sweating, pushes himself up against sacks. "
        "Behind him through drifting river mist, Private Bratton swims hard for the bank."
    )
    assert not prompt_is_human_swim(vp, character_id="drouillard")
    assert not prompt_is_human_swim(
        "Wide river shot, a swimmer cutting against current. Drouillard lies on deck.",
        character_id="drouillard",
    )
    assert prompt_is_human_swim(
        "Clark sets his coat aside. He swims across the Missouri.", character_id="clark"
    )


def test_swim_wardrobe_suffix_only_on_human_swim():
    swim = _fal_i2i_policy_suffix("Clark swims the Little Nemaha, head above water.", "clark")
    assert "coat, hat, and boots are removed" in swim
    assert "head, face, and shoulders above the surface" in swim
    assert "coat, hat, and boots" not in _fal_i2i_policy_suffix(
        "Clark walks the bank with his longarm.", "clark"
    )


def test_swim_anchor_uses_face_only_lock():
    from video_vendors.fal import _sanitize_fal_prompt

    kwargs = dict(
        character_id="clark",
        segment_index=1,
        world_prefix_for_i2i="Photorealistic period scene, creek.",
        aggressive=False,
        sanitize=_sanitize_fal_prompt,
    )
    swim = build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized="Clark swims the creek.",
        opening_frames=["Clark swims mid-creek, coat, hat, and boots set aside on a log."],
        **kwargs,
    )
    assert "match ONLY the face" in swim
    assert "garment identity" not in swim
    walk = build_scene_anchor_i2i_prompt(
        prompt_without_markers_sanitized="Clark walks the bank.",
        opening_frames=["Clark stands on the bank."],
        **kwargs,
    )
    assert "garment identity" in walk
    assert "match ONLY the face" not in walk
