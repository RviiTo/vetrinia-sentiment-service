"""Post-deploy check: the service answers /health and classifies a known review.

Run inside the api container by the pipeline:
    docker compose exec -T api python - < scripts/smoke_test.py
"""

import json
import sys
import urllib.request

BASE_URL = "http://localhost:8000"


def main():
    with urllib.request.urlopen(f"{BASE_URL}/health", timeout=5) as response:
        health = json.load(response)
    if not health.get("model_loaded"):
        sys.exit(f"Model not loaded: {health}")

    request = urllib.request.Request(
        f"{BASE_URL}/predict",
        data=json.dumps({"review": "Worst purchase ever, a complete disaster"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        prediction = json.load(response)
    if prediction.get("sentiment") != "negative":
        sys.exit(f"Unexpected prediction: {prediction}")

    print(f"Smoke test passed: {health} {prediction}")


if __name__ == "__main__":
    main()
