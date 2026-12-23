"""LogKotwal: a practice ground and an honest test for security analysts, people and AI agents.
By Ibtidaa Tech.

The engine (cases, tools, scoring, benchmark) needs only Python. The OpenEnv server, the web
app and the MCP server are thin layers on top."""

import os
from pathlib import Path

APP_NAME = "LogKotwal"
APP_VERSION = "1.0.0"
REPO_URL = "https://github.com/khurramrashidd/LogKotwal"
OLD_REPO_URL = "https://github.com/khurramrashidd/hackathon-env"
DEFAULT_URL = "https://logkotwal.onrender.com"


def _app_url() -> str:
    """The public address. Render sets RENDER_EXTERNAL_URL for every service."""
    url = os.environ.get("LOGKOTWAL_APP_URL", "").strip() or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    return (url or DEFAULT_URL).rstrip("/")


APP_URL = _app_url()
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
STATIC = ROOT / "static"
CHECKED = "23 December 2026"  # the day the reporting rules and technique numbers were last checked
AUTHOR = "Khurram Rashid"
COMPANY = {
    "name": "Ibtidaa Tech",
    "tagline": "From Beginning to Impact",
    "website": "https://ibtidaatech.com",
    "email": "ibtidaatech@gmail.com",
    "linkedin": "https://www.linkedin.com/company/ibtidaatech/",
    "youtube": "https://www.youtube.com/@IbtidaaTech",
}
SISTER_APPS = {
    "FactDost": "https://factdost.streamlit.app",
    "InternChance": "https://internchance.onrender.com",
    "PadhaiDost": "https://four-learningversity.onrender.com",
}
