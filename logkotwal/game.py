"""Cases being played on the website and by submitted agents. They live in memory only: when the
free server restarts, an unfinished case is gone, but finished results are in the store."""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field

from . import bench, config
from .case import LEVELS, Settings
from .episode import Episode, replay

HOUR = 3600


@dataclass
class Game:
    id: str
    owner: str  # visitor cookie id or account id
    mode: str  # practice / ranked / daily / room / lesson / story / exam
    ep: Episode
    ref: str = ""  # room code, exam id, lesson or story key, or the daily date
    index: int = 0  # position inside a room or exam
    touched: float = field(default_factory=time.time)
    saved: bool = False
    duel: list[dict] | None = None
    ai: dict | None = None
    hints: int = 0


@dataclass
class Series:
    """A fixed list of cases for one certificate exam."""

    id: str
    owner: str
    cases: list[Settings]
    results: list[dict] = field(default_factory=list)
    touched: float = field(default_factory=time.time)
    cert: str = ""


@dataclass
class AgentRun:
    """A submitted agent. It plays hidden cases here and the server marks them."""

    id: str
    token: str
    name: str
    model: str
    url: str
    trained_on: str
    cases: list[Settings]
    owner: str
    rows: list[dict] = field(default_factory=list)
    ep: Episode | None = None
    touched: float = field(default_factory=time.time)
    lock: threading.Lock = field(default_factory=threading.Lock)


class Arcade:
    """All running games, with a size limit so that the free server's memory is never used up."""

    def __init__(self, secret: str, clock=time.time):
        self.space = "hidden-" + secret
        self._clock = clock
        self._lock = threading.RLock()
        self.games: dict[str, Game] = {}
        self.exams: dict[str, Series] = {}
        self.runs: dict[str, AgentRun] = {}
        self.dropped: list[Game] = []

    def seed(self) -> int:
        return secrets.randbelow(1 << 40)

    def hidden(self, **kw) -> Settings:
        """A case nobody can rebuild at home: the secret is part of the seed."""
        return Settings(seed=kw.pop("seed", None) or self.seed(), space=self.space, **kw)

    def _tidy(self) -> None:
        now = self._clock()
        for d, ttl in ((self.exams, 6 * HOUR), (self.runs, 6 * HOUR)):
            for k in [k for k, v in d.items() if now - v.touched > ttl]:
                del d[k]
        old = [k for k, g in self.games.items() if now - g.touched > 4 * HOUR]
        extra = len(self.games) - len(old) - config.MAX_GAMES + 1
        if extra > 0:  # finished ones first, then the longest untouched
            rest = sorted((g for k, g in self.games.items() if k not in old), key=lambda g: (not g.ep.done, g.touched))
            old += [g.id for g in rest[:extra]]
        for k in old:
            self.dropped.append(self.games.pop(k))
        del self.dropped[:-50]

    def open(self, owner: str, mode: str, settings: Settings, ref: str = "", index: int = 0) -> Game:
        g = Game(secrets.token_urlsafe(9), owner, mode, Episode.start(settings), ref, index)
        with self._lock:
            self._tidy()
            self.games[g.id] = g
        return g

    def get(self, gid: str, owner: str) -> Game | None:
        g = self.games.get(gid)
        if g is None or g.owner != owner:
            return None
        g.touched = self._clock()
        return g

    def unfinished(self, owner: str, mode: str) -> list[Game]:
        with self._lock:
            return [g for g in self.games.values() if g.owner == owner and g.mode == mode and not g.ep.done]

    # ------------------------------------------------------------------ certificate exam: 6 hidden cases
    def exam(self, owner: str) -> Series:
        levels = ("medium", "medium", "hard", "medium", "hard", "expert")
        fams = ["login", "web", "data", "ai", "", ""]
        secrets.SystemRandom().shuffle(fams)
        s = Series(secrets.token_urlsafe(9), owner, [self.hidden(level=lv, family=f) for lv, f in zip(levels, fams, strict=True)])
        with self._lock:
            self._tidy()
            self.exams[s.id] = s
        return s

    # ------------------------------------------------------------------ submitted agents
    def start_run(self, owner: str, name: str, model: str, url: str, trained_on: str, n: int | None = None) -> AgentRun:
        levels = tuple(LEVELS)
        n = n or config.RUN_CASES
        cases = [self.hidden(level=levels[i % 4]) for i in range(n)]
        r = AgentRun(secrets.token_hex(6), secrets.token_urlsafe(24), name, model, url, trained_on, cases, owner)
        with self._lock:
            self._tidy()
            if len(self.runs) >= 12:
                oldest = min(self.runs.values(), key=lambda x: x.touched)
                if self._clock() - oldest.touched < 600:
                    raise RuntimeError("busy")
                del self.runs[oldest.id]
            self.runs[r.id] = r
        return r

    def run_act(self, r: AgentRun, tool: str, args: dict) -> dict:
        """One tool call of a submitted agent. When a case ends, the next one starts. The marks stay
        hidden until the whole run is finished, so an agent cannot tune itself on the way."""
        with r.lock:
            r.touched = self._clock()
            if len(r.rows) >= len(r.cases):
                return {"ok": False, "error": "This run is finished.", "run_done": True}
            if r.ep is None:
                r.ep = Episode.start(r.cases[len(r.rows)])
            out = r.ep.act(tool, args)
            out.pop("result", None)
            info = {"case": len(r.rows) + 1, "cases": len(r.cases)}
            if r.ep.done:
                r.rows.append(bench.row(r.ep))
                r.ep = None
            return {**out, **info, "case_done": out["done"], "run_done": len(r.rows) >= len(r.cases)}


def answer(g: Game) -> dict:
    return replay(g.ep)
