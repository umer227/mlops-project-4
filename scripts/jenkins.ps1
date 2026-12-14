<#
  Build and start Jenkins in Docker (container p4-jenkins) on the cluster's Docker network "p4-fraud".

  - UI only on this computer: http://127.0.0.1:8091 (no setup wizard, no login: local demo only)
  - kubeconfig + Docker TLS certs of the cluster are copied to D:\p4-data\jenkins (OUTSIDE the repository,
    they contain private keys) and mounted read-only
  - the dataset folder is mounted read-only at /data (too big for git)
  - the job "fraud-detection-cicd" is created at start-up from the Jenkinsfile in the GitHub repository

  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\jenkins.ps1 [-Rebuild]
#>
param([switch] $Rebuild, [string] $Secrets = 'D:\p4-data\jenkins')
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
. (Join-Path $PSScriptRoot 'env.ps1')

if ($Rebuild -or -not (docker images -q p4-jenkins:local)) {
    docker build -t p4-jenkins:local -f (Join-Path $project 'jenkins\Dockerfile') $project
    if ($LASTEXITCODE) { throw 'docker build failed' }
}

# kubeconfig with embedded certificates; API server address on the cluster's Docker network
$kube = Join-Path $Secrets 'kube'; $certs = Join-Path $Secrets 'docker-certs'
New-Item -ItemType Directory -Force $kube, $certs | Out-Null
$ip = (minikube ip -p p4-fraud).Trim()
$cfg = (kubectl config view --minify --flatten --context p4-fraud) -join "`n"
$cfg = $cfg -replace 'server: https://127\.0\.0\.1:\d+', "server: https://${ip}:8443"
[IO.File]::WriteAllText((Join-Path $kube 'config'), $cfg + "`n")
foreach ($f in 'ca.pem', 'cert.pem', 'key.pem') {
    Copy-Item (Join-Path $env:MINIKUBE_HOME ".minikube\certs\$f") $certs -Force
}

docker network connect p4-fraud p4-mlflow 2>$null
if (docker ps -a --format '{{.Names}}' | Select-String -SimpleMatch -Quiet 'p4-jenkins') { docker rm -f p4-jenkins | Out-Null }
docker run -d --name p4-jenkins --restart unless-stopped `
    --network p4-fraud --memory 1536m `
    -p 127.0.0.1:8091:8080 `
    -v p4-jenkins-home:/var/jenkins_home `
    -v "${kube}:/var/jenkins_home/.kube:ro" `
    -v "${certs}:/var/jenkins_home/.docker-p4:ro" `
    -v "$(Join-Path $project 'data'):/data:ro" `
    p4-jenkins:local | Out-Null
if ($LASTEXITCODE) { throw 'docker run failed' }

Write-Host 'Waiting for Jenkins ...'
for ($i = 0; $i -lt 60; $i++) {
    try { if ((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8091/login -TimeoutSec 5).StatusCode -eq 200) { break } } catch { }
    Start-Sleep 5
}
docker exec p4-jenkins kubectl get nodes
Write-Host 'Jenkins is up: http://127.0.0.1:8091/job/fraud-detection-cicd/'
