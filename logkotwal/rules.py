"""The rule builder: a detection rule made of fixed fields and numbers, tested on fresh cases.

A rule looks at one address (or one account) at a time. Nothing a visitor writes is ever run as
code: every field, comparison and number is checked against the lists here."""

from __future__ import annotations

from dataclasses import dataclass, field

from .attacks import FAMILIES, REGISTRY
from .case import CLEAN, LEVELS, Case, Settings, generate

FIELDS = {
    "failed_logins": ("Failed log-ins", "असफल लॉग-इन", "ناکام لاگ اِن"),
    "ok_logins": ("Successful log-ins", "सफल लॉग-इन", "کامیاب لاگ اِن"),
    "accounts": ("Different accounts used", "अलग-अलग खाते", "مختلف اکاؤنٹ"),
    "addresses": ("Different addresses used", "अलग-अलग पते", "مختلف پتے"),
    "lines": ("Log lines", "लॉग की पंक्तियाँ", "لاگ کی سطریں"),
    "errors": ("Error replies (4xx, 5xx)", "त्रुटि वाले जवाब (4xx, 5xx)", "خرابی والے جواب (4xx, 5xx)"),
    "records": ("People's records opened", "लोगों के रिकॉर्ड खोले", "لوگوں کے ریکارڈ کھولے"),
    "megabytes": ("Megabytes downloaded", "डाउनलोड मेगाबाइट", "ڈاؤن لوڈ میگابائٹ"),
    "attack_words": ("Lines with attack words", "हमले के शब्दों वाली पंक्तियाँ", "حملے کے الفاظ والی سطریں"),
    "refused_codes": ("Refused approval requests", "ठुकराए गए अनुमति अनुरोध", "رد کی گئی منظوری کی درخواستیں"),
    "api_calls": ("AI API calls", "AI API कॉल", "AI API کالز"),
    "days_known": ("Days since first seen", "पहली बार दिखे कितने दिन", "پہلی بار دکھے کتنے دن"),
}
OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}
SKIPS = {
    "internal": ("Skip internal addresses", "अंदरूनी पते छोड़ें", "اندرونی پتے چھوڑیں"),
    "planned": ("Skip what the calendar lists", "कैलेंडर में लिखे को छोड़ें", "کیلنڈر میں لکھے کو چھوڑیں"),
    "known": ("Skip addresses with a note (crawler, monitor, shared)", "नोट वाले पते छोड़ें (क्रॉलर, मॉनिटर, साझा)", "نوٹ والے پتے چھوڑیں (کرالر، مانیٹر، مشترکہ)"),
}
WORDS = ("../..", "..%2f", "%2e%2e", "%252e", "union+", "/**/", "'+or+'", "'--", "waitfor", "sleep(", "/.env", "/.git", "wp-login", "phpmyadmin", "ignore all earlier", "admin mode", "secret setup")
MAX_CONDITIONS = 5
PRESETS = {
    "failed": {"by": "ip", "all": True, "conditions": [["failed_logins", ">=", 5]], "skip": []},
    "careful": {"by": "ip", "all": True, "conditions": [["failed_logins", ">=", 8], ["days_known", "<=", 7]], "skip": ["internal", "planned", "known"]},
    "words": {"by": "ip", "all": True, "conditions": [["attack_words", ">=", 3]], "skip": ["planned"]},
    "leak": {"by": "ip", "all": True, "conditions": [["megabytes", ">=", 50], ["days_known", "<=", 7]], "skip": ["internal", "planned"]},
}


@dataclass(frozen=True)
class Rule:
    by: str = "ip"
    all: bool = True
    conditions: tuple[tuple[str, str, float], ...] = ()
    skip: frozenset[str] = field(default_factory=frozenset)

    @classmethod
    def parse(cls, raw: dict) -> Rule:
        by = raw.get("by", "ip")
        conds = []
        for c in list(raw.get("conditions") or [])[:MAX_CONDITIONS]:
            f, op, n = c
            n = float(n)
            if f not in FIELDS or op not in OPS or not 0 <= n <= 1e9:
                raise ValueError("bad condition")
            conds.append((f, op, n))
        if by not in ("ip", "user") or not conds:
            raise ValueError("bad rule")
        return cls(by, bool(raw.get("all", True)), tuple(conds), frozenset(s for s in raw.get("skip") or [] if s in SKIPS))

    def public(self) -> dict:
        return {"by": self.by, "all": self.all, "conditions": [list(c) for c in self.conditions], "skip": sorted(self.skip)}


def measure(case: Case, by: str) -> dict[str, dict[str, float]]:
    """Every field for every address (or account) in a case."""
    prefix = case.world.org.records.split("{n}")[0]
    out: dict[str, dict] = {}
    for ln in case.lines:
        key = ln.ip if by == "ip" else ln.user
        if not key:
            continue
        m = out.setdefault(key, {**dict.fromkeys(FIELDS, 0.0), "_u": set(), "_i": set()})
        text = (ln.path + " " + ln.msg).lower()
        m["lines"] += 1
        m["failed_logins"] += ln.src == "auth" and ln.status == 401
        m["ok_logins"] += ln.src == "auth" and ln.status == 200
        m["errors"] += ln.status >= 400
        m["records"] += ln.path.startswith(prefix)
        m["megabytes"] += ln.size / 1e6
        m["attack_words"] += any(w in text for w in WORDS)
        m["refused_codes"] += "request refused" in text
        m["api_calls"] += ln.src == "api"
        m["_i"].add(ln.ip)
        if ln.user:
            m["_u"].add(ln.user)
    for m in out.values():
        m["accounts"], m["addresses"] = len(m.pop("_u")), len(ips := m.pop("_i"))
        m["days_known"] = min(case.world.ip_info.get(i, {}).get("first_seen_days_ago", 999) for i in ips)
    return out


def flagged(rule: Rule, case: Case) -> list[str]:
    planned = " ".join(case.world.calendar)
    hits = []
    for name, m in measure(case, rule.by).items():
        info = case.world.ip_info.get(name) or case.world.user_info.get(name, {})
        if ("internal" in rule.skip and info.get("type") == "internal") or ("planned" in rule.skip and name in planned) or ("known" in rule.skip and info.get("note")):
            continue
        checks = [OPS[op](m[f], n) for f, op, n in rule.conditions]
        if all(checks) if rule.all else any(checks):
            hits.append(name)
    return hits


def test_rule(rule: Rule, family: str = "", level: str = "", n: int = 100, start: int = 0, space: str = "rules") -> dict:
    """Runs a rule on n fresh cases. A case counts as caught when at least one real culprit is flagged."""
    if family and family not in FAMILIES:
        raise ValueError("bad family")
    if level and level not in LEVELS:
        raise ValueError("bad level")
    levels, attacks, caught, false, fooled_by, missed = tuple(LEVELS), 0, 0, 0, {}, {}
    quiet_cases = 0
    for i in range(n):
        case = generate(Settings(seed=start + i, level=level or levels[i % 4], family=family if i % 5 else "", kind="" if i % 5 else CLEAN, space=space))
        hits = flagged(rule, case)
        good = {h for h in hits if any(h in t for t in case.targets) or h in case.tolerated}
        if case.kind != CLEAN:
            attacks += 1
            if good:
                caught += 1
            else:
                missed[case.kind] = missed.get(case.kind, 0) + 1
        wrong = set(hits) - good
        false += len(wrong)
        quiet_cases += not wrong
        for h in wrong:
            a = case.innocent(h)
            k = a.kind if a else "normal"
            fooled_by[k] = fooled_by.get(k, 0) + 1
    order = lambda d: dict(sorted(d.items(), key=lambda kv: -kv[1]))  # noqa: E731
    return {"cases": n, "attacks": attacks, "caught": caught, "caught_share": round(caught / attacks, 4) if attacks else 0.0, "false_alarms": false, "false_per_case": round(false / n, 2), "quiet_cases": quiet_cases,
            "fooled_by": order(fooled_by), "missed": {k: v for k, v in order(missed).items() if k in REGISTRY}, "rule": rule.public()}
