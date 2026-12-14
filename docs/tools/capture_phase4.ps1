# Phase 4: image in the cluster, Deployment/ReplicaSet/Service, self-healing, load balancing, monitoring.
$cap = Join-Path $PSScriptRoot 'capture.ps1'
$inf = 'D:\mlops project 4\infra'
$py = '.\.venv\Scripts\python.exe'
$denv = '& minikube -p p4-fraud docker-env --shell powershell | Invoke-Expression'

& $cap -Name fig14_terraform_plan -Cwd $inf -Rows 44 -Commands 'terraform show tfplan | Select-Object -Last 36'
& $cap -Name fig18_image_in_cluster -Rows 40 -Commands $denv, 'docker build --progress=plain -t fraud-api:1.0.0 . 2>&1 | Select-Object -Last 14', 'docker images fraud-api'
& $cap -Name fig19_k8s_deploy -Rows 22 -Commands 'kubectl apply -k k8s\fraud-api', 'kubectl rollout status deployment/fraud-api -n fraud-detection --timeout=300s'
& $cap -Name fig20_replicaset_pods -Rows 26 -Commands 'kubectl get deployment,replicaset,pods,service -n fraud-detection -o wide'
& $cap -Name fig21_replicaset_describe -Rows 40 -Commands 'kubectl describe replicaset -n fraud-detection -l app=fraud-api | Select-Object -First 36'
& $cap -Name fig22_self_healing -Rows 30 -Commands `
    '$victim = (kubectl get pods -n fraud-detection -l app=fraud-api -o jsonpath="{.items[0].metadata.name}"); kubectl delete pod $victim -n fraud-detection', `
    'kubectl get pods -n fraud-detection -l app=fraud-api', 'Start-Sleep 20; kubectl get pods -n fraud-detection -l app=fraud-api', `
    'kubectl get events -n fraud-detection --field-selector involvedObject.kind=ReplicaSet --sort-by=.lastTimestamp | Select-Object -Last 4'
& $cap -Name fig23_load_balancing -Rows 26 -Commands 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:30080 -Count 2'
& $cap -Name fig24_monitoring_deploy -Rows 40 -Commands 'kubectl apply -k k8s\monitoring', 'kubectl rollout status deployment/prometheus -n monitoring --timeout=600s', 'kubectl rollout status deployment/grafana -n monitoring --timeout=600s', 'kubectl get pods,services -n monitoring'
