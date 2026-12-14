"""Train the Random Forest fraud model, track it in MLflow and register it in the Model Registry.

Usage (local):
    .venv\\Scripts\\python.exe src\\train.py --n-estimators 100 --max-depth 12

Environment: MLFLOW_TRACKING_URI (default http://127.0.0.1:5001)

Promotion policy: every run registers a new version of `fraud-detection-rf`. The alias `champion`
(the version that is deployed) moves to the new version only if it passes the quality gate
(F1 >= --min-f1 and ROC-AUC >= --min-auc) and its F1 is not worse than the current champion's.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import matplotlib

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
os.environ.setdefault("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")  # it prints emoji

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import mlflow  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from mlflow.models import infer_signature  # noqa: E402
from mlflow.tracking import MlflowClient  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    ConfusionMatrixDisplay,
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split  # noqa: E402

FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]
TARGET = "Class"
MODEL_NAME = "fraud-detection-rf"
EXPERIMENT = "fraud-detection"
ALIAS = "champion"


def load_data(path: str):
    df = pd.read_csv(path)
    missing = [c for c in FEATURES + [TARGET] if c not in df.columns]
    if missing:
        raise SystemExit(f"columns missing in {path}: {missing}")
    before = len(df)
    df = df.dropna(subset=FEATURES + [TARGET]).drop_duplicates()
    print(f"loaded {before} rows, {len(df)} after dropping NA/duplicates; frauds: {int(df[TARGET].sum())}")
    return df[FEATURES].to_numpy(dtype=np.float64), df[TARGET].to_numpy(dtype=np.int64)


def evaluate(model, X, y, threshold):
    proba = model.predict_proba(X)[:, 1]
    pred = (proba >= threshold).astype(int)
    return {
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred, zero_division=0),
        "f1": f1_score(y, pred, zero_division=0),
        "roc_auc": roc_auc_score(y, proba),
        "pr_auc": average_precision_score(y, proba),
    }, pred


def main():
    sys.stdout.reconfigure(line_buffering=True, errors="replace")  # keep output order in the console
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/creditcard.csv")
    ap.add_argument("--n-estimators", type=int, default=100)
    ap.add_argument("--max-depth", type=int, default=12)
    ap.add_argument("--min-samples-leaf", type=int, default=2)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--n-jobs", type=int, default=-1)
    ap.add_argument("--min-f1", type=float, default=0.75)
    ap.add_argument("--min-auc", type=float, default=0.90)
    ap.add_argument("--run-name", default=None)
    ap.add_argument("--source", default=os.environ.get("TRAIN_SOURCE", "local"))
    a = ap.parse_args()

    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5001"))
    mlflow.set_experiment(EXPERIMENT)

    X, y = load_data(a.data)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    print(f"train {X_tr.shape}, test {X_te.shape}")

    params = {
        "n_estimators": a.n_estimators,
        "max_depth": a.max_depth,
        "min_samples_leaf": a.min_samples_leaf,
        "class_weight": "balanced_subsample",
        "random_state": 42,
    }
    run_name = a.run_name or f"rf-{a.n_estimators}trees-depth{a.max_depth}"
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.set_tags({"source": a.source, "model_type": "RandomForestClassifier", "dataset": "OpenML 1597 creditcard"})
        mlflow.log_params({**params, "threshold": a.threshold, "test_size": 0.2,
                           "n_train": len(y_tr), "n_test": len(y_te), "n_features": X.shape[1]})

        t0 = time.time()
        model = RandomForestClassifier(**params, n_jobs=a.n_jobs)
        model.fit(X_tr, y_tr)
        train_sec = time.time() - t0
        model.n_jobs = 1  # serving: one core per pod

        metrics, pred = evaluate(model, X_te, y_te, a.threshold)
        metrics["train_seconds"] = train_sec
        mlflow.log_metrics(metrics)
        print(json.dumps({k: round(v, 4) for k, v in metrics.items()}, indent=2))

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            cm = confusion_matrix(y_te, pred)
            ConfusionMatrixDisplay(cm, display_labels=["Legitimate", "Fraudulent"]).plot(cmap="Blues", values_format="d")
            plt.title("Confusion matrix (test set)")
            plt.tight_layout()
            plt.savefig(tmp / "confusion_matrix.png", dpi=110)
            plt.close("all")

            imp = pd.Series(model.feature_importances_, index=FEATURES).sort_values(ascending=False)
            imp.to_csv(tmp / "feature_importance.csv", header=["importance"])
            imp.head(15)[::-1].plot.barh(figsize=(6, 5), color="#4C72B0")
            plt.title("Top 15 feature importances")
            plt.tight_layout()
            plt.savefig(tmp / "feature_importance.png", dpi=110)
            plt.close("all")

            (tmp / "classification_report.txt").write_text(
                classification_report(y_te, pred, target_names=["Legitimate", "Fraudulent"], digits=4))
            mlflow.log_artifacts(str(tmp), artifact_path="evaluation")

        signature = infer_signature(X_te[:5], model.predict_proba(X_te[:5]))
        info = mlflow.sklearn.log_model(model, name="model", signature=signature,
                                        input_example=X_te[:2], registered_model_name=MODEL_NAME,
                                        # model created by this script -> its tree structures are trusted
                                        skops_trusted_types=["sklearn.tree._tree.Tree"])
        print("run id:", run.info.run_id)
        print(f"run URL: {mlflow.get_tracking_uri()}/#/experiments/{run.info.experiment_id}/runs/{run.info.run_id}")

    client = MlflowClient()
    version = info.registered_model_version
    for k, v in {"f1": metrics["f1"], "roc_auc": metrics["roc_auc"], "threshold": a.threshold,
                 "features": ",".join(FEATURES), "source": a.source}.items():
        client.set_model_version_tag(MODEL_NAME, version, k, str(v))
    client.update_model_version(MODEL_NAME, version,
                                description=f"RandomForest {params}; test F1={metrics['f1']:.4f}, ROC-AUC={metrics['roc_auc']:.4f}")

    passed = metrics["f1"] >= a.min_f1 and metrics["roc_auc"] >= a.min_auc
    try:
        champ = client.get_model_version_by_alias(MODEL_NAME, ALIAS)
        champ_f1 = float(champ.tags.get("f1", 0))
    except Exception:  # noqa: BLE001 - no champion yet
        champ, champ_f1 = None, -1.0
    client.set_model_version_tag(MODEL_NAME, version, "quality_gate", "passed" if passed else "failed")
    if passed and metrics["f1"] >= champ_f1:
        client.set_registered_model_alias(MODEL_NAME, ALIAS, version)
        print(f"Registered {MODEL_NAME} version {version}: quality gate passed -> alias '{ALIAS}'")
    else:
        why = "quality gate failed" if not passed else f"F1 lower than champion v{champ.version} ({champ_f1:.4f})"
        print(f"Registered {MODEL_NAME} version {version}: not promoted ({why})")


if __name__ == "__main__":
    main()
