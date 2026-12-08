# Sentido por route_id: cache (Z: una vez por dia) y analisis, con keep_awake. Uso: lanzar.ps1 [cache|analisis|todo]
param([string]$Que = "todo")
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
$R = "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
Set-Location $R
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Log = "data\ml\sentido_route_id\logs"
New-Item -ItemType Directory -Force $Log | Out-Null
$k = Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log\keep_awake.log"
Start-Sleep 3
Get-Content "$Log\keep_awake.log"

function Correr($nombre, $args_) {
    $p = Start-Process $PY -ArgumentList $args_ -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log\$nombre.log" -RedirectStandardError "$Log\$nombre.err"
    $null = $p.Handle
    $p.PriorityClass = "BelowNormal"
    $p.WaitForExit()
    Write-Output "$nombre codigo $($p.ExitCode) $(Get-Date -Format s)"
}
if ($Que -in @("cache", "todo")) { Correr "cache" @("-u", "-m", "experiments.sentido_route_id.cache", "--workers", "6") }
if ($Que -in @("analisis", "todo")) { Correr "analisis" @("-u", "-m", "experiments.sentido_route_id.analisis", "--workers", "5") }
Stop-Process $k.Id -ErrorAction SilentlyContinue
