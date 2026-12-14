# Real-Time Fraud Detection System using MLOps

MLOps Project 4 — M. Umer (SAP ID 70154603), The University of Lahore, MLOps (CS02125).

A Random Forest model (scikit-learn) classifies card transactions as **Fraudulent** or **Legitimate** in real
time. The model is tracked and versioned in **MLflow**, served by a **FastAPI** app in a **Docker** image,
deployed to a **Kubernetes** cluster (Deployment → **ReplicaSet** of 3 pods) that is provisioned with
**Terraform**, built/tested/deployed by **Jenkins** from this **GitHub** repository, and monitored with
**Prometheus** and **Grafana**.

![Architecture](docs/screenshots/web_architecture.png)

| Component | Implementation | Where |
|---|---|---|
| Dataset | OpenML 1597 "creditcard" (284,807 transactions, 492 frauds) | `src/get_data.py` |
| Model | `RandomForestClassifier`, class weights, F1 / ROC-AUC / PR-AUC | `src/train.py` |
| Tracking + registry | MLflow 3.18 server (Docker `p4-mlflow`), model `fraud-detection-rf`, alias `champion` | `scripts/mlflow.ps1`, `src/export_model.py` |
| API | FastAPI: `/predict`, `/predict/batch`, `/health`, `/model-info`, `/metrics` | `app/main.py`, `tests/` |
| Container | `python:3.11-slim`, non-root, health check | `Dockerfile` |
| IaC | Terraform: minikube cluster `p4-fraud`, namespaces, quota, limit ranges | `infra/` |
| Orchestration | Deployment (3 replicas → ReplicaSet), NodePort Service | `k8s/fraud-api/` |
| CI/CD | Jenkins (Docker `p4-jenkins`) + `Jenkinsfile` from this repo | `jenkins/`, `Jenkinsfile`, `scripts/jenkins.ps1` |
| Monitoring | Prometheus (Kubernetes service discovery, alert rules) + Grafana dashboard | `k8s/monitoring/` |
| Report | DOCX + PDF with screenshots of every step | `docs/report/` |

## URLs (all bound to 127.0.0.1)

| Service | URL |
|---|---|
| Fraud API (Swagger UI) | http://127.0.0.1:30080/docs |
| MLflow | http://127.0.0.1:5001 |
| Jenkins | http://127.0.0.1:8091/job/fraud-detection-cicd/ |
| Prometheus | http://127.0.0.1:30090 |
| Grafana | http://127.0.0.1:30300 (anonymous viewer; admin login `admin` / `admin`) |

## Results (verified on the laptop)

| Item | Result |
|---|---|
| Champion model | trained by Jenkins with 120 trees, depth 14 (version 6 in build #2; builds started by Poll SCM retrain it as a new version with the same metrics, e.g. version 8 in build #4) |
| Test metrics | F1 0.820, ROC-AUC 0.958, precision 0.880, recall 0.768 (55,133 test transactions) |
| Registry | 8+ versions; version 7 (Jenkins build #3, F1 0.800) passed the minimum gate but was not promoted |
| Kubernetes | Deployment `fraud-api` 3/3, image `fraud-api:1.0.<Jenkins build number>`, self-healing and load balancing checked |
| Jenkins | builds #2, #3 (manual) and #4 (started automatically by Poll SCM) SUCCESS, 9 stages, about 6-7 min, smoke tests passed |
| Load test | 2,179 requests in 7 min, split 718 / 727 / 732 over the 3 pods |
| Report | `docs/report/MLOps_Project_4_Fraud_Detection.pdf` / `.docx` |

## Requirements

Windows 10, Docker Desktop (WSL2), Python 3.10, Terraform ≥ 1.5, minikube 1.39, kubectl, 8 GB RAM.
Run `.ps1` scripts with `powershell -NoProfile -ExecutionPolicy Bypass -File <script>`.
Every PowerShell window first loads the project environment (own minikube home and kubeconfig, so other
clusters on the machine are not touched):

```powershell
. .\scripts\env.ps1
```

## 1. Python environment and data

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe src\get_data.py          # -> data\creditcard.csv (not in git)
```

## 2. MLflow tracking server + training

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mlflow.ps1     # http://127.0.0.1:5001
.\.venv\Scripts\python.exe src\train.py --n-estimators 150 --max-depth 16
.\.venv\Scripts\python.exe src\export_model.py --alias champion            # -> model\model.joblib + metadata.json
```

Each run logs parameters, metrics (precision, recall, F1, ROC-AUC, PR-AUC), a confusion matrix, feature
importances and the model, and registers a new version of `fraud-detection-rf`. The alias **`champion`**
moves to the new version only if it passes the quality gate (F1 ≥ 0.75, ROC-AUC ≥ 0.90) and is at least as
good as the current champion.

## 3. API, tests, Docker

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001         # http://127.0.0.1:8001/docs
docker build -t fraud-api:dev .
docker run -d --name p4-api-test -p 127.0.0.1:8000:8000 fraud-api:dev
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:8000
```

Example request / response:

```text
POST /predict  {"V1": -2.31, ..., "V28": 0.04, "Amount": 1.0}
-> {"prediction": "Fraudulent", "is_fraud": true, "fraud_probability": 0.9575,
    "threshold": 0.5, "model_version": "6", "served_by": "fraud-api-8dd7488c9-hnt49"}
```

A Postman collection is in `docs/fraud-api.postman_collection.json` (variable `base_url`).

## 4. Infrastructure with Terraform

```powershell
cd infra
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

Creates the minikube cluster `p4-fraud` (Docker driver, 2 CPU, 3 GB, node IP 192.168.60.2, NodePorts
30080/30090/30300 published on 127.0.0.1), the namespaces `fraud-detection` and `monitoring`, a
ResourceQuota and default container limits.

## 5. Kubernetes deployment (ReplicaSet with 3 pods)

```powershell
& minikube -p p4-fraud docker-env --shell powershell | Invoke-Expression   # build inside the cluster
docker build -t fraud-api:1.0.0 .
kubectl apply -k k8s\fraud-api
kubectl get deployment,replicaset,pods,service -n fraud-detection -o wide
.\.venv\Scripts\python.exe scripts\load_test.py --seconds 30    # requests are spread over the 3 pods
```

## 6. Monitoring

```powershell
kubectl apply -k k8s\monitoring
```

Prometheus finds the API pods through the Kubernetes API (`prometheus.io/scrape` annotations) and also
scrapes container CPU/memory (cAdvisor). Alert rules: fewer than 3 replicas up, p95 latency > 500 ms,
fraud rate > 20 %. Grafana is provisioned with the Prometheus datasource and the dashboard
"Fraud Detection API - Real-Time Monitoring" (replicas, predictions, fraud rate, latency, requests per
pod, CPU/memory per pod, probability distribution, deployed model version).

## 7. CI/CD with Jenkins

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\jenkins.ps1
```

Jenkins runs in Docker on the cluster's Docker network; the job `fraud-detection-cicd` uses the
`Jenkinsfile` from this repository (polls GitHub every 15 minutes, or *Build with Parameters*):

1. **Checkout** from GitHub
2. **Unit tests** (pytest, JUnit report)
3. **Validate IaC & manifests** (`terraform fmt/validate`, `kubectl apply --dry-run=server`)
4. **Train & register (MLflow)** — new model version, quality gate, alias `champion`
5. **Export champion model** from the registry
6. **Build Docker image** `fraud-api:1.0.<build>` in the cluster's Docker daemon
7. **Test image** (container health check)
8. **Deploy to Kubernetes** — rolling update of the 3 replicas (`maxUnavailable: 0`)
9. **Smoke test** through the Service: health, model version, known legitimate/fraud transactions

## Start everything again (e.g. after a reboot)

```powershell
. .\scripts\env.ps1
minikube start -p p4-fraud
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mlflow.ps1
docker start p4-jenkins
```

## Repository layout

```
app/            FastAPI service            k8s/fraud-api/    Deployment + Service
src/            data, training, export     k8s/monitoring/   Prometheus + Grafana
tests/          pytest + sample data       infra/            Terraform
scripts/        helper scripts             jenkins/          Jenkins image + job
docs/           report, screenshots, decisions, demo script, Postman collection
```

Not in git (see `.gitignore`): dataset, model binaries, `.venv`, Terraform state/plan, kubeconfigs and keys.
