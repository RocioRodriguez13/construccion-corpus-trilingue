import fase5_traduccion as f

filas = []
with open(f.DIR_RESULTADOS / "trilingue.tsv", "r", encoding="utf-8") as a:
    a.readline()
    for linea in a:
        p = linea.rstrip("\n").split("\t")
        if len(p) >= 3:
            filas.append({"kg": p[0], "pt": p[1], "es": p[2]})

lemas = set()
oraciones = 0
glosas = 0

for fila in filas:
    kg = fila["kg"].strip()
    lemas.add(kg)
    # Si tiene 3 o más palabras en kaingang o portugués, es estructura oracional
    if len(kg.split()) >= 3 or len(fila["pt"].split()) >= 3:
        oraciones += 1
    else:
        glosas += 1

print("=== COMPOSICIÓN REAL DEL CORPUS ===")
print(f"Total de filas en trilingue.tsv : {len(filas)}")
print(f"Entradas / Lemas distintos      : {len(lemas)}")
print(f"Pares oracionales (sintácticos) : {oraciones} ({100.0 * oraciones / len(filas):.1f}%)")
print(f"Glosas léxicas (términos)       : {glosas} ({100.0 * glosas / len(filas):.1f}%)")