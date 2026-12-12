# Historial técnico de Conker XL

Notas de desarrollo de cada versión, de la más nueva a la más vieja, tal como se escribieron: lo que se midió en partida, la causa encontrada, el cambio y sus pruebas. Las rutas a archivos `.bin`/`.pkl` y al «scratchpad» se refieren a capturas y herramientas de trabajo que no están en el repositorio (las herramientas sí, en `herramientas/`).

La compilación interna 1.54 de CONKER 224 es la base de Conker XL 1.0, la primera versión pública.

---

# CONKER 224 1.54 (experimental-war224-v59), versión única

El usuario con la 1.53: "faltó HEIST". Medido en HEIST 224 (SND1, 20 s): 688 sale siempre con 1346 (206 de 206, mismo fotograma y jugador; el efecto de recogida, como 1383 en WAR); 688 ya se cortaba (1272 cortes), pero 1346 seguía 15 veces por segundo. 1090 (jugadores con el arma 24), 81 y 1015 (arma 25) siguen al arma en mano: disparos, sin tocar. 177, 1342 y 1343 salen de jugadores sin arma: sin identificar, sin tocar. Cambio: 1346 se añade a `native_sound_throttle_ids`. Pasan 84 grupos.

---

# CONKER 224 1.53 (experimental-war224-v58), versión única

El usuario con la 1.52: "quitaste la regeneración instantánea de las armas". La espera de 5 s por punto de arma (`native_point_ready`) se quitó por completo (RAPTOR, WAR y HEIST vuelven a reaparecer al instante); queda solo el límite de sonido de `sound224_gate.c`: 688, 1383, 1296 y 1092 una vez cada 300 fotogramas (5 s) por jugador y por sonido, fuera de TANK. Pasan 84 grupos. Si en otros modos aparecen otros ids repetidos, medir con `sound_watch.py` y añadirlos a `native_sound_throttle_ids`.

---

# CONKER 224 1.52 (experimental-war224-v57), versión única

Medido con la 1.51 (TOTAL WAR 224, scratchpad `sound_watch.py`, `sound_v56.txt`): los jugadores parados sobre un punto de arma tocaban 688 + 1383 juntos (mismo fotograma) cada 4 fotogramas (15 veces por segundo: recoge, el arma reaparece al instante, recoge otra vez); otros puntos hacían lo mismo con 1296 y 1092. El contador 0x800BE9AC va a 60 por segundo. (El script vio solo 1 recogida: el arma reaparece en el mismo fotograma.)

Cambios (`sound224_gate.c`):
- Causa: `native_point_ready` hace que cada punto de la reaparición instantánea vuelva como mucho una vez cada 300 fotogramas (5 s): RAPTOR (`native_raptor_instant_weapons`) y WAR/HEIST (`native_war_instant_weapons`, no en TANK). Tabla global `conker_native_point_last[32]` (permitida en la prueba de escrituras de RAPTOR, `check_native_instant_weapons.py`).
- Respaldo: los sonidos 688, 1383, 1296 y 1092 suenan como mucho una vez cada 300 fotogramas por jugador y por sonido (fuera de TANK). SND1 v2.

Pruebas: 84 grupos (`pickup_voice`: punto 1 / 0 / 0 / 1 a 1000, 1000, 1299 y 1300; sonidos: 688 y 1383 en el mismo fotograma pasan, 688 4 fotogramas después no, otro id sí, 300 después sí, en TANK siempre).

---

# CONKER 224 1.51 (experimental-war224-v56), versión única (de medición)

El usuario: "arregla los ruidos: cuando un personaje toma un arma o cualquier cosa, como el objeto reaparece al instante, grita el sonido de recogida muchísimas veces; que sea 1 vez y no se repita en ~5 s. En todos los juegos salvo TANK".

`func_10010630` (sonido de actor con posición: "Init actor sound dispatcher" en las notas del fork) se reemite; no necesitó reparación de entrada (como las otras funciones Init reemitidas). Tras su prólogo (0x10010650) llama a `native_sound_gate` (`sound224_gate.c`): registra cada llamada (SND1: fotograma, id de sonido, tipo de actor, participante; anillo de 256) y aplica un límite de 150 fotogramas (~5 s) por participante a los ids de `native_sound_throttle_ids`, que por ahora está vacío: falta medir qué id es el grito de recogida (scratchpad `sound_watch.py`). Fuera de TANK.

Pruebas: 83 grupos (`sound_gate`: el gancho pasa el id de 0x42(sp) y s0; se registra; sin ids no se corta nada).

---

# CONKER 224 1.50 (experimental-war224-v55), versión única

El usuario con la 1.49: "el puntaje de WAR no sube al matar". En vivo (TOTAL WAR 224): WKL1 daba 0 y 10. 0x800E0C00 solo es tabla de equipos para los participantes 0..15 (después, 0 y 255 que no son equipos), y las muertes de los participantes 16..223 no se registran (todas en 0). Lo que sí está: el equipo en actor+0x128 (112 con 0, 112 con 1) y la puntuación de bajas de cada participante (descriptor +0x46 + 2i para i < 16, `conker_native_war_scores[i]` desde 16; 141 bajas entre 16..223 en ese momento).

Cambio (`war224_kills.c`, WKL1 v2): las bajas de un equipo son la suma de las puntuaciones de bajas de sus jugadores (las negativas no cuentan), con el equipo de actor+0x128. Marcador y final a 200 igual que en la 1.49.

Nota: en esta sesión un comando sin `Set-Location` volvió a compilar la v54 (que estaba abierta) con sus mismas fuentes; no se instaló nada ahí. Cada comando debe fijar su carpeta.

Pruebas: 82 grupos (`war_kill_goal`: marcador 12/103 con un suicidio que no cuenta; 250 en el equipo 1 termina con ganador 1).

---

# CONKER 224 1.49 (experimental-war224-v54), versión única

Partida de la 1.48: TWG1 frenó 24 652 subidas en 135 s (la mayor de 824); el bloque libre mayor llegó a 167 KB. El usuario pidió los últimos cambios:
- Menú ("cuando marque arriba suba la cantidad de jugadores y cuando marque abajo, menos", el mismo paso): `func_151DE8F0` arma los bits del menú desde el stick: 1 = arriba, 2 = abajo, 4 = izquierda, 8 = derecha. En el menú de equipos (RAPTOR, WAR, HEIST y los demás) el bit 2 (abajo) sumaba al contador de bots y el bit 1 (arriba) restaba una unidad. Ahora arriba suma y abajo resta (0x151E1A50 `andi 1`, 0x151E1A68 `andi 2`) y, en los modos 0/2/9/10, la resta es de 5 unidades (10 plazas), igual que la suma (0x151E1A74: `t7` = 4 en esos modos). TANK (`func_151E1214`) ya sumaba con arriba: sin cambios.
- TANK: los números de los 4 equipos del menú van en blanco.
- WAR (modos 9/10, más de 16; `war224_kills.c`, WKL1): las bajas de un equipo son las muertes del otro (0x800E0AD0+2i, `conker_native_war_scores[224+i]` desde 16; equipo = byte 0x800E0C00+i). El marcador de `func_151E9D18` (0x151EA03C) muestra las bajas de cada equipo, y `func_151E565C` (0x151E5F38, antes de guardar el resultado en 0x800E0C20) solo da la partida por terminada cuando un equipo llega a 200; ese equipo gana (0x800E0AAA). Antes de eso se ignora el resultado original (tiempo u objetivo). El marcador solo se dibuja en TOTAL WAR (máscara de modos 0x6340 de `func_151E89A0`); en COLORS solo cambia el final.

Pruebas: 82 grupos (menú de equipos con arriba/abajo, `war_kill_goal`: marcador 105/12, 199 sin terminar, 252 termina con ganador 0, otros modos sin cambio).

---

# CONKER 224 1.48 (experimental-war224-v53), versión única

Partida de la 1.47 (162 s, 382 muertes, sin cierre; scratchpad `idle_v52.txt`, `census_v52.txt`):
- Memoria: solo 3 bloques huérfanos (3,4 KB) en t=60 y al final; ya no hay fuga. Queda fragmentación: ~2 MB libres en 2000–2900 trozos, el mayor de ~29 KB (en la 1.46 fue de 100–200 KB).
- TMV1: todas las llamadas a `func_15058898` fueron de tanques (27 385 en 60 s, 68 173 en 150 s); 505 suelos más de 50 unidades por encima del tanque (máx. 1999). Es la ruta de movimiento de los tanques.
- Tanques quietos: 6–20 de ~210, en sitios fijos (equipo 0 en (6300,-539,-695)), en combate (8) u 11, con su objetivo real (`conker_native_vectors.targets`) a ~1670 unidades y 253 más arriba: apuntan hacia arriba a algo que no alcanzan. (El banco 4 de palabras no es el objetivo: vale 0.)

Cambios:
- Murallas de los tanques (TWG1, `native_tank_floor_guard`): antes de que `func_15058898` guarde el suelo del fotograma en actor+0x180 (0x15058E8C, desde sp+0x7C), un tanque en el suelo (|y - suelo anterior| ≤ 50) cuyo suelo nuevo sube más de 50 vuelve a su X/Z y a las palabras +0x184..+0x1C4 del último fotograma aceptado y conserva el suelo anterior. Pasos de más de 64 en X o Z (reaparición) se aceptan. TANK con más de 16. Palabras: controles, bloqueos, aceptados, último tanque bloqueado, mayor subida bloqueada.
- Objetivos (TNT1 v3): no se toma un enemigo a más de 150 unidades de altura; si el objetivo actual está más lejos en altura y no se ve otro, se suelta (-1). Palabra 7: soltados por altura.

Pruebas: 81 grupos (`tank_target_height`: con 25 más cerca pero 300 más arriba elige 21; sin otro visto suelta el objetivo; `tank_wall_guard`: subida de 200 bloqueada con X, suelo y +0x188 restaurados, rampa de 20 aceptada, el gancho pasa s0 y sp+0x7C).

---

# CONKER 224 1.47 (experimental-war224-v52), versión única

Partida de la 1.46 (~5 min, 384 muertes, sin cierre): el libre total se mantuvo en 2,3–3,2 MB y el bloque libre mayor en 100–200 KB (1.45: 26 KB); las copias de 3988 bytes dejaron de acumularse (el barrido liberó 1081). El usuario: "hay tanques que se quedan quietos y apuntan hacia arriba" y "hay murallas raras: en vez de detenerme en seco, lo escalo altiro".

- Bomba: `bomb_watch.py` (`bomb_v51.txt`) dio las dos mayores ráfagas (18 y 15 tanques muertos en un segundo, t=211 y t=240) 9–10 s después de tomar un 0x50 (t=201 y t=231); 0x58 no encaja. 0x50 está en los ids 5 y 8, fuera de los puntos 0x3001..0x3004. Cambio: `TANK_GAS_TYPE` = 0x50, y en TANK cada recogible de ese tipo de toda la lista del motor queda tomado (oculto). 0x58 sigue con su temporizador original.
- Murallas: los contadores WFLR, WVD1, WSL8, WRT1 y WVT1 estuvieron en 0 toda la partida de la 1.46, aunque `native_wall_actor` acepta los tanques (cabecera 0x20DF, r+16 = 224, tipo 30 en su hueco): **los tanques no se mueven por** `func_1504CB98`. Candidata: `func_15058898` (reemitida), que consulta el suelo (`func_1510E8BC`, salida en sp+0x7C) y apunta la torreta (`func_1505DADC`). Sonda TMV1 tras su primera consulta (0x15058A20): llamadas, de tanques, de otros, subidas de más de 50 en tanques y en P1, último tipo ajeno, mayor subida, último tanque que sube. Con esos datos se hará la protección de murallas de los tanques.
- Tanques quietos: medición externa `ai_idle.py` (acción, meta, objetivo, distancia y altura de los tanques que no se mueven en 10 s).

Pruebas: 79 grupos (bomba 0x50 oculta en TANK e intacta en HEIST; `tank_move_probe`: el gancho llega a la sonda con s0 y sp+0x7C, y una subida de 190 se cuenta).

---

# CONKER 224 1.46 (experimental-war224-v51), versión única

El usuario con la 1.45: "a medida que avanza cada vez menos balas, ya ni se puede disparar, menos tanques se mueven y CRASH" (dos cierres, 17:24 y 18:00, ambos en rva 0x43B211 = `func_151D26C0` con memoria agotada; sin crash.log, solo en el registro de Windows) y "la bomba radiactiva sigue en pie".

Censo (scratchpad `leak_census.py`, `census_v50.txt`, instantáneas `census_first/t60/last.bin` con su `_mod.bin`; partida de ~2 min hasta el cierre):
- El bloque libre mayor cayó de 2,2 MB a 26–31 KB en 20 s; el libre total oscila entre 0,4 y 2,6 MB (bloques de 188/292/180/372 bytes que vienen y van).
- Copias de vértices de 3988 bytes: 651 vivas antes del cierre, 298 apuntadas por actores y **353 (1,4 MB) sin ninguna referencia** (ni campos de actor, ni RAM estática, ni bloques vivos del heap, ni el mod). TVL1 de la 1.41 liberó 222 y rechazó 354: las reapariciones no siempre pasan de 5 a 30 de un fotograma al siguiente.
- Bloques de 612 bytes con aspecto de huérfanos: todos tienen punteros interiores desde otros bloques; no son fuga.
- `func_10004250` (por fotograma) libera los bloques en estado 2 y baja 3→2 y 4→3: marcar con 3 es una liberación diferida válida.

Cambios:
- TVL1 v2 `native_tank_vertex_sweep` (cada 15 fotogramas, TANK con más de 16): referencias = campos 0x28C..0x2C3 de los 253 registros del pool y la tabla de modelos compartidos 0x800D19A0 (0xBB); tamaños de copia = los de los bloques a los que apuntan esos campos. Un bloque en estado 1 con tamaño de copia sin referencia es sospechoso; si el barrido siguiente lo vuelve a encontrar igual, pasa a estado 3. Palabras: barridos, liberados, sospechosos, tamaños, último liberado, bloques recorridos.
- Gas: ocultar el tipo 0x58 no quitó la bomba. 0x58 vuelve a su temporizador original; `TANK_GAS_TYPE` = 0 hasta medir el tipo real (scratchpad `bomb_watch.py`: recogibles tomados y ráfagas de muertes). Recogibles en el mapa: 0x47 (ids 2, 9), 0x48 (6, 7), 0x51 (3), 0x46 (4), 0x50 (5, 8), 0x58 (1) y 17 de 0x5F (ids 10..26).

Pruebas: 78 grupos. `tank_vertex_sweep`: de A (con dueño), B (sin dueño), C (100 B), D (dueño al 2.º barrido) y E (tabla compartida) solo B pasa a 3, y solo en el segundo barrido.

---

# CONKER 224 1.45 (experimental-war224-v50), versión única

El usuario, tras la 1.44 (menú bien): "las murallas no funcionan como tal" en TANK (como pasó en los otros minijuegos) y "quita ese potenciador que hace que el tanque deba esconderse en su base o muere".
- Murallas: la protección de paredes (captura y control del suelo en `func_1504CB98`, `native_wall_actor`) exigía el tope de equipo 224 de los modos 0/2/9/10 y actores de tipo 1/31. Ahora acepta TANK (modo 1, más de 16) y tanques (tipo 30). La regla del vacío en TANK es la de WAR/HEIST: solo bloquea un paso hacia ningún suelo. Sin validar en partida que los tanques pasen por `func_1504CB98` (esa función también llama al empuje entre actores `func_1505D6F0`): mirar los contadores de `conker_native_wall_floor`.
- Gas: en TANK el recogible de tipo 0x58 (supuesto gas) queda tomado en cada fotograma: +0x6E = 1, escala 0, estado+4 = 0. WWP1 v2, palabra 6 = gas ocultado. Si el que desaparece no es el gas, cambiar el tipo.

Pruebas: 78 grupos. `tank_walls`: tanque tipo 30 en TANK → 20, tipo 30 en RAPTOR/WAR → 224. Gas: disponible → oculto en TANK; 0x58 intacto en HEIST. `wall_floor_128`: el caso sin protección pasa del modo 1 al 3.

---

# CONKER 224 1.44 (experimental-war224-v49), versión única

El usuario aclaró el paso del menú de TANK: "10 en 10 de cada equipo, osea 40 en 40 del total". Cambio: los bucles de la 1.43 suman 40 en vez de 10. Totales: 1 → 40 → 80 → 120 → 160 → 200 → 224 (tope del bucle), equipos de 10, 20 … 56; al bajar, 224 → 200 … 40 → 1. Prueba `tank_menu`: (39,0) desde 11/4/1/7/9/10 jugadores, (239,199) desde 224, (119,39) desde 80, RAPTOR (11,9). Pasan 77 grupos.

---

# CONKER 224 1.43 (experimental-war224-v48), versión única

El usuario, en el menú de TANK de la 1.42: "es como de 1 en 1, luego de 10 en 10, luego de 3 en 3" (hasta 8 subía de 1 en 1, después +10 al total; los números de cada equipo suben 2 o 3 porque 10 no se reparte igual entre 4). Cambio: en TANK cada pulsación lleva el total al múltiplo de 10 siguiente o anterior (1, 10, 20 … 220, 224 por el tope del bucle; al bajar, 224 → 220 … 10 → 1). Sin división (el emulador de pruebas no la tiene): un bucle de sumas de 10. En el decremento `t3` está vivo: solo se usan `t4`/`at`. Prueba `tank_menu`: pasos (19,9) (9,0) (11,9 RAPTOR) (9,0) (9,0) (9,0) (229,219) (19,0). Pasan 77 grupos.

---

# CONKER 224 1.42 (experimental-war224-v47), versión única

El usuario, en el menú de TANK de la 1.41: con 1..4 jugadores salían los muñecos originales (uno por jugador) y desde 5, la interfaz de equipos. Cambio: en TANK la interfaz de los 4 equipos se dibuja desde 1 jugador (0x151E1678: `slti $s4,1` en vez de 5). Prueba `tank_menu`: 16 y 1 dibujan equipos; RAPTOR sigue con lo original. Pasan 77 grupos. Lo demás es igual que la 1.41 (sin probar en partida).

---

# CONKER 224 1.41 (experimental-war224-v46), versión única

Medido con la 1.40 en TANK 224 (el usuario: "se quedan disparándole aunque estén fuera de las murallas"; tanques amontonados contra la muralla de su base):
- Fuga de vértices (scratchpad `vert_track.py`, 60 s): 175 reapariciones (tipo de actor 5 → 30). En 112 campos (+0x28C/+0x290) la copia vieja se pisó (con 0 o con otra copia) y su bloque siguió en estado 1 sin dueño: ~440 KB por minuto. No hubo ninguna liberación en esa transición.
- Visión: en 5 s VIS1 (prueba de línea real `func_1508C1A4`) hizo 2261 comprobaciones; quitó 1600 vistos y puso 15. Los quitados eran los que TNT1 (1.36) forzaba: tomaba al enemigo más cercano a cualquier distancia y lo marcaba visto, y a través de la muralla de una base el más cercano está en la base vecina.

Cambios (`tank224_ai.c`, TANK con más de 16):
- TNT1 v2: el blanco es el enemigo vivo más cercano que la prueba de línea ya marca como visto (canal 0). No escribe en la tabla de visión. Si no ve a nadie, conserva su blanco y su camino (contador nuevo: sin vistos).
- TVL1 `native_tank_vertex_release`: por fotograma guarda los punteros de copia y el tamaño de su bloque para cada registro del pool. En un cambio 5 → 30, una copia reemplazada se libera como lo hace el juego (`func_100043B4(p,3)`: estado 3 para la pasada del heap), solo si su bloque sigue vivo en estado 1, tiene el mismo tamaño, no es un modelo compartido (tabla 0x800D19A0) y ningún campo 0x28C..0x2C0 de un actor lo apunta.

- Aliados sin empuje (usuario: "los tanques del mismo equipo no se tocan"; en sus capturas, montones de tanques rojos en su base): `func_1505D6F0` (actor s2, índice s3) recorre los actores s0 y, si sus cilindros se solapan, llama a `func_1505D408` (0x1505D9C0), que empuja a s2 fuera de s0. En TANK con 5..224, si los dos son participantes (+0x127 < COUNT) del mismo equipo (índice & 3), se salta el empuje (bloque en 0x1505D9AC, solo registros enteros; los argumentos flotantes de la llamada están vivos). Prueba `tank_ally_pass`: aliados se atraviesan; enemigos, RAPTOR, no participante y 4 o menos siguen chocando.
- Menú de TANK (usuario: "que los números aumenten de 10 en 10"): por encima de 8 jugadores, +10/-10 (antes 4). El final del bucle del menú ya limita el total al máximo (224); al bajar no pasa de 0 bots.

Pruebas: 77 grupos. `tank_nearest_targets`: sin vistos no cambia el blanco ni la visión; con solo el lejano visto, elige ese y no el cercano oculto. `tank_vertex_release`: liberado al reaparecer; conservado si otro actor lo apunta o si no hay reaparición. No hay validación en partida.

---
# CONKER 224 1.40 (experimental-war224-v45), versión única

Prueba de la 1.39 (el usuario eligió investigar la fuga antes de ampliar el heap):
- Vigilante `leak_watch.py` (`leak_v44.txt`, 5 min de TANK 224): libre 3,1 MB → 0,9 MB; el bloque libre mayor pasó de 3,1 MB a 4 KB; los bloques de 3988 bytes (copias de vértices de tanque, actor+0x28C/+0x290, `func_15084044`) pasaron de 69 a 830; 497 muertes y 485 reapariciones. De 948 de esos bloques, 470 no tienen ningún puntero desde fuera (fuga real, ~1 por muerte). Punto exacto de la fuga: sin medir (el rastreador no alcanzó a correr en una partida limpia).
- La partida terminó bien (fin por bajas). La siguiente se cerró al empezar: lectura de 0xDB060008 en el reservador. 0x800380BC (cabeza alta de la lista libre) valía 0x8087FFF4: `func_1501878C` libera las dos listas de dibujo al terminar el nivel (`func_10004074` en 0x15018860/0x1501886C), y desde la 1.36 están fuera del heap; la liberación las metió en la lista libre.
- Corrección: todos los tanques están en el hueco de su participante (los que no, son tipo 5 = tanque destruido esperando reaparecer).

Cambio: `func_1501878C` se reemite (entrada reparada con `fix_tank_v45_entry.py`, encadenada; finalize valida la cadena HEIST 1.22 → TANK 1.28 → 1.35 → 1.40) y no libera punteros en 0x80800000..0x808FFFFF. Prueba `dl_not_freed`. Pasan 75 grupos.

Pendiente: encontrar dónde se pierden las copias de vértices (rastreador listo en el scratchpad).

---
# CONKER 224 1.39 (experimental-war224-v44), versión única

Sondas de la 1.38 con el usuario disparando 20 s en TANK 224: OBJ1 = 0 (las balas no pasan por `func_15083568`); DYN1 = 518 actores dinámicos, siempre en los huecos 224..228, ninguno centinela. (El $ra de la pila vale 0 en el código recompilado: no sirve para saber quién llama.)

Causa: `func_1506C460`, el creador de las balas, cuenta los actores tipo 4 (balas) y, si hay 5 o más, busca uno viejo (`func_1505EEB0`), lo destruye (`func_15060F28`) y lo reutiliza. Con 222 bots disparando, cada bala nueva reciclaba otra al instante: la de P1 desaparecía antes de impactar.

Cambio: en 0x1506C4B4 (`slti $at,$v1,5`), en TANK con más de 16 el tope es 20; en los demás, 5. Prueba `tank_shell_cap`. Pasan 74 grupos. Siguen las sondas OBJ1/DYN1.

---
# CONKER 224 1.38 (experimental-war224-v43), versión única

Prueba de la 1.37: sin disparar casi nunca, y la bala que no sale tampoco hace daño (no se crea; no era dibujo). En vivo, 15 s con el usuario disparando: 363 actores tipo 4 nacidos, siempre en los huecos 224..228 (con 16 tanques, 16..20); a lo sumo 5 a la vez; identidades 255..251, +0x127 = 255. Pool de actores, heap y objetos no se agotan.

Cambio: solo sondas (sin cambios de juego). OBJ1 a la entrada de `func_15083AC8` (quién llamó a `func_15083568`, a0, a1, a3) y DYN1 a la salida de `func_1505ED34` (actor entregado, quién lo pidió; palabra 3 = veces que entregó el centinela 253). Pasan 73 grupos.

---
# CONKER 224 1.37 (experimental-war224-v42), versión única

Prueba de la 1.36 (TANK 224): la bala a veces sale y a veces no; luego cierre en `func_1508DC24` leyendo N64 0x12B.

Medido (sondas leídas por su firma en la memoria viva; leerlas por dirección del mod.map da posiciones corridas):
- Heap: 0,8–1 MB libre, mayor 384 KB; listas de dibujo en 0x80800000/0x80880000 (DLR1 en uso). Pool de actores: 226–229 de 253 (huecos dinámicos solo con tipo 4). Objetos vivos: 170–227. Ninguno se agota.
- HFX1: 7919 dibujos omitidos en 2717 fotogramas. El presupuesto de efectos (200 por fotograma), activado para TANK en la 1.30, omite también las balas: existen, pero no se dibujan.
- TNT1: 42 436 blancos asignados; THK1: el marcador se dibujó 2715 veces (bajas 16/26/41/57); TAF1: 6151 replanificados.
- Cierre: en el bucle de recogibles de `func_1508DC24` (tipos de potenciador 0xB9/0xB8 en recurso+0x16BC), el estado del que toca (actor+0x31C) valía 3. El que toca sale de su identidad, y la resolución identidad → participante de WAR 1.3 no corría en TANK.

Cambios:
- `native_fx_mode` sin TANK otra vez (sin presupuesto de efectos; la guarda de la lista de dibujo de la 1.30 sigue).
- TANK como WAR/HEIST en los recogibles: resolución de identidad (`native_raptor_pickup_participant`), bancos de 224 para recurso+0xEB0/0x5C (0x1508E584/0x1508E594) y su lectura.
- 0x1508E5E0 y 0x1508E628: un estado fuera de la RDRAM se salta (prueba `tank_powerup_guard`). Pasan 73 grupos.

---
# CONKER 224 1.36 (experimental-war224-v41), versión única

Prueba de la 1.35 (TANK 224): sigue sin salir la bala; la IA sigue yendo a las bases enemigas (el usuario quiere que solo se maten); no hay marcador de bajas por equipo; luego se cerró (APPCRASH en `func_151D26C0`+0xD1). Copia de memoria previa al cierre: `snap_v40.bin`/`.mod`; grabación `tank_v40.pkl`.

Medido:
- Objetos vivos (0x800DC63C) en vivo: 57..136, lejos del tope: la hipótesis de la 1.35 estaba mal.
- `func_151D26C0` usa sin revisar lo que devuelve `func_15167A68`, que es un pedido al heap con «devolver 0 si no hay» (`func_10003C6C` con el 5.º argumento ≠ 0). `func_1513264C` (objetos de las balas) también lo pide y, si recibe 0, no crea nada.
- Heap en la copia previa al cierre: 1,1 MB libres en trozos (el mayor de 24 KB). Lo ocupado: 569 bloques de 3988 bytes (vértices por tanque, 2,3 MB) y las dos listas de dibujo de 512 000 bytes (1 MB). Con 16 tanques quedaban 4,2 MB libres.

Cambios:
- `native_dl_buffer` (`heist224_draw.c`, DLR1): las dos listas grandes (512 000 bytes: WAR/HEIST > 16, TANK > 8) van a 0x80800000 y 0x80880000, fuera del heap (bajo los 16 MB de RT64). La primera vez se comprueba que esa zona esté en cero; si no, se usa el heap como antes. Parche en 0x15015ED0/0x15015F00 (llamadas a `allocate_memory` de `func_15015E80`). El juego no las libera una a una (etiqueta 0xFF).
- `native_tank_nearest_targets` (TNT1, en `native_tank_frame`): 16 bots por fotograma toman como blanco al enemigo vivo más cercano y lo «ven» (relación, canales 0 y 1).
- `native_tank_hud_kills` (THK1, a la entrada del HUD `func_150918EC`): las 4 sumas de bajas por equipo en los colores de equipo, arriba (x 80/128/176/224, y 0x0C). Posición sin verificar.
- Pruebas: `dl_outside_heap`, `tank_hud_kills`, `tank_nearest_targets`. Pasan 72 grupos.

Pendiente: confirmar que con 1 MB más el heap alcanza para las balas; si no, reducir otros consumos (vértices por tanque).

---
# CONKER 224 1.35 (experimental-war224-v40), versión única

Pedidos del usuario tras la 1.34 (hecho mientras dormía, sin probar en partida): TANK 224 ya se juega, pero (1) no se puede disparar: la animación sale y la bala no, aunque algunos tanques sí disparan; (2) la IA debe atacar en vez de ir a la base enemiga; (3) potenciadores instantáneos salvo el «veneno» que obliga a volver a la base propia; (4) con tantos tanques se chocan y se traban.

Medido:
- Actores en vivo (TANK 224): 225 de 253 ocupados (222 tanques), 28 libres; el pool de actores no era el límite. El reservador de actores dinámicos (`func_1505ED34`), con el pool lleno, devuelve siempre el registro centinela 253 (riesgo aparte).
- `func_1513264C` (reservador de objetos: balas, explosiones, humo) devuelve 0 si el contador de objetos vivos 0x800DC63C llega a 301. Con 8 tanques había 17 objetos; con 222 bots disparando el contador queda en el tope y casi todo disparo nuevo se rechaza.
- IA (16 tanques, 1.29): banco de acción 0x19C, 51 % en la acción 6 (ir al objetivo) y 13 % en combate (8).
- El mapa de TANK es «GAS ATTACK». 4 puntos de recogida 0x3001..0x3004 (tiempos en recurso+0x1070, como WAR), objetos de tipos 0x58 (id 1), 0x47, 0x51 y 0x46. El gas se supone de tipo 0x58 (el del punto 1, visto con cuenta atrás); no está confirmado.

Cambios:
- `func_1513264C` se reemite (entrada reparada con `fix_tank_v40_entry.py`, encadenada a las de HEIST 1.22 y TANK 1.28; finalize valida la cadena). En 0x15132674, en TANK con más de 16: tope 560, y 640 si el actor actual (0x800D154C, dentro del pool) es humano (participante +0x127 < 0x8008FD90). Otros modos: 301.
- `native_tank_attack_focus` (en `native_tank_frame`, TAF1): un bot en acción 6/7 cuyo blanco es un enemigo vivo y visible (relación, canal 0) suelta su objetivo de caminata (banco 0xDC = −1, bandera 0x5C = 1, como el replanificado de RAPTOR), como mucho cada 90 ticks.
- `war224_stuck.c` también en TANK: los bots trabados al caminar replanifican, y en combate cambian de blanco si el suyo murió o no le hacen daño.
- Apariciones: anillos ×10 (260/520 unidades), antes ×8.
- `war224_weapons.c`: TANK (cualquier cantidad) con recogibles instantáneos, salvo el tipo 0x58.
- Pruebas: `tank_object_cap`, `tank_attack_focus` y la de recogibles con TANK (instantáneo; 0x58 conserva su tiempo). Pasan 69 grupos.

Por verificar en partida: que las balas salgan (y que el heap aguante hasta 640 objetos), que el gas sea de verdad el 0x58, y si la IA ataca más.

---
# CONKER 224 1.34 (experimental-war224-v39), versión única

Prueba de la 1.33: TANK con 224 por fin arranca, pero la partida se gana al instante. El usuario pide que se gane por bajas: 200 bajas por equipo (56 tanques por equipo con 224).

Causa: el fin de partida (`func_151E565C`) decide con máscaras de 16 bits de quién sigue en juego (0x800D18A0); con 224 la condición se cumple de entrada.

Cambio: a la entrada de `func_151E565C` (asm que guarda a0..a3 y ra), en TANK con más de 16, `native_tank_goal_gate` (`tank224_ai.c`, TGL1) suma las bajas de cada equipo (índice & 3; descriptor +0x46 + 2i para i < 16, `conker_native_war_scores[i]` desde 16). Mientras ningún equipo llegue a 200, responde «no terminó» (v0 = 0) sin correr la revisión original; al llegar, corre la original, que termina la partida. Si 0x800E0C20 ya marca el fin, no interviene. Prueba nueva `tank_kill_goal`. Pasan 67 grupos. Sin probar: quién sale como ganador en la pantalla final.

---
# CONKER 224 1.33 (experimental-war224-v38), versión única

Prueba de la 1.32: TANK con 224 se congeló al cargar (fotograma 4122) y salió el diálogo «The game halted: syscall at 0x150AD770, return address 0x800380BC». Foto de memoria al congelarse: `snap_v37.bin`/`.mod` (`snap_watch.py`); pilas de los hilos con `thread_stacks.py`.

Medido:
- 0x150AD770 es el `syscall` de error del juego. Lo llama el reservador `func_10003C6C` (0x10003DD8) cuando la lista libre está vacía; $ra = 0x800380BC es su cabeza de lista. Último pedido anotado en 0x800380C0: 0x10 bytes, tipo 1, 2: el del bucle por participante de `func_15017114`.
- Pila del hilo del juego: `func_15007830` → `func_15007B3C` → `func_150169A0` → `func_15017114` → reservador → error.
- `func_15017114` reserva las tablas 0x800D2104 (palabras) y 0x800D2108 (bytes) con *(0x800D2100) entradas = filas de aparición del nivel / 48 (TANK: 16 de participantes + 7 extras = 23) y luego las llena para i < COUNT. Con 224 escribía unos 800 bytes fuera, rompía el heap y el reservador se detenía.
- El mod ya agranda esas filas con más de 16 participantes (`native_spawn_table_allocation`: clona filas y corre los extras detrás), pero solo si `native_raptor_team_limit()` = 224, que vale para los modos 0, 2, 9 y 10 y no para TANK.

Cambio: `native_spawn_table_allocation` también agranda en TANK (`|| native_tank_mode()`); `native_raptor_team_limit` no se toca, para no activar en TANK piezas de RAPTOR. Prueba nueva `tank_spawn_rows`: TANK 224 → 231 filas; modo 8 → 23. Pasan 66 grupos.

Nota de proceso: el arreglo se compiló primero por error en la v37 mientras su juego seguía abierto (sin instalar); se pasó a la v38 y se compiló e instaló ahí.

---
# CONKER 224 1.32 (experimental-war224-v37), versión única

Prueba de la 1.31: TANK con 224 seguía en negro y luego se cerraba. El vigilante de cuelgues vio el fotograma detenido (4131) con los hilos al 0 % de CPU; Windows registró dos APPCRASH 0xC0000005 en el mismo desplazamiento del exe, 0x1AD399, sin `crash.log`. Ese código recorre la lista de bloques del heap (lee *(0x800380B8) y bloque+8): el heap estaba roto.

Causa (guion de TANK decodificado): el bucle de 0x13A0 (`i < R0x10`, COUNT) pone −1 en R0x211C[i] y R0x20DC[i], tablas de 16 entradas que no son bancos de 224. Con 224 escribía unos 900 bytes más allá del recurso, encima del heap.

Cambio (`war224_vm_shadow.c`): en TANK con más de 16, toda tabla del guion que no sea un banco de 224 guarda los índices 16..223 en la sombra (como WAR/HEIST); las tablas por equipo usan 0..3 y no cambian. Prueba nueva `tank_script_shadow`. Pasan 65 grupos.

---
# CONKER 224 1.31 (experimental-war224-v36), versión única

Prueba de la 1.30: TANK con 224 se quedó en pantalla negra. En vivo: COUNT 224, modo 1, contador de fotogramas detenido en 4687; el hilo del juego al 100 % dentro de `func_151E2834` (código del mod, `jitmap`).

Causa: sin modo de equipos, `func_151E2834` da a cada bot como equipo de puntaje el primer bit libre de una máscara de 32 bits ($a0), en 0x151E2FEC..0x151E300C. Pasados 32 participantes no queda ningún bit libre y `sllv` solo usa 5 bits, así que la búsqueda no termina.

Cambio: en 0x151E2FEC y 0x151E2FFC, con el hueco ($v1) en 32 o más, se usa el hueco tal cual ($v0 = 0, equipo = $v1): equipos de puntaje únicos. El equipo del tanque (4 colores) sale de `func_151E5F64` y no cambia. Prueba nueva `tank_team_slots` (máscara llena: huecos 40 → 40 y 31 → 32; con bits libres, igual que el original). Pasan 64 grupos.

---
# CONKER 224 1.30 (experimental-war224-v35), versión única

Pedidos del usuario tras la 1.29 (hecho mientras dormía, sin probar en partida):
1. El menú de TANK solo muestra el total; debe mostrar los 4 equipos con su cantidad.
2. Su equipo ya no lo ataca (lo apunta, pero no dispara).
3. Los enemigos amarillos se atacan entre sí, y no deberían si son del mismo equipo.
4. TANK con 224 jugadores.

Medido en la 1.29 (`tank_v34.pkl`): 0 relaciones entre compañeros de grupo; entre amarillos, el 40 % de los objetivos (1377 de 3476). Los amarillos eran 5 grupos (3..7), porque la bandera es mín(equipo, 3) + 1.

Cambios:
- 4 equipos (índice & 3), uno por color de bandera y por base: `func_151E5F64`, bandos de la IA (asm en `func_1508C5B8` para 5..16 tanques), `native_tank_pair_allied` (5..224). Apariciones: los tanques 0..3 quedan en las 4 bases y el tanque i ≥ 4 va al hueco i>>2 de la base de su equipo (sus 4 puntos y anillos de 19: 56 por base con 224).
- Menú (`func_151E1214`): máximo 224 en TANK; el contador 0x8008FDA0 se lee sin signo (7 lecturas `lb` → `lbu`); sobre 8 jugadores cada pulsación suma o resta 4 (uno por equipo); al bajar nunca pasa de 0 (en todos los modos). El relleno con −1 de la lista de jugadores llega a 224 (`slti s4,16` → 224). Con más de 4 jugadores, en vez de una etiqueta por jugador, `native_tank_menu_teams` dibuja los 4 equipos y su tamaño, (total + 3 − t)/4, en los colores de equipo (0x800ABA90), en la fila y 0x82, x 80/128/176/224. Posición sin verificar en pantalla.
- Guion de TANK con más de 16 (`tank224_ai.c`): bucles de 16 → COUNT (0x962, 0x16B8, 0x198C, 0x1A66; TIN1). Pruebas de visión `and R0x20D8,(1<<x)` (fines 0xE70, 0x129E) desde la tabla de relaciones de 224, y de presencia `and R0x14,(1<<i)` (6 sitios) = i < COUNT desde 16 (TRL1). Las tablas por participante del guion (0xDDC, 0xE64, 0xEB0 y los bancos 0x1C..0x59C) ya eran bancos de 224 del mod.
- Bandos y objetivos con más de 16 (`native_tank_frame`, cada fotograma): banco 0xE64 = i & 3 y se descarta un objetivo del mismo equipo (TSD1).
- Puntajes de participantes ≥ 16 redirigidos a `conker_native_war_scores` también en TANK (como HEIST y WAR).
- Lista de dibujo: con búferes grandes (límite ≥ 40 000) no se dibuja un objeto si quedan menos de 6000 órdenes. El dibujador solo revisaba después de cada dibujo (400 de margen) y un tanque usa unas 3500 órdenes. Presupuesto de efectos (200) también en TANK con más de 16.
- Pool de matrices: el agrandado de la 1.28 queda solo para 9..16 tanques; con más de 16 el mod ya usa su pool propio de 8064 (0x80E00000).

Riesgos sin medir: heap con 224 estados de tanque (~4,3 KB cada uno; con 16 había unos 2,4 MB en bloques 0xFF, el mayor de 1 MB); con la lista de dibujo de 64 000 solo se verán unos 16–18 tanques a la vez; 29 actores libres para proyectiles; llamadas nativas del guion con índices ≥ 16 no revisadas. La torreta del compañero que apunta sin disparar (pedido 2) no se cambió.

Pruebas nuevas o cambiadas: `tank_groups` (& 3, menú 224), `tank_spawn` (4 bases, tanque 223), `tank_menu`, `tank_ai_sides`, `tank_banks`, `tank_matrix_pool`, `tank_ally_relations` (16, 17, 224), `tank_script_224`, `dl_guard`, presupuesto de efectos en TANK 224. Pasan 63 grupos.

---
# CONKER 224 1.29 (experimental-war224-v34), versión única

Partida de TANK con 16 en la 1.28: 3 minutos sin cierres (`tank_v33.pkl`, 350 muestras). El usuario sale junto al tanque con su misma bandera (el 8, grupo 0), pero ese tanque gira la torreta hacia él y le dispara, en cualquier momento, y le quita vida. Otros de bandera amarilla no lo atacan.

Medido:
- Bandera: `func_15082A44` (0x150830BC) pone actor+0x68 = mín(equipo, 3) + 1. Los grupos 0, 1 y 2 tienen color propio; del 3 al 7, todos amarillos. Con la bandera de P1 solo está el 8.
- El objetivo de la IA del 8 (recurso+0x11C) nunca fue P1, y ningún tanque tuvo de objetivo a alguien de su grupo (0 de 3872).
- La tabla de relaciones (`conker_native_relations`, reflejada en recurso+0x16C0 para ≤16) tenía 0↔8 en los dos sentidos y los dos canales en unas 70 de 350 muestras. Es la única pareja de aliados marcada (la pasada de cercanos al humano). La torreta dispara a lo que marca esta tabla.
- La sonda DME1 no registra daño a P1 en TANK; el daño al jugador va por otro camino.

Cambios:
- `tank224_ai.c`: `native_tank_pair_allied(row, col)` = TANK con 9..16 tanques, los dos < COUNT, distintos y con el mismo índice & 7.
- `native_relation_write`: entre aliados, una escritura que pone la relación la borra (así también se limpian las marcas viejas y el reflejo retail). `native_relation_query`: entre aliados devuelve 0.
- Prueba nueva `tank_ally_relations`: en TANK 16, una marca vieja 0→8 se borra, 0↔8 queda en 0 (también en el reflejo) y 0→1 sí se marca; RAPTOR, TANK 8 y TANK 17 no cambian. Pasan 59 grupos.

---
# CONKER 224 1.28 (experimental-war224-v33), versión única

Partida de TANK con 16 en la 1.27: ya no hubo cierre al disparar, pero el juego se cerró al rato y el aliado del usuario lo siguió atacando. Memoria del cierre: `crash_v32.bin`/`.mod`; grabación: `tank_v32.pkl` (351 muestras).

Medido:
- Cierre: `func_10004250` recorre la lista del heap y leyó 0x7AE60008. La cabecera del bloque 0x8010F270 tenía datos de matrices. El bloque anterior (datos 0x8010C040, 200 × 64 bytes) es el pool de matrices de `func_15004E80`: 2 búferes de count × 64 bytes, count = cabecera del nivel + 0x1A = 200 en TANK, guardado en 0x800C3E7C; puntero actual en 0x800C3E88 y base en 0x800C3E8C. Cada tanque usa 14 matrices (0x380 bytes): 16 tanques necesitan 224 o más. `func_1502DB84` comprueba el espacio (si no cabe, actor+0x1D4 = 0), pero el camino de una sola matriz de `func_1502DF38` (0x1502E420) no lo hace: escribió la matriz 201 encima de la cabecera siguiente (puntero actual 0x8010F280).
- La lista de dibujo llegó al 95–98 % (60 506 y 62 584 de 63 600 órdenes), sin desbordarse.
- Aliado: los bandos ya eran i & 7, pero los objetivos elegidos antes de corregirlos se conservan: 1↔9 y 2→10 toda la partida; 8→0 los primeros ~12 s.

Cambios:
- `func_15004E80` se reemite en el mod; su entrada FuncEntry se reapunta con `fix_tank_v33_entry.py` (`tank-v33-entry-repair.json`, parte del ejecutable de la reparación de HEIST 1.22). En 0x15004EA8, en TANK con más de 8 tanques: count += (COUNT − 8) × 20 (360 con 16).
- 0x1502E420 (todos los modos): el camino de una matriz rechaza si el pool está lleno (actor+0x1D4 = 0), igual que `func_1502DB84`.
- Entrada de `func_1508C5B8`: además de los bandos, un objetivo (recurso+0x11C) del mismo grupo pasa a −1.
- `finalize_raptor128_v12.py` valida el ejecutable con la reparación nueva. Pruebas: `tank_ai_sides` (con objetivos) y `tank_matrix_pool` (count 360/220/4520; pool lleno rechazado). Pasan 58 grupos.

Pendiente para TANK 224: además de lo de la 1.27, con 224 tanques el pool pediría 4520 matrices (2 × 289 KB); medir el heap antes.

---
# CONKER 224 1.27 (experimental-war224-v32), versión única

Partida de TANK con 16 en la 1.26: el juego se cerró al presionar disparar, y el tanque aliado del usuario lo atacaba. Memoria del cierre: `crash_v31.bin`/`.mod` (scratchpad); grabación de la partida: `tank_v31.pkl` (351 muestras, 180 s).

Medido:
- Cierre: `func_15042D94` (texto del HUD) → `func_15042ECC` → `sprintf` → `strlen` leyendo 0xBC806507. El HUD de TANK (`func_150918EC`, 0x15092000 y 0x15092FD4) muestra la posición con la entrada 8 + posición de la tabla de textos (*(0x800E0BD8)). El juego solo trae del 1.º al 12.º (entradas 9..20); P1 iba 15.º (0x800E0AC0[0] = 15) y la entrada 23 no es texto. Con 16 tanques y puntaje individual las posiciones llegan a 16, y al disparar se recalculan. El marcador (`func_151EA15C`, 0x151EAB88) usa la misma tabla con posición − 1.
- Aliado: el equipo del actor (+0x128) ya era índice & 7, pero la IA guarda su propio bando por participante en recurso+0xE64 (palabras) y solo descarta a los del mismo bando (`func_1508C5B8` y otros). Ahí seguía 0..15: cada tanque i tenía de objetivo (recurso+0x11C) a su aliado i ^ 8 en el 100% de las muestras, porque desde la 1.26 aparece a su lado.

Cambios:
- `tank224_hud.c`: `conker_native_rank_text[225][8]`, textos "13".."224" con los mismos símbolos de ordinal del juego (0xB6 st, 0xB7 nd, 0xB8 rd, 0xB9 th).
- 0x1509201C, 0x15092FF0 (`func_150918EC`) y 0x151EABC0 (`func_151EA15C`): con posición > 12 (o negativa al leerla con signo), el texto sale de esa tabla; hasta 12 sigue el del juego.
- Entrada de `func_1508C5B8` (cada fotograma): en TANK con 9..16 tanques, bando[i] = i & 7 en recurso+0xE64. El puntaje sigue siendo individual (la tabla de equipos 0x800E0C00 no se toca).
- Pruebas nuevas: `tank_ai_sides` (TANK 16 y 9 → i & 7; RAPTOR, TANK 8 y 17 intactos) y `tank_rank_text` (posiciones 13, 15, 16, 21, 200 y 222 → texto propio; 1, 5, 9 y 12 → el del juego). Pasan 57 grupos.

Pendiente para TANK 224: la tabla de posiciones 0x800E0AC0 tiene 16 bytes (después va 0x800E0AD0) y recurso+0xE64 está pensado para 16; hay que trasladarlas antes de subir de 16.

---
# CONKER 224 1.26 (experimental-war224-v31), versión única

Partida de TANK con 16 en la 1.25: el juego se cerró al dispararle a un tanque, y el usuario apareció rodeado de tanques enemigos («la idea es que cada tanque esté en su spot»). Memoria del cierre: `crash_v30.bin`/`.mod` (scratchpad).

Medido en esa memoria:
- Cierre: misma pila que el de WAR 1.2 (`func_1501878C` → `func_15019130` → heap roto). Los dos búferes de la lista de dibujo de TANK (0x8010AE00 y 0x80188430) tienen 24 400 órdenes cada uno, pero el límite de desborde (*(0x800BEBA4)) valía 63 798: `func_15015E80` lo calcula como (búfer2 − búfer1)/8 − 400, suponiendo búferes contiguos, y aquí hay otro bloque entre ellos. La guarda nunca saltaba y las explosiones desbordaron la lista.
- Grupos: los 16 tanques tenían equipos 0..15. En partida 0x800BE616 vale 1, así que `func_151E5F64` toma el camino de la tabla de equipos y el parche de la 1.25 (en el camino sin equipos) nunca se ejecutó.
- Apariciones: los tanques 8..15 estaban todos junto a la base de P1. TANK tiene 20 puntos: cuatro bases de cuatro (0/4/5/6, 1/7/8/9, 2/10/11/12, 3/13/14/15, a 200..1000 entre sí) y cuatro en el medio (16..19).

Cambios:
- Lista de dibujo: TANK con más de 8 tanques reserva 64 000 órdenes, como WAR/HEIST. En todos los modos el límite (0x15015F24) se recorta a las órdenes realmente pedidas (`conker_native_dl_count`, guardado en las dos reservas).
- Grupos: la comprobación de TANK (equipo = índice & 7) pasa a la entrada de `func_151E5F64` (0x151E5F64), antes de elegir camino.
- Apariciones (`war224_spawn.c`, TSP1, `native_tank_mode`): en TANK con más de 8, los tanques 0..7 conservan su punto y fijan el ancla de su grupo (el punto más cercano); el tanque i ≥ 8 va al hueco i>>3 de su grupo: primero los otros puntos a menos de 1200 (xz) y 400 (y) del ancla que no son ancla de otro grupo, y luego un anillo de 19 huecos ×8 (208/416 unidades), nunca encima del líder.

Pruebas: 55 grupos. `tank_groups` añade el camino real (0x800BE616 = 1: 13 → 5 en TANK, 0 en HEIST); nuevo `tank_spawn` (8 líderes en sus puntos; los 8 aliados a menos de 1300 de su líder y sin pisarlo; el aliado de P1 en el punto 4); `war_mode.dl_commands` añade TANK 16 → 64 000 y 8 → 22 400; límite: 24 400 pedidas con búferes separados → 24 000, sin dato → 63 798 (original), 64 000 contiguas → 63 600. No hay validación en partida.
# CONKER 224 1.25 (experimental-war224-v30), versión única

Primer paso de TANK por grupos (decisión del usuario: 8 grupos de aliados, puntaje individual, objetivo 224 tanques). Esta versión prueba los grupos con hasta 16 tanques, el máximo que el guion de TANK ya maneja sin adaptarlo.

Cambios (solo modo 1):
- `func_151E5F64` (equipo de un participante): sin modo de equipos devolvía el índice; en TANK devuelve índice & 7. Con 8 o menos jugadores no cambia nada; con 16, 8 grupos de 2. Los valores de equipo siguen en 0..7, como en el juego original con 8 tanques.
- Menú sin equipos (`func_151E1214`): el máximo de jugadores ($s4, de la tabla 0x800AB74C, 8 en TANK) pasa a 16 en 0x151E1350 y 0x151E1430.

Pruebas: 54 grupos; nuevo `tank_groups` (índices 13, 5 y 200 → 5, 5 y 0 en TANK; 13 en HEIST y WAR; máximo del menú 16 en TANK y 8 en otros). No hay validación en partida: falta ver si los aliados dejan de atacarse y de dañarse.

Pendiente para 224 (ver «TANK: investigación» más abajo): bucles de 16 del guion, máscara de presentes (recurso+0x14), visión por bit (recurso+0x20D8), tablas por participante, contador del menú sin signo (lb → lbu con el caso de 255), apariciones de 224 tanques, lista de dibujo y presupuesto de efectos en el modo 1.
## TANK: decisiones y menú (09-12-2026)

Decisión del usuario: TANK con 8 grupos de aliados y puntaje individual, hasta 224 tanques. Con 8 jugadores el juego original ya usa equipos 0..7 (cada tanque es su equipo), así que equipo = índice % 8 mantiene todos los valores de equipo en 0..7. El marcador por equipos del juego (0x800E0AA0, con 0x800E0AAA justo después) solo tiene sitio para 4: no se activa el modo de equipos (0x800E0B94 queda en 0). `func_151E5F64` (reemitida) es donde cambiar: en el camino sin equipos devuelve el índice; en TANK debe devolver índice & 7.

Menú de TANK (medido en vivo con `menu_watch.py`): usa el contador 0x8008FDA0 (1..7; jugadores = humanos + contador). La pantalla es `func_151E1214` (reemitida): el máximo sale de 0x800AB74C + 4·idx + humanos − 1 (idx a partir del byte por modo en 0x800AB691+modo·10, que para TANK es −8), 8 en TANK; mínimo 2. El contador se lee con `lb` (con signo) en 0x151E1374, 0x151E1394, 0x151E1438 y 0x151E1458: para pasar de 127 hay que leerlo sin signo. En 0x151E1514 hay un `slti s4,16` (camino especial para 16 o más) por revisar. Falta localizar dónde se calcula COUNT al empezar la partida en los modos sin equipos.
## TANK: investigación (09-12-2026, partida de 8 en la 1.23; memoria `tank_v28.bin` en el scratchpad)

Pedido del usuario: TANK con grupos de tanques (eligió 8 equipos y 224 tanques). Medido:
- Modo 1. Cada participante es un tanque (actor tipo 30, estado ~0x1100 bytes). El equipo del actor (+0x128) lo fija `func_15082A44` con `func_151E5F64(índice)`: si *(0x800BE616) y *(0x800E0B94) valen 0, devuelve el índice (todos contra todos); si no, la tabla de equipos (0x800E0C00, movida a `conker_native_teams`). En TANK los dos valen 0: hoy cada tanque es su propio equipo.
- Guion de TANK en 0x80174BE0: cabecera 0x10B8, recurso = guion + 0x2158, código hasta 0x201E (1387 instrucciones; decodificado en `tank_v28.bin.script.json`).
  - Bucles por participante con tope fijo 16: 0x962, 0x16B8, 0x198C y 0x1A66 (otros usan R0x10 = COUNT y ya escalan).
  - Máscara de presentes `recurso+0x14` (0xFF con 8): `op12 L,#1,i` + `op9 L,R0x14,L` en 0x614, 0x16CE, 0x19A2, 0x1A7C, 0x1EFE y 0x1F52. Con más de 32 no cabe.
  - Visión por bit en `recurso+0x20D8` (0xE68 y 0x1296) y prueba de equipo por bit en `recurso+0xE60` (0x154E, dentro de un bucle de 4).
  - Tablas por equipo de 4 entradas (0x1FB8, 0x1FC8, 0x1FD8, 0x1FE8, de 16 bytes): el guion está hecho para 4 equipos como máximo. 8 equipos escribirían sobre la tabla siguiente.
  - Bancos por participante: 0x1C..0x59C (paso 64), 0xDDC, 0xE1C, 0xE64, 0xEB0, 0xEF0, 0xF70, 0x1070, 0x10F0.
- Menú: el índice de descriptor de equipos del modo 1 (0x800AB691+modo*10) no es válido (248): TANK no tiene menú de equipos.
# CONKER 224 1.24 (experimental-war224-v29), versión única

El usuario: la 1.23 «es muchísimo más soportable» (RAPTOR/WAR). Pide armas instantáneas en HEIST y que se investigue TANK (un tanque por equipo; quiere grupos de tanques, varios equipos todos contra todos).

HEIST, medido en la memoria de una partida de 8 (`heist_v21.bin`): el recurso tiene el mismo formato que WAR (+0xEA4 = 8 puntos, ids en +0xEF0, temporizadores en +0x1070, recogibles en 0x800DBEF0/F4), pero los ids son 0x3001..0x3004 y 0x3009..0x300C. `war224_weapons.c` (WWP1) exigía id == 0x3001+i, así que solo habría servido para los 4 primeros. Cambio: vale también en HEIST, y acepta cualquier id 0x30xx, emparejado con el recogible por su byte bajo (en WAR los ids siguen siendo 0x3001+i, sin cambio).

Pruebas: 53 grupos; `war_mode` añade el caso de HEIST (puntos 0x3001 con cuenta atrás y 0x3009 cogido: los dos vuelven) y TANK sin tocar. No hay validación en partida.
# CONKER 224 1.23 (experimental-war224-v28), versión única

Partida HEIST 224 con la 1.22 (60 s medidos): 30 fps casi todo el tiempo, con hasta 1 671 efectos omitidos por fotograma; quedaron dos bajadas breves (18 y 20 fps, 1–2 s) con la lista en 22 000–25 000 órdenes, por otra cosa que no son efectos. El usuario: «Perrrrfecto», y pidió pasar la mejora a WAR y RAPTOR.

Cambio: el presupuesto de efectos (`heist224_draw.c`, HFX1) se repone también en RAPTOR (modo 2) y WAR (9/10) con más de 16 jugadores (`native_fx_mode`). TANK y las partidas pequeñas siguen sin límite.

Pruebas: 53 grupos; `heist_fx_budget` añade que el presupuesto queda en 200 en los modos 0, 2, 9 y 10 con 224 y sin límite en TANK (1) y en WAR con 16. No hay validación en partida.
# CONKER 224 1.22 (experimental-war224-v27), versión única

La carpeta v26 fue un intento descartado: saltaba el dibujo de bots lejanos en `func_1502CCFC`, pero esa función no es la que dibuja a los personajes en partida (0 saltos medidos), y la lista de dibujo seguía disparándose sin nada en pantalla.

Medido en HEIST 224 (1.21/v26):
- Tiempo de CPU real por hilo (GetThreadTimes): el hilo de gráficos del ejecutable al 73 % de un núcleo de media (100 % en las bajadas); el hilo del juego espera en `func_1518E5D8` el 75 % del tiempo. El usuario vio dos núcleos al 100 % en el administrador de tareas. (Lección: muestrear `ntdll` no es lo mismo que estar inactivo; medir con tiempos de hilo.)
- Lista de dibujo real (puntero en 0x800BE9D0): las bajadas coinciden con más de ~17 000 órdenes (hasta 31 000), también sin nada a la vista.
- Comparación de una lista en pico (24 191) con una en calma (6 974): ~1 840 cuadrados de 4 vértices más, cada uno con su luz, textura y color: efectos (una textura con alfa variable 0x64..0xC0 fue 1 177 de ellos). Son objetos de los tipos 27/28/73/74/86 de la tabla de tipos (0x8008B4A8, 101 registros de 52 bytes: +0x08 dibujante, +0x30 marca de límite), con dibujantes `func_1513CBF0` y `func_1513DB00`.
- `func_151674F8` dibuja todas las instancias de objeto: por tipo, recorre su lista (cabezas en 0x800DCE50 + 416·cámara + 4·tipo, siguiente en +8) y llama `tipo->dibujante(gfx, objeto, cámara)`; el bucle de tipos marcados ya descarta objetos si la lista pasa de *(0x800BEBA4) (63 698). Bajar ese límite habría ocultado también armas y otros objetos.

Cambio (`heist224_draw.c`, sonda HFX1; solo modo 0 con más de 16 jugadores): `func_151674F8` se reemite en el mod (auditorías: sus 4 JALR se admiten como llamadas; entrada FuncEntry reapuntada por `fix_heist_v26_entry.py`, `heist-v26-entry-repair.json`, que conserva las reparaciones anteriores). Antes del JALR del bucle marcado (0x151677F8), si el dibujante es de efectos y el presupuesto del fotograma (200, se repone en cada fotograma) está agotado, no se dibuja: gfx no cambia y la lista sigue. Los efectos siguen existiendo y actualizándose.

Pruebas: 53 grupos. `heist_fx_budget`: con presupuesto 0 un efecto se salta (gfx igual, siguiente guardado, contador +1); con 3 se dibuja y queda en 2; otro dibujante no toca el presupuesto. No hay validación en partida. Si no gusta, volver a la 1.21 (v25).
# CONKER 224 1.21 (experimental-war224-v25), versión única

El usuario confirmó que TANK ya funciona (1.20). Pedido: en HEIST, en vez de una fila de `$` (con 50 bolsas desborda la pantalla), un ícono de dinero y «n/50» por equipo.

HUD de HEIST: `func_151E966C` (ya reemitida). Para cada equipo (0x800E0BB0 equipos) dibuja `objetivo` íconos con `func_151E86E4`, 8 px de separación, centrados en el bloque del equipo (0xe4(sp)); el objetivo sale de la copia 0x80087268 (opción 4, escrita por `func_151E2834`), las bolsas de 0x800E0AA0+2·equipo; los primeros van del color del equipo (tabla 0x800ABA90) y desde el índice = bolsas, en gris. Números: igual que el contador de banderas de WAR (`func_151E9D18`): `func_1504332C(r,g,b,a)` y `func_15042D94(x, y_px, 0x80, formato, ...)`, con y = (y del ícono >> 2) + 1.

Cambio (`heist224_hud.c`, sonda HHD1, solo modo 0 y objetivo > 10): en 0x151E999C se dibuja 1 ícono (20 px más a la izquierda) y se guarda bolsas+1 en `conker_native_heist_hud`; 0x151E9A20 mantiene el bucle en 1; en 0x151E9A38 `native_heist_bag_text` escribe «bolsas/objetivo» en el color del equipo, a la derecha del ícono. Con objetivo ≤ 10 queda la fila original.

De paso: el despachador de nativas del guion es `func_1509BE40` (palabra de id: grupo = bits 12..15, índice de tabla grupo-1 en 0x80088498; el siguiente argumento es la subop). `func_1509E3DC` es el grupo 15 (IA: cercanos, nodos...), no el HUD.

Pruebas: 52 grupos. Nuevo `heist_bag_hud`: con objetivo 50 en HEIST queda 1 ícono, la marca guarda bolsas+1 y el bloque se corre 20 px; en RAPTOR y con objetivo 5 no cambia nada. No hay validación en partida (posición y color del texto por ver).
# CONKER 224 1.20 (experimental-war224-v24), versión única

Pedidos del usuario tras la 1.19: el juego se cierra al entrar a TANK; en HEIST hay bots atascados en el medio del mapa y bots que siguen pegándole a un personaje ya muerto (como pasaba en WAR).

TANK (modo 1): cierre al cargar, escritura en N64 0xA0000003 desde código del mod. Memoria guardada con el diálogo abierto (`tank_crash.bin`, vigilante `crash_watch.py`). El código del host en el punto del cierre es `func_151E2834` (inicio de partida, reemitida): si la opción 8 vale 8 (TANK) llena con 8 la tabla de tipo de participante con un bucle de 4 en 4 hasta 0x80087280. El inicio de la tabla se había movido a `conker_native_kind` (memoria del mod, más arriba) pero el final seguía en 0x80087280, así que el bucle subía por la memoria hasta salirse. Cambio: 0x151E2B7C/0x151E2B80 terminan en `conker_native_kind+224`. Se revisaron los demás finales de tablas movidas (roster, teams, results, events): los bucles ya terminaban en `+224`; los que quedan con el final original son bases de otras tablas, no finales de bucle.

HEIST: en la grabación de la 1.19, la acción 8 es combate (objetivo a 128 de mediana; en el 17,1 % de esas muestras el objetivo ya está muerto) y la 6 es caminar (255 unidades por 0,5 s). Los quietos están sobre todo en las acciones 8 y 6 (bot 177 30 s en (-1113,-5719) caminando). `war224_stuck.c` (WSK1) vale ahora también en el modo 0: objetivo muerto → se cambia al instante; combate parado → se bloquea ese objetivo; caminando sin avanzar 240 ticks → suelta su destino.

Pruebas: 51 grupos. Nuevo `tank_kind_fill`: el bucle real llena 224 bytes con 8 y para en el final de la tabla; con la opción 8 distinta de 8 no toca la tabla. `war_stuck` repite los casos en HEIST. No hay validación en partida.

Pendiente: el contador de bolsas (ícono + n/50) en el HUD de HEIST.
## Pendiente tras la 1.19 (09-12-2026)

Partida de la 1.19 (`heist224_v23.pkl`): caídas al vacío 4 en 120 s (1.18: 25); HVR1 4618 rescates, 316 rechazados; quietos 2,2 %; 208/208 bots 16+ con daño.

Pedido del usuario: el HUD de HEIST dibuja un `$` por bolsa del objetivo; con 50 desborda la pantalla. Quiere un ícono de dinero y «n/50» por equipo. Lo encontrado:
- El objetivo es la opción 4 (0x800E0BE4); la leen `func_151E565C` (fin de partida, `lb $v1,4($a2)`) y `func_151E2404` (la copia al registro guardado *(0x80082BBC)+10*modo, byte 5, en 0x800BE2F2: es la configuración guardada).
- Ningún código nativo lee esa opción para el HUD. Lo más probable es que el guion de HEIST la pida con el dispatcher nativo `func_1509E3DC` (subop 16 = opción[arg], 0x1509E558) y dibuje los íconos con llamadas nativas. Tabla de punteros de nativas cerca de 0x80088420..0x80088510 (`func_1509E3DC` en 0x800884D0). Falta saber cómo op25 elige la nativa.
- Siguiente paso propuesto: sonda que cuente llamadas a `func_1509E3DC` por subop y por pc del guion para ubicar el bucle de los íconos.
# CONKER 224 1.19 (experimental-war224-v23), versión única

Partida HEIST 224 con la 1.18 (`heist224_v22.pkl`, 120 s): 4 equipos de 56 en 4 bases distintas; HRL1 107 750 pruebas; 207 de 208 bots 16+ recibieron daño (2331 bajadas de vida, 421 muertes); quietos 3,5 %. Pero 25 caídas al vacío (y < -3000) de bots que caminaban sobre suelo a y≈-17.

Traza por fotograma en vivo (`heist_fall_live.py`, 34 caídas en 90 s): el suelo pasa a -10000 bajo un actor que no se movió, en bordes de hoyos que se repiten: (957,-1612) tres veces, (≈690,-1845) tres veces, (-1218,-1916)/(-1190,-1932), (-1326,-2547)/(-1308,-2522), (≈712,150,2500), (-2732,715)/(-2760,664). La guarda de pasos lo había sujetado en el borde; un paso nulo se ignora y en el fotograma siguiente el suelo guardado ya es el vacío, así que cae.

Cambio (`raptor128_wall_vertical.c`, HVR1, solo HEIST): cada actor guarda un punto seguro con suelo, 48..96 unidades atrás en su camino (posición, techo y descriptores de suelo al inicio del fotograma). Si el suelo nuevo es el vacío y el actor sigue a menos de 300 unidades de ese punto y menos de 400 por debajo, vuelve a él. Contadores HVR1: actualizaciones, rescates, último actor, y antes/después, rechazados.

Pruebas: 50 grupos; `wall_floor_128.v12.heist_void_rescue`: el suelo desaparece bajo un actor quieto en x=1400 y vuelve a 1300; en WAR no cambia; lejos del punto seguro se rechaza. No hay validación en partida.
# CONKER 224 1.18 (experimental-war224-v22), versión única: HEIST 224

Pedido del usuario: HEIST (modo 0, 4 equipos todos contra todos) con 224 jugadores en total repartidos por equipos; comprobar máscaras y que no se pisa código vecino; menú hasta 224; más bolsas de oro; muros contra el vacío.

Cambios (todos con el modo 0 añadido a las rutas que antes eran solo WAR):
- Menú: el descriptor de equipos 0 (4 equipos, tope 8, iconos 0..3) pasa a tope 224 (mod de opciones); `native_raptor_team_limit()` devuelve 224 también en el modo 0; el +10 rápido vale en HEIST. Con 224, 4 equipos de 56.
- Bolsas: en HEIST, si el máximo de la opción 4 es el original 5, sube a 50, y una vez por arranque la opción empieza en al menos 10.
- Guion de HEIST (cabecera 0x10B7, recurso = guion + 0x4418, fijación `heist-script-224.bin`): el bucle de inicio (script+0x70) va hasta COUNT; WSH1 hace sombra de las tablas por jugador de HEIST (0x5DC, 0xE1C, 0x21CC..0x22CC de 64 en 64); adaptador de visión HRL1 (12 sitios `and` + la igualdad, verificando los halfwords de cada sitio).
- Apariciones (HSP1): los 0..15 conservan su punto y fijan la base de su equipo (el más cercano de los puntos 0..3); los 16+ van a puntos a menos de 600 de la base de su equipo y a no más de 1000 por encima, con anillo de 19 huecos.
- Recogidas por identidad, puntajes/muertes en el banco ampliado, marcador, lista de dibujo de 64 000 órdenes y lecturas 0xEB0 (DD68): igual que en WAR.
- Muros: la regla del vacío de WAR (solo bloquear un paso hacia ningún suelo) vale en HEIST, y en HEIST la protección de paredes funciona con 2..16 jugadores también (medido en una partida de 8: actores tipo 1 en el pool del mod, recurso 0x2007 con COUNT).

Sin hacer: armas, objetivo muerto/atascados (WSK1) y preferencia por enemigo visible siguen solo en WAR, porque los números de acción de HEIST no se han medido.

Pruebas: 50 grupos. `heist_mode`: 208 consultas de relación con el guion real, 3 casos de respaldo, tope del bucle (224/100/16/WAR 16), sombras, bases de aparición. `war_scores` con lecturas del modo 0. `wall_floor_128`: HEIST con 8 y 16 protegido, con 1 no; bajada honda permitida y paso/salto al vacío bloqueados en HEIST (y los casos de WAR de la 1.16, que se habían perdido porque la prueba se genera desde `check_native_wall_floor.py`). No hay validación en partida. Grabadora: scratchpad `heist_full_wait.py PID SEG OUT.pkl` (modo 0, HRL1, HSP1, WVD1).
# CONKER 224 1.17 (experimental-war224-v21), versión única

Partida de WAR con la 1.16 (`full224_v20.pkl`): atascados caminando lejos del nodo, 23 intervalos (1.15: 135); tiempo quieto 4,1 %; 0 granadas. Congelados con coordenadas idénticas 20 s o más:
- bots originales 2 (torre), 4 y 5, en la acción 10, una espera que los originales hacen el 80 % del tiempo;
- bot 115, en la acción 10, sin arma en la mano;
- bot 163, que pasó 35 s en combate (acción 8) sin arma en la mano y con objetivo fijo (P1 y el 51). Quedaba fuera de la regla de la 1.15, que solo actuaba con armas de fuego.

El usuario envió una captura de otro Tediz quieto en una esquina. También pidió que el que mata deje de pegarle al que ya murió. Medido: los bots en combate con su objetivo a vida 0 (animación de muerte) son el 28-35 % del combate en los originales 1..15 y el 21 % en los 16+, con rachas de unos 3 s. Es comportamiento del juego original.

Cambios (`war224_stuck.c`, WSK1 versión 2):
- Objetivo muerto: un bot en combate cuyo objetivo tiene vida 0 lo bloquea al instante durante 300 ticks y la IA cambia de objetivo. Vale para todos los bots, también los originales, y nunca para humanos.
- Combate parado con cualquier arma: con armas de fuego que se atribuyen, igual que en la 1.15 (240 ticks sin evento de daño propio). Con el resto (sin arma, cuerpo a cuerpo, cohetes, 0x16), 480 ticks parado con el mismo objetivo sin que este pierda vida.
- La fila guarda la vida del objetivo (`thp`); el contador `dead_blocks` va tras las tablas de bloqueo.

Pruebas: 49 grupos. `war_stuck` añade:
- el bot 80 (cuerpo a cuerpo) queda bloqueado solo con la ventana larga;
- el bot 90 (sin arma), cuyo objetivo pierde vida, se conserva;
- los bots 100 y 5 (original), con objetivo muerto, cambian al momento (2 bloqueos), y ese bloqueo no suma un bloqueo de combate.

No hay validación en partida.
Partida de la 1.17 (`full224_v21.pkl`):
- Combate con el objetivo ya muerto: 0,5 % en los 16+ (1.16: 21 %) y 1,2 % en los originales (1.16: 35 %).
- Combate parado: 26 intervalos (1.16: 60); sin golpes: 7 (1.16: 27). Tiempo quieto: 3,4 % (1.16: 4,1 %).
- Bajadas de vida: 1051 (1.16: 1045). Hay menos eventos de daño (1149) porque ya casi no se golpea a moribundos.
- Siguen congelados más de 20 s: los originales 5 (torre), 6 y 13, y el bot 164.
# CONKER 224 1.16 (experimental-war224-v20), versión única

Segunda partida de la 1.15 (`full224_v19b.pkl`, tramo posterior de la misma partida):
- 1836 eventos de daño (1.14: 1779), así que la bajada de la primera grabación (1235) fue variación entre partidas.
- Combate parado sin golpes: 29 intervalos (1.14: 55).
- Atascados caminando: 135 intervalos, en aumento con el tiempo. Los bots 13 (original), 54 y 35 seguían congelados en las mismas coordenadas exactas durante 120 s ((-633,-13,321), (-680,-13,288)), igual que el 102 en (1680,-6,-3552).

El usuario envió una captura: una ardilla con revólver clavada en el borde de una plataforma de madera, «como modo vegetal».

Causa, leída en vivo: la protección contra el vacío de RAPTOR (v13e, `native_wall_void_step`, WVD1) bloqueaba unos 70 pasos por segundo. El último bloqueado era el bot 54, que pisaba suelo a -13 y quería bajar a un suelo a -1542. La protección trata como pared cualquier bajada de más de 800 unidades: en RAPTOR eso era el borde de la arena, pero el mapa de WAR tiene bajadas reales más hondas desde bordes y plataformas. El bot queda devuelto a su posición en cada fotograma, y ni la IA ni la replanificación de la 1.15 lo sueltan.

Cambio: en modos 9/10, `native_wall_void_step` solo bloquea un paso hacia ningún suelo (-10000); las bajadas a suelo real se permiten, como en el juego original. RAPTOR conserva el límite de 800.

Pruebas: 49 grupos. `wall_floor_128` añade cuatro casos:
- en TOTAL WAR, bajar a -1542 se permite;
- en COLORS, bajar a -900 se permite;
- en WAR, pisar hacia ningún suelo y saltar hacia ningún suelo siguen bloqueados.

En RAPTOR, `void_deep_drop` sigue bloqueado. No hay validación en partida.

Permiso del usuario (09-12-2026): cuando haga falta, se puede cerrar el juego sin preguntar.
# CONKER 224 1.15 (experimental-war224-v19), versión única

Partida de WAR con la 1.14 (`full224_v18.pkl`): sin cierres en los 120 s grabados; en vivo, la lista de dibujo usó como máximo 18 300 de 64 000 órdenes. 1779 eventos de daño, 0 granadas, 5,5 % de tiempo quieto. El usuario: hay bots que siguen disparando a la muralla y algunos que se quedan quietos; son pocos, pero hay que arreglarlos.
- Disparos a la pared: 55 intervalos de 5 s (58 bots) en combate (acción 8), parados y sin ningún evento de daño propio. En todos, REL6 marcaba al objetivo como visto; en 36 era siempre el mismo objetivo. Distancia mediana 379, diferencia de altura mediana 33. Armas: 9 (24), 0x39 (10) y otras cuyos golpes no se atribuyen al tirador. Repartidos por el mapa. La prueba de visión del juego da por visto un objetivo al que las balas no llegan.
- Atascados caminando: 36 intervalos en las acciones 6/7, lejos de su nodo, sobre todo los bots 80 (quieto en (-636,318) aunque su destino cambia) y 27 (en (420,-312)).

Cambios (`war224_stuck.c`, sonda WSK1; solo modos 9/10 con más de 16 jugadores, bots 16..223):
- Golpes por atacante: el gancho DMG1 de `func_1505D024` cuenta los eventos de daño de cada participante (`conker_native_war_hits`).
- Combate: un bot en la acción 8 con un arma cuyos golpes se atribuyen (9, 0x39, 0x23, 0x24) que mantiene el mismo objetivo, no se mueve más de 24 unidades y no causa ningún evento de daño durante 240 ticks tiene ese objetivo bloqueado 360 ticks. Se borran sus bits de visión, y `native_relation_write` rechaza volver a ponerlos mientras dure el bloqueo, así que la IA elige otro objetivo o se mueve.
- Caminando: un bot en las acciones 6/7 que no se mueve más de 24 unidades durante 240 ticks suelta su destino (banco 3 = -1, marca 1). Es el mismo refresco de ruta que usa RAPTOR con las persecuciones atascadas. Hay una espera de 150 ticks tras cada actuación.

Pruebas: 49 grupos. El nuevo `war_stuck` comprueba:
- el bot 40 (uzis, parado, sin golpes, objetivo 41 visible) queda bloqueado contra el 41, y una escritura posterior de visión 40→41 se rechaza, mientras que la 40→42 sí se escribe;
- el bot 50, que acierta, no se toca;
- el bot 60, atascado caminando, pierde su destino;
- el bot 70, que camina, conserva el suyo;
- el bot 80, de cuerpo a cuerpo, queda fuera;
- en RAPTOR no cambia nada.

No hay validación en partida. La grabadora registra WSK1.
Partida de la 1.15 (`full224_v19.pkl`):
- WSK1 bloqueó 115 objetivos y replanificó 45 rutas en 120 s.
- Combate parado sin golpes: 24 intervalos (1.14: 55); combate parado en general: 55 (1.14: 125). Tiempo quieto: 4,4 % (1.14: 5,5 %).
- Atascados caminando: 40 intervalos (1.14: 36), así que la replanificación no los suelta. Vuelve a aparecer el sitio (-632,321) (bot 45; en la 1.14, el bot 80). También (1680,-3552) (bot 102), (-3026,1207) y (-2712,691). Parecen trampas de la geometría; un bot ahí elige destinos nuevos pero no se mueve.
- Daño: 1235 eventos (1.14: 1779). Uzis: 6442 disparos y 1004 golpes (1.14: 8345 y 1594); arma 0x39: 924 y 151 (1.14: 610 y 102). Menos uzis en combate en esta partida. Con 115 bloqueos parece más variación entre partidas que efecto del cambio, pero no está descartado.
# CONKER 224 1.14 (experimental-war224-v18), versión única

Desde la 1.13 hay una sola versión acumulativa con todos los modos (decisión del usuario): `JUGAR CONKER 224.bat` y `JUGAR CONKER WAR 224.bat` abren esta misma carpeta.

Prueba de la 1.13 (09-12-2026):
- RAPTOR con 224 (lectura en vivo, 35 s): no se crea ningún proyectil de los dos constructores y hay 1,3 M consultas de rayo sin punteros malos. El fallo del filtro de proyectiles nunca afectó a RAPTOR.
- WAR con 224 (`full224_v17_unica.pkl`):
  - 1825 eventos de daño (arma 9: 1546, 0x39: 118, más 0x24/0x23 y los auxiliares). Los filtros se instalaron todos (RCD1 9557/9557).
  - Constructor 1 solo con la 0x16 (252 disparos). Ninguna granada al empezar, nadie en las torres, 4,4 % de tiempo quieto.
  - Combate con un enemigo cerca: 52 % (en otra partida de la 1.13, 61 %).
  - En combate, el 76 % de los bots ve a su objetivo con la prueba de visión del juego (canales 0 y 1), y el 24 % no tiene un objetivo vivo. Diferencia de altura mediana: 52. Acierto de las uzis: 18 % (8651 disparos, 1546 golpes). El usuario vio bots disparando a las paredes; falta compararlo con una partida original de 12.
- Cierre en WAR con 224 tras unos minutos (memoria guardada con el diálogo abierto: `crash_v17.bin` y `.mod` en el scratchpad). Pila: `func_15018E88` → `func_151674F8` → … → `func_1515D914` → `func_1515EB84`, leyendo N64 0xFD180017 (0xFD = orden de dibujo «cargar textura»). En la memoria:
  - el primer búfer de la lista de dibujo (0x8011BBC0, 44 000 órdenes = 352 004 bytes) estaba lleno, sin orden de fin;
  - las órdenes siguieron unos 30 936 bytes (≈3870 órdenes) dentro del bloque siguiente del heap, cuya cabecera quedó escrita con órdenes (0x3C03C, 0xFB000000, 0xD8);
  - el segundo búfer acabó en 0x53B98, el 96 %.

  Con todas las armas dañando hay muchos más disparos, impactos y efectos en pantalla. Heap: unos 790 KB libres en el bloque final (0x805EEBAC). Descartado que influyera haber jugado RAPTOR antes: los búferes tenían el tamaño de WAR y el heap no estaba fragmentado.

Cambio: la lista de dibujo de WAR (más de 16 jugadores; 0x15015ECC y 0x15015EFC) pasa de 44 000 a 64 000 órdenes (512 000 bytes por búfer, +320 KB en total), un 33 % sobre el pico medido. RAPTOR y las partidas pequeñas no cambian.

Pruebas: 48 grupos (`war_mode.dl_commands`: 64 000 en modos 9 y 10 con 224, 22 400 en RAPTOR y en WAR con 16; `finalize_raptor128_v12.py` comprueba lo mismo). No hay validación en partida.
# WAR224 1.13 (experimental-war224-v17)

Decisión del usuario tras la partida de la 1.12: «que peleen más», aunque se aparte un poco del original. En la 1.12, con un enemigo a menos de 600 unidades y a la misma altura, los bots 16..223 que seguían caminando (acciones 6/7) lo veían el 76 % de las veces, pero perseguían a otro candidato (mediana 2401). Los originales hacen lo mismo, pero con 224 jugadores esos momentos son mucho más frecuentes: con un enemigo cerca combatían el 54 % de las veces los 16+, frente al 71 % de los originales.

Cambio: `raptor128_target_crowd.c` (`native_candidate_crowd`, que se ejecuta tras cada refresco de fila de candidatos y en WAR ya procesaba ~100 000 filas por partida). En modos 9/10, un candidato enemigo, vivo, a menos de 700 unidades (distancia octagonal) y visto por el bot (REL6 canal 0) recibe peso distancia/4 si es menor que el suyo. Así el enemigo visible más cercano encabeza la lista. La inercia del objetivo actual se sigue aplicando. RAPTOR no cambia. Sonda WNR1 (`conker_native_war_near`): filas, candidatos favorecidos, última fila, último candidato y su distancia.

Pruebas: 48 grupos. El nuevo `war_near_visible` comprueba:
- un enemigo visible a 300 unidades pasa a encabezar la lista con peso 75;
- uno visible a 600 queda con peso 150, detrás del de peso 100;
- no cambia nada si el enemigo no se ve, si está a 900, si es del mismo equipo o en RAPTOR.

Siguen pasando `target_crowd`, `raptor_half_hunt` y `target_inertia`. No hay validación en partida. La grabadora registra WNR1 y CRW1.
Partida de la 1.13 (`full224_v17.pkl`): WNR1 favoreció 15 715 candidatos en 45 794 filas. Con un enemigo a menos de 600 unidades y a la misma altura, los bots 16+ combaten el 61 % de las veces (1.12: 50 %; originales: ~71 %). Los que caminaban con un enemigo cerca bajaron de 719 a 479 muestras. Eventos de daño: 1503 (1.12: 1437). Tiempo quieto: 4,5 % (1.12: 5,2 %). Granadas al empezar: 0.
# WAR224 1.12 (experimental-war224-v16)

Revisión de la IA pedida por el usuario (moverse, dañar, no quedarse quietos ni pegados a una pared), con la partida de la 1.11 (`full224_v15.pkl`; nodos del mapa en `war_nodes.pkl`, 143 nodos de 16 bytes en *(0x800D2350), x/y/z en shorts).
- Bots quietos: 357 intervalos de 5 s (110 bots) sin moverse más de 30 unidades estando vivos, el 7,8 % del tiempo. 123 de esos intervalos eran de los 20 bots que aparecen en lo alto de una torre (y ≈ 1250; (836,-3890) en la base sur y (-1144,3667) en la norte): todos los bots con índice%10 == 1, porque WSP1 reparte a los 16..223 por índice entre los 10 puntos de su lado (`list[index%len]`). Desde la torre se movieron 63..104 unidades en toda la partida (los demás grupos, 2000..4000), casi siempre en las acciones 6/7, intentando ir a otro nodo. El bot 1 (original, clase 0xA4) también aparece ahí en el juego normal. Sin la torre, los quietos bajan al 5,1 %: combate a distancia (acción 8) y la acción 10, sobre todo de los bots originales 3, 4 y 5.
- Movimiento: los bots 16..223 se mueven a 399 u/s de mediana (los 1..15, 316) y pasan parados el 11,7 % del tiempo (los 1..15, el 28 %).
- Daño: lo recibieron los 189 bots 16..223 medidos (sin contar los de la torre). Lo hicieron, por eventos directos, 97 de 189 (sin contar el cuerpo a cuerpo, los cohetes ni el registro 253).
- Combate: con un enemigo a menos de 600 unidades y a la misma altura, los 16..223 siguen caminando a un nodo (acciones 7/6) el 38 % del tiempo, frente al 18 % de los 1..15. La visión por cercanía (VIS1) y el refresco de candidatos (CRF1) sí funcionan en WAR (VIS1: 225 656 filas y 561 297 comprobaciones en la sesión). Causa sin localizar: la grabadora ahora guarda el objetivo de cada bot (VEC6) y la tabla de visión (REL6) para medirlo.

Cambio: WSP1 versión 2. Los participantes 16..223 no reciben puntos de aparición situados más de 1000 unidades por encima del punto más bajo de su lado; si eso no deja ninguno, se usan todos. Los 0..15 conservan su punto original. El campo `high` cuenta los puntos omitidos.

Pruebas: 47 grupos; `war_mode` comprueba que con una torre (y 1250) en la base sur los bots 16..79 aparecen solo en los puntos de -521 y 54, que el bot 1 conserva su punto y que WSP1 cuenta las 64 omisiones. No hay validación en partida.
Partida de la 1.12 (`full224_v16.pkl`, con VEC6 y REL6):
- Torres arregladas: solo el bot 1 (original) aparece arriba. El grupo índice%10 == 1 recorre ~3000 unidades, como los demás. Tiempo quieto: 5,2 % (antes 7,8 %), casi todo combate a distancia (acción 8) y la acción 10 de bots originales.
- Enemigo cercano ignorado: de los bots 16+ que caminan (acciones 6/7) con un enemigo a menos de 600 unidades y a la misma altura, el 76 % lo ve (REL6) pero su objetivo (VEC6) es otro enemigo, a 2401 de mediana. Los originales hacen lo mismo: 81 % lo ven y persiguen a otro, a 1583. La distancia a su objetivo es similar en los dos grupos (mediana 5305 frente a 5772) y cambian de objetivo con frecuencia similar (7,3 y 9,7 veces por minuto). La elección de objetivo es la del juego original. La diferencia que queda: con un enemigo cerca, están en combate el 71 % de las veces los originales y el 54 % los 16+.
# WAR224 1.11 (experimental-war224-v15), sonda

Partida de la 1.10 con 224 (09-12-2026; `full224_v14.pkl` en el scratchpad). El usuario: las uzis dobles ya hacen daño y nadie tira granadas al empezar; algunas armas siguen sin dañar. Primero creyó que era el fusil de asalto, pero la medida en vivo (`p1_fire.py`, 40 s) mostró que el fusil es el arma 0x39 y da 14 golpes, y él lo confirmó.
- Filtro de proyectiles correcto: RCD1 8232 de 8232 aceptados; en vivo, RFP1 instaló 455 filtros en 5 s con 0 punteros malos.
- Eventos de daño por arma del atacante: 9 = 1097, 0x39 = 161, 0x24 = 38, 0x23 = 14. Los cohetes del arma 0x14 son actores auxiliares (224..252; en vivo, todos los auxiliares ocupados tenían un dueño con 0x14) y sus 44 eventos cuentan para el auxiliar. El cuerpo a cuerpo (0x22, 0x21) y el registro 253 golpean por `func_1505C7D8` (369 golpes).
- El arma 0x16 (clase 0x96) no genera ningún evento ni auxiliares, aunque sus portadores están casi siempre en combate (acción 8). `func_1507F640` la anima como arma de fuego (grupo 9 / 0x16 / 0x23). No se sabe si llega a crear proyectiles.
- Granadas: 2 en toda la grabación, fuera del inicio. WIN1 confirma el tope del bucle ampliado.

Cambio: sonda WPN1 (`conker_native_war_weapon_shots`). A la entrada de cada constructor de proyectiles (`func_151C0698`, dueño $a0; `func_151C229C`, dueño = argumento 12 en 0x30($sp)) cuenta los proyectiles por el arma en mano del dueño (0..63; 64 = sin dueño del pool). Así se sabrá si la 0x16 dispara y por qué constructor. No cambia la jugabilidad.

Resultado de la sonda (partida de la 1.11, `full224_v15.pkl`): el constructor 1 solo lo usa el arma 0x16 (135 disparos en 120 s), y el 2 las armas 9 (8811) y 0x39 (511); las 0x23/0x24 no pasan por ninguno de los dos. Los proyectiles de la 0x16 pasan su filtro al mismo rayo (`func_15081690`) que los del 2 y, al chocar, golpean a través del actor de ataque compartido, el registro 253 (`func_1505C7D8` con a1 = 0x19). En las muestras con disparos de la 0x16 el registro 253 golpea 1,43 veces por muestra, frente a 0,19 sin ellos, y sus 165 golpes bajaron vida. La 0x16 hace daño; como los cohetes de la 0x14, el golpe se apunta a otro actor y no al tirador. Con la 1.10 todas las armas de WAR hacen daño. Base del pool en esta partida: 0x81118DB0.
Pruebas: 47 grupos; `war_ray_commit` comprueba que las dos entradas cuentan un disparo de un bot con la 0x16 y uno sin dueño. No hay validación en partida.
# WAR224 1.10 (experimental-war224-v14)

Partida de la 1.9 con 224 (09-12-2026; `full224_v13.pkl` en el scratchpad). El usuario: hay más daño entre unidades, pero algunas armas siguen sin dañar (sus uzis dobles, el arma 9); las ardillas siguen tirando granadas al empezar, y en una partida normal no lo hacen.
- Proyectiles: PJA1 contó 14 450 proyectiles del constructor 2 (`func_151C229C`) y 129 del 1, casi sin fallos de reserva. RCD1: 14 579 instalaciones del filtro, 0 aceptadas, todas rechazadas por rango, con base 0xFFFFFFFF / 0xFFFB7FFF (palabras de máscara, no punteros). Causa: los dos sitios de instalación (0x151C0CC8 y 0x151C26A0) leen de la pila el puntero de los datos del proyectil (constructor 1 en marco+0x48 original, constructor 2 en +0x50) y el tamaño extra del constructor 2 (+0x200). La tubería base los fija con su crecimiento de +16; con 224 el marco crece WIDE=32 más (descriptor de 36 bytes) y esas tres lecturas no se ajustaron. Se leían palabras de la máscara local, así que ningún proyectil instaló su filtro desde la primera versión de 224 (RAPTOR v13p tiene el mismo fallo en su copia). Solo dañaban el cuerpo a cuerpo (0x21/0x22, por la rutina de golpes) y las armas 0x24/0x23. No generaban daño: 9 (uzis dobles, la más usada), 0x16, 0x39, 0x14 y 0x26.
- Granadas: al empezar, 127 bots (96 del equipo 1, 31 del equipo 0; todos 16..223) tiran una granada cada uno, en las acciones 12/13. En el guion de WAR, la acción 13 se elige si `0x55C[bot] != -1` (objetivo de granada) y la 12 si `0x22B8[bot] != 0`. El bucle de inicio del guion (script+0x70, `L-4 < 16`) pone esas tablas por participante a su valor inicial solo para 0..15. Los bancos ampliados de 16..223 se copian de la tabla original antes de que el bucle corra (0 o restos de la partida anterior), así que 0x55C no valía -1. En 0x22B8 (banco sombra de WSH1 sin escrituras), la lectura caía en la memoria del banco siguiente (0x2338 = -1).

Cambios:
- Filtro de proyectiles: las lecturas de los sitios de instalación suman WIDE: constructor 1 lee el puntero en +0x78 (216 tras guardar registros), constructor 2 en +0x80 (224) y el tamaño extra en +0x230 (656).
- `native_prepare_war_script` (sonda WIN1): en modos 9/10, si el guion de WAR (cabecera 0x10BA/0x4DAE/0x4EB0) tiene intactos los bytes del bucle de inicio, su tope pasa de 16 a COUNT (y vuelve a 16 con 16 o menos jugadores), como ya hace RAPTOR con su guion.
- WSH1: 0x21F8 (otra tabla de 16 que el bucle inicia a -1) pasa a banco sombra, para que el bucle ampliado no escriba sobre los bancos de 0x2238. Una tabla sombra sin escrituras para un índice ≥16 lee 0 en vez de la memoria vecina.

Pruebas: 47 grupos. `war_ray_commit` ejecuta los dos sitios reales de instalación (constructor 1 y 2) con el marco de 224 y comprueba que el filtro se instala y responde por bit (actores 0, 1, 80). El nuevo `war_init_loop` usa el guion real (`war-script-224.bin`): el tope pasa a 224 / 100 en WAR, se queda en 16 con 16 jugadores y en RAPTOR, y se rechaza si los bytes cambian. Con el tope ampliado, las 12 escrituras del bucle dejan los 224 participantes con su valor inicial (0x55C = -1, 0x45C = 1, 0x19C = 0...) sin tocar los bancos de 0x2238. WSH1 lee 0 en una tabla sin escrituras. No hay validación en partida.
# WAR224 1.9 (experimental-war224-v13)

Partida de la 1.8 con 224 (07-12-2026). El usuario confirmó que las armas reaparecen al instante. Dijo además que el marcador sigue mal (captura: bandera roja 255, reloj, bandera verde 62503), que algunas ardillas y Tediz no hacen daño y otros sí, que sus balas no hacen daño y que siguen las granadas al empezar. Grabación desde el inicio de la partida: `full224_v12_inicio.pkl` (scratchpad, grabadora `war_full_wait.py`).
- Marcador de banderas: `func_151E9D18` suma por equipo el puntaje de todos los participantes. El bucle avanza su puntero $a0 de 2 en 2 desde el descriptor (`lh $v1,0x46($a0)` en 0x151EA004) y guarda los totales en 0x800E0AA0/2; el equipo sale de `conker_native_teams`, ya ampliada. En la 1.7 se tomó por una lectura solo de P1 y no se cambió.
- Daño por arma: los eventos de daño (`func_1505D024`) solo los generan participantes con las armas 0x24 y 0x23, más los auxiliares 224..226. El arma 9, la más común (569 muestras en mano), y las armas 0x16, 0x39 y 0x14 no generan ninguno. RFP1 (filtro de actores de los proyectiles): 2885 capturas, 0 instalaciones, 0 errores de copia y 939 236 consultas con «puntero malo», que responden «excluido». `native_ray_filter_commit`/`query` solo aceptaban descriptores hasta 0x807FFFDC.
- Granadas: en los primeros ~6 s, 134 bots distintos tiraron exactamente una granada cada uno (103 del equipo 1 y 31 del equipo 0), en las acciones 12/13, con el enemigo más cercano a unas 9600 unidades. Después no tiraron ninguna más. No se sabe si el original hace lo mismo con 12: falta grabar el inicio de una partida de 12.
- Bots quietos: 126 bots distintos estuvieron al menos 5 s sin moverse estando vivos (435 ventanas). Pendiente.

Cambios:
- 0x151EA004: en modos 9/10, la lectura de los participantes ≥16 sale de `conker_native_war_scores` (2i = $a0 − descriptor).
- Filtro de proyectiles: `native_ray_filter_commit` y `native_ray_filter_query` aceptan descriptores hasta 0x817FFFDC (la memoria del mod). Se siguen comprobando la máscara del hueco y la marca P253. Afecta a todos los modos de esta carpeta (RAPTOR estable sigue en la v13p). Es un arreglo tentativo: la sonda dirá si era la causa.
- Sonda RCD1: cada instalación del filtro (llamadas, aceptadas, rechazadas por rango, rechazadas por máscara, última base, tamaño, campo, valor del hueco y palabra de máscara).
- Sonda PJA1: reservas de proyectiles correctas y fallidas en los dos constructores (0x151C0CA8 y 0x151C2680). Si fallan casi todas, el problema es el reservador (sin sitio), no el filtro.

Pruebas: 46 grupos. `war_scores` añade la lectura del marcador (100 y 223 del banco; 5 y RAPTOR del descriptor). El nuevo `war_ray_commit` comprueba que un proyectil en 0x80600000 y otro en 0x81300000 aceptan el descriptor y que la consulta responde por bit (actores 0, 1 y 80). También comprueba que una máscara que no coincide se rechaza y queda anotada en RCD1. No hay validación en partida.

# WAR224 1.8 (experimental-war224-v12)

Partida de la 1.7 con 224 (07-12-2026; `full224_v11.pkl` y `ram224_v11.bin` en el scratchpad). El usuario: siguen las granadas al empezar, el puntaje sigue mal y las armas no se regeneran al instante.
- Puntajes: el banco de la 1.7 funciona. Las muertes de los bots 16..223 están en `conker_native_war_scores` (163 en total) y las sumas por equipo con el banco dan 102/67. Lo que se ve mal en pantalla sale de otro sitio que todavía no se ha localizado. La memoria tras la tabla original sigue con el contenido de las opciones y los equipos, más un 2 en el hueco 20 (escritor sin localizar). Las demás estadísticas de `func_151E5FF4` (registros de 12 bytes en +0x66/+0x6A/+0x6E/+0x70) solo se cuentan para humanos (índice < 0x8008FD90).
- Armas: un punto cogido queda oculto con una cuenta atrás positiva en 0x1070 (16, 230, 78, 218, 206, 98 en los puntos 0, 3, 5, 7, 12, 17). WWP1 solo reponía los puntos con -1 y solo los 16 primeros.

Cambios:
- `war224_weapons.c` (WWP1): repone cualquier punto con temporizador distinto de 0, en todos los puntos del mapa (resource+0xEA4, 25). Espera si el recogible aún tiene un toque pendiente (+0x80 distinto de 0).

Pruebas: 45 grupos. `war_mode` añade el caso de la cuenta atrás de 230 en el punto 19, que se repone, y el de 78 con toque pendiente, que espera. No hay validación en partida.

# WAR224 1.7 (experimental-war224-v11)

Partida de la 1.6 con 224 (07-12-2026; grabación de 90 s `full224_v10.pkl` en el scratchpad, `war_full_report.py`):
- Clases: los bots 16..223 tienen arma de clase el 100 % del tiempo (WCL1: 614 asignaciones). Hubo 471 bajadas de vida en 16..223 (83 en la 1.5).
- Golpes: `func_1505C7D8` solo la usan las armas cuerpo a cuerpo 0x22 y 0x21 (857 y 65 entradas). Las de fuego (9, 0x24, 0x23, 0x39, 0x14, 0x16) usan proyectiles: registro 253 y auxiliares con el dueño en +0x124 = índice+1. P1 tuvo el arma 9 en la mano de 45 a 72 s: ninguna entrada en la rutina de golpes y ningún proyectil propio. Al morir perdió la clase (como en el original: hay que volver a tocar un recogible). Falta saber con qué tecla dispara el usuario.
- Puntajes enormes, causa: el descriptor de la partida está en 0x800E0AF0 y sus puntajes de muertes en +0x46+2i (16 huecos, 0x800E0B36). `func_151E565C` suma los puntajes de los 224 por equipo, y del hueco 16 en adelante lee las opciones (0x800E0BE0) y la tabla de equipos como si fueran puntajes. La escritura de una muerte (`func_151E5FF4`, 0x151E622C, tope 9999) para un asesino ≥16 sumaba 1 encima de esas tablas. Las muertes (0x800E0AD0+2i, 16 huecos; la escritura de 0x1507CE1C ya está limitada a <16) se leían para ≥16 desde el propio descriptor.

Cambios:
- `conker_native_war_scores` (u16[448]: puntajes 0..223 y muertes 224..447). En modos 9/10, cada acceso con índice ≥16 cambia el registro base para apuntar al banco: 6 lecturas y 1 escritura de puntajes (0x151E573C, 0x151E5908, 0x151E596C, 0x151E5AB8, 0x151E6200 con su escritura en 0x151E622C, 0x151EAC48) y 3 de muertes (0x151E592C, 0x151E5990, 0x151EAA00). Se borra junto con las tablas originales al empezar la partida (0x151E2954).

Pruebas: 45 grupos. El nuevo `war_scores` comprueba que la lectura del puntaje del 100 y del 223 en WAR sale del banco (7), y que la del 5 y la de RAPTOR leen el descriptor (0x123). Comprueba lo mismo con las muertes (3 / 0x55) y que el banco queda a cero tras el borrado de inicio de partida. No hay validación en partida.

# WAR224 1.6 (experimental-war224-v10)

Partida de la 1.5 con 224 (01-12-2026; grabación `rec224_v9.pkl`, memoria `ram224_v9.bin` en el scratchpad):
- La visión del guion de WAR funciona (WRL1: 284 863 pruebas, 223 564 con resultado corregido). Los bots 16..223 entran en combate (acción 8 en el 69 % de las muestras, antes el 3 %).
- Pero 199-203 de los 208 bots 16..223 siguen sin punto ni arma de clase. El guion de WAR nunca asigna el punto (solo lo lee). El punto llega al tocar el recogible, y PUI1 contó 3 recogidas en toda la partida. Solo atacan los bots 1..15 (el usuario lo confirmó).
- Daño: hubo bajadas de vida en 92 bots, 83 de ellos de 16..223. En DMG1 el primer argumento de `func_1505B9C4` es una estructura global, no el atacante. Prueba de 15 s disparando de cerca con el arma 9 en la mano: 0 eventos de daño, 0 proyectiles, y ningún Tediz a menos de 115 perdió vida. El bucle de golpes `func_1505C7D8` ya recorre 254 registros (el 0x1A original ya estaba parcheado a 0xFE).

Cambios:
- `war224_class.c` (WCL1): cada fotograma, en modos 9/10 con más de 16 jugadores, un participante 16..223 sin punto recibe el punto i%7 de la base de su equipo. Bases medidas con 12: equipo 0 en 11..18 y equipo 1 en 0..10. Las mismas siete clases en las dos bases: puntos 12,13,15,16,17,18,11 / 0,1,3,4,5,6,10. La base de cada equipo se aprende de los participantes 0..15; por defecto, equipo 0 en 11..18. También pone la marca de recogida (banco 0x5C) a 1. El gestor da el arma 0x1174[punto].
- Sonda ATK1/ATH1: anillos de las entradas de `func_1505C7D8` (bucle de golpes: atacante, a1..a3) y de sus llamadas a `func_1505C1E4` (atacante, víctima).
- Sonda ATK2: contadores de cada etapa del bucle de golpes, para todos los atacantes y para P1 aparte: candidato, registro vivo y distinto de uno mismo, vida > 0, sin +0x125, dentro de la forma del ataque, golpe.
- Grabadora externa `war_full.py` (scratchpad) con informe `war_full_report.py`. Graba cada 0,5 s actores, estados, recurso, bloque de eventos EV64, la zona del HUD en la pila (puntajes) y todas las sondas. El informe cubre la IA, los bots quietos, las armas, las etapas del daño, las granadas (quién, cuándo, con qué arma y en qué acción) y los campos de puntaje que cambian.

Pruebas: 44 grupos. El nuevo `war_classes` comprueba que con el equipo 0 en el punto 12 los bots 20/26 del equipo 0 reciben puntos de 11..18 y los 130/223 del equipo 1 reciben puntos de 0..10. Un bot que ya tiene punto lo conserva. Con el equipo 0 en el punto 5, las bases se invierten. RAPTOR y 16 jugadores no cambian. El escaneo de `func_1505C7D8` admite las escrituras de ATK2. No hay validación en partida.

# WAR224 1.5 (experimental-war224-v9)

Partida de la 1.4 con 224 (01-12-2026; memoria en el scratchpad `ram224_v8.bin`, grabación de 59 s `rec224_v8.pkl`). El usuario vio: solo él usa armas, los bots dan vueltas por el medio, no puede dañar a los bots (tampoco a veces con 12), las ardillas tiran granadas al empezar y hay bots quietos. Medido:
- Las tablas de armas del mapa ya no se borran (0x1174 está lleno): el arreglo de la 1.4 funciona. Los bots 1..15 tienen arma de clase y siguen la lógica normal (acciones 6, 7, 10, 3 y 1). De los bots 16..223, 202 tienen el punto de arma (banco 26) a -1 y no tienen arma de clase. Además, el 97 % de sus muestras están en la acción 7 (caminar a un nodo: 106, 50, 17, 49) con un enemigo a unos 144 unidades (mediana). Solo 25 bots llegaron a la acción 8 (combate).
- Guion de WAR decodificado (cabecera 0x10BA, recurso = guion + 0x4EB0; en esta partida el guion estaba en 0x801232F0; decodificador `war_script_decode.py` del scratchpad). La visión del bot actual está en `resource+0x21B4` (dos canales de 16 bits, rellenada por la llamada nativa 5). El guion la prueba con `and palabra,(1<<objetivo)` o `(0x10000<<objetivo)` en 9 sitios, más un `palabra == 0`. Con objetivos ≥16 prueba el canal equivocado y con ≥32 da la vuelta, así que los bots no ven a sus enemigos. Es el mismo problema que tuvo RAPTOR con 0x208C.
- Daño: el jugador llevó el arma 0x39 en la mano 54 de 58 s, tuvo 49 enemigos a menos de 250 unidades y a ninguno le bajó la vida. Otros bots sí recibieron daño (63). `func_1505C1E4` (no reemitida) devuelve una máscara de golpeados `1<<((i-1)&31)` de 32 bits. Falta saber dónde se pierden los golpes del jugador.
- Al tomar un punto, el gestor guarda el punto y la marca 1 en tablas de 16 (0x1508E584 `0xEB0+4p` y 0x1508E594 `0x5C+4p`).

Cambios:
- `war224_relations.c` (WRL1): en modos 9/10 con más de 16 jugadores, `native_script_relation_test` atiende los 10 sitios del guion de WAR (comprobando los 8 bytes de cada instrucción) con la tabla de relaciones de 224 filas, como el adaptador de RAPTOR.
- En 0x1508E584/0x1508E594, en modos 9/10, los participantes 16..223 guardan en el banco 26 y en el banco de marcas de 224.
- Sonda DMG1: anillos con las últimas 64 llamadas a `func_1505D024` (evento de daño) y `func_1505B9C4` (aplicar daño).
- Conserva las sondas WGV1/WGV2.

Pruebas: 43 grupos. El nuevo `war_relations` comprueba el banco 0xFF0 en WAR y en RAPTOR (los ceros ya no caen sobre 0x1174). También ejecuta 160 consultas con el guion real (`war-script-224.bin`): fila 100 / columna 200, 5/10, 200/40 y 17/3, cada una en los dos canales y con la igualdad. Comprueba además 4 casos que deben devolver el resultado original: sitio desconocido, RAPTOR, 16 jugadores y bytes cambiados. No hay validación en partida. Lector: scratchpad `war15_probe.py PID`.

# WAR224 1.4 (experimental-war224-v8)

Medido con la 1.3e (30-11-2026, `give_probe2.py` y `war_banks.py` en el scratchpad):
- Con 12, el arma de clase la da el gestor de armas `func_1508DC24` llamando a `func_15080620(i,1,arma)` (por ejemplo, el jugador 9 recibe 0x21 y el 4 recibe 0x14). El arma sale de `resource+0xFF0+4i` (arma forzada; 0 = ninguna). Si es 0, sale de `0x1174[0xEB0[i]]`, el arma del punto que tomó ese jugador.
- Con 224, las tablas del mapa 0x1174 (arma por punto), 0x11F4 y 0x1274 estaban **en cero** (con 12 estaban llenas). El gestor llamó 639 veces a dar arma con arma 0, y 221 de 224 jugadores tenían estado+0x75 = 0.
- Causa: al morir un jugador, el juego borra su arma forzada (`sw $zero,0xFF0($t2)` en 0x1508AB2C). La tabla 0xFF0 tiene 32 huecos, así que con 224 las muertes de los jugadores 32..223 escribían ceros sobre 0x1070..0x136C (temporizadores y tablas de armas de los puntos). El banco ampliado de 0xFF0 (`native_kind_bank`) solo se activaba en RAPTOR.
- Además, el gestor lee `0xEB0+4i` (16 huecos) directamente en 0x1508DD68. Para i ≥ 16 leía los ids de los puntos (0x3001..) y no el punto del jugador.

Cambios:
- `native_kind_bank` usa `native_raptor_team_limit()`, así que el banco de 224 de 0xFF0 también vale en WAR (los huecos 0..31 se siguen copiando a la tabla original).
- En 0x1508DD68, en modos 9/10, los participantes 16..223 leen el banco ampliado 26 (0xEB0) de `conker_native_word_banks`.
- Conserva las sondas WGV1/WGV2 de la 1.3d/1.3e.

Pruebas: 42 grupos (no se añadió un grupo nuevo para esto). Comprobación en partida pendiente: `war_banks.py PID` (0x1174 debe seguir lleno con 224) y `give_probe2.py PID` (armas distintas de 0). Pendientes también: puntajes enormes (quizá venían del mismo pisotón) y jugadores que no reciben daño con 12.

# WAR224 1.3e (experimental-war224-v7), sonda de diagnóstico

La 1.3d (war224-v6) se jugó con 12 (30-11-2026). Todos los participantes menos uno tenían arma de clase en estado+0x75 (0xA1, 0xA3, 0x94, 0xB9, 0x89). Sin embargo, la sonda WGV1 contó 0 llamadas en los dos sitios del guion (0x150988E8 y 0x15098904), así que el arma de clase de WAR no viene de ahí. Las escrituras de estado+0x75 en el código: `func_15080620` (con bit 0x80), `func_15080500` (recogida, solo en el exe), `func_1506045C` (cambio de arma), `func_150ED748` (solo 0 o 0x1F), `func_150B963C` (1) y `func_15156190`. El usuario también vio en 12 algunos jugadores que no reciben daño (pendiente).

Cambio: la sonda WGV2 guarda, a la entrada de `func_15080620` y de `func_1506045C`, un anillo con las últimas 64 llamadas {$ra del llamador, a0, a1, a2} (`conker_native_war_give_ring` y `conker_native_war_switch_ring`). Lector: scratchpad `give_probe2.py PID`. Sirve para comparar 12 y 224. No cambia la jugabilidad. 42 grupos.

# WAR224 1.3 (experimental-war224-v5)

Parte de la 1.2 (war224-v3). La carpeta war224-v4 (espera de 2 s antes de regenerar armas) se descartó: el usuario confirmó que no era la causa.

Medido con `pickup_watch.py` (scratchpad, solo lectura, cada 50 ms) mientras el usuario recogía armas en WAR con 224:
- Al recoger, el recogible anota en +0x80 la identidad del que lo tocó (actor+0x3B); el gestor de armas (`func_1508DC24`, 0x1508E480) la lee, la borra y usa identidad-1 como número de participante. Las identidades de los participantes 16..223 en WAR empiezan en 29 (el mapa reserva 17..28): por ejemplo, 134, 128, 139 y 137 tocaron armas y el gestor se las daba a los participantes 133, 127, 138 y 136. Ningún bot recibía su arma (de ahí los círculos y que las ardillas solo tiren su granada inicial).
- La recogida del jugador 1 (identidad 1) se procesa bien (consumida, temporizador -1, recogible oculto), pero su estado+0x75 sigue a 0. Sin explicar todavía.

Cambio: `native_raptor_pickup_participant`, en modos 9/10 con más de 16 jugadores, busca el participante cuya identidad (actor+0x3B, con actor+0x127 == índice) coincide y devuelve índice+1; si no hay, devuelve la identidad original. RAPTOR conserva su versión filtrada por punto/tipo.

Pruebas: 42 grupos (`war_mode.pickup_identity`: identidad 134 del participante 121 → 122; identidad 1 → 1; identidad sin participante → la misma; RAPTOR sin cambios). No hay validación en partida. Siguen sin causa los puntajes enormes y el arma del jugador.

Teclas del perfil de teclado (`native-test/controls.json`): A = Espacio, B = Shift izquierdo, Z = Q, L = E, R = R, C = flechas, cruceta = I/J/K/L, Start = Enter, movimiento WASD.
# WAR224 1.2 (experimental-war224-v3)

WAR 1.1 se cerró en partida (TOTAL WAR, 224) y los puntajes enormes siguieron. El usuario vio que los bots avanzaban un poco y luego se quedaban quietos. Pila: `func_1501878C` → `func_15019130` → código del heap (0x1000xxxx recompilado, rva 0x1ADE63) leyendo N64 0xF1000008. El heap del juego caído estaba roto en el nodo 0x80162614 (enlace atrás 0xF1000000), y la zona contenía órdenes de dibujo del N64 (0xE4 rectángulo con textura, 0xFB color de entorno, 0xE7, 0xF1, 0xE1). Los dos nodos anteriores, 0x8010ADF4 y 0x80136A04 (0x2BC04 bytes cada uno), son los búferes de la lista de dibujo (punteros en 0x800BE9C8/0x800BE9CC). La lista del segundo se desbordó sobre el bloque siguiente.

`func_15015E80` reserva los dos búferes con count*8 bytes, count = cabecera del nivel (`*(0x800B0DF0)+0x1C`, o 0x1F40 si es 0) + 400; en WAR unas 22 400 órdenes. Con 224 ardillas y Tediz no basta.

Cambio: `func_15015E80` se re-emite en el mod (función nueva en `audit_raptor128_signed.py` y en `g['starts']`; entrada FuncEntry reapuntada por `fix_war224_v12_entry.py`, `war224-v12-entry-repair.json`). Antes de cada reserva (0x15015ECC y 0x15015EFC), en modos 9/10 con más de 16 jugadores, count = 44 000 (352 000 bytes por búfer). RAPTOR y las partidas pequeñas no cambian.

Probablemente el desbordamiento también rompía datos de la IA (bots quietos) y quizá los puntajes; si los puntajes siguen, hay que buscar su origen aparte.

Pruebas: 42 grupos (`war_mode.dl_commands`: 44 000 en modos 9 y 10 con 224, 22 400 en RAPTOR y en WAR con 16). No hay validación en partida.

# WAR224 1.1 (experimental-war224-v2)

Primera partida de WAR 1.0 (TOTAL WAR = modo 9, 224 jugadores, 112/112, todos vivos; sin cierres). El usuario vio: puntajes enormes (263 y 26979), ardillas y Tediz apareciendo juntos, armas que no reaparecen al instante, IA en círculos y bots chocándose sin atacar, y su arma recogida que no se podía usar. Medido en vivo (`war_probe.py`):
- WSH1 había creado bancos sombra también para tablas del mapa de 25 entradas (resource+0xEA4 = 25): puntos de arma 0xEF0, 0x1174, 0x11F4, 0x1274, marcadores 0x14F4 y 0x2480. El guion actualizaba esas entradas en la sombra y el motor seguía viendo las viejas. Las tablas por jugador de verdad (índice hasta 223) son 0x5DC y los nueve bancos de 64 bytes 0x2238..0x23B8.
- Puntos de aparición de WAR: 20 (0x800D2128), una base en z < 0 y otra en z > 0. Los 224 estaban en la base sur: los bots 16..223 copian las filas de aparición de los participantes 0..15, que con 224 son todos del mismo equipo.
- Armas de WAR: 16 puntos con ids 0x3001+i en resource+0xEF0 y temporizador en resource+0x1070 (0 = disponible, 0xFFFFFFFF = cogida). Recogible oculto: +0x6E = 1, escala 0, estado+4 = 0; disponible: +0x6E = 0, escala, estado+4 = 2.
- 204 de los 224 bots estaban en la acción 7, probablemente buscando arma, lo que encaja con los círculos y los «besos».

Cambios:
- `war224_vm_shadow.c`: la sombra solo cubre 0x5DC y 0x2238..0x23B8 (`native_war_shadow_offset`).
- `war224_spawn.c` (WSP1): en modos 9/10, en cada aparición, los participantes 0..15 conservan su punto y fijan el lado (z < 0 o z > 0) de su equipo; los 16..223 van a un punto del lado de su equipo (o del lado contrario al otro equipo), por índice, en un anillo hexagonal de 19 huecos (26/52 unidades). Se engancha al principio de `native_space_raptor_spawn` (0x1508548C).
- `war224_weapons.c` (WWP1): cada fotograma, un punto de arma de WAR cogido (temporizador -1) vuelve a estar disponible como en RAPTOR: escala desde su estado+12, estado+4 = 2, +0x6E = 0, temporizador 0. No toca los objetos de bonificación (tipos 0x8004..).

Sin resolver: los puntajes enormes. El HUD los toma de la pila del hilo principal (26979 y 263 en 0x8003142C) y su origen todavía no está localizado; puede ser un efecto de la corrupción de la 1.0. Se mirará en la próxima partida.

Pruebas: 42 grupos (`war_mode` amplía: lista blanca de la sombra, aparición por equipo con el lado registrado, arma cogida que reaparece sin tocar la bonificación). No hay validación en partida.

# WAR224 1.0 (experimental-war224-v1)

El 27-11-2026 el usuario dio RAPTOR 224 (v13p) por estable y pidió lo mismo para WAR: 224 jugadores sin estorbar a RAPTOR. Esta carpeta parte de la v13p (que queda intacta; `JUGAR CONKER 224.bat` sigue abriéndola). Se abre con `JUGAR CONKER WAR 224.bat`.

WAR tiene dos variantes en el menú: TOTAL WAR y COLORS, modos 9 y 10 (`*(0x8008FDD4)+0x42`; HEIST es 0, RAPTOR 2). Ambas usan 2 equipos (ardillas y Tediz) y el descriptor de menú de equipos 3 (0x800AB734: `[2,0,12,8,0,4,2,0,4,5,-1,-1]`, índice por modo en 0x800AB691+modo*10), con tope de 12. RAPTOR usa el descriptor 4 (0x800AB740). SET-UP de WAR: vidas, reloj, radar, Ai (sin SCORE).

Cambios:
- Mod de opciones: si el descriptor 3 es el original (2 equipos, tope 12, iconos 4/5), su tope pasa a 224.
- Menú: el +10 rápido (0x151E1A50) también en modos 9/10.
- `native_raptor_team_limit()` (tope de equipo del menú, filas de aparición, paredes, separación al aparecer) devuelve 224 en los modos 2, 9 y 10. Todas las rutas propias del guion y del mapa de RAPTOR (bancos del guion 0x1EE4/0x2110../0x2518/0x20D0/0xFF0, enrutado de apariciones 0x2430/0x2450, armas instantáneas, rutas de armas, recogidas, relaciones) pasan a `native_raptor_mode_limit()`, que solo vale 224 en RAPTOR. La media caza de raptors también exige RAPTOR.
- Reparto: RAPTOR sigue 80/20 (179/45); WAR 50/50 (112/112).
- Vidas INFINITE (INF1) también en modos 9/10.
- `war224_vm_shadow.c` (WSH1): en modos 9/10, las escrituras de la VM del guion con índice 16..223 en una dirección que no cubre ningún banco ampliado van a un banco sombra por dirección (hasta 48), y las lecturas de esa dirección e índice salen de ahí. Evita que los bots 16..223 escriban más allá de las tablas de 16 del guion de WAR, que aún no está mapeado. WSH1 registra las direcciones usadas y su índice máximo para mapear el guion de WAR.

Sin hacer en 1.0 (falta medirlo en partida): separación al aparecer de WAR (la de RAPTOR exige los tipos de personaje 1/31 y rechaza los de WAR), armas instantáneas en WAR (las de RAPTOR dependen de los puntos de arma 0x3006+i de su guion), objetivos de COLORS, IA propia de WAR. Sonda en el scratchpad: `war_probe.py PID` (modo, equipos, WSH1, lista de recogibles del motor 0x800DBEF0/0x800DBEF4).

Pruebas: 42 grupos (nuevo `war_mode`: límites por modo 0/2/9/10/8, reparto 112/112 y 50/50, RAPTOR 179/45, banco sombra solo en WAR e índice ≥16). No hay validación en partida.

# RAPTOR224 experimental v13p

La v13o se cerró justo al llegar a 100 puntos con SCORE en 100, o sea al terminar la partida, cuando el menú carga los textos de la pantalla de resultados. La pila (`func_1501878C` → `func_151E51EC`, marco del menú → `func_151E6964`, recarga de textos → liberación del heap en 0x10004074) es la misma del segundo cierre de la v13k.

Causa, vista en la memoria del juego caído: `func_151E6964` libera los textos anteriores (`*(0x800E0BD4)`; si `*(0x8008FDD8)`, también ese, `*(0x800E0B88)` y `*(0x800E0BD8)`). Después de una partida, 0x800E0BD4 = 0x80281580 quedaba 0xC0 bytes dentro de un bloque vivo de 0x120 (heap reutilizado), su cabecera falsa tenía 0xFFFF64FF y la liberación leyó 0xFFFF6507. 0x800E0B88 también estaba caducado. Es el mismo tipo de fallo original que el del audio: punteros que el juego no borra. Con 16 jugadores caían sobre un bloque equivalente; con 224, no.

Cambio: `raptor224_menu_heap_guard.c` (MHG1, una vez por fotograma en el retorno de `func_1501BBB8`; un primer intento con gancho a la entrada de `func_151E6964` se cerró a los 3 s de arrancar, porque esa función se ejecuta al iniciar). Cada puntero tiene que ser un bloque vivo del heap: nodo = ptr-12, tipo distinto de 0, next == nodo+12+tamaño, y los vecinos enlazan de vuelta (o es la cabeza 0x800380B4). Si 0x800E0BD4 no lo es, se pone a 0 en vez de liberarlo. Si falla alguno del segundo grupo, se pone 0x8008FDD8 a 0 y ese grupo no se libera (una fuga pequeña).

Pruebas: 41 grupos (nuevo `menu_heap_guard`: bloques reales se conservan; el puntero a mitad de bloque, con la cabecera del cierre, se descarta; un puntero malo del segundo grupo lo salta). No hay validación en partida.

# RAPTOR224 experimental v13o

En la v13n el SCORE elegible funcionó (opción 18 = 5 en memoria, partida a 500). El usuario vio que, avanzada la partida, cavernícolas y raptors dejaban de reaparecer. Causa: la opción de los muñecos azules (opción 2, `0x800E0BE2`, 1..5, por defecto 3) es el número de **vidas**. Al empezar la partida `func_151E2834` la copia a `0x80087260` y `func_1507D4F8` la escribe en el byte 8 del registro de 28 bytes de cada participante (`func_15085710` campo 2; el juego fuerza 6 si `0x8008FDBC & 1`). Con 100 puntos casi nadie gastaba sus vidas; con 500, sí.

Cambios (sobre la v13n):
- Mod de opciones: en RAPTOR la opción 2 admite un sexto valor (máximo `0x8008FE86` = 6) y empieza en 6 una vez por arranque.
- Pantalla de opciones (`func_151E3344`, ya re-emitida): en RAPTOR, opción 2 con valor 6 salta a la impresión "%s" original de 0x151E3B50, que usa la entrada 0xB4 de la tabla de textos del menú: **INFINITE**.
- `raptor224_infinite_lives.c` (INF1): en cada fotograma de una partida RAPTOR de más de 16 con opción 2 = 6, rellena a 6 el byte de vidas (`conker_native_event_block + 12 + 28*fila`) de todos los participantes.

Pruebas: 40 grupos (nuevo `infinite_lives`; `raptor_score_display` comprueba que 6 → INFINITE y 5 → número; el grupo numérico comprueba máximo 6 y arranque en 6). No hay validación en partida.

Nota: el cierre de la v13m en el menú (hilo del ejecutable, escritura en 0xCCDD2212) sigue sin causa; `audio_log.py` (scratchpad) registra el reproductor de audio en segundo plano.

# RAPTOR224 experimental v13n

El usuario jugó la v13m y la partida pasó de 100 (objetivo 500 funcionando). Pidió poder elegir el puntaje de 100 en 100 hasta 500. La opción SCORE ya existe en la pantalla de opciones de RAPTOR (icono SCORE, junto a jugadores, reloj, radar y Ai); el mod de GPT la forzaba a 100 en cada fotograma.

Cambios (sobre la v13m):
- Mod de opciones (`build_native_numeric_options.py` → `numeric_options64/src/config.c`): en RAPTOR el máximo de la opción 18 pasa a 5 y el mínimo a 1 (`0x8008FE96`=5, `0x8008FE7E`=1). Si el valor está fuera de 1..5 (el 100 antiguo o el 40 original), empieza en 1. Ya no se fuerza en cada fotograma.
- Pantalla de opciones: `func_151E3344` se re-emite en el mod (en `audit_raptor128_signed.py` como función nueva por sus tablas de saltos, y en `g['starts']`). En su bucle de dibujo `$s0` es el número de opción y `$s1` su valor; al inicio de 0x151E3A78, en RAPTOR (modo 2) y opción 18, `$s1` = valor×100 (solo usa `$at`). La pantalla muestra 100..500. Su entrada FuncEntry era un salto corto: `fix_raptor224_v13n_entry.py` la reapunta al cuerpo (3 bytes, `raptor224-v13n-entry-repair.json`).
- Final de partida (`func_151E565C`, 0x151E5BD4): en RAPTOR, si el objetivo está en 1..5 se compara contra objetivo×100. Otros valores (100 antiguo) quedan igual.

Descartado: dibujar el número con un formato propio. SCORE usa el camino especial del tipo -56 (formato `#`), sin formato reutilizable.

Pruebas: 39 grupos (`raptor_goal500`: 1/3/5 → 100/300/500, otro modo 3 → 3, 100 → 100, 6 → 6; `raptor_score_display`: 1 → 100, 4 → 400, otro modo → 4, opción 17 → 4; el grupo numérico comprueba máximo 5, mínimo 1 y arranque en 1). No hay validación en partida.

# RAPTOR224 experimental v13m

Objetivo de 500 puntos, hecho bien. Parte de la v13j (estable) y NO lleva el cambio fallido de la v13k/v13l (`func_1509E3DC`). La sonda GOL1 de la v13l midió 0 lecturas de opciones por esa función: la partida no la usa. Las notas de GPT (objetivo 100) solo escribían los bytes `0x8008FE96` (máximo) y `0x800E0BF2` (opción 18).

El final de partida está en `func_151E565C`, ya re-emitida en el mod porque lee COUNT. Según el modo (`*(0x8008FDD4)+0x42`), elige el objetivo entre las opciones; para RAPTOR es `lb $v1,0x12($a2)` (opción 18, en el hueco de retardo de 0x151E5BB4). En 0x151E5BD4 compara la puntuación de cada equipo (`slt score,v1`) y marca ganador (0x800E0AAA). El parche, al inicio de 0x151E5BD4: si v1 == 100, COUNT > 16 y modo == 2, v1 = 500. Usa $at y $t1, que se recarga justo después. El ejecutable no cambia.

Descartado por el camino: 0x800DCD1C pasaba de 40 a 100 al entrar en partida, pero es un parámetro de iluminación (órdenes 0xDB de `func_1515D6D0`), no el objetivo.

Pruebas: 38 grupos (`raptor_goal500`: 100/224/RAPTOR → 500; 100 con 16 → 100; 40 → 40; otro modo → 100; 127 → 127). No hay validación en partida.

# RAPTOR224 experimental v13j

El 26-11-2026 el usuario decidió quedarse en 224 (512 iba a ~10 fps incluso con un Core Ultra 9 275HX) y pidió traer a la 224 los cambios de la serie de 512, conservando los campos de 1 byte. La IA (refresco de listas cada 16 fotogramas, media caza de raptors, reparto de perseguidores, inercia y visión al día) ya estaba en la v13i. De la serie de 512 se portan solo los arreglos que aplican con 224:
- `raptor512_audio_guard.c` (AUD1, de la v5e): el reproductor de audio comprimido no vuelve a sonar sobre tablas ya liberadas al pausar y reiniciar. El fallo es del juego original y con muchos jugadores el heap reutiliza esos bloques.
- `raptor512_physics_guard.c` (PHY1, de la v5c): restaura X/Z en NaN y separa actores con X/Z idénticos bit a bit (la división por cero que contagió NaN con 512). Con 224 unos 27 cavernícolas aparecen en la posición original del juego.
- Lista de los 3 participantes más cercanos a cada humano (`func_1508C5B8`, de la v3): se leía con signo, así que los participantes 128..223 daban filas negativas. Ahora sin signo, con centinela 255.
- El lanzador sube la prioridad del proceso a Alta. `JUGAR CONKER 224.bat` (carpeta Conker XXL) abre esta versión con doble clic.

No se portan (solo hacían falta por encima de 255): contador, índice, handle, identidad y actor actual de 16 bits, pool sombra, menú de 512, matrices de 20 000 y refresco cada 32 fotogramas.

Pruebas: 37 grupos (nuevos `physics_guard` y `audio_stream_guard`). El simulador de pruebas admite `mult`/`divu`. No hay validación en partida.
# RAPTOR224 experimental v13i

Vídeo de la v13h2: la mayoría de los bots estaba al lado de enemigos sin atacar. Causa: la IA solo pelea con lo que REL6 (resource+0x16C0) marca como visto, y `func_1508C5B8` renueva 4 parejas por llamada. Con 179/45 hay 8055 parejas, así que la visión tenía hasta un minuto de retraso (155 604 escrituras frente a 5,7 M consultas del script). La v13i (`raptor128_visibility.c`) hace que cada bot vuelva a comprobar, cada 16 fotogramas, sus 3 enemigos más cercanos (a menos de 4000) y su objetivo con la prueba original `func_1508C1A4`, borrando antes los bits. Contador `VIS1`. 35 grupos (nuevo `nearby_visibility`). Detalle en README_RAPTOR128.md.

# RAPTOR224 experimental v13h

Partida de la v13g3 (25-11-2026, aproximadamente 1 min medido): CRF1 subió 30 veces por segundo con 14 filas por llamada y sin cierres. Las listas recién refrescadas coinciden con las distancias reales: por ejemplo, el bot 182 tiene primero al 57, a 106 unidades. En el mismo tramo que la v13f, el grupo típico bajó de 15 a 5 bots (máximo 23 → 14) y la parte de bots agrupados que pelea con su objetivo al lado pasó de 23,5% a 29%. Los raptors ya persiguen objetivos cercanos (distancia mediana 1475 → 539) y no forman grupos entre ellos. El usuario seguía viendo trenes donde están los raptors: con 179 cavernícolas para 45 raptors, los vecinos eligen el mismo raptor más cercano y hasta 9 lo persiguen en fila (de media solo 0,4 lo alcanzan).

La v13h añade `raptor128_target_crowd.c`: tras cada refresco de fila, el mismo gancho que `mirror_native_candidate_row` cuenta cuántos bots en combate (acción 5) persiguen ya a cada objetivo (VEC6, una vez por fotograma). A un candidato con más de 3 perseguidores le suma 300 de peso por cada perseguidor extra y reordena la fila, así los recién llegados se reparten entre los siguientes objetivos. El objetivo actual de un bot no se cuenta a sí mismo. Contador `CRW1`: filas, reordenaciones, fotogramas, última fila, último objetivo y sus perseguidores.

Raptors en su base: en la v13g3 el 61% estaba en el extremo de su base (x < -4000), frente al 20% en la v13e, porque con las listas al día defienden el nido contra los ~30 cavernícolas que lo invaden. Es el comportamiento original (los cavernícolas vienen a robar los huevos). Por decisión del usuario (fiel al original en jugabilidad, pero que la IA pelee en vez de empujarse), la mitad de los raptors sale a cazar: los raptors bots con número impar ven a los cavernícolas que están dentro de su base (octágono de radio 1500 alrededor de la media de sus 8 puntos de aparición, tabla *(0x800D212C)) como 2000 de peso más lejos, salvo que estén a menos de 300 de ellos en ambos ejes. Los pares defienden como en el original. Sin multiplicaciones: el simulador de las pruebas no las admite, y el compilador las genera para slot*812 y 300*k si no se le impide. CRW1 versión 2, palabras 8 a 11: filas cazadoras, penalizaciones, base x y base z.

Pruebas compiladas: 33 grupos; nuevos `raptor_half_hunt` (el raptor 201 deja al cavernícola de dentro de su base por uno de fuera; el 200 no cambia; uno pegado a menos de 300 se mantiene) y `target_crowd` (con 6 perseguidores el objetivo 200 pasa de peso 100 a 1000 y queda detrás del 201; con 3 no cambia). No hay validación en partida. La v13g3 queda intacta en su carpeta.
v13h2 (misma carpeta): la partida de la v13h (78 s) mejoró los combates (distancia mediana al objetivo de 1701 a 721; bots agrupados que pelean de cerca, de 29% a 47%), pero los cazadores seguían en la base: el 57% de los impares estaba dentro, frente al 61% de antes. Los objetivos de todos los cavernícolas se concentran en la base raptor (~(-3200,-900)), así que con radio 1500 los cazadores solo llegaban a la entrada, donde llega la fila de cavernícolas. El radio pasa a 2500 para que intercepten a mitad del mapa. El usuario vio además a un raptor "mirando a muchos a la vez" varios segundos sin atacar: con listas al día y unos 10 cavernícolas casi a la misma distancia, el primero de la lista cambiaba sin parar. Se añade inercia: el objetivo actual del bot cuenta 1/4 más 64 más cerca, así que solo cambia si otro está claramente más cerca. 34 grupos (nuevo `target_inertia`).
# RAPTOR224 experimental v13g

Partida de la v13f (25-11-2026, 5 min): menos agrupación (bots dentro de grupos de 10 o más: mediana 24 → 14; grupo mayor 56 → 45), reparto de armas activo (1972 veces; ningún punto pasa de 12), 13 caídas al vacío (424 bloqueos en el aire) y ningún cierre (HGT1: 50 golpes de tipo 253 omitidos). El usuario siguió viendo bots que pasan de largo junto a enemigos y se empujan. RTG1 se activó 7210 veces, pero la distancia mediana al objetivo en combate no bajó (1718 → 1807).

Una sonda de solo lectura (60 s, 1799 fotogramas) midió la causa:
- `func_1508A1BC` (llamada solo desde `func_1508B9BC`, en 0x1508BA1C) reconstruye **una** fila de candidatos por llamada, con el cursor en resource+0x1704, y se llama una vez por fotograma. Con 16 jugadores cada lista se refrescaba cada 16 fotogramas (0,5 s); con 224, cada 224 (7,5 s).
- La IA decide unos 73 bots por fotograma y vuelve a elegir objetivo con esa lista atrasada: 833 de 993 cambios de RTG1 volvieron al objetivo anterior en el mismo muestreo.

Primer intento (sin efecto en partida, CRF1 a cero): se cambió solo la llamada de 0x1508BA1C, pero la ROM tiene otra, en `func_1509DFC4` (0x1509E094), que el código decompilado no muestra y es la que se ejecuta cada fotograma. Segundo intento (se cerró al empezar la partida): mover el cuerpo a una sección normal con un envoltorio en C; esa función tiene docenas de etiquetas globales internas y fuera de `.recomp_patch` no se recompila igual. Versión actual: `func_1508A1BC` sigue siendo el reemplazo normal, y en su retorno (0x1508A6F4) un bucle en ensamblador vuelve a su entrada hasta completar ceil(COUNT/16) filas (14 con 224; con 16 o menos, una), sea quien sea quien llame: cada lista vuelve a refrescarse cada 16 fotogramas, como en el juego original. Contador `CRF1` versión 3 (llamadas, filas extra, repeticiones, filas en curso). Quita el cambio forzado de objetivo de la v13f (RTG1), que se deshacía al instante y pedía rutas nuevas ~30 veces por segundo: `raptor128_combat_route.c` vuelve a la versión de la v13e. Conserva el reparto de armas y los muros en el aire.

Pruebas compiladas: 31 grupos; nuevo `candidate_refresh_rows` (COUNT 16/17/100/224 → 1/2/7/14 filas y cursor avanzado). No hay validación en partida.
# RAPTOR224 experimental v13f

En la partida de la v13e el muro virtual frenó 6396 pasos hacia el vacío (el juego marca "sin suelo" con -10000). Las caídas bajaron de 99 en unos 3 minutos a 29 en minuto y medio. Las que quedaban eran de actores en el aire (saltos o empujones) justo en el borde, que la v13e dejaba pasar a propósito. La v13f también bloquea en el aire el paso horizontal hacia el vacío, mientras la posición anterior tenga suelo real debajo; conserva la altura (sigue cayendo o subiendo) y restaura el suelo guardado. WVD1 versión 2: la palabra 7 cuenta los bloqueos en el aire.

IA: un muestreo cada 2 s de los 224 personajes mostró entre 30 y 44 cavernícolas a la vez yendo al mismo punto de arma, el 121 (2629,161,1021): 179 cavernícolas sin arma para 8 puntos. Esas columnas son los grupos que se persiguen. La v13f cuenta en cada fotograma cuántos bots en la acción 4 van a cada punto (`load[8]` al final de WRT1). Si un punto ya tiene 12 o más, la lectura VM de 14F4 ofrece a los recién llegados (los que no lo tienen ya como objetivo) el punto libre menos cargado de la misma arma, con al menos 4 de diferencia, o si no de la otra arma. Contador `spread`.

Grupos mixtos (revisión pedida por el usuario): en el muestreo de la v13e, los grupos de 10 a 43 personajes eran casi todos bots en la acción 5 (combate) yendo por los mismos nodos de ruta (58, 52, 53, 57). Solo 1 de 12 grupos iba a un arma. Los bots en combate tenían su objetivo a una distancia mediana de unas 2090 unidades y ninguno a menos de 60: perseguían enemigos lejanos y pasaban junto a los cercanos sin atacarlos. Las listas de candidatos de la IA están ordenadas por un peso que no coincide con la distancia actual (rutas o datos atrasados). La v13f añade a `raptor128_combat_route.c` un cambio de objetivo: cada ~45 ticks, si el objetivo de un bot en combate está a más de 700 unidades y hay un enemigo vivo a menos de 500, pasa a perseguir al más cercano (objetivo VEC6, ruta a recalcular; espejo en el recurso para los 16 primeros). Contador `RTG1`. En la prueba `raptor_stalled_routes`, el raptor 223 deja a P1 (a 2000 unidades) y persigue al cavernícola 82, a 50.

Pruebas compiladas: 30 grupos; `wall_floor_128.v12` cambia `jump_over_void_allowed` por `jump_into_void_blocked` (x/z restaurados, altura intacta) y `weapon_navigation_128` añade `v13f_crowd_spread` (con 14 o más yendo al 121, el recién llegado lee 118 y quien ya va al 121 lo conserva). No hay validación en partida.

# RAPTOR224 experimental v13e

La v13d ya no se cierra (HGT1 descartó 26 golpes de tipo 253 entre raptors). El usuario detectó muros que se atraviesan y por los que se cae al vacío. Un monitor de solo lectura sobre los 224 personajes registró 99 caídas de 80 actores en unos 3 minutos, concentradas en las franjas z=±1524 y z≈±2100 del borde de la arena. El recorrido de P1 fotograma a fotograma mostró que cruza la línea z=1524, donde la geometría tiene una cara vertical, sin que nada lo frene; la protección de paredes no intervino. Era la única protección de paredes del generador (heredada de v52/v53 y ampliada en v10/v12) y estaba activa, pero solo rechaza subidas imposibles.

La v13e añade a esa protección `native_wall_void_step`: si un actor que estaba en el suelo (a menos de 16 unidades de su suelo guardado) da un paso horizontal y bajo la nueva posición no hay suelo, o hay uno más de 800 unidades por debajo, conserva su posición, altura, techo y suelo anteriores, como si hubiera chocado contra una pared. Los saltos (no está en el suelo) y los bordes normales (las murallas del castillo miden unas 760) no cambian. Contador `WVD1`: comprobaciones, bloqueos, último actor, suelo candidato y suelo anterior.

Pruebas compiladas: 30 grupos; `wall_floor_128.v12` añade `void_step`, `void_deep_drop` (bloqueados), `ledge_drop_allowed` y `jump_over_void_allowed` (sin cambio). Falta validar en partida que las franjas del borde ya no dejan pasar y medir la IA (grupos y bots quietos).

# RAPTOR224 experimental v13d

La v13c también se cerró y su protección del intérprete de animaciones no llegó a actuar (ANG1 a cero). Con el juego aún abierto en el diálogo de error se buscó en la memoria del ejecutable el contexto de registros del juego. Se encontró en la pila nativa: t9=0x8009A120 (destino del salto), v0=253, t5=0x3F4 (=253*4), a0=raptor 193, a1=s0=actor 211, a2=sp+0x67 y sp=0x800313F0. Eso corresponde a la llamada de 0x1505BD84 en la rutina de daño `func_1505B9C4`: `jalr tabla_reacciones[tipo]`, con la tabla en 0x80086694 (37 manejadores, tipos 0..36; las entradas 37 y 38 son NULL). El tipo de golpe leído del registro de ataque (+8) valía 253, y 0x80086694+253*4 = 0x80086A88, que contiene el registro de animación por defecto 0x8009A120. Con 128 el mismo tipo inválido habría caído dentro de la tabla de animaciones (una función equivocada, sin cierre); con 224 cae fuera.

La v13d comprueba el tipo antes de esa llamada. Si no es 0..36, omite la reacción (como un golpe sin efecto) y lo registra en `conker_native_hit_guard` (HGT1: omitidos, último tipo, atacante, víctima, parámetro). La causa de que llegue un tipo 253 sigue sin identificar; los datos de HGT1 de la próxima partida servirán para buscarla. Conserva la protección de animaciones de la v13c y el ejecutable ajustado.

Pruebas compiladas: 30 grupos; `hit_reaction_guard` comprueba que el tipo 253 se omite y el 5 se despacha. No hay validación en partida.

# RAPTOR224 experimental v13c

La v13b también se cerró, otra vez con `Failed to find function at 0x8009A120`, aunque los auxiliares ya tenían identidades 255..237. Con la memoria del cierre se localizó el punto exacto: el intérprete de órdenes de animación `func_1507BC14`. Lee comandos de 5 bytes y llama a `tabla[op]`, una tabla de 214 manejadores en 0x80086730 (las entradas 37, 151 y 163 son NULL) que no comprueba límites. 0x8009A120 es la secuencia por defecto que devuelve `func_1507BB28` cuando la clave de animación (actor+0x232) no existe para ese tipo de actor: son datos de floats, no órdenes. En los dos cierres el actor en curso era un raptor (205 y 207) con la misma secuencia de animación.

La v13c re-emite `func_1507BC14` en el mod con dos protecciones: si el puntero de secuencia es nulo o es la secuencia por defecto, o si el manejador no es código del juego (0x15000000..0x15300000), detiene esa animación (0x218=0, 0x21C=1) en lugar de saltar. Registra el caso en `conker_native_anim_guard` (ANG1: paradas por defecto, manejadores inválidos, última orden, manejador, secuencia, clave y actor) para encontrar después la causa de raíz. La entrada FuncEntry de esa función era un salto corto: se reapunta al cuerpo solo en el ejecutable de esta carpeta (3 bytes, código intacto, `raptor224-v13c-entry-repair.json`).

Pruebas compiladas: 29 grupos; `animation_interpreter_guard` ejecuta los dos casos. No hay validación en partida.

# RAPTOR224 experimental v13b

Primera partida de la v13 (24-11-2026): 224 actores (179/45), 60 fps, pico de 6297 matrices de 8064 y 7 a 16 actores auxiliares en uso. El daño llegaba a casi todos: a los 150 s, 159/179 cavernícolas y 43/45 raptors, y los que faltaban estaban repartidos por todos los índices (no es un corte por índice). Hacia los 3 minutos el juego se cerró: `Failed to find function at 0x8009A120`. Es la palabra que sigue a una tabla de 50 manejadores en 0x800869C0, lo que indica que se usó un índice fuera de la tabla.

En la memoria del momento del cierre, los 16 actores auxiliares (registros 224..242) tenían identidades 31..13. Cuatro funciones del juego (0x1506C700, 0x1507336C, 0x15074478, 0x15083B2C) dan a los actores dinámicos la identidad 255-índice. Con los 25 registros originales daba 255..231, lejos de los jugadores (1..16) y de las filas del mapa (17..28). Con 253 registros, los huecos 224..252 reciben 31..3, que son identidades de jugadores y objetos del mapa, y la búsqueda por identidad confunde actores. En 128 los auxiliares (127..99) solo chocaban con jugadores, nunca con el mapa.

La v13b, cuando COUNT>16 y el índice es >= COUNT, asigna 255-((índice-COUNT) mod (243-COUNT)), es decir 255..237 con 224 jugadores: identidades que no usa ninguna fila de aparición. Los jugadores y los modos de 16 conservan la instrucción original. Queda una limitación: el objeto derivado por jugador de 0x1507405C usa jugador+150 (mod 256), que con más de unos 100 jugadores ya chocaba en la serie de 128 y no se cambia.

Pruebas compiladas: 28 grupos; el nuevo `aux_identities_avoid_rows` ejecuta los cuatro sitios con COUNT 16, 200 y 224. No hay validación en partida.

# RAPTOR224 experimental v13

El 24-11-2026 el usuario pidió pasar de 128 a 256 jugadores. 256 exactos desbordan tres campos de un byte del motor: COUNT (0x8008FD8C, 103 grupos de lectura), el índice de participante 0x127 (0xFF significa "no participante") y la identidad 0x3B (los objetos del mapa también la usan). Se acordó ir primero a 224, el máximo que cabe sin ensanchar esos bytes: 224 participantes + 29 actores auxiliares = 253 actores, 254 registros; identidades 1..236.

Esta carpeta parte de la v12d e incluye sus arreglos de pared y de armas. `native_raptor128_support.py` conserva el nombre porque `build_native_vectors.py` lo importa así, pero todas sus dimensiones son las de 224:

- 224 participantes (179 cavernícolas / 45 raptors; el reparto sale de `(total+4)/5`), 253 actores utilizables, centinela 253, 254 registros de 812 bytes.
- Máscaras: 7 palabras de participantes, 8 de actores (la última con 29 bits, 0x1FFFFFFF). Relaciones: 224 filas con 2 canales de 8 palabras. Descriptor del filtro de rayos: 36 bytes (magia `P253`); los marcos de pila locales de la tubería de rayos crecen +32 respecto a la base de 64 jugadores (antes +16).
- Filas de las matrices de candidatos y rankings con paso 224, que no es potencia de dos: las tres instrucciones `sll x,4` del juego (0x1508A264, 0x1508BA84, 0x1508C088) y el `sll` del ranking (0x1508BA30) se sustituyen por `(x<<8)-(x<<5)` usando `$at`, que no está vivo en esos puntos (comprobado en los destinos de salto).
- Marcos de pila con arrays de bytes por actor o por participante: actualización de actores 0x240 (profundidad u8[253] en 0x3C, orden en 0x13C), selector 0x120 (recuento en 0x11C), recorrido de activación 0x160, raycast +176, rankings +160.
- Matrices: 8064 por búfer, dos búferes en 0x80E00000..0x80EFC100, antes de las listas del host en 0xF00000. En 128 el pico medido fue unas 3766 de 6144.
- Memset del pool de actores: 253*812 = 0x3227C (`lui $a1,3`).
- Nuevo para 224: tras el reparto 80/20 un equipo puede superar 127 (179 cavernícolas). El bucle que asigna equipos en el menú (0x151E1DE0, 0x151E1DE4, 0x151E1E18) leía el objetivo y el recuento como bytes con signo, así que con 161 no asignaba ningún cavernícola. Ahora son lecturas sin signo. En 128 nunca pasaba (máximo 102).
- Las rutinas propias (`raptor128_spawn_spacing.c`, `raptor128_combat_route.c`, `raptor128_wall_detour.c`) usan `RAPTOR_PARTICIPANTS` y funcionan con cualquier total entre 17 y 224, no solo con el máximo.
- Menú: tope 224, se sube de diez en diez como antes.

Pruebas compiladas: 27 grupos adaptados a 224, entre ellos contadores sin signo, menú y roster hasta 224, separación de apariciones, daño en los 224, rutas atascadas en los slots 222/223, 236 filas con identidades únicas (el asignador original es O(filas³): unos 20 M pasos), bancos VM hasta 223, relaciones hasta 223, máscaras hasta 252, filtro de rayos con 8 palabras, resolución de identidad en los 253 actores, recogidas con identidades hasta 236, área de daño hasta 252, búfer de matrices y marcos. El capturador (`prueba-v12/`) mide partidas de hasta 224; su autoprueba usa ahora el mod compilado de 224.

No probado en partida: rendimiento con 224 personajes, memoria del heap del juego (en 128 quedaban 4,39 MiB libres), pico real de matrices y si 29 actores auxiliares bastan. La separación de apariciones sigue con 19 huecos por punto: con 179 cavernícolas en 8 puntos, unos 27 aparecen en la posición original del juego (que ya varía ±41 unidades). La v12d (128) sigue intacta en su carpeta.

# RAPTOR128 experimental v12d

En la partida de la v12c ya no quedaban bots congelados contra la muralla, pero 8 cavernícolas en la acción 4 (14, 24, 53, 54, 77, 84, 17 y 44) seguían buscando los marcadores de arma 121/123 sin llegar. Una lectura en vivo mostró que WRT1 sí sustituye marcadores (184 sustituciones en 185 rutas nuevas), pero recordaba un solo punto bloqueado: bloqueado el 121, el bot iba al 123; bloqueado el 123, el 121 quedaba libre y volvía. Los 8 puntos de arma son [37,32,118,119,120,117,121,123], con códigos [41,41,3F,3F,41,41,3F,3F]. 121 y 123 son los dos 3F que quedan detrás de la muralla del templo.

La v12d añade a cada fila de WRT1 una máscara de los puntos que el bot no pudo alcanzar. Dura 1800 ticks y se renueva con cada fallo (antes 450 y un solo punto). La lectura VM de 14F4 sustituye un punto bloqueado por el primer punto no bloqueado con la misma arma; si están todos bloqueados, por uno no bloqueado de la otra arma. Si los 8 están bloqueados, se conserva el marcador original y la máscara vuelve a empezar. No cambia el mapa, la posición, la salud ni la munición. La fila pasa de 40 a 44 bytes y WRT1 sigue en la versión 1.

Pruebas compiladas: 27 grupos. `weapon_navigation_128` añade estos casos: el bot 31 falla en 121 y luego en 123, y los dos se leen como 118; con los cuatro 3F bloqueados lee 37 (arma 41); con todo bloqueado se conserva el marcador original. Siguen los casos de pared de la v12c. No hay validación en partida.

Sigue pendiente: hay cavernícolas en combate (acción 5) que avanzan muy despacio junto a la muralla mientras alternan nodos de ruta, como los bots 7, 63 y 53. El mapa de navegación de RAPTOR tiene 198 nodos de 16 bytes en *(0x800D2350), con el número de nodos en 0x80087290 (half). La relación entre el banco 3 (goal) y esos nodos no está confirmada: no coincide ni por id ni por índice.
# RAPTOR128 experimental v12c

En la partida de la v12b (24-11-2026) el usuario vio una fila de cavernícolas atascados junto a la muralla del templo. Una lectura en vivo mostró a los bots 31, 63, 54 y 23 inmóviles en Y 71, en fila sobre la arista inferior de la cara vertical (2492,-784)-(2651,-701), con esa cara como suelo guardado. Ni subían ni saltaban. El arreglo de la v12b no actuaba (`kept` fijo en 75): el paso lo rechazaba la rama de proyección falsa al techo, no la de subida vertical. El deslizamiento y la salida lateral no aceptan un suelo vertical, así que se revertía el paso entero en cada fotograma (`blocked` subía unas 50 veces por segundo).

La v12c trata ese caso: si la rama del techo rechaza el paso y el suelo guardado es una cara vertical, conserva la componente del paso a lo largo de la arista inferior y empuja dos unidades fuera de la muralla, en sentido contrario al paso rechazado. Restaura igual que antes el suelo, el techo y la altura. Fuera de esa arista el juego vuelve a encontrar el suelo real, y el deslizamiento y la salida lateral normales vuelven a funcionar. Contador nuevo `edge_steps` en `WVT1` (versión 3), que mide también el capturador.

Pruebas compiladas: 27 grupos y 10 casos en `wall_floor_128.v12`. Hay dos casos nuevos: `vertical_edge_step`, un paso hacia la pared desde la arista que sale a (2534, -763.75) en el lado de la rampa, y `vertical_edge_tangent`, un paso a lo largo de la arista que se conserva sin empuje. No hay validación en partida.

Sigue pendiente: los cavernícolas en la acción 4 que buscan las armas 121/123 detrás de la muralla (el bot 31 entre ellos) y los que alternan nodos de ruta de combate (52/53/55) al otro lado de la muralla. Es un problema de navegación de la IA.
# RAPTOR128 experimental v12b

En la partida de la v12 el usuario vio cavernícolas "atontados" junto a la muralla. Una lectura en vivo mostró a los bots 47 y 79 en Y 71, con movimiento 0. Su suelo **guardado** ya era la cara vertical (2651,71,-701) (2492,71,-784) (2492,257,-784). La arista inferior de esa cara está a la altura del suelo, así que el juego la aceptó sin subida. Cada paso hacia la pared pedía subir, la v12 devolvía al bot a la posición guardada y lo dejaba congelado.

La v12b mantiene el bloqueo de la subida, pero cuando el suelo guardado también es vertical conserva el paso horizontal y solo fija la altura del suelo. La colisión normal de la pared detiene el cuerpo, y al salir de esa arista el juego vuelve a encontrar el suelo real. Si el suelo guardado no es vertical (rampa), la v12b revierte el paso como la v12. Contador nuevo `kept` en `WVT1` (versión 2).

Pendiente aparte: en la v12 también había cavernícolas en la acción 4 que buscaban los marcadores de arma 121/123, detrás de la muralla, sin arma asignada. El bot 15 estaba quieto sin tocar la pared. WRT1 se activó 117 veces sin sacarlos. Es un problema de navegación de la IA que la v12b no toca.

Pruebas compiladas: 27 grupos y 8 casos en `wall_floor_128.v12`. El caso nuevo es `vertical_saved_keeps_step`: el triángulo real de los bots congelados sostiene el suelo en 71 y deja mover a (2531,-760). No hay validación en partida.
# RAPTOR128 experimental v12

La prueba de v11 (23-11-2026, `experimental-raptor128-v11/captures128/prueba-v11-20261123-220503`) dio 0 salidas laterales. Una sonda de solo lectura mostró que la salida sí se evaluaba (racha 30 de 14) pero 476 de 478 veces el triángulo de suelo guardado no pasaba la prueba de planitud (desnivel máximo 32). Había dos casos:

- **Rampa** junto a la muralla: (2492,71,-784) (2651,71,-701) (2492,147,-1169), desnivel 76. Es suelo real.
- **Caras verticales** usadas como suelo en la esquina (2651,-701)/(2492,-784): dos vértices con la misma X/Z y distinta altura, por ejemplo 71/257 o 257/756. Por eso los cavernícolas quedaban a Y 113–939, trepados en la pared.

Cambios de la v12:

1. `raptor128_wall_vertical.c`: si el nuevo descriptor de suelo de un actor RAPTOR (cavernícola o raptor, también P1) es una cara sin área vista desde arriba y la altura proyectada sube más de 1 unidad, la protección de pared revierte el paso igual que con la proyección falsa al techo. Contador `WVT1`.
2. `raptor128_wall_slide.c`: el triángulo guardado es válido si no es vertical y su plano pasa por la altura de suelo registrada (tolerancia 6 unidades). Sustituye la planitud de 32. Afecta al deslizamiento (P1 y bots) y a la salida lateral de bots (roster 254).

Daño medido en la partida de v11 (160 s): 101/102 cavernícolas y 26/26 raptores recibieron daño. El slot 57 no recibió daño en ese tramo.

Pruebas compiladas: los 27 grupos anteriores más 7 casos v12 en `wall_floor_128.v12` con los triángulos capturados: deslizamiento en rampa plana e inclinada, salida lateral del bot 39 en la pendiente, subida vertical bloqueada y tres controles sin cambio. No hay validación en partida. Kit: `prueba-v12/PROBAR_V12.ps1`, que ahora también mide el daño por actor y las subidas verticales bloqueadas.

Siguiente versión pedida por el usuario (v13): dispersar más los spawns, que salen como enjambres.
# RAPTOR128 experimental v11

La v10 confirmó el deslizamiento del jugador. Todavía hubo cavernícolas que cambiaron de punto de arma y siguieron inmóviles contra la pared. La v11 prueba una maniobra lateral local para bots que llevan catorce fotogramas empujando una pared sin avance. Solo usa el triángulo de suelo validado. El paso conserva la altura, desplaza como máximo ocho unidades y se aplica a través de la misma protección de pared. El control humano mantiene el comportamiento de v10.

La captura del caso mixto de v10 registra un par cercano. Queda pendiente reproducir un solapamiento persistente de cuerpos y determinar si procede de los modelos, del movimiento o de la colisión.

# RAPTOR128 experimental v10

El usuario reprodujo una sensación de quedarse pegado al tocar una muralla. La protección de RAPTOR restauraba las dos coordenadas horizontales al detectar una proyección falsa al techo. La v10 comprueba el triángulo del suelo que el motor tenía registrado antes del paso. Si una componente horizontal permanece sobre ese triángulo, conserva esa parte del movimiento. Restaura la altura y los metadatos de piso como en la v9. Si no puede validar el triángulo anterior, cancela todo el paso.

La prueba compilada reproduce la captura de la subida de 71,09 a 997 unidades. Bloquea el movimiento hacia la pared, conserva el lateral y comprueba ambos ejes, un choque frontal y un piso inválido. La v9 sigue disponible. Se necesita una partida para evaluar el tacto al deslizarse por las paredes.

# RAPTOR128 experimental v9

La v8 recuperó las relaciones ampliadas y se observó daño hasta el último dinosaurio. El usuario aún vio grupos en el pasillo y bots saltando contra las murallas del templo. En las capturas, varios cavernícolas alternaban entre las acciones de búsqueda y salto cerca del mismo punto de arma.

La v9 conserva la historia de progreso al saltar y mide solo X/Z en la búsqueda de armas. Un bot con un enemigo válido y sin progreso durante varios segundos puede pedir una actualización normal de su ruta de combate. Se mantiene el enemigo seleccionado y se protege el combate cercano con una relación válida. La corrección no mueve cuerpos ni cambia daño o colisiones.

Se comprobó código compilado para los casos de salto, el objetivo bloqueado de los índices superiores, la búsqueda alternativa, el movimiento normal y el combate próximo. La geometría y la congestión reales requieren una prueba en partida.

# RAPTOR128 experimental v8

La v7 confirmó por captura real el menú +10, los 127 bots dispersos al inicio y los dos equipos separados. En el combate, ambos bandos seguían concentrándose en varios nodos de paso. El registro de 90 segundos muestra cero consultas aceptadas por el adaptador de relaciones de IA, aunque su tabla de 128 filas recibía escrituras. La protección conservaba el límite antiguo de 8 MiB y rechazaba todos los marcos después del traslado de la pila VM.

La v8 usa solamente el rango real de la pila del EXE y comprueba alineación y distancia para el operando local más lejano, -584 bytes. Las 420 decisiones compiladas cubren ambos canales, índices altos y las dos puntas del rango. El monitor distingue este adaptador de la tabla de roles y registra las consultas válidas en partida. Queda por comprobar el efecto sobre el combate y la congestión.

# RAPTOR128 experimental v7

Los primeros spawns de bots de TOTAL128 se separan alrededor de los mismos ocho puntos de cada equipo. El ajuste conserva la altura y se limita a 56 unidades respecto de la posición que entregó el juego. Se comprueban el equipo, el estado del participante y el punto original; la posición original queda como respaldo. Los humanos y las reapariciones siguen su ruta base.

La v6 separada conserva el menú rápido y los spawns anteriores. Usarla si esta dispersión causa problemas. En v5 se observó pérdida de salud en 59 cavernícolas y 18 dinosaurios, hasta el índice 123. La prueba nueva cubre la actualización de salud una vez aceptado el impacto en los 128 índices. Sigue pendiente averiguar si algún contacto real se pierde y verificar la dispersión contra la geometría durante la partida.

# RAPTOR128 experimental v6

El control de añadir bots aumenta el total visible de diez en diez en RAPTOR. El menú almacena un contador que asigna una plaza a cada lado al incrementarse, por lo que la entrada suma cinco a ese contador y reutiliza el límite de TOTAL128. El control inverso conserva su paso original para ajustar el total. Las pruebas cubren el botón, el límite, la selección de equipo y otros modos.

El ejecutable conserva la corrección v5 del intérprete. La v5 confirmó 128 actores, 102/26, objetivo 100 y armas activas. Se sigue investigando el reporte de daño intermitente y conducta anómala en algunos bots.

# RAPTOR128 experimental v5

La v4 conservó 128 actores, estados e identidades y las capturas siguieron siendo legibles a los 90 segundos. Persistieron la sartén, la ausencia de armas del mapa y los bots que caminaban contra la pared. La cuenta de armas y los puntos de navegación estaban en cero, igual que en v3.

El retorno con valor del intérprete, opcode 26, tiene compilación independiente en func_150AE054. Aún comparaba el puntero de pila con el límite original, de modo que terminaba la ejecución en el retorno anidado de +0x363A. El llamador de +0x07DE debía continuar hasta +0x08E0 y llamar al inicializador de armas. La v5 actualiza las dos inmediatas de esa entrada y verifica que el inicio y ambos retornos compartan el mismo límite. Conserva los paquetes MIPS de v4 y la corrección del cursor.

La primera prueba de 90 segundos confirmó 128 actores con reparto 102/26, objetivo 100, ocho armas, dos objetos de bonificación y 154 reapariciones de armas. Hubo movimiento y cambios de salud en ambos equipos. Se comprobó que el byte de equipo del cavernícola es 0xC0 en v5 y 0xC0 en la partida de referencia de 64. Ver `ESTADO_PRUEBA_V5.json`. Queda pendiente comprobar una ronda completa y reiniciar partida.













## Resumen de versiones internas

### 1.54
- HEIST: también se limita el sonido de recoger armas (efecto 1346), una vez cada 5 s por personaje.

### 1.53
- Las armas vuelven a reaparecer al instante (la 1.52 les había puesto una espera); solo queda el límite de sonido.

### 1.52
- Fin del griterío al recoger armas: los sonidos de recogida (688, 1383, 1296 y 1092) suenan como mucho
  una vez cada 5 s por personaje. Fuera de TANK.

### 1.51
- Versión de medición: registro de los sonidos de cada personaje para encontrar el grito de recogida.

### 1.50
- WAR: el marcador suma las bajas de cada jugador según su equipo real (antes se quedaba casi en 0).

### 1.49
- Menú de todos los modos: arriba = más jugadores, abajo = menos, con el mismo paso en ambos sentidos.
- TANK: números de los equipos del menú en blanco.
- WAR: marcador de bajas por equipo y fin de partida al llegar a 200.

### 1.48
- TANK: los tanques ya no escalan murallas (se detienen en seco).
- TANK: no apuntan a enemigos mucho más arriba o abajo (los tanques quietos apuntando al cielo).

### 1.47
- TANK: se quita la bomba radiactiva (recogible tipo 0x50).

### 1.46
- TANK: se corrige la fuga de memoria que, con el tiempo, dejaba sin balas, frenaba a los tanques y cerraba el juego.

### 1.45
- TANK: protección de murallas para tanques (primer intento).

### 1.44 – 1.42
- Menú de TANK: interfaz de los 4 equipos desde el primer jugador y paso de 10 por equipo.

### 1.41
- TANK: los tanques solo apuntan a enemigos que de verdad ven (no a través de murallas).
- TANK: los aliados se atraviesan (sin montones en la base).

### 1.40
- Se corrige el cierre al empezar una segunda partida.

### 1.39 – 1.35
- TANK: balas que no salían, IA que solo pelea (no va a las bases), potenciadores instantáneos,
  marcador de bajas por equipo, más objetos y listas de dibujo fuera de la memoria del juego.

### 1.34 – 1.30
- TANK con 224 tanques en 4 equipos; se gana con 200 bajas por equipo.

### 1.29 – 1.25
- TANK por grupos de aliados (primeros pasos, hasta 16 tanques).

### 1.24 – 1.18
- HEIST con 224 jugadores en 4 equipos: contador de bolsas «n/objetivo», rescate de caídas al vacío,
  presupuesto de efectos (rendimiento) y armas instantáneas.

### 1.17 – 1.13
- WAR (TOTAL WAR / COLORS) con 224: bots que dejan de disparar a las murallas, atascos, armas y rendimiento.
- Desde la 1.13 hay una sola versión acumulativa con todos los modos.

### Antes de la 1.13
- RAPTOR 224 (179 cavernícolas / 45 raptors): IA más atenta, separación al aparecer, protección de murallas,
  puntaje hasta 500 y vidas infinitas; luego WAR 224.
