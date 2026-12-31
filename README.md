# Vetrinia Sentiment Analysis Service

REST service that classifies English product reviews as positive, negative or neutral. It serves a pre-trained scikit-learn model, is built, tested and deployed by a Jenkins pipeline, and is monitored with Prometheus and Grafana.

## Architecture

```mermaid
flowchart LR
    dev["Developer"] -- "git push" --> github["GitHub"]
    client["Client"] -- "POST /predict" --> api

    subgraph host["Docker host"]
        jenkins["Jenkins"] -- "polls every 2 min" --> github
        jenkins -- "build, test, scan, deploy" --> api

        subgraph stack["Compose project: vetrinia-sentiment-service"]
            api["api<br/>FastAPI + model"]
            prometheus["Prometheus"]
            grafana["Grafana"]
        end

        prometheus -- "scrapes /metrics every 15 s" --> api
        grafana -- "PromQL queries" --> prometheus
    end

    jenkins -- "build result" --> discord["Discord"]
```

The `api` container runs a FastAPI app that checks the model's SHA256, loads it at startup and exposes `/predict`, `/health` and `/metrics`. Prometheus collects the metrics and Grafana shows them in a provisioned dashboard. Jenkins runs in its own container and drives the host's Docker daemon through the mounted socket: on every new commit on `main` it builds the images, runs the tests and a dependency scan, redeploys `api` and reports the result on Discord.

## Repository structure

```
.
├── app/                        FastAPI service
│   ├── main.py                 endpoints, error handling, model loading at startup
│   ├── model.py                checksum verification and model wrapper
│   ├── schemas.py              request/response models and input validation
│   ├── metrics.py              Prometheus metrics and HTTP middleware
│   └── config.py               settings read from environment variables
├── model/                      serialized model and its SHA256 checksum
├── tests/
│   ├── unit/                   validation, checksum, prediction
│   └── integration/            endpoints called through the FastAPI app
├── monitoring/
│   ├── prometheus/             scrape configuration
│   └── grafana/                provisioned datasource and dashboard
├── jenkins/                    Jenkins image (Docker CLI, plugins) and its compose file
├── scripts/
│   ├── smoke_test.py           post-deploy check run by the pipeline
│   ├── generate_traffic.py     sends sample requests to fill the dashboard
│   └── create_issues.sh        creates the backlog Issues on GitHub
├── docs/backlog.md             project plan, one Issue per phase
├── Dockerfile                  runtime and test images
├── docker-compose.yml          api + Prometheus + Grafana
└── Jenkinsfile                 CI/CD pipeline
```

## Quick start

Requirements: Git and Docker with the Compose plugin (Docker Desktop with WSL 2 on Windows).

```bash
git clone https://github.com/RviiTo/vetrinia-sentiment-service.git
cd vetrinia-sentiment-service
cp .env.example .env            # optional: ports and Grafana credentials
docker compose up -d --build
docker compose ps               # api should be "healthy"
```

| Service | URL | Notes |
|---|---|---|
| API docs | http://localhost:8000/docs | Swagger UI, try `/predict` from here |
| Prometheus | http://localhost:9090/targets | the `sentiment-api` target should be UP |
| Grafana | http://localhost:3000 | credentials from `.env`, `admin` / `admin` without one |

Stop with `docker compose down`. `docker compose down -v` also deletes the Prometheus and Grafana data.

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

`confidence` is the probability of the predicted class. Invalid input (missing field, empty review, wrong type, extra fields, more than 5000 characters) returns `422`:

```json
{"error": "Invalid request", "details": ["review: review must not be empty"]}
```

An error inside the model returns `500` with `{"error": "Internal error during prediction"}`.

### `GET /health`

```json
{"status": "ok", "model_loaded": true}
```

Used by the Docker healthcheck and by the pipeline before the smoke test.

### `GET /metrics`

Metrics in the Prometheus text format:

| Metric | Type | Labels | Purpose |
|---|---|---|---|
| `http_request_duration_seconds` | Histogram | `method`, `endpoint` | response time percentiles |
| `http_requests_total` | Counter | `method`, `endpoint`, `status_code` | traffic and error rate |
| `prediction_errors_total` | Counter | `type` (`validation`, `model`) | invalid input vs inference failures |
| `predictions_total` | Counter | `sentiment` | distribution of predicted sentiments |
| `prediction_confidence` | Histogram | | confidence of the predicted class |
| `predictions_low_confidence_total` | Counter | | predictions below `LOW_CONFIDENCE_THRESHOLD` (default 0.4) |
| `model_loaded` | Gauge | | 1 when the model is loaded |
| `process_cpu_seconds_total`, `process_resident_memory_bytes` | Counter, Gauge | | CPU and memory of the service |

Requests to `/metrics` are not counted, and unknown paths are grouped under `endpoint="unmatched"` so that random URLs can't create new time series. CPU and memory metrics are read from `/proc`, so they only exist on Linux, that is in the container.

## Monitoring

Grafana loads the Prometheus datasource and the "Sentiment Service" dashboard (folder Vetrinia) at startup from `monitoring/grafana`. The dashboard is read-only in the UI: to change it, edit `monitoring/grafana/dashboards/sentiment-service.json` and restart Grafana.

The top row gives the state of the service at a glance, over the last 5 minutes:

| Panel | Yellow | Red |
|---|---|---|
| Service (Prometheus can scrape the API) | | DOWN |
| Server errors on `/predict` (5xx) | 0.5% | 2% |
| p95 latency of `/predict` | 250 ms | 500 ms |
| Low-confidence predictions | 20% | 40% |

Below are latency percentiles, requests per second by status code, prediction errors by type, predictions by sentiment, CPU and memory. Invalid input (422) is shown in the prediction errors panel and not in the server errors indicator, because it is a client mistake and not a fault of the service.

To put some data on the dashboard:

```bash
python scripts/generate_traffic.py --seconds 120
```

The script uses only the standard library and sends a mix of reviews to `/predict`, about 10% of them invalid.

## CI/CD with Jenkins

The `Jenkinsfile` stages:

1. Checkout
2. Model checksum check (`sha256sum -c`)
3. Build of the `test` and `runtime` images
4. Tests in the test image, with the JUnit report published in Jenkins
5. Dependency scan with `pip-audit` on the test image, which contains every runtime dependency
6. Deploy: the new image is tagged `latest` and the `api` container is recreated
7. Smoke test: wait for the container to be healthy, then run `scripts/smoke_test.py` inside it

A failing stage stops the pipeline, so nothing is deployed unless tests and scan pass. Every finished build sends a message to Discord.

A local Jenkins can't receive GitHub webhooks, so the job polls the repository every 2 minutes. The pipeline recreates only the `api` container. Prometheus and Grafana are started from the host and keep scraping the new container because it joins the same Compose project. The pipeline never bind-mounts files from its workspace: the paths in the Jenkins container don't exist on the host, so the test report is copied out with `docker cp` and the smoke test is passed to the container on stdin.

### Setup

1. Start the stack from the repository root: `docker compose up -d --build`.
2. Start Jenkins and read the initial admin password:

   ```bash
   docker compose -f jenkins/docker-compose.yml up -d --build
   docker compose -f jenkins/docker-compose.yml exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
   ```

   In Git Bash, prefix the second command with `MSYS_NO_PATHCONV=1` (see [Troubleshooting](#troubleshooting)).

3. Open http://localhost:8080 and paste the password. Choose "Select plugins to install" and then "None": the plugins listed in `jenkins/plugins.txt` are already in the image. Create the admin user and keep `http://localhost:8080/` as Jenkins URL.
4. Create a Discord webhook (Server settings > Integrations > Webhooks > New webhook > Copy webhook URL). In Jenkins go to Manage Jenkins > Credentials > System > Global credentials > Add Credentials and create a "Secret text" with the webhook URL as secret and `discord-webhook` as ID.
5. New Item > Pipeline, then in the Pipeline section: "Pipeline script from SCM", SCM Git, repository `https://github.com/RviiTo/vetrinia-sentiment-service.git`, branch `*/main` (the default is `*/master`), script path `Jenkinsfile`.
6. Run the first build with "Build Now". Polling starts after this first build.

The Jenkins container runs as root because the mounted Docker socket belongs to root. Whoever can use that socket controls Docker on the host anyway, so this setup is meant for local use.

## Local development

Requires Python 3.12, the same version used in the image. Python 3.14 doesn't work: the model was saved with `scikit-learn==1.6.0`, which (like the pinned numpy and scipy) has no wheels for 3.14. Install 3.12 next to it (`py install 3.12`, or `scoop install versions/python312` with Scoop) and create the venv with it.

```bash
py -3.12 -m venv .venv            # Windows with Python Install Manager
# ~/scoop/apps/python312/current/python.exe -m venv .venv   # Windows with Scoop
# python3.12 -m venv .venv                                   # Linux/macOS
source .venv/Scripts/activate     # Git Bash (Linux/macOS: source .venv/bin/activate)
python --version                  # 3.12.x
pip install -r requirements-dev.txt
uvicorn app.main:app --reload     # http://localhost:8000/docs
```

On startup the service checks the model against `model/sentiment_analysis_model.pkl.sha256` before unpickling it, and refuses to start if they don't match.

### Tests

```bash
pytest                                   # whole suite
pytest tests/unit                        # unit tests only
pytest -m integration                    # integration tests only
pytest --junitxml=reports/junit.xml      # JUnit report, as in the pipeline
```

Unit tests cover input validation, model checksum verification and predictions. Integration tests call `/health`, `/predict` and `/metrics` with the real model loaded and check response formats, 422 and 500 handling and metric updates. The reference reviews in `tests/helpers.py` are classified with confidence above 0.75, so the tests catch a different model without breaking on small changes in confidence.

To run the tests exactly as the pipeline does:

```bash
docker build --target test -t vetrinia-sentiment-api:test .
docker run --rm vetrinia-sentiment-api:test
```

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `API_PORT`, `PROMETHEUS_PORT`, `GRAFANA_PORT` | 8000, 9090, 3000 | `docker-compose.yml` (host ports) |
| `GRAFANA_ADMIN_USER`, `GRAFANA_ADMIN_PASSWORD` | admin, admin | Grafana, first start only |
| `MODEL_PATH`, `MODEL_CHECKSUM_PATH` | `model/sentiment_analysis_model.pkl` and `.sha256` | service |
| `MAX_REVIEW_LENGTH` | 5000 | service |
| `LOW_CONFIDENCE_THRESHOLD` | 0.4 | service |
| `LOG_LEVEL` | INFO | service |

The service variables are read from the environment of the `api` container: with Docker Compose, add them under `environment:` in `docker-compose.yml`.

Secrets never go in the code or in the Jenkinsfile: locally they live in `.env` (ignored by Git), in the pipeline in Jenkins credentials.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Docker Desktop is not running | Start it and wait for "Engine running". If it hangs, run `wsl --shutdown` in PowerShell and start it again. |
| `cat: 'C:/Program Files/Git/var/jenkins_home/...': No such file or directory` | Git Bash rewrites Linux paths into Windows paths | Prefix the command with `MSYS_NO_PATHCONV=1`. |
| `pip install` tries to build scikit-learn and fails with `Unknown compiler(s)` | Wrong Python: 3.14, or the venv is not active | Check that the prompt shows `(.venv)` and that `python --version` prints 3.12. In PowerShell `source` doesn't exist: use Git Bash, or `.venv\Scripts\Activate.ps1`. |
| The service doesn't start and logs `ModelIntegrityError` | The model file no longer matches its checksum | Restore it with `git checkout -- model/`. If the model was replaced on purpose, regenerate the `.sha256` file. |
| Prometheus target `sentiment-api` is DOWN | The api container is stopped or unhealthy | `docker compose ps` and `docker compose logs api`. |
| Grafana panels show "No data" | No traffic yet, or the target is DOWN | Run `scripts/generate_traffic.py` and check the Prometheus targets page. |
| Grafana rejects the password set in `.env` | Grafana keeps the admin password from its first start in its volume | `docker compose down -v` and start again (this deletes the Grafana and Prometheus data). |
| Jenkins: `couldn't find any revision to build` | The job uses the default branch `*/master` | Set the branch specifier to `*/main`. |
| Jenkins: `permission denied` on `/var/run/docker.sock` | The Jenkins container is not running as root | Use `jenkins/docker-compose.yml` as provided (`user: root`) and recreate the container. |
| Jenkins doesn't start after a push | Polling is registered by the first build | Run one build by hand; the job page shows the "Git Polling Log". |
| The "Security scan" stage fails | `pip-audit` found a dependency with a known vulnerability | Upgrade the version in `requirements.txt` or `requirements-dev.txt` to the fixed one and run the tests. |
| No Discord message | Missing credential or wrong ID | The console shows `Discord notification not sent`; the credential ID must be `discord-webhook`. |

## Known limitations

- The model is small: a bag-of-words Naive Bayes classifier (`CountVectorizer` + `MultinomialNB`) trained on 47 sentences, with a vocabulary of 117 English words. Confidence is modest even on clear reviews: the example above scores 0.57, and "I love it" is classified as neutral.
- A review with no known words gets the class priors as probabilities (0.34 negative, 0.32 neutral, 0.34 positive) and is labelled negative only because negative and positive tie and negative comes first. These predictions are counted by `predictions_low_confidence_total`.
- The pickle only loads with `scikit-learn==1.6.0`. Saving the model in a version-independent format (for example ONNX or skops) would remove this pin and the risk of unpickling untrusted data.
- Metrics are kept per process, so the service runs a single uvicorn worker. Scaling out would need `prometheus_client`'s multiprocess mode or one scrape target per replica.
- `/metrics` is served without authentication on the same port as the API.
- Jenkins is a local setup: it polls instead of receiving webhooks, and it has full access to the host's Docker daemon.

## Project management

The work was planned in [docs/backlog.md](docs/backlog.md) and tracked as one GitHub Issue per phase. Each phase was developed on its own branch (`feature/<name>`) and merged into `main` through a Pull Request that closes its Issue. Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/).
