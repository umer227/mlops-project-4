# Phase 5: Jenkins
$cap = Join-Path $PSScriptRoot 'capture.ps1'
& $cap -Name fig25_jenkins_start -Rows 24 -TimeoutSec 900 -Commands 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\jenkins.ps1', 'docker ps --filter name=p4- --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"'
