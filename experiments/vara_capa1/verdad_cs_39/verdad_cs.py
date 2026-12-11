"""Verdad de la capa 1 con el ramal de CuandoSubo (verdad_39) en lugar del recorrido ex post: funciones puras.

Misma definicion de ARQUITECTURA §5 «Verdad» (cruce firme, no verificable, horizonte 40 min) con un solo cambio: el
«recorrido real» de un cruce es el del viaje de verdad_39 del coche que cubre el tramo del cruce (los dos pings que lo
encierran), no el del viaje ex post. Regla de emparejamiento (la misma de `core.Veh.trip_shape_between`): entre los viajes
de verdad_39 del coche, el de mayor solapamiento con [t0, t1] (solapamiento >= 0; empates: el primero). Ese viaje:
- usable y su recorrido (ramal_cs + sentido_cs) tiene la parada en su lista -> el cruce cuenta;
- usable y no la tiene -> el cruce se descarta (no para ahi);
- no usable, o ningun viaje cubre el tramo -> el cruce pasa a no verificable (como el cruce sin viaje ex post).
Los huecos (pares a 10-40 min sin pings entre medio) siguen la misma regla: se descartan si el viaje no sirve la parada.
"""
from __future__ import annotations

import numpy as np

H40 = 2400.0
NO_USABLE = "no_usable"

# (ramal_cs, sentido_cs) -> recorrido de la rama recorridos-39DEF. a_chacarita = ida (Barracas o Constitucion -> Chacarita).
RECORRIDO = {("39A", "a_chacarita"): "382202", ("39A", "desde_chacarita"): "382203",
             ("39B", "a_chacarita"): "382208", ("39B", "desde_chacarita"): "382209",
             ("39C", "a_chacarita"): "382210", ("39C", "desde_chacarita"): "382211",
             ("39D", "a_chacarita"): "propio_39D_ida", ("39D", "desde_chacarita"): "propio_39D_vuelta",
             ("39E", "a_chacarita"): "propio_39E_ida", ("39E", "desde_chacarita"): "propio_39E_vuelta",
             ("39F", "a_chacarita"): "propio_39F_ida", ("39F", "desde_chacarita"): "propio_39F_vuelta"}
# Recorrido de A/B/C con la misma geometria (para «la tiene por delante» en el control D_cs)
BASE = {"propio_39D_ida": "382202", "propio_39D_vuelta": "382203", "propio_39E_ida": "382208",
        "propio_39E_vuelta": "382209", "propio_39F_ida": "382210", "propio_39F_vuelta": "382211"}


def viaje_de(viajes, t0: float, t1: float):
    """viajes: [(t_ini, t_fin, recorrido | NO_USABLE)] del coche, ascendente. Recorrido del viaje de mayor solapamiento con
    [t0, t1]; None si ningun viaje lo cubre."""
    best, best_ov = None, 0.0
    for a, b, r in viajes:
        ov = min(b, t1) - max(a, t0)
        if ov >= 0 and (best is None or ov > best_ov):
            best, best_ov = r, ov
    return best


def en_curso(viajes, ts: float, espera_max_s: float = 1200.0):
    """Recorrido del viaje en curso a la hora ts, o del proximo si arranca en <= espera_max_s (como `core.Veh.true_shape`)."""
    for a, b, r in viajes:
        if a <= ts <= b:
            return r
        if ts < a:
            return r if a - ts <= espera_max_s else None
    return None


def filtrar(firmes, huecos, viajes, paradas_de, stop_id, cont=None):
    """firmes / huecos: [(tc, t0, t1, firme)] (salida de `core.merge_crossings`). paradas_de: {recorrido: set de paradas}.
    Devuelve (firmes que cuentan, huecos no verificables). cont: contadores opcionales."""
    c = cont if cont is not None else {}
    for k in ("firmes", "cuentan", "no_para", "sin_viaje", "no_usable"):
        c.setdefault(k, 0)
    kept, gaps = [], []
    for x in firmes:
        c["firmes"] += 1
        r = viaje_de(viajes, x[1], x[2])
        if r is None or r == NO_USABLE:
            c["sin_viaje" if r is None else "no_usable"] += 1
            gaps.append((x[0], x[1], x[2], False))
        elif stop_id in paradas_de[r]:
            c["cuentan"] += 1
            kept.append(x)
        else:
            c["no_para"] += 1
    for x in huecos:
        r = viaje_de(viajes, x[1], x[2])
        if r is not None and r != NO_USABLE and stop_id not in paradas_de[r]:
            continue
        gaps.append(x)
    kept.sort(key=lambda x: x[0])
    return kept, gaps


def verdad_en(firmes, huecos, t: float, H: float = H40) -> float:
    """y en el instante t (como `core.truth_at` + `metricas.verdad`): 1 si el primer cruce que cuenta posterior a t esta en
    (t, t + H]; NaN si no y algun hueco [g0, g1] corta (t, t + H) empezando antes de t + H; 0 si no."""
    for x in firmes:
        if x[0] > t:
            if x[0] - t <= H:
                return 1.0
            break
    for x in huecos:
        if x[2] > t and x[1] < t + H:
            return np.nan
    return 0.0
