$cap = Join-Path $PSScriptRoot 'capture.ps1'
$py = '.\.venv\Scripts\python.exe'
& $cap -Name fig22_self_healing -Rows 30 -Commands `
    '$victim = (kubectl get pods -n fraud-detection -l app=fraud-api -o jsonpath="{.items[0].metadata.name}"); kubectl delete pod $victim -n fraud-detection', `
    'kubectl get pods -n fraud-detection -l app=fraud-api', 'kubectl wait pod -n fraud-detection -l app=fraud-api --for=condition=Ready --timeout=180s', 'kubectl get pods -n fraud-detection -l app=fraud-api', `
    'kubectl get events -n fraud-detection --field-selector involvedObject.kind=ReplicaSet --sort-by=.lastTimestamp | Select-Object -Last 3'
& $cap -Name fig23_load_balancing -Rows 34 -Commands 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:30080 -Count 2', "$py scripts\load_test.py --seconds 30 --rps 10"
