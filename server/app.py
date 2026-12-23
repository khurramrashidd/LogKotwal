"""The OpenEnv server on its own (no web pages). Start it with:

    uvicorn server.app:app --port 8000
"""

from logkotwal.openenv_env import build_app

app = build_app(max_sessions=32)


def main(host: str = "0.0.0.0", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
