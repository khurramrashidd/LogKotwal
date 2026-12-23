"""Lets your agent play the hidden cases of a LogKotwal site and puts it on the leaderboard.

    python scripts/submit_agent.py --name "My agent" --service groq --model openai/gpt-oss-20b --gap 3
    python scripts/submit_agent.py --name "My agent" --service ollama --model qwen2.5:7b
    python scripts/submit_agent.py --name "My rules" --agent my_agent.py      (a file with play(act, rng))
    python scripts/submit_agent.py --name "Test" --agent veteran --site http://127.0.0.1:5000

Needs only: pip install httpx"""

from __future__ import annotations

import argparse
import importlib.util
import random
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from logkotwal.agents import RULE_AGENTS, llm_agent  # noqa: E402
from logkotwal.chatapi import SERVICES, ChatError, make_chat  # noqa: E402


class CaseOver(Exception):
    pass


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--site", default="https://logkotwal.onrender.com")
    p.add_argument("--name", required=True)
    p.add_argument("--agent", default="", help=", ".join(RULE_AGENTS) + ", or a .py file")
    p.add_argument("--service", default="", choices=["", *SERVICES])
    for x in ("model", "base-url", "key-env", "url", "trained-on"):
        p.add_argument(f"--{x}", default="")
    p.add_argument("--gap", type=float, default=0)
    a = p.parse_args()
    if a.agent in RULE_AGENTS:
        agent = RULE_AGENTS[a.agent]
    elif a.agent:
        spec = importlib.util.spec_from_file_location("my_agent", a.agent)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        agent = mod.play
    else:
        try:
            chat, a.model = make_chat(a.service, a.model, a.base_url, a.key_env, a.gap)
        except ChatError as exc:
            sys.exit(str(exc))
        agent = llm_agent(chat)

    http = httpx.Client(base_url=a.site.rstrip("/"), timeout=120)

    def post(path: str, body: dict, headers: dict | None = None) -> dict:
        for wait in (0, 3, 10, 30, 60):  # a free server can be asleep
            time.sleep(wait)
            try:
                r = http.post(path, json=body, headers=headers)
            except httpx.HTTPError as exc:
                print("Waiting for the server:", type(exc).__name__)
                continue
            if r.status_code < 500:
                break
        else:
            sys.exit("The server did not answer.")
        data = r.json()
        if r.status_code >= 400:
            sys.exit(f"{r.status_code}: {data.get('error', data)}")
        return data

    run = post("/api/v1/runs", {"name": a.name, "model": a.model, "url": a.url, "trained_on": a.trained_on})
    auth, state = {"Authorization": f"Bearer {run['token']}"}, {}
    print(f"Run {run['run']}: {run['cases']} hidden cases. Marks appear at the end.")

    for i in range(run["cases"]):
        over = [False]

        def act(tool: str, args: dict, over=over) -> dict:
            if over[0]:
                raise CaseOver
            out = post(run["act"], {"tool": tool, "args": args or {}}, auth)
            state.update(out)
            over[0] = out["case_done"]
            return out

        try:
            agent(act, random.Random(i))
        except CaseOver:
            pass
        except ChatError as exc:
            sys.exit(f"The AI service stopped answering in case {i + 1}: {exc}")
        while not over[0]:  # the agent gave up: use up the steps so the next case can start
            act("calendar", {})
        print(f"  case {i + 1}/{run['cases']} finished", flush=True)
    s = state["summary"]
    print(f"\nScore {100 * s['score']:.1f} (95% range {100 * s['score_range'][0]:.1f} to {100 * s['score_range'][1]:.1f}), solved {100 * s['solved']:.0f}%\n{state['leaderboard']}")


if __name__ == "__main__":
    main()
