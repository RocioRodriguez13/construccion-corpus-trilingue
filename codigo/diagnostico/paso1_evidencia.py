import json
import fase5_traduccion as f

# Leemos el respaldo previo a la purga (o la cache si tuviera los datos)
ruta_bak = str(f.RUTA_CACHE) + ".bak"
cache = {}

if f.os.path.exists(ruta_bak):
    with open(ruta_bak, "r", encoding="utf-8") as archivo:
        cache = json.load(archivo)
else:
    cache = f.cargarCache()

filas = []
for portugues in cache:
    for prestamo in f.prestamosPerdidos(portugues, cache[portugues]):
        filas.append((prestamo, portugues, cache[portugues]))

ruta_salida = f.DIR_RESULTADOS / "dano_sin_mascara.tsv"
with open(ruta_salida, "w", encoding="utf-8") as archivo:
    archivo.write("prestamo\tportugues\tespanol\n")
    for prestamo, portugues, espanol in filas:
        archivo.write(f"{prestamo}\t{portugues}\t{espanol}\n")

cadenas_unicas = len({x[1] for x in filas})
print(f"Tokens rotos: {len(filas)} en {cadenas_unicas} cadenas únicas.")
print(f"Archivo guardado en: {ruta_salida}")
