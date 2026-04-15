# Fallback service with Prometheus metrics

## What is implemented
- Python API with fallback logic between two backends:
  - Primary: `https://jsonplaceholder.typicode.com/todos`
  - Fallback: `https://dummyjson.com/todos`
- Prometheus `Counter` metric: `fallback_triggered_total`
- HTTP endpoint for metrics: `GET /metrics`
- JSON logs on each fallback event
- Docker Compose setup with:
  - `app` service (FastAPI)
  - `prometheus` service

## API endpoints
- `GET /todos` - normal behavior (tries primary first)
- `GET /todos?force_fallback=true` - forces fallback (useful for demo/testing metric increment)
- `GET /metrics` - Prometheus metrics

## Run with Docker
1. Start Docker Desktop.
2. From project root run:
   ```bash
   docker compose up -d --build
   ```
3. Test API:
   ```bash
   curl "http://localhost:8000/todos?force_fallback=true"
   curl "http://localhost:8000/metrics"
   ```
4. Open Prometheus UI:
   - <http://localhost:9090>
5. Query in Prometheus:
   - `fallback_triggered_total`

## Screenshot instructions (for the requested upload)
1. Open <http://localhost:9090/graph>
2. Enter query `fallback_triggered_total`
3. Click **Execute**
4. Switch to **Graph** tab
5. Take screenshot and save it as:
   - `docs/prometheus-counter.png`

## JSON fallback log example
```json
{"level": "WARNING", "message": "Primary backend failed. Switching to fallback backend.", "event": "fallback_triggered", "primary_url": "https://jsonplaceholder.typicode.com/todos", "fallback_url": "https://dummyjson.com/todos", "error": "..."}
```
