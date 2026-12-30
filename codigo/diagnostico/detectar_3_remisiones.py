import re
import fase5_traduccion as f

archivos = ["glosas_trilingue.tsv", "ejemplos_trilingue.tsv"]
patron = re.compile(r"^(v\.|ver|veja|cf\.)\b|\b(ver|veja)\s+[a-záéíóúãẽĩõũỹ]", re.IGNORECASE)

print("Buscando las 3 remisiones en el bitexto...\n")
candidatas = []

for nombre in archivos:
    ruta = f.DIR_RESULTADOS / nombre
    if not ruta.exists():
        continue
    with open(ruta, "r", encoding="utf-8") as a:
        for n, linea in enumerate(a):
            partes = linea.rstrip("\n").split("\t")
            if len(partes) < 2 or partes[0] == "kaingang":
                continue
            kg, pt = partes[0], partes[1]
            es = partes[2] if len(partes) > 2 else ""
            if patron.search(pt) or patron.search(es):
                candidatas.append((nombre, n, kg, pt, es))

print(f"Total encontradas: {len(candidatas)}")
for arch, fila, kg, pt, es in candidatas:
    print(f"[{arch} | Fila {fila}]")
    print(f"   Kaingang  : {kg}")
    print(f"   Portugués : {pt}")
    print(f"   Español   : {es}\n")