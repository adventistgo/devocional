#!/usr/bin/env python3
"""Convierte cada meditación de devocionales.json en un guion para leer en voz alta.

Uso:  python3 audio/preparar_guiones.py
Crea  audio/guiones/MM-DD.txt  (uno por día) y  audio/guiones/_revision.txt.

El texto de la meditación NO se cambia: solo se reescriben las abreviaturas para
que la voz las lea bien (Hech. 4:33 -> Hechos, capítulo 4, versículo 33;
p. 89 -> página 89; Dr. -> doctor; [corchetes] -> sin corchetes).
"""
import json, re, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "audio" / "guiones"

# Presentación y pausas (ajustables). <break> lo entiende el modelo eleven_multilingual_v2.
PRESENTACION = "Bienvenido, Espíritu Santo. Meditación del {dia} de {mes}."
PAUSA_CORTA = '<break time="0.8s" />'
PAUSA_LARGA = '<break time="1.5s" />'
ETIQUETA_ORACION = "Una oración para hoy."

# abreviatura -> (nombre completo, género del ordinal: "f" = Primera de..., "m" = Primero de...)
LIBROS = {
    "Gén": ("Génesis", "m"), "Exo": ("Éxodo", "m"), "Éx": ("Éxodo", "m"), "Lev": ("Levítico", "m"),
    "Núm": ("Números", "m"), "Num": ("Números", "m"), "Deut": ("Deuteronomio", "m"), "Jos": ("Josué", "m"),
    "Juec": ("Jueces", "m"), "Jue": ("Jueces", "m"), "Sam": ("Samuel", "m"), "Rey": ("Reyes", "m"),
    "Crón": ("Crónicas", "m"), "Neh": ("Nehemías", "m"), "Est": ("Ester", "m"), "Sal": ("Salmo", "m"),
    "Prov": ("Proverbios", "m"), "Ecl": ("Eclesiastés", "m"), "Isa": ("Isaías", "m"), "Jer": ("Jeremías", "m"),
    "Lam": ("Lamentaciones", "m"), "Eze": ("Ezequiel", "m"), "Dan": ("Daniel", "m"), "Ose": ("Oseas", "m"),
    "Miq": ("Miqueas", "m"), "Hab": ("Habacuc", "m"), "Sof": ("Sofonías", "m"), "Hag": ("Hageo", "m"),
    "Zac": ("Zacarías", "m"), "Mal": ("Malaquías", "m"), "Mat": ("Mateo", "m"), "Mar": ("Marcos", "m"),
    "Luc": ("Lucas", "m"), "Hech": ("Hechos", "m"), "Rom": ("Romanos", "f"), "Cor": ("Corintios", "f"),
    "Gál": ("Gálatas", "f"), "Efe": ("Efesios", "f"), "Fil": ("Filipenses", "f"), "Col": ("Colosenses", "f"),
    "Tes": ("Tesalonicenses", "f"), "Tim": ("Timoteo", "f"), "Tit": ("Tito", "f"), "File": ("Filemón", "f"),
    "Filem": ("Filemón", "f"), "Heb": ("Hebreos", "f"), "Sant": ("Santiago", "f"), "Ped": ("Pedro", "f"),
    "Jud": ("Judas", "f"), "Apoc": ("Apocalipsis", "m"),
}
# Nombres completos que pueden llevar número delante (1 Corintios, 2 Reyes, 1 Juan...)
COMPLETOS_F = {"Corintios", "Tesalonicenses", "Timoteo", "Pedro", "Juan"}
ORD = {"1": ("Primero", "Primera"), "2": ("Segundo", "Segunda"), "3": ("Tercero", "Tercera")}

ABREV = [  # (patrón, reemplazo) — se aplican en orden
    (r"\bpp\. ?(\d+)\s*-\s*(\d+)", r"páginas \1 a \2"),
    (r"\bpp\. ?", "páginas "),
    (r"\bp\. ?(?=\d)", "página "),
    (r"\bt\. ?(?=\d)", "tomo "),
    (r"\bc\. (?=\d)", "alrededor de "),
    (r"\bId\.", "ídem"),
    (r"\bV\. Popular", "Versión Popular"),
    (r"\bRSV\b", "Revised Standard Version"),
    (r"\bDra\.", "doctora"), (r"\bDr\.", "doctor"),
    (r"\bSra\.", "señora"), (r"\bSr\.", "señor"),
    (r"\bHna\.", "hermana"), (r"\bHno\.", "hermano"),
    (r"\bRev\.(?= [A-ZÁÉÍÓÚ])", "reverendo"),
    (r"\b1\.[º°] de", "primero de"),
    (r"\b100\.[º°]", "centésimo"),
    (r"[\[\]]", ""),
]

VSPEC = r"\d+(?:\s*-\s*\d+)?(?:(?:\s*,\s*|\s+y\s+)\d+(?:\s*-\s*\d+)?)*"
CAPVERS = rf"(?:\d+:\d+\s*-\s*\d+:\d+|\d+:{VSPEC})"


def leer_versos(spec):
    partes = [p.strip() for p in re.split(r",|\s+y\s+", spec)]
    def una(p):
        if "-" in p:
            a, b = [x.strip() for x in p.split("-")]
            return f"{a} al {b}"
        return p
    plural = len(partes) > 1 or "-" in spec
    txt = " y ".join([", ".join(una(p) for p in partes[:-1]), una(partes[-1])]) if len(partes) > 1 else una(partes[0])
    return ("versículos " if plural else "versículo ") + txt


def leer_capvers(cv):
    m = re.fullmatch(r"(\d+):(\d+)\s*-\s*(\d+):(\d+)", cv)
    if m:  # 2:1-3:3
        return f"capítulo {m[1]}, versículo {m[2]}, al capítulo {m[3]}, versículo {m[4]}"
    cap, vs = cv.split(":", 1)
    return f"capítulo {cap}, {leer_versos(vs)}"


def nombre_libro(num, libro):
    if libro in LIBROS:
        nombre, g = LIBROS[libro]
    else:
        nombre, g = libro, ("f" if libro in COMPLETOS_F else "m")
    if num:
        return f"{ORD[num][1 if g == 'f' else 0]} de {nombre}"
    return nombre


def referencias(t):
    abrevs = "|".join(sorted(map(re.escape, LIBROS), key=len, reverse=True))
    completos = r"[A-ZÁÉÍÓÚ][a-záéíóúñ]+"

    def cadena(m):
        num, libro, resto = m["num"], m["libro"], m["resto"]
        piezas = re.split(r"\s*;\s*", resto)
        out = [f"{nombre_libro(num, libro)}, {leer_capvers(piezas[0])}"]
        out += [leer_capvers(p) if ":" in p else f"capítulo {p}" for p in piezas[1:]]
        return "; ".join(out)

    resto = rf"(?P<resto>{CAPVERS}(?:\s*;\s*(?:{CAPVERS}))*)"
    # abreviaturas (Hech. 4:33; 1 Cor. 12:8-10; Zac. 3:9; 4:6, 10)
    t = re.sub(rf"(?:\b(?P<num>[123]) )?\b(?P<libro>{abrevs})\. ?{resto}", cadena, t)
    # nombres completos (Juan 14:12; 1 Juan 5:12)
    t = re.sub(rf"(?:\b(?P<num>[123]) )?\b(?P<libro>{completos}) {resto}", cadena, t)
    # abreviatura sin versículo: (Rom. 8) -> Romanos, capítulo 8; (Jud. 11) -> Judas, versículo 11
    def solo_cap(m):
        n = "versículo" if m["libro"] in {"Jud", "File", "Filem"} else "capítulo"
        return f"{nombre_libro(m['num'], m['libro'])}, {n} {m['c']}"
    t = re.sub(rf"(?:\b(?P<num>[123]) )?\b(?P<libro>{abrevs})\. ?(?P<c>\d+)\b(?!:)", solo_cap, t)
    # cap. 11:2; 42:1 / vers. 13-14
    t = re.sub(rf"\bcap\. ?{resto}", lambda m: "; ".join(leer_capvers(p) for p in re.split(r"\s*;\s*", m["resto"])), t)
    t = re.sub(rf"\bvers\. ?({VSPEC})", lambda m: leer_versos(m[1]), t)
    return t


def normalizar(t):
    t = referencias(t)
    for pat, rep in ABREV:
        t = re.sub(pat, rep, t)
    return re.sub(r"\s+", " ", t).strip()


def leer_cita(cita):
    # "Hechos 2:4, Nueva Reina-Valera 1990" / "1 Juan 4:2" / "Judas 19" / "Salmo 51:11, V. Popular"
    m = re.match(r"(?:(?P<num>[123]) )?(?P<libro>[A-ZÁÉÍÓÚ][a-záéíóúñ]+) (?P<ref>[\d:,\- ]+?)(?:, (?P<ver>[A-ZÁÉÍÓÚ].+))?$", cita.strip())
    if not m:
        return normalizar(cita)
    ref = m["ref"].strip()
    lectura = f"{nombre_libro(m['num'], m['libro'])}, " + (leer_capvers(ref) if ":" in ref else f"versículo {ref}" if m["libro"] in {"Judas", "Abdías", "Filemón"} or m["num"] in {"2", "3"} and m["libro"] == "Juan" else f"capítulo {ref}")
    if m["ver"]:
        lectura += f". {normalizar(m['ver'])}"
    return lectura


def punto(s):
    s = s.strip()
    return s if re.search(r"[.!?…”»]$", s) else s + "."


def guion(e):
    partes = [
        PRESENTACION.format(dia=e["dia"], mes=e["mes"].lower()),
        PAUSA_CORTA,
        punto(e["titulo"]),
        PAUSA_LARGA,
        punto(normalizar(e["versiculo"])) + " " + punto(leer_cita(e["cita"])),
        PAUSA_LARGA,
    ]
    for p in e["meditacion"]:
        partes.append(normalizar(p))
    partes += [PAUSA_LARGA, ETIQUETA_ORACION, PAUSA_CORTA, punto(normalizar(e["oracion"]))]
    return "\n\n".join(partes) + "\n"


def main():
    datos = json.load(open(RAIZ / "devocionales.json", encoding="utf-8"))["entradas"]
    SALIDA.mkdir(parents=True, exist_ok=True)
    revisar, total = [], 0
    for e in datos:
        g = guion(e)
        (SALIDA / f"{e['slug']}.txt").write_text(g, encoding="utf-8")
        hablado = re.sub(r"<[^>]+>", "", g)
        total += len(g)
        # cosas que la voz podría leer mal y conviene mirar a mano
        for m in re.finditer(r".{0,30}(\d+:\d+|\b[A-ZÁÉÍÓÚ][a-záéíóú]{1,5}\. ?\d|[\[\]*_]).{0,30}", hablado):
            revisar.append(f"{e['slug']}: …{m.group(0)}…")
    (SALIDA / "_revision.txt").write_text("\n".join(revisar) + "\n", encoding="utf-8")
    print(f"{len(datos)} guiones en {SALIDA}")
    print(f"{total:,} caracteres en total (≈ lo que consume ElevenLabs)")
    print(f"{len(revisar)} puntos para revisar en _revision.txt")


if __name__ == "__main__":
    main()
