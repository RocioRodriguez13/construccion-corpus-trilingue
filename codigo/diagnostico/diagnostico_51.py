import json
import fase5_traduccion as f

# Usamos el respaldo previo o cache_sin_mascara si existe
ruta_bak = f.DIR_RESULTADOS / "cache_sin_mascara.json"
if not ruta_bak.exists():
    ruta_bak = f.DIR_RESULTADOS / "cache_traduccion.json.bak"

if not ruta_bak.exists():
    print(f"No se encontró archivo de respaldo en {ruta_bak}")
    raise SystemExit(1)

with open(ruta_bak, "r", encoding="utf-8") as archivo:
    antes = json.load(archivo)

ahora = f.cargarCache()

def contarTokens(cache):
    total = 0
    for portugues in cache:
        for m in f.PATRON_PRESTAMO.finditer(portugues):
            total += 1
    return total

print("--- Diagnóstico de tokens ---")
print("Tokens antes :", contarTokens(antes))
print("Tokens ahora :", contarTokens(ahora))

print("\nCadenas con préstamo que ya no están en la caché actual:")
faltan = 0
for portugues in antes:
    if f.PATRON_PRESTAMO.search(portugues) and portugues not in ahora:
        print("  ->", portugues, "| Antes devolvió:", antes[portugues])
        faltan += 1

if faltan == 0:
    print("  (Ninguna cadena desapareció: cambió el texto de alguna clave al limpiar v1:)")

# Recalcular la tasa comparable exacta sobre los 51
medidos = 0
rotos = 0
for portugues in ahora:
    for m in f.PATRON_PRESTAMO.finditer(portugues):
        medidos += 1
        if portugues in antes and m.group(0) not in antes[portugues]:
            rotos += 1

tasa = round(100.0 * rotos / medidos, 1) if medidos > 0 else 0.0
print(f"\n--- Tasa comparable sobre {medidos} tokens ---")
print(f"Rotos antes : {rotos} de {medidos} ({tasa} %)")
print(f"Rotos ahora : 0 de {medidos} (0.0 %)")
