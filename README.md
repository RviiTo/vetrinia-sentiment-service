# Vetrinia – Sentiment Analysis Service

REST service that serves a sentiment analysis model for English product reviews, with a Jenkins CI/CD pipeline and Prometheus + Grafana monitoring.

> 🚧 Work in progress: this README is completed phase by phase (see the [backlog](docs/backlog.md)).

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
| 0 | Repository setup and backlog | ✅ |
| 1 | REST service running locally | ✅ |
| 2 | Prometheus metrics | ⏳ |
| 3 | Automated tests | ⏳ |
| 4 | Containerization | ⏳ |
| 5 | Grafana dashboards | ⏳ |
| 6 | Jenkins CI/CD pipeline | ⏳ |
| 7 | Final documentation | ⏳ |

## Running locally (without Docker)

Requirements: **Python 3.12** (also the version used in the Docker image).

> ⚠️ Python 3.14 is not supported: the model was serialized with `scikit-learn==1.6.0`, which (like the pinned numpy and scipy) has no prebuilt wheels for 3.14. If you have a newer Python installed, install 3.12 alongside it (Python Install Manager: `py install 3.12`; Scoop: `scoop bucket add versions && scoop install versions/python312`) and create the venv with that interpreter.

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

## Conventions

- **Branches:** `main` is always releasable; new work goes on `feature/<name>` and is merged through Pull Requests.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/) – `feat:`, `fix:`, `test:`, `ci:`, `docs:`, `chore:`.
- **Secrets:** never in the code or the Jenkinsfile. Locally use `.env` (see `.env.example`); in the pipeline use Jenkins credentials.
