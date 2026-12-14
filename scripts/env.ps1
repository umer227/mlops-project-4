# Dot-source in every PowerShell window used for this project:   . .\scripts\env.ps1
# Keeps this project's minikube profile and kubeconfig apart from older projects.
$env:MINIKUBE_HOME       = 'D:\p4-data\minikube'
$env:KUBECONFIG          = 'D:\p4-data\kube\config'
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5001'
$env:MLFLOW_DISABLE_TELEMETRY = 'true'
$env:TF_CLI_ARGS_plan    = '-no-color'
$env:TF_CLI_ARGS_apply   = '-no-color'
# native tools (terraform, kubectl) print UTF-8; decode it correctly when piped
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
