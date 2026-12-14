# Phase 1: tools, project files, MLflow server, dataset, training, registry export.
$cap = Join-Path $PSScriptRoot 'capture.ps1'
$py = '.\.venv\Scripts\python.exe'

& $cap -Name fig01_tool_versions -Rows 30 -Commands 'python --version', "$py --version", 'docker --version', 'minikube version', 'terraform version', 'kubectl version --client', 'git --version'
& $cap -Name fig02_project_files -Rows 34 -Commands 'Get-ChildItem -Directory | Select-Object Name', 'Get-ChildItem app, src, tests, scripts -File | Select-Object Directory, Name, Length | Format-Table -AutoSize'
& $cap -Name fig03_mlflow_server -Rows 20 -Commands 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\mlflow.ps1', 'docker ps --filter name=p4-mlflow --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"', '(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5001/health).Content'
& $cap -Name fig04_dataset_download -Rows 22 -Commands "$py src\get_data.py --out data\download_check\creditcard.csv --cache data\download_check\cache", "$py -c `"import pandas as pd; df = pd.read_csv('data/creditcard.csv'); print(df.shape); print(df['Class'].value_counts()); print(df[['V1','V2','V14','Amount','Class']].head())`""
& $cap -Name fig05_training_run -Rows 40 -Commands "$py src\train.py --n-estimators 100 --max-depth 12"
& $cap -Name fig06_export_model -Rows 16 -Commands "$py src\export_model.py --alias champion --out model", 'Get-ChildItem model | Select-Object Name, Length'
