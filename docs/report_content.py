"""Content of the assignment report. docs/tools/build_report.py turns this into DOCX + PDF.

Each section = Heading 1. Each step = Heading 2 with optional code file, commands,
screenshots (files in docs/screenshots) and an explanation.
"""

REPO = "https://github.com/umer227/mlops-project-4"

COVER = {
    "title": "MLOps Project 4: Real-Time Fraud Detection System using MLOps",
    "rows": [
        ("University", "The University of Lahore"),
        ("Subject", "MLOps (CS02125)"),
        ("Instructor", "M. Sikandar Hayat"),
        ("Student Name", "M. Umer"),
        ("SAP ID", "70154603"),
        ("GitHub Repository", REPO),
        ("Submission Date", "13-12-2026"),
    ],
}

INTRO = (
    "This project builds a Real-Time Fraud Detection System with a complete MLOps workflow. A Random Forest "
    "model (scikit-learn) is trained on real credit-card transactions, tracked and versioned in MLflow, served "
    "by a FastAPI application that answers 'Fraudulent' or 'Legitimate', packaged as a Docker image and "
    "deployed to a Kubernetes cluster (Deployment with a ReplicaSet of 3 pods) that is provisioned with "
    "Terraform. Jenkins builds, tests and deploys every change from the GitHub repository, and Prometheus and "
    "Grafana monitor the running system. Environment: Windows 10 Pro, Windows PowerShell 5.1, Docker Desktop "
    "(WSL2 backend), Intel i7-7700HQ (4 cores), 8 GB RAM. All command figures are screenshots of real Windows "
    "PowerShell windows; MLflow, FastAPI, Jenkins, Prometheus and Grafana figures are browser screenshots of "
    "the running web UIs."
)

WORKFLOW = ("Client  →  FastAPI  →  Random Forest  →  MLflow  →  Docker  →  Kubernetes (ReplicaSet x3)  "
            "←  Terraform  |  GitHub  →  Jenkins  →  Kubernetes  →  Prometheus  →  Grafana")

SECTIONS = [
    {
        "title": "Part 0: Architecture and Workflow",
        "steps": [
            {
                "title": "Architecture of the system",
                "figures": [("web_architecture.png", "Architecture diagram of the assignment (all components were implemented)")],
                "explanation": (
                    "A client sends a transaction (PCA features V1-V28 and the amount) to the FastAPI service. "
                    "The service uses the Random Forest model that was trained and registered in MLflow "
                    "(experiment tracking + Model Registry). The service runs in a Docker container; Kubernetes "
                    "runs three copies of it (a Deployment that manages a ReplicaSet of 3 pods) behind a Service "
                    "that load-balances the requests. Terraform creates the Kubernetes cluster and its namespaces "
                    "(Infrastructure as Code). The code lives in GitHub; Jenkins checks it out and runs the CI/CD "
                    "pipeline (test, train + register, build image, deploy, smoke test). Prometheus scrapes the "
                    "metrics of every pod and Grafana visualises them. Implementation on this laptop: the cluster "
                    "is a minikube cluster 'p4-fraud' (Docker driver); MLflow (127.0.0.1:5001) and Jenkins "
                    "(127.0.0.1:8091) run as Docker containers on the cluster's Docker network; the API, "
                    "Prometheus and Grafana are reachable on NodePorts 30080, 30090 and 30300 of 127.0.0.1."
                ),
            },
        ],
    },
    {
        "title": "Part 1: Environment and Project Setup",
        "steps": [
            {
                "title": "Step 1.1: Verify the installed tools",
                "commands": ["python --version", ".\\.venv\\Scripts\\python.exe --version", "docker --version",
                             "minikube version", "terraform version", "kubectl version --client", "git --version"],
                "figures": [("fig01_tool_versions.png", "Python, Docker, minikube, Terraform, kubectl and git")],
                "explanation": (
                    "All tools needed for the project are installed. The project uses a Python 3.10 virtual "
                    "environment (.venv) with pinned versions (scikit-learn 1.7.2, MLflow 3.18.1, FastAPI 0.162). "
                    "Docker 29.10 runs containers, minikube 1.39 creates the local Kubernetes cluster, Terraform "
                    "1.17.3 provisions it, kubectl 1.36 manages it and git versions the code. Because an older "
                    "project's cluster is also on this computer, the project uses its own minikube home and "
                    "kubeconfig (scripts\\env.ps1 sets MINIKUBE_HOME=D:\\p4-data\\minikube and "
                    "KUBECONFIG=D:\\p4-data\\kube\\config), so the old cluster is never touched."
                ),
            },
            {
                "title": "Step 1.2: Project structure",
                "commands": ["Get-ChildItem -Directory | Select-Object Name",
                             "Get-ChildItem app, src, tests, scripts -File | Select-Object Directory, Name, Length"],
                "figures": [("fig02_project_files.png", "Folders and source files of the project")],
                "explanation": (
                    "app/ contains the FastAPI service, src/ the data download, training and model export scripts, "
                    "tests/ the unit tests and sample transactions, infra/ the Terraform code, k8s/ the Kubernetes "
                    "manifests (fraud-api and monitoring), jenkins/ the Jenkins image and job definition, scripts/ "
                    "helper scripts and docs/ the report, screenshots and documentation. The dataset (data/), the "
                    "exported model (model/) and the virtual environment are excluded from git by .gitignore."
                ),
            },
        ],
    },
    {
        "title": "Part 2: Data, Model Training and MLflow",
        "steps": [
            {
                "title": "Step 2.1: Start the MLflow tracking server and Model Registry",
                "commands": ["powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\mlflow.ps1",
                             "docker ps --filter name=p4-mlflow",
                             "(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5001/health).Content"],
                "figures": [("fig03_mlflow_server.png", "MLflow 3.18.1 server running in Docker on 127.0.0.1:5001")],
                "explanation": (
                    "MLflow runs as the Docker container 'p4-mlflow' (official image ghcr.io/mlflow/mlflow:v3.18.1). "
                    "It stores runs and registered models in a SQLite database and serves the artifacts itself "
                    "(--serve-artifacts), both in the Docker volume 'p4-mlflow-data'. The UI is published only on "
                    "127.0.0.1:5001. Problem faced: the container restarted again and again (empty reply from "
                    "server). Cause: MLflow 3.18 starts a background job executor (Huey workers) that used the whole "
                    "700 MB memory limit, so the container was OOM-killed. Solution: "
                    "MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false (the job executor is only needed for GenAI "
                    "evaluation jobs); the server now uses about 370 MB."
                ),
            },
            {
                "title": "Step 2.2: Download the dataset",
                "commands": [".\\.venv\\Scripts\\python.exe src\\get_data.py",
                             ".\\.venv\\Scripts\\python.exe -c \"import pandas as pd; df = pd.read_csv('data/creditcard.csv'); ...\""],
                "figures": [("fig04_dataset_download.png", "Credit-card fraud dataset: 284,807 transactions, 492 frauds")],
                "explanation": (
                    "The assignment does not give a dataset, so the public credit-card fraud dataset (European card "
                    "holders, September 2013, published by ULB) was used. It is downloaded without any login from "
                    "OpenML (dataset id 1597) with scikit-learn's fetch_openml. It contains 284,807 transactions; "
                    "only 492 (0.17 %) are frauds, so the data is highly imbalanced. The features V1-V28 are PCA "
                    "components (the original features are confidential) and Amount is the transaction amount; "
                    "Class is 1 for fraud and 0 for legitimate. The OpenML copy has no Time column, so the model "
                    "uses 29 features."
                ),
            },
            {
                "title": "Step 2.3: Train the Random Forest and register it in MLflow",
                "commands": [".\\.venv\\Scripts\\python.exe src\\train.py --n-estimators 200 --max-depth 20"],
                "figures": [("fig05_training_run.png", "Training run: metrics, MLflow run and new registry version")],
                "explanation": (
                    "src/train.py removes missing and duplicate rows (275,663 rows remain, 473 frauds), makes a "
                    "stratified 80/20 train/test split and trains a RandomForestClassifier with "
                    "class_weight='balanced_subsample' so that the rare fraud class gets more weight. Because only "
                    "0.17 % of the transactions are frauds, accuracy is not meaningful (predicting 'Legitimate' "
                    "always gives 99.8 %); the script therefore logs precision, recall, F1, ROC-AUC and PR-AUC. "
                    "Parameters, metrics, a confusion matrix, feature importances, a classification report and the "
                    "model itself are logged to MLflow, and the model is registered as a new version of "
                    "'fraud-detection-rf'. Promotion policy: the alias 'champion' (the version that is deployed) "
                    "only moves to the new version if it passes the quality gate (F1 >= 0.75 and ROC-AUC >= 0.90) "
                    "and is at least as good as the current champion. In the figure version 5 (200 trees, depth 20, "
                    "F1 0.814) is registered but not promoted, because version 3 (150 trees, depth 16, F1 0.816) is "
                    "better. Problems faced: (1) 'UnicodeEncodeError: charmap codec can't encode character' - MLflow "
                    "prints emoji that the Windows console code page cannot show; solved by "
                    "MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT and printing the run URL ourselves. (2) 'No module named "
                    "skops' - MLflow 3.18 saves scikit-learn models in the safer skops format; solved by adding "
                    "skops to requirements-train.txt. (3) 'untrusted types ... sklearn.tree._tree.Tree' - skops "
                    "only loads types that are declared as trusted; because the model is created by our own script, "
                    "skops_trusted_types=['sklearn.tree._tree.Tree'] is passed to log_model."
                ),
            },
            {
                "title": "Step 2.4: Compare the experiment runs in the MLflow UI",
                "figures": [
                    ("web_mlflow_compare.png", "MLflow: comparison of the 5 training runs (parallel coordinates plot)"),
                    ("web_mlflow_compare_metrics.png", "MLflow: parameters and metrics of all runs side by side"),
                ],
                "explanation": (
                    "Five runs with different hyper-parameters (50-200 trees, depth 8-20) were tracked in the "
                    "experiment 'fraud-detection'. The comparison view shows that deeper forests increase precision "
                    "(0.76 -> 0.91) but lower recall (0.80 -> 0.74); F1 is best for 150 trees / depth 16 "
                    "(0.816), while the small 50-tree forest has the highest ROC-AUC (0.978) but many more false "
                    "alarms. Every run records the same split (220,530 training / 55,133 test rows) so the results "
                    "are comparable."
                ),
            },
            {
                "title": "Step 2.5: Run artifacts (confusion matrix)",
                "figures": [("web_mlflow_artifacts.png", "MLflow: artifacts of the champion run - confusion matrix on the test set")],
                "explanation": (
                    "Each run stores evaluation artifacts. For the champion at that time (version 3) the confusion matrix shows "
                    "55,030 legitimate transactions classified correctly and only 8 false alarms, while 71 of 95 "
                    "frauds in the test set were caught (recall 0.747, precision 0.899). feature_importance.png/csv "
                    "show that V14, V10, V12, V17 and V4 are the most important features."
                ),
            },
            {
                "title": "Step 2.6: Model Registry",
                "figures": [("web_mlflow_registry.png", "MLflow Model Registry: versions of fraud-detection-rf with tags and the alias @champion")],
                "explanation": (
                    "The registered model 'fraud-detection-rf' lists every version with its tags (F1, ROC-AUC, "
                    "threshold, feature list, source and quality_gate) and a description. MLflow 3 replaced the old "
                    "stages (Staging/Production) by aliases: '@champion' marks the version that is deployed. The API "
                    "image is always built from models:/fraud-detection-rf@champion, so changing the alias is the "
                    "promotion step. The screenshot shows the state after the manual runs (version 3 = champion); "
                    "later the Jenkins pipeline trained version 6, which beat it and became the champion (Step 7.5)."
                ),
            },
            {
                "title": "Step 2.7: Export the champion model from the registry",
                "commands": [".\\.venv\\Scripts\\python.exe src\\export_model.py --alias champion --out model",
                             "Get-ChildItem model | Select-Object Name, Length"],
                "figures": [("fig06_export_model.png", "Champion model exported from the registry for the Docker image")],
                "explanation": (
                    "src/export_model.py loads models:/fraud-detection-rf@champion from the registry and saves it as "
                    "model/model.joblib (1.4 MB) together with metadata.json (model name, registry version, run id, "
                    "feature order, threshold, metrics and parameters). The API image only needs these two files, so "
                    "it does not depend on MLflow at runtime and every image is traceable to a registry version. "
                    "Jenkins runs the same script in its 'Export champion model' stage."
                ),
            },
        ],
    },
    {
        "title": "Part 3: FastAPI Fraud Prediction API",
        "steps": [
            {
                "title": "Step 3.1: API design (app/main.py)",
                "explanation": (
                    "The FastAPI application loads the model once at start-up (lifespan handler). POST /predict "
                    "receives one transaction (V1-V28 and Amount, validated by a Pydantic model; Amount must be >= 0) "
                    "and returns the prediction 'Fraudulent' or 'Legitimate', the fraud probability, the threshold, "
                    "the model version and the name of the pod that served the request. POST /predict/batch accepts "
                    "up to 1,000 transactions. GET /health is used by the Kubernetes probes, GET /model-info shows "
                    "the registry metadata and GET /metrics exposes Prometheus metrics: request counter and latency "
                    "histogram per endpoint, number of predictions per result, distribution of the fraud "
                    "probability and the loaded model version."
                ),
            },
            {
                "title": "Step 3.2: Unit tests",
                "commands": [".\\.venv\\Scripts\\python.exe -m pytest -v"],
                "figures": [("fig07_unit_tests.png", "6 unit tests passed")],
                "explanation": (
                    "tests/test_api.py uses FastAPI's TestClient with a small Random Forest that is trained on "
                    "synthetic data in a temporary folder, so the tests do not need the real dataset, the model "
                    "or MLflow and can run as the first stage in Jenkins. They check /health, a legitimate and a "
                    "fraudulent transaction, the batch endpoint, input validation (missing field and negative "
                    "amount return HTTP 422) and the Prometheus metrics. Problem faced: 'Duplicated timeseries in "
                    "CollectorRegistry' - reloading the app module registered the Prometheus metrics twice; solved "
                    "by reading MODEL_DIR at start-up instead of at import time, so the module is imported once."
                ),
            },
            {
                "title": "Step 3.3: Run the API locally",
                "commands": ["$api = Start-Process .\\.venv\\Scripts\\python.exe -ArgumentList '-m','uvicorn','app.main:app','--port','8001' -PassThru",
                             "Invoke-RestMethod http://127.0.0.1:8001/health",
                             "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\predict.ps1 -Url http://127.0.0.1:8001"],
                "figures": [("fig08_api_local.png", "API running locally with uvicorn: real transactions classified correctly")],
                "explanation": (
                    "uvicorn serves the API on port 8001. scripts\\predict.ps1 sends two real legitimate and two real "
                    "fraudulent transactions from the dataset (tests\\sample_transactions.json). The legitimate ones "
                    "get a fraud probability of 0.0 and the frauds 0.95 / 0.95, so both are classified correctly by "
                    "registry version 3."
                ),
            },
        ],
    },
    {
        "title": "Part 4: Docker Containerization",
        "steps": [
            {
                "title": "Step 4.1: Dockerfile",
                "code_file": "Dockerfile",
                "explanation": (
                    "The image is based on python:3.11-slim and installs only the runtime dependencies "
                    "(requirements.txt: FastAPI, uvicorn, scikit-learn, numpy, joblib, prometheus-client). The "
                    "application code and the exported model are copied in, the container runs as a non-root user "
                    "(uid 10001) and has a HEALTHCHECK on /health. .dockerignore keeps the dataset, virtual "
                    "environment, docs and infrastructure code out of the build context."
                ),
            },
            {
                "title": "Step 4.2: Build the image",
                "commands": ["docker build --progress=plain -t fraud-api:dev .", "docker images fraud-api"],
                "figures": [("fig09_docker_build.png", "Docker image fraud-api built (134 MB compressed)")],
                "explanation": (
                    "docker build executes the Dockerfile step by step; unchanged layers come from the cache, so a "
                    "new model only rebuilds the last layer. The compressed image is 134 MB."
                ),
            },
            {
                "title": "Step 4.3: Run and test the container",
                "commands": ["docker run -d --name p4-api-test -p 127.0.0.1:8000:8000 --memory 300m fraud-api:dev",
                             "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\predict.ps1 -Url http://127.0.0.1:8000",
                             "docker ps --filter name=p4-api-test", "docker rm -f p4-api-test"],
                "figures": [("fig10_docker_run.png", "Container is healthy and returns correct predictions")],
                "explanation": (
                    "The container is started with a 300 MB memory limit and port 8000 published only on 127.0.0.1. "
                    "The predictions are identical to the local run and 'served_by' now shows the container id. "
                    "docker ps reports the container as healthy (HEALTHCHECK). Problem faced: on the first attempt "
                    "the requests failed with 'The underlying connection was closed' because they were sent while "
                    "uvicorn was still starting on the busy laptop; solved by letting predict.ps1 wait until /health "
                    "answers before sending transactions."
                ),
            },
        ],
    },
    {
        "title": "Part 5: Infrastructure as Code with Terraform",
        "steps": [
            {
                "title": "Step 5.1: Terraform files",
                "commands": ["Get-ChildItem infra -Filter *.tf | Select-Object Name, Length, LastWriteTime"],
                "figures": [("fig11_terraform_files.png", "Terraform configuration files")],
                "explanation": (
                    "providers.tf pins Terraform and the providers: scott-the-programmer/minikube creates the "
                    "Kubernetes cluster and hashicorp/kubernetes creates objects inside it (configured from the "
                    "cluster's outputs: host, client certificate/key and CA). variables.tf holds the sizes for the "
                    "8 GB laptop, main.tf the resources and outputs.tf the values printed after apply."
                ),
            },
            {
                "title": "Step 5.2: Resources (main.tf)",
                "code_file": "infra/main.tf",
                "explanation": (
                    "minikube_cluster creates the cluster 'p4-fraud' with the Docker driver, 2 CPUs and 3 GB RAM, a "
                    "fixed node IP (192.168.60.2, used by Jenkins) and the NodePorts 30080 (API), 30090 (Prometheus) "
                    "and 30300 (Grafana) published on 127.0.0.1 only. kubernetes_namespace_v1 creates the namespaces "
                    "'fraud-detection' and 'monitoring', kubernetes_resource_quota_v1 limits the fraud namespace "
                    "(10 pods, 1.5 GiB requests) and kubernetes_limit_range_v1 gives default CPU/memory limits to "
                    "every container. Problem faced: the first cluster published the NodePorts on 0.0.0.0 although "
                    "listen_address was 127.0.0.1 - the provider does not apply listen_address to extra ports. "
                    "Solution: write the ports as '127.0.0.1:30080:30080' and recreate the cluster."
                ),
            },
            {
                "title": "Step 5.3: terraform init",
                "commands": ["cd infra", "terraform init"],
                "figures": [("fig12_terraform_init.png", "terraform init installs the minikube and kubernetes providers")],
                "explanation": (
                    "terraform init downloads the provider plugins (minikube v0.8.1, kubernetes v3.6.0) and "
                    "records their exact versions and checksums in .terraform.lock.hcl, which is committed to git so "
                    "that Jenkins and other machines use the same versions."
                ),
            },
            {
                "title": "Step 5.4: terraform fmt and validate",
                "commands": ["terraform fmt -check", "terraform validate"],
                "figures": [("fig13_terraform_validate.png", "Configuration correctly formatted and valid")],
                "explanation": (
                    "terraform fmt -check verifies the standard formatting (no output = nothing to change) and "
                    "terraform validate checks syntax, references and argument types without contacting any "
                    "infrastructure. Both commands also run in the Jenkins pipeline."
                ),
            },
            {
                "title": "Step 5.5: terraform plan",
                "commands": ["terraform plan -out tfplan", "terraform show tfplan"],
                "figures": [("fig14_terraform_plan.png", "Execution plan: 6 resources to add")],
                "explanation": (
                    "The plan shows the six resources Terraform will create: the cluster, two namespaces, the "
                    "resource quota and two limit ranges, plus the outputs. Saving the plan with -out tfplan "
                    "guarantees that apply performs exactly the reviewed changes."
                ),
            },
            {
                "title": "Step 5.6: terraform apply",
                "commands": ["terraform apply tfplan"],
                "figures": [("fig15_terraform_apply.png", "Apply complete: cluster created in 2m51s, 6 resources added")],
                "explanation": (
                    "terraform apply created the minikube cluster (2 minutes 51 seconds) and then the namespaces, "
                    "quota and limit ranges, and printed the outputs including the URLs of the services. Problem "
                    "faced: when the cluster had to be recreated, 'terraform destroy' failed with 'Kubernetes delete "
                    "error' because the namespaces hung in 'Terminating': the metrics-server addon was not ready "
                    "(its 1-second health checks timed out on the busy 2-CPU node) and namespace deletion waits for "
                    "all API groups. Solution: the in-cluster resources were removed from the state (they disappear "
                    "with the cluster), the cluster was destroyed, and the metrics-server addon was dropped from the "
                    "configuration because Prometheus already collects CPU/memory through cAdvisor."
                ),
            },
            {
                "title": "Step 5.7: Terraform state and outputs",
                "commands": ["terraform state list", "terraform output urls"],
                "figures": [("fig16_terraform_state.png", "Resources managed by Terraform")],
                "explanation": (
                    "terraform state list shows the resources Terraform now manages. The state file is kept only "
                    "locally (it contains certificates) and is excluded from git by .gitignore."
                ),
            },
            {
                "title": "Step 5.8: Verify the cluster",
                "commands": ["minikube status -p p4-fraud", "kubectl get nodes -o wide", "kubectl get namespaces",
                             "kubectl get resourcequota,limitrange -n fraud-detection", "docker port p4-fraud"],
                "figures": [("fig17_cluster_status.png", "Cluster running, node Ready, namespaces, quota and NodePorts on 127.0.0.1")],
                "explanation": (
                    "The node 'p4-fraud' is Ready with Kubernetes v1.34.0 and the internal IP 192.168.60.2. The "
                    "namespaces created by Terraform are Active, the quota and limit range exist, and docker port "
                    "confirms that the NodePorts are published only on 127.0.0.1."
                ),
            },
        ],
    },
    {
        "title": "Part 6: Kubernetes Deployment and ReplicaSet",
        "steps": [
            {
                "title": "Step 6.1: Build the image inside the cluster",
                "commands": ["& minikube -p p4-fraud docker-env --shell powershell | Invoke-Expression",
                             "docker build --progress=plain -t fraud-api:1.0.0 .", "docker images fraud-api"],
                "figures": [("fig18_image_in_cluster.png", "Image fraud-api:1.0.0 built in the cluster node's Docker daemon")],
                "explanation": (
                    "minikube docker-env points the Docker CLI to the Docker daemon inside the cluster node, so the "
                    "image is built exactly where the pods run and no image registry (or Docker Hub account) is "
                    "needed. The Deployment uses imagePullPolicy: IfNotPresent."
                ),
            },
            {
                "title": "Step 6.2: Deployment manifest",
                "code_file": "k8s/fraud-api/deployment.yaml",
                "explanation": (
                    "The Deployment asks for replicas: 3. Kubernetes creates a ReplicaSet from the pod template, and "
                    "the ReplicaSet keeps exactly 3 pods running (high availability). Rolling updates use "
                    "maxUnavailable: 0 and maxSurge: 1, so a new version is started before an old pod is removed. "
                    "Each pod has CPU/memory requests and limits (100m/160Mi, 500m/320Mi), readiness and liveness "
                    "probes on /health, runs as non-root, gets its own name as POD_NAME and carries the "
                    "prometheus.io annotations used by Prometheus to find it. A Deployment is the recommended way to "
                    "run a ReplicaSet because it also provides rolling updates and rollback."
                ),
            },
            {
                "title": "Step 6.3: Service manifest",
                "code_file": "k8s/fraud-api/service.yaml",
                "explanation": (
                    "The NodePort Service selects all pods with app=fraud-api and load-balances the traffic between "
                    "them. Port 30080 of the node is published on 127.0.0.1:30080 of the laptop by the cluster "
                    "configuration from Terraform."
                ),
            },
            {
                "title": "Step 6.4: Deploy",
                "commands": ["kubectl apply -k k8s\\fraud-api",
                             "kubectl rollout status deployment/fraud-api -n fraud-detection --timeout=300s"],
                "figures": [("fig19_k8s_deploy.png", "Deployment and Service created, rollout finished")],
                "explanation": (
                    "kubectl apply -k applies the Kustomize folder (deployment + service). kubectl rollout status "
                    "waits until all 3 replicas are available."
                ),
            },
            {
                "title": "Step 6.5: Deployment, ReplicaSet, pods and Service",
                "commands": ["kubectl get deployment,replicaset,pods,service -n fraud-detection -o wide"],
                "figures": [("fig20_replicaset_pods.png", "Deployment 3/3, ReplicaSet with 3 ready pods, NodePort Service")],
                "explanation": (
                    "The Deployment fraud-api is 3/3 ready. Its ReplicaSet fraud-api-7c9dd84c8d (the suffix is the "
                    "hash of the pod template) has DESIRED 3, CURRENT 3, READY 3. The three pods have their own IP "
                    "addresses, and the Service maps port 80 to NodePort 30080."
                ),
            },
            {
                "title": "Step 6.6: ReplicaSet details",
                "commands": ["kubectl describe replicaset -n fraud-detection -l app=fraud-api"],
                "figures": [("fig21_replicaset_describe.png", "ReplicaSet controlled by the Deployment, 3 pods running")],
                "explanation": (
                    "kubectl describe shows that the ReplicaSet is 'Controlled By: Deployment/fraud-api', its "
                    "selector, the pod template (image, probes, limits, annotations) and the events in which it "
                    "created the three pods."
                ),
            },
            {
                "title": "Step 6.7: Self-healing (high availability)",
                "commands": ["kubectl delete pod <first pod> -n fraud-detection",
                             "kubectl get pods -n fraud-detection -l app=fraud-api",
                             "kubectl wait pod -n fraud-detection -l app=fraud-api --for=condition=Ready",
                             "kubectl get events -n fraud-detection --field-selector involvedObject.kind=ReplicaSet"],
                "figures": [("fig22_self_healing.png", "A deleted pod is immediately replaced by the ReplicaSet")],
                "explanation": (
                    "One pod was deleted to simulate a crash. The ReplicaSet controller noticed that only 2 of 3 "
                    "pods existed and immediately created a new pod (age 5s, not yet ready). After the readiness "
                    "probe succeeded all three pods were Ready again; the event 'SuccessfulCreate ... Created pod' "
                    "documents the replacement. The other two pods kept serving requests the whole time."
                ),
            },
            {
                "title": "Step 6.8: Real-time predictions and load balancing",
                "commands": ["powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\predict.ps1 -Url http://127.0.0.1:30080 -Count 2",
                             ".\\.venv\\Scripts\\python.exe scripts\\load_test.py --seconds 30 --rps 10"],
                "figures": [("fig23_load_balancing.png", "Requests answered by all 3 pods, all predictions correct")],
                "explanation": (
                    "Through the Service on 127.0.0.1:30080 the requests are answered by different pods (served_by). "
                    "load_test.py sends real transactions from the dataset (3 % frauds) for 30 seconds: 135 of 135 "
                    "predictions were correct and the requests were spread evenly over the three pods (48/43/44). "
                    "Problems faced: (1) at first predict.ps1 always reached the same pod - PowerShell reuses the "
                    "HTTP keep-alive connection and the Service balances per TCP connection; solved with "
                    "-DisableKeepAlive. (2) A first load test had 3 time-outs out of 41 requests because it ran "
                    "while Prometheus and Grafana were starting on the 2-CPU node; after the start-up the test ran "
                    "without errors."
                ),
            },
        ],
    },
    {
        "title": "Part 7: CI/CD with Jenkins and GitHub",
        "steps": [
            {
                "title": "Step 7.1: Push the code to GitHub",
                "commands": ["git init -b main", "git add -A", "git commit -m \"...\"",
                             "git remote add origin " + REPO + ".git", "git push -u origin main", "git log --oneline"],
                "figures": [("fig26_git_log.png", "Commits pushed to GitHub"),
                            ("web_github_repo.png", "GitHub repository umer227/mlops-project-4")],
                "explanation": (
                    "The project is version-controlled with git and pushed to the public GitHub repository. "
                    ".gitignore excludes the dataset, model binaries, the virtual environment, Terraform state and "
                    "plans, kubeconfigs, keys/certificates and tokens; before every push the staged files were "
                    "scanned for private keys and tokens. Jenkins checks the code out from this repository."
                ),
            },
            {
                "title": "Step 7.2: Jenkins pipeline (Jenkinsfile)",
                "code_file": "Jenkinsfile",
                "explanation": (
                    "The declarative pipeline has 9 stages: Checkout (from GitHub), Unit tests (pytest with JUnit "
                    "report), Validate IaC & manifests (terraform fmt/validate, kubectl server-side dry run), Train "
                    "& register (new MLflow run and registry version, quality gate, alias), Export champion model, "
                    "Build Docker image (tag fraud-api:1.0.<build number>, built in the cluster's Docker daemon over "
                    "TLS), Test image (container health check), Deploy to Kubernetes (kubectl set image -> rolling "
                    "update of the 3 replicas, change-cause annotation, rollout status) and Smoke test (health, "
                    "expected model version, known legitimate and fraudulent transactions, all 3 replicas answer). "
                    "Build parameters allow switching training off or changing the hyper-parameters. Because GitHub "
                    "cannot call a webhook on 127.0.0.1, Jenkins polls the repository every 15 minutes (pollSCM)."
                ),
            },
            {
                "title": "Step 7.3: Start Jenkins",
                "commands": ["powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\jenkins.ps1",
                             "docker ps --filter name=p4-"],
                "figures": [("fig25_jenkins_start.png", "Jenkins container p4-jenkins running next to the cluster and MLflow")],
                "explanation": (
                    "The image p4-jenkins:local (jenkins/jenkins:lts + Python virtual environment with the project "
                    "requirements, Docker CLI, kubectl and Terraform) is started on the cluster's Docker network "
                    "'p4-fraud' with a 1.5 GB memory limit and the UI on 127.0.0.1:8091 (no setup wizard and no "
                    "login - local demo bound to this computer). The script writes a kubeconfig with the node IP and "
                    "copies the cluster's Docker TLS certificates to D:\\p4-data\\jenkins (outside the repository, "
                    "mounted read-only) and mounts the dataset read-only at /data. A Groovy init script creates the "
                    "job 'fraud-detection-cicd' as 'Pipeline script from SCM' pointing at the GitHub repository. "
                    "MLflow is reachable from Jenkins as http://p4-mlflow:5000."
                ),
            },
            {
                "title": "Step 7.4: Pipeline run",
                "figures": [("web_jenkins_stage_view.png", "Jenkins stage view: build #1 failed, builds #2 and #3 passed all 9 stages"),
                            ("web_jenkins_build.png", "Jenkins build #3: parameters, Git revision and test result"),
                            ("web_jenkins_console_train.png", "Jenkins console of build #3: new version 7 registered but not promoted"),
                            ("web_jenkins_console.png", "Jenkins console of build #3: rolling update and smoke test passed")],
                "explanation": (
                    "The pipeline was started three times from the Jenkins UI (buildWithParameters). Build #1 "
                    "failed in the stage 'Train & register': on the first run of a parameterised job Jenkins does "
                    "not know the parameters yet, so params.N_ESTIMATORS and params.MAX_DEPTH were empty and "
                    "train.py stopped with an argument error. Solution: the Jenkinsfile now uses Groovy defaults "
                    "(${params.N_ESTIMATORS ?: '120'}) and runs training unless RETRAIN is explicitly false. "
                    "Build #2 (7 min 25 s) passed all stages: unit tests 6 s, validation 47 s, training 148 s (new "
                    "registry version 6, 120 trees / depth 14, F1 0.820 > 0.816 of the old champion, so the quality "
                    "gate moved '@champion' to version 6), Docker build 128 s, image test 12 s, rolling update 77 s "
                    "and smoke test 2 s. Build #3 (5 min 46 s) was started with a smaller forest (60 trees / depth "
                    "10) on purpose: version 7 reached only F1 0.800, so it was registered with quality_gate=passed "
                    "(above the 0.75 / 0.90 minimums) but NOT promoted, because it is worse than the champion. The "
                    "pipeline therefore exported and deployed version 6 again as fraud-api:1.0.3 - a weaker model "
                    "can never reach production automatically. The Docker build of #3 took only 3 s because the "
                    "layers were cached in the cluster's Docker daemon. The smoke test checked /health, the expected "
                    "model version, two legitimate and two fraudulent real transactions and that all 3 replicas "
                    "answered. Build #4 was not started by hand: Poll SCM found a new commit on GitHub and started it "
                    "automatically ('Started by an SCM change'). It retrained with the default parameters (same seed, "
                    "so again F1 0.820), registered version 8, which equals the champion and therefore passed the "
                    "'F1 >= champion' rule, deployed fraud-api:1.0.4 and passed the smoke test with model version 8. "
                    "This proves the full GitHub -> Jenkins -> MLflow -> Kubernetes loop without manual steps."
                ),
            },
            {
                "title": "Step 7.5: Result of the CI/CD run in Kubernetes and MLflow",
                "commands": ["kubectl rollout history deployment/fraud-api -n fraud-detection",
                             "kubectl get replicasets -n fraud-detection -o wide",
                             "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\predict.ps1"],
                "figures": [("fig27_cicd_result.png", "Rollout history and ReplicaSets after the Jenkins deployments; predictions now come from model version 6"),
                            ("web_mlflow_registry_after_ci.png", "MLflow registry after the Jenkins runs: version 6 (source jenkins) is @champion, version 7 not promoted")],
                "explanation": (
                    "Every Jenkins deployment changes the image of the Deployment, so Kubernetes creates a new "
                    "ReplicaSet and replaces the pods one by one (maxUnavailable 0, maxSurge 1) - the API stays "
                    "available during the update. The rollout history shows the change-cause written by Jenkins "
                    "('Jenkins build 3: fraud-api:1.0.3'). The old ReplicaSets (fraud-api:1.0.0 from the manual "
                    "deployment and 1.0.2 from build #2) are kept with 0 replicas, so 'kubectl rollout undo' can roll "
                    "back instantly. The active ReplicaSet runs 3/3 pods of fraud-api:1.0.3 and the prediction "
                    "script shows model_version 6 in every answer, i.e. the model trained by Jenkins. In the MLflow "
                    "registry, versions 6 and 7 carry the tag source=jenkins; '@champion' points to version 6."
                ),
            },
        ],
    },
    {
        "title": "Part 8: Monitoring with Prometheus and Grafana",
        "steps": [
            {
                "title": "Step 8.1: Prometheus configuration",
                "code_file": "k8s/monitoring/prometheus.yaml",
                "explanation": (
                    "Prometheus gets a ServiceAccount with read access to pods, nodes and endpoints. The job "
                    "'fraud-api' uses Kubernetes service discovery: it keeps every pod in the namespace "
                    "fraud-detection that has the annotation prometheus.io/scrape=true, takes port and path from the "
                    "annotations and adds the pod name as a label - new pods (e.g. after a rolling update) are found "
                    "automatically. The job 'kubernetes-cadvisor' scrapes container CPU and memory through the API "
                    "server. Three alert rules are defined: fewer than 3 replicas up, p95 latency above 500 ms and a "
                    "fraud rate above 20 %."
                ),
            },
            {
                "title": "Step 8.2: Deploy Prometheus and Grafana",
                "commands": ["kubectl apply -k k8s\\monitoring",
                             "kubectl rollout status deployment/prometheus -n monitoring",
                             "kubectl rollout status deployment/grafana -n monitoring",
                             "kubectl get pods,services -n monitoring"],
                "figures": [("fig24_monitoring_deploy.png", "Prometheus and Grafana running in the monitoring namespace")],
                "explanation": (
                    "Kustomize creates the RBAC objects, the Prometheus configuration and the Grafana ConfigMaps "
                    "(datasource, dashboard provider and dashboard JSON generated from files), the two Deployments "
                    "and NodePort Services (30090 and 30300). Plain manifests are used instead of Helm charts "
                    "because they need much less memory on the 8 GB laptop."
                ),
            },
            {
                "title": "Step 8.3: Prometheus targets and queries",
                "figures": [("web_prometheus_targets.png", "Prometheus: the 3 fraud-api pods, cAdvisor and Prometheus are UP"),
                            ("web_prometheus_query.png", "Prometheus: request rate per pod")],
                "explanation": (
                    "The Target health page shows the three API pods discovered automatically (with their pod "
                    "names), the cAdvisor endpoint and Prometheus itself, all UP. The query "
                    "sum by (pod) (rate(fraud_api_requests_total[1m])) shows the request rate of every replica: during "
                    "the load test the three lines lie on top of each other (about 2 requests/s per pod), which "
                    "confirms the load balancing of the Service. On the left of the graph the series of the older "
                    "pods end and new pod names start - these are the rolling updates made by Jenkins, found "
                    "automatically by the service discovery."
                ),
            },
            {
                "title": "Step 8.4: Grafana dashboard",
                "figures": [("web_grafana_dashboard.png", "Grafana: Fraud Detection API - Real-Time Monitoring dashboard"),
                            ("web_grafana_dashboard_2.png", "Grafana: memory and CPU per pod, fraud probability distribution and deployed model version")],
                "explanation": (
                    "Grafana is provisioned automatically with the Prometheus datasource and the dashboard 'Fraud "
                    "Detection API - Real-Time Monitoring' (anonymous viewer access for this local demo; admin login "
                    "admin/admin). It shows the number of healthy replicas, the number of predictions and frauds in "
                    "the last hour, the fraud rate, the p95 latency, requests per second per pod, Fraudulent vs "
                    "Legitimate predictions over time, latency percentiles, HTTP status codes, memory and CPU per "
                    "pod, the distribution of fraud probabilities and the deployed model version from the MLflow "
                    "registry. The data was produced by scripts\\load_test.py with real transactions: 2,179 requests "
                    "in 7 minutes at 8 requests/s with 5 % frauds (718 / 727 / 732 requests per pod). Problem: the "
                    "memory and CPU panels first showed 'No data'. Querying Prometheus showed that the cAdvisor of "
                    "the minikube node (Docker runtime) only exports pod-level series without a 'container' label, "
                    "so the filter container=\"api\" matched nothing. Solution: the panels now filter on "
                    "pod=~\"fraud-api-.*\"; each pod uses about 105 MiB of its 320 MiB limit and well under 0.1 CPU. "
                    "The p99 latency peaks (up to 2 s) appeared while the screenshots were taken: headless Edge, "
                    "Jenkins and the 2-CPU cluster share the 4-core laptop; p50 stayed in the low milliseconds and "
                    "only 2 of the 2,179 requests timed out."
                ),
            },
        ],
    },
    {
        "title": "Part 9: Summary",
        "steps": [
            {
                "title": "Results",
                "explanation": (
                    "Every component of the architecture diagram was implemented and verified on the laptop: a "
                    "Random Forest trained on 284,807 real transactions (champion version 6 trained by Jenkins: test "
                    "F1 0.820, ROC-AUC 0.958, precision 0.880, recall 0.768), 7 experiments tracked and versioned in MLflow with a quality-gated 'champion' alias, a "
                    "FastAPI service with unit tests and Prometheus metrics, a 134 MB Docker image, a Kubernetes "
                    "cluster provisioned by Terraform, a Deployment whose ReplicaSet keeps 3 pods running and heals "
                    "itself, load balancing through a Service, a 9-stage Jenkins pipeline from GitHub to Kubernetes that retrains, "
                    "quality-gates, builds, deploys and smoke-tests the model "
                    "and live monitoring with Prometheus and Grafana. Resource limits keep the whole stack (cluster "
                    "3 GB, Jenkins 1.5 GB, MLflow 0.7 GB) inside 8 GB of RAM. Postman collection, README, demo script "
                    "and the list of decisions are in the repository."
                ),
            },
        ],
    },
]
