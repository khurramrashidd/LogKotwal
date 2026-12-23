"""LogKotwal as an OpenEnv environment.

    env = LogKotwalEnvironment()
    first = env.reset(seed=7, level="hard")
    step = env.step(AnalystAction(tool="count", by="ip", status="401"))

The reward is 0 until the verdict, then the score from 0 to 1. The state never holds the answer."""

from __future__ import annotations

import random
import secrets
from typing import Any

from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import ConcurrencyConfig, EnvironmentMetadata

from . import APP_VERSION, AUTHOR, REPO_URL
from .agents import SYSTEM, compact
from .case import LEVELS, Settings
from .episode import MAX_STEPS, Episode, replay
from .models import AnalystAction, AnalystObservation, AnalystState

OPTIONS = ("level", "kind", "family", "org", "rush", "traps", "adaptive", "stealth", "noise", "volume")


class LogKotwalEnvironment(Environment[AnalystAction, AnalystObservation, AnalystState]):
    SUPPORTS_CONCURRENT_SESSIONS = True

    def __init__(self) -> None:
        super().__init__()
        self._ep: Episode | None = None
        self._id = ""

    def reset(self, seed: int | None = None, episode_id: str | None = None, **kwargs: Any) -> AnalystObservation:
        unknown = set(kwargs) - {*OPTIONS, "max_steps"}
        if unknown:
            raise ValueError(f"Unknown reset options: {', '.join(sorted(unknown))}. Options: {', '.join(OPTIONS)}, max_steps.")
        seed = random.SystemRandom().randrange(1 << 31) if seed is None else int(seed)
        opts = {k: v for k, v in kwargs.items() if k in OPTIONS and v is not None}
        if "level" not in opts:
            opts["level"] = sorted(LEVELS)[seed % len(LEVELS)]
        self._ep = Episode.start(Settings(seed=seed, **opts), min(60, max(5, int(kwargs.get("max_steps") or MAX_STEPS))))
        self._id = episode_id or secrets.token_hex(8)
        out = self._ep.act("brief", {})
        return AnalystObservation(answer={**out, "instructions": SYSTEM}, text=compact(out["brief"]), steps_left=self._ep.steps_left, reward=0.0, done=False)

    def step(self, action: AnalystAction, timeout_s: float | None = None, **kwargs: Any) -> AnalystObservation:
        if self._ep is None:
            raise RuntimeError("Call reset first.")
        ep = self._ep
        was_done = ep.done
        out = ep.act(action.tool, action.args())
        meta: dict[str, Any] = {}
        if ep.done and not was_done:
            out = {**out, "result": ep.result}
            meta = {"replay": replay(ep)}
        return AnalystObservation(ok=out["ok"], answer=out, text=compact(out), steps_left=ep.steps_left, reward=ep.result["score"] if ep.done and not was_done else 0.0, done=ep.done, metadata=meta)

    @property
    def state(self) -> AnalystState:
        if self._ep is None:
            return AnalystState(episode_id=None, step_count=0)
        ep = self._ep
        return AnalystState(episode_id=self._id, step_count=ep.steps, settings=ep.case.settings.public(), steps_left=ep.steps_left, blocked=list(ep.blocked), finished=ep.done)

    def get_metadata(self) -> EnvironmentMetadata:
        return EnvironmentMetadata(name="LogKotwal", description="Investigate made-up server logs with search and lookup tools, name the attacker, cite evidence and avoid blocking innocent people.", version=APP_VERSION, author=AUTHOR, documentation_url=REPO_URL)


def build_app(max_sessions: int = 8):
    """The FastAPI app with the standard OpenEnv addresses: /reset, /step, /state, /schema, /ws, /health, /docs."""
    from openenv.core.env_server.http_server import create_app

    limits = ConcurrencyConfig(max_concurrent_envs=max_sessions, session_timeout=900)  # an idle session ends after 15 minutes
    return create_app(LogKotwalEnvironment, AnalystAction, AnalystObservation, env_name="logkotwal", concurrency_config=limits, state_cls=AnalystState)
