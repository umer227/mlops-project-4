# Demo script (screen recording, ~10 minutes)

Before recording: start Docker Desktop and wait until it is running. Then open **Windows PowerShell**:

```powershell
cd "D:\mlops project 4"
. .\scripts\env.ps1
minikube start -p p4-fraud            # only if the cluster is stopped (e.g. after a reboot), ~1-2 min
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mlflow.ps1
docker start p4-jenkins
kubectl get pods -A                   # wait until everything is Running
```

Open browser tabs: http://127.0.0.1:5001 (MLflow), http://127.0.0.1:30080/docs (API),
http://127.0.0.1:8091/job/fraud-detection-cicd/ (Jenkins), http://127.0.0.1:30090/targets (Prometheus),
http://127.0.0.1:30300 (Grafana), https://github.com/umer227/mlops-project-4 (GitHub).

---

## 1. Introduction (30 s) — show the architecture diagram (README on GitHub)

> "This is my Real-Time Fraud Detection System. A Random Forest model decides if a card transaction is
> fraudulent or legitimate. MLflow tracks and versions the model, FastAPI serves it, Docker packages it,
> Terraform creates the Kubernetes cluster, Kubernetes runs three replicas, Jenkins automates build, test and
> deploy from GitHub, and Prometheus and Grafana monitor it."

## 2. Infrastructure as Code (1 min)

```powershell
cd infra
terraform state list
terraform output urls
cd ..
kubectl get nodes
kubectl get namespaces
```

> "Terraform created the minikube cluster, the two namespaces, a resource quota and default limits.
> The services are published only on localhost."

## 3. Model training and MLflow (2 min)

```powershell
.\.venv\Scripts\python.exe src\train.py --n-estimators 80 --max-depth 10
```

> "The data is the public credit-card fraud dataset from OpenML: 284,807 transactions, only 0.17 % fraud.
> That is why I measure precision, recall, F1 and ROC-AUC instead of accuracy. Each run is logged to MLflow
> and registered as a new model version. The alias 'champion' only moves if the quality gate passes and the
> model is better than the current champion."

Show in MLflow: Experiments → fraud-detection (runs), open a run → Artifacts → confusion_matrix.png,
then Models → fraud-detection-rf (versions, tags, alias @champion).

## 4. API and ReplicaSet (2 min)

```powershell
kubectl get deployment,replicaset,pods,service -n fraud-detection -o wide
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Count 2
```

> "The Deployment created a ReplicaSet with three pods. The Service balances the requests: you can see
> different pod names in served_by. Real fraud transactions get a probability above 0.9."

Show http://127.0.0.1:30080/docs → POST /predict → Try it out → Execute.

Self-healing:

```powershell
kubectl delete pod -n fraud-detection (kubectl get pods -n fraud-detection -o jsonpath="{.items[0].metadata.name}")
kubectl get pods -n fraud-detection -w            # Ctrl+C when the new pod is 1/1
```

> "I deleted a pod; the ReplicaSet immediately creates a new one, so there are always three replicas."

## 5. CI/CD with Jenkins (2 min)

Open Jenkins → fraud-detection-cicd → **Build with Parameters** → (RETRAIN on) → Build.
While it runs, show the Jenkinsfile on GitHub and explain the stages:

> "Jenkins checks out the code from GitHub, runs the unit tests, validates Terraform and the Kubernetes
> manifests, trains and registers a new model in MLflow, exports the champion model, builds the Docker image
> inside the cluster, tests the container, does a rolling update of the three replicas and finally runs a
> smoke test through the Service."

Afterwards (build takes ~6-8 minutes; you can show a finished build instead):

```powershell
kubectl rollout history deployment/fraud-api -n fraud-detection
kubectl get replicasets -n fraud-detection
```

## 6. Monitoring (1.5 min)

```powershell
.\.venv\Scripts\python.exe scripts\load_test.py --seconds 120 --rps 10
```

While it runs: Prometheus → Status → Target health (3 fraud-api pods UP), then Grafana → dashboard
"Fraud Detection API - Real-Time Monitoring".

> "Prometheus discovers the pods automatically through Kubernetes and scrapes the /metrics endpoint.
> Grafana shows the healthy replicas, predictions, fraud rate, latency, requests per pod and CPU/memory."

## 7. Closing (30 s)

> "Everything is in the GitHub repository: code, Terraform, Kubernetes manifests, Jenkinsfile, the
> Grafana dashboard, a Postman collection and the report with screenshots of every step."
