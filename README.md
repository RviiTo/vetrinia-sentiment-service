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
| 1 | REST service running locally | ⏳ |
| 2 | Prometheus metrics | ⏳ |
| 3 | Automated tests | ⏳ |
| 4 | Containerization | ⏳ |
| 5 | Grafana dashboards | ⏳ |
| 6 | Jenkins CI/CD pipeline | ⏳ |
| 7 | Final documentation | ⏳ |

## Conventions

- **Branches:** `main` is always releasable; new work goes on `feature/<name>` and is merged through Pull Requests.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/) – `feat:`, `fix:`, `test:`, `ci:`, `docs:`, `chore:`.
- **Secrets:** never in the code or the Jenkinsfile. Locally use `.env` (see `.env.example`); in the pipeline use Jenkins credentials.
