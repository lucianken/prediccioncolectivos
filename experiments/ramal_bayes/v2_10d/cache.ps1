# Cache local de los dias (copia de Z: + parseo con los recorridos g1p); keep_awake sobre este proceso. Salta lo ya hecho.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\v2_10d\cache.ps1 -Dias 2026-09-15,... -Workers 3
param([string]$Dias, [int]$Workers = 3, [string]$Tag = "cache")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\ramal_bayes\v2_10d"
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake_$Tag.log"
$L = (Get-Content "$Data\lineas129.txt" -Raw).Trim()
& $PY -u -m experiments.ramal_bayes.v2_10d.cache_dias --days $Dias --lines $L --shapes-dir data/ml/recorridos/g1_mas_propios/line_shapes --geom g1p --workers $Workers > "$Data\$Tag.log" 2> "$Data\$Tag.err"
Write-Output "$Tag codigo $LASTEXITCODE $(Get-Date -Format s)"
