# Audios de las meditaciones (ElevenLabs)

1. **Preparar los guiones** (cada vez que se agregan o corrigen días en `devocionales.json`):
   `python3 audio/preparar_guiones.py`
   Crea `audio/guiones/MM-DD.txt`. Cada guion lleva la presentación, el título, el versículo con su cita, la meditación y la oración, con pausas entre las partes. Las abreviaturas se escriben completas para que la voz las lea bien, por ejemplo *Hech. 4:33* pasa a «Hechos, capítulo 4, versículo 33». El texto de la meditación no cambia.
   `audio/guiones/_revision.txt` lista lo que conviene escuchar con atención (por ejemplo, las horas como 10:45).

2. **Clave de ElevenLabs**: en elevenlabs.io, *Developers → API Keys*. Luego, en la terminal:
   `export ELEVENLABS_API_KEY="tu_clave"`

3. **Elegir la voz**: `python3 audio/generar_audios.py --voces` muestra las voces de la cuenta y su ID.
   Para escuchar varias antes de decidir, conviene probar con un solo día:
   `python3 audio/generar_audios.py --voz ID --solo 08-01 --forzar`

4. **Generar**: `python3 audio/generar_audios.py --voz ID`, o mes por mes con `--mes 8`.
   Se puede cortar y retomar: los días que ya tienen su mp3 no se vuelven a generar.
   Al terminar, rellena el campo `"audio"` de `devocionales.json` y la página muestra el reproductor.

Ver cuánto queda del plan: `python3 audio/generar_audios.py --cuota`
El tono (estabilidad, velocidad, etc.) se ajusta en `AJUSTES`, al principio de `generar_audios.py`.
