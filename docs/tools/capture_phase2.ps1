# Phase 2: export (re-capture), unit tests, API locally, Docker build/run.
$cap = Join-Path $PSScriptRoot 'capture.ps1'
$py = '.\.venv\Scripts\python.exe'
& $cap -Name fig06_export_model -Rows 16 -Commands "$py src\export_model.py --alias champion --out model", 'Get-ChildItem model | Select-Object Name, Length'
& $cap -Name fig07_unit_tests -Rows 20 -Commands "$py -m pytest -v -p no:cacheprovider"
& $cap -Name fig08_api_local -Rows 26 -Commands `
    "`$api = Start-Process $py -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8001' -PassThru -WindowStyle Hidden; Start-Sleep 8", `
    'Invoke-RestMethod http://127.0.0.1:8001/health', `
    'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:8001', `
    'Stop-Process -Id $api.Id'
& $cap -Name fig09_docker_build -Rows 34 -Commands 'docker build -t fraud-api:dev .', 'docker images fraud-api'
& $cap -Name fig10_docker_run -Rows 26 -Commands `
    'docker run -d --name p4-api-test -p 127.0.0.1:8000:8000 --memory 300m fraud-api:dev', 'Start-Sleep 25; docker ps --filter name=p4-api-test --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"', `
    'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:8000', 'docker rm -f p4-api-test'
