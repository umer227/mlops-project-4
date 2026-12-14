<#
  Send sample transactions (tests\sample_transactions.json) to the fraud API and print the answers.
  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict.ps1 [-Url http://127.0.0.1:30080] [-Count 1]
#>
param([string] $Url = 'http://127.0.0.1:30080', [int] $Count = 1)
# wait until the API is ready (container / pods may still be starting)
for ($i = 0; $i -lt 60; $i++) {
    try { $null = Invoke-RestMethod "$Url/health" -TimeoutSec 3; break } catch { Start-Sleep 2 }
}
$samples = Get-Content -Raw (Join-Path $PSScriptRoot '..\tests\sample_transactions.json') | ConvertFrom-Json
$rows = foreach ($kind in 'legitimate', 'fraudulent') {
    foreach ($tx in ($samples.$kind | Select-Object -First 2)) {
        for ($i = 0; $i -lt $Count; $i++) {
            $r = Invoke-RestMethod -DisableKeepAlive -Method Post -Uri "$Url/predict" -ContentType 'application/json' -Body ($tx | ConvertTo-Json)
            [pscustomobject]@{ actual = $kind; amount = $tx.Amount; prediction = $r.prediction
                               fraud_probability = $r.fraud_probability; model_version = $r.model_version; served_by = $r.served_by }
        }
    }
}
$rows | Format-Table -AutoSize
