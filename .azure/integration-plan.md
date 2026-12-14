# Integration Plan

Implementation is complete and running locally. Automated backend/worker
tests, frontend safety tests, frontend production build, and Compose
configuration validation pass. Docker Compose services are healthy; the API
health check and frontend API proxy returned HTTP 200, and the worker submitted
synthetic telemetry successfully.

## Backend
- Folder: `backend/`
- Run: `python -m backend.app`
- Compose: `docker compose up --build`
- Port: 5000
- Health: `GET http://localhost:5000/api/health`
- Build: `python -m compileall -q backend worker`
- Tests: `python -m pytest backend/tests worker/tests`

## Frontend
- Folder: `frontend/`
- Build: `npm.cmd --prefix frontend run build` or `npm --prefix frontend run build`
- Dev: `npm.cmd --prefix frontend run dev`
- API seam: `frontend/src/App.tsx`, `apiRequest()` function
- Dev proxy: `frontend/vite.config.ts` proxies `/api` to `API_PROXY_TARGET`
- Empty Elasticsearch results remain empty; no fabricated sample rows are shown
- UI safety: keep the Synthetic-only environment label visible

## API Routes
- `GET /api/health`
- `POST /api/events`
- `POST /api/events/bulk`
- `GET /api/events`
- `GET /api/events/<id>`
- `GET /api/detections`
- `POST /api/detections/<id>/review`
- `POST /api/synthetic/generate`
- `GET /api/stats`

## Elasticsearch
- Local Elasticsearch 8.x at `ELASTICSEARCH_URL=http://localhost:9200`
- Indices: `synthetic-events`, `synthetic-detections`
- No SQL migrations or seed data.
- Persist only explicitly validated synthetic records.

## Worker
- Folder: `worker/`
- Entry: `python -m worker.synthetic_generator`
- Uses `API_URL`, bounded batch, count, and interval environment variables.
- No exploit, credential, real-target, scan, or response behavior.

## Verification
- Run all pytest suites, frontend build, and UI safety tests.
- Smoke test health, synthetic generation, ingestion, search, detection, and review.
- Keep all services loopback-bound.
