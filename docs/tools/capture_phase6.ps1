# Phase 6: clean docker build retakes, CI/CD result, git history.
$cap = Join-Path $PSScriptRoot 'capture.ps1'
$denv = '& minikube -p p4-fraud docker-env --shell powershell | Invoke-Expression'

# cmd /c ... 2>&1 merges BuildKit progress (stderr) into stdout so PowerShell does not print it as red errors.
& $cap -Name fig09_docker_build -Rows 40 -Commands 'cmd /c "docker build --progress=plain -t fraud-api:dev . 2>&1" | Select-Object -Last 22', 'docker images fraud-api'
& $cap -Name fig18_image_in_cluster -Rows 40 -Commands $denv, 'cmd /c "docker build --progress=plain -t fraud-api:1.0.0 . 2>&1" | Select-Object -Last 14', 'docker images fraud-api'
& $cap -Name fig27_cicd_result -Rows 46 -Commands 'kubectl rollout history deployment/fraud-api -n fraud-detection', 'kubectl get replicasets -n fraud-detection -o wide', 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1'
& $cap -Name fig26_git_log -Rows 22 -Commands 'git log --oneline --graph -n 8', 'git remote -v', 'git status --short --branch'
