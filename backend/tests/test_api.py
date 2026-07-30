"""
Unit Tests for FastAPI Backend Endpoints using TestClient.
"""

import pytest
import sys
import os
from fastapi.testclient import TestClient

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from main import app
from dataset.generate_sample_dataset import generate_datasets
from model.train import train_and_select_best_model

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_environment():
    """Ensure trained models exist for API testing."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_file = os.path.join(base_dir, "saved_models", "fake_news_model.joblib")
    if not os.path.exists(model_file):
        generate_datasets()
        train_and_select_best_model()


def test_health_endpoints():
    response_root = client.get("/")
    assert response_root.status_code == 200
    assert response_root.json()["status"] == "online"

    response_health = client.get("/health")
    assert response_health.status_code == 200
    assert response_health.json()["status"] == "healthy"


def test_predict_endpoint_valid():
    payload = {
        "text": "GENEVA (Reuters) - Representatives from over 190 countries finalized a climate agreement aimed at accelerating solar and wind power deployment."
    }
    res = client.post("/predict", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert json_data["status"] == "success"
    assert "prediction" in json_data["data"]
    assert "confidence" in json_data["data"]


def test_predict_endpoint_invalid_short():
    payload = {"text": "A"}
    res = client.post("/predict", json=payload)
    assert res.status_code == 422 or res.status_code == 400


def test_history_endpoints():
    # Make a prediction first
    client.post("/predict", json={
        "text": "LONDON (Reuters) - Major global central banks signaled a cautious approach to monetary policy."
    })

    res_history = client.get("/history?page=1&limit=5")
    assert res_history.status_code == 200
    assert "data" in res_history.json()
    assert "pagination" in res_history.json()


def test_csv_export():
    res = client.get("/history/export")
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
