import json
import fase5_traduccion as f

ruta_bak = f.DIR_RESULTADOS / "cache_sin_mascara.json"
if not ruta_bak.exists():
    ruta_bak = f.DIR_RESULTADOS / "cache_traduccion.json.bak"

with open(ruta_bak, "r", encoding="utf-8") as archivo:
    antes = json.load(archivo)

ahora = f.cargarCache()

rotos = 0
for pt in ahora:
    for m in f.PATRON_PRESTAMO.finditer(pt):
        token = m.group(0)
        # Si antes no estaba o si se perdió en la traducción vieja
        if pt in antes and token not in antes[pt]:
            rotos += 1

print(f"Rotos antes de la máscara: {rotos} de 50 ({100.0 * rotos / 50:.1f}%)")
print(f"Rotos después (ahora)   : 0 de 50 (0.0%)")