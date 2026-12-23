"""Rules for accounts, results, the leaderboard, daily cases, contests, certificates and admin.
A Problem carries a message key; web.py shows it in the person's language."""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import UTC, date, datetime, timedelta

from .attacks import FAMILIES
from .case import CLEAN, LEVELS
from .store import Store

KEEP = 60  # results kept per person
MIN_RANKED = 5  # finished ranked cases before someone appears on the players' board
WINDOW = 20  # the board uses the last 20 ranked results of a level
PASS_MARK = 0.70
ROOM_CASES = 10
ROOM_DAYS = 7
MAX_PLAYERS = 120
HIDDEN_MODES = ("ranked", "daily", "room", "exam")  # only these count on a public page


class Problem(Exception):
    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key, self.params = key, params


PHONE = re.compile(r"(?:\+?\d[\s().-]?){9,13}\d")
LINK = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|in|org|net|io|me|ly|xyz)\b", re.I)
HANDLE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,28})[a-z0-9]$")
RESERVED = {"admin", "logkotwal", "ibtidaa", "ibtidaatech", "official", "support", "help", "api"}


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def clean(text, n: int = 200) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(text or "")).strip()[:n]


def good_name(name, n: int = 40) -> str:
    x = re.sub(r"\s+", " ", clean(name, n))
    if len(x) < 2 or LINK.search(x) or PHONE.search(x) or "<" in x:
        raise Problem("err_name")
    return x


def safe_url(url: str) -> str:
    u = clean(url, 200)
    if u and not re.match(r"^https?://", u, re.I):
        u = "https://" + u
    return u if re.fullmatch(r"https?://[\w.-]+\.[a-z]{2,}(?:[/?#][^\s<>\"']*)?", u, re.I) else ""


# ------------------------------------------------------------------ accounts (Google sign-in only; the email is not stored)
def user_id(google_uid: str) -> str:
    return hashlib.sha256(f"logkotwal:{google_uid}".encode()).hexdigest()[:24]


def sign_in(st: Store, google_uid: str, name: str, email: str, verified: bool, admins: set[str]) -> dict:
    uid = user_id(google_uid)
    admin = bool(verified and email.lower() in admins)
    cur = st.get("users", uid)
    if cur and cur.get("blocked"):
        raise Problem("err_blocked")
    if cur:
        return st.update("users", uid, admin=admin, seen=now()) or cur
    try:
        shown = good_name(name)
    except Problem:
        shown = "Analyst"
    st.insert("users", {"name": shown, "admin": admin, "created": now(), "seen": now(), "results": [], "board": False}, uid)
    return st.get("users", uid)


def rename(st: Store, uid: str, name: str) -> None:
    st.update("users", uid, name=good_name(name))


def delete_account(st: Store, uid: str) -> None:
    for coll in ("certs", "feedback", "daily", "runs"):
        for x in st.where(coll, uid=uid):
            st.delete(coll, x["id"])
    for r in st.all("rooms"):
        if r.get("host") == uid:
            st.delete("rooms", r["id"])
        elif uid in r["players"]:
            st.update("rooms", r["id"], players={k: v for k, v in r["players"].items() if k != uid})
    st.delete("users", uid)


def export(st: Store, uid: str) -> dict:
    hide = {"uid", "id"}
    strip = lambda rows: [{k: v for k, v in x.items() if k not in hide} for x in rows]  # noqa: E731
    return {"account": strip([st.get("users", uid) or {}])[0], "certificates": strip(st.where("certs", uid=uid)), "daily": strip(st.where("daily", uid=uid)), "agent_runs": strip(st.where("runs", uid=uid)), "feedback": strip(st.where("feedback", uid=uid))}


# ------------------------------------------------------------------ results and skills
def slim(g) -> dict:
    r, c = g.ep.result, g.ep.case
    return {"mode": g.mode, "level": c.settings.level, "kind": c.kind, "family": c.family, "score": r["score"], "solved": r["solved"], "harm": bool(r["harmed"]), "conf": r["confidence"], "trap": bool(r["trap"]), "fooled": r["fooled"], "steps": r["steps"], "at": now()[:16]}


def save_result(st: Store, uid: str, row: dict) -> list[str]:
    """Adds a result to an account and returns badges that are new. Badges stay for good."""
    u = st.get("users", uid)
    if not u:
        return []
    rows = [*(u.get("results") or []), row][-KEEP:]
    total = (u.get("total") or 0) + 1
    had = u.get("badges") or []
    new = [b for b in badges(rows, daily_streak(st, uid)) if b not in had]
    st.update("users", uid, results=rows, total=total, badges=had + new)
    return new


def badges(rows: list[dict], streak: int = 0) -> list[str]:
    won = [r for r in rows if r["solved"]]
    checks = {"first": bool(rows), "clean": any(r["kind"] == CLEAN for r in won), "gentle": sum(not r["harm"] for r in won) >= 10, "all": {r["family"] for r in won} >= set(FAMILIES), "expert": any(r["level"] == "expert" for r in won), "trap": any(r["trap"] for r in won),
              "sharp": any(r["score"] >= 0.95 and r["level"] in ("hard", "expert") for r in won), "week": streak >= 7}
    return [k for k, v in checks.items() if v]


def skills(rows: list[dict]) -> dict:
    """Mean score per family and level, plus how honest the person's confidence is."""
    def mean(xs):
        return round(sum(xs) / len(xs), 3) if xs else None
    fam = {f: {"n": len(p), "score": mean([r["score"] for r in p])} for f in (*FAMILIES, CLEAN) if (p := [r for r in rows if r["family"] == f])}
    lv = {k: {"n": len(p), "score": mean([r["score"] for r in p])} for k in LEVELS if (p := [r for r in rows if r["level"] == k])}
    conf = [r for r in rows if r.get("conf") is not None]
    return {"n": len(rows), "solved": sum(r["solved"] for r in rows), "score": mean([r["score"] for r in rows]), "family": fam, "level": lv, "said": mean([r["conf"] for r in conf]), "right": mean([float(r["solved"]) for r in conf])}


def players_board(st: Store, level: str) -> list[dict]:
    out = []
    for u in st.all("users"):
        if not u.get("board") or u.get("blocked"):
            continue
        rows = [r for r in u.get("results") or [] if r["mode"] == "ranked" and r["level"] == level][-WINDOW:]
        if len(rows) >= MIN_RANKED:
            pub = u.get("public") or {}
            out.append({"name": u["name"], "score": sum(r["score"] for r in rows) / len(rows), "solved": sum(r["solved"] for r in rows) / len(rows), "n": len(rows), "handle": pub.get("handle") if pub.get("on") and not pub.get("hidden") else ""})
    return sorted(out, key=lambda x: (-x["score"], -x["n"]))[:50]


# ------------------------------------------------------------------ submitted agents
def save_run(st: Store, run, summary: dict, uid: str = "") -> str:
    keep = ("engine", "cases", "score", "score_range", "solved", "solved_range", "by_level", "by_family", "steps", "innocent_harm", "false_alarm", "fooled", "brier", "calibration", "no_answer")
    return st.insert("runs", {"name": run.name, "model": run.model, "url": run.url, "trained_on": run.trained_on, "uid": uid, "created": now(), "hidden": False, "summary": {k: summary[k] for k in keep}}, run.id)


def runs_board(st: Store) -> list[dict]:
    return sorted((r for r in st.all("runs") if not r.get("hidden")), key=lambda r: -r["summary"]["score"])[:100]


# ------------------------------------------------------------------ daily case
def save_daily(st: Store, day: str, who: str, uid: str, name: str, score: float, solved: bool, steps: int) -> bool:
    key = f"{day}_{hashlib.sha256(who.encode()).hexdigest()[:16]}"
    if st.get("daily", key):
        return False
    st.insert("daily", {"day": day, "uid": uid, "name": name, "score": score, "solved": solved, "steps": steps, "at": now()}, key)
    return True


def daily_done(st: Store, day: str, who: str) -> dict | None:
    return st.get("daily", f"{day}_{hashlib.sha256(who.encode()).hexdigest()[:16]}")


def daily_board(st: Store, day: str) -> list[dict]:
    return sorted(st.where("daily", day=day), key=lambda x: (-x["score"], x["steps"], x["at"]))[:50]


def daily_streak(st: Store, uid: str, today: date | None = None) -> int:
    have = {x["day"] for x in st.where("daily", uid=uid)} if uid else set()
    d = today or ist_today()
    if d.isoformat() not in have:
        d -= timedelta(days=1)
    n = 0
    while d.isoformat() in have:
        n, d = n + 1, d - timedelta(days=1)
    return n


def ist_today() -> date:
    return (datetime.now(UTC) + timedelta(hours=5, minutes=30)).date()


def tidy(st: Store) -> None:
    """Drops daily rows older than 60 days and contests that are over. Runs once a day."""
    limit = (ist_today() - timedelta(days=60)).isoformat()
    for x in st.all("daily"):
        if x["day"] < limit:
            st.delete("daily", x["id"])
    for r in st.all("rooms"):
        if r["ends"] < (datetime.now(UTC) - timedelta(days=30)).isoformat():
            st.delete("rooms", r["id"])


# ------------------------------------------------------------------ contests
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def new_room(st: Store, host: str, title, level, family, cases, days, seed) -> str:
    if level not in (*LEVELS, "mixed") or (family and family not in FAMILIES):
        raise Problem("err_form")
    try:
        n, d = int(cases), int(days)
    except (TypeError, ValueError):
        raise Problem("err_form") from None
    if not 1 <= n <= ROOM_CASES or not 1 <= d <= ROOM_DAYS:
        raise Problem("err_form")
    code = "".join(secrets.choice(LETTERS) for _ in range(6))
    lv = list(LEVELS)
    ends = (datetime.now(UTC) + timedelta(days=d)).isoformat(timespec="seconds")
    st.insert("rooms", {"title": good_name(title, 60), "level": level, "family": family or "", "cases": [[seed(), lv[i % 4] if level == "mixed" else level] for i in range(n)], "host": host, "created": now(), "ends": ends, "players": {}}, code)
    return code


def room(st: Store, code: str) -> dict:
    r = st.get("rooms", clean(code, 10).upper())
    if not r:
        raise Problem("err_room")
    return r | {"over": r["ends"] < now()}


def join_room(st: Store, code: str, who: str, name, team) -> None:
    r = room(st, code)
    if r["over"]:
        raise Problem("err_room_over")
    if who in r["players"]:
        return
    if len(r["players"]) >= MAX_PLAYERS:
        raise Problem("err_room_full")
    n = good_name(name)
    if any(p["name"].lower() == n.lower() for p in r["players"].values()):
        raise Problem("err_name_taken")
    st.update("rooms", r["id"], players={**r["players"], who: {"name": n, "team": good_name(team, 30) if clean(team) else "", "scores": {}, "started": []}})


def room_started(st: Store, code: str, who: str, index: int) -> None:
    r = room(st, code)
    p = r["players"].get(who)
    if r["over"]:
        raise Problem("err_room_over")
    if not p or not 0 <= index < len(r["cases"]):
        raise Problem("err_form")
    if index in p["started"]:
        raise Problem("err_played")
    p = {**p, "started": [*p["started"], index]}
    st.update("rooms", r["id"], players={**r["players"], who: p})


def room_score(st: Store, code: str, who: str, index: int, score: float) -> None:
    r = st.get("rooms", code)
    if r and who in r["players"]:
        p = r["players"][who]
        if str(index) not in p["scores"]:
            st.update("rooms", code, players={**r["players"], who: {**p, "scores": {**p["scores"], str(index): score}}})


def room_board(r: dict) -> tuple[list[dict], list[dict]]:
    n = len(r["cases"])
    people = sorted(({"name": p["name"], "team": p["team"], "done": len(p["scores"]), "score": sum(p["scores"].values()) / n, "scores": [p["scores"].get(str(i)) for i in range(n)]} for p in r["players"].values()), key=lambda x: -x["score"])
    teams: dict[str, list[float]] = {}
    for p in people:
        if p["team"]:
            teams.setdefault(p["team"], []).append(p["score"])
    return people, sorted(({"team": t, "n": len(v), "score": sum(v) / len(v)} for t, v in teams.items()), key=lambda x: -x["score"])


# ------------------------------------------------------------------ certificates
def new_cert(st: Store, uid: str, name, rows: list[dict]) -> str:
    mean = sum(r["score"] for r in rows) / len(rows)
    if mean < PASS_MARK:
        raise Problem("err_not_passed")
    code = "LK-" + "".join(secrets.choice(LETTERS) for _ in range(10))
    st.insert("certs", {"uid": uid, "name": good_name(name, 60), "score": round(mean, 4), "solved": sum(r["solved"] for r in rows), "cases": len(rows), "families": sorted({r["family"] for r in rows if r["solved"]}), "date": ist_today().isoformat()}, code)
    return code


# ------------------------------------------------------------------ public skill page (off until switched on)
def save_public(st: Store, uid: str, f: dict) -> None:
    u = st.get("users", uid)
    on, handle = f.get("on") == "1", clean(f.get("handle"), 30).lower()
    if on:
        if f.get("adult") != "1":
            raise Problem("err_adult")
        if not HANDLE.match(handle) or handle in RESERVED:
            raise Problem("err_handle")
        if any(x["id"] != uid and (x.get("public") or {}).get("handle") == handle for x in st.all("users")):
            raise Problem("err_handle_taken")
    about = clean(f.get("about"), 400)
    if PHONE.search(about):
        raise Problem("err_phone")
    st.update("users", uid, board=f.get("board") == "1", public={"on": on, "handle": handle, "about": about, "github": safe_url(f.get("github", "")), "linkedin": safe_url(f.get("linkedin", "")), "hidden": bool((u.get("public") or {}).get("hidden"))})


def public_page(st: Store, handle: str) -> dict | None:
    for u in st.all("users"):
        p = u.get("public") or {}
        if p.get("handle") == handle.lower() and p.get("on") and not p.get("hidden") and not u.get("blocked"):
            return p | {"name": u["name"], "skills": skills([r for r in u.get("results") or [] if r["mode"] in HIDDEN_MODES]), "badges": u.get("badges") or [], "total": u.get("total") or 0, "certs": [{"id": c["id"], "score": c["score"], "date": c["date"]} for c in st.where("certs", uid=u["id"])]}
    return None


# ------------------------------------------------------------------ feedback and admin
def add_feedback(st: Store, uid: str, text: str, rating, lang: str) -> None:
    t = clean(text, 1000)
    if len(t) < 5:
        raise Problem("err_short")
    r = int(rating) if str(rating).isdigit() and 1 <= int(rating) <= 5 else 0
    st.insert("feedback", {"uid": uid, "text": t, "rating": r, "lang": lang, "created": now(), "open": True})


def admin_view(st: Store) -> dict:
    return {"counts": {c: st.count(c) for c in ("users", "runs", "rooms", "certs", "daily")}, "runs": sorted(st.all("runs"), key=lambda r: r["created"], reverse=True)[:50], "feedback": sorted((f for f in st.all("feedback") if f.get("open")), key=lambda f: f["created"], reverse=True)[:50],
            "public": [{"id": u["id"], "name": u["name"], **u["public"]} for u in st.all("users") if (u.get("public") or {}).get("on")], "users": sorted(({"id": u["id"], "name": u["name"], "total": u.get("total") or 0, "blocked": u.get("blocked", False)} for u in st.all("users")), key=lambda u: -u["total"])[:50]}


def admin_do(st: Store, what: str, item: str) -> None:
    if what == "run":
        r = st.get("runs", item)
        if r:
            st.update("runs", item, hidden=not r.get("hidden"))
    elif what == "feedback":
        st.update("feedback", item, open=False)
    elif what == "hide":
        u = st.get("users", item)
        if u and u.get("public"):
            st.update("users", item, public=u["public"] | {"hidden": not u["public"].get("hidden")})
    elif what == "block":
        u = st.get("users", item)
        if u and not u.get("admin"):
            st.update("users", item, blocked=not u.get("blocked"))
    elif what == "daily":
        st.delete("daily", item)
    else:
        raise Problem("err_form")

