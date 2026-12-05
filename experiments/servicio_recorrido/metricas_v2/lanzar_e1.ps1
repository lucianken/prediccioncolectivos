# Capa 1 con G1 (prediccion/replay/geometria.py), en cadena: espera la grabacion de red.grabacion (pC) en $Grab, E1 de
# las 129 lineas x 4 dias (replay_e1), enriquecer y fuera_de_v/diagnostico. Salta lo ya hecho; keep_awake sobre este proceso.
# Uso (desde `prediccion colectivos`): powershell -File experiments\servicio_recorrido\metricas_v2\lanzar_e1.ps1
param(
    [string]$Grab = "data\ml\replay\recorrido_g1",
    [string]$E1 = "data\ml\replay\metricas_v2\e1_g1",
    [string]$Data = "data\ml\vara_capa1_g1",
    [int]$Workers = 3
)
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$DAYS = "2026-09-15,2026-09-16,2026-09-19,2026-10-04"
New-Item -ItemType Directory -Force $E1, $Data | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\keep_awake.log"
foreach ($d in ($DAYS -split ",")) {
    while (-not ((Test-Path "$Grab\${d}_prior.parquet") -and (Test-Path "$Grab\${d}_v0.parquet"))) { Start-Sleep 60 }
}
$L78 = (Get-Content "experiments\servicio_recorrido\lineas_78_por_ganancia.txt" -Raw).Trim()
$U = ((Import-Csv "experiments\prior_ramal_cabecera\etapa0_lineas.csv") | Where-Object { $_.nivel -eq "unico" } | ForEach-Object { $_.line }) -join ","
$TODAS = "$L78,$U"
function Correr($nombre, $args_) {
    $p = Start-Process $PY -ArgumentList $args_ -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Data\$nombre.log" -RedirectStandardError "$Data\$nombre.err"
    $null = $p.Handle
    $p.PriorityClass = "BelowNormal"
    $p.WaitForExit()
    Write-Output "$nombre codigo $($p.ExitCode) $(Get-Date -Format s)"
}
Write-Output "inicio E1 $(Get-Date -Format s)"
Correr "e1" @("-u", "-m", "experiments.servicio_recorrido.metricas_v2.replay_e1", "--days", $DAYS, "--lines", $TODAS, "--chunks", "12", "--workers", $Workers, "--out", $E1, "--grab", $Grab)
Correr "enr" @("-u", "-m", "experiments.vara_capa1.enriquecer", "--days", $DAYS, "--e1", $E1, "--out", "$Data\enr", "--workers", "6")
Correr "fuera_de_v" @("-u", "-m", "experiments.vara_capa1.fuera_de_v.diagnostico", "--days", $DAYS, "--e1", $E1, "--out", "$Data\fuera_de_v", "--workers", "6")
Write-Output "listo $(Get-Date -Format s)"
