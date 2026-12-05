# red.grabacion (prior de cabecera y v0) por dia, con el paquete y la carpeta de salida dados. Salta lo ya hecho.
# Uso (desde `prediccion colectivos`): powershell -File experiments\servicio_recorrido\grabar_dias.ps1 [-Paquete <export>] [-Salida <carpeta>] [-Dias d1,d2] [-Lineas l1,l2]
# Por defecto: G1 (data/ml/export/path_v4_l1_s1; ver prediccion/replay/geometria.py) -> data/ml/replay/recorrido_g1, 78 lineas, 4 dias.
param(
    [string]$Paquete = "data\ml\export\path_v4_l1_s1",
    [string]$Salida = "data\ml\replay\recorrido_g1",
    [string]$Dias = "2026-09-15,2026-09-16,2026-09-19,2026-10-04",
    [string]$Lineas = "",
    [int]$Procesos = 3
)
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
if (-not $Lineas) { $Lineas = (Get-Content "experiments\servicio_recorrido\lineas_78_por_ganancia.txt" -Raw).Trim() }
New-Item -ItemType Directory -Force $Salida | Out-Null
& $PY -c "import json,sys,time,red; from prediccion.replay import geometria as G; p=sys.argv[1]; open(sys.argv[2]+'/meta.json','w',encoding='utf-8').write(json.dumps({'fecha':time.strftime('%Y-%m-%dT%H:%M:%S'),'red_version':red.__version__,'dias':sys.argv[3].split(','),'lineas':sys.argv[4],'geometria':{'export':G.describir_export(p)},'nota':'red.grabacion lee los recorridos del paquete (lines/)'},indent=1))" $Paquete $Salida $Dias $Lineas
foreach ($d in ($Dias -split ",")) {
    $ps = @()
    foreach ($m in @("prior", "v0")) {
        $out = "$Salida\${d}_$m.parquet"
        if (Test-Path $out) { continue }
        if ($m -eq "prior") { $ident = "experiments.servicio_recorrido.prior:PriorCabecera=$d|data/ml/replay/prior/etapa1|token" } else { $ident = "v0" }
        $p = Start-Process $PY -ArgumentList "-u", "-m", "red.grabacion", "--grabacion", "Z:/grabaciones/$d.ndjson.gz", "--paquete", $Paquete, "--label-map", "LABEL_LINE_MAP.json", "--identificador", "`"$ident`"", "--salida", "$out.tmp", "--procesos", $Procesos, "--cada", "600", "--lineas", $Lineas -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Salida\${d}_$m.log" -RedirectStandardError "$Salida\${d}_$m.err"
        $null = $p.Handle
        $p.PriorityClass = "BelowNormal"
        $ps += , @($p, $out)
    }
    foreach ($x in $ps) {
        $x[0].WaitForExit()
        if ($x[0].ExitCode -eq 0 -and (Test-Path "$($x[1]).tmp")) { Move-Item "$($x[1]).tmp" $x[1] } else { Write-Output "fallo $($x[1]) (codigo $($x[0].ExitCode))" }
    }
}
Write-Output "grabacion terminada"
