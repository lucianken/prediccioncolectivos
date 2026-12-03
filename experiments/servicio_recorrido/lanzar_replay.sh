#!/bin/bash
export PYTHONPATH=.
python -m experiments.servicio_recorrido.replay_recorrido --days 2026-09-15 --lines $(cat experiments/servicio_recorrido/lineas_78_por_ganancia.txt) --chunks 6 --workers 3
python -m experiments.servicio_recorrido.replay_recorrido --days 2026-09-16,2026-09-19,2026-10-04 --workers 3
