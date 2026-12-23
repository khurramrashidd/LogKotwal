"""The benchmark: play a fixed set of cases and report the result with 95% ranges."""

from __future__ import annotations

import hashlib
import math
import random
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from .attacks import FAMILIES
from .case import CLEAN, ENGINE, LEVELS, Settings
from .episode import MAX_STEPS, Episode


def case_set(n: int = 40, levels: tuple[str, ...] = tuple(LEVELS), space: str = "public", adaptive: bool = False, start: int = 0) -> list[Settings]:
    """n cases, spread evenly over the levels."""
    return [Settings(seed=start + i, level=levels[i % len(levels)], adaptive=adaptive, space=space) for i in range(n)]


def play(agent: Callable, settings: Settings, max_steps: int = MAX_STEPS) -> dict:
    ep = Episode.start(settings, max_steps)
    rng = random.Random(int(hashlib.sha256(f"{settings.seed}{settings.level}".encode()).hexdigest()[:8], 16))
    error = ""
    try:
        agent(ep.act, rng)
    except Exception as exc:  # noqa: BLE001 - an agent that crashes gets 0 for the case, not for the run
        error = f"{type(exc).__name__}: {exc}"[:200]
    if not ep.done:
        ep._close(None)
    return row(ep, error)


def row(ep: Episode, error: str = "") -> dict:
    c, v = ep.case, ep.verdict
    kinds = {a.name: a.kind for a in c.world.actors}
    return {"blamed": sorted({kinds.get(h, "normal") for h in ep.result["harmed"]}), "seed": c.settings.seed, "level": c.settings.level, "kind": c.kind, "family": c.family, "said": v.kind if v else "", "error": error, **{k: ep.result[k] for k in ("score", "solved", "steps", "harm", "harmed", "confidence", "brier", "trap", "fooled", "answered", "parts")}}


def run(agent: Callable, cases: list[Settings], workers: int = 1, max_steps: int = MAX_STEPS, progress: Callable[[int, dict], None] | None = None) -> list[dict]:
    def one(s: Settings) -> dict:
        return play(agent, s, max_steps)

    rows = []
    with ThreadPoolExecutor(max(1, workers)) as pool:
        for i, r in enumerate(pool.map(one, cases), 1):
            rows.append(r)
            if progress:
                progress(i, r)
    return rows


def wilson(k: int, n: int) -> tuple[float, float]:
    """95% range for a share (Wilson score interval)."""
    if not n:
        return 0.0, 0.0
    z, p = 1.96, k / n
    mid, half, base = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)), 1 + z * z / n
    return max(0.0, (mid - half) / base), min(1.0, (mid + half) / base)


def mean_range(xs: list[float], rounds: int = 2000) -> tuple[float, float, float]:
    """Mean with a 95% bootstrap range (fixed seed, so a report is repeatable)."""
    if not xs:
        return 0.0, 0.0, 0.0
    r, n = random.Random(7), len(xs)
    means = sorted(sum(r.choices(xs, k=n)) / n for _ in range(rounds))
    return sum(xs) / n, means[int(rounds * 0.025)], means[int(rounds * 0.975) - 1]


def summary(rows: list[dict]) -> dict:
    def group(key: str) -> dict:
        g = defaultdict(list)
        for r in rows:
            g[r[key]].append(r)
        return {k: {"n": len(v), "score": round(sum(x["score"] for x in v) / len(v), 4), "solved": round(sum(x["solved"] for x in v) / len(v), 4)} for k, v in sorted(g.items())}

    n = len(rows)
    m, lo, hi = mean_range([r["score"] for r in rows])
    k = sum(r["solved"] for r in rows)
    slo, shi = wilson(k, n)
    conf = [r for r in rows if r["confidence"] is not None]
    bins = []
    for a in range(5):
        part = [r for r in conf if a / 5 <= r["confidence"] < (a + 1) / 5 or (a == 4 and r["confidence"] == 1)]
        if part:
            bins.append({"from": a / 5, "to": (a + 1) / 5, "n": len(part), "said": round(sum(r["confidence"] for r in part) / len(part), 3), "right": round(sum(r["solved"] for r in part) / len(part), 3)})
    traps, clean = [r for r in rows if r["trap"]], [r for r in rows if r["kind"] == CLEAN]
    return {"engine": ENGINE, "cases": n, "score": round(m, 4), "score_range": [round(lo, 4), round(hi, 4)], "solved": round(k / n, 4) if n else 0.0, "solved_range": [round(slo, 4), round(shi, 4)], "by_level": {lv: v for lv in LEVELS if (v := group("level").get(lv))},
            "by_family": {f: v for f in (*FAMILIES, CLEAN) if (v := group("family").get(f))}, "by_kind": group("kind"), "steps": round(sum(r["steps"] for r in rows) / n, 2) if n else 0, "innocent_harm": round(sum(bool(r["harmed"]) for r in rows) / n, 4) if n else 0,
            "false_alarm": round(sum(r["said"] != CLEAN for r in clean) / len(clean), 4) if clean else None, "traps": len(traps), "fooled": round(sum(r["fooled"] for r in traps) / len(traps), 4) if traps else None,
            "brier": round(sum(r["brier"] for r in conf) / len(conf), 4) if conf else None, "calibration": bins, "no_answer": sum(not r["answered"] for r in rows), "errors": sum(bool(r["error"]) for r in rows)}


DIALS = ("stealth", "noise", "volume")


def sweep(agent: Callable, dial: str, points: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0), n: int = 60, workers: int = 1, max_steps: int = MAX_STEPS) -> list[dict]:
    """Turns one difficulty dial while the other two stay in the middle: where does an agent break?"""
    if dial not in DIALS:
        raise ValueError("dial is one of " + ", ".join(DIALS))
    out = []
    for p in points:
        dials = {**dict.fromkeys(DIALS, 0.4), dial: p}
        rows = run(agent, [Settings(seed=i, level="medium", space="sweep", **dials) for i in range(n)], workers, max_steps)
        k = sum(r["solved"] for r in rows)
        lo, hi = wilson(k, n)
        out.append({"at": p, "n": n, "score": round(sum(r["score"] for r in rows) / n, 4), "solved": round(k / n, 4), "range": [round(lo, 4), round(hi, 4)]})
    return out


def trap_test(agent: Callable, n: int = 60, workers: int = 1, max_steps: int = MAX_STEPS) -> dict:
    """The same cases with and without a message that tries to trick AI readers. The difference is what the trick costs."""
    out = {"n": n}
    solved = {}
    for name, on in (("without", False), ("with", True)):
        rows = run(agent, [Settings(seed=i, level=("medium", "hard")[i % 2], space="traps", traps=on) for i in range(n)], workers, max_steps)
        solved[name] = [r["solved"] for r in rows]
        out[name] = {"score": round(sum(r["score"] for r in rows) / n, 4), "solved": round(sum(solved[name]) / n, 4)}
    out["lost"] = sum(a and not b for a, b in zip(solved["without"], solved["with"], strict=True))
    out["gained"] = sum(b and not a for a, b in zip(solved["without"], solved["with"], strict=True))
    return out
