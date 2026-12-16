"""Service configuration, read from environment variables with sensible defaults."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODEL_PATH = Path(
    os.getenv("MODEL_PATH", PROJECT_ROOT / "model" / "sentiment_analysis_model.pkl")
)
MODEL_CHECKSUM_PATH = Path(
    os.getenv("MODEL_CHECKSUM_PATH", f"{MODEL_PATH}.sha256")
)

# Upper bound on review length: protects the service from oversized payloads.
MAX_REVIEW_LENGTH = int(os.getenv("MAX_REVIEW_LENGTH", "5000"))

# With 3 classes, a prediction with no signal scores ~0.33.
LOW_CONFIDENCE_THRESHOLD = float(os.getenv("LOW_CONFIDENCE_THRESHOLD", "0.4"))

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
