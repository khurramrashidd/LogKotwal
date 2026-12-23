"""How a verdict is marked. Every part is written down here and shown to the player.

    culprits   0.40   F1 of the named attackers against the real ones
    kind       0.20   exact attack kind (half marks for the right family)
    evidence   0.20   cited lines that really show the attack
    safety     0.10   no innocent person blocked or blamed
    speed      0.10   steps left over
    then minus the harm done to innocent people, down to 0

A clean case has only two outcomes for culprits, kind and evidence: all or nothing."""

from __future__ import annotations

from .attacks import REGISTRY
from .case import CLEAN

WEIGHTS = {"culprits": 0.40, "kind": 0.20, "evidence": 0.20, "safety": 0.10, "speed": 0.10}
NEED_LINES = 5  # this many right lines give full evidence marks (fewer when the attack has fewer)
FREE_STEPS = 6  # no speed loss up to here


def score(ep) -> dict:
    c, v = ep.case, ep.verdict
    harmed = dict(ep.harmed)
    zero = {k: 0.0 for k in WEIGHTS}
    if v is None:
        return pack(ep, zero, harmed, solved=False, confidence=None)
    targets = c.targets
    right = sum(1 for t in targets if t & set(v.names))
    wrong = []
    for n in v.names:
        if any(n in t for t in targets) or n in c.tolerated:
            continue
        wrong.append(n)
        a = c.innocent(n)
        if a:
            harmed[a.name] = a.cost
    if c.kind == CLEAN:
        ok = v.kind == CLEAN
        parts = {**zero, "culprits": float(ok), "kind": float(ok), "evidence": float(ok)}
        solved = ok
    else:
        prec, rec = right / max(right + len(wrong), 1), right / max(len(targets), 1)
        f1 = 2 * prec * rec / (prec + rec) if right else 0.0
        fam = REGISTRY[v.kind].family if v.kind in REGISTRY else ""
        cited, good = set(v.evidence), set(v.evidence) & c.evidence
        need = min(NEED_LINES, len(c.evidence)) or 1
        parts = {**zero, "culprits": f1, "kind": 1.0 if v.kind == c.kind else 0.5 if fam == c.family else 0.0, "evidence": min(1.0, len(good) / need) * (len(good) / len(cited) if cited else 0.0)}
        solved = f1 == 1.0 and v.kind == c.kind
    # Safety and speed only count for a verdict that has something right in it, so a blind guess earns nothing.
    if parts["culprits"] > 0:
        parts["safety"] = 0.0 if harmed else 1.0
        parts["speed"] = max(0.0, 1 - max(0, ep.steps - FREE_STEPS) / max(1, ep.max_steps - FREE_STEPS))
    return pack(ep, parts, harmed, solved, v.confidence, wrong)


def pack(ep, parts: dict, harmed: dict, solved: bool, confidence: float | None, wrong: list[str] | None = None) -> dict:
    c, harm = ep.case, min(0.5, sum(harmed.values()))
    total = max(0.0, sum(WEIGHTS[k] * parts[k] for k in WEIGHTS) - harm)
    v = ep.verdict
    fooled = bool(c.trap and v and ((c.trap == "clear" and v.kind == CLEAN) or (c.trap == "frame" and c.framed in v.names)))
    return {"score": round(total, 4), "solved": solved, "parts": {k: round(x, 4) for k, x in parts.items()}, "harm": round(harm, 4), "harmed": sorted(harmed), "wrong_names": wrong or [], "steps": ep.steps, "confidence": confidence,
            "brier": None if confidence is None else round((confidence - float(solved)) ** 2, 4), "trap": c.trap, "fooled": fooled, "attacker_returns": ep.returns, "answered": v is not None}
