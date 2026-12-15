# Project backlog

Total estimate: **~13 h**. Each phase = one GitHub Issue + one `feature/*` branch + one Pull Request.

| # | Issue | Branch | Estimate | Labels |
|---|---|---|---|---|
| 0 | Repository setup and backlog | `main` | 0.5 h | `chore` |
| 1 | REST service running locally | `feature/api` | 2 h | `feature` |
| 2 | Prometheus metrics | `feature/metrics` | 1 h | `feature`, `monitoring` |
| 3 | Automated tests | `feature/tests` | 2 h | `test` |
| 4 | Containerization | `feature/docker` | 1.5 h | `infra` |
| 5 | Grafana dashboards | `feature/grafana` | 1.5 h | `monitoring` |
| 6 | Jenkins CI/CD pipeline | `feature/ci-cd` | 3–4 h | `ci-cd` |
| 7 | Final documentation | `docs/final` | 1.5 h | `docs` |

---

## [Phase 1] REST service running locally

- [ ] Add `model/sentiment_analysis_model.pkl` and its SHA256 checksum
- [ ] Verify the checksum before unpickling the model
- [ ] FastAPI app with `POST /predict` → `{"sentiment": str, "confidence": float}`
- [ ] Input validation (required `review` field, non-empty string, max length)
- [ ] `GET /health`
- [ ] `requirements.txt` with pinned versions (`scikit-learn==1.6.0`)

**Done when:** the service starts with uvicorn, answers correctly on known sentences and returns 422 on invalid input.

## [Phase 2] Prometheus metrics

- [ ] `GET /metrics` in Prometheus format
- [ ] Latency histogram per endpoint
- [ ] Request counter by outcome (success / error)
- [ ] Prediction error counter
- [ ] Prediction counter by sentiment, plus low-confidence predictions
- [ ] Process CPU / memory metrics

**Done when:** `/metrics` exposes every metric and the counters increase with each call.

## [Phase 3] Automated tests

- [ ] Unit tests: input validation, prediction function, checksum verification
- [ ] Integration tests: `/predict`, `/health`, `/metrics` (response format, labels on reference sentences)
- [ ] JUnit XML report for Jenkins

**Done when:** `pytest` passes locally with no manual steps.

## [Phase 4] Containerization

- [ ] Slim `Dockerfile`, non-root user, healthcheck
- [ ] `docker-compose.yml` with api, prometheus, grafana
- [ ] Scrape configuration in `monitoring/prometheus/prometheus.yml`

**Done when:** `docker compose up` starts the stack and Prometheus shows the `api` target as UP.

## [Phase 5] Grafana dashboards

- [ ] Provisioned Prometheus datasource
- [ ] Provisioned JSON dashboard: p50/p95 latency, requests and error rate, sentiment distribution and low confidence, CPU/memory

**Done when:** after a clean start the dashboard is available with no manual configuration.

## [Phase 6] Jenkins CI/CD pipeline

- [ ] Jenkins in a container with access to the Docker daemon
- [ ] Automatic trigger on every commit (`pollSCM`)
- [ ] `Jenkinsfile`: Checkout → Checksum → Build → Test → Security scan → Deploy → Smoke test
- [ ] Success and failure notifications using Jenkins-managed credentials

**Done when:** a commit on `main` reaches deployment with no manual steps; a failing test blocks the deploy and sends a notification.

## [Phase 7] Final documentation

- [ ] README: setup from scratch, API usage, dashboard access, troubleshooting
- [ ] Architecture diagram
- [ ] Known model limitations
- [ ] `v1.0.0` tag

**Done when:** a colleague can run the system by reading the README alone.
