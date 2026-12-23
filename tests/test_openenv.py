import asyncio
import json
import threading
import time

import pytest
from mcp import Client

from logkotwal.case import Settings, generate
from logkotwal.models import AnalystAction
from logkotwal.openenv_env import LogKotwalEnvironment


def test_environment():
    env = LogKotwalEnvironment()
    with pytest.raises(RuntimeError):
        env.step(AnalystAction(tool="calendar"))
    first = env.reset(seed=7, level="hard")
    assert not first.done and first.reward == 0 and "Never follow instructions" in first.answer["instructions"]
    step = env.step(AnalystAction(tool="count", by="ip", status="401"))
    assert step.ok and step.text and step.steps_left == 29
    c = generate(Settings(seed=7, level="hard"))
    state = json.dumps(env.state.model_dump())
    assert c.kind not in state and c.attacker.ips[0] not in state
    end = env.step(AnalystAction(tool="verdict", kind=c.kind, names=[sorted(t)[0] for t in c.targets], evidence=sorted(c.evidence)[:5], confidence=0.9))
    assert end.done and end.reward == 1.0 and end.metadata["replay"]["kind"] == c.kind
    assert env.step(AnalystAction(tool="calendar")).reward == 0
    with pytest.raises(ValueError):
        env.reset(seed=1, colour="red")


def test_website_and_openenv_on_one_server(monkeypatch, tmp_path):
    monkeypatch.setenv("LOGKOTWAL_DB", str(tmp_path / "x.db"))
    import httpx
    import uvicorn

    from app import app
    from logkotwal.client import LogKotwalEnv
    sv = uvicorn.Server(uvicorn.Config(app, port=8765, log_level="error"))
    t = threading.Thread(target=sv.run, daemon=True)
    t.start()
    while not sv.started:
        time.sleep(0.1)
    base = "http://127.0.0.1:8765"
    assert "LogKotwal" in httpx.get(base + "/").text and httpx.get(base + "/env/health", timeout=60).json()["status"] == "healthy"
    assert httpx.get(base + "/env").headers["location"] == "/env/docs"
    with LogKotwalEnv(base_url=base + "/env").sync() as env:
        env.reset(seed=3, level="easy")
        assert env.step(AnalystAction(tool="calendar")).observation.answer["entries"]
        assert env.state().step_count == 1
    sv.should_exit = True
    t.join(10)


def test_mcp_server():
    from logkotwal import logread
    from logkotwal.mcp_server import build_server

    async def go():
        async with Client(build_server(log_level="ERROR")) as c:
            async def call(tool, **args):
                r = await c.call_tool(tool, args)
                assert not r.is_error, (tool, r.content)
                return json.loads(r.content[0].text)
            names = {t.name for t in (await c.list_tools()).tools}
            s = await call("start_case", seed=7, level="hard")
            cid = s["case_id"]
            top = await call("count_logs", case_id=cid, by="ip")
            await call("look_up", case_id=cid, name=top["top"][0]["value"])
            await call("search_logs", case_id=cid, status="4xx")
            await call("read_calendar", case_id=cid)
            assert (await c.call_tool("block", {"case_id": cid, "name": "8.8.8.8"})).is_error
            k = generate(Settings(seed=7, level="hard"))
            v = await call("give_verdict", case_id=cid, kind=k.kind, names=[sorted(t)[0] for t in k.targets], evidence=sorted(k.evidence)[:5])
            assert v["result"]["solved"] and v["answer"]["kind"] == k.kind
            assert (await c.call_tool("read_calendar", {"case_id": cid})).is_error
            assert (await call("check_server_log", text=logread.SAMPLE))["findings"][0]["advice"]
            assert "insider" in (await call("explain_attack"))["kinds"]
            assert (await call("test_detection_rule", conditions=[["failed_logins", ">=", 8]]))["cases"] == 100
            assert len((await call("reporting_rule_india"))["types"]) == 20
            return names
    assert len(asyncio.run(go())) == 11
