"""Real-time fraud detection API (FastAPI).

POST /predict        one transaction  -> {"prediction": "Fraudulent" | "Legitimate", ...}
POST /predict/batch  many transactions
GET  /health         liveness / readiness (model loaded)
GET  /model-info     model name, registry version, metrics
GET  /metrics        Prometheus metrics
"""
import json
import os
import socket
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, ConfigDict, Field

DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[1] / "model"
POD = os.environ.get("POD_NAME", socket.gethostname())
FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]

# ---- Prometheus metrics -------------------------------------------------------
REQUESTS = Counter("fraud_api_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("fraud_api_request_latency_seconds", "Request latency", ["endpoint"],
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))
PREDICTIONS = Counter("fraud_api_predictions_total", "Predictions by result", ["result"])
FRAUD_PROBA = Histogram("fraud_api_fraud_probability", "Predicted fraud probability",
                        buckets=(0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0))
MODEL_INFO = Gauge("fraud_api_model_info", "Loaded model", ["model_name", "model_version"])


class Transaction(BaseModel):
    """One card transaction: PCA components V1..V28 and the amount."""
    model_config = ConfigDict(json_schema_extra={"example": {
        **{f"V{i}": 0.0 for i in range(1, 29)}, "Amount": 149.62}})
    V1: float
    V2: float
    V3: float
    V4: float
    V5: float
    V6: float
    V7: float
    V8: float
    V9: float
    V10: float
    V11: float
    V12: float
    V13: float
    V14: float
    V15: float
    V16: float
    V17: float
    V18: float
    V19: float
    V20: float
    V21: float
    V22: float
    V23: float
    V24: float
    V25: float
    V26: float
    V27: float
    V28: float
    Amount: float = Field(ge=0)


class Prediction(BaseModel):
    prediction: str
    is_fraud: bool
    fraud_probability: float
    threshold: float
    model_version: str
    served_by: str


class BatchRequest(BaseModel):
    transactions: List[Transaction] = Field(min_length=1, max_length=1000)


class BatchResponse(BaseModel):
    count: int
    fraudulent: int
    predictions: List[Prediction]


class FraudModel:
    def __init__(self, model_dir: Path):
        self.model = joblib.load(model_dir / "model.joblib")
        meta_file = model_dir / "metadata.json"
        self.meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
        self.version = str(self.meta.get("model_version", "unknown"))
        self.threshold = float(self.meta.get("threshold", 0.5))
        self.features = self.meta.get("features", FEATURES)

    def predict(self, txs: List[Transaction]) -> List[Prediction]:
        X = np.array([[getattr(t, f) for f in self.features] for t in txs], dtype=np.float64)
        proba = self.model.predict_proba(X)[:, 1]
        out = []
        for p in proba:
            fraud = bool(p >= self.threshold)
            label = "Fraudulent" if fraud else "Legitimate"
            PREDICTIONS.labels(label).inc()
            FRAUD_PROBA.observe(float(p))
            out.append(Prediction(prediction=label, is_fraud=fraud, fraud_probability=round(float(p), 4),
                                  threshold=self.threshold, model_version=self.version, served_by=POD))
        return out


state = {}


@asynccontextmanager
async def lifespan(_app):
    state["model"] = FraudModel(Path(os.environ.get("MODEL_DIR", DEFAULT_MODEL_DIR)))
    m = state["model"]
    MODEL_INFO.labels(m.meta.get("model_name", "fraud-detection-rf"), m.version).set(1)
    yield
    state.clear()


app = FastAPI(title="Real-Time Fraud Detection API", lifespan=lifespan,
              description="Random Forest (scikit-learn) model from the MLflow Model Registry. "
                          "Classifies a card transaction as Fraudulent or Legitimate.",
              version="1.0.0")


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    path = request.url.path
    if path != "/metrics":
        LATENCY.labels(path).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    return response


def model() -> FraudModel:
    if "model" not in state:
        raise HTTPException(503, "model not loaded")
    return state["model"]


@app.get("/")
def root():
    return {"service": "fraud-detection-api", "docs": "/docs", "served_by": POD}


@app.get("/health")
def health():
    m = model()
    return {"status": "ok", "model_version": m.version, "pod": POD}


@app.get("/model-info")
def model_info():
    m = model()
    return {"pod": POD, **m.meta}


@app.post("/predict", response_model=Prediction)
def predict(tx: Transaction):
    return model().predict([tx])[0]


@app.post("/predict/batch", response_model=BatchResponse)
def predict_batch(req: BatchRequest):
    preds = model().predict(req.transactions)
    return BatchResponse(count=len(preds), fraudulent=sum(p.is_fraud for p in preds), predictions=preds)


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)
