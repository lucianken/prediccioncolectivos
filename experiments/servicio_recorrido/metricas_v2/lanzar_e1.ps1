# E1: 14 lineas x 4 dias y despues las 64 restantes (14 con 2 procesos, dejando uno para E0; 64 y despues las de un solo ramal con 3; keep_awake). Salta lo ya hecho.
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
$ROOT = "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
Set-Location $ROOT
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$DAYS = "2026-09-15,2026-09-16,2026-09-19,2026-10-04"
$L14 = "39,168,132,106,42,33,110,181,9,20,85,180,98,188"
$L78 = (Get-Content "experiments\servicio_recorrido\lineas_78_por_ganancia.txt" -Raw).Trim()
$L64 = (($L78 -split ",") | Where-Object { ($L14 -split ",") -notcontains $_ }) -join ","
$U = ((Import-Csv "experiments\prior_ramal_cabecera\etapa0_lineas.csv") | Where-Object { $_.nivel -eq "unico" } | ForEach-Object { $_.line }) -join ","
$log = "data\ml\replay\metricas_v2"
$k =Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -PassThru
foreach ($tanda in @(@("14", $L14, "4", "2"), @("64", $L64, "9", "3"), @("unicas", $U, "9", "3"))) {
    $p = Start-Process $PY -ArgumentList "-u", "-m", "experiments.servicio_recorrido.metricas_v2.replay_e1", "--days", $DAYS, "--lines", $tanda[1], "--chunks", $tanda[2], "--workers", $tanda[3] -WindowStyle Hidden -PassThru -RedirectStandardOutput "$log\e1_$($tanda[0]).log" -RedirectStandardError "$log\e1_$($tanda[0]).err"
    $p.PriorityClass = "BelowNormal"
    $p.WaitForExit()
}
