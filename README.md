# Synthetic Telemetry Analyst

A local-only Flask API, bounded synthetic telemetry worker, Elasticsearch
store, and separate React/Vite development UI. The API supports synthetic
event ingestion and search, explainable detection rules, a scikit-learn
Isolation Forest baseline, review state, and summary statistics.

## Run locally with Docker Compose

Requirements: Docker Desktop with Compose enabled.

On Windows, double-click `Run-Platform.bat` to start Docker Desktop if needed,
build and start the services, wait for the API health check, and open the UI.
The project is stored in this folder; the launcher and Compose file run relative
to their own location.

```powershell
docker compose up --build
```

- UI: http://localhost:5173
- API: http://localhost:5000
- Health: http://localhost:5000/api/health
- Local Elasticsearch: http://localhost:9200
- OpenAPI: `backend/openapi.yaml`

The UI proxies `/api` requests to Flask. In Compose, `API_PROXY_TARGET` points
to the backend service; for local frontend development it defaults to
`http://localhost:5000`. Services are published on loopback. The worker submits
batches of 25 synthetic events every 60 seconds; each batch is bounded to 100.
The API's generate route accepts `scenario`, `eventCount` (1–100), and
`durationMinutes` (1–60).

## Backend and worker checks

Python 3.12 is used in the backend image for consistent dependency support.

```powershell
python -m pip install -r backend/requirements.txt
python -m pytest backend/tests worker/tests
python -m compileall -q backend worker
```

The backend can also be started locally with `python -m backend.app`; configure
`ELASTICSEARCH_URL` if Elasticsearch is not at `http://localhost:9200`.

## API routes

The nine routes are documented in the OpenAPI file: health; single and bulk
event ingestion; event search and retrieval; detection listing and review;
bounded synthetic generation; and overview statistics. Validation and service
errors use `{ "error": { "code", "message", "details" } }`.

See [docs/SAFETY.md](docs/SAFETY.md) for the synthetic-only and local-network
boundaries.
