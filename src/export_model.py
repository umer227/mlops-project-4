"""Download the deployed model (alias `champion`) from the MLflow Model Registry into model/.

The FastAPI image only needs model/model.joblib + model/metadata.json, so it does not depend on MLflow.

    .venv\\Scripts\\python.exe src\\export_model.py [--alias champion] [--out model]
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
os.environ.setdefault("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")  # it prints emoji
import joblib  # noqa: E402
import mlflow  # noqa: E402
from mlflow.tracking import MlflowClient  # noqa: E402

MODEL_NAME = "fraud-detection-rf"


def main():
    sys.stdout.reconfigure(line_buffering=True, errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", default="champion")
    ap.add_argument("--out", default="model")
    a = ap.parse_args()

    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5001"))
    client = MlflowClient()
    mv = client.get_model_version_by_alias(MODEL_NAME, a.alias)
    run = client.get_run(mv.run_id)
    uri = f"models:/{MODEL_NAME}@{a.alias}"
    model = mlflow.sklearn.load_model(uri)  # trusted types are stored with the model at log time

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out / "model.joblib", compress=3)
    meta = {
        "model_name": MODEL_NAME,
        "model_version": mv.version,
        "alias": a.alias,
        "run_id": mv.run_id,
        "features": mv.tags["features"].split(","),
        "threshold": float(mv.tags.get("threshold", 0.5)),
        "metrics": {k: round(v, 4) for k, v in run.data.metrics.items()},
        "params": run.data.params,
    }
    (out / "metadata.json").write_text(json.dumps(meta, indent=2))
    size = (out / "model.joblib").stat().st_size / 1e6
    print(f"exported {uri}: version {mv.version}, run {mv.run_id[:12]}")
    print(f"saved {out / 'model.joblib'} ({size:.1f} MB) and {out / 'metadata.json'}")
    print(f"test metrics: F1={meta['metrics'].get('f1')}  ROC-AUC={meta['metrics'].get('roc_auc')}")


if __name__ == "__main__":
    main()
