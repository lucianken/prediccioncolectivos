# Capa 1 de la fuente F: candidatos de las 9 lineas multi-ramal sin grabacion v0 (red.grabacion), pF por fila (calcular.py)
# y vara (vara.py). Salta lo ya hecho; keep_awake sobre este proceso.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\capa1\lanzar.ps1
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\ramal_bayes\capa1"
$Grab9 = "$Data\grab9"
New-Item -ItemType Directory -Force $Grab9 | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake.log"
foreach ($d in @("2026-09-15", "2026-09-16", "2026-09-19", "2026-10-04")) {
    $o = "$Grab9\${d}_v0.parquet"
    if (Test-Path $o) { continue }
    & $PY -u -m red.grabacion --grabacion "Z:/grabaciones/$d.ndjson.gz" --paquete data/ml/export/path_v4_l1_s1 --label-map LABEL_LINE_MAP.json --identificador v0 --salida "$o.tmp" --procesos 2 --cada 600 --lineas 115,118,136,143,166,53,61,87,92 > "$Grab9\${d}_v0.log" 2>&1
    if ($LASTEXITCODE -eq 0) { Move-Item "$o.tmp" $o }
}
& $PY -u -m experiments.ramal_bayes.capa1.calcular --workers 2 > "$Data\calcular.log" 2> "$Data\calcular.err"
Write-Output "calcular codigo $LASTEXITCODE $(Get-Date -Format s)"
& $PY -u -m experiments.ramal_bayes.capa1.vara > "$Data\vara.log" 2> "$Data\vara.err"
Write-Output "vara codigo $LASTEXITCODE $(Get-Date -Format s)"
