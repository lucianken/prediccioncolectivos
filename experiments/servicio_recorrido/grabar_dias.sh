#!/bin/bash
# Corre red.grabacion (prior y v0) sobre los dias de la etapa 5a. Uso: PYTHONPATH=. bash experiments/servicio_recorrido/grabar_dias.sh "<dias>" "<lineas>"
SUF=${3:-}
DIAS=${1:-"2026-09-15 2026-09-16 2026-09-19 2026-10-04"}
L=${2:-39,168,132,106,42,33,110,181,9,20,85,180,98,188}
P=data/ml/export/path_v4_l1_s1_r20261126
for d in $DIAS; do
  for m in prior v0; do
    out=data/ml/replay/recorrido/${d}_${m}${SUF}.parquet
    [ -f $out ] && continue
    [ $m = prior ] && ident="experiments.servicio_recorrido.prior:PriorCabecera=$d|data/ml/replay/prior/etapa1|token" || ident=v0
    python -m red.grabacion --grabacion Z:/grabaciones/$d.ndjson.gz --paquete $P --label-map LABEL_LINE_MAP.json \
      --identificador "$ident" --salida $out.tmp --procesos 2 --cada 600 --lineas $L && mv $out.tmp $out
  done
done
