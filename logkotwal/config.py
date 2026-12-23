"""Settings, all from environment variables (Render: Environment tab). Every variable is
optional. With none set, LogKotwal runs on SQLite, the AI starts with a free no-key
service, and sign-in is off. GEMINI_API_KEY, GEMINI_API_KEY_2 and GEMINI_API_KEY_3 are tried
one after another."""

from __future__ import annotations

import base64
import json
import os

from . import ROOT


def get_secret(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def _int(name: str, default: int) -> int:
    try:
        return int(get_secret(name, str(default)))
    except ValueError:
        return default


def _flag(name: str) -> bool:
    return get_secret(name).lower() in ("1", "true", "yes", "on")


def ai_offline() -> bool:
    """LOGKOTWAL_AI_OFFLINE=1 skips every AI service (built-in answers only). The tests set it."""
    return _flag("LOGKOTWAL_AI_OFFLINE")


def net_offline() -> bool:
    """LOGKOTWAL_NET_OFFLINE=1 skips the breach and exploited-bug feeds. The tests set it."""
    return _flag("LOGKOTWAL_NET_OFFLINE")


def dev_login() -> bool:
    """LOGKOTWAL_DEV_LOGIN=1 allows a test sign-in on your own computer. Ignored on Render."""
    return _flag("LOGKOTWAL_DEV_LOGIN") and not get_secret("RENDER")


# ------------------------------------------------------------------ AI keys (all optional, free tiers)
def pollinations_key() -> str:
    return get_secret("POLLINATIONS_API_KEY")


def cloudflare() -> tuple[str, str]:
    return get_secret("CLOUDFLARE_ACCOUNT_ID"), get_secret("CLOUDFLARE_API_TOKEN")


def groq_key() -> str:
    return get_secret("GROQ_API_KEY")


def gemini_keys() -> list[str]:
    keys = [get_secret(n) for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3")]
    return list(dict.fromkeys(k for k in keys if k))


def openrouter_key() -> str:
    return get_secret("OPENROUTER_API_KEY")


GEMINI_MODEL = lambda: get_secret("GEMINI_MODEL", "gemini-3.6-flash")  # noqa: E731
GROQ_MODEL = lambda: get_secret("GROQ_MODEL", "openai/gpt-oss-20b")  # noqa: E731
CF_TEXT_MODEL = lambda: get_secret("CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct-fp8")  # noqa: E731
POLLINATIONS_MODEL = lambda: get_secret("POLLINATIONS_TEXT_MODEL", "openai")  # noqa: E731
OPENROUTER_MODEL = lambda: get_secret("OPENROUTER_MODEL", "openrouter/free")  # noqa: E731
POLLINATIONS_GAP_KEYLESS = 15.5
POLLINATIONS_GAP_KEY = 1.0
POLLINATIONS_MAX_WAIT = _int("LOGKOTWAL_POLLINATIONS_MAX_WAIT", 20)

# ------------------------------------------------------------------ limits per visitor per hour
LIMITS = {
    "ai": _int("LOGKOTWAL_AI_PER_HOUR", 30),
    "duel": _int("LOGKOTWAL_DUELS_PER_HOUR", 4),  # AI opponents (up to 10 AI calls each)
    "start": _int("LOGKOTWAL_CASES_PER_HOUR", 80),
    "act": _int("LOGKOTWAL_ACTIONS_PER_HOUR", 3000),
    "rule": _int("LOGKOTWAL_RULES_PER_HOUR", 60),
    "pdf": _int("LOGKOTWAL_PDF_PER_HOUR", 30),
    "login": _int("LOGKOTWAL_LOGIN_PER_HOUR", 20),
    "post": _int("LOGKOTWAL_POSTS_PER_HOUR", 20),  # feedback, rooms, certificates
    "run": _int("LOGKOTWAL_AGENT_RUNS_PER_HOUR", 3),
    "data": _int("LOGKOTWAL_DATASETS_PER_HOUR", 6),
    "reset": _int("LOGKOTWAL_OPENENV_PER_HOUR", 600),  # OpenEnv sessions and calls from one address
}
CLOUD_TEXT_PER_DAY = _int("LOGKOTWAL_CLOUD_TEXT_PER_DAY", 600)
MAX_GAMES = _int("LOGKOTWAL_MAX_GAMES", 120)  # cases kept in memory at the same time
RUN_CASES = _int("LOGKOTWAL_RUN_CASES", 40)  # hidden cases in one leaderboard run

# ------------------------------------------------------------------ storage
DB_PATH = get_secret("LOGKOTWAL_DB", str(ROOT / "instance" / "logkotwal.db"))
FIRESTORE_APP = get_secret("LOGKOTWAL_FIRESTORE_APP", "logkotwal")  # folder inside apps/


def _json_env(name: str) -> dict | None:
    raw = get_secret(name)
    if not raw:
        return None
    try:
        if not raw.lstrip().startswith("{"):
            raw = base64.b64decode(raw).decode("utf-8")
        return json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return None


def firebase_service_account() -> dict | None:
    data = _json_env("FIREBASE_SERVICE_ACCOUNT")
    return data if data and data.get("type") == "service_account" else None


def firebase_web_config() -> dict | None:
    data = _json_env("FIREBASE_WEB_CONFIG")
    return data if data and data.get("apiKey") and data.get("projectId") else None


def admin_emails() -> set[str]:
    raw = get_secret("LOGKOTWAL_ADMIN_EMAILS", "khurramrashid0786@gmail.com")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def secret_key_env() -> str:
    return get_secret("SECRET_KEY")
