"""The made-up world a case happens in: organisations, people, addresses and log lines.

Every address is from the ranges reserved for documentation (RFC 5737, RFC 3849) or private use,
so no real computer or person can be pointed at. All organisations and people are invented."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
BROWSERS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/142.0", "Mozilla/5.0 (Linux; Android 15; SM-A556E) Chrome/142.0 Mobile", "Mozilla/5.0 (iPhone; CPU iPhone OS 19_1) Safari/605.1",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) Safari/605.1", "Mozilla/5.0 (X11; Ubuntu; Linux x86_64) Firefox/145.0", "Mozilla/5.0 (Linux; Android 14; Redmi Note 13) Chrome/141.0 Mobile")
SCRIPTS = ("python-requests/2.32", "Go-http-client/2.0", "curl/8.9", "okhttp/4.12", "axios/1.7")
FIRST = ("asha", "imran", "meera", "rahul", "zoya", "kabir", "nisha", "farhan", "divya", "arjun", "sana", "vikram", "priya", "yusuf", "anita", "rohan", "fatima", "deepak", "kavya", "salman", "neha", "tarun", "hina", "manoj",
         "ritu", "aamir", "pooja", "sameer", "lata", "omar", "sneha", "ajay", "rukhsar", "gaurav", "isha", "nadeem", "swati", "harsh", "mariam", "suresh")


@dataclass(frozen=True)
class Org:
    key: str
    name: str
    what: str
    login: str
    pages: tuple[str, ...]
    records: str  # path of one person's record, with {n}
    export: str
    search: str
    download: str
    record_word: str
    staff_role: str  # may open many records
    other_role: str  # should not
    rush: str  # genuine traffic peak


ORGS = (
    Org("upi", "PaisaPath (made-up)", "a UPI payments app", "/api/v2/login", ("/home", "/api/v2/balance", "/api/v2/pay", "/offers", "/help"), "/api/v2/customers/{n}", "/admin/export/transactions.csv", "/help/search?q=",
        "/statements/download?file=", "customer", "fraud desk officer", "marketing executive", "Salary day and a Diwali cashback offer are bringing a rush of genuine payments."),
    Org("college", "Gyanodaya College (made-up)", "a college portal", "/portal/login", ("/portal/home", "/portal/timetable", "/portal/results", "/library", "/notices"), "/portal/students/{n}", "/portal/admin/export/marks.xlsx", "/library/search?q=",
        "/notes/download?file=", "student", "examination clerk", "library assistant", "Semester results are out today, so thousands of students are logging in at once."),
    Org("hospital", "NeelKamal Hospital (made-up)", "a hospital records system", "/ehr/login", ("/ehr/home", "/ehr/appointments", "/ehr/lab", "/pharmacy", "/contact"), "/ehr/patients/{n}", "/ehr/reports/export.zip", "/pharmacy/search?q=",
        "/ehr/files?name=", "patient", "night ward nurse", "billing clerk", "A free health camp has doubled today's appointments."),
    Org("shop", "BazaarBox (made-up)", "an online shop", "/account/login", ("/", "/cart", "/orders", "/product/earbuds", "/product/kurta"), "/api/orders/{n}", "/seller/export/customers.csv", "/search?q=",
        "/invoice?file=", "customer order", "support agent", "warehouse picker", "The Diwali sale started an hour ago and shoppers are flooding in."),
    Org("ai", "BhashaVani AI (made-up)", "a language AI service with a paid API", "/console/login", ("/console", "/v1/usage", "/docs", "/pricing", "/console/keys"), "/console/accounts/{n}", "/console/export/usage.csv", "/docs/search?q=",
        "/docs/raw?file=", "customer account", "account manager", "content writer", "A popular app that uses the API went viral this morning."),
)


@dataclass(slots=True)
class Line:
    ts: float
    src: str
    ip: str
    user: str
    method: str
    path: str
    status: int
    size: int
    ua: str
    msg: str = ""
    actor: str = ""  # hidden: who made it
    bad: bool = False  # hidden: counts as evidence
    id: str = ""

    def when(self) -> str:
        return datetime.fromtimestamp(self.ts, IST).strftime("%Y-%m-%d %H:%M:%S")

    def public(self) -> dict:
        return {"id": self.id, "time": self.when(), "source": self.src, "ip": self.ip, "user": self.user or "-", "method": self.method, "path": self.path, "status": self.status, "bytes": self.size,
                "agent": self.ua, "note": self.msg}

    def text(self) -> str:
        return f"{self.id} {self.when()} [{self.src}] {self.ip} user={self.user or '-'} \"{self.method} {self.path}\" {self.status} {self.size}B ua=\"{self.ua}\"" + (f" {self.msg}" if self.msg else "")


@dataclass
class Actor:
    """Someone in the logs. `note` is the hidden truth for the replay; ip_info and user_info are what a lookup shows."""

    name: str
    kind: str  # normal / look-alike name / attack kind
    ips: list[str]
    user: str = ""
    guilty: bool = False
    note: str = ""
    cost: float = 0.10  # score lost when this innocent actor is blocked
    by_user: bool = False  # the culprit is the account, not the address
    ua: str = ""
    sid: str = ""
    n: int = 0
    keys: dict[str, str] = field(default_factory=dict)


@dataclass
class World:
    rng: random.Random
    org: Org
    start: float
    hours: float
    lines: list[Line] = field(default_factory=list)
    actors: list[Actor] = field(default_factory=list)
    ip_info: dict[str, dict] = field(default_factory=dict)
    user_info: dict[str, dict] = field(default_factory=dict)
    calendar: list[str] = field(default_factory=list)
    _ips: list[str] = field(default_factory=list)
    _names: set[str] = field(default_factory=set)

    @property
    def end(self) -> float:
        return self.start + self.hours * 3600

    # -------------------------------------------------------------- people and addresses
    def ip(self, where: str = "", org: str = "", country: str = "IN", seen: int | None = None, note: str = "") -> str:
        """A fresh public address. `where` is what a lookup calls it."""
        if not self._ips:
            pool = [f"{net}.{n}" for net in ("203.0.113", "198.51.100", "192.0.2") for n in range(1, 255)]
            self.rng.shuffle(pool)
            self._ips = pool
        a = self._ips.pop()
        where = where or self.rng.choices(("home broadband", "mobile network", "hosting provider", "office network"), (50, 38, 5, 7))[0]
        names = {"home broadband": ("Lotus Broadband", "CityFibre Home", "Narmada Net"), "mobile network": ("Tara Mobile", "Swift4G", "Pragati Mobile"), "hosting provider": ("CloudGaon Hosting", "NimbusStack", "ServerHaat"),
                 "office network": ("Shakti Business Park", "Metro Office Link")}
        self.ip_info[a] = {"type": where, "network": org or self.rng.choice(names.get(where, ("Unlisted network",))), "country": country, "first_seen_days_ago": self.rng.choice((0, 0, 1, 3, 12, 40, 90, 200)) if seen is None else seen, "note": note}
        return a

    def internal(self, note: str = "") -> str:
        while True:
            a = f"10.{self.rng.randint(0, 9)}.{self.rng.randint(0, 40)}.{self.rng.randint(2, 250)}"
            if a not in self.ip_info:
                self.ip_info[a] = {"type": "internal", "network": self.org.name.split(" (")[0], "country": "IN", "first_seen_days_ago": self.rng.randint(60, 400), "note": note}
                return a

    def person(self, role: str = "customer", hours: str = "07:00-23:00", mfa: bool | None = None, note: str = "") -> str:
        while True:
            u = f"{self.rng.choice(FIRST)}{self.rng.randint(10, 999)}"
            if u not in self._names:
                self._names.add(u)
                self.user_info[u] = {"role": role, "usual_hours": hours, "usual_country": "IN", "mfa": self.rng.random() < 0.55 if mfa is None else mfa, "note": note}
                return u

    def service(self, name: str, role: str, note: str = "") -> str:
        u = f"{name}-{self.rng.randint(10, 99)}"
        self.user_info[u] = {"role": role, "usual_hours": "all day", "usual_country": "IN", "mfa": False, "note": note}
        return u

    def browser(self) -> str:
        return self.rng.choice(BROWSERS)

    # -------------------------------------------------------------- writing lines
    def log(self, ts: float, actor: Actor, ip: str, user: str, path: str, status: int = 200, size: int | None = None, method: str = "GET", src: str = "web", ua: str = "", msg: str = "", bad: bool = False) -> None:
        self.lines.append(Line(min(max(ts, self.start), self.end - 1) + self.rng.random() * 0.9, src, ip, user, method, path, status, self.rng.randint(400, 9000) if size is None else size, ua, msg, actor.name, bad))

    def login(self, ts: float, actor: Actor, ip: str, user: str, ok: bool, ua: str, msg: str = "", bad: bool = False) -> None:
        self.log(ts, actor, ip, user, self.org.login, 200 if ok else 401, self.rng.randint(180, 420), "POST", "auth", ua, msg or ("login ok" if ok else "wrong password"), bad)

    def moment(self, a: float = 0.0, b: float = 1.0) -> float:
        return self.start + (a + self.rng.random() * (b - a)) * self.hours * 3600

    def spread(self, n: int, a: float, b: float, jitter: float = 0.35) -> list[float]:
        """n times between two points of the window, roughly evenly spaced."""
        gap = (b - a) * self.hours * 3600 / max(n, 1)
        return [self.start + a * self.hours * 3600 + gap * (i + 0.5 + self.rng.uniform(-jitter, jitter)) for i in range(n)]

    def record(self) -> str:
        return self.org.records.format(n=self.rng.randint(10000, 99999))

    def add(self, actor: Actor) -> Actor:
        self.actors.append(actor)
        return actor
