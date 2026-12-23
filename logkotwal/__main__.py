"""Command line:

    python -m logkotwal bench --agent veteran                       test a built-in rule agent
    python -m logkotwal bench --service groq --cases 40             test an AI model with your key
    python -m logkotwal bench --service ollama --model qwen2.5:7b   test a model on your own computer
    python -m logkotwal bench --agent my_agent.py                   test your own agent (a file with play(act, rng))
    python -m logkotwal show --seed 7 --level hard --answer         print one case
    python -m logkotwal dataset --cases 200 --out logkotwal.zip     labelled dataset
    python -m logkotwal plugins                                     check the plugins folder
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

from . import bench, plugins, report
from .agents import RULE_AGENTS, llm_agent
from .attacks import REGISTRY
from .case import LEVELS, Settings, generate
from .chatapi import SERVICES, ChatError, make_chat
from .episode import Episode, replay


def pick_agent(a) -> tuple:
    if a.agent in RULE_AGENTS:
        return RULE_AGENTS[a.agent], a.agent, "rules"
    if a.agent.endswith(".py"):
        spec = importlib.util.spec_from_file_location("my_agent", a.agent)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.play, a.name or Path(a.agent).stem, "ai"
    chat, model = make_chat(a.service, a.model, a.base_url, a.key_env, a.gap)
    return llm_agent(chat), a.name or model, "ai"


def cmd_bench(a) -> None:
    agent, name, kind = pick_agent(a)
    levels = tuple(a.levels.split(",")) if a.levels else tuple(LEVELS)
    if set(levels) - set(LEVELS):
        sys.exit("Levels: " + ", ".join(LEVELS))

    def tell(i: int, r: dict) -> None:
        print(f"{i:4}  {r['level']:7} {r['kind']:20} {'solved' if r['solved'] else 'said ' + (r['said'] or 'nothing'):28} {100 * r['score']:3.0f}  {r['error']}", flush=True)

    rows = bench.run(agent, bench.case_set(a.cases, levels, adaptive=a.adaptive), a.workers, a.steps, None if a.quiet else tell)
    if all(r["error"] for r in rows):
        sys.exit("Every case failed: " + rows[0]["error"])
    sweeps = {d: bench.sweep(agent, d, n=a.sweep, workers=a.workers) for d in bench.DIALS} if a.sweep else {}
    traps = bench.trap_test(agent, a.traps, a.workers) if a.traps else None
    data = report.pack(name, kind, bench.summary(rows), rows, sweeps, traps, "adaptive attacker" if a.adaptive else "")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    path = report.save(data, a.out or report.RESULTS / f"{slug}.json")
    md = path.with_suffix(".md")
    md.write_text(report.markdown(data), encoding="utf-8")
    s = data["summary"]
    print(f"\n{name}: score {100 * s['score']:.1f} (95% range {100 * s['score_range'][0]:.1f} to {100 * s['score_range'][1]:.1f}), solved {100 * s['solved']:.0f}% of {s['cases']}\nSaved {path} and {md}\nCommit the JSON file and the website shows this row.")


def cmd_show(a) -> None:
    c = generate(Settings(seed=a.seed, level=a.level, kind=a.kind))
    for ln in c.lines:
        print(("* " if a.answer and ln.bad else "  ") + ln.text())
    print("\nCalendar:", *(f"\n  {x}" for x in c.world.calendar))
    if a.answer:
        r = replay(Episode(c))
        print(f"\nAnswer: {r['title']} ({r['technique'] or 'no technique'}), culprits {r['culprits']}\nSign: {r['sign']}")


def cmd_dataset(a) -> None:
    from .dataset import build
    Path(a.out).write_bytes(build(a.cases, a.start))
    print("Saved", a.out)


def cmd_plugins(_a) -> None:
    names = plugins.load()
    print("Loaded:", ", ".join(names) or "none")
    for kind, atk in REGISTRY.items():
        for level in LEVELS:
            c = generate(Settings(seed=1, level=level, kind=kind))
            if not c.evidence or not c.targets:
                sys.exit(f"{kind} at level {level} writes no evidence or has no culprit.")
        print(f"  {kind:20} ok   {atk.title}")


def main(argv: list[str] | None = None) -> None:
    plugins.load()
    p = argparse.ArgumentParser(prog="logkotwal", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)
    b = sub.add_parser("bench", help="test an agent")
    b.add_argument("--agent", default="", help=", ".join(RULE_AGENTS) + ", or a .py file")
    b.add_argument("--service", default="", choices=["", *SERVICES])
    for x in ("model", "base-url", "key-env", "name", "out", "levels"):
        b.add_argument(f"--{x}", default="")
    b.add_argument("--cases", type=int, default=40)
    b.add_argument("--steps", type=int, default=30)
    b.add_argument("--workers", type=int, default=1)
    b.add_argument("--gap", type=float, default=0, help="seconds between AI calls, for free plans")
    b.add_argument("--sweep", type=int, default=0, metavar="N", help="also turn each difficulty dial, N cases per point")
    b.add_argument("--traps", type=int, default=0, metavar="N", help="also test trick messages on N cases")
    b.add_argument("--adaptive", action="store_true", help="a blocked attacker comes back from a new address")
    b.add_argument("--quiet", action="store_true")
    b.set_defaults(fn=cmd_bench)
    s = sub.add_parser("show", help="print one case")
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--level", default="medium", choices=list(LEVELS))
    s.add_argument("--kind", default="")
    s.add_argument("--answer", action="store_true")
    s.set_defaults(fn=cmd_show)
    d = sub.add_parser("dataset", help="write the labelled dataset")
    d.add_argument("--cases", type=int, default=200)
    d.add_argument("--start", type=int, default=0)
    d.add_argument("--out", default="logkotwal-dataset.zip")
    d.set_defaults(fn=cmd_dataset)
    sub.add_parser("plugins", help="check the plugins folder").set_defaults(fn=cmd_plugins)
    a = p.parse_args(argv)
    try:
        a.fn(a)
    except ChatError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
