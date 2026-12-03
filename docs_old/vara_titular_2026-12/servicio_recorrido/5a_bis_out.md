dias ['2026-09-15', '2026-09-16', '2026-09-19', '2026-10-04']; lineas con todos los dias: 78

### 1. Mismo conjunto de (linea, dia, parada, instante)

#### todos los dias (78 lineas, 4 dias, 312 linea-dias)

| variante | n_band | n_S | n_con_anuncio_propio | MAE_S_s | MAE_propio_s | fantasma_% | n_listados_eval | no_anunciado_% | n_coches_10min |
|---|---|---|---|---|---|---|---|---|---|
| base | 291881 | 285005 | 285005 | 139.77 | 139.77 | 27.70 | 4180375 | 11.21 | 1417485 |
| v0_token_ii | 291881 | 285005 | 285005 | 137.06 | 137.06 | 27.44 | 4166136 | 11.17 | 1417485 |
| prior_token_ii | 291881 | 285005 | 285005 | 122.88 | 122.88 | 26.44 | 4137021 | 10.63 | 1417485 |
| ctrl_min | 291881 | 285005 | 285005 | 82.47 | 82.47 | 27.70 | 4180375 | 11.21 | 1417485 |
| prior_token_iii | 291881 | 285005 | 285005 | 104.47 | 104.47 | 27.70 | 4180375 | 11.21 | 1417485 |

#### 2026-09-15 (78 lineas, 1 dias, 78 linea-dias)

| variante | n_band | n_S | n_con_anuncio_propio | MAE_S_s | MAE_propio_s | fantasma_% | n_listados_eval | no_anunciado_% | n_coches_10min |
|---|---|---|---|---|---|---|---|---|---|
| base | 79962 | 78463 | 78463 | 145.70 | 145.70 | 26.41 | 1203383 | 12.16 | 465527 |
| v0_token_ii | 79962 | 78463 | 78463 | 143.28 | 143.28 | 26.15 | 1200104 | 12.12 | 465527 |
| prior_token_ii | 79962 | 78463 | 78463 | 133.19 | 133.19 | 25.00 | 1189561 | 11.48 | 465527 |
| ctrl_min | 79962 | 78463 | 78463 | 83.73 | 83.73 | 26.41 | 1203383 | 12.16 | 465527 |
| prior_token_iii | 79962 | 78463 | 78463 | 109.67 | 109.67 | 26.41 | 1203383 | 12.16 | 465527 |

#### 2026-09-16 (78 lineas, 1 dias, 78 linea-dias)

| variante | n_band | n_S | n_con_anuncio_propio | MAE_S_s | MAE_propio_s | fantasma_% | n_listados_eval | no_anunciado_% | n_coches_10min |
|---|---|---|---|---|---|---|---|---|---|
| base | 79051 | 77645 | 77645 | 148.01 | 148.01 | 26.98 | 1204072 | 13.08 | 460687 |
| v0_token_ii | 79051 | 77645 | 77645 | 145.86 | 145.86 | 26.72 | 1200587 | 13.02 | 460687 |
| prior_token_ii | 79051 | 77645 | 77645 | 135.32 | 135.32 | 25.63 | 1190818 | 12.50 | 460687 |
| ctrl_min | 79051 | 77645 | 77645 | 89.97 | 89.97 | 26.98 | 1204072 | 13.08 | 460687 |
| prior_token_iii | 79051 | 77645 | 77645 | 116.51 | 116.51 | 26.98 | 1204072 | 13.08 | 460687 |

#### 2026-09-19 (78 lineas, 1 dias, 78 linea-dias)

| variante | n_band | n_S | n_con_anuncio_propio | MAE_S_s | MAE_propio_s | fantasma_% | n_listados_eval | no_anunciado_% | n_coches_10min |
|---|---|---|---|---|---|---|---|---|---|
| base | 71882 | 69964 | 69964 | 133.49 | 133.49 | 28.47 | 997853 | 9.21 | 291727 |
| v0_token_ii | 71882 | 69964 | 69964 | 129.87 | 129.87 | 28.17 | 993601 | 9.16 | 291727 |
| prior_token_ii | 71882 | 69964 | 69964 | 112.73 | 112.73 | 27.24 | 987010 | 8.66 | 291727 |
| ctrl_min | 71882 | 69964 | 69964 | 77.96 | 77.96 | 28.47 | 997853 | 9.21 | 291727 |
| prior_token_iii | 71882 | 69964 | 69964 | 95.37 | 95.37 | 28.47 | 997853 | 9.21 | 291727 |

#### 2026-10-04 (78 lineas, 1 dias, 78 linea-dias)

| variante | n_band | n_S | n_con_anuncio_propio | MAE_S_s | MAE_propio_s | fantasma_% | n_listados_eval | no_anunciado_% | n_coches_10min |
|---|---|---|---|---|---|---|---|---|---|
| base | 60986 | 58933 | 58933 | 128.49 | 128.49 | 29.85 | 775067 | 7.61 | 199544 |
| v0_token_ii | 60986 | 58933 | 58933 | 125.75 | 125.75 | 29.60 | 771844 | 7.59 | 199544 |
| prior_token_ii | 60986 | 58933 | 58933 | 104.81 | 104.81 | 28.88 | 769632 | 7.20 | 199544 |
| ctrl_min | 60986 | 58933 | 58933 | 76.28 | 76.28 | 29.85 | 775067 | 7.61 | 199544 |
| prior_token_iii | 60986 | 58933 | 58933 | 92.51 | 92.51 | 29.85 | 775067 | 7.61 | 199544 |

Diferencias (variante - referencia), todos los dias:

| comparacion | dMAE 3-7 (s) | d fantasma (pp) | d no anunciado (pp) |
|---|---|---|---|
| prior_token_ii - v0_token_ii | -14.2 [-18.0, -10.4] | -1.00 [-1.08, -0.92] | -0.54 [-0.70, -0.38] |
| prior_token_ii - base | -16.9 [-21.0, -12.5] | -1.26 [-1.35, -1.18] | -0.58 [-0.76, -0.42] |
| ctrl_min - base | -57.3 [-62.7, -52.1] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| prior_token_iii - ctrl_min | +22.0 [+20.2, +23.8] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| v0_token_ii - base | -2.7 [-4.6, -1.1] | -0.26 [-0.33, -0.20] | -0.05 [-0.10, +0.00] |

### Controles y variantes de la regla iii (todos los dias, MAE 3-7 s)

| variante | MAE_s | d_vs_ctrl_min |
|---|---|---|
| base | 139.77 | +57.3 [+52.1, +62.7] |
| ctrl_min | 82.47 | +0.0 [+0.0, +0.0] |
| ctrl_min_tok01 | 84.20 | +1.7 [+1.2, +2.2] |
| ctrl_min_tok02 | 86.73 | +4.3 [+3.5, +5.0] |
| ctrl_min_tok05 | 104.55 | +22.1 [+20.2, +23.8] |
| ctrl_min_v02 | 84.19 | +1.7 [+1.2, +2.2] |
| ctrl_min_v05 | 94.46 | +12.0 [+10.2, +14.0] |
| v0_token_iii | 94.36 | +11.9 [+10.1, +13.9] |
| prior_token_iii | 104.47 | +22.0 [+20.2, +23.8] |

### 2. Por dia: prior_ii - base y ctrl_min - base

- 2026-09-15: prior_ii-base: dMAE -12.5 [-20.3, -5.3]; dFA -1.40 [-1.58, -1.22]; dOM -0.68 [-1.05, -0.37] | ctrl_min-base dMAE -62.0 [-73.1, -51.3]
- 2026-09-16: prior_ii-base: dMAE -12.7 [-20.9, -5.5]; dFA -1.35 [-1.53, -1.16]; dOM -0.58 [-0.91, -0.29] | ctrl_min-base dMAE -58.0 [-68.6, -48.0]
- 2026-09-19: prior_ii-base: dMAE -20.8 [-29.7, -12.7]; dFA -1.23 [-1.39, -1.07]; dOM -0.55 [-0.88, -0.25] | ctrl_min-base dMAE -55.5 [-66.3, -45.7]
- 2026-10-04: prior_ii-base: dMAE -23.7 [-33.3, -14.8]; dFA -0.96 [-1.11, -0.82]; dOM -0.41 [-0.69, -0.19] | ctrl_min-base dMAE -52.2 [-63.0, -42.7]

### 3. Criterio de activacion por linea

#### Activacion: seleccion ['2026-09-15', '2026-09-16'] -> validacion ['2026-09-19', '2026-10-04'] (primeros dias -> ultimos)

Referencia en validacion (78 lineas): prior_ii en todas vs base

| comparacion | dMAE 3-7 (s) | d fantasma (pp) | d no anunciado (pp) |
|---|---|---|---|
| prior_token_ii - base | -22.1 [-28.8, -16.0] | -1.11 [-1.22, -1.00] | -0.49 [-0.72, -0.29] |
| v0_token_ii - base | -3.2 [-6.3, -0.9] | -0.27 [-0.37, -0.19] | -0.04 [-0.11, +0.03] |
| ctrl_min - base | -54.0 [-61.2, -47.3] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

Mix (activadas: prior_ii; resto: base) menos base, en validacion; IC95 bootstrap de clusters:

| criterio | lineas_activas | dmae | dfa | dom | activas_que_empeoran_sig | activas_que_empeoran_punto | activas_que_mejoran_sig |
|---|---|---|---|---|---|---|---|
| C1 dFA<0 y dNoAnun<=0 | 25/78 | -21.2 [-26.7, -16.1] | -0.47 [-0.54, -0.40] | -0.55 [-0.76, -0.36] | 5 | 5 | 18 |
| C2 dFA<0 y dNoAnun<=+0,3pp | 39/78 | -20.2 [-25.6, -14.9] | -0.59 [-0.68, -0.52] | -0.55 [-0.75, -0.36] | 14 | 12 | 30 |
| C3 dFA<0, dNoAnun<=0, dMAE<=0 | 19/78 | -21.7 [-27.0, -16.6] | -0.40 [-0.47, -0.33] | -0.55 [-0.77, -0.36] | 2 | 4 | 14 |
| C4 dFA IC95<0 y dNoAnun<=0 | 21/78 | -21.2 [-26.7, -16.2] | -0.46 [-0.54, -0.40] | -0.55 [-0.76, -0.35] | 5 | 4 | 16 |
| C5 dFA<0 y dNoAnun<=0,dMAE<=+10 | 24/78 | -21.4 [-26.8, -16.2] | -0.47 [-0.54, -0.40] | -0.55 [-0.76, -0.36] | 4 | 5 | 17 |

#### Activacion: seleccion ['2026-09-19', '2026-10-04'] -> validacion ['2026-09-15', '2026-09-16'] (al reves)

Referencia en validacion (78 lineas): prior_ii en todas vs base

| comparacion | dMAE 3-7 (s) | d fantasma (pp) | d no anunciado (pp) |
|---|---|---|---|
| prior_token_ii - base | -12.6 [-17.9, -7.2] | -1.38 [-1.50, -1.25] | -0.63 [-0.87, -0.41] |
| v0_token_ii - base | -2.3 [-4.7, -0.4] | -0.25 [-0.34, -0.18] | -0.05 [-0.12, +0.02] |
| ctrl_min - base | -60.0 [-67.3, -52.4] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

Mix (activadas: prior_ii; resto: base) menos base, en validacion; IC95 bootstrap de clusters:

| criterio | lineas_activas | dmae | dfa | dom | activas_que_empeoran_sig | activas_que_empeoran_punto | activas_que_mejoran_sig |
|---|---|---|---|---|---|---|---|
| C1 dFA<0 y dNoAnun<=0 | 29/78 | -10.6 [-15.2, -6.5] | -0.58 [-0.66, -0.50] | -0.81 [-1.03, -0.60] | 11 | 13 | 25 |
| C2 dFA<0 y dNoAnun<=+0,3pp | 49/78 | -12.7 [-17.6, -7.9] | -0.95 [-1.06, -0.85] | -0.76 [-0.99, -0.56] | 22 | 30 | 41 |
| C3 dFA<0, dNoAnun<=0, dMAE<=0 | 17/78 | -13.3 [-17.6, -9.5] | -0.45 [-0.53, -0.38] | -0.85 [-1.08, -0.66] | 2 | 5 | 15 |
| C4 dFA IC95<0 y dNoAnun<=0 | 26/78 | -10.6 [-15.2, -6.5] | -0.58 [-0.66, -0.50] | -0.80 [-1.02, -0.59] | 8 | 10 | 23 |
| C5 dFA<0 y dNoAnun<=0,dMAE<=+10 | 23/78 | -13.0 [-17.4, -9.1] | -0.48 [-0.55, -0.40] | -0.81 [-1.04, -0.61] | 5 | 8 | 20 |

#### Activacion: seleccion ['2026-09-15', '2026-09-19'] -> validacion ['2026-09-16', '2026-10-04'] (alternados)

Referencia en validacion (78 lineas): prior_ii en todas vs base

| comparacion | dMAE 3-7 (s) | d fantasma (pp) | d no anunciado (pp) |
|---|---|---|---|
| prior_token_ii - base | -17.4 [-23.4, -11.7] | -1.19 [-1.32, -1.07] | -0.53 [-0.77, -0.30] |
| v0_token_ii - base | -2.4 [-4.7, -0.5] | -0.25 [-0.34, -0.17] | -0.04 [-0.12, +0.03] |
| ctrl_min - base | -55.5 [-63.0, -48.4] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

Mix (activadas: prior_ii; resto: base) menos base, en validacion; IC95 bootstrap de clusters:

| criterio | lineas_activas | dmae | dfa | dom | activas_que_empeoran_sig | activas_que_empeoran_punto | activas_que_mejoran_sig |
|---|---|---|---|---|---|---|---|
| C1 dFA<0 y dNoAnun<=0 | 25/78 | -16.8 [-22.0, -12.2] | -0.49 [-0.57, -0.41] | -0.73 [-0.95, -0.52] | 6 | 6 | 23 |
| C2 dFA<0 y dNoAnun<=+0,3pp | 46/78 | -15.4 [-20.8, -10.5] | -0.78 [-0.88, -0.68] | -0.67 [-0.90, -0.47] | 21 | 24 | 39 |
| C3 dFA<0, dNoAnun<=0, dMAE<=0 | 19/78 | -18.2 [-23.5, -13.7] | -0.40 [-0.48, -0.33] | -0.73 [-0.94, -0.52] | 0 | 3 | 17 |
| C4 dFA IC95<0 y dNoAnun<=0 | 20/78 | -13.4 [-18.0, -9.4] | -0.49 [-0.57, -0.41] | -0.72 [-0.94, -0.51] | 6 | 4 | 20 |
| C5 dFA<0 y dNoAnun<=0,dMAE<=+10 | 23/78 | -17.9 [-23.2, -13.3] | -0.45 [-0.53, -0.37] | -0.73 [-0.95, -0.52] | 4 | 5 | 21 |

### 4. Umbrales de la regla ii (L = baja al final si P < L; H = sube a «viene» si P >= H)

#### seleccion ['2026-09-15', '2026-09-16'] -> validacion ['2026-09-19', '2026-10-04'] (primeros dias -> ultimos). obj = dFA + dNoAnun (pp, vs base; menor es mejor)

| variante | sel_dfa | hold_dfa | sel_dom | hold_dom | sel_dmae | hold_dmae | sel_obj | hold_obj |
|---|---|---|---|---|---|---|---|---|
| pthr_30_60 | -1.77 | -1.20 | -0.97 | -0.63 | -23.16 | -28.04 | -2.74 | -1.83 |
| pthr_20_60 | -1.42 | -1.17 | -1.08 | -0.67 | -27.71 | -30.77 | -2.50 | -1.84 |
| pthr_30_90 | -1.78 | -1.19 | -0.50 | -0.39 | -5.06 | -16.79 | -2.27 | -1.59 |
| pthr_30_80 | -1.77 | -1.16 | -0.50 | -0.45 | -7.71 | -19.10 | -2.27 | -1.61 |
| pthr_10_60 | -1.11 | -0.98 | -1.15 | -0.71 | -30.36 | -32.12 | -2.27 | -1.69 |
| pthr_20_80 | -1.38 | -1.11 | -0.63 | -0.49 | -12.60 | -22.09 | -2.00 | -1.60 |
| pthr_20_90 | -1.38 | -1.14 | -0.62 | -0.44 | -9.98 | -19.85 | -2.00 | -1.58 |
| pthr_10_80 | -1.05 | -0.90 | -0.70 | -0.53 | -15.26 | -23.61 | -1.75 | -1.44 |
| pthr_10_90 | -1.05 | -0.93 | -0.70 | -0.48 | -12.66 | -21.40 | -1.75 | -1.41 |

Elegida en seleccion: pthr_30_60. En validacion contra base: dMAE -28.0 [-35.4, -20.9]; dFA -1.20 [-1.30, -1.10]; dOM -0.63 [-0.89, -0.38]. Contra el umbral de hoy (pthr_20_80): dFA -0.09 [-0.16, -0.03]; dOM -0.14 [-0.25, -0.03]

#### seleccion ['2026-09-19', '2026-10-04'] -> validacion ['2026-09-15', '2026-09-16'] (al reves). obj = dFA + dNoAnun (pp, vs base; menor es mejor)

| variante | sel_dfa | hold_dfa | sel_dom | hold_dom | sel_dmae | hold_dmae | sel_obj | hold_obj |
|---|---|---|---|---|---|---|---|---|
| pthr_20_60 | -1.17 | -1.42 | -0.67 | -1.08 | -30.77 | -27.71 | -1.84 | -2.50 |
| pthr_30_60 | -1.20 | -1.77 | -0.63 | -0.97 | -28.04 | -23.16 | -1.83 | -2.74 |
| pthr_10_60 | -0.98 | -1.11 | -0.71 | -1.15 | -32.12 | -30.36 | -1.69 | -2.27 |
| pthr_30_80 | -1.16 | -1.77 | -0.45 | -0.50 | -19.10 | -7.71 | -1.61 | -2.27 |
| pthr_20_80 | -1.11 | -1.38 | -0.49 | -0.63 | -22.09 | -12.60 | -1.60 | -2.00 |
| pthr_30_90 | -1.19 | -1.78 | -0.39 | -0.50 | -16.79 | -5.06 | -1.59 | -2.27 |
| pthr_20_90 | -1.14 | -1.38 | -0.44 | -0.62 | -19.85 | -9.98 | -1.58 | -2.00 |
| pthr_10_80 | -0.90 | -1.05 | -0.53 | -0.70 | -23.61 | -15.26 | -1.44 | -1.75 |
| pthr_10_90 | -0.93 | -1.05 | -0.48 | -0.70 | -21.40 | -12.66 | -1.41 | -1.75 |

Elegida en seleccion: pthr_20_60. En validacion contra base: dMAE -27.7 [-34.8, -20.8]; dFA -1.42 [-1.56, -1.28]; dOM -1.08 [-1.38, -0.80]. Contra el umbral de hoy (pthr_20_80): dFA -0.04 [-0.10, +0.01]; dOM -0.45 [-0.60, -0.32]

#### seleccion ['2026-09-15', '2026-09-19'] -> validacion ['2026-09-16', '2026-10-04'] (alternados). obj = dFA + dNoAnun (pp, vs base; menor es mejor)

| variante | sel_dfa | hold_dfa | sel_dom | hold_dom | sel_dmae | hold_dmae | sel_obj | hold_obj |
|---|---|---|---|---|---|---|---|---|
| pthr_30_60 | -1.61 | -1.44 | -0.88 | -0.82 | -26.41 | -24.23 | -2.48 | -2.26 |
| pthr_20_60 | -1.38 | -1.24 | -0.96 | -0.91 | -30.00 | -28.11 | -2.34 | -2.15 |
| pthr_10_60 | -1.12 | -1.00 | -1.03 | -0.97 | -32.10 | -30.13 | -2.15 | -1.96 |
| pthr_30_80 | -1.58 | -1.42 | -0.53 | -0.43 | -12.50 | -13.25 | -2.11 | -1.85 |
| pthr_30_90 | -1.61 | -1.44 | -0.49 | -0.42 | -9.63 | -11.17 | -2.10 | -1.86 |
| pthr_20_80 | -1.32 | -1.19 | -0.63 | -0.53 | -16.40 | -17.43 | -1.95 | -1.72 |
| pthr_20_90 | -1.34 | -1.20 | -0.59 | -0.52 | -13.58 | -15.39 | -1.94 | -1.72 |
| pthr_10_80 | -1.04 | -0.93 | -0.70 | -0.59 | -18.57 | -19.54 | -1.73 | -1.52 |
| pthr_10_90 | -1.05 | -0.94 | -0.66 | -0.58 | -15.79 | -17.51 | -1.72 | -1.52 |

Elegida en seleccion: pthr_30_60. En validacion contra base: dMAE -24.2 [-31.5, -17.3]; dFA -1.44 [-1.58, -1.30]; dOM -0.82 [-1.10, -0.54]. Contra el umbral de hoy (pthr_20_80): dFA -0.25 [-0.35, -0.14]; dOM -0.30 [-0.44, -0.17]
