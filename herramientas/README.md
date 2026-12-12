# herramientas/

Scripts de medición en vivo (leen la memoria del juego mientras se juega). Se ejecutan con la carpeta de la
versión como primer argumento, por ejemplo: `python -X utf8 leak_census.py ..\codigo salida.txt`.

- `armar_paquete.ps1` y `hacer_receta.py`: arman el paquete del instalador para Releases (receta del mod, parche del exe), sin código del juego. Ver `docs/ARQUITECTURA.md`.
- `leak_census.py`: censo del heap cada 5 s (memoria libre, bloque libre mayor, tamaños que crecen) y copias de la RAM.
- `sound_watch.py`: sonidos de cada personaje (registro SND1 del mod) cruzados con las recogidas.
- `bomb_watch.py`: recogibles tomados y ráfagas de muertes (así se identificó la bomba de TANK).
- `ai_idle.py`: tanques quietos, su acción de IA, objetivo y diferencia de altura.
- `vert_track.py`: pérdida de copias de vértices al reaparecer.
- `crash_watch.py`: guarda la memoria del juego si se cierra.
- `mdis.py`, `callers.py`, `host2guest_off.py`, `scan_sep2.py`: desensamblado de la ROM, quién llama a quién,
  traducción de direcciones del exe a funciones del juego y búsqueda de patrones (necesitan `codigo/baseline.z64`).