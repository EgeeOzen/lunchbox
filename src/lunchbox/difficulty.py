"""How hard is a puzzle? A simple, explainable score from the solver.

score = log10(all expressions / different solutions)   "needle in a haystack": few solutions
                                                        among many expressions = harder
        + 0.6 x operations in the shortest solution      longer chains are harder to see
        + 0.8 if the shortest solution needs a division  division is the step people miss

The score is a heuristic. ``scripts/evaluate_difficulty.py`` checks it against a simulated
player, which is a proxy: it has not been checked against real people.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .solver import Analysis, Expr


@dataclass(frozen=True)
class Features:
    n_solutions: int
    total_expressions: int
    shortest_ops: int
    needs_division: bool

    @property
    def score(self) -> float:
        haystack = math.log10(self.total_expressions / self.n_solutions)
        return haystack + 0.6 * self.shortest_ops + (0.8 if self.needs_division else 0.0)


def uses_division(expr: Expr) -> bool:
    return expr.op == "/" or any(uses_division(k) for k in expr.kids)


def features(analysis: Analysis, target: int) -> Features | None:
    sols = analysis.solutions(target)
    if not sols:
        return None
    total = sum(len(v) for v in analysis.ways.values())
    best = sols[0]                                       # fewest operations
    return Features(len(sols), total, best.size, uses_division(best))


def tier_of(score: float, cuts: list[float]) -> int:
    """Tier 1 (easiest) to len(cuts)+1; ``cuts`` are the ascending score boundaries."""
    return 1 + sum(score >= c for c in cuts)
