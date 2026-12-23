"""One chat function for every OpenAI-style service, for the command line benchmark and training."""

from __future__ import annotations

import os
import time
from collections.abc import Callable

import httpx

SERVICES = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-20b"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openrouter/free"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "gemini-3.6-flash"),
    "huggingface": ("https://router.huggingface.co/v1", "HF_TOKEN", "Qwen/Qwen2.5-7B-Instruct"),
    "cloudflare": ("https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1", "CLOUDFLARE_API_TOKEN", "@cf/meta/llama-3.1-8b-instruct-fp8"),
    "ollama": ("http://localhost:11434/v1", "", "qwen2.5:7b"),
}


class ChatError(Exception):
    pass


def make_chat(service: str = "", model: str = "", base_url: str = "", key_env: str = "", gap: float = 0.0, temperature: float = 0.0, transport=None, sleep=time.sleep, tries: int = 5) -> tuple[Callable[[list[dict]], str], str]:
    """Returns (chat, model name). `gap` is the least number of seconds between calls, for free plans."""
    url, env, default = SERVICES.get(service, ("", "", ""))
    url, env, model = base_url or url, key_env or env, model or default
    if not url or not model:
        raise ChatError("Give --service (" + ", ".join(SERVICES) + ") or --base-url and --model.")
    if "{CLOUDFLARE_ACCOUNT_ID}" in url:
        url = url.replace("{CLOUDFLARE_ACCOUNT_ID}", os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""))
    key = os.environ.get(env, "") if env else ""
    if env and not key:
        raise ChatError(f"Set the key first. On Windows CMD: set {env}=your-key")
    client = httpx.Client(timeout=120, transport=transport)
    last = [0.0]

    def chat(messages: list[dict]) -> str:
        error = ""
        for attempt in range(tries):
            wait = last[0] + gap - time.monotonic()
            if wait > 0:
                sleep(wait)
            last[0] = time.monotonic()
            try:
                r = client.post(url.rstrip("/") + "/chat/completions", headers={"Authorization": f"Bearer {key}"} if key else {}, json={"model": model, "messages": messages, "temperature": temperature, "max_tokens": 1500})
            except httpx.HTTPError as exc:
                error = str(exc) or type(exc).__name__
                sleep(2**attempt)
                continue
            if r.status_code == 429 or r.status_code >= 500:
                error = f"{r.status_code}: {r.text[:160]}"
                try:
                    pause = min(90.0, float(r.headers.get("retry-after", "")))
                except ValueError:
                    pause = 5.0 * 2**attempt
                sleep(pause)
                continue
            if r.status_code >= 400:
                raise ChatError(f"{r.status_code}: {r.text[:300]}")
            return r.json()["choices"][0]["message"].get("content") or ""
        raise ChatError(f"No answer after {tries} tries. {error}")

    return chat, model
