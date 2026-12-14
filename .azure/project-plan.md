# Project Plan

**Status**: Implemented and running locally
**Created**: 2026-12-14
**Mode**: NEW

---

## 1. Project Overview

**Goal**: Build an authorized, local defensive cybersecurity deception analyst prototype that generates synthetic telemetry, detects suspicious patterns with explainable rules and an Isolation Forest baseline, and provides analysts a search-backed event and detection review experience. The project designed so every module is independently testable.

**App Type**: SPA + API

**API Login**: No

**Mode**: NEW

**Deployment Plan**: No deployment plan found

---

## 2. Backend - Flask

| Component | Technology |
|-----------|------------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | Flask |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | python -m pytest |
| **Orchestration** | docker-compose |

The backend validates synthetic events, stores normalized records in Elasticsearch, evaluates explainable rules, computes an Isolation Forest anomaly score, and exposes health, ingestion, search, detection, review, statistics, and synthetic generation APIs.

---

## 3. Frontend - Web App

| Component | Technology |
|-----------|------------|
| **Language** | TypeScript |
| **Framework** | React + Vite |
| **Package Manager** | npm |
| **Test Runner** | vitest |
| **Mocking Library** | vi.mock |
| **Test Command** | npm test |

The frontend provides an analyst overview, event search, detection detail and review, and bounded synthetic data generation screens.

---

## 4. Worker - Python

| Component | Technology |
|-----------|------------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | Python scripts |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | python -m pytest |
| **Orchestration** | docker-compose |

The worker creates only bounded, explicitly marked synthetic telemetry and submits it to the local Flask ingestion API. It performs no scanning, credential collection, exploitation, or autonomous response.

---

## 5. Services Required

| Azure Service | Role in App | Environment Variable | Default Value (Local) | Classification |
|---------------|------------|---------------------|----------------------|----------------|
| Elasticsearch | Search and persist synthetic events, detections, and analyst review state | ELASTICSEARCH_URL | http://localhost:9200 | Essential |
| Docker Compose | Run the Flask API, React development server, Python worker, and Elasticsearch locally | COMPOSE_FILE | docker-compose.yml | Enhancement |

No Azure cloud datastore or Blob Storage is required. The prototype remains a local, synthetic-only application.

---

## 6. Prerequisites

### Run

| Tool | Service(s) | Installed | Version |
|------|------------|-----------|---------|
| Node.js | frontend | ✅ | v26.15.0 |
| npm | frontend | ✅ | 11.21.3 |
| Python | backend, worker | ✅ | Python 3.14.3 |
| pip | backend, worker | ✅ | pip 26.1.1 |

Python 3.14.3 was detected; the new service-local virtual environment should use a supported CPython interpreter compatible with its pinned dependencies.

### Debug

| Tool | Service(s) | Installed | Version |
|------|------------|-----------|---------|
| Docker | Elasticsearch, backend, frontend, worker | ❓ | Docker CLI and Compose detected; engine readiness could not be confirmed |
| Docker Compose | Elasticsearch, backend, frontend, worker | ✅ | v5.8.1 |
| Chrome | frontend | ✅ | Chrome executable detected |
| `ms-python.python` | backend, worker | ✅ | ms-python.python-2026.15.2026121401-win32-x64 |
| `ms-python.debugpy` | backend, worker | ✅ | ms-python.debugpy-2026.6.0-win32-x64 |
| `ms-vscode.js-debug` | frontend | ❓ | Extension folder could not be confirmed |

Double-check all ❓ tools and confirm Docker Desktop is running before proceeding.

---

## 7. Design System & UI

**Component Library**: Fluent UI v9

**Style Direction**: Dark, data-dense analyst console with restrained elevation, compact 4px/8px spacing, clear evidence hierarchy, and unambiguous synthetic-data and severity states.

**Typography**: Segoe UI Variable, Segoe UI, system-ui

### Color Palette

| Token | Hex | Usage |
|-------|-----|-------|
| `primary` | `#5D8BFF` | Navigation selection and primary ingestion, search, and review actions |
| `accent`  | `#45D4C3` | Synthetic-data indicators and anomalous finding highlights |
| `surface` | `#0B1324` | Application canvas |
| `text`    | `#EDF4FF` | Event names, evidence fields, table values, and primary labels |
| `muted`   | `#AAB7CF` | Timestamps, descriptions, secondary metrics, and captions |
| `border`  | `#263552` | Table dividers, panels, input borders, and active boundaries |

### Pages

| Page | Route | Purpose | Layout |
|------|-------|---------|--------|
| Overview | `/` | Summarize event volume, detections, severity, and current system readiness | header, nav, sidebar, main, grid, table |
| Event Search | `/events` | Search synthetic events and filter by time, category, severity, source, and text | header, nav, sidebar, main, form, table, actions |
| Detection Detail | `/detections/:id` | Explain matched rules, anomaly score, evidence features, and analyst disposition | header, nav, sidebar, main, split(evidence|explanation), action-bar |
| Synthetic Data | `/generate` | Generate a bounded, explicitly marked synthetic event batch | header, nav, sidebar, main, form, actions |

### Sample Content

```
Overview — detection summary:
| Severity | Detection | Source | Status |
| Critical | Impossible VPN travel | auth.synthetic.local | Open |
| High | Repeated privilege escalation | iam.synthetic.local | Reviewing |
| Medium | Port scan pattern | network.synthetic.local | Reviewed |
| Low | New service account | iam.synthetic.local | Closed |

Event Search — synthetic event:
| Timestamp | Category | Severity | Synthetic Source | Message |
| 2026-12-14 21:42:18 UTC | Authentication | High | auth.synthetic.local | 7 failed sign-ins followed by a successful login from an anomalous location |
| 2026-12-14 21:39:04 UTC | Identity | Critical | iam.synthetic.local | Privilege role assigned outside the analyst-approved test sequence |
| 2026-12-14 21:31:22 UTC | Network | Medium | network.synthetic.local | 12 SYN attempts across synthetic segment 10.42.0.0/24 |
| 2026-12-14 21:24:51 UTC | Endpoint | Low | endpoint.synthetic.local | New process name observed on isolated lab host |

Detection Detail — finding:
Detection ID: DET-2026-1214-0042 · Type: Impossible travel · Severity: Critical · Anomaly score: 0.91
Matched rule: Authentication source changed by more than 1,500 km in under 10 minutes
Evidence: Previous login Amsterdam · Current login Singapore · Synthetic-only asset IDs

Synthetic Data — generation settings:
Scenario: Mixed authentication and network activity · Event count: 100 · Duration: 15 minutes
Source namespace: synthetic.local · Destination: http://localhost:5000
```

---

## 8. Project Structure

```
backend/
  app.py
  config.py
  models/
  services/
    detection.py
    elasticsearch.py
  tests/
    test_api.py
    test_detection.py
frontend/
  src/
    components/
    pages/
    services/
  package.json
worker/
  synthetic_generator.py
  tests/
docker-compose.yml
README.md
docs/
  SAFETY.md
```

---

## 9. Route Definitions

| # | Method | Path | Description | Request Body | Response Body | Status Codes |
|---|--------|------|-------------|-------------|--------------|-------------|
| 1 | GET | `/api/health` | Report API and optional Elasticsearch readiness | — | `{ "status": "ok", "elasticsearch": "ok" }` | 200, 503 |
| 2 | POST | `/api/events` | Ingest one synthetic event | `{ "synthetic": true, "timestamp", "category", "severity", "source", "message" }` | `{ "id", "event", "detections" }` | 201, 400 |
| 3 | POST | `/api/events/bulk` | Ingest a bounded batch of synthetic events | `{ "events": [] }` | `{ "accepted", "rejected", "detections" }` | 201, 400 |
| 4 | GET | `/api/events` | Search normalized synthetic events | — | `{ "events": [], "total", "page" }` | 200, 503 |
| 5 | GET | `/api/events/<id>` | Retrieve one synthetic event | — | `{ "event" }` | 200, 404, 503 |
| 6 | GET | `/api/detections` | List detection findings | — | `{ "detections": [], "total" }` | 200, 503 |
| 7 | POST | `/api/detections/<id>/review` | Record analyst disposition and notes | `{ "status", "notes" }` | `{ "detection" }` | 200, 404, 503 |
| 8 | POST | `/api/synthetic/generate` | Generate bounded synthetic events | `{ "scenario", "eventCount", "durationMinutes" }` | `{ "generated", "accepted", "rejected" }` | 201, 400 |
| 9 | GET | `/api/stats` | Return overview counts and readiness | — | `{ "events", "detections", "severityCounts", "statuses" }` | 200, 503 |

---

## 10. Implementation Status

The local prototype, Flask API, Elasticsearch adapter, synthetic worker, analyst
UI, and automated tests are implemented. The frontend proxies API requests to
Flask and displays empty results rather than substituting fabricated records.
The backend binds to loopback when run directly; Compose publishes service
ports on loopback.

Automated Python and frontend checks pass, and the Compose file validates.
Docker Compose services are running. The API and Elasticsearch health check
passed, the frontend and API proxy returned HTTP 200, and the synthetic worker
successfully submitted its first batch.
