$cap = Join-Path $PSScriptRoot 'capture.ps1'
$py = '.\.venv\Scripts\python.exe'
& $cap -Name fig05_training_run -Rows 34 -Commands "$py src\train.py --n-estimators 200 --max-depth 20"
& $cap -Name fig06_export_model -Rows 16 -Commands "$py src\export_model.py --alias champion --out model", 'Get-ChildItem model | Select-Object Name, Length'
