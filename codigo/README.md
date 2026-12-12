# codigo/

Árbol de compilación de Conker XL 1.0, basado en la compilación interna
`experimental-war224-v59`. Ver [la guía de compilación](../docs/ARQUITECTURA.md).

Archivos principales:
- `native_raptor128_support.py`: parches por dirección del juego y C que se añade al mod.
- `tank224_ai.c`, `tank224_hud.c`, `war224_*.c`, `heist224_*.c`, `raptor*.c`, `sound224_gate.c`: lógica propia por modo.
- `build_experimental128.py` → `finalize_raptor128_v12.py` → `INSTALAR_SIN_ABRIR.ps1`.
- `check_native_raptor128.py` y `check_native_*.py`: pruebas compiladas (los `check_128_*.py` se generan desde estos).
- `fix_*_entry.py`: reparaciones de la tabla de entradas del ejecutable (cadena validada en finalize).
- Los `.json` son entradas y reportes de auditoría de la compilación.

Muchos scripts con número de versión (`finalize_native_v44.py`, `fix_native_*`...) son pasos históricos
que se conservan porque la cadena de compilación todavía los usa o los referencia.
