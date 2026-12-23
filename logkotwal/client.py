"""Client for a running LogKotwal environment.

    from logkotwal.client import LogKotwalEnv
    from logkotwal.models import AnalystAction

    with LogKotwalEnv(base_url="http://localhost:8000").sync() as env:
        first = env.reset(seed=7, level="hard")
        step = env.step(AnalystAction(tool="count", by="ip", status="401"))
"""

from __future__ import annotations

from typing import Any

from openenv.core.client_types import StepResult
from openenv.core.env_client import EnvClient

from .models import AnalystAction, AnalystObservation, AnalystState


class LogKotwalEnv(EnvClient[AnalystAction, AnalystObservation, AnalystState]):
    def _step_payload(self, action: AnalystAction) -> dict[str, Any]:
        return action.model_dump(exclude_defaults=True) | {"tool": action.tool}

    def _parse_result(self, payload: dict[str, Any]) -> StepResult[AnalystObservation]:
        data = {**payload.get("observation", {}), "done": payload.get("done", False), "reward": payload.get("reward")}
        return StepResult(observation=AnalystObservation(**data), reward=payload.get("reward"), done=payload.get("done", False))

    def _parse_state(self, payload: dict[str, Any]) -> AnalystState:
        return AnalystState(**payload)
