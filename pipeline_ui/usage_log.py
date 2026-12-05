"""Append-only usability log for the pipeline UI (``logs/ui_usage.jsonl``, gitignored)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_MAX_EVENTS_PER_POST = 500
_MAX_FIELD_LEN = 80
_FIELDS = ("t", "s", "kind", "control", "view", "workflow", "value")


def append_ui_usage_events(repo_root: Path, events: Any) -> int:
    """Validate and append client events; returns how many were written."""
    if not isinstance(events, list):
        return 0
    lines: list[str] = []
    for ev in events[:_MAX_EVENTS_PER_POST]:
        if not isinstance(ev, dict):
            continue
        row: dict[str, Any] = {}
        for k in _FIELDS:
            v = ev.get(k)
            if isinstance(v, bool) or v is None:
                if v is not None:
                    row[k] = v
            elif isinstance(v, (str, int, float)):
                row[k] = v[:_MAX_FIELD_LEN] if isinstance(v, str) else v
        if row.get("kind") and row.get("control"):
            lines.append(json.dumps(row, ensure_ascii=False))
    if not lines:
        return 0
    path = repo_root / "logs" / "ui_usage.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(lines)
