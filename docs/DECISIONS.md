# Decisions, problems and solutions

## Decisions

| Topic | Decision | Why |
|---|---|---|
| Dataset | OpenML dataset **1597 "creditcard"** (the ULB / Kaggle credit-card fraud data: 284,807 European card transactions from Sept. 2013, 492 frauds = 0.17 %, features V1–V28 = PCA components, `Amount`, label `Class`). Downloaded with `src/get_data.py` (`sklearn.datasets.fetch_openml`, no login). The OpenML copy has no `Time` column, so the model uses 29 features. | The PDF gives no dataset; this is the standard public fraud dataset and downloads without an account. Real data instead of synthetic. |
| Model | `RandomForestClassifier` (scikit-learn 1.7.2), `class_weight="balanced_subsample"`, stratified 80/20 split, threshold 0.5. Metrics: precision, recall, F1, ROC-AUC, PR-AUC (accuracy alone is meaningless at 0.17 % fraud). | Required by the assignment; class weights handle the imbalance. |
| Model promotion | Every training run registers a new version of `fraud-detection-rf`; alias **`champion`** moves to it only if F1 ≥ 0.75, ROC-AUC ≥ 0.90 and F1 ≥ current champion. | MLflow 3 replaced registry *stages* by *aliases*; a quality gate stops a worse model from being deployed. |
| MLflow | Server in Docker (`p4-mlflow`, image `ghcr.io/mlflow/mlflow:v3.18.1`), SQLite backend, proxied artifact store (`--serve-artifacts`), volume `p4-mlflow-data`, UI on 127.0.0.1:5001. | Runs independently of the cluster; Jenkins reaches it by name on the cluster's Docker network. Port 5000 left free (used by an older project). |
| API image | The API does not import MLflow: `src/export_model.py` downloads `models:/fraud-detection-rf@champion` and saves `model.joblib` + `metadata.json`, which the Dockerfile copies. | Small image (python:3.11-slim, ~134 MB content), fast start, no registry access needed at runtime; the image is immutable and traceable to a registry version. |
| Cluster | minikube (Docker driver) created by **Terraform** (`scott-the-programmer/minikube` provider) as profile `p4-fraud`: 2 CPUs, 3 GB RAM, fixed node IP 192.168.60.2, NodePorts 30080/30090/30300 published on **127.0.0.1 only**. Kubernetes provider creates namespaces `fraud-detection`, `monitoring`, a ResourceQuota and LimitRanges. | Same approach that worked in Project 3; NodePorts on localhost avoid fragile `kubectl port-forward` processes. |
| Isolation from old projects | `MINIKUBE_HOME=D:\p4-data\minikube`, `KUBECONFIG=D:\p4-data\kube\config` (`scripts/env.ps1`). All Docker objects start with `p4-` (or are named `fraud-api`). | The old cluster/kubeconfig in `~/.kube/config` and `D:\mlproject\minikube` are never touched. |
| ReplicaSet | Deployment `fraud-api` with `replicas: 3` → Kubernetes creates a ReplicaSet with 3 pods; rolling updates with `maxUnavailable: 0`. Self-healing is shown by deleting a pod. | A Deployment manages ReplicaSets (and gives rolling updates / rollback), which is the recommended way to run a ReplicaSet. |
| Images in the cluster | Images are built directly in the cluster node's Docker daemon (`minikube docker-env` locally; `DOCKER_HOST=tcp://192.168.60.2:2376` with TLS certs in Jenkins), `imagePullPolicy: IfNotPresent`. | No image registry/Docker Hub account needed. |
| Jenkins | Container `p4-jenkins` (image `p4-jenkins:local` = jenkins/jenkins:lts + Python venv, Docker CLI, kubectl, Terraform), UI 127.0.0.1:8091, no setup wizard and no login (local demo only, bound to localhost). Job `fraud-detection-cicd` = *Pipeline script from SCM* using the `Jenkinsfile` from the GitHub repo; Poll SCM every 15 min because GitHub cannot send webhooks to 127.0.0.1. | Real GitHub → Jenkins flow without exposing the laptop to the internet. |
| Monitoring | Prometheus v3.7.3 + Grafana 12.3.0 in namespace `monitoring` (plain manifests via Kustomize, no Helm — Helm is not installed and the charts need more memory). Prometheus discovers the API pods through Kubernetes service discovery (`prometheus.io/scrape` annotations) and scrapes cAdvisor through the API server for CPU/memory. Grafana datasource + dashboard are provisioned from ConfigMaps. Grafana: anonymous **Viewer** access, admin login is Grafana's default `admin` / `admin`. | Light-weight, fully declarative, fits in 3 GB with the 3 API pods. |
| Resource limits | API pod 100m/160Mi request, 500m/320Mi limit; Prometheus ≤450Mi, Grafana ≤300Mi; minikube 3 GB; Jenkins 1.5 GB (JVM 384 MB); MLflow 700 MB. | 8 GB laptop. |

## Problems faced and solutions

| # | Problem | Root cause | Solution |
|---|---|---|---|
| 1 | Only 0.9 GB RAM free at the start. | Project 3's minikube cluster `mlops` (4.5 GB) and `mlops-jenkins` were still running. | Stopped (not deleted) with `minikube stop -p mlops` and `docker stop mlops-jenkins` (allowed by the instructions). |
| 2 | After `minikube stop -p mlops`, `~/.kube/config` was empty. | `minikube stop` removes the profile's context from the kubeconfig by default (unless `--keep-context-active`). | Restored the file byte-for-byte from the backup taken before (`D:\p4-data\backup\kube-config.before-p4`); this project uses its own `KUBECONFIG`. |
| 3 | MLflow container restarted in a loop (`Connection reset`/empty reply). | MLflow 3.18 starts a background job executor (Huey workers) that used the whole 700 MB memory limit → OOM kill. | `MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false` (not needed for tracking/registry); memory now ~370 MB. |
| 4 | `UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f3c3'` at the end of a run. | MLflow prints emoji ("🏃 View run …"); the Windows console code page cp1252 cannot encode it. | `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` in the scripts. |
| 5 | `ModuleNotFoundError: No module named 'skops'` in `mlflow.sklearn.log_model`. | MLflow 3.18 saves scikit-learn models with the safer *skops* format by default. | Added `skops==0.16.0` to `requirements-train.txt`. |
| 6 | `The saved sklearn model references untrusted types ... sklearn.tree._tree.Tree`. | skops only loads known-safe types; tree structures must be explicitly trusted. | `skops_trusted_types=["sklearn.tree._tree.Tree"]` — safe because the model is created by our own training script. |
| 7 | NodePorts were published on `0.0.0.0` although `listen_address = "127.0.0.1"`. | The provider's `listen_address` does not apply to the extra `ports`. | Port spec `127.0.0.1:30080:30080` etc.; cluster recreated (`terraform destroy` + `apply`). |
| 8 | `terraform destroy` failed: `Failed to read namespace ... connection refused`. | The kubernetes provider is configured from attributes of the minikube cluster that is being replaced in the same run. | `terraform state rm` for the in-cluster resources (they disappear with the cluster), then destroy/apply. In normal use `plan`/`apply` work without this. |
| 9 | Prometheus metrics registered twice in the unit tests. | Reloading the app module re-registered the Prometheus collectors. | The app reads `MODEL_DIR` at start-up (lifespan) instead of import time, so tests import it once. |
| 10 | Recreating the cluster: `terraform destroy` → `Kubernetes delete error`, namespaces stuck in `Terminating`. | The `metrics-server` addon was not ready (1 s probes timed out on the busy 2-CPU node), so the API group `metrics.k8s.io` failed discovery and namespace deletion waited for it. | Removed in-cluster resources from state, destroyed the cluster, and dropped the `metrics-server` addon (Prometheus gets CPU/memory from cAdvisor). |
| 11 | First request to the container in a screenshot failed: `The underlying connection was closed`. | Requests were sent while uvicorn was still starting on the busy laptop. | `scripts/predict.ps1` waits for `/health` first. |
| 12 | `predict.ps1` always reached the same pod. | PowerShell reuses the HTTP keep-alive connection; a Kubernetes Service balances per TCP connection. | `Invoke-RestMethod -DisableKeepAlive`; the Python load test opens a new connection per request (even split 48/43/44). |
| 13 | 3 time-outs in the first load test. | It ran while Prometheus and Grafana were starting on the 2-CPU node. | Re-run after start-up: 135/135 correct, 0 errors. |
| 14 | Terraform separator line garbled (`ΓöÇΓöÇ…`) in a screenshot. | PowerShell 5.1 decodes piped UTF-8 output of native tools with the OEM code page. | `[Console]::OutputEncoding = UTF8` in `scripts/env.ps1`. |
| 15 | Jenkins build #1 failed: `train.py: error: argument --n-estimators: expected one argument`. | In the first build of a parameterized Jenkinsfile the parameters are not registered yet, so the environment variables are empty. | Use Groovy defaults `${params.N_ESTIMATORS ?: '120'}`; build #2 succeeded. |
| 16 | Jenkins `docker build` prints "legacy builder is deprecated". | The `docker:29-cli` binary copied into the Jenkins image has no buildx plugin. | Harmless (the classic builder works with the remote daemon); left as is to keep the Jenkins image small. |
| 17 | Grafana panels "Memory per pod" and "CPU per pod" showed *No data*. | The cAdvisor of the minikube node (Docker runtime via cri-dockerd) only exports pod-level cgroup series without a `container` label, so `container="api"` matched nothing (checked with a Prometheus query). | Panels filter on `pod=~"fraud-api-.*"` instead. |
| 18 | `docker build` output appeared in red in the PowerShell screenshots. | BuildKit writes its progress to stderr; PowerShell 5.1 shows redirected native stderr as error records. | `cmd /c "docker build --progress=plain ... 2>&1"` merges the streams inside cmd. |
| 19 | Web screenshots of Prometheus/Grafana showed "Loading…". | The single-page apps need longer than a fixed wait on the busy laptop. | The capture waits in JavaScript until all dashboard panels exist, then 6 s more. |
| 20 | Some figure captions were printed on the page after their image. | Tall screenshots + caption did not fit on the rest of the page. | `build_report.py` sets *keep with next* on the image paragraph and limits the image height. |

## Created outside the project folder

| What | Name / path | Remove with |
|---|---|---|
| Folder | `D:\p4-data\` (minikube home for this project incl. preload cache copied from the old project, kubeconfig, Jenkins kubeconfig + Docker TLS certs, kubeconfig backup) | `Remove-Item -Recurse D:\p4-data` (after deleting the cluster) |
| minikube cluster | profile `p4-fraud` (Docker container `p4-fraud`, network `p4-fraud`, volume `p4-fraud`) | `cd infra; terraform destroy` |
| Docker container | `p4-mlflow` (+ volume `p4-mlflow-data`, image `ghcr.io/mlflow/mlflow:v3.18.1`) | `docker rm -f p4-mlflow; docker volume rm p4-mlflow-data` |
| Docker container | `p4-jenkins` (+ volume `p4-jenkins-home`, image `p4-jenkins:local`; `jenkins/jenkins:lts` and `docker:29-cli` used as build stages) | `docker rm -f p4-jenkins; docker volume rm p4-jenkins-home; docker rmi p4-jenkins:local` |
| Docker image | `fraud-api:dev` (test build on Docker Desktop) | `docker rmi fraud-api:dev` |
| Images inside the cluster | `fraud-api:*`, `prom/prometheus:v3.7.3`, `grafana/grafana:12.3.0` | removed with the cluster |
| Temp | Edge screenshot profiles / console capture scripts in `%TEMP%` (deleted by the tools) | – |

## Stopped (not deleted) old resources

| Resource | Stopped with | Start again with |
|---|---|---|
| minikube cluster `mlops` (Project 3) | `$env:MINIKUBE_HOME='D:\mlproject\minikube'; minikube stop -p mlops` | `$env:MINIKUBE_HOME='D:\mlproject\minikube'; minikube start -p mlops` |
| Docker container `mlops-jenkins` | `docker stop mlops-jenkins` | `docker start mlops-jenkins` |

## Left for me

- Review and submit the report (`docs/report/`). Cover details (instructor, date) follow the Assignment 3 template and today's date.
- Postman is not installed, so the Postman collection was validated as JSON but not run in Postman (the same requests were tested with PowerShell and Swagger UI).
- Start the stopped Project 3 resources again when needed (commands above).
- Full overview: `docs/MORNING_SUMMARY.md`.
