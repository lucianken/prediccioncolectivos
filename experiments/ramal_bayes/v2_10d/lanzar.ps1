# F2 de ../v2 (sin re-ajustar) medido con la capa 1 en 10 dias con G1 + 34A (g1p). Pasos, en cadena (saltan lo ya hecho):
#   0. armar_g1p.js + export_path_onnx --reshape (a mano, una vez; ver INFORME.md)
#   1. cache.ps1 (copia local de cada dia + parseo g1p)   2. grab.ps1 (red.grabacion v0, 87 multi-ramal)
#   3. replay_e1 --cache (129 lineas)   4. extraer --medicion --cache   5. aplicar   6. vara   7. distribucion
# keep_awake sobre este proceso. Uso (desde `prediccion colectivos`):
#   powershell -File experiments\ramal_bayes\v2_10d\lanzar.ps1 [-WE1 10] [-WEx 5]
param([int]$WE1 = 10, [int]$WEx = 5, [string]$Dias = "2026-09-15,2026-09-16,2026-10-08,2026-10-09,2026-10-05,2026-10-07,2026-09-19,2026-10-10,2026-10-04,2026-10-12")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\ramal_bayes\v2_10d"
$E1 = "data\ml\replay\metricas_v2\e1_g1p_10d"
$Shapes = "data/ml/recorridos/g1_mas_propios/line_shapes"
$Model = "data/ml/export/path_v4_l1_s1_g1p"
$DAYS = $Dias
New-Item -ItemType Directory -Force $E1, "$Data\feat", "$Data\pF" | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake_lanzar.log"
foreach ($d in ($DAYS -split ",")) {
    while (-not (Test-Path "data\ml\cache_dias\$d\g1p\LISTO")) { Start-Sleep 30 }
}
function Paso($nombre, $args_) {
    $t = Get-Date
    & $PY @args_ > "$Data\$nombre.log" 2> "$Data\$nombre.err"
    $c = $LASTEXITCODE
    Write-Output "$nombre codigo $c $([int]((Get-Date) - $t).TotalSeconds)s $(Get-Date -Format s)"
    if ($c -ne 0) { exit 1 }
}
$L = (Get-Content "$Data\lineas129.txt" -Raw).Trim()
Paso "e1" @("-u", "-m", "experiments.servicio_recorrido.metricas_v2.replay_e1", "--days", $DAYS, "--lines", $L, "--chunks", "12", "--workers", $WE1, "--out", $E1, "--model", $Model, "--shapes-dir", $Shapes, "--grab", "$Data\grab", "--cache", "data/ml/cache_dias", "--geom", "g1p")
foreach ($d in ($DAYS -split ",")) {
    while (-not (Select-String -Path "$Data\grab\${d}_v0.log" -Pattern "identificador" -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep 30 }
}
Paso "extraer" @("-u", "-m", "experiments.ramal_bayes.v2.extraer", "--days", $DAYS, "--workers", $WEx, "--out", "$Data\feat", "--medicion", "--e1", $E1, "--grabs", "$Data\grab", "--export", "$Model/lines", "--shapes-dir", $Shapes, "--cache", "data/ml/cache_dias", "--geom", "g1p")
Paso "aplicar" @("-u", "-m", "experiments.ramal_bayes.v2_10d.aplicar", "--days", $DAYS, "--feat", "$Data\feat", "--e1", $E1, "--pf", "$Data\pF")
Paso "vara" @("-u", "-m", "experiments.ramal_bayes.v2_10d.vara", "--workers", "8")
Paso "distribucion" @("-u", "-m", "experiments.ramal_bayes.v2_10d.distribucion")
Write-Output "listo $(Get-Date -Format s)"
