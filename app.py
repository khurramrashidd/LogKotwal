"""Start file.

    Render:   uvicorn app:app --host 0.0.0.0 --port $PORT
    At home:  python app.py        (http://127.0.0.1:5000)

One server, two parts: the website (Flask) and, under /env, the OpenEnv server. The OpenEnv part
needs about 150 MB of memory, so it is loaded only when somebody first opens an /env address."""

from __future__ import annotations

import asyncio
import json
import os

from a2wsgi import WSGIMiddleware

from logkotwal.web import create_app

site = create_app()
website = WSGIMiddleware(site, workers=8)
GUARD = site.extensions["lk_guard"]


class LazyOpenEnv:
    """Imports and starts the OpenEnv app on the first request to it."""

    def __init__(self) -> None:
        self.app = None
        self.life = None
        self.lock = asyncio.Lock()

    async def ready(self):
        if self.app is None:
            async with self.lock:
                if self.app is None:
                    from importlib import import_module

                    mod = await asyncio.to_thread(import_module, "logkotwal.openenv_env")
                    sub = await asyncio.to_thread(mod.build_app, 8)
                    self.life = sub.router.lifespan_context(sub)
                    await self.life.__aenter__()
                    self.app = sub
        return self.app

    async def close(self) -> None:
        if self.life is not None:
            await self.life.__aexit__(None, None, None)
            self.life = self.app = None


ENV = LazyOpenEnv()


def visitor(scope) -> str:
    heads = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
    if os.environ.get("RENDER"):
        first = heads.get("cf-connecting-ip") or heads.get("x-forwarded-for", "").split(",")[0]
        if first.strip():
            return first.strip()
    return (scope.get("client") or ("unknown",))[0]


async def app(scope, receive, send) -> None:
    if scope["type"] == "lifespan":
        while True:
            msg = await receive()
            if msg["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            else:
                await ENV.close()
                await send({"type": "lifespan.shutdown.complete"})
                return
    path = scope.get("path", "")
    if path == "/env" or path.startswith("/env/"):
        if path in ("/env", "/env/") and scope["type"] == "http":
            await send({"type": "http.response.start", "status": 302, "headers": [(b"location", b"/env/docs")]})
            await send({"type": "http.response.body", "body": b""})
            return
        if not GUARD.try_use(visitor(scope), "reset"):
            if scope["type"] == "websocket":
                await receive()
                await send({"type": "websocket.close", "code": 1013})
                return
            await send({"type": "http.response.start", "status": 429, "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": json.dumps({"detail": "Too many requests. Try again later or run the server on your own computer."}).encode()})
            return
        inner = await ENV.ready()
        await inner({**scope, "root_path": scope.get("root_path", "") + "/env"}, receive, send)
        return
    if scope["type"] == "websocket":
        await receive()
        await send({"type": "websocket.close", "code": 1008})
        return
    await website(scope, receive, send)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
