"""
Hook-type taxonomy: the different ways an episode can open.

The single source of truth for the hook types the week-arc planner assigns per day
(``pipeline.week_arc``), the Phase 1 opening-sentence rule each type implies, the Phase 2
first-shot visual hint, and the top-level ``hook_type`` field Phase 1 records in narration JSON
(read back by ``pipeline.recent_episode_diversity``).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HookSpec:
    label: str
    planner_definition: str
    phase1_rule: str
    phase2_visual: str


HOOK_TYPES: dict[str, HookSpec] = {
    "action": HookSpec(
        label="Action (in medias res)",
        planner_definition="open mid-motion on a decision, risk, or irreversible step",
        phase1_rule=(
            "Open mid-motion: within the first 10 words the listener grasps a decision underway "
            "or just made, a risk or irreversible step, or a clear change in direction."
        ),
        phase2_visual=(
            "immediate, readable action tied to the hook's stakes—hands doing work, a decision "
            "beat, or motion that implies consequence"
        ),
    ),
    "quote": HookSpec(
        label="Quote",
        planner_definition=(
            "open on a spoken line—a cast line on dialogue days, otherwise a short verbatim "
            "journal phrase; needs a genuinely quotable line in the entry"
        ),
        phase1_rule=(
            "Open on a spoken line. On dialogue days this may be the first cast line. Otherwise "
            "the narrator quotes a short, verbatim phrase from today's journal and attributes it "
            "in the same or next sentence (e.g. '“The river rose six inches,” Clark "
            "wrote.'). Never invent or paraphrase inside quotation marks."
        ),
        phase2_visual=(
            "the speaker or journal-writer in a still, attentive moment that matches the "
            "quoted line—no on-screen text, no visible writing to read"
        ),
    ),
    "question": HookSpec(
        label="Question / mystery",
        planner_definition="open on a curiosity gap the episode answers by its midpoint",
        phase1_rule=(
            "Open on a concrete curiosity gap—a direct question or an unexplained fact from "
            "the journal—and answer it by the episode's midpoint. No abstract or rhetorical "
            "musing ('What drives men into the unknown?')."
        ),
        phase2_visual=(
            "one unexplained, specific detail in frame (a track, a smoke column, an empty "
            "camp) that the narration has not yet explained"
        ),
    ),
    "zag": HookSpec(
        label="Zag (subverted expectation)",
        planner_definition=(
            "set up the obvious expectation, then break it with a journal fact (the "
            "surprising, counterintuitive, or ironic angle)"
        ),
        phase1_rule=(
            "Set up the obvious expectation in at most one clause, then break it with a "
            "specific journal fact in the same or next sentence (e.g. 'The danger that day "
            "wasn't the bear. It was the mosquitoes.')."
        ),
        phase2_visual=(
            "the unexpected element—the thing that broke the expectation—shown plainly, "
            "not the expected one"
        ),
    ),
    "stakes": HookSpec(
        label="Stakes / ticking clock",
        planner_definition=(
            "open on a concrete number, quantity, or deadline from the journal; needs a real "
            "number in the entry"
        ),
        phase1_rule=(
            "Open on a concrete number, quantity, or deadline taken from today's journal "
            "(e.g. 'Three days of flour left.') and make clear why it matters within the "
            "first two sentences. Never invent the figure."
        ),
        phase2_visual=(
            "the scarce or counted resource itself (provisions, powder, canoes, miles of "
            "river) in a way that reads as limited"
        ),
    ),
    "object": HookSpec(
        label="Object / detail",
        planner_definition="open on one striking physical thing from the entry",
        phase1_rule=(
            "Open on one striking, concrete physical object or detail from today's journal "
            "(a claw, a broken pole, a gift, a track) and tie it to the day's stake within "
            "two sentences."
        ),
        phase2_visual="a close-up of that one object, held long enough to read, then context",
    ),
    "flash_forward": HookSpec(
        label="Flash-forward",
        planner_definition=(
            "open by naming a later consequence; ONLY when the outcome is documented in a "
            "later journal entry in this window or is a well-known expedition fact"
        ),
        phase1_rule=(
            "Open by naming a consequence that comes later ('This crossing would cost them "
            "two canoes.') and then return to the moment. Use only an outcome documented in "
            "the journal or a well-established expedition fact—never invent or exaggerate one; "
            "if no such outcome exists, fall back to an action hook."
        ),
        phase2_visual=(
            "the moment just before the consequence—the calm or the first sign of the "
            "trouble—not the consequence itself"
        ),
    ),
    "callback": HookSpec(
        label="Callback (arc bookend)",
        planner_definition=(
            "arc closer only: echo the first day's opening image or line, changed by what "
            "happened over the arc"
        ),
        phase1_rule=(
            "Open by echoing the arc's first-day hook—its image, object, or line—now changed "
            "by what happened since. It must still make sense to a first-time viewer: name "
            "the echoed thing concretely, no 'remember when'."
        ),
        phase2_visual=(
            "a deliberate visual rhyme with the first day's opening shot (same object, "
            "framing, or setting), now changed"
        ),
    ),
}

CALLBACK = "callback"
# Types the planner may use on non-bookend days.
ROTATING_HOOK_TYPES: tuple[str, ...] = tuple(k for k in HOOK_TYPES if k != CALLBACK)
DEFAULT_HOOK_TYPE = "action"


def normalize_hook_type(raw: object) -> str | None:
    """Canonical hook-type id, or None when missing/unknown."""
    key = str(raw or "").strip().lower().replace("-", "_").replace(" ", "_")
    if key in ("flashforward", "flash"):
        key = "flash_forward"
    return key if key in HOOK_TYPES else None


def hook_rule_block(hook_type: object) -> str | None:
    """One-line Phase 1 opening rule for this hook type, or None when unknown."""
    key = normalize_hook_type(hook_type)
    if key is None:
        return None
    return f"{key} — {HOOK_TYPES[key].phase1_rule}"


def hook_visual_hint(hook_type: object) -> str | None:
    """Phase 2 first-segment visual guidance for this hook type, or None when unknown."""
    key = normalize_hook_type(hook_type)
    if key is None:
        return None
    return (
        f"HOOK VISUAL (episode hook_type '{key}'): the first segment should show "
        f"{HOOK_TYPES[key].phase2_visual}."
    )


def planner_taxonomy_lines() -> str:
    """Bulleted hook-type definitions for the week-arc planner system prompt."""
    return "\n".join(f"  - {k}: {spec.planner_definition}" for k, spec in HOOK_TYPES.items())
