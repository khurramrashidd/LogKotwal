# The OpenEnv server on its own. Build from the repository root:
#   docker build -t logkotwal -f server/Dockerfile .
#   docker run -p 8000:8000 logkotwal
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY logkotwal ./logkotwal
COPY server ./server
RUN pip install --no-cache-dir .
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8000"]
