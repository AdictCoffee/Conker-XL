# Cómo funciona Conker XL

## Piezas

Conker XL corre sobre **Conker's Bad Fur Day: Recompiled v0.1.5**. Tiene tres partes:

1. **Mods** (carpeta `mods/` del juego, ya activados en `mods.json`):
   - `conker_participant_vectors.nrm` ("Conker XL"): casi todo el trabajo. Amplía las tablas del juego de
     16 a 224 participantes y 253 actores, y añade la lógica de cada modo (IA, murallas, marcadores, memoria,
     sonidos). Reemite 496 funciones del juego con parches en ensamblador MIPS y código C propio.
   - `conker_numeric_pilot.nrm` ("Conker XL - menu"): opciones numéricas del menú multijugador.
   - `conker_host_hooks.dll`: funciones nativas que el mod principal importa (`native_libraries` de su
     `mod.json`). Tiene que estar junto a los `.nrm`.
2. **Reparaciones del ejecutable**: algunas funciones reemitidas necesitan que la tabla de entradas del
   `ConkerRecomp.exe` apunte a su cuerpo y no a un salto corto. Son cambios pequeños (1534 bytes en 513
   lugares) que hacen los scripts `codigo/fix_*_entry.py` y `fix_native_*`, siempre comprobando antes el
   hash del ejecutable. El código del juego no cambia.
3. **Lanzador** (`JUGAR CONKER XL.bat`): abre `Juego\ConkerRecomp.exe` con prioridad alta. Con `portable.txt`
   el juego guarda ROM, partidas y ajustes en su propia carpeta.

## Estructura del repositorio

```
codigo/                      árbol de compilación tal como se usa
  native_raptor128_support.py  parches por dirección (block(pc)) y C añadido al mod
  build_experimental128.py     compila el mod y corre las pruebas compiladas
  finalize_raptor128_v12.py    valida la cadena de reparaciones del exe
  INSTALAR_SIN_ABRIR.ps1       copia los mods compilados a native-test/mods
  inspect_rom.py               genera baseline.z64, game.bin y rom_inventory.json desde tu ROM
  *.c                          lógica propia (tank224_ai.c, war224_kills.c, sound224_gate.c, ...)
  check_native_*.py            pruebas compiladas (emulador MIPS en Python, 84 grupos)
  cbfd-native-source/          mods (mod.toml, include, syms) y parches del recompilador
  prueba-v12/                  lectura de la memoria del juego en vivo (capturar_prueba_v12.py)
instalador/                  INSTALAR.bat, instalar.ps1, JUGAR CONKER XL.bat y la guía del jugador
herramientas/                armar_paquete.ps1 y hacer_receta.py (paquete de Releases) y medición en vivo:
                             memoria (leak_census), sonidos (sound_watch), IA (ai_idle), cierres (crash_watch),
                             desensamblado (mdis, callers)
docs/HISTORIAL_TECNICO.md    historial completo con mediciones y direcciones
release/                     paquetes generados (no se suben al repositorio; van a Releases)
```

## El instalador y el código del juego

El mod principal reescribe 496 funciones. El ZIP distribuye los siguientes insumos para reconstruir
los dos mods localmente:

- `datos/recetas-mods.json`: el `mod_binary.bin` de cada mod se describe mediante operaciones `L` (bytes literales, base64) y
  `C` (copiar N bytes desde la imagen desempacada de la ROM, la misma que produce
  `cbfd-native-source/recomp/unpack_rom.py`, sin reescrituras). El generador mueve a la receta de copia
  cada coincidencia de dos o más palabras MIPS alineadas y verifica que los tramos literales no contengan
  coincidencias alineadas de dos palabras.
- `datos/parche-exe.json`: los 1534 bytes (513 tramos) que cambian en `ConkerRecomp.exe` v0.1.5, con el
  SHA-256 del oficial y del parcheado. Son punteros de la tabla de entradas, no código del juego.
- Los símbolos y los metadatos de ambos mods, además de `datos/conker_host_hooks.dll`. Se verifican
  con los hashes almacenados en `recetas-mods.json`. El código del DLL se genera desde
  [native_host_hook_support.py](../codigo/native_host_hook_support.py).

`instalar.ps1` (Windows PowerShell 5.1, sin dependencias):
1. comprueba el SHA-256 del `ConkerRecomp.exe` oficial y el SHA-1 de la ROM (acepta `.z64`, `.n64` y `.v64`);
2. desempaca el código de la ROM (bloques deflate de Rare) y comprueba su SHA-1;
3. reconstruye el binario de los dos mods y verifica sus SHA-256;
4. aplica el parche al ejecutable en memoria y verifica el resultado antes de copiar archivos;
5. arma la instalación en una carpeta temporal junto al destino y la mueve a `Juego\` cuando está completa.

El destino debe estar en una carpeta separada de la copia oficial. En una reinstalación se conservan
las partidas y los archivos de configuración del juego. El instalador admite `-Exe`, `-Rom`, `-Destino`
y `-SinVentanas` en PowerShell.

Para una versión nueva, desde `herramientas/`:
```
powershell -File armar_paquete.ps1 -Version 1.0 -Rom <tu ROM .z64> -NativeTest <native-test de la versión>
           -ExeOficial <ConkerRecomp.exe oficial v0.1.5> -ModJson <mod.json con nombre, versión y autores>
```
Deja `release/ConkerXL-<versión>-Instalador.zip` listo para subir a Releases.

## Compilar

Hace falta, fuera del repositorio:
- tu ROM: `python inspect_rom.py <tu ROM>` (desde `codigo/`) crea `baseline.z64`, `game.bin` y
  `rom_inventory.json`, que leen la compilación y las auditorías;
- una instalación de Conker's Bad Fur Day: Recompiled v0.1.5 en `codigo/native-test/` (con la ROM elegida una vez);
- la cadena de herramientas en `codigo/native-tools/` (llvm-mingw, zig 0.15.2 y `RecompModTool.exe`,
  unos 2,9 GB), que no se incluye por tamaño;
- la decompilación de Conker en `codigo/cbfd-native-source/conker` (https://github.com/mkst/conker);
- Python 3 con `pip install -r requirements.txt`.

Después, desde `codigo/`:
```
python -X utf8 audit_native_actor_dispatch.py
python -X utf8 build_experimental128.py
python -X utf8 finalize_raptor128_v12.py
powershell -File INSTALAR_SIN_ABRIR.ps1
```
El primer comando regenera `native-actor-dispatch-audit.json` a partir de la ROM local. La compilación
regenera `raptor128-dispatch-audit.json` por su cuenta. Git excluye ambos informes porque incluyen
instrucciones del juego. Los ocho manifiestos del piloto conservan la comprobación de su bloque
original con `old_sha256`, que `rom_tool.py` verifica contra la ROM local.
`build_experimental128.py` genera `vectors.c`/`vectors.s` y `menu.s`, compila el mod y corre todas las pruebas compiladas
(`raptor128-compiled-check.json`). Si una función nueva se reemite y su entrada queda corta, la compilación
lo avisa (`short_entries`) y hay que añadir un `fix_*_entry.py` y encadenarlo en `finalize_raptor128_v12.py`.

## Reglas que conviene seguir

- No subas la ROM, el exe, los `.nrm` compilados ni archivos generados a partir de la ROM (`vectors.s`,
  `game.bin`, `baseline.z64`); `.gitignore` los bloquea. Lo que va a Releases es el paquete del instalador.
- Cada versión nueva en una carpeta nueva: no compiles en la carpeta del juego que está abierto.
- Mide antes de cambiar: las herramientas de `herramientas/` leen la memoria del juego en vivo.
