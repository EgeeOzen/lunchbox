"""A simulated player, used to check that 'harder' puzzles really are harder to solve.

The player plays like a hurried person: at each step it takes a move that makes the target if
there is one, otherwise a random legal move. We play many games and count how often it wins.
This is a proxy, not a real person.
"""
from __future__ import annotations

import random

from .solver import Expr, combine, leaf


def play_once(numbers: tuple[int, ...], target: int, rng: random.Random) -> bool:
    tiles = [leaf(x) for x in numbers]
    while len(tiles) > 1:
        moves = []
        for i in range(len(tiles)):
            for j in range(len(tiles)):
                if i == j:
                    continue
                for op in "+*-/":
                    if op in "+*" and j < i:
                        continue
                    e = combine(tiles[i], tiles[j], op)
                    if e:
                        moves.append((i, j, e))
        if not moves:
            return False
        winning = [m for m in moves if m[2].value == target]
        i, j, e = rng.choice(winning or moves)
        if e.value == target:
            return True
        tiles = [t for k, t in enumerate(tiles) if k not in (i, j)] + [e]
    return tiles[0].value == target


def win_rate(numbers: tuple[int, ...], target: int, games: int = 200, seed: int = 0) -> float:
    rng = random.Random(seed)
    return sum(play_once(numbers, target, rng) for _ in range(games)) / games
