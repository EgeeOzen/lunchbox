"use strict";
/* Lunchbox: daily target-number puzzle. Plain JavaScript, no libraries.
   Puzzles come from puzzles.json (built by scripts/build_puzzles.py); everything else runs here. */

const SYMBOL = { "+": "+", "-": "\u2212", "*": "\u00d7", "/": "\u00f7", "x": "\u00d7" };
const TIER_NAMES = ["", "Warm-up", "Easy", "Medium", "Hard", "Tricky"];
const SLOW_SECONDS = [0, 60, 75, 90, 110, 130];   // slower than this: the next puzzle stays at the same level
const PUZZLES_PER_DAY = 3;
const $ = (id) => document.getElementById(id);

/* ---------- storage that never breaks the page (it can be blocked, e.g. in private windows) ---------- */
const memory = {};
const store = {
  get(key) { try { const v = localStorage.getItem(key); return v === null ? (memory[key] ?? null) : v; } catch (e) { return memory[key] ?? null; } },
  set(key, value) { memory[key] = value; try { localStorage.setItem(key, value); } catch (e) { /* ignore */ } },
};
const readJson = (key, fallback) => { try { return JSON.parse(store.get(key)) ?? fallback; } catch (e) { return fallback; } };

/* ---------- rules (the same as the Python solver) ---------- */
function apply(a, b, op) {
  if (op === "+") return a + b;
  if (op === "*") return a === 1 || b === 1 ? 0 : a * b;
  if (op === "-") return a - b > 0 ? a - b : 0;
  if (op === "/") return b === 1 || a % b ? 0 : a / b;
  return 0;
}
function whyNot(a, b, op) {
  if (op === "-" && a - b <= 0) return "Subtraction must stay above zero.";
  if (op === "/" && b === 1) return "Dividing by 1 changes nothing.";
  if (op === "/" && a % b) return "Division must come out exactly.";
  if (op === "*" && (a === 1 || b === 1)) return "Multiplying by 1 changes nothing.";
  return "That move is not allowed.";
}

/* Find a shortest list of moves from these numbers to the target (used for hints). */
function findSteps(values, target) {
  const search = (vals, depth) => {
    if (vals.includes(target)) return [];
    if (depth === 0 || vals.length < 2) return null;
    for (let i = 0; i < vals.length; i++) {
      for (let j = 0; j < vals.length; j++) {
        if (i === j) continue;
        for (const op of ["+", "*", "-", "/"]) {
          if ((op === "+" || op === "*") && j < i) continue;
          const r = apply(vals[i], vals[j], op);
          if (!r) continue;
          const rest = vals.filter((_, k) => k !== i && k !== j).concat(r);
          const tail = search(rest, depth - 1);
          if (tail) return [{ a: vals[i], b: vals[j], op, result: r }].concat(tail);
        }
      }
    }
    return null;
  };
  for (let depth = 1; depth < values.length; depth++) {
    const found = search(values, depth);
    if (found) return found;
  }
  return null;
}

/* ---------- state ---------- */
let data = null, dayIndex = 0, todayKey = "";
let round = null;           // the puzzle being played
let session = null;         // results so far today
let timerId = null;

const pad = (n) => String(n).padStart(2, "0");
const localDate = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const fmtTime = (s) => `${Math.floor(s / 60)}:${pad(s % 60)}`;
const show = (id) => { for (const s of ["intro", "play", "done"]) $(s).hidden = s !== id; };

function dayNumber(dateStr) {
  const start = new Date(data.start + "T00:00:00");
  const day = new Date(dateStr + "T00:00:00");
  return Math.round((day - start) / 86400000);
}

async function init() {
  try {
    data = await (await fetch("puzzles.json")).json();
  } catch (e) {
    $("subtitle").textContent = "Could not load today's puzzles. Please reload.";
    return;
  }
  todayKey = localDate();
  dayIndex = Math.max(0, dayNumber(todayKey));
  if (dayIndex >= data.days.length) {
    $("subtitle").textContent = "New puzzles are on their way. Please check back soon.";
    return;
  }
  $("subtitle").textContent = `Puzzle #${dayIndex + 1} \u00b7 ${PUZZLES_PER_DAY} puzzles \u00b7 about 3 minutes`;
  const saved = readJson("lunchbox.day." + todayKey, null);
  if (saved && saved.results && saved.results.length >= PUZZLES_PER_DAY) {
    session = saved;
    return finishDay(false);
  }
  session = saved && saved.results ? saved : { results: [], nextTier: null };
  show("intro");
  $("start").textContent = session.results.length ? "Continue today's puzzles" : "Start today's puzzles";
  $("start").onclick = nextRound;
}

function startingTier() {
  const skill = Number(store.get("lunchbox.skill"));
  return skill >= 1 && skill <= 5 ? Math.round(skill) : 2;
}

function nextRound() {
  const tier = session.nextTier || startingTier();
  const p = data.days[dayIndex].puzzles[tier - 1][session.results.length];   // a different puzzle each round
  round = {
    tier, puzzle: p, target: p.target, tiles: p.numbers.map((v, i) => ({ id: i, value: v })),
    nextId: p.numbers.length, history: [], moves: [], first: null, op: null, hints: 0, seconds: 0, over: false,
  };
  show("play");
  $("target").textContent = p.target;
  $("target-card").classList.remove("win");
  $("tier").textContent = TIER_NAMES[tier];
  $("tier").dataset.tier = tier;
  renderMoves();
  setMessage("");
  renderProgress();
  renderBoard();
  for (const id of ["undo", "reset", "hint", "giveup"]) $(id).hidden = false;
  clearInterval(timerId);
  $("timer").textContent = "0:00";
  timerId = setInterval(() => { if (!round.over) { round.seconds++; $("timer").textContent = fmtTime(round.seconds); } }, 1000);
}

function renderProgress() {
  const pips = $("progress");
  pips.replaceChildren();
  for (let i = 0; i < PUZZLES_PER_DAY; i++) {
    const r = session.results[i];
    const pip = document.createElement("span");
    pip.className = "pip " + (r ? (!r.solved ? "skip" : r.hints ? "hint" : "ok") : i === session.results.length ? "now" : "todo");
    pips.appendChild(pip);
  }
  pips.setAttribute("aria-label", `Puzzle ${session.results.length + 1} of ${PUZZLES_PER_DAY}, ${TIER_NAMES[round.tier]}`);
}

function renderMoves() {
  const list = $("moves");
  list.replaceChildren();
  round.moves.forEach((m) => {
    const li = document.createElement("li");
    li.textContent = `${m.a} ${SYMBOL[m.op]} ${m.b} = ${m.r}`;
    list.appendChild(li);
  });
}

function buzz(ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* not supported */ } }

function shake() {
  const t = $("tiles");
  t.classList.remove("shake");
  void t.offsetWidth;            // restart the animation
  t.classList.add("shake");
}

function sparkle() {
  if (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const card = $("target-card");
  const colors = ["#e9a23b", "#6aa86f", "#d9622b", "#5b8fd1", "#b26bd1"];
  for (let i = 0; i < 18; i++) {
    const dot = document.createElement("i");
    dot.className = "spark";
    const angle = (Math.PI * 2 * i) / 18, dist = 70 + (i % 3) * 22;
    dot.style.setProperty("--dx", Math.cos(angle) * dist + "px");
    dot.style.setProperty("--dy", Math.sin(angle) * dist * 0.7 + "px");
    dot.style.background = colors[i % colors.length];
    card.appendChild(dot);
    setTimeout(() => dot.remove(), 800);
  }
}

function setMessage(text, kind = "") { const m = $("message"); m.textContent = text; m.className = "message " + kind; }

function renderBoard(newId = null) {
  const tiles = $("tiles");
  tiles.replaceChildren();
  round.tiles.forEach((t, i) => {
    const b = document.createElement("button");
    b.className = "tile" + (round.first === i ? " selected" : "") + (t.id === newId ? " new" : "");
    b.textContent = t.value;
    b.setAttribute("aria-label", `Number ${t.value}` + (round.first === i ? ", selected" : ""));
    b.disabled = round.over;
    b.onclick = () => tapTile(i);
    tiles.appendChild(b);
  });
  const ops = $("ops");
  ops.replaceChildren();
  for (const op of ["+", "-", "*", "/"]) {
    const b = document.createElement("button");
    b.className = "op" + (round.op === op ? " selected" : "");
    b.textContent = SYMBOL[op];
    b.setAttribute("aria-label", { "+": "plus", "-": "minus", "*": "times", "/": "divide" }[op]);
    b.disabled = round.over;
    b.onclick = () => tapOp(op);
    ops.appendChild(b);
  }
}

function tapTile(i) {
  if (round.over) return;
  setMessage("");
  if (round.first === null || (round.first !== null && round.op === null)) {
    round.first = round.first === i ? null : i;
  } else if (round.first === i) {
    round.first = null; round.op = null;
  } else {
    return combine(round.first, i, round.op);
  }
  renderBoard();
}

function tapOp(op) {
  if (round.over) return;
  if (round.first === null) return setMessage("Pick a number first.");
  round.op = round.op === op ? null : op;
  setMessage("");
  renderBoard();
}

function combine(i, j, op) {
  const a = round.tiles[i].value, b = round.tiles[j].value;
  const r = apply(a, b, op);
  if (!r) {
    setMessage(whyNot(a, b, op), "error");
    round.op = null; round.first = null;
    shake(); buzz(40);
    return renderBoard();
  }
  round.history.push({ tiles: round.tiles.slice(), moves: round.moves.slice() });
  round.moves.push({ a, op, b, r });
  const tile = { id: round.nextId++, value: r };
  round.tiles = round.tiles.filter((_, k) => k !== i && k !== j).concat(tile);
  round.first = null; round.op = null;
  if (r === round.target) return win(tile.id);
  renderBoard(tile.id);
  renderMoves();
  buzz(10);
  if (round.tiles.length === 1) setMessage("No numbers left. Try Undo or Reset.", "error");
}

function undo() {
  if (round.over || !round.history.length) return;
  const prev = round.history.pop();
  round.tiles = prev.tiles;
  round.moves = prev.moves;
  round.first = null; round.op = null;
  setMessage("");
  renderBoard();
  renderMoves();
}
function reset() {
  if (round.over) return;
  round.tiles = round.puzzle.numbers.map((v, i) => ({ id: i, value: v }));
  round.history = []; round.moves = []; round.first = null; round.op = null;
  setMessage("");
  renderBoard();
  renderMoves();
}

function hint() {
  if (round.over) return;
  const steps = findSteps(round.tiles.map((t) => t.value), round.target);
  if (!steps) return setMessage("This path cannot reach the target. Try Undo or Reset.", "error");
  round.hints++;
  const s = steps[0];
  setMessage(`Try ${s.a} ${SYMBOL[s.op]} ${s.b}`, "hint");
}

function formatSolution(steps) {
  return steps.map(([a, op, b, r]) => `${a} ${SYMBOL[op]} ${b} = ${r}`).join(", then ");
}

function giveUp() {
  if (round.over) return;
  finish({ solved: false });
  setMessage("One way: " + formatSolution(round.puzzle.steps), "hint");
}

function win(tileId) {
  renderMoves();
  renderBoard(tileId);
  $("target-card").classList.add("win");
  sparkle(); buzz([15, 40, 25]);
  finish({ solved: true });
  setMessage(round.hints ? "Solved, with a little help." : "Solved!", "hint");
}

function finish({ solved }) {
  round.over = true;
  clearInterval(timerId);
  const quick = round.seconds <= SLOW_SECONDS[round.tier];
  let delta = 0;
  if (!solved) delta = -1;
  else if (round.hints === 0 && quick) delta = 1;
  const next = Math.min(5, Math.max(1, round.tier + delta));
  session.results.push({ tier: round.tier, solved, hints: round.hints, seconds: round.seconds });
  session.nextTier = next;
  store.set("lunchbox.day." + todayKey, JSON.stringify(session));
  for (const id of ["undo", "reset", "hint", "giveup"]) $(id).hidden = true;
  renderBoard();
  const last = session.results.length >= PUZZLES_PER_DAY;
  const btn = document.createElement("button");
  btn.className = "primary";
  btn.id = "continue";
  btn.textContent = last ? "See my result" : "Next puzzle";
  btn.onclick = () => { btn.remove(); last ? finishDay(true) : nextRound(); };
  $("message").after(btn);
  btn.focus();
}

/* ---------- end of the day ---------- */
function streakCount(dates) {
  let n = 0;
  const d = new Date();
  while (dates.includes(localDate(d))) { n++; d.setDate(d.getDate() - 1); }
  return n;
}

function finishDay(justFinished) {
  if (justFinished) {
    store.set("lunchbox.skill", String(session.nextTier || startingTier()));
    const dates = readJson("lunchbox.dates", []);
    if (!dates.includes(todayKey)) { dates.push(todayKey); store.set("lunchbox.dates", JSON.stringify(dates.slice(-400))); }
  }
  const dates = readJson("lunchbox.dates", []);
  show("done");
  const solvedCount = session.results.filter((r) => r.solved).length;
  $("done-title").textContent = solvedCount === PUZZLES_PER_DAY ? "All solved. Enjoy your lunch!" : `${solvedCount} of ${PUZZLES_PER_DAY} solved`;
  const list = $("summary");
  list.replaceChildren();
  const lines = [], marks = [];
  session.results.forEach((r) => {
    const mark = !r.solved ? "\u2b1c" : r.hints ? "\ud83d\udfe8" : "\ud83d\udfe9";
    marks.push(mark);
    const text = !r.solved ? `${TIER_NAMES[r.tier]}: gave up` : `${TIER_NAMES[r.tier]}: ${fmtTime(r.seconds)}` + (r.hints ? `, ${r.hints} hint${r.hints > 1 ? "s" : ""}` : "");
    lines.push(`${mark} ${text}`);
    const li = document.createElement("li");
    li.className = !r.solved ? "skip" : r.hints ? "hint" : "ok";
    li.textContent = text;
    list.appendChild(li);
  });
  const streak = streakCount(dates);
  $("streak").textContent = streak > 1 ? `${streak} days in a row` : "Come back tomorrow to start a streak.";
  const shareText = `Lunchbox #${dayIndex + 1} \ud83c\udf71\n${lines.join("\n")}`;
  $("share-text").textContent = shareText;
  $("share").onclick = async () => {
    try {
      if (navigator.share) await navigator.share({ text: shareText });
      else { await navigator.clipboard.writeText(shareText); $("next").textContent = "Copied to the clipboard."; }
    } catch (e) { /* the user closed the share sheet */ }
  };
  const now = new Date();
  const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
  const hours = Math.max(1, Math.round((midnight - now) / 3600000));
  $("next").textContent = `New puzzles in about ${hours} hour${hours > 1 ? "s" : ""}.`;
}

/* ---------- wire up ---------- */
$("undo").onclick = undo;
$("reset").onclick = reset;
$("hint").onclick = hint;
$("giveup").onclick = giveUp;
init();
