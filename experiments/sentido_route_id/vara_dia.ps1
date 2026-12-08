# Vara de la capa 1 para el dia agregado (mismo codigo y config que los otros 3: replay_e1, enriquecer, fuera_de_v, correr),
# en carpetas propias de data/ml/sentido_route_id/vara/ para no mezclarlo con las salidas de vara_capa1. Luego, el cache
# de pings y viajes del experimento. Uso: .\vara_dia.ps1 2026-09-17
param([string]$Dia = "2026-09-17")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
$R = "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
Set-Location $R
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$V = "data\ml\sentido_route_id\vara"
$Log = "data\ml\sentido_route_id\logs"
New-Item -ItemType Directory -Force $Log, "$V\e1", "$V\enr", "$V\fuera_de_v", "$V\data" | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log\keep_awake_vara.log"
Start-Sleep 3
Get-Content "$Log\keep_awake_vara.log"
$meta = Get-Content "data\ml\replay\metricas_v2\e1_g1\meta.json" -Raw | ConvertFrom-Json
$L = $meta.invocaciones[0].lines

function Correr($nombre, $args_) {
    $p = Start-Process $PY -ArgumentList $args_ -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log\$nombre.log" -RedirectStandardError "$Log\$nombre.err"
    $null = $p.Handle
    $p.PriorityClass = "BelowNormal"
    $p.WaitForExit()
    Write-Output "$nombre codigo $($p.ExitCode) $(Get-Date -Format s)"
}
Write-Output "inicio $(Get-Date -Format s)"
Correr "e1_$Dia" @("-u", "-m", "experiments.servicio_recorrido.metricas_v2.replay_e1", "--days", $Dia, "--lines", $L, "--chunks", "12", "--workers", "6", "--out", "$V\e1")
Correr "enr_$Dia" @("-u", "-m", "experiments.vara_capa1.enriquecer", "--days", $Dia, "--workers", "6", "--e1", "$V\e1", "--out", "$V\enr")
Correr "fdv_$Dia" @("-u", "-m", "experiments.vara_capa1.fuera_de_v.diagnostico", "--days", $Dia, "--workers", "6", "--e1", "$V\e1", "--out", "$V\fuera_de_v")
Correr "correr_$Dia" @("-u", "-m", "experiments.vara_capa1.correr", "--B", "200", "--e1", "$V\e1", "--enr", "$V\enr", "--data", "$V\data", "--out", "$V\salidas")
Correr "cache_$Dia" @("-u", "-m", "experiments.sentido_route_id.cache", "--days", $Dia, "--workers", "6")
Stop-Process $k.Id -ErrorAction SilentlyContinue
