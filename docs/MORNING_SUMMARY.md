# Morning summary – MLOps Project 4 (Real-Time Fraud Detection)

Everything in the assignment diagram was built, run and checked on this laptop. Nothing old was deleted or changed
(see "Outside the project folder" below for the two old things that were **stopped**).

## Main results

| Deliverable | Where | Status |
|---|---|---|
| Report (Word + PDF, 44 pages, 42 figures, cover with repo link) | `docs/report/MLOps_Project_4_Fraud_Detection.docx` / `.pdf` | done, every page checked |
| GitHub repository (public) | https://github.com/umer227/mlops-project-4 | pushed to `main` |
| README, demo script, decisions | `README.md`, `docs/DEMO_SCRIPT.md`, `docs/DECISIONS.md` | done |
| Postman collection | `docs/fraud-api.postman_collection.json` (variable `base_url`) | JSON validated; not run in Postman (not installed) |
| Screenshots (real PowerShell windows + browser captures of the web UIs) | `docs/screenshots/` | all looked at; bad ones were taken again |

## What runs now (all only on 127.0.0.1)

| Service | URL | Login |
|---|---|---|
| Fraud API (Swagger UI) | http://127.0.0.1:30080/docs | none |
| MLflow (tracking + Model Registry) | http://127.0.0.1:5001 | none |
| Jenkins (job `fraud-detection-cicd`) | http://127.0.0.1:8091/job/fraud-detection-cicd/ | none (local demo, login disabled) |
| Prometheus | http://127.0.0.1:30090 | none |
| Grafana dashboard | http://127.0.0.1:30300/d/fraud-api | anonymous viewer; admin = `admin` / `admin` (Grafana default) |

Memory in use now: minikube `p4-fraud` ~1.7 GB (limit 3 GB), `p4-jenkins` ~1.3 GB (limit 1.5 GB), `p4-mlflow` ~0.4 GB.
If you do not need Jenkins, `docker stop p4-jenkins` frees 1.3 GB.

## What was verified (real output, see report)

- **Dataset:** OpenML 1597 "creditcard" (284,807 transactions, 492 frauds), downloaded without login.
- **Model / MLflow:** 7 registered versions of `fraud-detection-rf`; quality gate + alias `@champion`.
  Version 6 (Jenkins build #2): F1 0.820, ROC-AUC 0.958, precision 0.880, recall 0.768 → became champion.
  Version 7 (Jenkins build #3, smaller forest, F1 0.800) was registered but correctly **not** promoted.
  Version 8 (Jenkins build #4, same settings as v6 → same F1) became champion because the rule is "F1 ≥ champion".
- **API:** 6 unit tests pass (locally and in Jenkins); real legitimate/fraud transactions classified correctly.
- **Docker:** image `fraud-api` (python:3.11-slim, non-root, healthcheck, 134 MB content).
- **Terraform:** creates the minikube cluster `p4-fraud`, namespaces, ResourceQuota, LimitRanges (6 resources).
- **Kubernetes:** Deployment `fraud-api` → ReplicaSet with 3/3 pods + NodePort Service; deleted pod replaced
  automatically; requests spread over all 3 pods.
- **Jenkins:** build #1 failed (empty parameters on first run – fixed in the Jenkinsfile), builds #2 and #3 (manual)
  and #4 (**started automatically** by Poll SCM after a push) SUCCESS through all 9 stages (checkout → tests →
  validate → train/register → export → build → test image → rolling deploy → smoke test).
- **Note:** Jenkins polls GitHub every 15 min, so my last push starts one more automatic build (#5). It retrains with
  the same settings, registers a new version with the same metrics and deploys `fraud-api:1.0.5`. The report shows
  the state at the time of the screenshots (version 6 / image 1.0.3). To stop automatic builds, disable the job in
  Jenkins or `docker stop p4-jenkins`.
- **Monitoring:** Prometheus targets (3 API pods, cAdvisor, Prometheus) all UP; Grafana dashboard with 13 panels
  filled by a 7-minute load test (2,179 requests, 718 / 727 / 732 per pod, 2 time-outs while screenshots ran).
- **Credential scan** before every push: no keys/tokens in the repo; state files, kubeconfigs, certs, data and model
  binaries are in `.gitignore`.

## Outside the project folder

**Created by this session** (remove commands in `docs/DECISIONS.md`):

- `D:\p4-data\` – minikube home, kubeconfig and Jenkins certs for this project, plus a backup of your `~/.kube/config`
- minikube cluster `p4-fraud` (Docker container, network and volume `p4-fraud`)
- Docker: containers `p4-mlflow`, `p4-jenkins`; volumes `p4-mlflow-data`, `p4-jenkins-home`;
  images `p4-jenkins:local`, `fraud-api:dev`, `ghcr.io/mlflow/mlflow:v3.18.1`

**Stopped, NOT deleted** (only because RAM was too low – allowed by your instructions):

| Old resource | Start it again with |
|---|---|
| minikube cluster `mlops` (Project 3) | `$env:MINIKUBE_HOME='D:\mlproject\minikube'; minikube start -p mlops` |
| Docker container `mlops-jenkins` | `docker start mlops-jenkins` |

**Important:** `minikube stop -p mlops` emptied your `~/.kube/config` (minikube removes the context on stop).
It was restored byte-for-byte from the backup `D:\p4-data\backup\kube-config.before-p4` and checked again at the end
(identical). `minikube start -p mlops` will add its context back as usual.

Starting both old resources together with Project 4 will probably not fit in 8 GB – stop Project 4 first:
`minikube stop -p p4-fraud` (with `. .\scripts\env.ps1` first) and `docker stop p4-jenkins p4-mlflow`.

## Start Project 4 again (e.g. after a reboot)

```powershell
cd "D:\mlops project 4"
. .\scripts\env.ps1
minikube start -p p4-fraud
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mlflow.ps1
docker start p4-jenkins
kubectl get pods -A
```

Prometheus keeps its data only in memory (`emptyDir`), so the graphs start empty after a restart; run
`.\.venv\Scripts\python.exe scripts\load_test.py --seconds 120 --rps 5` to fill them.

## Left for you

1. Read the report (`docs/report/…pdf`) and check the cover (instructor name and date 13-12-2026 were taken from the
   Assignment 3 template / today) before you submit it.
2. Postman: import `docs/fraud-api.postman_collection.json` if you want to show Postman (it is not installed here, so
   it was not run; the same requests were tested with PowerShell and Swagger UI).
3. Optional: start the old Project 3 resources again with the commands above.
4. Nothing needs a password or an account. No purchases were made.
