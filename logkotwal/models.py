"""OpenEnv data types. Every field of an action except `tool` is optional."""

from __future__ import annotations

from typing import Any, Literal

from openenv.core.env_server.types import Action, Observation, State
from pydantic import Field


class AnalystAction(Action):
    tool: Literal["brief", "search", "count", "lookup_ip", "lookup_user", "calendar", "block", "verdict"] = Field(description="Which tool to use. 'verdict' ends the case.")
    text: str = Field("", max_length=120, description="search/count: words that a line must contain")
    ip: str = Field("", max_length=60, description="search/count filter, or the address for lookup_ip")
    user: str = Field("", max_length=60, description="search/count filter, or the account for lookup_user")
    source: Literal["", "web", "auth", "app", "api"] = ""
    status: str = Field("", max_length=3, description="search/count: 401, or a group such as 4xx")
    after: str = Field("", max_length=5, description="search/count: from this time, such as 23:15")
    before: str = Field("", max_length=5, description="search/count: until this time")
    page: int = Field(1, ge=1, le=1000)
    by: str = Field("ip", max_length=10, description="count: ip, user, path, status, agent, source, hour or note")
    name: str = Field("", max_length=60, description="block: the address or account")
    kind: str = Field("", max_length=40, description="verdict: the attack kind, or none")
    names: list[str] = Field(default_factory=list, max_length=20, description="verdict: all attacking addresses, or the insider's account")
    evidence: list[str] = Field(default_factory=list, max_length=12, description="verdict: line numbers such as L0042")
    confidence: float = Field(0.7, ge=0, le=1)
    reason: str = Field("", max_length=600)

    def args(self) -> dict[str, Any]:
        return self.model_dump(exclude={"tool", "metadata"})


class AnalystObservation(Observation):
    ok: bool = True
    answer: dict[str, Any] = Field(default_factory=dict, description="What the tool returned")
    text: str = Field("", description="The same answer as compact text, ready for a language model")
    steps_left: int = 0


class AnalystState(State):
    settings: dict[str, Any] = Field(default_factory=dict)
    steps_left: int = 0
    blocked: list[str] = Field(default_factory=list)
    finished: bool = False
