# Conker XL

**Conker XL 1.0 permite partidas de hasta 224 jugadores** en
[Conker's Bad Fur Day: Recompiled](https://github.com/sciaschi/CBFD-Recompiled)
(la versión nativa para PC del juego de N64).

Creado por **AdictCoffee** (antes se llamaba CONKER 224), con ayuda de **Claude** (Anthropic) y
**ChatGPT / Codex** (OpenAI) en el análisis, la programación y las pruebas. Proyecto de la comunidad, sin fines de lucro y sin relación con Rare,
Microsoft ni Nintendo.

**El ZIP de instalación contiene recetas, parches y código propio.** El instalador reconstruye los
dos mods en tu PC a partir de **tu propia ROM** y prepara una copia de **Conker's Bad Fur Day: Recompiled**.

> English summary at the end.

---

## Cómo jugar

1. Descarga **Conker's Bad Fur Day: Recompiled v0.1.5 para Windows** desde su
   [página oficial](https://github.com/sciaschi/CBFD-Recompiled/releases) y descomprímelo.
2. Descarga **`ConkerXL-1.0-Instalador.zip`** de la sección **Releases** de este repositorio y descomprímelo.
3. Abre **`INSTALAR.bat`** y elige:
   - el `ConkerRecomp.exe` del paso 1;
   - tu ROM de **Conker's Bad Fur Day (USA)** (`.z64`, `.n64` o `.v64`).

   En unos segundos queda instalado en la carpeta `Juego`. El instalador comprueba que la ROM y el
   ejecutable sean los correctos y no modifica tu copia oficial.
4. Abre **`JUGAR CONKER XL.bat`**. La primera vez el juego te pide la ROM: elige la misma.
5. **Start Game → MULTI**, elige el modo y sube los jugadores:
   **arriba = más jugadores, abajo = menos** (de 10 en 10; en TANK, 10 por equipo).

**Requisitos:** Windows 10 u 11 de 64 bits y una tarjeta gráfica con Direct3D 12 o Vulkan.
224 jugadores exigen una CPU rápida; el lanzador sube la prioridad del juego.

## Qué trae

| Modo | Qué cambia |
|---|---|
| **RAPTOR** | Hasta 224 jugadores (179 cavernícolas / 45 raptors), IA más atenta, menos bots atascados en las murallas, puntaje hasta 500 y vidas infinitas. |
| **TOTAL WAR / COLORS** | Hasta 224 (112 por bando). El marcador muestra **las bajas de cada equipo** y gana el primero en llegar a **200**. |
| **HEIST** | Hasta 224 en 4 equipos, contador de bolsas «n/objetivo», protección contra caídas al vacío y armas instantáneas. |
| **TANK** | Hasta 224 tanques en **4 equipos** (por color de bandera). Gana el primer equipo en llegar a **200 bajas**, con marcador por equipo. Los aliados no se empujan, los tanques no escalan murallas y no está la bomba radiactiva. |
| **Todos** | Armas que reaparecen al instante **sin el grito repetido** al recogerlas (una vez cada 5 s por personaje) y arreglos de memoria para partidas largas. |

La lista completa de versiones está en [CHANGELOG.md](CHANGELOG.md).

## Antes de jugar: rendimiento y balance

> **Rendimiento.** Con el máximo de jugadores el juego exige mucho al procesador: **se recomienda una CPU de
> gama alta**. Conker XL se probó en un **Intel Core Ultra 9 275HX**. Ahí las mayores caídas de rendimiento
> fueron en **HEIST**. En todos los modos las caídas son más fuertes al principio de la partida y luego se
> estabilizan. Si tu equipo sufre, baja la cantidad de jugadores en el menú.
>
> **Balance.** Conker XL está hecho **para divertirse**: llevar el juego a 224 jugadores deja algunos modos
> claramente desbalanceados. Más adelante se podría ajustar mejor, por ejemplo con otro reparto de jugadores,
> cambios en las reglas o mapas ampliados, entre otras opciones.

## Problemas conocidos

- Con 224 jugadores el rendimiento depende mucho de la CPU (ver la sección anterior).
- En TANK, algunos tanques pueden quedarse un rato atascados en puntos fijos de su base.
- En HEIST quedan tres sonidos repetidos (177, 1342 y 1343) cuyo origen aún no se identificó.
- Si el juego se cierra, Windows deja `crash.log` junto a `ConkerRecomp.exe` (carpeta `Juego`): adjúntalo en **Issues**.

## Cómo funciona el instalador

Conker XL son dos mods de Conker's Bad Fur Day: Recompiled más un parche pequeño a su ejecutable.
El mod principal reescribe 496 funciones del juego, así que contiene código de Rare. Por eso no se
distribuye compilado. El ZIP trae **recetas para ambos mods**. Los tramos que coinciden con la ROM
se copian desde tu archivo local y el instalador verifica que el resultado sea idéntico al de la
compilación publicada. También verifica el parche al ejecutable antes de preparar la carpeta `Juego`.
Detalles en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

## Para desarrolladores

- [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md): cómo funciona, cómo compilar y cómo armar el paquete.
- [`docs/HISTORIAL_TECNICO.md`](docs/HISTORIAL_TECNICO.md): la historia medida de cada cambio, con direcciones y evidencias.
- [`codigo/`](codigo/): el código del mod, los scripts que lo arman y las pruebas compiladas.
- [`instalador/`](instalador/): `INSTALAR.bat`, `instalar.ps1` y el lanzador.
- [`herramientas/`](herramientas/): armado del paquete (`armar_paquete.ps1`, `hacer_receta.py`) y medición en vivo.

**Nunca subas la ROM, el ejecutable ni los mods compilados al repositorio**; el `.gitignore` ya los bloquea.

## Créditos y licencia

Ver [CREDITOS.md](CREDITOS.md). El código de este repositorio se distribuye con la
**GNU GPL v3** ([LICENSE](LICENSE)), la misma licencia de Conker's Bad Fur Day: Recompiled.

---

## English summary

**Conker XL** expands the multiplayer of *Conker's Bad Fur Day* (PC port *Conker's Bad Fur Day: Recompiled*)
to **up to 224 players** (bots) in RAPTOR, TOTAL WAR / COLORS, HEIST and TANK.

**Install:** get the official *Conker's Bad Fur Day: Recompiled v0.1.5* for Windows and unzip it; unzip the
`ConkerXL-1.0-Instalador.zip` from Releases; run `INSTALAR.bat` and pick the official `ConkerRecomp.exe`
and your own **US ROM** (`.z64`, `.n64` or `.v64`). Then run `JUGAR CONKER XL.bat`, pick the same ROM the first
time, and go to *Start Game → MULTI*. Up adds players, down removes them.

The package ships recipes for both mods. The installer rebuilds them from your ROM and patches a separate
copy of the official executable. **Performance and balance:** with the maximum number of players a high-end CPU is recommended. It was tested
on an Intel Core Ultra 9 275HX; the biggest drops were in HEIST, and in every mode they are strongest at the
start of a match and then settle. Conker XL is made for fun: some modes are clearly unbalanced at 224 players,
and better balancing (player distribution, rule changes, larger maps, etc.) may come in the future.

Made by **AdictCoffee**, with help from **Claude** (Anthropic) and **ChatGPT / Codex** (OpenAI).
Non-profit community project, not affiliated with Rare, Microsoft or
Nintendo. Licensed under the GNU GPL v3.
