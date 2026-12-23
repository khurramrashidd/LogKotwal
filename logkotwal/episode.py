"""Playing a case: the tools an analyst (a person or an AI) can use, and the rules of the game."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from .attacks import FAMILIES, REGISTRY
from .case import CLEAN, Case, Settings, generate

TOOLS = ("brief", "search", "count", "lookup_ip", "lookup_user", "calendar", "block", "verdict")
FREE = ("brief", "verdict")  # do not use up a step
MAX_STEPS = 30
PAGE = 25
FIELDS = ("time", "source", "ip", "user", "method", "path", "status", "agent", "note")
COUNT_BY = ("ip", "user", "path", "status", "agent", "source", "hour", "note")
MAX_NAMES = 20
MAX_EVIDENCE = 12


class Bad(ValueError):
    """A tool call that makes no sense. It is explained, and it costs a step."""


@dataclass
class Verdict:
    kind: str
    names: list[str]
    evidence: list[str]
    confidence: float
    reason: str = ""


@dataclass
class Episode:
    case: Case
    max_steps: int = MAX_STEPS
    steps: int = 0
    done: bool = False
    history: list[dict] = field(default_factory=list)
    blocked: list[str] = field(default_factory=list)
    harmed: dict[str, float] = field(default_factory=dict)  # innocent actors blocked during play
    returns: int = 0  # times the adaptive attacker came back
    verdict: Verdict | None = None
    result: dict | None = None

    @classmethod
    def start(cls, settings: Settings, max_steps: int = MAX_STEPS) -> Episode:
        return cls(generate(settings), max_steps)

    @property
    def steps_left(self) -> int:
        return max(0, self.max_steps - self.steps)

    def act(self, tool: str, args: dict | None = None) -> dict:
        """Runs one tool. Always returns {"ok": bool, ...}; never raises for bad input."""
        args = args or {}
        if self.done:
            return {"ok": False, "error": "This case is finished."}
        if tool not in TOOLS:
            tool_error = f"Unknown tool {str(tool)[:40]!r}. Tools: {', '.join(TOOLS)}."
            self._spend()
            return self._finish_if_out({"ok": False, "error": tool_error})
        try:
            out = getattr(self, "_" + tool)(args)
        except Bad as exc:
            out = {"ok": False, "error": str(exc)}
        else:
            out = {"ok": True, **out}
        if tool not in FREE or (tool == "verdict" and not out["ok"]):
            self._spend()
        self.history.append({"tool": tool, "args": {k: v for k, v in args.items() if v not in (None, "", [])}, "ok": out["ok"]})
        return self._finish_if_out(out)

    def _spend(self) -> None:
        self.steps += 1

    def _finish_if_out(self, out: dict) -> dict:
        if not self.done and self.steps_left == 0:
            self._close(None)
            out = {**out, "note": "No steps left. The case closed without a verdict."}
        return {**out, "steps_left": self.steps_left, "done": self.done}

    # ------------------------------------------------------------------ reading tools
    def _brief(self, a: dict) -> dict:
        return {"brief": self.case.brief(), "kinds": [*REGISTRY, CLEAN], "tools": list(TOOLS), "max_steps": self.max_steps, "blocked": self.blocked}

    def _match(self, a: dict) -> list:
        q, lines = str(a.get("text") or "").lower()[:120], self.case.lines
        ip, user, src, status = (str(a.get(k) or "").strip() for k in ("ip", "user", "source", "status"))
        after, before = str(a.get("after") or "")[-5:], str(a.get("before") or "")[-5:]
        if status and not re.fullmatch(r"\d{3}|[1-5]xx", status):
            raise Bad("status is a number such as 401, or a group such as 4xx.")
        for t in (after, before):
            if t and not re.fullmatch(r"\d\d:\d\d", t):
                raise Bad("after and before are times such as 23:15.")
        day0 = self.case.world.start

        def clock(t: str) -> float:  # HH:MM inside this case, also after midnight
            h0 = int(self._hhmm(day0)[:2]) * 60 + int(self._hhmm(day0)[3:])
            m = int(t[:2]) * 60 + int(t[3:])
            return day0 + ((m - h0) % 1440) * 60

        lo, hi = clock(after) if after else None, clock(before) if before else None
        out = []
        for ln in lines:
            if (ip and ln.ip != ip) or (user and ln.user != user) or (src and ln.src != src):
                continue
            if status and (str(ln.status)[0] != status[0] if status.endswith("xx") else str(ln.status) != status):
                continue
            if (lo and ln.ts < lo) or (hi and ln.ts > hi):
                continue
            if q and q not in ln.text().lower():
                continue
            out.append(ln)
        return out

    @staticmethod
    def _hhmm(ts: float) -> str:
        from datetime import datetime

        from .world import IST
        return datetime.fromtimestamp(ts, IST).strftime("%H:%M")

    def _search(self, a: dict) -> dict:
        found = self._match(a)
        try:
            page = max(1, int(a.get("page") or 1))
        except (TypeError, ValueError):
            raise Bad("page is a whole number.") from None
        part = found[(page - 1) * PAGE:page * PAGE]
        return {"total": len(found), "page": page, "pages": max(1, -(-len(found) // PAGE)), "lines": [x.public() for x in part]}

    def _count(self, a: dict) -> dict:
        by = str(a.get("by") or "ip")
        if by not in COUNT_BY:
            raise Bad("by is one of: " + ", ".join(COUNT_BY) + ".")
        get = {"ip": lambda x: x.ip, "user": lambda x: x.user or "-", "path": lambda x: x.path.split("?")[0], "status": lambda x: str(x.status), "agent": lambda x: x.ua, "source": lambda x: x.src, "hour": lambda x: x.when()[11:13] + ":00",
               "note": lambda x: x.msg.split(" sid=")[0] if not x.msg.startswith("tokens=") else "api call"}[by]
        found = self._match(a)
        groups: dict[str, list] = {}
        for ln in found:
            groups.setdefault(get(ln), []).append(ln)
        top = sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:15]
        return {"total": len(found), "groups": len(groups), "top": [{"value": k, "lines": len(v), "failed_logins": sum(x.src == "auth" and x.status == 401 for x in v), "users": len({x.user for x in v if x.user}), "bytes": sum(x.size for x in v),
                                                                  "errors": sum(x.status >= 400 for x in v)} for k, v in top]}

    def _lookup_ip(self, a: dict) -> dict:
        ip = str(a.get("ip") or "").strip()
        info = self.case.world.ip_info.get(ip)
        if not info or not any(x.ip == ip for x in self.case.lines):
            raise Bad("That address is not in these logs.")
        return {"ip": ip, **info, "lines_here": sum(x.ip == ip for x in self.case.lines)}

    def _lookup_user(self, a: dict) -> dict:
        user = str(a.get("user") or "").strip()
        if not user or not any(x.user == user for x in self.case.lines):
            raise Bad("That account is not in these logs.")
        info = self.case.world.user_info.get(user)
        return {"user": user, **(info or {"role": "no such account", "usual_hours": "-", "usual_country": "-", "mfa": False, "note": ""}), "lines_here": sum(x.user == user for x in self.case.lines)}

    def _calendar(self, a: dict) -> dict:
        return {"entries": list(self.case.world.calendar) or ["Nothing is planned."]}

    # ------------------------------------------------------------------ acting tools
    def _block(self, a: dict) -> dict:
        name = str(a.get("name") or a.get("ip") or a.get("user") or "").strip()
        if not any(name and name in (x.ip, x.user) for x in self.case.lines):
            raise Bad("Give an address or account from these logs.")
        if name in self.blocked:
            raise Bad("That is already blocked.")
        self.blocked.append(name)
        w, atk = self.case.world, self.case.attacker
        hurt = self.case.innocent(name)
        if hurt:
            self.harmed[hurt.name] = hurt.cost
        elif self.case.settings.adaptive and atk and not atk.by_user and name in atk.ips and self.returns < 2:
            rule = REGISTRY[self.case.kind]
            if rule.rotates:
                new = rule.more(w, 0.8, atk)
                if new:
                    self.returns += 1
                    atk.ips.append(new)
                    self._append_new()
                    return {"blocked": name, "message": "Blocked. New lines have arrived; watch for the attacker coming back."}
        return {"blocked": name, "message": "Blocked. New lines may arrive if the attacker comes back." if self.case.settings.adaptive else "Blocked."}

    def _append_new(self) -> None:
        """New lines go to the end with new numbers, so that numbers already cited stay true."""
        old = [x for x in self.case.lines if x.id]
        fresh = sorted((x for x in self.case.lines if not x.id), key=lambda x: x.ts)
        last = max(old[-1].ts, self.case.world.end) if old else self.case.world.end
        for i, ln in enumerate(fresh):
            ln.ts, ln.id = last + 5 + i * 7, f"L{len(old) + i + 1:04d}"
        self.case.world.lines[:] = old + fresh

    def _verdict(self, a: dict) -> dict:
        kind = str(a.get("kind") or "").strip().lower()
        if kind not in REGISTRY and kind != CLEAN:
            raise Bad("kind is one of: " + ", ".join([*REGISTRY, CLEAN]) + ".")
        names, ev = as_list(a.get("names")), [e.upper() for e in as_list(a.get("evidence"))]
        if kind == CLEAN and names:
            raise Bad("A clean case has no attacker. Leave names empty, or choose an attack kind.")
        if kind != CLEAN and not names:
            raise Bad("Name the attacking address or account.")
        if len(names) > MAX_NAMES or len(ev) > MAX_EVIDENCE:
            raise Bad(f"At most {MAX_NAMES} names and {MAX_EVIDENCE} evidence lines.")
        try:
            conf = float(a.get("confidence", 0.7))
        except (TypeError, ValueError):
            raise Bad("confidence is a number from 0 to 1.") from None
        if conf != conf:
            raise Bad("confidence is a number from 0 to 1.")
        conf = conf / 100 if 1 < conf <= 100 else conf
        self._close(Verdict(kind, names, ev, min(1.0, max(0.0, conf)), str(a.get("reason") or "")[:600]))
        return {"result": self.result}

    def _close(self, v: Verdict | None) -> None:
        from .score import score
        self.verdict, self.done = v, True
        self.result = score(self)


def as_list(v) -> list[str]:
    if v is None:
        return []
    items = re.split(r"[\s,;]+", v) if isinstance(v, str) else v if isinstance(v, (list, tuple, set)) else [v]
    return list(dict.fromkeys(str(x).strip() for x in items if str(x).strip()))


def replay(ep: Episode) -> dict:
    """The full answer, shown only after a case is finished."""
    c = ep.case
    rule = REGISTRY.get(c.kind)
    ids = Counter(x.actor for x in c.lines)
    people = [{"name": a.name, "kind": a.kind, "ips": a.ips, "user": a.user, "guilty": a.guilty, "note": a.note, "lines": ids[a.name]} for a in c.world.actors if a.guilty or a.kind != "normal" or (c.framed and c.framed in a.ips)]
    return {"kind": c.kind, "family": FAMILIES.get(c.family, ""), "title": rule.title if rule else "No attack", "technique": rule.technique if rule else "", "sign": rule.sign if rule else "Everything here was innocent. Saying so is a real skill.", "fix": rule.fix if rule else "",
            "culprits": [sorted(t) for t in c.targets], "evidence": sorted(c.evidence)[:60], "evidence_total": len(c.evidence), "people": sorted(people, key=lambda p: not p["guilty"]), "trap": c.trap, "framed": c.framed, "calendar": c.world.calendar}

