import json
from pathlib import Path
import re

from comun import DIR_REGISTRO, DIR_RESULTADOS

PATRON_PRESTAMO = re.compile(
    r"[^\s,.;:!?¡¿\"“”()\[\]]*[ẽĩũỹŋ][^\s,.;:!?¡¿\"“”()\[\]]*"
)


def prestamos_en(texto: str) -> list[str]:
    return [m.group(0) for m in PATRON_PRESTAMO.finditer(texto)]


def explorar_tsv_con_prestamos(ruta: Path, limite: int = 15):
    if not ruta.exists():
        return
    print(f"\n--- {ruta.name} ---")
    mostrados = 0
    with open(ruta, "r", encoding="utf-8") as f:
        header = f.readline().rstrip("\n").split("\t")
        for n, linea in enumerate(f, start=2):
            cols = linea.rstrip("\n").split("\t")
            texto_unido = " ".join(cols)
            prestamos = prestamos_en(texto_unido)
            if not prestamos:
                continue
            # Buscamos portugués y español si existen en las columnas
            pt = cols[1] if len(cols) >= 2 and ruta.name.startswith(("ejemplos", "glosas")) else ""
            es = cols[2] if len(cols) >= 3 and ruta.name.startswith(("ejemplos", "glosas")) else ""
            if pt and es:
                perdidos = [p for p in prestamos_en(pt) if p not in es]
                if perdidos or ("..." in es and "..." not in pt) or ("ε" in es and "ε" not in pt):
                    print(f"[Línea {n}] Perdidos: {perdidos}")
                    print(f"  PT: {pt}")
                    print(f"  ES: {es}")
                    mostrados += 1
            elif "corrupcion" in linea.lower() or "marcador" in linea.lower() or "sospechos" in linea.lower():
                print(f"[Línea {n}] {' | '.join(cols)}")
                mostrados += 1
            if mostrados >= limite:
                break


def explorar_json(ruta: Path, limite: int = 15):
    if not ruta.exists():
        return
    print(f"\n--- {ruta.name} ---")
    with open(ruta, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        return
    mostrados = 0
    for pt, es in data.items():
        if not isinstance(pt, str) or not isinstance(es, str):
            continue
        pres = prestamos_en(pt)
        if not pres:
            continue
        perdidos = [p for p in pres if p not in es]
        if perdidos or ("..." in es and "..." not in pt) or ("ε" in es and "ε" not in pt):
            print(f"Perdidos: {perdidos}")
            print(f"  PT: {pt}")
            print(f"  ES: {es}")
            mostrados += 1
            if mostrados >= limite:
                break


if __name__ == "__main__":
    for carpeta in (DIR_RESULTADOS, DIR_REGISTRO):
        if not carpeta.exists():
            continue
        for archivo in sorted(carpeta.iterdir()):
            if archivo.suffix == ".tsv":
                explorar_tsv_con_prestamos(archivo)
            elif archivo.suffix == ".json" or archivo.name.endswith(".json.bak"):
                explorar_json(archivo)