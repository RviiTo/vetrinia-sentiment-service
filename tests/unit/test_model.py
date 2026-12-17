import shutil

import pytest

from app.config import MODEL_CHECKSUM_PATH, MODEL_PATH
from app.model import ModelIntegrityError, SentimentModel, verify_checksum


def test_model_matches_its_checksum():
    verify_checksum(MODEL_PATH, MODEL_CHECKSUM_PATH)


def test_tampered_model_is_rejected(tmp_path):
    model_copy = tmp_path / MODEL_PATH.name
    checksum_copy = tmp_path / MODEL_CHECKSUM_PATH.name
    shutil.copy(MODEL_PATH, model_copy)
    shutil.copy(MODEL_CHECKSUM_PATH, checksum_copy)
    with open(model_copy, "ab") as f:
        f.write(b"\x00")

    with pytest.raises(ModelIntegrityError):
        SentimentModel.load(model_copy, checksum_copy)


def test_predict_returns_label_and_confidence(model):
    sentiment, confidence = model.predict("This product is amazing! I love it.")
    assert sentiment in ("negative", "neutral", "positive")
    assert 0.0 <= confidence <= 1.0
