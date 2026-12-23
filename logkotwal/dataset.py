"""A labelled dataset made from its own public seeds (never the hidden test cases)."""

from __future__ import annotations

import csv
import io
import json
import zipfile

from .attacks import REGISTRY
from .case import CLEAN, ENGINE, LEVELS, Settings, generate

SPACE = "dataset"
COLUMNS = ("case", "id", "time", "source", "ip", "user", "method", "path", "status", "bytes", "agent", "note", "label", "actor_kind")

CARD = """# LogKotwal dataset

Made-up server logs with labels, from the LogKotwal case engine (version {engine}).

- **Cases:** {n} (seeds {start} to {end}, four levels in turn). **Lines:** {lines}. **Attack lines:** {bad}.
- **logs.csv:** one row per log line. `label` is 1 for a line that shows the attack. `actor_kind` says who made it
  (`normal`, an innocent look-alike such as `backup`, or the attack kind).
- **cases.jsonl:** one row per case with the attack kind, the culprits, the evidence lines and the calendar.

**Everything is invented.** Addresses come from the ranges reserved for documentation (RFC 5737) and private use. No real
person, company or attack is in here.

**Good for:** teaching, testing log tools, trying ideas for attack detection.
**Not good for:** claiming that a model works on real logs. Real traffic is larger, messier and different everywhere. A model
that learns this generator's habits can score very well here and fail outside.

**Do not train on it and then report a LogKotwal leaderboard score as if the cases were new.** The leaderboard uses secret
seeds, but they come from the same engine, so say what you trained on.

Licence: CC BY 4.0. Credit: Khurram Rashid, Ibtidaa Tech, LogKotwal, {url}
"""


def build(n: int = 200, start: int = 0) -> bytes:
    from . import REPO_URL

    levels = tuple(LEVELS)
    rows, cases, total, bad = io.StringIO(), io.StringIO(), 0, 0
    w = csv.writer(rows)
    w.writerow(COLUMNS)
    for i in range(n):
        c = generate(Settings(seed=start + i, level=levels[i % 4], space=SPACE))
        kinds = {a.name: a.kind for a in c.world.actors}
        for ln in c.lines:
            p = ln.public()
            w.writerow([i, *(safe(p[k]) for k in COLUMNS[1:12]), int(ln.bad), kinds.get(ln.actor, "normal")])
        total += len(c.lines)
        bad += len(c.evidence)
        cases.write(json.dumps({"case": i, "seed": start + i, "level": c.settings.level, "organisation": c.world.org.key, "kind": c.kind, "technique": REGISTRY[c.kind].technique if c.kind != CLEAN else "",
                                "culprits": [sorted(t) for t in c.targets], "evidence": sorted(c.evidence), "calendar": c.world.calendar}, ensure_ascii=False) + "\n")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("logs.csv", rows.getvalue())
        z.writestr("cases.jsonl", cases.getvalue())
        z.writestr("README.md", CARD.format(engine=ENGINE, n=n, start=start, end=start + n - 1, lines=f"{total:,}", bad=f"{bad:,}", url=REPO_URL))
    return out.getvalue()


def safe(v):
    """A leading = + - @ could run as a formula in Excel; a single quote stops that. A lone dash is fine."""
    return "'" + v if isinstance(v, str) and len(v) > 1 and v[0] in "=+-@" else v
