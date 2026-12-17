import pytest
from fastapi.testclient import TestClient

from app.config import MODEL_CHECKSUM_PATH, MODEL_PATH
from app.main import app
from app.model import SentimentModel


@pytest.fixture(scope="session")
def model():
    return SentimentModel.load(MODEL_PATH, MODEL_CHECKSUM_PATH)


@pytest.fixture(scope="session")
def client():
    # Entering the context runs the lifespan (model loading).
    # raise_server_exceptions=False: we want the 500 response, not the exception.
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def broken_model(client, monkeypatch):
    def failing_predict(text):
        raise RuntimeError("inference failed")

    monkeypatch.setattr(client.app.state.model, "predict", failing_predict)
