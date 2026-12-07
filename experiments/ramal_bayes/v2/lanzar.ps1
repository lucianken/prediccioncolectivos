# F2: candidatos v0 en dias fit (grab_fit.ps1), features en vivo (extraer.ps1), ajuste/eleccion/aplicacion (correr.py) y vara (vara.py).
# Este script corre los dos ultimos pasos; keep_awake sobre este proceso.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\v2\lanzar.ps1
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\ramal_bayes\v2"
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake_lanzar.log"
& $PY -u -m experiments.ramal_bayes.v2.correr > "$Data\correr.log" 2> "$Data\correr.err"
Write-Output "correr codigo $LASTEXITCODE $(Get-Date -Format s)"
if ($LASTEXITCODE -ne 0) { exit 1 }
& $PY -u -m experiments.ramal_bayes.v2.vara > "$Data\vara.log" 2> "$Data\vara.err"
Write-Output "vara codigo $LASTEXITCODE $(Get-Date -Format s)"
