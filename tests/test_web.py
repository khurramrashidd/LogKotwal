import json
import random
import re

import httpx
import pytest
from conftest import Browser

from logkotwal import agents, coach, config, content, feeds, llm, web
from logkotwal import services as sv
from logkotwal.attacks import REGISTRY
from logkotwal.case import CLEAN


def play(b, url, agent=None, perfect=False):
    gid = url.split("/")[-1]
    nxt = []

    def act(tool, args):
        r = b.c.post(f"/case/{gid}/act", json={"tool": tool, "args": args}, headers={"X-CSRF": b.csrf})
        j = r.get_json()
        assert "result" not in j and r.status_code == 200, j
        if j.get("next"):
            nxt.append(j["next"])
        return j

    if perfect:
        c = b.app.extensions["lk_arcade"].games[gid].ep.case
        act("verdict", {"kind": c.kind, "names": [sorted(t)[0] for t in c.targets], "evidence": sorted(c.evidence)[:5], "confidence": 0.9})
    else:
        (agent or agents.veteran)(act, random.Random(1))
    return nxt[0]


@pytest.fixture()
def b(app):
    x = Browser(app)
    x.app = app
    return x


@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
def test_every_page_opens(b, lang):
    for p in [*web.PUBLIC_PAGES, "/login", "/offline", "/sw.js", "/manifest.webmanifest", "/healthz", "/robots.txt", "/sitemap.xml", "/api/v1/info", "/api/v1/leaderboard"]:
        t = b.text(f"{p}{'&' if '?' in p else '?'}lang={lang}")
        assert "{{" not in t and "Undefined" not in t
    t = b.text(f"/?lang={lang}")
    assert "Ibtidaa Tech" in t and "SDG 16" in t and ('dir="rtl"' in t) == (lang == "ur")


def test_all_texts_have_three_languages():
    def walk(x):
        if isinstance(x, tuple) and len(x) == 3 and all(isinstance(i, str) for i in x):
            if re.search(r"[\u0900-\u097f]", x[1]):
                assert re.search(r"[\u0600-\u06ff]", x[2]), x
            return
        for i in x.values() if isinstance(x, dict) else x if isinstance(x, tuple | list) else ():
            walk(i)
    for part in (content.KINDS, content.LESSONS, content.BADGES, content.LOOKALIKES, web.ERRORS, web.HINTS):
        walk(part)
    assert set(content.KINDS) == {k for k in REGISTRY if k != "otp_flood"} | {CLEAN}
    for lang in "hi", "ur":
        assert content.tr(("a", "b", "c"), lang) in "bc"


@pytest.mark.parametrize("kind", [*[k for k in REGISTRY], CLEAN])
def test_result_page_for_every_kind(b, kind):
    r = b.post("/play/start", mode="practice", level="medium", kind=kind, seed="3")
    page = b.text(r.location)
    assert "case-i18n" in page
    end = play(b, r.location, perfect=True)
    for lang in "en", "hi", "ur":
        t = b.text(end + "?lang=" + lang)
        assert "100" in t and "<svg class=\"lkchart\"" in t
    gid = r.location.split("/")[-1]
    for lang in "en", "hi", "ur", "hinglish":
        assert b.do("explain", gid=gid, **{"in": lang}).get_json()["ok"]
    if kind != CLEAN:
        assert "203.0.113" in b.text(f"/report?case={gid}") or "198.51.100" in b.text(f"/report?case={gid}") or "192.0.2" in b.text(f"/report?case={gid}") or kind == "insider"


def test_the_browser_never_gets_the_answer_early(b):
    r = b.post("/play/start", mode="ranked", level="hard")
    c = b.app.extensions["lk_arcade"].games[r.location.split("/")[-1]].ep.case
    page = b.text(r.location)
    assert str(c.settings.seed) not in page and c.settings.space not in page
    if c.attacker:
        assert c.attacker.ips[0] not in page
    assert b.c.get(r.location + "/result").status_code == 302
    assert b.do("hint", gid=r.location.split("/")[-1]).status_code == 400
    assert b.do("explain", gid=r.location.split("/")[-1]).status_code == 400
    other = Browser(b.app)
    assert other.c.get(r.location).status_code == 302  # somebody else's case


def test_leaving_a_ranked_case_is_not_possible(b):
    r = b.post("/play/start", mode="ranked", level="easy")
    b.c.post(r.location + "/act", json={"tool": "calendar", "args": {}}, headers={"X-CSRF": b.csrf})
    assert b.post("/play/start", mode="ranked", level="easy").location == r.location


def test_hints_cost_steps(b):
    r = b.post("/play/start", mode="practice", level="easy")
    j = b.do("hint", gid=r.location.split("/")[-1]).get_json()
    assert j["ok"] and j["steps_left"] == 28


def test_csrf_and_bad_input(b):
    assert b.c.post("/play/start", data={"mode": "practice"}).status_code == 400
    assert b.do("rule", field="lines", op="==", n="1").status_code == 400
    assert b.do("rule", field="lines", op=">=", n="nan").status_code == 400
    assert b.do("logs", text="hello").status_code == 400
    assert b.do("interview", i="99", answer="x" * 30).status_code == 400
    assert b.post("/play/start", mode="practice", seed="9" * 30, level="zzz", kind="<x>").status_code == 302
    r = b.post("/play/start", mode="practice")
    assert b.c.post(r.location + "/act", data="[]", content_type="application/json", headers={"X-CSRF": b.csrf}).status_code == 400
    assert b.c.get("/s/forged.png").status_code == 404 and b.c.get("/nope").status_code == 404
    assert web.safe_next("//evil.com") == "/account" and web.safe_next("/\\evil") == "/account"


def test_daily_once_per_person(b, store):
    r = b.post("/play/start", mode="daily", name="Asha")
    play(b, r.location, perfect=True)
    assert "Asha" in b.text("/daily") and store.count("daily") == 1
    assert b.post("/play/start", mode="daily").location.startswith("/case/")  # the same finished case
    b.app.extensions["lk_arcade"].games.clear()
    assert b.post("/play/start", mode="daily").location == "/daily"
    two = Browser(b.app)
    two.app = b.app
    play(two, two.post("/play/start", mode="daily", name="Imran").location, agents.guesser)
    assert store.count("daily") == 2 and b.text("/daily").index("Asha") < b.text("/daily").index("Imran")


def test_contest(b, store):
    code = b.post("/contest/new", title="Lab 4", level="mixed", family="", cases="2", days="1").location.split("/")[-1]
    two = Browser(b.app)
    two.app = b.app
    b.post(f"/contest/{code}/join", name="Asha", team="Red")
    two.post(f"/contest/{code}/join", name="asha", team="Blue")
    assert len(store.get("rooms", code)["players"]) == 1  # name taken
    two.post(f"/contest/{code}/join", name="Imran", team="Blue")
    one = b.post(f"/contest/{code}/play/0").location
    assert b.post(f"/contest/{code}/play/0").location == one
    play(b, one, perfect=True)
    b.app.extensions["lk_arcade"].games.clear()
    assert b.post(f"/contest/{code}/play/0", back="/contest").location == "/contest"  # one try only
    t = b.text(f"/contest/{code}?part=board")
    assert "<html" not in t and t.index("Asha") < t.index("Imran") and "Teams" in t
    assert '"Asha","Red","1","50"' in b.text(f"/contest/{code}/results.csv")
    store.update("rooms", code, ends="2020-01-01T00:00:00+00:00")
    assert two.post(f"/contest/{code}/play/0", back="/contest").location == "/contest"
    sv.tidy(store)
    assert store.get("rooms", code) is None


def test_certificate(b, store):
    b.post("/exam/start")
    for _ in range(6):
        play(b, b.c.get("/exam/next").location, perfect=True)
    url = b.post("/exam/certificate", name="Asha Verma").location
    assert "genuine" in b.text(url) and b.c.get(url + "/certificate.pdf").data[:4] == b"%PDF"
    assert b.post("/exam/certificate", name="Someone Else").location == url and store.count("certs") == 1
    assert "No certificate" in b.text("/verify/LK-NOPE")
    b.post("/exam/start")
    for _ in range(6):
        play(b, b.c.get("/exam/next").location, agents.guesser)
    assert b.post("/exam/certificate", name="Asha", back="/exam").location == "/exam" and store.count("certs") == 1


def test_account_results_board_and_public_page(login, app, store):
    u = login()
    u.app = app
    for _ in range(5):
        play(u, u.post("/play/start", mode="ranked", level="medium").location, perfect=True)
    play(u, u.post("/play/start", mode="practice", level="easy").location, agents.guesser)
    me = store.get("users", u.uid)
    assert me["total"] == 6 and "first" in me["badges"] and "Asha Verma" not in u.text("/leaderboard").split("<main")[1]
    u.post("/account/public", board="1", on="1", adult="1", handle="asha-v", about="SOC learner")
    assert "Asha Verma" in u.text("/leaderboard").split("<main")[1]
    guest = Browser(app)
    page = guest.text("/u/asha-v")
    assert "SOC learner" in page and ">5<" in page  # practice is not counted
    assert "email" not in json.dumps(me) and u.c.get("/me/export.json").get_json()["account"]["total"] == 6
    u.post("/account/public", on="1", handle="admin", adult="1")
    assert store.get("users", u.uid)["public"]["handle"] == "asha-v"
    adm = login("g9", "Khurram", admin=True)
    adm.post("/admin/hide", id=u.uid)
    assert guest.c.get("/u/asha-v").status_code == 404 and u.c.get("/admin").status_code == 403
    assert "People" in adm.text("/admin")
    u.post("/account/delete")
    assert store.get("users", u.uid) is None and u.c.get("/account").status_code == 302


def test_agent_api(b, store, monkeypatch):
    monkeypatch.setattr(config, "RUN_CASES", 4)
    j = b.c.post("/api/v1/runs", json={"name": "My agent", "model": "m", "trained_on": "nothing"}).get_json()
    head = {"Authorization": "Bearer " + j["token"]}
    assert b.c.post(j["act"], json={"tool": "calendar"}).status_code == 404
    last = {}
    for i in range(4):
        def act(tool, args):
            last.clear()
            last.update(b.c.post(j["act"], json={"tool": tool, "args": args}, headers=head).get_json())
            assert "result" not in last and ("summary" in last) == last["run_done"]
            return last
        agents.loudest(act, random.Random(i))
    assert last["run_done"] and last["summary"]["cases"] == 4 and store.count("runs") == 1
    assert "My agent" in b.text("/leaderboard")
    assert b.c.post("/api/v1/runs", json={"name": "http://spam.com"}).status_code == 400
    for _ in range(3):
        code = b.c.post("/api/v1/runs", json={"name": "Again"}).status_code
    assert code == 429


def test_tools(b):
    good = {"org": "X", "contact": "Asha", "started": "2026-12-23T08:00", "noticed": "2026-12-23T10:00", "reported": "2026-12-23T12:00", "types": "2", "kind": "brute_force", "sources": "203.0.113.1", "lines": "L0001", "impact": "not known yet", "actions": "blocked address and reset the account", "what": "word " * 20}
    assert b.do("report", **good).get_json()["html"].count("100/100") == 1
    assert "100/100" not in b.do("report", **{**good, "reported": "2026-12-23T17:00"}).get_json()["html"]
    r = b.post("/report.pdf", practice="1", **good)
    assert r.data[:4] == b"%PDF"
    assert "192.0.2.99" in b.do("logs", text=web.logread.SAMPLE).get_json()["html"]
    x = b.do("logs", text='203.0.113.9 - - [23/Dec/2026:09:14:01 +0530] "GET /?q=<script>alert(1)</script> HTTP/1.1" 200 5 "-" "x"').get_json()["html"]
    assert "<script>alert" not in x and "XSS" in x
    assert b.c.get("/dataset.zip").data[:2] == b"PK"
    t = b.do("chat", message="I want to die").get_json()
    assert t["crisis"] and "14416" in t["html"]
    assert b.do("duel", gid="x").status_code == 400
    r = b.post("/play/start", mode="practice", level="easy")
    page = b.text(play(b, r.location, perfect=True))
    token = re.search(r'/s/([^"?]+?)\.png', page).group(1)
    assert b.c.get(f"/s/{token}.png").data[:4] == b"\x89PNG" and "/100" in b.text(f"/s/{token}")


def test_ai_duel_and_provider_order(b, monkeypatch):
    monkeypatch.delenv("LOGKOTWAL_AI_OFFLINE")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    r = b.post("/play/start", mode="practice", level="easy")
    gid = r.location.split("/")[-1]
    play(b, r.location, perfect=True)
    monkeypatch.setitem(llm.PROVIDERS, "groq", lambda s, u, n: '{"tool": "verdict", "args": {"kind": "none"}}')
    j = b.do("duel", gid=gid).get_json()
    assert j["ok"] and "Groq AI" in j["html"] and "friendly match" in j["html"]
    order = []

    def fail(name):
        def f(*a, **k):
            order.append(name)
            raise RuntimeError("down")
        return f
    for n in llm.ORDER:
        monkeypatch.setitem(llm.PROVIDERS, n, fail(n))
    a = coach.chat("what is a false positive", "en")
    assert order == ["pollinations", "cloudflare", "groq", "gemini", "openrouter"] and a.provider == "rules" and "false alarm" not in a.text[:3]


def test_feeds(b, monkeypatch):
    breaches = [{"Name": "A", "Title": "Alpha <b>", "Domain": "alpha.in", "BreachDate": "2026-11-01", "AddedDate": "2026-12-20T00:00:00Z", "PwnCount": 1234, "DataClasses": ["Emails"], "Description": 'In <a href="javascript:x">Nov</a> &quot;x&quot;', "IsVerified": True},
                {"Name": "B", "Title": "Secret", "IsSensitive": True, "AddedDate": "2026-12-21"}]
    bugs = {"dateReleased": "2026-12-22T0", "vulnerabilities": [{"cveID": "CVE-2026-1234", "vendorProject": "Acme", "product": "Router", "vulnerabilityName": "Bug", "dateAdded": "2026-12-22", "shortDescription": "d", "knownRansomwareCampaignUse": "Known"}, {"cveID": "javascript:x"}]}
    calls = []

    def handler(req):
        calls.append(str(req.url))
        if "cisa.gov" in str(req.url):
            return httpx.Response(503)
        return httpx.Response(200, json=breaches if "haveibeenpwned" in str(req.url) else bugs)
    t = httpx.MockTransport(handler)
    one, two = feeds.Feed(feeds._breaches), feeds.Feed(feeds._bugs)
    one.get(t), two.get(t), one.get(t)
    assert len(calls) == 3 and one.data["total"] == 1 and two.data["total"] == 1
    monkeypatch.setattr(feeds, "BREACHES", one)
    monkeypatch.setattr(feeds, "BUGS", two)
    page = b.text("/breaches?q=acme")
    assert "Alpha &lt;b&gt;" in page and "javascript:" not in page and "CVE-2026-1234" in page and "haveibeenpwned.com" in page and "ransomware" in page
    down = feeds.Feed(feeds._breaches)
    assert down.get(httpx.MockTransport(lambda r: httpx.Response(500))) is None


def test_limits_and_memory_cap(b, monkeypatch):
    monkeypatch.setattr(config, "MAX_GAMES", 5)
    a = b.app.extensions["lk_arcade"]
    for _ in range(12):
        b.post("/play/start", mode="practice", level="easy")
    assert len(a.games) == 5
    b.app.extensions["lk_guard"].limits["start"] = 12
    assert b.post("/play/start", mode="practice").status_code == 429


def test_firestore_paths(tmp_path):
    from conftest import FakeRef

    from logkotwal.store import FirestoreBackend, Store
    db = {}
    s = Store(FirestoreBackend(FakeRef(db), config.FIRESTORE_APP))
    code = sv.new_room(s, "h", "Lab", "easy", "", 1, 1, lambda: 5)
    sv.join_room(s, code, "v1", "Asha", "")
    assert all(k[:2] == ("apps", "logkotwal") for k in db) and Store(FirestoreBackend(FakeRef(db), "logkotwal")).get("rooms", code)["players"]


def test_dev_login_is_off_on_render(b, monkeypatch):
    assert b.post("/auth/dev", **{"as": "admin"}).status_code == 404
    monkeypatch.setenv("LOGKOTWAL_DEV_LOGIN", "1")
    monkeypatch.setenv("RENDER", "true")
    assert b.post("/auth/dev", **{"as": "admin"}).status_code == 404
