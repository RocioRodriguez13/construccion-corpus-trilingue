import re
import json
import fase5_traduccion as f

ruta_ejemplos = f.DIR_RESULTADOS / "ejemplos.tsv"

# 1. Limpiar el archivo origen ejemplos.tsv
filas_limpias = []
modificadas = 0

with open(ruta_ejemplos, "r", encoding="utf-8") as archivo:
    cabecera = archivo.readline()
    for linea in archivo:
        linea = linea.rstrip("\n")
        if not linea:
            continue
        partes = linea.split("\t")
        if len(partes) >= 2:
            kaingang = partes[0]
            portugues = partes[1]
            if "v1:" in portugues:
                portugues = re.sub(r"\s*v1:.*$", "", portugues).strip()
                modificadas += 1
            filas_limpias.append(f"{kaingang}\t{portugues}\n")

with open(ruta_ejemplos, "w", encoding="utf-8") as archivo:
    archivo.write(cabecera)
    archivo.writelines(filas_limpias)

print(f"Filas limpiadas en ejemplos.tsv: {modificadas}")

# 2. Borrar las entradas sucias de la cache
cache = f.cargarCache()
claves_sucias = [k for k in cache if "v1:" in k]
for k in claves_sucias:
    del cache[k]

f.guardarCache(cache)
print(f"Entradas con 'v1:' eliminadas de la caché: {len(claves_sucias)}")