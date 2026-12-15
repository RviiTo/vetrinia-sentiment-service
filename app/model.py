"""Safe loading and inference for the sentiment analysis model."""

import hashlib
import logging
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


class ModelIntegrityError(Exception):
    """The model file does not match the expected checksum."""


def compute_sha256(path: Path) -> str:
    """Compute the SHA256 digest of a file, reading it in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_expected_checksum(checksum_path: Path) -> str:
    """Read the expected checksum from a file in `sha256sum` format ("<hash>  <name>")."""
    content = checksum_path.read_text(encoding="utf-8").strip()
    if not content:
        raise ModelIntegrityError(f"Empty checksum file: {checksum_path}")
    return content.split()[0].lower()


def verify_checksum(model_path: Path, checksum_path: Path) -> None:
    """Raise ModelIntegrityError if the model does not match its checksum.

    Must be called BEFORE pickle.load: unpickling can execute arbitrary code,
    so we only ever load the exact file we expect.
    """
    expected = read_expected_checksum(checksum_path)
    actual = compute_sha256(model_path)
    if actual != expected:
        raise ModelIntegrityError(
            f"Checksum mismatch for {model_path.name}: "
            f"expected {expected}, got {actual}"
        )


class SentimentModel:
    """Thin wrapper around the serialized scikit-learn pipeline."""

    def __init__(self, pipeline):
        self._pipeline = pipeline
        self.classes = [str(c) for c in pipeline.classes_]

    @classmethod
    def load(cls, model_path: Path, checksum_path: Path) -> "SentimentModel":
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        if not checksum_path.exists():
            raise FileNotFoundError(f"Checksum file not found: {checksum_path}")

        verify_checksum(model_path, checksum_path)
        with open(model_path, "rb") as f:
            pipeline = pickle.load(f)  # noqa: S301 - integrity verified above

        logger.info("Model loaded from %s (classes: %s)", model_path, [str(c) for c in pipeline.classes_])
        return cls(pipeline)

    def predict(self, text: str) -> tuple[str, float]:
        """Return (sentiment, confidence) for a single review."""
        probabilities = self._pipeline.predict_proba([text])[0]
        best = int(probabilities.argmax())
        return self.classes[best], float(probabilities[best])
