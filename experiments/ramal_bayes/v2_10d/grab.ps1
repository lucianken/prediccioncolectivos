# Candidatos v0 (red.grabacion) de las 87 lineas multi-ramal con el export g1p, leyendo la copia local del dia
# (data/ml/cache_dias/{dia}.ndjson.gz), lotes cada 10 min 06-23 h (los instantes del replay, como la capa 1). Salta lo hecho.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\v2_10d\grab.ps1 -Dias ... [-Max 3]
param([string]$Dias, [int]$Max = 3)
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Out = "data\ml\ramal_bayes\v2_10d\grab"
New-Item -ItemType Directory -Force $Out | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Out\keep_awake.log"
$Lineas = "4,7,8,9,12,15,20,21,24,28,29,31,33,34,37,39,42,45,46,47,50,51,53,55,57,59,60,61,62,63,64,68,71,78,80,85,86,87,88,91,92,93,95,96,98,100,101,105,106,107,110,113,114,115,117,118,126,127,129,130,132,136,143,145,150,151,152,160,161,163,164,166,168,169,172,174,176,178,179,180,181,182,185,188,194,195,197"
$jobs = @()
foreach ($d in ($Dias -split ",")) {
    $o = "$Out\${d}_v0.parquet"
    if (Select-String -Path "$Out\${d}_v0.log" -Pattern "identificador" -Quiet -ErrorAction SilentlyContinue) { continue }
    Remove-Item $o -ErrorAction SilentlyContinue
    while (-not (Test-Path "data\ml\cache_dias\$d.ndjson.gz")) { Start-Sleep 20 }
    while (($jobs | Where-Object { -not $_.HasExited }).Count -ge $Max) { Start-Sleep 10 }
    $jobs += Start-Process $PY -ArgumentList "-u","-m","red.grabacion","--grabacion","data/ml/cache_dias/$d.ndjson.gz","--paquete","data/ml/export/path_v4_l1_s1_g1p","--label-map","LABEL_LINE_MAP.json","--identificador","v0","--salida","$o","--procesos","2","--cada","600","--lineas",$Lineas -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Out\${d}_v0.log" -RedirectStandardError "$Out\${d}_v0.err"
}
$jobs | ForEach-Object { $_.WaitForExit() }
Write-Output "grab fin $(Get-Date -Format s)"
