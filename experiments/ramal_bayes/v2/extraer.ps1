# Features en vivo (extraer.py) para los dias dados; keep_awake sobre este proceso. Salta lo ya hecho.
# Uso: powershell -File experiments\ramal_bayes\v2\extraer.ps1 -Dias 2026-09-15,2026-09-16 -Workers 2
param([string]$Dias, [int]$Workers = 2, [string]$Tag = "extraer")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\ramal_bayes\v2"
New-Item -ItemType Directory -Force "$Data\feat" | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake_$Tag.log"
& $PY -u -m experiments.ramal_bayes.v2.extraer --days $Dias --workers $Workers --esperar > "$Data\$Tag.log" 2> "$Data\$Tag.err"
Write-Output "$Tag codigo $LASTEXITCODE $(Get-Date -Format s)"
