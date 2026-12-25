"""Make puzzles. Everything is deterministic: the same date always gives the same puzzles."""
from __future__ import annotations

import random
from dataclasses import dataclass

from .difficulty import Features, features, tier_of
from .solver import Analysis, Expr, analyse

SMALL = list(range(2, 11))
LARGE = [12, 15, 20, 25]
TARGET_MIN, TARGET_MAX = 11, 99


@dataclass(frozen=True)
class Puzzle:
    numbers: tuple[int, ...]
    target: int
    score: float
    n_solutions: int
    shortest_ops: int
    steps: tuple[tuple[int, str, int, int], ...]     # one shortest solution, as (a, op, b, result)

    def key(self) -> tuple:
        return (tuple(sorted(self.numbers)), self.target)


def steps_of(expr: Expr) -> list[tuple[int, str, int, int]]:
    """Turn an expression into the moves a player would make, in order."""
    if not expr.kids:
        return []
    out: list[tuple[int, str, int, int]] = []
    for kid in expr.kids:
        out += steps_of(kid)
    acc = expr.kids[0].value
    for kid in expr.kids[1:]:
        if expr.op == "+":
            nxt = acc + kid.value
        elif expr.op == "*":
            nxt = acc * kid.value
        elif expr.op == "-":
            nxt = acc - kid.value
        else:
            nxt = acc // kid.value
        out.append((acc, "x" if expr.op == "*" else expr.op, kid.value, nxt))
        acc = nxt
    return out


def draw_numbers(rng: random.Random, count: int) -> tuple[int, ...]:
    """Mostly small numbers, sometimes one larger one."""
    nums = rng.sample(SMALL, count - 1) if rng.random() < 0.5 else [rng.choice(SMALL) for _ in range(count - 1)]
    nums.append(rng.choice(LARGE) if rng.random() < 0.4 else rng.choice(SMALL))
    rng.shuffle(nums)
    return tuple(nums)


def candidate_targets(analysis: Analysis) -> list[int]:
    """Targets worth asking: two digits, not already on the board, needing at least two steps."""
    given = set(analysis.numbers)
    out = []
    for value in analysis.ways:
        if TARGET_MIN <= value <= TARGET_MAX and value not in given:
            f = features(analysis, value)
            if f and f.shortest_ops >= 2:
                out.append(value)
    return sorted(out)


def sample_puzzle(rng: random.Random, count: int | None = None) -> tuple[Analysis, int] | None:
    analysis = analyse(draw_numbers(rng, count or rng.choice([4, 5])))
    targets = candidate_targets(analysis)
    if not targets:
        return None
    return analysis, rng.choice(targets)


def make_puzzle(analysis: Analysis, target: int) -> Puzzle:
    f = features(analysis, target)
    best = analysis.solutions(target)[0]
    return Puzzle(analysis.numbers, target, round(f.score, 3), f.n_solutions, f.shortest_ops,
                  tuple(steps_of(best)))


def puzzle_for_tier(seed: str, tier: int, cuts: list[float], used: set | None = None,
                    max_tries: int = 5000) -> Puzzle:
    """Draw puzzles with a seeded generator until one falls into the wanted tier."""
    rng = random.Random(seed)
    used = used if used is not None else set()
    for _ in range(max_tries):
        got = sample_puzzle(rng)
        if not got:
            continue
        analysis, target = got
        if (tuple(sorted(analysis.numbers)), target) in used:
            continue
        f = features(analysis, target)
        if tier_of(f.score, cuts) == tier:
            return make_puzzle(analysis, target)
    raise RuntimeError(f"no puzzle found for tier {tier} (seed {seed})")
