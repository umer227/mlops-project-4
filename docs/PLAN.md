# Plan: Real-Time Fraud Detection System using MLOps (Project 4)

## Assignment (from the PDF architecture diagram)

User/Client -> FastAPI (Fraud Prediction API) -> ML model (Random Forest, scikit-learn) -> MLflow (tracking + registry)
-> Docker container -> Kubernetes cluster -> ReplicaSet (multiple pods, HA).
Terraform (IaC) provisions the cluster; GitHub -> Jenkins CI/CD (build, test, deploy) deploys to the cluster;
Prometheus monitors the cluster/API and Grafana visualises it.

## Machine (checked 2026-12-13)

| Item | Value |
|---|---|
| CPU | Intel i7-7700HQ, 4 cores / 8 threads |
| RAM | 7.8 GB total, only ~0.9 GB free at start (old minikube `mlops` + `mlops-jenkins` running) |
| Disk | C: 9.3 GB free (keep data off C:), D: 57.7 GB free |
| Docker | Docker Desktop 29.10 (WSL2, VM limit 6 GB via .wslconfig, data on D:\DockerData) |
| Tools | Python 3.10 + 3.14, minikube 1.39, kubectl 1.36, Terraform 1.17.3, git 2.55, Edge, Word 2013 |
| Missing | gh, helm, kind, java, node (not needed) |

## Steps

1. **Dataset** – OpenML "creditcard" (id 1597, the ULB/Kaggle credit-card fraud data, 284,807 transactions,
   492 frauds). Saved to `data/creditcard.csv` (git-ignored).
2. **MLflow server** – Docker container `p4-mlflow` (127.0.0.1:5001), SQLite backend + artifact store in volume
   `p4-mlflow-data`, on the minikube Docker network so Jenkins can reach it.
3. **Training** – `src/train.py`: stratified split, Random Forest (class_weight balanced), metrics
   (precision, recall, F1, ROC-AUC, PR-AUC), confusion matrix + feature importance artefacts, log to MLflow,
   register `fraud-detection-rf`, quality gate, alias `champion`.
4. **FastAPI** – `app/main.py`: `/predict` returns Fraudulent / Legitimate + probability, `/predict/batch`,
   `/health`, `/model-info`, Prometheus `/metrics`. Model exported from the registry (`src/export_model.py`).
5. **Tests** – pytest with FastAPI TestClient.
6. **Docker** – `Dockerfile` (python:3.11-slim, non-root, healthcheck), image `fraud-api`.
7. **Terraform** – minikube provider creates cluster `p4-fraud` (2 CPU, ~3 GB, NodePorts published on
   127.0.0.1), kubernetes provider creates namespaces `fraud-detection`, `monitoring` + resource quota.
8. **Kubernetes** – Deployment `fraud-api` (replicas 3 -> ReplicaSet of 3 pods), NodePort Service,
   probes, small limits; show self-healing and load-balancing.
9. **Prometheus + Grafana** – in namespace `monitoring`; Prometheus discovers the API pods via Kubernetes
   service discovery; Grafana provisioned with datasource + dashboard.
10. **Jenkins** – container `p4-jenkins` (127.0.0.1:8091), job from the GitHub repo `Jenkinsfile`:
    Checkout -> Unit tests -> Validate (Terraform/K8s) -> Train & register (MLflow) -> Export model ->
    Build image -> Deploy (rolling update) -> Smoke test.
11. **Report** – screenshots of real PowerShell windows and browser UIs, DOCX + PDF in `docs/report/`.
12. **GitHub** – README, .gitignore, credential scan, push to https://github.com/umer227/mlops-project-4.
13. **Docs** – Postman collection, DEMO_SCRIPT.md, DECISIONS.md, MORNING_SUMMARY.md.

## Memory budget (8 GB laptop)

Old cluster and old Jenkins are stopped (not deleted). New stack: minikube 3 GB (3 API pods x ~150 MB,
Prometheus ~200 MB, Grafana ~100 MB), Jenkins 1.5 GB, MLflow 0.4 GB.
