import pytest

from tests.helpers import REFERENCE_REVIEWS, metric

pytestmark = pytest.mark.integration


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True}


def test_predict_response_format(client):
    response = client.post("/predict", json={"review": "This product is amazing! I love it."})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"sentiment", "confidence"}
    assert 0.0 <= body["confidence"] <= 1.0


@pytest.mark.parametrize("review, expected", REFERENCE_REVIEWS)
def test_predict_reference_reviews(client, review, expected):
    response = client.post("/predict", json={"review": review})
    assert response.status_code == 200
    assert response.json()["sentiment"] == expected


@pytest.mark.parametrize("payload", [{"review": ""}, {}, {"review": 42}])
def test_predict_invalid_payload(client, payload):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert response.json()["error"] == "Invalid request"


def test_predict_model_failure_returns_500(client, broken_model):
    response = client.post("/predict", json={"review": "anything"})
    assert response.status_code == 500


def test_metrics_endpoint(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "prediction_errors_total" in response.text


def test_prediction_updates_metrics(client):
    before = metric("predictions_total", {"sentiment": "negative"})
    client.post("/predict", json={"review": "Worst purchase ever, a complete disaster"})
    assert metric("predictions_total", {"sentiment": "negative"}) == before + 1


def test_validation_error_updates_metrics(client):
    before = metric("prediction_errors_total", {"type": "validation"})
    client.post("/predict", json={"review": ""})
    assert metric("prediction_errors_total", {"type": "validation"}) == before + 1
