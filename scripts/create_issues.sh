#!/usr/bin/env bash
# Create the backlog labels and Issues on GitHub.
# Requirements: GitHub CLI installed and authenticated (`gh auth login`).
# Run from the repository root (on Windows: from Git Bash).
# WARNING: not idempotent – running it twice creates duplicate Issues.
set -euo pipefail

echo "Creating labels..."
gh label create feature    --color 1D76DB --description "New feature"            --force
gh label create test       --color 0E8A16 --description "Automated tests"        --force
gh label create infra      --color 5319E7 --description "Docker and infrastructure" --force
gh label create monitoring --color FBCA04 --description "Prometheus and Grafana" --force
gh label create ci-cd      --color D93F0B --description "Jenkins pipeline"       --force
gh label create docs       --color C5DEF5 --description "Documentation"          --force
gh label create chore      --color EDEDED --description "Setup and maintenance"  --force

create_issue () {
  local title="$1" labels="$2" body="$3"
  gh issue create --title "$title" --label "$labels" --body "$body"
}

echo "Creating Issues..."

create_issue "[Phase 1] REST service running locally" "feature" "**Estimate:** 2 h · **Branch:** \`feature/api\`

- [ ] Add the .pkl model and its SHA256 checksum
- [ ] Verify the checksum before unpickling the model
- [ ] FastAPI \`POST /predict\` → \`{\"sentiment\", \"confidence\"}\`
- [ ] Input validation (required field, non-empty, max length)
- [ ] \`GET /health\`
- [ ] \`requirements.txt\` with pinned versions (scikit-learn==1.6.0)

**Done when:** the service answers known sentences correctly; 422 on invalid input."

create_issue "[Phase 2] Prometheus metrics" "feature,monitoring" "**Estimate:** 1 h · **Branch:** \`feature/metrics\`

- [ ] \`GET /metrics\` in Prometheus format
- [ ] Latency histogram
- [ ] Request counter by outcome
- [ ] Prediction error counter
- [ ] Prediction counter by sentiment and low confidence
- [ ] CPU / memory metrics

**Done when:** counters increase with each call."

create_issue "[Phase 3] Automated tests" "test" "**Estimate:** 2 h · **Branch:** \`feature/tests\`

- [ ] Unit tests: validation, prediction, checksum
- [ ] Integration tests: \`/predict\`, \`/health\`, \`/metrics\`
- [ ] JUnit XML report for Jenkins

**Done when:** \`pytest\` is green with no manual steps."

create_issue "[Phase 4] Containerization" "infra" "**Estimate:** 1.5 h · **Branch:** \`feature/docker\`

- [ ] Slim Dockerfile, non-root user, healthcheck
- [ ] docker-compose with api, prometheus, grafana
- [ ] Prometheus scrape configuration

**Done when:** \`docker compose up\` starts everything and the \`api\` target is UP in Prometheus."

create_issue "[Phase 5] Grafana dashboards" "monitoring" "**Estimate:** 1.5 h · **Branch:** \`feature/grafana\`

- [ ] Provisioned datasource
- [ ] JSON dashboard: p50/p95 latency, requests/error rate, sentiment and low confidence, CPU/memory

**Done when:** the dashboard is available on startup with no manual clicks."

create_issue "[Phase 6] Jenkins CI/CD pipeline" "ci-cd" "**Estimate:** 3–4 h · **Branch:** \`feature/ci-cd\`

- [ ] Jenkins in a container with access to Docker
- [ ] Automatic trigger (pollSCM)
- [ ] Jenkinsfile: Checkout → Checksum → Build → Test → Security scan → Deploy → Smoke test
- [ ] Success/failure notifications with Jenkins credentials

**Done when:** commit → deploy with no manual steps; a failing test blocks the deploy and sends a notification."

create_issue "[Phase 7] Final documentation" "docs" "**Estimate:** 1.5 h · **Branch:** \`docs/final\`

- [ ] README: setup from scratch, API, dashboards, troubleshooting
- [ ] Architecture diagram
- [ ] Known model limitations
- [ ] v1.0.0 tag

**Done when:** a colleague can run the system by reading the README alone."

echo "Done. Check with: gh issue list"
