"""
codigo/restaurar_y_marcar_bien.py
Restaura el español completo y coloca 'origen_traduccion' en la 4ta columna.
"""

import os
import fase5_traduccion as f

REPARACIONES_FILE = f.DIR_RESULTADOS / "reparaciones_manuales.tsv"
ARCHIVO_FINAL = f.DIR_RESULTADOS / "trilingue.tsv"

# 1. Cargar las 13 reparaciones manuales con su kaingang como clave
reparaciones_map = {}
with open(REPARACIONES_FILE, "r", encoding="utf-8") as a:
    a.readline()
    for linea in a:
        p = linea.rstrip("\n").split("\t")
        if len(p) >= 4:
            reparaciones_map[p[1].strip()] = (p[2].strip(), p[3].strip())

print(f"Cargadas {len(reparaciones_map)} reparaciones manuales de referencia.")

# 2. Leer las filas originales completas desde ejemplos y glosas trilingües
filas = []

for nombre in ["ejemplos_trilingue.tsv", "glosas_trilingue.tsv"]:
    ruta = f.DIR_RESULTADOS / nombre
    with open(ruta, "r", encoding="utf-8") as a:
        cabecera = a.readline()
        for linea in a:
            p = linea.rstrip("\n").split("\t")
            if len(p) >= 2 and p[0] != "kaingang":
                kg = p[0].strip()
                pt = p[1].strip()
                es = p[2].strip() if len(p) > 2 else ""
                
                # Si es una de las 13 manuales, le inyectamos su portugués y español
                if kg in reparaciones_map:
                    pt_rep, es_rep = reparaciones_map[kg]
                    filas.append({"kg": kg, "pt": pt_rep, "es": es_rep, "origen": "manual"})
                else:
                    filas.append({"kg": kg, "pt": pt, "es": es, "origen": "traducción automática"})

# 3. Guardar trilingue.tsv con las 4 columnas exactas
with open(ARCHIVO_FINAL, "w", encoding="utf-8") as a:
    a.write("kaingang\tportugues\tespanol\torigen_traduccion\n")
    for r in filas:
        a.write(f"{r['kg']}\t{r['pt']}\t{r['es']}\t{r['origen']}\n")

mt_count = sum(1 for r in filas if r["origen"] == "traducción automática")
manual_count = sum(1 for r in filas if r["origen"] == "manual")

print(f"\n¡RESTAURACIÓN Y MARCADO EXITOSO!")
print(f"Total filas escritas         : {len(filas)}")
print(f"Columna D -> 'mt'            : {mt_count} (debe ser 6405)")
print(f"Columna D -> 'manual'        : {manual_count} (debe ser 13)")
print(f"Primera fila origen          : {filas[0]['origen']} (ahora es traducción automática)")
print(f"Primera fila español         : {filas[0]['es']}")