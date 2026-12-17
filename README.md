# Vetrinia Sentiment Analysis Service

REST service that serves a sentiment analysis model for English product reviews, with a Jenkins CI/CD pipeline and Prometheus + Grafana monitoring.

Work in progress: this README is updated at the end of each phase (see the [backlog](docs/backlog.md)).

## Repository structure

```
.
├── app/                     # FastAPI service code
├── model/                   # Serialized model (.pkl) + SHA256 checksum
├── tests/
│   ├── unit/                # Unit tests (validation, prediction)
│   └── integration/         # Integration tests against the endpoints
├── monitoring/
│   ├── prometheus/          # Prometheus scrape configuration
│   └── grafana/
│       ├── provisioning/    # Datasource and dashboard provider (as code)
│       └── dashboards/      # Dashboards in JSON
├── jenkins/                 # Jenkins container setup
├── docs/                    # Backlog, architecture, notes
├── scripts/                 # Utility scripts
├── Jenkinsfile              # CI/CD pipeline (Phase 6)
├── Dockerfile               # Service image (Phase 4)
└── docker-compose.yml       # api + prometheus + grafana stack (Phase 4)
```

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 0 | Repository setup and backlog | Done |
| 1 | REST service running locally | Done |
| 2 | Prometheus metrics | Done |
| 3 | Automated tests | Done |
| 4 | Containerization | To do |
| 5 | Grafana dashboards | To do |
| 6 | Jenkins CI/CD pipeline | To do |
| 7 | Final documentation | To do |

## Running locally (without Docker)

Requirements: **Python 3.12** (also the version used in the Docker image).

> **Note:** Python 3.14 is not supported: the model was serialized with `scikit-learn==1.6.0`, which (like the pinned numpy and scipy) has no prebuilt wheels for 3.14. If you have a newer Python installed, install 3.12 alongside it (Python Install Manager: `py install 3.12`; Scoop: `scoop bucket add versions && scoop install versions/python312`) and create the venv with that interpreter.

```bash
py -3.12 -m venv .venv            # Windows with Python Install Manager
# ~/scoop/apps/python312/current/python.exe -m venv .venv   # Windows with Scoop
# python3.12 -m venv .venv                                   # Linux/macOS
source .venv/Scripts/activate      # Git Bash on Windows (Linux/macOS: source .venv/bin/activate)
python --version                   # must print 3.12.x
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The service listens on `http://localhost:8000`. Interactive API docs (Swagger UI) are available at `http://localhost:8000/docs`.

On startup the service verifies the model's SHA256 (`model/sentiment_analysis_model.pkl.sha256`) **before** unpickling it: if the file has been tampered with, the service refuses to start.

## API

### `POST /predict`

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"review": "This product is amazing! I love it."}'
```

```json
{"sentiment": "positive", "confidence": 0.5683}
```

Invalid input (missing field, empty review, wrong type, extra fields, text longer than 5000 characters) → `422`:

```json
{"error": "Invalid request", "details": ["review: review must not be empty"]}
```

### `GET /health`

```json
{"status": "ok", "model_loaded": true}
```

### `GET /metrics`

Exposes the service metrics in the Prometheus text format.

| Metric | Type | Labels | Purpose |
|---|---|---|---|
| `http_request_duration_seconds` | Histogram | `method`, `endpoint` | Response time (p50/p95 in Grafana) |
| `http_requests_total` | Counter | `method`, `endpoint`, `status_code` | Successful vs failed requests, error rate |
| `prediction_errors_total` | Counter | `type` (`validation`, `model`) | Invalid input vs inference failures |
| `predictions_total` | Counter | `sentiment` | Distribution of predicted sentiments |
| `prediction_confidence` | Histogram | | Confidence of the predicted class |
| `predictions_low_confidence_total` | Counter | | Predictions below `LOW_CONFIDENCE_THRESHOLD` (default `0.4`) |
| `model_loaded` | Gauge | | `1` when the model is loaded |
| `process_cpu_seconds_total`, `process_resident_memory_bytes` | Counter / Gauge | | CPU and memory usage (Linux/Docker only) |

Notes:
- `/metrics` itself is excluded from the HTTP metrics, so Prometheus scrapes do not skew latency and request counts.
- Unknown paths are grouped under `endpoint="unmatched"` to keep label cardinality bounded.
- Process metrics are collected by `prometheus_client` from `/proc`, so they appear only on Linux (in the Docker container), not when the service runs natively on Windows.

## Tests

```bash
pip install -r requirements-dev.txt
pytest                                   # whole suite
pytest tests/unit                        # unit tests only
pytest -m integration                    # integration tests only
pytest --junitxml=reports/junit.xml      # JUnit report (used by Jenkins)
```

Unit tests (`tests/unit`) cover input validation, model checksum verification and predictions.
Integration tests (`tests/integration`) call `/health`, `/predict` and `/metrics` with the real model loaded and check response formats, error handling (422 and 500) and metric updates.

The reference reviews in `tests/helpers.py` are classified by the model with confidence above 0.75, so the tests do not break on small confidence changes.

## Conventions

- **Branches:** `main` is always releasable; new work goes on `feature/<name>` and is merged through Pull Requests.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `test:`, `ci:`, `docs:`, `chore:`.
- **Secrets:** never in the code or the Jenkinsfile. Locally use `.env` (see `.env.example`); in the pipeline use Jenkins credentials.
