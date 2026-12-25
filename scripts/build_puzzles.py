"""Build the daily puzzles for the web page.

    python scripts/build_puzzles.py                     400 days from START
    python scripts/build_puzzles.py --start 2027-06-01 --days 100

Each day gets 3 puzzles for each of the 5 tiers (one per round, because a player who stays on a
tier must not see the same puzzle twice). The puzzles depend only on the date and the
tier boundaries in data/tiers.json, so rebuilding gives exactly the same file.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from lunchbox.generator import puzzle_for_tier

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "puzzles.json"
TIERS = 5
ROUNDS = 3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2026-12-26")
    parser.add_argument("--days", type=int, default=200)
    args = parser.parse_args()

    cuts = json.loads((ROOT / "data" / "tiers.json").read_text(encoding="utf-8"))["cuts"]
    start = date.fromisoformat(args.start)
    used: set = set()
    days = []
    for d in range(args.days):
        day = start + timedelta(days=d)
        row = []
        for tier in range(1, TIERS + 1):
            slot = []
            for r in range(ROUNDS):
                p = puzzle_for_tier(f"{day.isoformat()}-{tier}-{r}", tier, cuts, used)
                used.add(p.key())
                slot.append({"numbers": list(p.numbers), "target": p.target,
                             "steps": [list(s) for s in p.steps], "solutions": p.n_solutions})
            row.append(slot)
        days.append({"date": day.isoformat(), "puzzles": row})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"start": args.start, "tiers": TIERS, "days": days}, separators=(",", ":")),
                   encoding="utf-8")
    print(f"wrote {len(days)} days x {TIERS} tiers x {ROUNDS} rounds to {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
