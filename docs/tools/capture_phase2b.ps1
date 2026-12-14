$cap = Join-Path $PSScriptRoot 'capture.ps1'
& $cap -Name fig10_docker_run -Rows 26 -Commands `
    'docker run -d --name p4-api-test -p 127.0.0.1:8000:8000 --memory 300m fraud-api:dev', `
    'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:8000', `
    'docker ps --filter name=p4-api-test --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"', 'docker rm -f p4-api-test'
