"""Solver for the target-number puzzle.

The puzzle: you get a few small whole numbers and a target. Combine the numbers with
+, -, x and / (each number used at most once) to make the target exactly.

Rules (so that every step is easy to follow on a phone):
  * every intermediate result is a positive whole number
  * subtraction must stay above zero, division must be exact
  * multiplying or dividing by 1 is not allowed (it never helps)

``analyse`` explores every way of combining the numbers once and remembers, for each
reachable value, all *different* ways to make it. Two expressions count as the same when they
differ only by order (a+b = b+a) or grouping ((a+b)+c = a+(b+c)). A puzzle can then be
rated by how many different solutions it has and how much search it takes to find them.
"""
from __future__ import annotations

from dataclasses import dataclass

SYMBOL = {"+": "+", "*": "x", "-": "-", "/": "/"}


class Expr:
    """An expression tree with a canonical text, used to tell different solutions apart."""

    __slots__ = ("op", "kids", "value", "text", "size")

    def __init__(self, op: str, kids: tuple, value: int, text: str, size: int) -> None:
        self.op, self.kids, self.value, self.text, self.size = op, kids, value, text, size

    def __repr__(self) -> str:
        return self.text


def leaf(value: int) -> Expr:
    return Expr("", (), value, str(value), 0)


def combine(a: Expr, b: Expr, op: str) -> Expr | None:
    """Join two expressions with one operation, or None if the rules forbid it."""
    if op == "+":
        value = a.value + b.value
    elif op == "*":
        if a.value == 1 or b.value == 1:
            return None
        value = a.value * b.value
    elif op == "-":
        value = a.value - b.value
        if value <= 0:
            return None
    else:
        if b.value == 1 or a.value % b.value:
            return None
        value = a.value // b.value
    if op in "+*":
        flat = (a.kids if a.op == op else (a,)) + (b.kids if b.op == op else (b,))
        kids = tuple(sorted(flat, key=lambda e: e.text))
        text = "(" + f" {SYMBOL[op]} ".join(k.text for k in kids) + ")"
    else:
        kids = (a, b)
        text = f"({a.text} {SYMBOL[op]} {b.text})"
    return Expr(op, kids, value, text, a.size + b.size + 1)


@dataclass
class Analysis:
    numbers: tuple[int, ...]
    ways: dict[int, dict[str, Expr]]     # value reachable with ANY subset of the numbers -> {text: Expr}

    def solutions(self, target: int) -> list[Expr]:
        return sorted(self.ways.get(target, {}).values(), key=lambda e: (e.size, e.text))


def analyse(numbers: tuple[int, ...] | list[int]) -> Analysis:
    nums = tuple(numbers)
    n = len(nums)
    table: list[dict[int, dict[str, Expr]]] = [dict() for _ in range(1 << n)]
    for i, x in enumerate(nums):
        e = leaf(x)
        table[1 << i] = {x: {e.text: e}}
    for mask in range(1, 1 << n):
        if mask & (mask - 1) == 0:
            continue
        out: dict[int, dict[str, Expr]] = table[mask]
        sub = (mask - 1) & mask
        while sub:
            other = mask ^ sub
            if sub > other:                      # each unordered split once
                for left in table[sub].values():
                    for right in table[other].values():
                        for ea in left.values():
                            for eb in right.values():
                                for op in "+*":
                                    e = combine(ea, eb, op)
                                    if e:
                                        out.setdefault(e.value, {})[e.text] = e
                                for x, y in ((ea, eb), (eb, ea)):
                                    for op in "-/":
                                        e = combine(x, y, op)
                                        if e:
                                            out.setdefault(e.value, {})[e.text] = e
            sub = (sub - 1) & mask
    merged: dict[int, dict[str, Expr]] = {}
    for mask in range(1, 1 << n):
        if mask & (mask - 1) == 0:
            continue
        for value, exprs in table[mask].items():
            merged.setdefault(value, {}).update(exprs)
    return Analysis(nums, merged)
