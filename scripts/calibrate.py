"""Choose the tier boundaries from a large random sample of puzzles.

    python scripts/calibrate.py            writes data/tiers.json

Tiers are equal-sized slices (quintiles) of the difficulty score, so each tier covers one fifth
of the puzzles the generator can make.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from lunchbox.difficulty import features
from lunchbox.generator import sample_puzzle

OUT = Path(__file__).resolve().parents[1] / "data" / "tiers.json"
SAMPLE = 3000
TIERS = 5


def main() -> None:
    rng = random.Random(2026)
    scores = []
    while len(scores) < SAMPLE:
        got = sample_puzzle(rng)
        if got:
            scores.append(features(*got).score)
    scores.sort()
    cuts = [round(scores[int(len(scores) * k / TIERS)], 3) for k in range(1, TIERS)]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"sample": SAMPLE, "cuts": cuts}, indent=2) + "\n", encoding="utf-8")
    print("tier boundaries:", cuts, "| score range", scores[0], "to", scores[-1])


if __name__ == "__main__":
    main()
