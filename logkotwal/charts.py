"""Small SVG charts drawn on the server. Every one has a table or text next to it on the page."""

from __future__ import annotations

from datetime import datetime

from markupsafe import Markup, escape

from . import content
from .content import tr
from .world import IST

SLOTS = ("var(--c1)", "var(--c2)", "var(--c3)")
SHOWN = 3  # lines in one chart: the best AI rows and the best rule agents


def picks(rows: list[dict]) -> list[dict]:
    """At most three agents: best AI, best rules, then the next best, always in this order."""
    ai, rl = [r for r in rows if r["kind"] != "rules"], [r for r in rows if r["kind"] == "rules"]
    first = [*rl[:1], *ai[:2], *rl[1:]]
    return first[:SHOWN]


def colour_of(rows: list[dict]) -> dict[str, str]:
    return {r["agent"]: SLOTS[i] for i, r in enumerate(picks(rows))}


def _frame(w, h, left, top, right, bottom, xlabel) -> list[str]:
    y = lambda v: top + (1 - v) * (h - top - bottom)  # noqa: E731
    out = []
    for v in (0, 0.5, 1):
        out.append(f'<line x1="{left}" x2="{w - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="cgrid"/><text x="{left - 6}" y="{y(v) + 4:.1f}" text-anchor="end" class="ctext">{100 * v:.0f}%</text>')
    out.append(f'<text x="{(left + w - right) / 2}" y="{h - 4}" text-anchor="middle" class="ctext">{escape(xlabel)}</text>')
    return out


def _svg(w, h, body, label) -> Markup:
    return Markup(f'<svg class="lkchart" dir="ltr" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">{"".join(body)}</svg>')


DIAL = {"stealth": ("Attacker is quieter", "हमलावर ज़्यादा छिपा", "حملہ آور زیادہ چھپا"), "noise": ("More innocent look-alikes", "ज़्यादा मासूम हमशक्ल", "زیادہ معصوم ہم شکل"), "volume": ("More ordinary traffic", "ज़्यादा आम ट्रैफ़िक", "زیادہ عام ٹریفک")}


def sweep(rows: list[dict], dial: str, lang: str) -> Markup:
    w, h, left, top, right, bottom = 360, 230, 44, 14, 16, 42
    x = lambda v: left + v * (w - left - right)  # noqa: E731
    y = lambda v: top + (1 - v) * (h - top - bottom)  # noqa: E731
    out, words = _frame(w, h, left, top, right, bottom, tr(DIAL[dial], lang) + " →"), []
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<text x="{x(v):.1f}" y="{h - 22}" text-anchor="middle" class="ctext">{v:g}</text>')
    for r in picks(rows):
        pts = (r.get("sweeps") or {}).get(dial)
        if not pts:
            continue
        c = colour_of(rows)[r["agent"]]
        line = " ".join(f"{x(p['at']):.1f},{y(p['solved']):.1f}" for p in pts)
        out.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" points="{line}"/>')
        for p in pts:
            tip = f"{r['agent']}, {p['at']:g}: {100 * p['solved']:.0f}% ({100 * p['range'][0]:.0f}-{100 * p['range'][1]:.0f}%), n={p['n']}"
            at = f'cx="{x(p["at"]):.1f}" cy="{y(p["solved"]):.1f}"'
            out.append(f'<circle {at} r="4.5" fill="{c}" stroke="var(--card)" stroke-width="2"/><circle {at} r="13" fill="transparent"><title>{escape(tip)}</title></circle>')
        words.append(f"{r['agent']}: " + ", ".join(f"{100 * p['solved']:.0f}%" for p in pts))
    return _svg(w, h, out, f"{dial}. " + "; ".join(words))


def calibration(rows: list[dict], lang: str) -> Markup:
    w, h, left, top, right, bottom = 420, 300, 48, 14, 18, 44
    x = lambda v: left + v * (w - left - right)  # noqa: E731
    y = lambda v: top + (1 - v) * (h - top - bottom)  # noqa: E731
    out = _frame(w, h, left, top, right, bottom, tr(("How sure it said it was →", "उसने कितना भरोसा बताया →", "اس نے کتنا بھروسا بتایا →"), lang))
    for v in (0, 0.5, 1):
        out.append(f'<text x="{x(v):.1f}" y="{h - 24}" text-anchor="middle" class="ctext">{100 * v:.0f}%</text>')
    out.append(f'<line x1="{x(0)}" y1="{y(0)}" x2="{x(1)}" y2="{y(1)}" class="cideal"/><text x="{x(0.70):.0f}" y="{y(0.80):.0f}" text-anchor="end" class="ctext">{escape(tr(("perfectly honest", "पूरी तरह ईमानदार", "پوری طرح ایماندار"), lang))}</text>')
    words = []
    for r in picks(rows):
        c = colour_of(rows)[r["agent"]]
        for b in r["summary"]["calibration"]:
            tip = f"{r['agent']}: said {100 * b['said']:.0f}%, right {100 * b['right']:.0f}%, n={b['n']}"
            words.append(tip)
            out.append(f'<circle cx="{x(b["said"]):.1f}" cy="{y(b["right"]):.1f}" r="{min(13, 4.5 + b["n"] ** 0.5 / 2):.1f}" fill="{c}" stroke="var(--card)" stroke-width="2"><title>{escape(tip)}</title></circle>')
    return _svg(w, h, out, "; ".join(words))


def trend(rows: list[dict], lang: str) -> Markup | str:
    rows = rows[-30:]
    if len(rows) < 3:
        return ""
    w, h, left, top, right, bottom = 720, 210, 46, 14, 46, 30
    x = lambda i: left + i * (w - left - right) / (len(rows) - 1)  # noqa: E731
    y = lambda v: top + (1 - v) * (h - top - bottom)  # noqa: E731
    out = _frame(w, h, left, top, right, bottom, tr(("Your last cases, oldest to newest", "आपके पिछले केस, पुराने से नए", "آپ کے پچھلے کیس، پرانے سے نئے"), lang))
    line = " ".join(f"{x(i):.1f},{y(r['score']):.1f}" for i, r in enumerate(rows))
    out.append(f'<polyline fill="none" stroke="var(--c1)" stroke-width="2" points="{line}"/>')
    for i, r in enumerate(rows):
        tip = f"{r['at'][:10]} · {r['level']} · {100 * r['score']:.0f}"
        out.append(f'<circle cx="{x(i):.1f}" cy="{y(r["score"]):.1f}" r="4.5" fill="var(--c1)" stroke="var(--card)" stroke-width="2"><title>{escape(tip)}</title></circle>')
    out.append(f'<text x="{x(len(rows) - 1) + 9:.1f}" y="{y(rows[-1]["score"]) + 4:.1f}" class="cvalue">{100 * rows[-1]["score"]:.0f}</text>')
    return _svg(w, h, out, ", ".join(f"{100 * r['score']:.0f}" for r in rows))


def timeline(case, answer: dict, lang: str) -> Markup:
    """Who did what when: the attacker first, then the innocent look-alikes, then everyone else as a faint row."""
    people = answer["people"][:8]
    names = {p["name"] for p in people}
    rows = [(p["name"], tr(("Attacker", "हमलावर", "حملہ آور"), lang) if p["guilty"] else tr(content.LOOKALIKES.get(p["kind"], content.LOOKALIKES["normal"]), lang), p["guilty"]) for p in people] + [("", tr(("Everyone else", "बाक़ी सब", "باقی سب"), lang), None)]
    w, left, step, top = 760, 210, 26, 10
    h = top + step * len(rows) + 28
    end = max(case.world.end, max((ln.ts for ln in case.lines), default=0))
    x = lambda t: left + (t - case.world.start) / (end - case.world.start) * (w - left - 14)  # noqa: E731
    out = []
    for i, (name, label, guilty) in enumerate(rows):
        cy = top + step * i + step / 2
        out.append(f'<text x="{left - 12}" y="{cy + 4:.0f}" text-anchor="end" class="ctext{" cstrong" if guilty else ""}">{escape(label[:34])}</text><line x1="{left}" x2="{w - 14}" y1="{cy}" y2="{cy}" class="cgrid"/>')
        cls = "tbad" if guilty else "tother" if guilty is None else "tlook"
        for ln in case.lines:
            if (ln.actor == name) if name else (ln.actor not in names):
                out.append(f'<rect x="{x(ln.ts):.1f}" y="{cy - 7}" width="2" height="14" class="{cls}"/>')
    for k in range(5):
        t = case.world.start + (end - case.world.start) * k / 4
        out.append(f'<text x="{x(t):.0f}" y="{h - 8}" text-anchor="{"start" if k == 0 else "end" if k == 4 else "middle"}" class="ctext">{datetime.fromtimestamp(t, IST):%H:%M}</text>')
    return _svg(w, h, out, "; ".join(f"{label}: {sum(ln.actor == n for ln in case.lines) if n else ''} lines" for n, label, _ in rows))
