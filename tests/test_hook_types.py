"""Tests for pipeline.hook_types (episode opening taxonomy)."""

from __future__ import annotations

from pipeline.hook_types import (
    CALLBACK,
    HOOK_TYPES,
    ROTATING_HOOK_TYPES,
    hook_rule_block,
    hook_visual_hint,
    normalize_hook_type,
)


def test_every_hook_type_has_text() -> None:
    for key, spec in HOOK_TYPES.items():
        assert spec.label and spec.planner_definition and spec.phase1_rule and spec.phase2_visual
        assert hook_rule_block(key).startswith(f"{key} — ")
        assert f"'{key}'" in hook_visual_hint(key)


def test_rotating_types_exclude_callback() -> None:
    assert CALLBACK not in ROTATING_HOOK_TYPES
    assert set(ROTATING_HOOK_TYPES) | {CALLBACK} == set(HOOK_TYPES)


def test_normalize_and_unknown() -> None:
    assert normalize_hook_type(" Flash-Forward ") == "flash_forward"
    assert normalize_hook_type("flashforward") == "flash_forward"
    assert normalize_hook_type("STAKES") == "stakes"
    assert normalize_hook_type("bogus") is None
    assert normalize_hook_type(None) is None
    assert hook_rule_block("bogus") is None
    assert hook_visual_hint(None) is None
