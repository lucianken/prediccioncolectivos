# Relevamiento de ramales faltantes en las 129 líneas, de punta a punta (saltan lo ya hecho). keep_awake sobre este proceso.
#   1. cache_dias: copia local de cada día + load_day (geo2 + geo3) con G1 + 34A (data/ml/cache_dias/{día}/g1p)
#   2. extraer: viajes, tramos fuera y coches por día (data/ml/relevamiento/dias)
#   3. oficial: trazados GCBA epok contra los recorridos cargados        4. analizar: grupos, clases y tabla por línea
#   4b. reclasificar: separa la corrección de trazado en trazados (corrección / ramal en línea subcargada / cambio)
#   5. candidatos: lista ordenada y salvedades    5b. cruce: CuandoSubo y oficiales    6. peso: cota en la capa 1 (e1_g1p_10d)
# La capa 1 antes / después de los candidatos principales va aparte: capa1.ps1.
# Uso (desde `prediccion colectivos`): powershell -File experiments\fraccionados\relevamiento\relevamiento.ps1 [-Dias ...]
param([string]$Dias = "2026-09-15,2026-09-16,2026-09-17,2026-09-18,2026-09-19,2026-09-20,2026-09-21,2026-09-22,2026-09-23,2026-09-24,2026-09-25,2026-09-26,2026-10-02,2026-10-03,2026-10-04,2026-10-05,2026-10-06,2026-10-07,2026-10-08,2026-10-09,2026-10-10,2026-10-11,2026-10-12,2026-10-13,2026-10-14", [int]$Workers = 4)
$PY = "C:\Users\LK\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location "C:\Users\LK\Documents\Dondeestaelbondi\prediccion colectivos"
$env:PYTHONPATH = "."
$env:PYTHONIOENCODING = "utf-8"
$Data = "data\ml\relevamiento"
New-Item -ItemType Directory -Force $Data | Out-Null
Start-Process $PY -ArgumentList "prediccion/scripts/keep_awake.py", $PID -WindowStyle Hidden -RedirectStandardOutput "$Data\keep_awake_relevamiento.log" | Out-Null
function Paso($nombre, $args_) {
    $t = Get-Date
    & $PY @args_ > "$Data\$nombre.log" 2> "$Data\$nombre.err"
    $c = $LASTEXITCODE
    Write-Output "$nombre codigo $c $([int]((Get-Date) - $t).TotalSeconds)s $(Get-Date -Format s)"
    if ($c -ne 0) { exit 1 }
}
$L = (Get-Content "data\ml\ramal_bayes\v2_10d\lineas129.txt" -Raw).Trim()
Paso "cache" @("-u", "-m", "experiments.ramal_bayes.v2_10d.cache_dias", "--days", $Dias, "--lines", $L, "--shapes-dir", "data/ml/recorridos/g1_mas_propios/line_shapes", "--geom", "g1p", "--workers", "3")
Paso "extraer" @("-u", "-m", "experiments.fraccionados.relevamiento.extraer", "--days", $Dias, "--workers", $Workers)
Paso "oficial" @("-u", "-m", "experiments.fraccionados.relevamiento.oficial")
Paso "analizar" @("-u", "-m", "experiments.fraccionados.relevamiento.analizar")
Paso "reclasificar" @("-u", "-m", "experiments.fraccionados.relevamiento.reclasificar")
Paso "candidatos" @("-u", "-m", "experiments.fraccionados.relevamiento.candidatos")
Paso "cruce" @("-u", "-m", "experiments.fraccionados.relevamiento.cruce")
Paso "peso" @("-u", "-m", "experiments.fraccionados.relevamiento.peso", "--workers", "8")
Write-Output "listo $(Get-Date -Format s)"
