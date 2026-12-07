# Candidatos v0 (red.grabacion) en dias fit para entrenar/calibrar F2: 87 lineas multi-ramal, lotes cada 20 min, 06-23 h.
# Dias usados: fit-train cada 3er dia 07-20 -> 08-12 y 08-30; fit-valid 09-01 -> 09-14 con grabacion (09-03 sale vacio).
# 08-15 -> 08-27 se planearon y se omitieron por tiempo (2026-12-07). 3 dias en paralelo; keep_awake sobre este proceso.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\v2\grab_fit.ps1 [-Max 3] [-Reverso]
# (una segunda instancia con -Reverso reparte los dias: cada una salta los que ya empezo la otra).
param([int]$Max = 3, [switch]$Reverso, [string]$Solo = "")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Out = "data\ml\ramal_bayes\v2\grab_fit"
New-Item -ItemType Directory -Force $Out | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Out\keep_awake.log"
$Lineas = "4,7,8,9,12,15,20,21,24,28,29,31,33,34,37,39,42,45,46,47,50,51,53,55,57,59,60,61,62,63,64,68,71,78,80,85,86,87,88,91,92,93,95,96,98,100,101,105,106,107,110,113,114,115,117,118,126,127,129,130,132,136,143,145,150,151,152,160,161,163,164,166,168,169,172,174,176,178,179,180,181,182,185,188,194,195,197"
$Dias = @("2026-07-20","2026-07-23","2026-07-28","2026-07-31","2026-08-03","2026-08-06","2026-08-09","2026-08-12","2026-08-30","2026-09-01","2026-09-02","2026-09-03","2026-09-12","2026-09-13","2026-09-14")
if ($Solo) { $Dias = $Solo.Split(",") }
if ($Reverso) { [array]::Reverse($Dias) }
$jobs = @()
foreach ($d in $Dias) {
    $o = "$Out\${d}_v0.parquet"
    while (($jobs | Where-Object { -not $_.HasExited }).Count -ge $Max) { Start-Sleep 10 }
    if (Test-Path $o) { continue }
    $jobs += Start-Process $PY -ArgumentList "-u","-m","red.grabacion","--grabacion","Z:/grabaciones/$d.ndjson.gz","--paquete","data/ml/export/path_v4_l1_s1","--label-map","LABEL_LINE_MAP.json","--identificador","v0","--salida","$o","--procesos","2","--cada","1200","--lineas",$Lineas -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Out\${d}_v0.log" -RedirectStandardError "$Out\${d}_v0.err"
}
$jobs | ForEach-Object { $_.WaitForExit() }
Write-Output "grab_fit fin $(Get-Date -Format s)"
