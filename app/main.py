import json
import logging
from typing import Any

import requests
from fastapi import FastAPI, HTTPException, Query, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

PRIMARY_TODOS_URL = "https://jsonplaceholder.typicode.com/todos"
FALLBACK_TODOS_URL = "https://dummyjson.com/todos"
REQUEST_TIMEOUT_SECONDS = 5

app = FastAPI(title="Fallback Todos Service")

fallback_counter = Counter(
    "fallback_triggered_total",
    "How many times fallback backend was used",
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "timestamp": self.formatTime(record, self.datefmt),
        }

        for attr in ("event", "primary_url", "fallback_url", "error"):
            value = getattr(record, attr, None)
            if value is not None:
                payload[attr] = value

        return json.dumps(payload)


logger = logging.getLogger("fallback-service")
logger.setLevel(logging.INFO)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(JsonFormatter())
logger.handlers = [stream_handler]


def fetch_todos(url: str) -> list[dict[str, Any]]:
    response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    data = response.json()

    if isinstance(data, list):
        return data

    if isinstance(data, dict) and isinstance(data.get("todos"), list):
        return data["todos"]

    raise ValueError(f"Unexpected response format from {url}")


@app.get("/todos")
def get_todos(force_fallback: bool = Query(default=False)) -> dict[str, Any]:
    if force_fallback:
        fallback_counter.inc()
        logger.warning(
            "Primary backend skipped. Switching to fallback backend.",
            extra={
                "event": "fallback_triggered",
                "primary_url": PRIMARY_TODOS_URL,
                "fallback_url": FALLBACK_TODOS_URL,
                "error": "forced_by_query_param",
            },
        )
        todos = fetch_todos(FALLBACK_TODOS_URL)
        return {"source": "fallback", "count": len(todos), "todos": todos}

    try:
        todos = fetch_todos(PRIMARY_TODOS_URL)
        return {"source": "primary", "count": len(todos), "todos": todos}
    except Exception as primary_error:
        fallback_counter.inc()
        logger.warning(
            "Primary backend failed. Switching to fallback backend.",
            extra={
                "event": "fallback_triggered",
                "primary_url": PRIMARY_TODOS_URL,
                "fallback_url": FALLBACK_TODOS_URL,
                "error": str(primary_error),
            },
        )

    try:
        todos = fetch_todos(FALLBACK_TODOS_URL)
        return {"source": "fallback", "count": len(todos), "todos": todos}
    except Exception as fallback_error:
        raise HTTPException(
            status_code=502,
            detail=f"Both backends failed. Last error: {fallback_error}",
        ) from fallback_error


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
