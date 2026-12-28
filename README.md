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
| 4 | Containerization | Done |
| 5 | Grafana dashboards | Done |
| 6 | Jenkins CI/CD pipeline | Done |
| 7 | Final documentation | To do |

## Running locally (without Docker)

Requires Python 3.12, the same version used in the Docker image.

Python 3.14 does not work: the model was saved with `scikit-learn==1.6.0`, and that version (like the pinned numpy and scipy) has no wheels for 3.14. Install 3.12 next to it (`py install 3.12`, or with Scoop `scoop install versions/python312`) and create the venv with it.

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

On startup the service checks the model against `model/sentiment_analysis_model.pkl.sha256` before unpickling it, and refuses to start if they don't match.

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

Requests to `/metrics` are not counted in the HTTP metrics, and unknown paths are grouped under `endpoint="unmatched"`. Process metrics are read from `/proc`, so they only show up on Linux (in the container), not on Windows.

## Running with Docker

Requires Docker with the Compose plugin (Docker Desktop with WSL 2 on Windows).

```bash
cp .env.example .env          # optional: change ports and Grafana credentials
docker compose up -d --build
docker compose ps             # api should be "healthy"
```

| Service | URL | Notes |
|---|---|---|
| API | http://localhost:8000/docs | Swagger UI |
| Prometheus | http://localhost:9090/targets | `sentiment-api` target should be UP |
| Grafana | http://localhost:3000 | credentials from `.env`, `admin` / `admin` without one |

Stop with `docker compose down`; `docker compose down -v` also deletes the Prometheus and Grafana data.

Grafana stores the admin password in its volume the first time it starts, so changing `.env` afterwards has no effect until you run `docker compose down -v`.

The `Dockerfile` has two targets. `runtime` (the default) runs the service as a non-root user, with one uvicorn worker because `prometheus_client` keeps metrics per process. `test` adds the test dependencies and runs pytest; the CI pipeline uses it:

```bash
docker build --target test -t vetrinia-sentiment-api:test .
docker run --rm vetrinia-sentiment-api:test
```

## Monitoring

Grafana is provisioned from `monitoring/grafana`: the Prometheus datasource and the "Sentiment Service" dashboard (folder Vetrinia) are loaded at startup, so there is nothing to configure by hand. The dashboard is read-only in the UI; to change it, edit `monitoring/grafana/dashboards/sentiment-service.json` and restart Grafana.

To fill the dashboard with some data:

```bash
python scripts/generate_traffic.py --seconds 120
```

The script sends a mix of reviews, about 10% of them invalid, to `/predict`. Invalid input shows up in the prediction errors panel, not in the server errors indicator: a 422 is the client's mistake, not a service problem.

The top row shows service status, share of server errors on `/predict`, p95 latency and share of low-confidence predictions over the last 5 minutes, colored green, yellow or red by threshold. Below are latency percentiles, requests per second by status code, prediction errors by type, predictions by sentiment, CPU and memory.

| Panel | Yellow | Red |
|---|---|---|
| Server errors on `/predict` (5xx) | 0.5% | 2% |
| p95 latency | 250 ms | 500 ms |
| Low-confidence predictions | 20% | 40% |

## CI/CD with Jenkins

The `Jenkinsfile` runs on every new commit on `main`:

1. Checkout
2. Model checksum check (`sha256sum -c`)
3. Build of the `test` and `runtime` images
4. Tests in the test image, with the JUnit report published in Jenkins
5. Security scan with `pip-audit` (the test image contains all runtime dependencies)
6. Deploy: the new image is tagged `latest` and the `api` container is recreated
7. Smoke test: wait until the container is healthy, then run `scripts/smoke_test.py` inside it

Any failing stage stops the pipeline, so a build is deployed only if tests and scan pass. Every finished build sends a message to Discord.

Jenkins runs in a container and talks to the host's Docker daemon through the mounted socket. A local Jenkins can't receive GitHub webhooks, so the job polls the repository every 2 minutes. Only the `api` container is redeployed; Prometheus and Grafana are started once from the host and keep scraping the new container because it belongs to the same Compose project.

### Setup

1. Start the monitoring stack from the repository root: `docker compose up -d`.
2. Start Jenkins:

   ```bash
   docker compose -f jenkins/docker-compose.yml up -d --build
   docker compose -f jenkins/docker-compose.yml exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
   ```

3. Open http://localhost:8080 and paste the password. Choose "Select plugins to install", then "None": the plugins in `jenkins/plugins.txt` are already installed. Create the admin user and keep `http://localhost:8080/` as Jenkins URL.
4. In Discord, create a webhook (Server settings > Integrations > Webhooks) and copy its URL. In Jenkins, add it under Manage Jenkins > Credentials > System > Global credentials as kind "Secret text" with ID `discord-webhook`.
5. Create a Pipeline job (New Item > Pipeline) with "Pipeline script from SCM": Git, repository `https://github.com/RviiTo/vetrinia-sentiment-service.git`, branch `*/main`, script path `Jenkinsfile`.
6. Run the first build by hand ("Build Now"). From then on the job polls GitHub on its own.

The Jenkins container runs as root because the mounted Docker socket is owned by root. Whoever can use that socket controls Docker on the host anyway, so this setup is for local use only.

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

- Branches: `main` is always releasable; work happens on `feature/<name>` and is merged through Pull Requests.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `test:`, `ci:`, `docs:`, `chore:`).
- No secrets in the code or in the Jenkinsfile: `.env` locally (see `.env.example`), Jenkins credentials in the pipeline.
