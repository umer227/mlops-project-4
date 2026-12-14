<#
  Start the MLflow tracking server + model registry in Docker (container p4-mlflow).
  UI: http://127.0.0.1:5001  (bound to this computer only)
  Backend store: SQLite, artifacts: served by the server (--serve-artifacts), both in volume p4-mlflow-data.
  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mlflow.ps1
#>
$ErrorActionPreference = 'Stop'
if (docker ps -a --format '{{.Names}}' | Select-String -SimpleMatch -Quiet 'p4-mlflow') {
    docker start p4-mlflow | Out-Null
} else {
    docker volume create p4-mlflow-data | Out-Null
    docker run -d --name p4-mlflow --restart unless-stopped --memory 700m `
        -e MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false `
        -p 127.0.0.1:5001:5000 -v p4-mlflow-data:/mlflow `
        ghcr.io/mlflow/mlflow:v3.18.1 `
        mlflow server --host 0.0.0.0 --port 5000 --workers 1 `
            --backend-store-uri sqlite:////mlflow/mlflow.db `
            --artifacts-destination /mlflow/artifacts --serve-artifacts `
            --allowed-hosts 'localhost:*,127.0.0.1:*,p4-mlflow:*,p4-mlflow' | Out-Null
}
# reachable by name from Jenkins (both on the cluster's Docker network)
if (docker network ls --format '{{.Name}}' | Select-String -SimpleMatch -Quiet 'p4-fraud') {
    docker network connect p4-fraud p4-mlflow 2>$null
}
for ($i = 0; $i -lt 30; $i++) {
    try { if ((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5001/health -TimeoutSec 3).StatusCode -eq 200) { break } } catch { }
    Start-Sleep 2
}
Write-Host 'MLflow is up: http://127.0.0.1:5001'
