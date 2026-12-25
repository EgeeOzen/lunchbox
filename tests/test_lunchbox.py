import json
import random
from itertools import permutations
from pathlib import Path

import pytest

from lunchbox.difficulty import features, tier_of
from lunchbox.generator import candidate_targets, puzzle_for_tier, sample_puzzle, steps_of
from lunchbox.player import play_once, win_rate
from lunchbox.solver import analyse, combine, leaf

ROOT = Path(__file__).resolve().parents[1]
CUTS = json.loads((ROOT / "data" / "tiers.json").read_text(encoding="utf-8"))["cuts"]


def evaluate(expr):
    """Compute an expression tree from scratch, checking every rule on the way."""
    if not expr.kids:
        return expr.value
    vals = [evaluate(k) for k in expr.kids]
    acc = vals[0]
    for v in vals[1:]:
        if expr.op == "+":
            acc += v
        elif expr.op == "*":
            assert acc != 1 and v != 1
            acc *= v
        elif expr.op == "-":
            assert acc - v > 0
            acc -= v
        else:
            assert v != 1 and acc % v == 0
            acc //= v
    assert acc > 0
    return acc


def naive_reachable(numbers):
    """Independent check: every value reachable by combining the numbers (values only, no text)."""
    reach = set()

    def go(vals):
        for v in vals:
            reach.add(v)
        if len(vals) < 2:
            return
        for i in range(len(vals)):
            for j in range(len(vals)):
                if i == j:
                    continue
                a, b = vals[i], vals[j]
                rest = [v for k, v in enumerate(vals) if k not in (i, j)]
                results = {a + b}
                if a != 1 and b != 1:
                    results.add(a * b)
                if a > b:
                    results.add(a - b)
                if b != 1 and a % b == 0:
                    results.add(a // b)
                for r in results:
                    go(rest + [r])

    go(list(numbers))
    return reach


@pytest.mark.parametrize("numbers", [(2, 3, 5), (4, 6, 8, 2), (3, 3, 7, 10), (9, 2, 2, 5, 6)])
def test_solver_reaches_exactly_the_same_values_as_a_naive_search(numbers):
    analysis = analyse(numbers)
    single = set(numbers)
    assert set(analysis.ways) | single == naive_reachable(numbers)


def test_every_solution_evaluates_to_its_value_and_obeys_the_rules():
    analysis = analyse((3, 5, 7, 2, 10))
    for value, exprs in analysis.ways.items():
        for expr in exprs.values():
            assert evaluate(expr) == value


def test_order_and_grouping_do_not_make_new_solutions():
    a, b, c = leaf(2), leaf(3), leaf(4)
    left = combine(combine(a, b, "+"), c, "+")
    right = combine(a, combine(b, c, "+"), "+")
    assert left.text == right.text
    assert combine(a, b, "*").text == combine(b, a, "*").text
    assert combine(a, b, "-") is None and combine(b, a, "-") is not None   # 2-3 is not allowed


def test_rules_forbid_zero_fractions_and_multiplying_by_one():
    assert combine(leaf(4), leaf(4), "-") is None
    assert combine(leaf(7), leaf(2), "/") is None
    assert combine(leaf(6), leaf(1), "*") is None
    assert combine(leaf(6), leaf(1), "/") is None
    assert combine(leaf(6), leaf(3), "/").value == 2


def test_steps_replay_to_the_target_using_each_number_at_most_once():
    rng = random.Random(5)
    for _ in range(25):
        got = sample_puzzle(rng)
        if not got:
            continue
        analysis, target = got
        steps = steps_of(analysis.solutions(target)[0])
        board = list(analysis.numbers)
        for a, op, b, r in steps:
            board.remove(a)
            board.remove(b)
            expected = combine(leaf(a), leaf(b), "*" if op == "x" else op)
            assert expected is not None and expected.value == r
            board.append(r)
        assert target in board


def test_targets_are_two_digit_and_need_real_work():
    analysis = analyse((3, 5, 7, 2))
    for t in candidate_targets(analysis):
        assert 11 <= t <= 99 and t not in analysis.numbers
        assert features(analysis, t).shortest_ops >= 2


def test_puzzles_are_deterministic_and_land_in_their_tier():
    for tier in (1, 3, 5):
        one = puzzle_for_tier(f"test-{tier}", tier, CUTS)
        two = puzzle_for_tier(f"test-{tier}", tier, CUTS)
        assert one == two
        assert tier_of(one.score, CUTS) == tier


def test_tiers_get_harder_on_average():
    scores = [[puzzle_for_tier(f"mono-{t}-{i}", t, CUTS).score for i in range(8)] for t in range(1, 6)]
    means = [sum(s) / len(s) for s in scores]
    assert means == sorted(means)


def test_tier_cuts_are_ascending_and_tier_of_works():
    assert CUTS == sorted(CUTS) and len(CUTS) == 4
    assert tier_of(CUTS[0] - 1, CUTS) == 1 and tier_of(CUTS[-1] + 1, CUTS) == 5


def test_simulated_player_is_deterministic_and_in_range():
    assert win_rate((3, 5, 7, 2), 31, 50, seed=1) == win_rate((3, 5, 7, 2), 31, 50, seed=1)
    assert 0 <= win_rate((3, 5, 7, 2), 31, 50, seed=2) <= 1
    assert play_once((2, 3), 5, random.Random(0)) is True      # the only move makes the target


PUZZLES = ROOT / "docs" / "puzzles.json"


@pytest.mark.skipif(not PUZZLES.exists(), reason="docs/puzzles.json has not been built")
def test_built_calendar_is_complete_unique_and_solvable():
    data = json.loads(PUZZLES.read_text(encoding="utf-8"))
    seen = set()
    for day in data["days"]:
        assert len(day["puzzles"]) == data["tiers"] == 5
        assert all(len(slot) == 3 for slot in day["puzzles"])
        for p in [p for slot in day["puzzles"] for p in slot]:
            key = (tuple(sorted(p["numbers"])), p["target"])
            assert key not in seen
            seen.add(key)
            board = list(p["numbers"])
            for a, op, b, r in p["steps"]:
                board.remove(a)
                board.remove(b)
                board.append(r)
            assert p["target"] in board
    dates = [d["date"] for d in data["days"]]
    assert dates == sorted(dates) and len(set(dates)) == len(dates)
