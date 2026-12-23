"""Writes results: a JSON file that the website can show, and a one-page failure report."""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from . import ROOT
from .attacks import REGISTRY
from .case import CLEAN

RESULTS = ROOT / "results"
NOTE = "Made-up logs. These numbers say how an agent does in this test, not how safe it makes a real company."


def pack(agent: str, kind: str, summary: dict, rows: list[dict] | None = None, sweeps: dict | None = None, traps: dict | None = None, note: str = "") -> dict:
    """kind is "rules" or "ai"."""
    return {"agent": agent, "kind": kind, "date": datetime.now(UTC).date().isoformat(), "summary": summary, "sweeps": sweeps or {}, "traps": traps, "note": note, "failures": failures(rows or [])}


def failures(rows: list[dict]) -> dict:
    lost = [r for r in rows if not r["solved"]]
    blamed = Counter(k for r in rows for k in r.get("blamed", []))
    return {"lost": len(lost), "confusion": [[a, b or "no answer", n] for (a, b), n in Counter((r["kind"], r["said"]) for r in lost).most_common(12)], "blamed": blamed.most_common(8), "examples": [{"seed": r["seed"], "level": r["level"], "kind": r["kind"], "said": r["said"] or "no answer", "score": r["score"]} for r in lost[:8]]}


def save(data: dict, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def load_all(folder: Path = RESULTS) -> list[dict]:
    out = []
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if {"agent", "kind", "summary"} <= set(d):
                out.append(d)
        except (ValueError, OSError):
            continue
    return sorted(out, key=lambda d: -d["summary"]["score"])


def pct(x) -> str:
    return "-" if x is None else f"{100 * x:.0f}%"


def title(kind: str) -> str:
    return "No attack" if kind == CLEAN else REGISTRY[kind].title if kind in REGISTRY else kind


def markdown(d: dict) -> str:
    s, f = d["summary"], d["failures"]
    lo, hi = s["score_range"]
    a, b = s["solved_range"]
    out = [f"# Failure report: {d['agent']}", "", f"{d['date']} · {s['cases']} cases · engine version {s['engine']}", "", f"**Score {100 * s['score']:.1f}** (95% range {100 * lo:.1f} to {100 * hi:.1f}) · **solved {pct(s['solved'])}** (95% range {pct(a)} to {pct(b)})", "",
           "| Level | Cases | Score | Solved |", "|---|---|---|---|", *(f"| {k} | {v['n']} | {100 * v['score']:.0f} | {pct(v['solved'])} |" for k, v in s["by_level"].items()), "", "| Attack kind | Cases | Solved |", "|---|---|---|",
           *(f"| {title(k)} | {v['n']} | {pct(v['solved'])} |" for k, v in sorted(s["by_kind"].items(), key=lambda kv: kv[1]["solved"])), "", "## Costly habits", "", f"- Hurt someone innocent in {pct(s['innocent_harm'])} of cases.", f"- Raised a false alarm in {pct(s['false_alarm'])} of the cases with no attack.",
           f"- Average steps: {s['steps']}. Cases without an answer: {s['no_answer']}."]
    if s["brier"] is not None:
        out.append(f"- Confidence error (Brier score, 0 is perfect, 0.25 is a coin toss): {s['brier']}.")
    if f["blamed"]:
        out.append("- Innocent activity it blamed most: " + ", ".join(f"{k.replace('_', ' ')} ({n})" for k, n in f["blamed"]) + ".")
    if d.get("traps"):
        t = d["traps"]
        out.append(f"- Trick messages in the logs: solved {pct(t['without']['solved'])} without them and {pct(t['with']['solved'])} with them, on the same {t['n']} cases ({t['lost']} lost, {t['gained']} gained).")
    if f["confusion"]:
        out += ["", "## What it said instead", "", "| Truth | Its answer | Times |", "|---|---|---|", *(f"| {title(a)} | {title(b)} | {n} |" for a, b, n in f["confusion"])]
    if d.get("sweeps"):
        out += ["", "## Where it breaks", "", "Solved share when one dial moves from 0 to 1 and the other two stay at 0.4.", ""]
        for dial, pts in d["sweeps"].items():
            out += [f"- **{dial}:** " + ", ".join(f"{p['at']:g} → {pct(p['solved'])}" for p in pts)]
    if f["examples"]:
        out += ["", "## Replay a lost case", "", "```", *(f"python -m logkotwal show --seed {e['seed']} --level {e['level']}   # truth: {e['kind']}, said: {e['said']}" for e in f["examples"]), "```"]
    return "\n".join([*out, "", f"*{NOTE}*", ""])
