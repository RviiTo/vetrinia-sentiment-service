"""Send a mix of requests to the service so the Grafana dashboard has data to show.

Usage: python scripts/generate_traffic.py [--url http://localhost:8000] [--seconds 120]
"""

import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.request

REVIEWS = [
    "Best purchase ever, totally worth the money",
    "This product is amazing! I love it.",
    "Worst purchase ever, a complete disaster",
    "Terrible, a total waste of money.",
    "It was fine, nothing special",
    "Neither good nor bad",
    "The delivery was late and the box was broken",
    "asdfgh qwerty",
]
INVALID_PAYLOADS = [{"review": ""}, {}, {"review": 42}]


def post(url, payload):
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status
    except urllib.error.HTTPError as e:
        return e.code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--seconds", type=int, default=120)
    args = parser.parse_args()

    try:
        urllib.request.urlopen(f"{args.url}/health", timeout=5)
    except (urllib.error.URLError, OSError):
        sys.exit(f"Service not reachable at {args.url}. Is it running? (docker compose ps)")

    end = time.time() + args.seconds
    counts = {}
    while time.time() < end:
        if random.random() < 0.1:
            payload = random.choice(INVALID_PAYLOADS)
        else:
            payload = {"review": random.choice(REVIEWS)}
        status = post(f"{args.url}/predict", payload)
        counts[status] = counts.get(status, 0) + 1
        time.sleep(random.uniform(0.05, 0.3))

    print("Responses by status code:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
