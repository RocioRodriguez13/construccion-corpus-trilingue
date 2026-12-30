import re
import fase5_traduccion as f

archivos = ["glosas_kg_pt.tsv", "ejemplos.tsv"]
patron = re.compile(r"^(v\.|ver|veja|cf\.)\b|\b(ver|veja)\s+[a-zãẽĩõũỹáéíóú]", re.IGNORECASE)

print("Buscando remisiones en los archivos fuente...")
encontradas = []

for nombre in archivos:
    ruta = f.DIR_RESULTADOS / nombre
    if not ruta.exists():
        continue
    with open(ruta, "r", encoding="utf-8") as archivo:
        for num, linea in enumerate(archivo, 1):
            cols = linea.rstrip("\n").split("\t")
            if len(cols) >= 2 and cols[0] != "kaingang":
                if patron.search(cols[1]):
                    encontradas.append((nombre, num, cols[0], cols[1]))

print(f"\nTotal encontradas: {len(encontradas)}")
for arch, n, kg, pt in encontradas:
    print(f"[{arch} | Fila {n}] {kg} -> {pt}")