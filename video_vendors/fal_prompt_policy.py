"""Detect weapon, swim, and animal-focal policies in Wan/FAL prompt text."""

from __future__ import annotations

import re

_EMPTY_HANDS_SIGNAL_RE = re.compile(
    r"(?i)\b(?:"
    r"empty hands?|hands empty|no musket|no rifle|no longarm|no firearms?|"
    r"longarm(?:s)? out of frame|firearms? out of frame|without (?:a )?(?:musket|rifle|longarm)"
    r")\b"
)

_HUNT_OR_ARMED_RE = re.compile(
    r"(?i)\b(?:"
    r"hunt(?:ing|er|ed)?|stalk(?:ing)?|game animal|"
    r"priming powder|loading powder|shouldered longarm|shouldered musket|shouldered rifle|"
    r"longarm grounded|grounded (?:at|beside) (?:his|her) side|grounded musket|grounded rifle|"
    r"aim(?:ing|s)? (?:a |the )?(?:musket|rifle|longarm)|"
    r"spyglass.{0,40}(?:deer|elk)|distant live (?:deer|elk)"
    r")\b"
)

_ANIMAL_FOCAL_SUBJECT_RE = re.compile(
    r"(?i)\b(?:"
    r"seaman|newfoundland(?: dog)?|companion dog|the dog|scout.?animal|"
    r"horse|mule|oxen?|livestock"
    r")\b"
)

_ANIMAL_FOCAL_COMPOSITION_RE = re.compile(
    r"(?i)\b(?:"
    r"sole focal|single animal|animal as (?:the )?(?:clear )?focal|"
    r"alone in frame|no (?:armed |rifle |musket )"
    r")\b"
)

_SWIM_RE = re.compile(r"(?i)\b(?:swim(?:s|ming)?|swam|swimmers?)\b")

# Person cue for swim prompts with no reference character ("squirrels swimming" is not a person).
_HUMAN_CUE_RE = re.compile(
    r"(?i)\b(?:he|his|him|man|men|crew|boatm[ae]n|soldiers?|privates?|captains?|"
    r"sergeants?|swimmers?|clark|lewis|york|drouillard|ordway|pryor|colter|fields)\b"
)

_WEAPON_PROP_RE = re.compile(
    r"(?i)\b(?:"
    r"rifles?|muskets?|longarms?|firearms?|weapons?|guns?|pistols?|bayonets?|"
    r"priming powder|loading powder|powder horn"
    r")\b"
)


def prompt_has_empty_hands_policy(text: str) -> bool:
    return bool(_EMPTY_HANDS_SIGNAL_RE.search(text or ""))


def prompt_is_hunt_or_armed(text: str) -> bool:
    return bool(_HUNT_OR_ARMED_RE.search(text or ""))


def prompt_mentions_weapon_prop(text: str) -> bool:
    """True when the prompt mentions firearms/weapons as props (for conditional negatives)."""
    return bool(_WEAPON_PROP_RE.search(text or "")) or prompt_is_hunt_or_armed(text)


def prompt_mentions_swim(text: str) -> bool:
    return bool(_SWIM_RE.search(text or ""))


def prompt_is_human_swim(text: str, *, character_id: str | None = None) -> bool:
    """True when a person swims in the segment (wardrobe override + face-up guards).

    Skipped for animal reference characters (Seaman swimming keeps the animal branch) and,
    with no reference character, when no person is named (fish, squirrels, a beaver).
    """
    t = text or ""
    if not prompt_mentions_swim(t):
        return False
    cid = (character_id or "").strip()
    if cid:
        try:
            from . import _is_animal_character

            if _is_animal_character(cid):
                return False
        except Exception:
            pass
        return _swim_attributed_to_character(t, cid)
    return bool(_HUMAN_CUE_RE.search(t))


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?;])\s+")
# "he swims", "he then swam" — the pronoun is the swimmer, not "behind him, Bratton swims".
_PRONOUN_SWIMMER_RE = re.compile(r"(?i)\bhe\s+(?:\w+\s+){0,3}?(?:swim(?:s|ming)?|swam)\b")


def _cast_name_tokens() -> dict[str, set[str]]:
    """character id -> lowercase id, surname/first-name words, and aliases."""
    out: dict[str, set[str]] = {}
    try:
        from pipeline.narration_characters import load_characters

        for c in load_characters():
            toks = {c.id.lower()}
            toks.update(w.lower() for w in re.findall(r"[A-Za-z']{3,}", c.name or ""))
            toks.update(a.strip().lower() for a in c.aliases if a.strip())
            out[c.id.lower()] = toks
    except Exception:
        pass
    return out


def _mentions_any(low_text: str, names: set[str]) -> bool:
    return any(re.search(rf"\b{re.escape(n)}\b", low_text) for n in names)


def _swim_attributed_to_character(text: str, character_id: str) -> bool:
    """True when a swim sentence names the anchored character, or is an unnamed "he swims".

    A sentence where someone else swims (e.g. "Bratton swims for the bank" behind an anchored,
    sick Drouillard) or an anonymous "a swimmer" must not strip the anchor's coat or pose them
    in the water.
    """
    cid = character_id.strip().lower()
    cast = _cast_name_tokens()
    own = cast.get(cid, set()) | {cid}
    # Words shared with the anchor (e.g. "field" for both Fields brothers) don't count as others.
    others = set().union(*(v for k, v in cast.items() if k != cid)) - own if cast else set()
    for sentence in _SENTENCE_SPLIT_RE.split(text):
        if not _SWIM_RE.search(sentence):
            continue
        low = sentence.lower()
        if _mentions_any(low, own):
            return True
        if _PRONOUN_SWIMMER_RE.search(sentence) and not _mentions_any(low, others):
            return True
    return False


def prompt_mentions_animal_focal_subject(text: str) -> bool:
    return bool(_ANIMAL_FOCAL_SUBJECT_RE.search(text or ""))


def prompt_requests_animal_focal_composition(text: str) -> bool:
    return bool(_ANIMAL_FOCAL_COMPOSITION_RE.search(text or ""))


def prompt_is_animal_focal(
    text: str,
    *,
    character_id: str | None = None,
) -> bool:
    """True when the segment should keep one animal as sole focal subject."""
    if character_id:
        try:
            from . import _is_animal_character

            if _is_animal_character(character_id):
                return True
        except Exception:
            pass
    if prompt_requests_animal_focal_composition(text):
        return True
    if prompt_mentions_animal_focal_subject(text) and not prompt_is_hunt_or_armed(text):
        return True
    return False


def should_apply_weapon_to_longarms_rewrite(text: str) -> bool:
    """First-pass sanitizer: skip weapons→longarms when empty-hands or hunt/armed policy is set."""
    if prompt_has_empty_hands_policy(text):
        return False
    if prompt_is_hunt_or_armed(text):
        return False
    return True


def should_apply_aggressive_weapon_softening(text: str) -> bool:
    """Aggressive retry: soften weapon terms only when not hunt/armed and not empty-hands."""
    if prompt_has_empty_hands_policy(text):
        return False
    if prompt_is_hunt_or_armed(text):
        return False
    return True
