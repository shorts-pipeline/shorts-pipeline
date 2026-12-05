"""Summarize pipeline UI usage from logs/ui_usage.jsonl.

Shows most-used controls and, given the controls present in index.html, the ones
never touched — candidates for removal.

    .\\.venv\\Scripts\\python.exe scripts\\ui_usage_report.py [--top 30]
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "logs" / "ui_usage.jsonl"
INDEX = ROOT / "pipeline_ui" / "index.html"


def _html_controls() -> set[str]:
    html = INDEX.read_text(encoding="utf-8")
    return {
        "#" + m for m in re.findall(r"<(?:button|input|select|summary)[^>]*\bid=\"([^\"]+)\"", html)
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=30)
    args = ap.parse_args()
    if not LOG.is_file():
        raise SystemExit(f"No data yet: {LOG} (use the UI with the server running first).")
    rows = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines() if x.strip()]
    acts = [r for r in rows if r.get("kind") != "page_load"]
    days = sorted({r["t"][:10] for r in rows if r.get("t")})
    sessions = len({r.get("s") for r in rows})
    print(f"{len(rows)} events, {sessions} page sessions, {days[0]} .. {days[-1]}\n")

    counts = Counter((r["kind"], r["control"]) for r in acts)
    print(f"Top {args.top} interactions:")
    for (kind, ctl), n in counts.most_common(args.top):
        print(f"  {n:5d}  {kind:7s} {ctl}")

    print("\nWorkflow tab usage:")
    for wf, n in Counter(
        r.get("workflow")
        for r in rows
        if r.get("kind") == "page_load" or r.get("control", "").startswith("workflow=")
    ).most_common():
        print(f"  {n:5d}  {wf or '(none)'}")

    seen = {c for _, c in counts}
    unused = sorted(_html_controls() - seen)
    print(
        f"\nControls in index.html never used ({len(unused)}; dynamic form fields are not listed):"
    )
    for c in unused:
        print("  ", c)


if __name__ == "__main__":
    main()
