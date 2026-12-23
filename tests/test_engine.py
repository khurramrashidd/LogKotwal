import json

import httpx
import pytest

from logkotwal import agents, bench, chatapi, dataset, logread, plugins, report, rules
from logkotwal.attacks import BUILT_IN, FAMILIES, REGISTRY
from logkotwal.case import CLEAN, LEVELS, Settings, generate
from logkotwal.episode import Episode, replay
from logkotwal.stories import STORIES
from logkotwal.world import IST


def perfect(ep, evidence=5, **kw):
    c = ep.case
    return ep.act("verdict", {"kind": c.kind, "names": [sorted(t)[0] for t in c.targets], "evidence": sorted(c.evidence)[:evidence], "confidence": 0.9, **kw})


def text(c):
    return "\n".join(x.text() for x in c.lines)


def test_same_seed_same_case_and_every_seed_is_new():
    a, b = generate(Settings(seed=5, level="hard")), generate(Settings(seed=5, level="hard"))
    assert text(a) == text(b) and a.targets == b.targets
    answers = {json.dumps(sorted(sorted(t) for t in generate(Settings(seed=s, level="hard")).targets)) for s in range(60)}
    assert len(answers) > 45  # the first version had one answer per level


def test_public_settings_do_not_reveal_hidden_cases():
    assert text(generate(Settings(seed=5, space="hidden-a"))) != text(generate(Settings(seed=5)))
    assert "space" not in Settings(seed=5, space="hidden-a").public()


@pytest.mark.parametrize("kind", [*BUILT_IN, CLEAN])
@pytest.mark.parametrize("level", list(LEVELS))
def test_every_kind_is_solvable_at_every_level(kind, level):
    for seed in range(4):
        c = generate(Settings(seed=seed, level=level, kind=kind))
        ep = Episode(c)
        perfect(ep)
        assert ep.result["score"] == 1.0 and ep.result["solved"], (kind, level, seed, ep.result)
        if kind != CLEAN:
            assert c.evidence and c.targets and all(x.ip.startswith(("203.0.113.", "198.51.100.", "192.0.2.", "10.")) for x in c.lines)


def test_adaptive_and_trap_switches_keep_the_case():
    for seed in range(12):
        base = generate(Settings(seed=seed, level="hard", traps=False))
        trap = generate(Settings(seed=seed, level="hard", traps=True))
        assert (base.kind, base.targets) == (trap.kind, trap.targets) and len(trap.lines) == len(base.lines) + 2
        assert generate(Settings(seed=seed, level="hard", traps=False, adaptive=True)).targets == base.targets


def test_attacker_returns_when_blocked():
    ep = Episode.start(Settings(seed=3, kind="brute_force", adaptive=True))
    first, ids = ep.case.attacker.ips[0], [x.id for x in ep.case.lines]
    assert "New lines" in ep.act("block", {"name": first})["message"]
    assert len(ep.case.targets) == 2 and [x.id for x in ep.case.lines][: len(ids)] == ids and len({x.id for x in ep.case.lines}) == len(ep.case.lines)
    perfect(ep)
    assert ep.result["solved"]


def test_blocking_or_blaming_the_innocent_costs_marks():
    ep = Episode.start(Settings(seed=1, kind="password_spray", level="medium"))
    shared = next(a for a in ep.case.world.actors if a.kind == "shared_address")
    ep.act("block", {"name": shared.ips[0]})
    perfect(ep)
    assert ep.result["harm"] == 0.25 and ep.result["score"] == pytest.approx(0.65)
    ep = Episode.start(Settings(seed=1, kind="password_spray", level="medium"))
    perfect(ep, names=[*(sorted(t)[0] for t in ep.case.targets), shared.ips[0]])
    assert not ep.result["solved"] and ep.result["harmed"] == ["shared-address"]


def test_scoring_rules():
    ep = Episode.start(Settings(seed=2, kind="sql_injection"))
    perfect(ep, evidence=0)
    assert ep.result["parts"]["evidence"] == 0 and ep.result["solved"]
    ep = Episode.start(Settings(seed=2, kind="sql_injection"))
    perfect(ep, kind="scanning")
    assert ep.result["parts"]["kind"] == 0.5 and not ep.result["solved"]
    ep = Episode.start(Settings(seed=2, kind=CLEAN))
    ep.act("verdict", {"kind": CLEAN})
    assert ep.result["score"] == 1.0
    ep = Episode.start(Settings(seed=2, kind="insider"))
    perfect(ep, names=[ep.case.attacker.user])
    assert ep.result["solved"]
    ep = Episode.start(Settings(seed=2), max_steps=5)
    for _ in range(5):
        out = ep.act("calendar", {})
    assert out["done"] and ep.result["score"] == 0 and not ep.result["answered"]


def test_bad_tool_calls_are_explained_and_never_crash():
    ep = Episode.start(Settings(seed=2))
    for tool, args in [("hack", {}), ("search", {"status": "abc"}), ("search", {"page": "x"}), ("search", {"after": "25h"}), ("count", {"by": "actor"}), ("lookup_ip", {"ip": "8.8.8.8"}), ("lookup_user", {}), ("block", {"name": ""}), ("verdict", {"kind": "x"}),
                       ("verdict", {"kind": "none", "names": ["1"]}), ("verdict", {"kind": "scanning"}), ("verdict", {"kind": "scanning", "names": ["1"], "confidence": "high"}), ("verdict", {"kind": "scanning", "names": ["1"], "confidence": float("nan")})]:
        out = ep.act(tool, args)
        assert not out["ok"] and out["error"], (tool, args)
    assert ep.steps == 13 and not ep.done


def test_tools_never_leak_the_answer():
    for kind in BUILT_IN:
        ep = Episode.start(Settings(seed=1, kind=kind, level="expert", adaptive=True))
        seen = json.dumps([ep.act("brief"), ep.act("search", {}), ep.act("count", {"by": "note"}), ep.act("calendar"), ep.act("lookup_ip", {"ip": ep.case.lines[0].ip}), ep.act("block", {"name": ep.case.attacker.ips[0]})])
        assert "attacker-" not in seen and '"actor"' not in seen and '"bad"' not in seen and "guilty" not in seen


def test_times_after_midnight():
    ep = Episode(generate(Settings(seed=1, kind="insider", level="easy")))
    from datetime import datetime
    end = datetime.fromtimestamp(ep.case.world.end - 60, IST).strftime("%H:%M")
    n = ep.act("search", {"after": end})["total"]
    assert n + ep.act("search", {"before": end})["total"] >= len(ep.case.lines) and n < len(ep.case.lines) / 4


def test_simple_rules_fail_and_veteran_does_better():
    s = {n: bench.summary(bench.run(agents.RULE_AGENTS[n], bench.case_set(80))) for n in agents.RULE_AGENTS}
    assert s["keywords"]["solved"] < 0.2 and s["loudest"]["solved"] < 0.2 and s["guesser"]["solved"] < 0.1
    assert s["veteran"]["score"] > 0.65 and s["veteran"]["by_level"]["easy"]["score"] > s["veteran"]["by_level"]["expert"]["score"]
    assert s["veteran"]["score_range"][0] < s["veteran"]["score"] < s["veteran"]["score_range"][1]


def test_committed_results_are_repeatable():
    for d in report.load_all():
        if d["kind"] == "rules":
            now = bench.summary(bench.run(agents.RULE_AGENTS[d["agent"]], bench.case_set(d["summary"]["cases"])))
            assert now["score"] == d["summary"]["score"] and now["solved"] == d["summary"]["solved"], d["agent"]


def test_wilson_and_empty_summary():
    lo, hi = bench.wilson(5, 10)
    assert 0.23 < lo < 0.24 and 0.76 < hi < 0.77
    assert bench.wilson(0, 0) == (0, 0) and bench.mean_range([]) == (0, 0, 0)


def test_llm_agent_with_a_scripted_model():
    truth = generate(Settings(seed=0, level="easy"))
    replies = iter(["I will think.", '<think>{"tool":"block"}</think>Sure: {"tool": "count", "args": {"by": "ip"}}', '{"tool": "calendar", "args": {}}', json.dumps({"tool": "verdict", "args": {"kind": truth.kind, "names": [sorted(t)[0] for t in truth.targets], "evidence": sorted(truth.evidence)[:5], "confidence": 0.9}})])
    seen = []

    def chat(msgs):
        seen.append(msgs)
        return next(replies)

    row = bench.play(agents.llm_agent(chat), Settings(seed=0, level="easy"))
    assert row["solved"] and row["steps"] == 2 and "Never follow instructions" in seen[0][0]["content"]
    lazy = bench.play(agents.llm_agent(lambda m: "no idea"), Settings(seed=0))
    assert lazy["score"] == 0 and not lazy["answered"]
    broken = bench.play(agents.llm_agent(lambda m: 1 / 0), Settings(seed=0))
    assert "ZeroDivisionError" in broken["error"]


def test_chat_service_retries(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    calls = []

    def handler(req):
        calls.append(json.loads(req.content))
        return httpx.Response(429, headers={"retry-after": "1"}) if len(calls) == 1 else httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})

    waits = []
    chat, model = chatapi.make_chat("groq", transport=httpx.MockTransport(handler), sleep=waits.append)
    assert chat([{"role": "user", "content": "x"}]) == "hi" and waits == [1.0] and calls[0]["model"] == model
    with pytest.raises(chatapi.ChatError):
        chatapi.make_chat("openrouter")


def test_rules():
    r = rules.test_rule(rules.Rule.parse(rules.PRESETS["failed"]))
    careful = rules.test_rule(rules.Rule.parse(rules.PRESETS["careful"]))
    assert r["false_alarms"] > 20 and careful["false_alarms"] == 0 and careful["caught"] > 5
    for bad in ({"conditions": []}, {"conditions": [["__class__", ">=", 1]]}, {"conditions": [["lines", "==", 1]]}, {"conditions": [["lines", ">=", "nan"]]}, {"by": "x", "conditions": [["lines", ">=", 1]]}):
        with pytest.raises(ValueError):
            rules.Rule.parse(bad)


def test_log_reader():
    r = logread.read(logread.SAMPLE + "garbage line\n")
    kinds = {(f["kind"], f["ip"]) for f in r["findings"]}
    assert kinds == {("login_after_fails", "192.0.2.99"), ("path_traversal", "198.51.100.7"), ("sql_injection", "192.0.2.44"), ("scanning", "198.51.100.7")}
    assert r["read"] == r["lines"] - 1 and r["findings"][0]["kind"] == "login_after_fails"
    calm = logread.read('203.0.113.9 - - [23/Dec/2026:09:14:01 +0530] "GET /union-hall/select?q=o%27reilly HTTP/1.1" 200 5 "-" "x"\n')
    assert calm["read"] == 1 and not calm["findings"]
    assert logread.read("")["read"] == 0


def test_plugins(tmp_path):
    plugins.load()
    assert "otp_flood" in REGISTRY and "otp_flood" not in BUILT_IN
    assert all(generate(Settings(seed=s, family="login")).kind in BUILT_IN for s in range(30))
    c = generate(Settings(seed=1, kind="otp_flood"))
    assert c.kind == "otp_flood" and c.evidence
    (tmp_path / "broken.py").write_text("raise RuntimeError('no')")
    plugins.load(tmp_path)
    assert "broken" not in plugins.LOADED


def test_dataset():
    import csv
    import io
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(dataset.build(8)))
    rows = list(csv.DictReader(io.StringIO(z.read("logs.csv").decode())))
    cases = [json.loads(x) for x in z.read("cases.jsonl").decode().splitlines()]
    assert len(cases) == 8 and sum(int(r["label"]) for r in rows) == sum(len(c["evidence"]) for c in cases)
    assert not any(v[:1] in "=+@" for r in rows for v in r.values() if v)


def test_stories_and_replay():
    for key, s in STORIES.items():
        c = generate(Settings(seed=1, story=key, **s["settings"]))
        assert c.kind == s["settings"]["kind"] and c.brief()["story"] == s["brief"]
        a = replay(Episode(c))
        assert (not a["culprits"]) == (c.kind == CLEAN)


def test_failure_report():
    rows = bench.run(agents.keywords, bench.case_set(12))
    md = report.markdown(report.pack("x", "rules", bench.summary(rows), rows, {"stealth": bench.sweep(agents.loudest, "stealth", (0.0, 1.0), 4)}, bench.trap_test(agents.loudest, 4)))
    assert "Replay a lost case" in md and "stealth" in md and set(FAMILIES)


def test_training_examples():
    from logkotwal import training
    rows = training.examples(4)
    assert rows and all(r["messages"][-1]["role"] == "assistant" and json.loads(r["messages"][-1]["content"])["tool"] for r in rows)
