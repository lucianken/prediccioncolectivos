"""Por qué un coche con ping vigente que pasa por la parada no está en V (capa 1, ARQUITECTURA §5): funciones puras.

Un paso real (coche, parada, t) con cruce firme en (t, t + 15 min] queda fuera de V con ping vigente cuando ninguno de los
recorridos candidatos del servicio en t tiene la parada por delante. La causa se asigna en este orden (la primera que vale):

  cabecera   el cruce es de un viaje ex post que arranca DESPUES del ultimo ping (el coche esta al final del viaje anterior o
             entre viajes, p. ej. detenido en la terminal): ningun historial dice que recorrido va a empezar.
             sub: `fin_viaje_anterior` (el ultimo ping cae dentro del viaje anterior) | `entre_viajes` (fuera de todo viaje).
  sin_cand   el servicio no tiene candidatos. sub: el motivo (`coche_fuera_del_recorrido` | `sentido_incoherente`).
  sentido    sentido confirmado (`adelante`) y ningun candidato es del grupo de cabecera del recorrido del viaje del cruce.
             sub: fuente del sentido (`geometria` | `historial`).
  atras      algun candidato tiene la parada en su lista pero detras de la posicion proyectada.
             sub: `real_candidato` (el recorrido del cruce es candidato) | `real_no_candidato`.
  real_fuera el recorrido del cruce no esta entre los candidatos (y ningun candidato tiene la parada en la lista).
             sub: su motivo en el servicio (`coche_fuera_del_recorrido`, `sentido_incoherente`, `sin_sentido` = sin
             sentido por historial mientras otro recorrido si lo tiene, `fuera_del_modelo`).
  otro       nada de lo anterior (sub: `sin_viaje` si el cruce no cae en ningun viaje ex post).
"""
from __future__ import annotations

import numpy as np

CATEGORIAS = ("cabecera", "sin_cand", "sentido", "atras", "real_fuera", "otro")
ETIQUETA = {
    "cabecera": "b) cabecera / entre viajes (el paso es del viaje siguiente)",
    "sin_cand": "e) sin candidatos",
    "sentido": "a) sentido equivocado",
    "atras": "c) parada justo atras",
    "real_fuera": "d) recorrido real no esta entre los candidatos",
    "otro": "f) otro",
}


def viaje_de(trips, ts: float, cercano: bool = False):
    """Indice del viaje ex post [(a, b, sid)] que contiene `ts`; None si ninguno. cercano: si ninguno lo contiene, el de
    menor distancia en tiempo."""
    for k, (a, b, _) in enumerate(trips):
        if a <= ts <= b:
            return k
    if not cercano or not trips:
        return None
    dist = [max(a - ts, ts - b) for a, b, _ in trips]
    return int(np.argmin(dist))


def clasificar(*, k_ping, k_cruce, a_cruce, ts_ping, candidatos, sentido, fuente, dir_de, motivo_de, sid_cruce,
               rem_lista) -> tuple[str, str]:
    """(categoria, sub) de un paso fuera de V con ping vigente.

    k_ping, k_cruce: indice del viaje ex post del ultimo ping (None: entre viajes) y del cruce (None: sin viaje).
    a_cruce: hora de inicio del viaje del cruce. ts_ping: hora del ultimo ping.
    candidatos: shape_ids candidatos del servicio en t. sentido: `adelante` | `sin_confirmar` | None. fuente: `geometria`
    | `historial` | None. dir_de: {shape_id: grupo de cabecera}. motivo_de: {shape_id: motivo del servicio, None si
    sentido conocido}. sid_cruce: recorrido del viaje del cruce. rem_lista: {shape_id candidato con la parada en su lista:
    metros de la posicion proyectada a la parada (negativo = la parada quedo atras)}.
    """
    if k_cruce is not None and k_cruce != k_ping and a_cruce > ts_ping:
        return "cabecera", ("entre_viajes" if k_ping is None else "fin_viaje_anterior")
    if not candidatos:
        motivos = set(motivo_de.values())
        return "sin_cand", ("coche_fuera_del_recorrido" if motivos <= {"coche_fuera_del_recorrido"}
                            else "sentido_incoherente")
    if k_cruce is None or not sid_cruce:
        return "otro", "sin_viaje"
    d_real = dir_de.get(sid_cruce)
    if sentido == "adelante" and d_real is not None and d_real not in {dir_de.get(s) for s in candidatos}:
        return "sentido", fuente or "historial"
    if any(r < 0 for r in rem_lista.values()):
        return "atras", ("real_candidato" if sid_cruce in candidatos else "real_no_candidato")
    if sid_cruce not in candidatos:
        return "real_fuera", (motivo_de.get(sid_cruce) or "otro") if sid_cruce in motivo_de else "fuera_del_modelo"
    return "otro", "inconsistente"
