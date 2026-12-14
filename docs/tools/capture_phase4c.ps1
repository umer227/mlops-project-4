$cap = Join-Path $PSScriptRoot 'capture.ps1'
$py = '.\.venv\Scripts\python.exe'
& $cap -Name fig23_load_balancing -Rows 34 -Commands 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 -Url http://127.0.0.1:30080 -Count 2', "$py scripts\load_test.py --seconds 30 --rps 10"
