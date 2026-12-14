"""Unit tests for the FastAPI fraud detection service.

A small Random Forest is trained on synthetic data in a temp folder, so the tests do not need the
real model, the dataset or MLflow (they run in Jenkins before training).
"""
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import RandomForestClassifier

FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]
SAMPLES = json.loads((Path(__file__).parent / "sample_transactions.json").read_text())


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("model")
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, len(FEATURES)))
    y = (X[:, 13] < -1.2).astype(int)            # "fraud" when V14 is very negative
    S = [[t[f] for f in FEATURES] for t in SAMPLES["legitimate"] + SAMPLES["fraudulent"]]
    X = np.vstack([X, S * 20])
    y = np.concatenate([y, ([0] * len(SAMPLES["legitimate"]) + [1] * len(SAMPLES["fraudulent"])) * 20])
    model = RandomForestClassifier(n_estimators=20, random_state=0).fit(X, y)
    joblib.dump(model, d / "model.joblib")
    (d / "metadata.json").write_text(json.dumps(
        {"model_name": "fraud-detection-rf", "model_version": "test", "threshold": 0.5, "features": FEATURES}))

    os.environ["MODEL_DIR"] = str(d)
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["model_version"] == "test"


def test_predict_legitimate(client):
    r = client.post("/predict", json=SAMPLES["legitimate"][0])
    assert r.status_code == 200
    body = r.json()
    assert body["prediction"] == "Legitimate"
    assert body["is_fraud"] is False
    assert 0.0 <= body["fraud_probability"] < 0.5


def test_predict_fraudulent(client):
    r = client.post("/predict", json=SAMPLES["fraudulent"][0])
    assert r.status_code == 200
    assert r.json()["prediction"] == "Fraudulent"
    assert r.json()["fraud_probability"] >= 0.5


def test_batch(client):
    txs = SAMPLES["legitimate"] + SAMPLES["fraudulent"]
    r = client.post("/predict/batch", json={"transactions": txs})
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 4
    assert body["fraudulent"] == 2


def test_validation_error(client):
    bad = dict(SAMPLES["legitimate"][0])
    del bad["V1"]
    assert client.post("/predict", json=bad).status_code == 422
    neg = dict(SAMPLES["legitimate"][0], Amount=-5)
    assert client.post("/predict", json=neg).status_code == 422


def test_metrics_exposed(client):
    client.post("/predict", json=SAMPLES["legitimate"][0])
    text = client.get("/metrics").text
    assert "fraud_api_predictions_total" in text
    assert "fraud_api_request_latency_seconds" in text
    assert 'fraud_api_model_info{model_name="fraud-detection-rf",model_version="test"} 1.0' in text
