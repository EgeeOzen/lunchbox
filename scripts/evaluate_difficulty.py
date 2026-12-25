"""Does the difficulty score mean anything?

For each tier we make puzzles and let a simulated player play each one 200 times. If the tiers
work, the player should win less often in higher tiers. We also compare with a naive rule
("bigger target = harder"). The simulated player is a proxy: this has not been tested on people.

    python scripts/evaluate_difficulty.py
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from lunchbox.generator import puzzle_for_tier
from lunchbox.player import win_rate

ROOT = Path(__file__).resolve().parents[1]
PER_TIER = 120
GAMES = 200


def ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):                       # average rank for ties
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def spearman(x: list[float], y: list[float]) -> float:
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den


def main() -> None:
    cuts = json.loads((ROOT / "data" / "tiers.json").read_text(encoding="utf-8"))["cuts"]
    rows = []
    print(f"{PER_TIER} puzzles per tier, {GAMES} simulated games each\n")
    print(f"{'tier':>4} {'mean win rate':>14} {'median':>8} {'never won':>10} {'solutions (median)':>19} {'shortest solution (ops)':>24}")
    for tier in range(1, 6):
        wins, sols, ops = [], [], []
        for i in range(PER_TIER):
            p = puzzle_for_tier(f"evaluate-{tier}-{i}", tier, cuts)
            w = win_rate(p.numbers, p.target, GAMES, seed=i)
            wins.append(w); sols.append(p.n_solutions); ops.append(p.shortest_ops)
            rows.append((tier, p.score, p.target, w))
        print(f"{tier:>4} {statistics.fmean(wins):14.3f} {statistics.median(wins):8.3f} "
              f"{sum(w == 0 for w in wins) / len(wins):10.2f} {statistics.median(sols):19.0f} "
              f"{statistics.fmean(ops):24.2f}")
    tiers = [r[0] for r in rows]
    win = [r[3] for r in rows]
    print(f"\nSpearman correlation with the simulated win rate (negative = harder puzzles win less):")
    print(f"  tier (our score): {spearman(tiers, win):+.3f}")
    print(f"  target size only: {spearman([r[2] for r in rows], win):+.3f}   (naive rule: bigger target = harder)")


if __name__ == "__main__":
    main()
