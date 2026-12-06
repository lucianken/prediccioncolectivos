# Ramal por evidencia blanda ping a ping (2026-12-06)

## Pregunta
La regla dura de v0 revela el ramal de un coche recién salido de la cabecera en el primer ping cuyos shapes compatibles (`red.geo_assign.compatible_shapes`: perp ≤ 45 m y ≤ mínimo + 20 m) son de un solo ramal: 12 % de las salidas a 5 min (etapa 1). ¿Cuánto antes se sabe el ramal acumulando evidencia blanda ping a ping?

## Método
- **Salidas, etiqueta, días, líneas:** los de la etapa 1 del prior (`../prior_ramal_cabecera/INFORME.md`, «Prior causal» y «Etapa 1»): detector de salida de `causal/eventos.py`, etiqueta ex post (solo verdad), 162 cabeceras de 78 líneas, fit 2026-07-20 → 09-14, test 09-15 → 10-14 (576 778 salidas de test con etiqueta). Geometría G1 (export `path_v4_l1_s1`, la de esos días y de la etapa 1).
- **Evidencia** (`pings.py`, `bayes.py`): para cada salida, los pings del propio coche desde `det_ts` (ping de detección incluido) hasta det + D o la siguiente salida del coche. Por ping y ramal r de la cabecera: distancia al shape más cercano de r (shapes con origen en esa cabecera, densificados a 2 m) **respetando el sentido de marcha**: con rumbo conocido (desplazamiento ≥ 30 m desde el ping anterior, ≤ 180 s) se toma la pasada del shape en el mismo sentido; si la más cercana va a contramano, el ping cuenta como outlier. Sin velocidad, sin paradas, nada por línea.
- **Ruido GPS** (ajustado en fit sobre 37,8 M de pings, distancia al ramal de la etiqueta): mezcla 0,826 semi-normal σ = 4,3 m + 0,133 semi-normal σ = 12,1 m + 0,041 uniforme en [0, 500 m] (piso: un ping malo no mata un ramal; > 500 m y contramano = piso). 1,2 % de los pings está a contramano de su ramal verdadero.
- **Posterior:** softmax(log P(r) + τ · Σ_pings log L(ping | r)). τ (una sola, global) corrige la dependencia entre pings consecutivos: ajustada en fit por logloss con prior freq sobre las seis D: **τ = 0,2** (τ = 1 da peor logloss en todas las D y más error confiado; columna `post_freq_tau1` en `agregado.csv`).
- **Priors:** uniforme; freq de la cabecera (fit, igual que la etapa 1); el prior causal `token` de la etapa 1 tal cual (`P_token_D`; a D = 60 s se usa el de D = 0); y **prev coche** = P(ramal | ramal revelado por la salida anterior del mismo coche en la misma cabecera y día, si ya se reveló a det + D), suavizado hacia freq con α por leave-one-out en fit.
- **Métricas (test, micro por salida):** «revelado blando» = max P ≥ 0,9 y correcto; «error confiado» = max P ≥ 0,9 e incorrecto; «duro» = revelado por la regla dura a det + D (correcto / incorrecto contra la etiqueta). Acierto / logloss contra freq, causal y techo (prior con el ramal ex post de los despachos previos) de la etapa 1. «Ambiguas» = salidas que la regla dura no reveló a D.
- Código: `bayes.py` (funciones, tests en `test_bayes.py`), `pings.py` (distancias, `data/ml/ramal_bayes/pings/`, fuera de git), `analisis.py`, `lanzar.ps1`. Salidas: `resultados.txt`, `agregado.csv`, `por_linea.csv`, `calibracion.csv`, `ajuste.json`.

## Resultado agregado (78 líneas, test; % de salidas; acc / logloss)
| D (s) | n | duro ok / err | blando unif ok / err | blando freq ok / err | blando causal ok / err | freq | causal | techo | prev coche | post freq | post causal | post prev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 60 | 576778 | 6.6 / 0.1 | 2.6 / 0.0 | 12.8 / 0.3 | 18.7 / 0.3 | 0.596 / 0.794 | 0.635 / 0.723 | 0.717 / 0.630 | 0.626 / 0.747 | 0.632 / 0.734 | 0.661 / 0.673 | 0.655 / 0.696 |
| 120 | 576778 | 8.2 / 0.2 | 4.9 / 0.0 | 14.9 / 0.3 | 20.5 / 0.3 | 0.596 / 0.794 | 0.639 / 0.719 | 0.717 / 0.630 | 0.626 / 0.747 | 0.643 / 0.710 | 0.673 / 0.649 | 0.664 / 0.676 |
| 300 | 576778 | 12.2 / 0.3 | 9.0 / 0.1 | 19.1 / 0.3 | 24.9 / 0.4 | 0.596 / 0.794 | 0.645 / 0.713 | 0.717 / 0.630 | 0.626 / 0.747 | 0.669 / 0.655 | 0.698 / 0.597 | 0.688 / 0.625 |
| 600 | 576778 | 16.7 / 0.5 | 14.2 / 0.1 | 24.6 / 0.4 | 30.4 / 0.4 | 0.596 / 0.794 | 0.651 / 0.705 | 0.717 / 0.630 | 0.626 / 0.747 | 0.696 / 0.599 | 0.725 / 0.547 | 0.716 / 0.571 |
| 1200 | 576778 | 24.8 / 0.8 | 23.0 / 0.2 | 32.9 / 0.5 | 38.7 / 0.5 | 0.596 / 0.794 | 0.659 / 0.695 | 0.717 / 0.630 | 0.626 / 0.747 | 0.740 / 0.523 | 0.759 / 0.480 | 0.755 / 0.501 |
| 2400 | 576778 | 39.4 / 1.4 | 41.1 / 0.5 | 47.8 / 0.7 | 52.9 / 0.8 | 0.596 / 0.794 | 0.676 / 0.678 | 0.717 / 0.630 | 0.626 / 0.747 | 0.801 / 0.419 | 0.820 / 0.385 | 0.808 / 0.405 |

Los priors solos ya dan max P ≥ 0,9 en una parte de las salidas (cabeceras con un ramal dominante): freq 9,4 % (correcto), causal 15,7–19,6 % según D. «blando unif» es la evidencia sola.

Salidas ambiguas (la regla dura no las reveló a D):

| D (s) | n | duro ok / err | blando unif ok / err | blando freq ok / err | blando causal ok / err | freq | causal | techo | prev coche | post freq | post causal | post prev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 60 | 537776 | 0.0 / 0.0 | 0.0 / 0.0 | 10.0 / 0.2 | 15.2 / 0.3 | 0.591 / 0.805 | 0.626 / 0.739 | 0.713 / 0.640 | 0.617 / 0.762 | 0.608 / 0.773 | 0.640 / 0.710 | 0.632 / 0.735 |
| 120 | 528552 | 0.0 / 0.0 | 0.0 / 0.0 | 10.1 / 0.2 | 15.6 / 0.3 | 0.590 / 0.807 | 0.628 / 0.738 | 0.713 / 0.641 | 0.614 / 0.766 | 0.613 / 0.760 | 0.647 / 0.696 | 0.636 / 0.724 |
| 300 | 504640 | 0.0 / 0.0 | 0.0 / 0.0 | 10.4 / 0.3 | 16.6 / 0.3 | 0.589 / 0.808 | 0.632 / 0.734 | 0.714 / 0.641 | 0.613 / 0.767 | 0.626 / 0.730 | 0.660 / 0.665 | 0.648 / 0.696 |
| 600 | 477846 | 0.0 / 0.0 | 0.2 / 0.0 | 11.8 / 0.3 | 18.1 / 0.4 | 0.587 / 0.809 | 0.633 / 0.734 | 0.712 / 0.646 | 0.610 / 0.769 | 0.638 / 0.702 | 0.673 / 0.641 | 0.662 / 0.669 |
| 1200 | 429370 | 0.0 / 0.0 | 1.1 / 0.1 | 13.1 / 0.4 | 20.3 / 0.4 | 0.586 / 0.813 | 0.630 / 0.739 | 0.709 / 0.654 | 0.609 / 0.773 | 0.659 / 0.669 | 0.685 / 0.614 | 0.679 / 0.639 |
| 2400 | 341378 | 0.0 / 0.0 | 6.7 / 0.1 | 16.4 / 0.4 | 24.4 / 0.7 | 0.567 / 0.845 | 0.627 / 0.761 | 0.698 / 0.682 | 0.585 / 0.810 | 0.679 / 0.627 | 0.712 / 0.576 | 0.692 / 0.604 |

Calibración a D = 300 s (deciles de P por par salida-ramal; `calibracion.csv`, también por max P): ECE post freq 0,006, post causal 0,003, post unif 0,007 (causal solo 0,003). Por max P (post causal): [0,9, 0,95) predice 0,928 y acierta 0,943; [0,95, 0,99) 0,974 / 0,977; ≥ 0,99 (17 % de las salidas) 0,998 / 0,997. Bien calibrado.

## Por línea (D = 300 s salvo donde dice 20 min; logloss; duro y blando en % de salidas)
| Línea | n | duro 5 / 20 min | blando causal 5 / 20 min | err conf causal 5 min | freq | causal | techo | post freq | post causal | post causal 20 min | prev coche |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 3152 | 0.0 / 0.0 | 2.7 / 2.7 | 0.1 | 0.683 | 0.666 | 0.452 | 0.683 | 0.666 | 0.666 | 0.683 |
| 7 | 2276 | 0.0 / 0.0 | 3.3 / 3.3 | 0.0 | 0.645 | 0.612 | 0.591 | 0.645 | 0.612 | 0.613 | 0.640 |
| 8 | 4150 | 0.2 / 36.3 | 6.3 / 34.6 | 0.2 | 0.635 | 0.582 | 0.552 | 0.634 | 0.582 | 0.776 | 0.580 |
| 9 | 8550 | 9.7 / 28.3 | 14.0 / 47.5 | 0.1 | 0.813 | 0.673 | 0.540 | 0.722 | 0.613 | 0.405 | 0.791 |
| 12 | 16193 | 36.9 / 36.9 | 63.3 / 64.1 | 0.4 | 0.338 | 0.278 | 0.270 | 0.206 | 0.181 | 0.178 | 0.334 |
| 15 | 4834 | 0.0 / 7.6 | 22.0 / 23.5 | 0.9 | 0.570 | 0.509 | 0.488 | 0.570 | 0.509 | 0.506 | 0.568 |
| 20 | 4751 | 46.2 / 56.2 | 39.7 / 58.8 | 0.5 | 0.673 | 0.542 | 0.488 | 0.430 | 0.391 | 0.269 | 0.664 |
| 21 | 18434 | 4.1 / 7.1 | 6.4 / 10.5 | 0.1 | 1.199 | 1.113 | 1.059 | 0.924 | 0.880 | 0.905 | 1.152 |
| 24 | 9541 | 50.2 / 50.2 | 51.5 / 52.2 | 0.0 | 0.692 | 0.537 | 0.444 | 0.348 | 0.334 | 0.329 | 0.689 |
| 28 | 15710 | 20.2 / 36.8 | 14.3 / 42.7 | 0.6 | 1.203 | 1.063 | 1.037 | 0.877 | 0.779 | 0.523 | 1.056 |
| 29 | 9135 | 0.0 / 0.0 | 31.1 / 31.2 | 1.2 | 0.486 | 0.448 | 0.385 | 0.486 | 0.448 | 0.448 | 0.482 |
| 31 | 12895 | 0.0 / 0.0 | 5.1 / 14.4 | 0.2 | 1.286 | 1.135 | 1.077 | 1.225 | 1.087 | 0.678 | 1.282 |
| 33 | 6828 | 0.0 / 0.0 | 0.2 / 0.2 | 0.0 | 1.301 | 1.249 | 0.887 | 1.301 | 1.249 | 1.218 | 1.300 |
| 34 | 9113 | 0.0 / 0.0 | 0.2 / 0.4 | 0.0 | 0.490 | 0.475 | 0.460 | 0.490 | 0.475 | 0.472 | 0.485 |
| 37 | 9077 | 19.9 / 20.8 | 27.6 / 27.8 | 0.2 | 0.640 | 0.606 | 0.485 | 0.639 | 0.605 | 0.602 | 0.589 |
| 39 | 14425 | 10.9 / 49.7 | 12.1 / 55.0 | 0.2 | 1.093 | 0.905 | 0.716 | 0.941 | 0.807 | 0.466 | 1.092 |
| 42 | 5337 | 18.2 / 18.2 | 14.4 / 14.0 | 0.5 | 0.940 | 0.837 | 0.831 | 0.626 | 0.596 | 0.596 | 0.935 |
| 45 | 5113 | 0.0 / 19.9 | 23.8 / 27.4 | 0.1 | 0.663 | 0.531 | 0.492 | 0.663 | 0.531 | 0.489 | 0.412 |
| 46 | 4132 | 0.0 / 6.1 | 0.3 / 3.8 | 0.0 | 0.691 | 0.665 | 0.562 | 0.691 | 0.665 | 0.638 | 0.686 |
| 47 | 5503 | 0.0 / 0.0 | 14.4 / 14.9 | 0.4 | 1.073 | 1.013 | 0.771 | 0.560 | 0.530 | 0.501 | 1.068 |
| 50 | 8843 | 0.2 / 51.1 | 5.7 / 51.7 | 0.1 | 0.599 | 0.572 | 0.506 | 0.598 | 0.572 | 0.289 | 0.598 |
| 51 | 1059 | 0.0 / 0.0 | 5.1 / 5.5 | 0.1 | 0.693 | 0.657 | 0.417 | 0.693 | 0.657 | 0.647 | 0.354 |
| 55 | 5375 | 2.1 / 40.6 | 8.1 / 45.8 | 0.2 | 0.676 | 0.603 | 0.601 | 0.665 | 0.594 | 0.365 | 0.674 |
| 57 | 2833 | 0.0 / 11.2 | 9.1 / 12.5 | 0.0 | 1.075 | 0.974 | 0.960 | 1.075 | 0.974 | 0.948 | 0.958 |
| 59 | 13420 | 0.0 / 0.0 | 1.7 / 37.5 | 0.0 | 1.003 | 0.903 | 0.672 | 0.980 | 0.881 | 0.590 | 0.984 |
| 60 | 28151 | 3.7 / 8.4 | 7.2 / 13.9 | 0.2 | 1.217 | 1.160 | 1.101 | 0.944 | 0.894 | 0.787 | 1.194 |
| 62 | 2703 | 88.4 / 96.4 | 79.5 / 94.7 | 1.3 | 0.505 | 0.435 | 0.452 | 0.168 | 0.160 | 0.134 | 0.328 |
| 63 | 7541 | 0.7 / 43.7 | 39.6 / 48.2 | 2.9 | 0.692 | 0.502 | 0.458 | 0.688 | 0.500 | 0.370 | 0.690 |
| 64 | 5180 | 54.2 / 97.6 | 65.2 / 89.4 | 1.5 | 0.414 | 0.378 | 0.387 | 0.256 | 0.239 | 0.092 | 0.414 |
| 68 | 20019 | 0.0 / 0.0 | 100.0 / 100.0 | 0.0 | 0.000 | -0.000 | -0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| 71 | 10590 | 0.8 / 26.7 | 1.2 / 29.3 | 0.0 | 1.031 | 0.972 | 0.730 | 1.024 | 0.965 | 0.634 | 0.993 |
| 78 | 4618 | 0.0 / 0.0 | 0.8 / 2.1 | 0.1 | 0.692 | 0.681 | 0.514 | 0.692 | 0.681 | 0.676 | 0.673 |
| 80 | 8783 | 0.0 / 26.7 | 2.9 / 29.5 | 0.3 | 0.693 | 0.619 | 0.531 | 0.693 | 0.619 | 0.481 | 0.692 |
| 85 | 5031 | 0.0 / 1.3 | 0.8 / 2.1 | 0.0 | 0.998 | 0.959 | 0.725 | 0.998 | 0.959 | 0.946 | 0.993 |
| 86 | 3944 | 0.0 / 0.1 | 4.4 / 25.6 | 0.2 | 1.295 | 1.077 | 1.037 | 1.268 | 1.060 | 1.199 | 1.246 |
| 88 | 1585 | 99.8 / 99.8 | 97.9 / 99.9 | 0.1 | 0.641 | 0.702 | 0.707 | 0.009 | 0.015 | 0.000 | 0.641 |
| 91 | 3771 | 0.1 / 10.6 | 75.4 / 76.3 | 0.1 | 0.332 | 0.154 | 0.144 | 0.332 | 0.154 | 0.151 | 0.265 |
| 93 | 2801 | 43.8 / 43.9 | 45.1 / 45.1 | 0.3 | 0.638 | 0.515 | 0.513 | 0.393 | 0.361 | 0.359 | 0.637 |
| 95 | 8411 | 55.2 / 57.7 | 50.8 / 58.1 | 0.8 | 0.680 | 0.571 | 0.450 | 0.365 | 0.355 | 0.326 | 0.667 |
| 96 | 7569 | 6.5 / 27.2 | 26.6 / 39.5 | 0.8 | 0.933 | 0.809 | 0.733 | 0.789 | 0.696 | 0.473 | 0.783 |
| 98 | 18144 | 0.0 / 41.0 | 5.1 / 43.4 | 0.3 | 1.263 | 1.183 | 1.042 | 0.940 | 0.869 | 0.619 | 1.067 |
| 100 | 7260 | 0.0 / 23.6 | 4.7 / 27.5 | 0.3 | 0.633 | 0.597 | 0.509 | 0.633 | 0.597 | 0.440 | 0.620 |
| 101 | 5021 | 0.0 / 0.0 | 2.2 / 1.7 | 0.2 | 0.652 | 0.629 | 0.522 | 0.652 | 0.629 | 0.623 | 0.578 |
| 105 | 8870 | 50.9 / 50.9 | 52.7 / 53.1 | 0.2 | 0.693 | 0.552 | 0.448 | 0.346 | 0.330 | 0.322 | 0.640 |
| 106 | 10040 | 98.0 / 98.5 | 93.7 / 98.6 | 1.0 | 0.669 | 0.573 | 0.578 | 0.075 | 0.073 | 0.015 | 0.271 |
| 107 | 3168 | 48.4 / 84.8 | 32.6 / 82.1 | 0.0 | 0.618 | 0.577 | 0.595 | 0.395 | 0.379 | 0.098 | 0.618 |
| 110 | 8576 | 45.6 / 45.7 | 46.2 / 48.5 | 0.1 | 0.693 | 0.602 | 0.404 | 0.385 | 0.372 | 0.356 | 0.691 |
| 113 | 7050 | 0.0 / 0.4 | 3.0 / 5.2 | 0.1 | 0.659 | 0.621 | 0.466 | 0.659 | 0.621 | 0.594 | 0.659 |
| 114 | 4296 | 0.0 / 4.2 | 78.1 / 78.9 | 2.5 | 0.226 | 0.198 | 0.197 | 0.226 | 0.198 | 0.147 | 0.220 |
| 117 | 5759 | 0.0 / 29.4 | 7.6 / 32.2 | 0.1 | 0.563 | 0.525 | 0.520 | 0.563 | 0.525 | 0.362 | 0.560 |
| 126 | 9620 | 0.0 / 0.0 | 43.4 / 43.4 | 1.1 | 0.539 | 0.465 | 0.438 | 0.539 | 0.465 | 0.460 | 0.535 |
| 127 | 5070 | 0.0 / 0.0 | 5.8 / 6.1 | 0.2 | 0.652 | 0.600 | 0.529 | 0.652 | 0.600 | 0.599 | 0.649 |
| 129 | 5742 | 0.0 / 0.0 | 14.7 / 15.8 | 0.4 | 0.865 | 0.735 | 0.665 | 0.640 | 0.549 | 0.543 | 0.847 |
| 130 | 7702 | 9.4 / 10.5 | 13.4 / 24.3 | 0.3 | 0.804 | 0.696 | 0.635 | 0.734 | 0.638 | 0.464 | 0.800 |
| 132 | 16789 | 26.9 / 27.8 | 37.3 / 44.2 | 0.1 | 0.775 | 0.680 | 0.629 | 0.448 | 0.412 | 0.370 | 0.773 |
| 145 | 3242 | 0.0 / 29.3 | 6.2 / 42.1 | 0.1 | 0.930 | 0.817 | 0.786 | 0.930 | 0.817 | 0.364 | 0.922 |
| 150 | 5844 | 0.0 / 1.9 | 1.2 / 4.4 | 0.1 | 0.631 | 0.617 | 0.586 | 0.631 | 0.617 | 0.597 | 0.625 |
| 151 | 5313 | 0.0 / 0.0 | 5.6 / 5.6 | 0.4 | 0.398 | 0.400 | 0.395 | 0.398 | 0.400 | 0.400 | 0.396 |
| 152 | 17856 | 0.0 / 23.0 | 86.7 / 91.1 | 0.2 | 0.109 | 0.068 | 0.066 | 0.109 | 0.068 | 0.055 | 0.102 |
| 160 | 4025 | 0.0 / 1.5 | 10.8 / 13.2 | 0.6 | 0.818 | 0.765 | 0.748 | 0.677 | 0.631 | 0.613 | 0.814 |
| 161 | 3713 | 41.5 / 42.4 | 42.7 / 49.4 | 2.8 | 0.573 | 0.507 | 0.467 | 0.532 | 0.470 | 0.341 | 0.554 |
| 163 | 701 | 0.0 / 6.0 | 98.9 / 98.9 | 1.1 | 0.068 | 0.236 | 0.236 | 0.068 | 0.236 | 0.236 | 0.115 |
| 164 | 1122 | 0.0 / 0.0 | 0.0 / 1.4 | 0.0 | 0.693 | 0.696 | 0.590 | 0.693 | 0.696 | 0.672 | 0.518 |
| 168 | 3760 | 0.0 / 0.0 | 3.5 / 3.8 | 0.0 | 0.689 | 0.639 | 0.608 | 0.689 | 0.639 | 0.641 | 0.667 |
| 169 | 6973 | 0.0 / 66.7 | 2.2 / 60.1 | 0.1 | 0.694 | 0.637 | 0.568 | 0.694 | 0.637 | 0.245 | 0.699 |
| 172 | 7218 | 0.0 / 45.1 | 3.5 / 45.8 | 0.4 | 0.693 | 0.600 | 0.513 | 0.693 | 0.600 | 0.381 | 0.693 |
| 174 | 7357 | 8.1 / 59.2 | 12.1 / 61.2 | 0.4 | 0.869 | 0.785 | 0.695 | 0.772 | 0.706 | 0.261 | 0.601 |
| 176 | 6051 | 0.0 / 0.0 | 1.2 / 2.9 | 0.1 | 0.960 | 0.906 | 0.877 | 0.960 | 0.906 | 0.741 | 0.930 |
| 178 | 8438 | 1.1 / 33.9 | 1.4 / 40.8 | 0.1 | 1.320 | 1.140 | 0.768 | 1.299 | 1.127 | 0.559 | 1.315 |
| 179 | 3681 | 0.0 / 55.7 | 0.0 / 56.4 | 0.0 | 1.040 | 1.013 | 0.806 | 1.040 | 1.013 | 0.324 | 0.520 |
| 180 | 11482 | 0.0 / 0.5 | 10.4 / 11.1 | 0.0 | 1.447 | 1.285 | 1.171 | 0.947 | 0.821 | 0.822 | 1.427 |
| 181 | 6299 | 0.0 / 4.9 | 7.5 / 27.3 | 1.2 | 0.693 | 0.635 | 0.402 | 0.693 | 0.635 | 0.545 | 0.693 |
| 182 | 2977 | 16.5 / 37.4 | 29.7 / 47.9 | 0.5 | 0.364 | 0.328 | 0.329 | 0.364 | 0.328 | 0.256 | 0.296 |
| 185 | 1723 | 0.0 / 1.2 | 0.0 / 1.8 | 0.0 | 0.656 | 0.626 | 0.477 | 0.656 | 0.626 | 0.613 | 0.415 |
| 188 | 8421 | 27.2 / 47.9 | 13.1 / 43.6 | 0.6 | 1.226 | 1.068 | 0.992 | 0.798 | 0.717 | 0.469 | 1.213 |
| 194 | 3552 | 0.0 / 0.0 | 2.4 / 3.0 | 0.0 | 0.811 | 0.781 | 0.726 | 0.811 | 0.781 | 0.780 | 0.664 |
| 195 | 7364 | 44.8 / 44.9 | 45.3 / 44.2 | 0.3 | 0.672 | 0.636 | 0.640 | 0.394 | 0.385 | 0.407 | 0.575 |
| 197 | 5183 | 5.9 / 16.3 | 14.9 / 23.5 | 0.7 | 1.008 | 0.893 | 0.848 | 0.818 | 0.734 | 0.558 | 0.734 |

- Logloss: post causal mejora al causal por ≥ 0,05 en 30 de 78 líneas a 5 min (25 por ≥ 0,10) y en 47 a 20 min; queda por debajo del techo de la etapa 1 en 28 líneas a 5 min y 51 a 20 min. Las mayores ganancias a 5 min: 88, 106, 47, 180, 188, 98, 28, 62, 132, 60, 195, 42.
- Donde la regla dura ya funciona (106, 20, 188, 28, 42), el revelado blando a 0,9 queda **por debajo** del duro: con τ = 0,2 un solo ping exclusivo no alcanza 0,9.
- Empeora al prior a 20–40 min en 8, 86 y 57: líneas donde la regla dura también contradice la etiqueta (8: 16 % de error duro a 20 min; 57: 48 % a 40 min).
- Prev coche (columna extra): mejora a freq por ≥ 0,02 de logloss en 29 líneas (≥ 0,05 en 21); en el agregado 0,747 contra 0,794 de freq y 0,713 del causal. Aporta, pero menos que el prior causal.

## Salvedades
- La etiqueta ex post (`best_shape_for_trip`) elige el shape de menor error perpendicular mediano del viaje: la evidencia blanda mide casi lo mismo que define la etiqueta. En ramales casi iguales (47, 180, 98, 33) la ganancia de logloss puede ser acertar el desempate geométrico de la etiqueta, no el ramal real. Sin verdad independiente (CuandoSubo) para estas líneas.
- τ única para todas las D: corrige la correlación entre pings en promedio; con pings correlacionados (coche detenido, tramo paralelo a ~10 m) el posterior todavía puede quedar confiado y equivocado (error confiado 0,4 % a 5 min, 0,8 % a 40 min, del orden del error de la regla dura).
- P_token a D = 60 s es la de D = 0 (no hay tabla a 60 s); conservador.

## Veredicto
**La evidencia blanda no acorta la revelación.** A 5 min, P ≥ 0,9 correcta pasa de 12,2 % (duro) a 19,1 % con prior freq y 24,9 % con el causal, pero casi todo es prior: la evidencia sola llega a 9,0 % (menos que la regla dura) y en las salidas ambiguas agrega 0,3 puntos sobre freq y 1,3 sobre el causal. Lo que sí da es **información blanda calibrada**: logloss a 5 min 0,713 → 0,597 (causal → post causal), por debajo del techo de la etapa 1 (0,630), con error confiado ≤ 0,4 %. Para la capa 1 eso vale como `p` de los candidatos (P calibrada en el tramo compartido), no como revelación: el filtro completo conviene medirlo con la vara de la capa 1 por su efecto en fantasma / no anunciado, no esperando adelantar el «ramal revelado».
