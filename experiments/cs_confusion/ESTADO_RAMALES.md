# Estado de ramales por línea (2026-12-15)

Cruce de ramales oficiales (`arreglar OSM/fuentes_oficiales/<línea>/ramales.json`), ramales oficiales sin relación OSM (`arreglar OSM/ramales_oficiales_sin_osm*.csv`), recorridos en producción (`proyectoconsola/data/line_shapes`, r20261211: base OSM + capa propia) y ramales que informa CuandoSubo (≥ 3 % de los viajes con terna, 7 días de octubre, `cs_confusion/salidas`).

Estados: **perfecta** = 1 ramal oficial y CuandoSubo no ve otro, o confirmada por el usuario; **en curso** = carga de capa propia en marcha; **completa según el cruce** = ningún oficial queda sin relación OSM según el cruce automático (falta revisar una por una: el cruce oficial↔OSM es por nombre y puede fallar); **faltan oficiales** = hay ramales oficiales sin recorrido (puede incluir oficiales que no circulan: punto 2 del árbol).

| Línea | Estado | Oficiales | Recorridos OSM + propios (refs) | Oficiales sin recorrido | CuandoSubo ve |
|---|---|---|---|---|---|
| 1 | perfecta | 1A | 2 (1) |  | 1 B 100% |
| 2 | faltan oficiales | 2A, 2B | 2 (2) | 2A | 2 Aduana 81% · 2 Cdad. deportiva 19% |
| 4 | completa según el cruce | 4A, 4B | 4 (4A, 4B) |  |  |
| 7 | completa según el cruce | 7A, 7B | 4 (7A, 7B) |  |  |
| 8 | faltan oficiales | 8A, 8B, 8C, 8D, 8E, 8F, 8G | 11 (8A, 8B, 8D, 8F, 8G, 8SLJ) | 8E | 8D 38% · 8A 22% · 8B 21% · 8G 12% · 8F 4% |
| 9 | completa según el cruce | 9A, 9B, 9C | 6 (9-1, 9-2, 9-E) |  | 9 2 55% · 9 1 43% |
| 10 | perfecta | 10A | 2 (10) |  | 10 100% |
| 12 | en curso — fraccionado 12 | 12A, 12B, 12C | 4 (12 C, 12A) | 12B | 12A 93% · 12B 7% |
| 15 | faltan oficiales | 15A, 15B, 15C, 15D, 15E, 15F, 15G, 15H, 15I, 15J | 8 (15B, 15P, 15SB, 15SP) | 15C, 15D, 15E, 15F, 15I, 15J | 15B 30% · 15A 23% · 15E 19% · 15C 15% · 15D 8% |
| 17 | perfecta | 17A | 2 (17) |  | 17 100% |
| 19 | perfecta | 19A | 2 (19) |  | 19 100% |
| 20 | completa según el cruce | 20A, 20B | 4 (20-1, 20-3) |  | 20 1 x Itatí 55% · 20 3 x Gral. Hornos 45% |
| 21 | faltan oficiales | 21A, 21B, 21C, 21D, 21E, 21F, 21G, 21H, 21I, 21J, 21K | 16 (21F, 21LF, 21LT, 21NF, 21NT, 21RF, 21RT, 21VL) | 21C, 21D, 21H, 21I, 21K | 21 Fca. Ford 27% · 21 x Dardo Rocha 24% · 21 Olivos 13% · 21 Est. Tigre 13% · 21 R Fca Ford 12% · 21 R Pte. La Noria 5% |
| 22 | faltan oficiales | 22A, 22B | 2 (22) | 22A | 22 A 100% |
| 24 | faltan oficiales | 24A, 24B, 24C | 4 (24-1, 24-2) | 24C | 24 2 Lynch 51% · 24 1 Cem. Avellaneda 46% · 24 3 Barracas 3% |
| 25 | perfecta | 25A | 2 (25A) |  |  |
| 26 | perfecta | 26A | 2 (26A) |  |  |
| 28 | faltan oficiales | 28A, 28B, 28C, 28D, 28E, 28F, 28G, 28H, 28I, 28J | 18 (28AR, 28CU, 28FH, 28R1, 28R2, 28RH, 28RN, 28S, 28xR) | 28F | 28J 22% · 28D 19% · 28C 18% · 28E 12% · 28L 9% · 28A 8% · 28B 6% · 28H 3% |
| 29 | completa según el cruce | 29A, 29B, 29C | 6 (29O, 29OPC, 29PPC, 29PS) |  | 29A 69% · 29B 29% |
| 31 | completa según el cruce | 31A, 31B, 31C | 8 (31E11, 31E21, 31x11, 31x21) |  | 31 Calle 21 43% · 31 Calle 11 39% · 31 Expreso 18% |
| 32 | faltan oficiales | 32A, 32B, 32C | 2 (32) | 32B, 32C | 32 100% |
| 33 | faltan oficiales | 33A, 33B, 33C, 33D, 33E, 33F, 33G, 33H, 33I | 10 (33CB, 33CD, 33MB, 33MD, 33R) | 33E, 33F, 33G, 33H | 33I 39% · 33B 17% · 33C 13% · 33A 11% · 33D 10% |
| 34 | perfecta (usuario) | 34A, 34B, 34C | 6 (34A, 34B, 34C) |  | 34B 41% · 34A 33% · 34C 27% |
| 37 | completa según el cruce | 37A, 37B, 37C | 5 (37-1, 37-3, 37-4) |  | 37 R1 58% · 37 R4 31% · 37 R3 11% |
| 39 | perfecta (usuario) | 39A, 39B, 39C, 39D, 39E, 39F | 12 (39A, 39B, 39C, 39D, 39E, 39F) |  | 39C 35% · 39B 32% · 39A 20% · 39D 8% |
| 41 | perfecta | 41A | 2 (41) |  | 41 100% |
| 42 | perfecta (usuario) | 42A, 42B, 42C | 6 (42 A, 42 B, 42 C) |  | 42A 91% · 42B 9% |
| 44 | perfecta | 44A | 2 (44A) |  | 44A 100% |
| 45 | faltan oficiales | 45A, 45B, 45C | 4 (45, 45S) | 45C | 45 65% · 45 Semirápido Escala 35% |
| 46 | faltan oficiales | 46A, 46B, 46C, 46D | 4 (46A, 46I) | 46C, 46D | 46B 53% · 46A 47% |
| 47 | faltan oficiales | 47A, 47B, 47C | 8 (47A, 47B, 47C, 47NO) | 47C | 47A 64% · 47B 36% |
| 49 | perfecta | 49A | 2 (49) |  | 49 100% |
| 50 | faltan oficiales | 50A, 50B, 50C | 4 (50A, 50C) | 50B | 50A 100% |
| 51 | faltan oficiales | 51A, 51B, 51C, 51D, 51E, 51F, 51G, 51H | 4 (51EC, 51ESV) | 51A, 51B, 51C, 51D, 51E, 51F | 51A 28% · 51G 26% · 51B 24% · 51H 11% · 51C 5% |
| 53 | completa según el cruce | 53A, 53B | 4 (53, 53T) |  | 53 77% · 53 Rápido 23% |
| 55 | faltan oficiales | 55A, 55B, 55C | 4 (55R, 55SJ) | 55C | 55 San Justo 61% · 55 Rotonda 38% |
| 56 | perfecta | 56A | 2 (56) |  | 56 100% |
| 57 | faltan oficiales | 57A, 57B, 57C, 57D, 57E, 57F, 57G, 57H, 57I, 57J, 57K, 57L, 57M, 57N, 57O, 57P, 57Q, 57R, 57Ñ | 25 (57DOL, 57EMo, 57EOM, 57EOMM, 57EPC, 57EPMe, 57GR, 57N, 57PS, 57PxA, 57xA, 57xBA, 57xR) | 57E, 57G, 57H, 57O | 57Q 22% · 57B 19% · 57M 14% · 57N 12% · 57F 6% · 57R 6% · 57K 5% · 57O 4% · 57J 3% |
| 59 | completa según el cruce | 59A, 59B, 59C, 59D | 10 (59-1, 59-1A, 59-2, 59-2A, 59PS) |  | 59 2 Barrio Golf 47% · 59 1 La Lucila 45% · 59 6% |
| 60 | completa según el cruce | 60A, 60B, 60C, 60D, 60E, 60F, 60G, 60H | 20 (60A, 60B, 60C, 60D, 60E, 60F, 60G, 60R) |  | 60H 37% · 60A 17% · 60F 14% · 60D 10% · 60C 8% · 60E 7% · 60B 4% |
| 61 | faltan oficiales | 61A, 61B, 61C, 61D | 2 (61 A, 61 B) | 61B, 61C | 61A 100% |
| 62 | faltan oficiales | 62A, 62B, 62C | 2 (62 A, 62 B) | 62A | 62A 100% |
| 63 | completa según el cruce | 63A, 63B | 4 (63P, 63R) |  | 63 x Riglos 55% · 63 x Pagola 45% |
| 64 | completa según el cruce | 64A, 64B | 3 (64A, 64B) |  | 64A 87% · 64B 13% |
| 65 | faltan oficiales | 65A, 65B | 2 (65A) | 65B | 65A 84% · 65B 16% |
| 67 | perfecta | 67A | 2 (67) |  | 67 100% |
| 68 | completa según el cruce | 68A, 68B | 4 (68A, 68B) |  | 68A 92% · 68B 8% |
| 70 | faltan oficiales | 70A, 70B | 2 (70) | 70A | 70 V. Alsina 89% · 70 Pompeya 11% |
| 71 | completa según el cruce | 71A, 71B, 71C | 6 (71C, 71M, 71P) |  | 71 Panamericana 49% · 71 Maipú 34% · 71 Congreso 17% |
| 74 | perfecta | 74A | 2 (74) |  | 74 100% |
| 76 | faltan oficiales | 76A, 76B | 2 (76A) | 76B | 76A 94% · 76B 6% |
| 78 | completa según el cruce | 78A, 78B | 4 (78LH, 78PM) |  | 78C 49% · 78A 32% · 78B 20% |
| 79 | faltan oficiales | 79A, 79B | 2 (79) | 79B | 79A 72% · 79B 28% |
| 80 | faltan oficiales | 80A, 80B, 80C, 80D, 80E | 5 (80M, 80P, 80S) | 80C, 80D | 80 x Murguiondo 50% · 80 x Av. Piedrabuena 49% |
| 84 | perfecta | 84A | 2 (84A) |  |  |
| 85 | faltan oficiales | 85A, 85B, 85C, 85D | 6 (85A, 85G, 85I) | 85D | 85 A 31% · 85 I 29% · 85 G 27% · 85 A - P. Alsina 12% |
| 86 | faltan oficiales | 86A, 86B, 86C, 86D, 86E, 86F, 86G, 86H | 12 (86R21, 86R3, 86S9J, 86SLB, 86SPJx21, 86SPJx3) | 86B, 86D | 86C 27% · 86A 19% · 86H 17% · 86B 14% · 86D 9% · 86G 8% · 86E 3% |
| 87 | completa según el cruce | 87A, 87B | 4 (87, 87F) |  | 87A 73% · 87C 23% · 87B 4% |
| 88 | faltan oficiales | 88A, 88B, 88C, 88D, 88E, 88F, 88G, 88H, 88I, 88J, 88K, 88L, 88M, 88N | 6 (88LxA, 88LxR, 88M) | 88D, 88E, 88F, 88G, 88H, 88I, 88J, 88K, 88L, 88M, 88N | 88B 20% · 88H 19% · 88A 19% · 88D 16% · 88C 14% · 88G 10% |
| 91 | faltan oficiales | 91A, 91B, 91C | 4 (91, 91S) | 91A, 91B | 91 Barrio Sarmiento 87% · 91 Expreso 7% · 91 Villegas 6% |
| 92 | faltan oficiales | 92A, 92B, 92C, 92D | 4 (92, 92B) | 92C, 92D | 92A 57% · 92B 36% · 92C 6% |
| 93 | faltan oficiales | 93A, 93B, 93C | 4 (93M, 93S) | 93C | 93 Sívori 48% · 93 Chacarita 34% · 93 19% |
| 95 | completa según el cruce | 95A, 95B | 4 (95-1, 95-2) |  | 95A 56% · 95B 44% |
| 96 | faltan oficiales | 96A, 96AA, 96AB, 96AC, 96AD, 96AE, 96AF, 96AG, 96AH, 96B, 96C, 96D, 96E, 96F, 96G, 96H, 96I, 96J, 96K, 96L, 96M, 96N, 96O, 96P, 96Q, 96R, 96S, 96T, 96U, 96V, 96W, 96X, 96Y, 96Z, 96Ñ | 21 (96A, 96AA, 96AB, 96AD, 96AE, 96B, 96C, 96D, 96E, 96F) | 96AB, 96AF, 96AH, 96B, 96C, 96D, 96E, 96F, 96G, 96I, 96J, 96K, 96L, 96M, 96N, 96O, 96P, 96Q, 96R, 96S, 96T, 96V, 96X, 96Y, 96Z | 96A 25% · 96AA 18% · 96G 16% · 96H 11% · 96E 7% · 96AD 5% · 96B 4% · 96C 3% |
| 97 | perfecta | 97A | 2 (97) |  | 97 100% |
| 98 | completa según el cruce | 98A, 98B, 98C, 98D, 98E, 98F | 14 (98-1, 98-116, 98-116R, 98-116RN, 98-2, 98-3, 98-5) |  | 98F 32% · 98E 26% · 98C 17% · 98B 14% · 98D 11% |
| 100 | faltan oficiales | 100A, 100B, 100C | 6 (100 A, 100 B, 100 C) | 100D | 100 3 56% · 100 1 x Güemes 25% · 100 1 x Pavón 19% |
| 101 | completa según el cruce | 101A, 101B | 4 (101IB, 101S) |  | 101 Pte. La Noria 67% · 101 Barrio Samoré 33% |
| 102 | faltan oficiales | 102A, 102B, 102C | 2 (102C) | 102B, 102C | 102A 100% |
| 103 | faltan oficiales | 103A, 103B, 103C | 2 (103) | 103B, 103C | 103 Tapiales 98% |
| 105 | completa según el cruce | 105A, 105B | 4 (105G, 105SL) |  | 105 Golf (azul) 50% · 105 S. Lugares 50% |
| 106 | completa según el cruce | 106A, 106B | 4 (106 A, 106 B) |  | 106A 62% · 99A 38% |
| 107 | completa según el cruce | 107A, 107B | 3 (107A, 107B) |  | 107A 81% · 107B 19% |
| 108 | perfecta | 108A | 2 (108A) |  | 108A 100% |
| 109 | faltan oficiales | 109A, 109B | 2 (109A) | 109B | 109A 55% · 109C 45% |
| 110 | completa según el cruce | 110A, 110B | 4 (110-1, 110-2) |  | 110 1 Nazca 51% · 110 2 Artigas 49% |
| 111 | faltan oficiales | 111A, 111B | 2 (111) | 111B | 111 J.L.Suárez x Con 100% |
| 113 | completa según el cruce | 113A, 113B | 4 (113AB, 113BG) |  | 113 Boyacá 66% · 113 Artigas 34% |
| 114 | completa según el cruce | 114A, 114B, 114C | 6 (114 A, 114 B, 114 C) |  | 114A 96% · 114C 3% |
| 115 | faltan oficiales | 115A, 115B, 115C | 4 (115A, 115C) | 115C | 115A 100% |
| 117 | faltan oficiales | 117A, 117B, 117C | 4 (117, 117B) | 117C | 117 Ing. Budge 70% · 117 Sta. Marta 30% |
| 118 | faltan oficiales | 118A, 118B, 118C | 4 (118 A, 118 C) | 118B | 118A 99% |
| 119 | perfecta | 119A | 2 (119) |  | 119 100% |
| 123 | perfecta | 123A | 2 (123) |  | 123 100% |
| 124 | perfecta | 124A | 2 (124) |  |  |
| 126 | completa según el cruce | 126A, 126B, 126C, 126D | 8 (126ET, 126EV, 126T, 126V) |  | 126 Tablada 50% · 126 Villegas 48% |
| 127 | completa según el cruce | 127A, 127B | 4 (127VC, 127VH) |  | 127A 100% |
| 128 | faltan oficiales | 128A, 128B | 2 (128) | 128B | 128A 100% |
| 129 | faltan oficiales | 129A, 129B, 129C, 129D, 129E, 129F | 8 (129AO, 129AR, 129CO, 129CR) | 129E, 129F | 129 (D) 35% · 129 (F) 34% · 129 (B) 16% · 129 (A) 10% · 129 (E) 4% |
| 130 | faltan oficiales | 130A, 130B | 5 (130M, 130MGP, 130P) | 130B | 130 100% |
| 132 | en curso — 132 a Pza. Miserere | 132A, 132B, 132C | 6 (132A, 132B, 132ME) | 132C | 132A 53% · 132B 47% |
| 133 | faltan oficiales | 133A, 133B | 2 (133) | 133A | 133 57% · 133 Pte. Saavedra 43% |
| 134 | perfecta | 134A | 2 (134) |  | 134 100% |
| 135 | perfecta | 135A | 2 (135) |  | 135 100% |
| 136 | faltan oficiales | 136A, 136B, 136C, 136D, 136E | 4 (136N, 136SAP) | 136C, 136D, 136E | 136B 65% · 136A 28% · 136C 5% |
| 140 | perfecta | 140A | 2 (140) |  | 140 100% |
| 143 | faltan oficiales | 143A, 143B, 143C, 143D, 143E, 143F, 143G | 4 (143N, 143T) | 143B, 143C, 143E, 143F, 143G | 143A 90% · 143F 4% |
| 145 | completa según el cruce | 145A, 145B, 145C | 6 (145C, 145L, 145P) |  | 145 (B) 50% · 145 (C) 34% · 145 (A) 16% |
| 146 | perfecta | 146A | 2 (146) |  | 146 100% |
| 150 | completa según el cruce | 150A, 150B | 4 (150HA, 150S) |  | 150 x Estación Sáenz 73% · 150 Hosp.Aeronáutico 27% |
| 151 | faltan oficiales | 151A, 151B, 151C, 151D | 4 (151A, 151B) | 151C, 151D |  |
| 152 | faltan oficiales | 152A, 152B, 152C | 4 (152, 152S) | 152B | 152 98% |
| 153 | faltan oficiales | 153A | 2 (153) | 153A | 153 100% |
| 154 | perfecta | 154A | 2 (154) |  | 154A 100% |
| 158 | perfecta | 158A | 2 (158) |  | 158 100% |
| 159 | faltan oficiales | 159A, 159B, 159C, 159D, 159E, 159F, 159G, 159H, 159I, 159J, 159K, 159L, 159M | 2 (159E2) | 159A, 159B, 159C, 159E, 159F, 159G, 159H, 159I, 159J, 159K, 159L, 159M | 159 2 22% · 159 S-Rápido Begui 16% · 159 S-Rápido Hudson 14% · 159 S-Rápid Marítimo 10% · 159 L roja 10% · 159 1 8% · 159 BG 7% · 159 S-Rápido Urquiza 6% · 159 L azul 5% |
| 160 | faltan oficiales | 160A, 160B, 160C, 160D, 160E, 160F, 160G, 160H, 160I, 160J, 160K, 160L | 10 (160AA, 160AG, 160GA, 160GG, 160R) | 160A, 160E, 160F, 160G, 160I, 160J, 160K, 160L | 160D Claypole 41% · 160C B° Don Orione 30% · 160B Claypole 13% · 160A B° Don Orione 9% |
| 161 | completa según el cruce | 161A, 161B | 4 (161F, 161M) |  | 161 Liniers x Florid 52% · 161 Liniers x Martel 48% |
| 163 | faltan oficiales | 163A, 163B, 163C | 4 (163, 163S) | 163A | 163A 88% · 163B 12% |
| 164 | faltan oficiales | 164A, 164B, 164C, 164D | 10 (164A, 164Afs, 164B, 164C, 164S) | 164A | 164A RP4 el Zaizar 58% · 164C RP4 el Zaizar 24% · 164B Burzaco 13% · 164D S-Rápido x AU 4% |
| 166 | faltan oficiales | 166A, 166B, 166C, 166D | 4 (166G, 166H) | 166A, 166B, 166D | 166 x Gaona 42% · 166 x Est Haedo 34% · 166 x Aeroparque 23% |
| 168 | perfecta (usuario) | 168A, 168B, 168C | 4 (168, 168C) | 168B, 168E | 168 Saavedra x Coleg 56% · 168 S.Isidro x Cdba 44% |
| 169 | faltan oficiales | 169A, 169B, 169C | 6 (169A, 169B, 169C) | 169B | 169A 51% · 169C 49% |
| 172 | completa según el cruce | 172A, 172B | 4 (172IB, 172M) |  | 172 x Ing. Brian 51% · 172 x Barrio Marina 49% |
| 174 | completa según el cruce | 174A, 174B, 174C | 6 (174H, 174RC, 174S) |  | 174 Siam 44% · 174 Humboldt 40% · 174 R. Castillo 16% |
| 176 | faltan oficiales | 176A, 176B, 176C, 176D, 176E, 176F, 176G, 176H, 176I, 176J, 176K, 176L, 176M, 176N, 176Ñ | 12 (176E, 176ET, 176F, 176FE, 176P, 176V) | 176D, 176H, 176I, 176J, 176K, 176L, 176M | 176I 14% · 176N 14% · 176E 12% · 176F 10% · 176K 9% · 176B 7% · 176L 7% · 176Ñ 6% · 176G 5% · 176A 4% · 176M 4% · 176D 3% |
| 177 | en curso — 177A corr., 177B | 177A, 177B | 2 (177-1) | 177B | 177B 51% · 177A 49% |
| 178 | completa según el cruce | 178A, 178B, 178C, 178D | 8 (178-B, 178-CR, 178-CV, 178-G) |  | 178 C Roja 33% · 178 C Verde 30% · 178 G 19% · 178 B 17% |
| 179 | completa según el cruce | 179A, 179B, 179C | 6 (179-1, 179-2, 179-3) |  | 179 3 46% · 179 1 36% · 179 2 18% |
| 180 | faltan oficiales | 180A, 180B, 180C, 180D, 180E, 180F, 180G, 180H, 180I | 14 (180 A, 180D, 180L, 180SA, 180SL, 180SSA, 180x155n) | 180E, 180F, 180G | 180 km29 x S Alberto 23% · 180 km29 x Laferrere 22% · 180 (ex 155) 15% · 180 S Laferrere x AU 15% · 180 x Necochea 13% · 180 S S Alberto x AU 12% |
| 181 | completa según el cruce | 181A, 181B | 4 (181LM, 181P) |  | 181B 51% · 181A 49% |
| 182 | completa según el cruce | 182A, 182B, 182C, 182D | 8 (182A, 182B, 182C, 182RPxM) |  | 182B 65% · 182A 30% · 182C 5% |
| 184 | perfecta | 184A | 2 (184) |  | 184 100% |
| 185 | completa según el cruce | 185A, 185B, 185C | 6 (185 A, 185 B, 185V) |  | 185B 63% · 185C 37% |
| 188 | faltan oficiales | 188A, 188B, 188C, 188D, 188E | 8 (188-1, 188-2, 188-3, 188E) | 188A, 188C, 188D | 188 Exp.Camino Negro 37% · 188 2 Lisandro de la 23% · 188 3 Camino Negro 22% · 188 1 Budge 18% |
| 193 | faltan oficiales | 193A, 193B, 193C | 2 (193) | 193A, 193C | 193C 77% · 193A 12% · 193B 11% |
| 194 | faltan oficiales | 194A, 194B, 194C, 194D, 194E, 194F, 194G | 6 (194C, 194E, 194S) | 194B, 194C, 194F, 194G | 194E 42% · 194F 17% · 194A 16% · 194G 11% · 194D 9% · 194C 4% |
| 195 | faltan oficiales | 195A, 195B, 195C, 195D, 195E | 4 (195C, 195S) | 195B, 195D, 195E | 195C 28% · 195H 20% · 195B 17% · 195A 11% · 195D 10% · 195G 10% · 195I 3% |
| 197 | faltan oficiales | 197A, 197B, 197C, 197D, 197E, 197F, 197G, 197H | 16 (197A, 197B, 197C, 197D, 197E, 197F, 197G, 197H) | 197G | 197 A 30% · 197 E 23% · 197 B 19% · 197 Expreso Once 9% · 197 C 8% · 197 Expreso Retiro - 8% · 197 D 3% |
