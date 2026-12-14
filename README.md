# Conker XL — Multiplayer mod for Conker's Bad Fur Day: Recompiled

**[Download](#download) · [How to play](#how-to-play) · [Game modes](#game-modes) · [Español](#español)**

Play **112 vs. 112 in Total War** or pit **179 cavemen against 45 raptors** in Raptor. Conker XL 1.0 expands multiplayer in [Conker's Bad Fur Day: Recompiled](https://github.com/sciaschi/CBFD-Recompiled), the native PC port of the Nintendo 64 game, to **224 players per match, including bots**.

## Download

You need **both ZIP files** and your own US Nintendo 64 ROM of *Conker's Bad Fur Day*. Conker XL 1.0 checks for **Recompiled v0.1.5 for Windows** during installation.

| Required download | ZIP file |
| --- | --- |
| 1. [Conker's Bad Fur Day: Recompiled v0.1.5](https://github.com/sciaschi/CBFD-Recompiled/releases/tag/V0.1.5) | [ConkerRecompiled-V0.1.5-Windows.zip](https://github.com/sciaschi/CBFD-Recompiled/releases/download/V0.1.5/ConkerRecompiled-V0.1.5-Windows.zip) |
| 2. [Conker XL 1.0](https://github.com/AdictCoffee/Conker-XL/releases/tag/v1.0) | [ConkerXL-1.0-Instalador.zip](https://github.com/AdictCoffee/Conker-XL/releases/download/v1.0/ConkerXL-1.0-Instalador.zip) |

## How to play

You need 64-bit Windows 10 or 11, a graphics card that supports Direct3D 12 or Vulkan, and your own US Nintendo 64 ROM of *Conker's Bad Fur Day* (`.z64`, `.n64` or `.v64`).

1. Download both ZIP files from the table above and extract each into a separate folder.
2. Run `INSTALAR.bat` from the Conker XL folder. Select `ConkerRecomp.exe` from Recompiled v0.1.5, then select your ROM. The installer checks both files and prepares a separate copy in `Juego`, leaving the original installation untouched.
3. Run `JUGAR CONKER XL.bat`. When the game first asks for a ROM, select the same file you used during installation.
4. Go to **Start Game → MULTI** and pick a mode. Press **↑** to add players or **↓** to remove them. The count changes by 10 at a time, or by 10 per team in TANK.

The game keeps saves and settings in `Juego`. To play again, run `JUGAR CONKER XL.bat`.

## Game modes

| Mode | At full capacity | Changes in Conker XL |
| --- | --- | --- |
| **RAPTOR** | 179 cavemen vs. 45 raptors | More responsive AI, fewer bots stuck on walls, a score limit of up to 500 and unlimited lives. |
| **TOTAL WAR / COLORS** | 112 vs. 112 | The scoreboard tracks team kills. The first team to reach 200 kills wins. |
| **HEIST** | 224 players across 4 teams | A bag counter shows progress toward the goal. Players get fall protection and weapons respawn instantly. |
| **TANK** | 224 tanks across 4 teams | The first team to reach 200 kills wins. Allies no longer push each other, tanks stay off walls and the radioactive bomb is gone. |

Weapons respawn instantly in RAPTOR, TOTAL WAR / COLORS and HEIST. In HEIST, each character's pickup shout plays at most once every five seconds. Version 1.0 also includes memory fixes for long matches.

## Performance and known issues

- **Performance.** A high-end CPU is recommended for 224 players. On an Intel Core Ultra 9 275HX, HEIST had the largest frame rate drops. Across all modes, performance dipped most at the start of a match and then stabilized. If the game slows down, lower the player count in MULTI. The launcher raises the game's process priority.
- **Balance.** At full capacity, some modes favor one side. Try fewer players for a closer match.
- **TANK.** Some tanks can get stuck in their base for a while.
- **HEIST.** Three sounds still repeat (177, 1342 and 1343).

If the game crashes, look for `crash.log` next to `ConkerRecomp.exe` in `Juego`. Attach it to a [bug report](https://github.com/AdictCoffee/Conker-XL/issues) and include the mode and player count.

## How the installer works

Conker XL combines two mods with an executable patch. The main mod rewrites 496 functions and contains code from Rare. The ZIP includes build recipes, patches and the project's own code. The installer rebuilds both mods locally using data from your ROM, verifies the result and patches a separate copy of the executable.

## Development

The technical documentation is in Spanish.

- [Changelog](CHANGELOG.md)
- [Architecture, builds and packaging](docs/ARQUITECTURA.md)
- [Technical history and tests](docs/HISTORIAL_TECNICO.md)
- [Source code](codigo/) · [Installer](instalador/) · [Tools](herramientas/)

Keep ROMs, executables and compiled mods out of the repository.

## Credits and license

Created by [AdictCoffee](https://github.com/AdictCoffee) with help from Claude (Anthropic) and ChatGPT / Codex (OpenAI) on analysis, programming and testing. Earlier project names included **CONKER 224** and **Conker XXL**.

Conker XL is a nonprofit community project unaffiliated with Rare, Microsoft or Nintendo.

[Full credits](CREDITOS.md) · [GNU GPL v3](LICENSE)

---

## Español

Conker XL amplía el multijugador de *Conker's Bad Fur Day: Recompiled* para PC. La versión 1.0 admite **hasta 224 participantes, incluidos los bots**. Puedes jugar 112 contra 112 en Total War o enfrentar a 179 cavernícolas con 45 raptores en Raptor.

Necesitas Windows 10 u 11 de 64 bits, una tarjeta gráfica compatible con Direct3D 12 o Vulkan y tu propia ROM de Nintendo 64 de EE. UU. (`.z64`, `.n64` o `.v64`).

1. Descarga [los dos ZIP](#download) y descomprímelos en carpetas distintas. Usa **Recompiled v0.1.5 para Windows**.
2. Abre `INSTALAR.bat` en la carpeta de Conker XL. Elige `ConkerRecomp.exe` y después tu ROM.
3. Ejecuta `JUGAR CONKER XL.bat`. La primera vez, selecciona la misma ROM.
4. En **Start Game → MULTI**, elige el modo. Pulsa **↑** para añadir participantes o **↓** para quitarlos. Si la partida va lenta, reduce la cantidad.

Las partidas y los ajustes se guardan en `Juego`. Si el juego se cierra, adjunta `Juego/crash.log` al [informar del problema](https://github.com/AdictCoffee/Conker-XL/issues).
