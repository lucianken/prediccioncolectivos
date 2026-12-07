# memoria.py con keep_awake sobre este proceso. Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\historial\lanzar.ps1
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Log = "data\ml\ramal_bayes\historial"
New-Item -ItemType Directory -Force $Log | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log\keep_awake.log"
& $PY -u experiments/ramal_bayes/historial/memoria.py > "$Log\memoria.log" 2> "$Log\memoria.err"
Write-Output "memoria codigo $LASTEXITCODE $(Get-Date -Format s)"
