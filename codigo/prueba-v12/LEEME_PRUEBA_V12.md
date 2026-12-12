# Prueba en partida de RAPTOR128 v12

Novedades del capturador v12: mide las **subidas por cara vertical bloqueadas** (contador WVT1) y el **daño por actor** (quién pierde salud, muere o reaparece, por equipo). Lo demás funciona como en la v11.

La v11 todavía no tiene ninguna medición en partida. La sesión del 19-11 a las 12:29 se quedó en el menú: el monitor registró 1 participante durante 600 s, los registros `routes` y `mixed` de GPT pesan 0 bytes, y `ESTADO_PRUEBA_V11.json` se escribió 27 s después de abrir el juego. Este kit corrige eso.

## Qué mide

- **Bots atascados**: un bot vivo que en 10 s no se aleja más de 24 unidades en horizontal. Anota si salta en el sitio y si está en el tramo de muralla del templo (x 2440–2700, z −860 a −680). Ahí se atascaron 31/39/47 en la v54 y 78/87/95 en la v10.
- **Salida lateral de la v11**: cuántas veces se activa y si el bot se ha movido más de 50 unidades 3 s después.
- **Protección de pared**: rechazos por segundo, comparados con los 188/s de la v10.
- **Solapamientos cavernícola/raptor**: cuerpos a menos de 25 unidades durante 1,5 s o más. Los separa en «ataque o agarre probable» (hay pérdida de salud o el byte de agarre `actor+0x13C` está activo) y «solapamiento sin interacción».
- **Tus marcas**: al pulsar ENTER en la ventana del capturador se guarda el momento y los actores que tienes cerca.

El cronómetro empieza al detectar la partida TOTAL128. Solo usa lectura de memoria: sin depurador, sin pausas, sin escrituras y sin simular controles.

## Cómo hacerla

1. Cierra cualquier copia de Conker abierta.
2. Ejecuta:

   ```powershell
   powershell -ExecutionPolicy Bypass -File ".\PROBAR_V12.ps1"
   ```

   El script pasa la autoprueba del capturador, instala y abre la v11 con su lanzador, y abre otra ventana con el capturador esperando.
3. En el juego: **MULTI > RAPTOR > TOTAL128 (102/26)**, objetivo 100, como cavernícola.
4. Juega unos **10 minutos**. Si puedes:
   - pásate un rato por la entrada y el interior del templo y por la muralla del pasillo;
   - pulsa **ENTER** en la ventana del capturador cuando veas un bot clavado, uno saltando contra la pared o un dinosaurio encima de un cavernícola.
5. El capturador termina solo a los 600 s de partida y muestra un veredicto. También puedes pararlo con Ctrl+C: guarda lo medido hasta ese momento.

## Dónde quedan los resultados

`experimental-raptor128-v12/captures128/prueba-v12-AAAAMMDD-HHMMSS/`

- `RESUMEN.md`: veredicto y tablas, legible directamente.
- `resumen.json`: los mismos datos, para análisis.
- `eventos.jsonl`: cada atasco, salida lateral, solapamiento y marca.
- `muestras.jsonl`: contadores, posición de P1 y bots vivos, una vez por segundo.
- `instantanea-inicio/` e `instantanea-final/`: RAM completa en el formato habitual (`--sin-instantaneas` para no guardarlas).

El resumen se reescribe cada 30 s, así que sirve aunque el juego se cierre de golpe.

## Cómo leer el veredicto

| Resultado | Significado |
|---|---|
| Salida lateral = 0 | La v11 no actúa: no hace falta seguir puliéndola |
| Salidas > 0 y ≥ 50 % mueven al bot | La salida libera bots; mirar si vuelven a atascarse |
| Bots 30 s o más en la muralla del templo | La muralla no está resuelta; el problema es la colisión o la navegación |
| Solapamientos «sin interacción» | Candidatos reales a fallo de colisión, con hora y posición para revisarlos |
| Solapamientos «ataque o agarre» | Probablemente es el juego normal (mordiscos) |

## Comprobaciones hechas sin abrir el juego

- `python -X utf8 capturar_prueba_v12.py --self-test`: escenario sintético sobre una partida real de la v10. Detecta el ataque, el solapamiento sin interacción, una salida lateral eficaz, el bot atascado en el templo y ningún falso atasco.
- Al releer las capturas reales de la v10 (`--offline .../game-0 ... game-90`), detecta por su cuenta 7 bots atascados, 6 de ellos en la muralla del templo (79, 87, 95, 54, 94, 78) y 4 saltando en el sitio.
