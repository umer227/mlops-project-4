# Phase 3: Docker build (re-capture), Terraform, cluster, Kubernetes deployment, ReplicaSet, monitoring.
$cap = Join-Path $PSScriptRoot 'capture.ps1'
$inf = 'D:\mlops project 4\infra'
$py = '.\.venv\Scripts\python.exe'

& $cap -Name fig09_docker_build -Rows 40 -Commands 'docker build --progress=plain -t fraud-api:dev . 2>&1 | Select-Object -Last 22', 'docker images fraud-api'
& $cap -Name fig11_terraform_files -Rows 16 -Commands 'Get-ChildItem infra -Filter *.tf | Select-Object Name, Length, LastWriteTime'
& $cap -Name fig12_terraform_init -Cwd $inf -Rows 30 -Commands 'terraform init'
& $cap -Name fig13_terraform_validate -Cwd $inf -Rows 12 -Commands 'terraform fmt -check', 'terraform validate'
& $cap -Name fig14_terraform_plan -Cwd $inf -Rows 44 -Commands 'terraform plan -out tfplan | Select-Object -Last 38'
& $cap -Name fig15_terraform_apply -Cwd $inf -Rows 44 -TimeoutSec 2400 -Commands 'terraform apply tfplan | Select-Object -Last 34'
& $cap -Name fig16_terraform_state -Cwd $inf -Rows 20 -Commands 'terraform state list', 'terraform output urls'
& $cap -Name fig17_cluster_status -Rows 34 -Commands 'minikube status -p p4-fraud', 'kubectl get nodes -o wide', 'kubectl get namespaces', 'kubectl get resourcequota,limitrange -n fraud-detection', 'docker port p4-fraud'
