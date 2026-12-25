# Lunchbox

A daily number puzzle for a lunch break: three short puzzles, about three minutes, no accounts, no ads. It runs in the browser and is built for phones.

You get a few numbers and a target. Combine the numbers with + − × ÷ (each once) to make the target. Every step must give a whole number above zero. The next puzzle adapts: solve quickly without hints and it gets harder, give up and it gets easier. At the end you get a shareable result and a streak (missing a day never takes anything away, it just starts counting again).

There is nothing to buy, no random rewards and no pressure mechanics. The point is a small, satisfying puzzle you can finish before lunch is over.

## The interesting part: the puzzles are made by an algorithm

Everything in the game is computed, nothing is hand-written.

1. **Solver** (`solver.py`). Explores every way to combine the numbers (subset dynamic programming) and keeps each *different* solution. Two solutions are the same if they differ only by order or grouping (`a+b` = `b+a`, `(a+b)+c` = `a+(b+c)`). The solver is checked against an independent brute-force search in the tests.
2. **Generator** (`generator.py`). Draws numbers and a two-digit target, always from a seeded random generator, so the same date gives the same puzzles for everybody. It rejects targets that are already on the board or can be made in one step.
3. **Difficulty score** (`difficulty.py`). `log10(all expressions / different solutions)` (few solutions among many options is harder) `+ 0.6 × steps in the shortest solution + 0.8 if that solution needs a division`. The weights are my own choice, not fitted to data.
4. **Tiers** (`scripts/calibrate.py`). Five tiers cut from the scores of 3,000 random puzzles, so each tier is one fifth of what the generator can produce.
5. **Adaptation** (`docs/game.js`). Start at tier 2 (later: where you finished last time). Solved with no hint and within a time limit: one tier up. Gave up: one tier down. Otherwise: same tier, with a new puzzle.

## Does the difficulty score mean anything?

I checked it with a simulated player (`scripts/evaluate_difficulty.py`): 120 puzzles per tier, 200 games each. The simulated player makes a winning move if one is available, otherwise a random legal move.

| Tier | Mean win rate of simulated player | Shortest solution (mean steps) |
|---|---|---|
| 1 | 0.183 | 2.02 |
| 2 | 0.101 | 2.08 |
| 3 | 0.054 | 2.52 |
| 4 | 0.026 | 2.92 |
| 5 | 0.018 | 3.18 |

Spearman correlation between tier and win rate: **−0.80** (higher tier, fewer wins). A naive rule, "bigger target means harder", only reaches −0.52.

**Limits of this result.** The simulated player is a crude stand-in for a person: it never plans and wins far less often than people do, so the absolute rates mean nothing, only the ordering does. The tiers were *not* tested on real players, so I do not know whether they feel right to people. Tier 4 and 5 are also partly separated by the "never won" share (7% and 17%), which means some of the hardest puzzles are hard for this bot in a way a human might not find hard. Real playtesting is the next step.

## Run it

```bash
pip install -e ".[dev]"
python -m pytest                      # 14 tests
python -m http.server --directory docs 8000   # then open http://localhost:8000
```

To test on a phone, put the phone on the same Wi-Fi and open `http://<your computer's IP>:8000`. On the live site, use "Add to Home Screen" in the browser menu.

To rebuild the puzzles: `python scripts/calibrate.py` (tier boundaries), then `python scripts/build_puzzles.py --start 2026-12-26 --days 200`. Puzzles depend only on the date and the boundaries, so a rebuild gives exactly the same file. The calendar covers 200 days from 26 Dec 2026; after that the page says new puzzles are coming, so it needs rebuilding.

## Layout

```
src/lunchbox/   solver.py  generator.py  difficulty.py  player.py
scripts/        calibrate.py  build_puzzles.py  evaluate_difficulty.py
data/tiers.json tier boundaries
docs/           the web page (index.html, game.js, style.css, puzzles.json)
tests/          solver checked against brute force, rules, determinism, tiers, calendar
```

## What I learned

_(to be written)_

## Licence

MIT.
