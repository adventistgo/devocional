#!/usr/bin/env python3
"""Genera los MP3 de las meditaciones con ElevenLabs a partir de audio/guiones/*.txt.

Antes:   export ELEVENLABS_API_KEY="tu_clave"      (se saca en elevenlabs.io > Developers > API Keys)

Uso:
  python3 audio/generar_audios.py --voces                    # lista las voces de tu cuenta y su ID
  python3 audio/generar_audios.py --cuota                    # caracteres usados / disponibles en tu plan
  python3 audio/generar_audios.py --voz ID --solo 08-01      # prueba con un día
  python3 audio/generar_audios.py --voz ID --mes 8           # todo agosto
  python3 audio/generar_audios.py --voz ID                   # todos los que falten
  python3 audio/generar_audios.py --enlazar                  # solo pone la ruta del mp3 en devocionales.json

No vuelve a generar un día que ya tiene su mp3 (salvo con --forzar), así que se puede
cortar y retomar sin gastar caracteres de más. Al terminar, escribe en devocionales.json
"audio": "audio/MM-DD.mp3" para cada día que tenga su archivo, y la página lo muestra.
"""
import argparse, json, os, pathlib, sys, time, urllib.request, urllib.error

RAIZ = pathlib.Path(__file__).resolve().parent.parent
GUIONES = RAIZ / "audio" / "guiones"
MP3 = RAIZ / "audio"
API = "https://api.elevenlabs.io/v1"

MODELO = "eleven_multilingual_v2"   # buen español y respeta las pausas <break>
FORMATO = "mp3_44100_128"
AJUSTES = {                          # iguales para todos los días: misma voz, mismo tono
    "stability": 0.55,               # más alto = más parejo; más bajo = más expresivo
    "similarity_boost": 0.8,
    "style": 0.0,
    "use_speaker_boost": True,
    "speed": 0.95,                   # un poco pausado, para meditación
}
SEMILLA = 2026                       # misma semilla = resultados más consistentes


def clave():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        sys.exit('Falta la clave. Ejecuta:  export ELEVENLABS_API_KEY="tu_clave"')
    return k


def pedir(url, cuerpo=None, binario=False):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(url, data=datos, method="POST" if datos else "GET",
                                 headers={"xi-api-key": clave(), "Content-Type": "application/json"})
    for intento in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                b = r.read()
                return b if binario else json.loads(b)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:400]
            if e.code in (429, 500, 502, 503) and intento < 4:
                espera = 10 * (intento + 1)
                print(f"  ElevenLabs ocupado ({e.code}), reintento en {espera}s…")
                time.sleep(espera)
                continue
            sys.exit(f"Error {e.code} de ElevenLabs: {msg}")
        except urllib.error.URLError as e:
            if intento < 4:
                time.sleep(5)
                continue
            sys.exit(f"Sin conexión con ElevenLabs: {e}")


def enlazar():
    ruta = RAIZ / "devocionales.json"
    d = json.load(open(ruta, encoding="utf-8"))
    n = 0
    for e in d["entradas"]:
        if (MP3 / f"{e['slug']}.mp3").exists():
            e["audio"] = f"audio/{e['slug']}.mp3"
            n += 1
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"devocionales.json: {n} días con audio enlazado")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voz", help="ID de la voz de ElevenLabs")
    ap.add_argument("--solo", nargs="+", help="días concretos, ej. 08-01 08-02")
    ap.add_argument("--mes", type=int, help="número de mes, ej. 8")
    ap.add_argument("--forzar", action="store_true", help="regenerar aunque ya exista el mp3")
    ap.add_argument("--voces", action="store_true")
    ap.add_argument("--cuota", action="store_true")
    ap.add_argument("--enlazar", action="store_true")
    a = ap.parse_args()

    if a.voces:
        for v in pedir(f"{API}/voices")["voices"]:
            print(f"{v['voice_id']}  {v['name']}  ({v.get('category', '')})")
        return
    if a.cuota:
        s = pedir(f"{API}/user/subscription")
        print(f"Plan {s.get('tier')}: {s['character_count']:,} de {s['character_limit']:,} caracteres usados")
        return
    if a.enlazar:
        return enlazar()
    if not a.voz:
        sys.exit("Indica la voz con --voz ID (mira las disponibles con --voces)")

    archivos = sorted(p for p in GUIONES.glob("*.txt") if not p.name.startswith("_"))
    if a.solo:
        archivos = [p for p in archivos if p.stem in a.solo]
    if a.mes:
        archivos = [p for p in archivos if p.stem.startswith(f"{a.mes:02d}-")]
    pendientes = [p for p in archivos if a.forzar or not (MP3 / f"{p.stem}.mp3").exists()]
    total = sum(len(p.read_text(encoding="utf-8")) for p in pendientes)
    print(f"{len(pendientes)} audios por generar, {total:,} caracteres")

    for i, p in enumerate(pendientes, 1):
        texto = p.read_text(encoding="utf-8")
        print(f"[{i}/{len(pendientes)}] {p.stem} ({len(texto):,} caracteres)…", flush=True)
        audio = pedir(f"{API}/text-to-speech/{a.voz}?output_format={FORMATO}",
                      {"text": texto, "model_id": MODELO, "voice_settings": AJUSTES, "seed": SEMILLA},
                      binario=True)
        tmp = MP3 / f"{p.stem}.mp3.part"
        tmp.write_bytes(audio)
        tmp.rename(MP3 / f"{p.stem}.mp3")
    enlazar()


if __name__ == "__main__":
    main()
