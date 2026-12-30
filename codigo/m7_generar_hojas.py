"""
codigo/m7_generar_hojas.py
Genera las hojas de revisión manual de M7 a ciegas.
"""

import random
import fase5_traduccion as f

SEMILLA = 20261103
N_MUESTRA_COBERTURA = 100

# 1. Cargar motivos del detector (los 279 flags)
detector_flags = {}
for ruta in [f.DIR_RESULTADOS / "revision_ejemplos.tsv", f.DIR_RESULTADOS / "revision_glosas.tsv"]:
    if ruta.exists():
        with open(ruta, "r", encoding="utf-8") as a:
            a.readline() # saltar cabecera
            for linea in a:
                p = linea.rstrip("\n").split("\t")
                if len(p) >= 4:
                    pt = p[3]
                    motivo = p[1]
                    detector_flags[pt] = motivo

print(f"Total flags detectados: {len(detector_flags)} (debe ser 279)")

# 2. Cargar todas las filas de trilingue.tsv (6.418)
filas = []
with open(f.DIR_RESULTADOS / "trilingue.tsv", "r", encoding="utf-8") as a:
    cabecera = a.readline()
    for linea in a:
        partes = linea.rstrip("\n").split("\t")
        if len(partes) >= 2 and partes[0] != "kaingang":
            kg = partes[0]
            pt = partes[1]
            es = partes[2] if len(partes) > 2 else ""
            filas.append({"kaingang": kg, "portugues": pt, "espanol": es})

marcadas = []
limpias = []

for r in filas:
    pt = r["portugues"]
    if pt in detector_flags:
        r["motivo"] = detector_flags[pt]
        marcadas.append(r)
    else:
        r["motivo"] = ""
        limpias.append(r)

print(f"Marcadas (estrato precisión): {len(marcadas)} | Limpias: {len(limpias)}")

# 3. Barajar y generar m7_precision.tsv (revisión a ciegas)
random.seed(SEMILLA)
random.shuffle(marcadas)

with open(f.DIR_RESULTADOS / "m7_precision.tsv", "w", encoding="utf-8") as archivo:
    archivo.write("id\tkaingang\tportugues\tespanol\tveredicto\tnota\n")
    for numero, fila in enumerate(marcadas, 1):
        archivo.write(f"P{numero}\t{fila['kaingang']}\t{fila['portugues']}\t{fila['espanol']}\t\t\n")

# 4. Muestra de cobertura (100 filas independientes al azar)
random.seed(SEMILLA + 1)
muestra = random.sample(limpias, N_MUESTRA_COBERTURA)

with open(f.DIR_RESULTADOS / "m7_cobertura.tsv", "w", encoding="utf-8") as archivo:
    archivo.write("id\tkaingang\tportugues\tespanol\tveredicto\tnota\n")
    for numero, fila in enumerate(muestra, 1):
        archivo.write(f"C{numero}\t{fila['kaingang']}\t{fila['portugues']}\t{fila['espanol']}\t\t\n")

# 5. Archivo con las categorías del detector (para cruzar al final)
with open(f.DIR_RESULTADOS / "m7_categorias_detector.tsv", "w", encoding="utf-8") as archivo:
    archivo.write("id\tcategoria_detector\n")
    for numero, fila in enumerate(marcadas, 1):
        archivo.write(f"P{numero}\t{fila['motivo']}\n")

print(f"\n¡Listo! Generadas {len(marcadas)} filas en m7_precision.tsv y {len(muestra)} en m7_cobertura.tsv")