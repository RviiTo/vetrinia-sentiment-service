# Project backlog

Initial estimate: about 13 hours. Each phase is one GitHub Issue, one branch and one Pull Request. All phases are complete; the notes under each phase record where the result differs from the plan.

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

- [x] Add `model/sentiment_analysis_model.pkl` and its SHA256 checksum
- [x] Verify the checksum before unpickling the model
- [x] FastAPI app with `POST /predict` → `{"sentiment": str, "confidence": float}`
- [x] Input validation (required `review` field, non-empty string, max length)
- [x] `GET /health`
- [x] `requirements.txt` with pinned versions (`scikit-learn==1.6.0`)

Done when: the service starts with uvicorn, answers correctly on known sentences and returns 422 on invalid input.

## [Phase 2] Prometheus metrics

- [x] `GET /metrics` in Prometheus format
- [x] Latency histogram per endpoint
- [x] Request counter by outcome (success / error)
- [x] Prediction error counter
- [x] Prediction counter by sentiment, plus low-confidence predictions
- [x] Process CPU / memory metrics

Done when: `/metrics` exposes every metric and the counters increase with each call.

Note: CPU and memory metrics come from the default process collector of `prometheus_client`, so they are only available on Linux (in the container).

## [Phase 3] Automated tests

- [x] Unit tests: input validation, prediction function, checksum verification
- [x] Integration tests: `/predict`, `/health`, `/metrics` (response format, labels on reference sentences)
- [x] JUnit XML report for Jenkins

Done when: `pytest` passes locally with no manual steps.

Note: the suite was kept to the cases required by the brief (22 tests). The JUnit report is produced by the test image and copied out by the pipeline.

## [Phase 4] Containerization

- [x] Slim `Dockerfile`, non-root user, healthcheck
- [x] `docker-compose.yml` with api, prometheus, grafana
- [x] Scrape configuration in `monitoring/prometheus/prometheus.yml`

Done when: `docker compose up` starts the stack and Prometheus shows the `api` target as UP.

## [Phase 5] Grafana dashboards

- [x] Provisioned Prometheus datasource
- [x] Provisioned JSON dashboard: p50/p95 latency, requests and error rate, sentiment distribution and low confidence, CPU/memory

Done when: after a clean start the dashboard is available with no manual configuration.

## [Phase 6] Jenkins CI/CD pipeline

- [x] Jenkins in a container with access to the Docker daemon
- [x] Automatic trigger on every commit (`pollSCM`)
- [x] `Jenkinsfile`: Checkout → Checksum → Build → Test → Security scan → Deploy → Smoke test
- [x] Success and failure notifications using Jenkins-managed credentials

Done when: a commit on `main` reaches deployment with no manual steps; a failing test blocks the deploy and sends a notification.

Note: the security scan uses `pip-audit` instead of Snyk, so no external account is needed. On its first run it found 7 known vulnerabilities in starlette 0.46.2 (pulled in by FastAPI 0.115.12), plus one each in pip and pytest; the dependencies were upgraded before the pipeline went live.

## [Phase 7] Final documentation

- [x] README: setup from scratch, API usage, dashboard access, troubleshooting
- [x] Architecture diagram
- [x] Known model limitations
- [x] `v1.0.0` tag

Done when: a colleague can run the system by reading the README alone.
