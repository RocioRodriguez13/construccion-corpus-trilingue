import fase5_traduccion as f

ruta_glosas = f.DIR_RESULTADOS / "glosas_kg_pt.tsv"

filas_nuevas = []
eliminadas = 0
kaingang_remisiones = {"jagkugmĩ", "negne", "nĩ"}

with open(ruta_glosas, "r", encoding="utf-8") as archivo:
    cabecera = archivo.readline()
    for linea in archivo:
        partes = linea.rstrip("\n").split("\t")
        if len(partes) >= 2:
            kg, pt = partes[0].strip(), partes[1].strip()
            # Si es una de las 3 remisiones
            if kg in kaingang_remisiones and pt.startswith("ver "):
                print(f"Eliminando remisión: [{kg}] -> [{pt}]")
                eliminadas += 1
                continue
        filas_nuevas.append(linea)

with open(ruta_glosas, "w", encoding="utf-8") as archivo:
    archivo.write(cabecera)
    archivo.writelines(filas_nuevas)

print(f"\nListo: {eliminadas} remisiones eliminadas de glosas_kg_pt.tsv")

# También limpiamos esas claves de la cache si existían
cache = f.cargarCache()
for pt_borrar in ["ver jagnẽ jumĩ", "ver nigne", "ver m nĩ"]:
    if pt_borrar in cache:
        del cache[pt_borrar]
f.guardarCache(cache)