# Capa 1 antes / después de cargar los propios de medición (propios/), en las líneas de los candidatos principales y los 10
# días de experiments/ramal_bayes/v2_10d. «Antes» = data/ml/replay/metricas_v2/e1_g1p_10d (G1 + 34A, ya corrido).
# Pasos (saltan lo hecho): 1. propios.py + armar_relevamiento.js + export --reshape  2. cache_dias con los recorridos nuevos
# 3. replay_fijo (replay_e1 con las mismas paradas que «antes»), un proceso por línea y mitad de días  4. capa1_linea.py
# keep_awake sobre este proceso. Uso (desde `prediccion colectivos`):
#   powershell -File experiments\fraccionados\relevamiento\capa1.ps1 [-Lineas 117,152,164,194]
param([string]$Lineas = "117,152,164,194")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\relevamiento"
$Shapes = "data/ml/recorridos/g1p_relevamiento/line_shapes"
$Model = "data/ml/export/path_v4_l1_s1_g1p_relevamiento"
$Out = "$Data\e1_despues"
$Ref = "data/ml/replay/metricas_v2/e1_g1p_10d"
$D1 = "2026-09-15,2026-09-16,2026-10-08,2026-10-09,2026-10-05"
$D2 = "2026-10-07,2026-09-19,2026-10-10,2026-10-04,2026-10-12"
New-Item -ItemType Directory -Force $Out, "$Data\grab_vacio", "$Data\cache" | Out-Null
Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -RedirectStandardOutput "$Data\keep_awake_capa1.log" | Out-Null
& $PY -m experiments.fraccionados.relevamiento.propios > "$Data\propios.log"
node experiments/fraccionados/relevamiento/armar_relevamiento.js --fecha 2026-09-15 > "$Data\armar.log"
if (-not (Test-Path "$Model\manifest.json")) {
    & $PY prediccion/scripts/export_path_onnx.py --ckpt data/ml/v4_sub/runs/path_lr2e-3_s1/path_eta_best.pt --out $Model --shapes-dir $Shapes --reshape > "$Data\export.log"
}
& $PY -u -m experiments.ramal_bayes.v2_10d.cache_dias --days "$D1,$D2" --lines $Lineas --shapes-dir $Shapes --geom g1pr --cache "$Data\cache" --workers 4 > "$Data\cache.log" 2> "$Data\cache.err"
Write-Output "cache codigo $LASTEXITCODE $(Get-Date -Format s)"
$jobs = @()
foreach ($ln in ($Lineas -split ",")) {
    foreach ($par in @(@("a", $D1), @("b", $D2))) {
        $jobs += Start-Process $PY -ArgumentList "-u", "-m", "experiments.fraccionados.relevamiento.replay_fijo", "--ref", $Ref, "--", "--days", $par[1], "--lines", $ln, "--out", $Out, "--model", $Model, "--shapes-dir", $Shapes, "--grab", "$Data\grab_vacio", "--cache", "$Data\cache", "--geom", "g1pr" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\e1_${ln}_$($par[0]).log" -RedirectStandardError "$Data\e1_${ln}_$($par[0]).err"
    }
}
$jobs | ForEach-Object { $_.WaitForExit() }
Write-Output "e1 fin $(Get-Date -Format s)"
& $PY -m experiments.fraccionados.relevamiento.capa1_linea --lineas $Lineas > "$Data\capa1_linea.log" 2>&1
Write-Output "listo $(Get-Date -Format s)"
