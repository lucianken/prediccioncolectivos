# Dias fit de ../../v2 (ajuste.json), SOLO la linea 34, re-segmentados con los recorridos g1p (G1 + 34A):
#   1. cache_dias (copia local del dia + load_day g1p de la 34: pings y viajes ex post geo2 + geo3)
#   2. red.grabacion v0 de la 34 con el export g1p, lotes cada 20 min (como ../../v2/grab_fit.ps1)
# Salidas en data/ml/ramal_bayes/v2_10d/fix34/ (cache/, grab_fit/). keep_awake sobre este proceso. Salta lo hecho.
# Uso (desde `prediccion colectivos`): powershell -File experiments\ramal_bayes\v2_10d\fix34\fit.ps1 [-Max 4]
param([int]$Max = 4)
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\ramal_bayes\v2_10d\fix34"
$Cache = "$Data\cache"
$Out = "$Data\grab_fit"
New-Item -ItemType Directory -Force $Cache, $Out | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake_fit.log"
$Dias = "2026-07-20,2026-07-23,2026-07-28,2026-07-31,2026-08-03,2026-08-06,2026-08-09,2026-08-12,2026-08-30,2026-09-01,2026-09-02,2026-09-12,2026-09-13,2026-09-14"
$Shapes = "data/ml/recorridos/g1_mas_propios/line_shapes"
& $PY -u -m experiments.ramal_bayes.v2_10d.cache_dias --days $Dias --lines 34 --shapes-dir $Shapes --geom g1p --cache $Cache --workers $Max > "$Data\cache_fit.log" 2> "$Data\cache_fit.err"
Write-Output "cache codigo $LASTEXITCODE $(Get-Date -Format s)"
$jobs = @()
foreach ($d in ($Dias -split ",")) {
    $o = "$Out\${d}_v0.parquet"
    if (Select-String -Path "$Out\${d}_v0.log" -Pattern "identificador" -Quiet -ErrorAction SilentlyContinue) { continue }
    while (($jobs | Where-Object { -not $_.HasExited }).Count -ge $Max) { Start-Sleep 10 }
    $jobs += Start-Process $PY -ArgumentList "-u","-m","red.grabacion","--grabacion","$Cache/$d.ndjson.gz","--paquete","data/ml/export/path_v4_l1_s1_g1p","--label-map","LABEL_LINE_MAP.json","--identificador","v0","--salida","$o","--procesos","1","--cada","1200","--lineas","34" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Out\${d}_v0.log" -RedirectStandardError "$Out\${d}_v0.err"
}
$jobs | ForEach-Object { $_.WaitForExit() }
Write-Output "fit fin $(Get-Date -Format s)"
