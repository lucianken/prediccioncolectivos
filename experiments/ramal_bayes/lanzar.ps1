# Distancias de los pings (pings.py, los 71 dias de la etapa 1) y analisis (analisis.py). Salta los dias ya hechos; keep_awake sobre este proceso.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\lanzar.ps1
param([int]$Workers = 4)
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Log = "data\ml\ramal_bayes"
New-Item -ItemType Directory -Force $Log | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log\keep_awake.log"
& $PY -u experiments/ramal_bayes/pings.py --workers $Workers > "$Log\pings.log" 2> "$Log\pings.err"
Write-Output "pings codigo $LASTEXITCODE $(Get-Date -Format s)"
& $PY -u experiments/ramal_bayes/analisis.py > "$Log\analisis.log" 2> "$Log\analisis.err"
Write-Output "analisis codigo $LASTEXITCODE $(Get-Date -Format s)"
