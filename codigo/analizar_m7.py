import fase5_traduccion as f
from openpyxl import load_workbook

# Rendimiento de identico_probable según longitud
detector = {}
with open(f.DIR_RESULTADOS / "m7_categorias_detector.tsv", "r", encoding="utf-8") as a:
    a.readline()
    for linea in a:
        p = linea.rstrip("\n").split("\t")
        if len(p) >= 2:
            detector[p[0]] = p[1]

libro = load_workbook(f.DIR_RESULTADOS / "m7_precision_CLASIFICACION.xlsx", read_only=True)
hoja = libro.active

largas = 0
aciertos_largas = 0
cortas = 0
aciertos_cortas = 0

for numero, celdas in enumerate(hoja.iter_rows(values_only=True), 1):
    if numero == 1:
        continue
    ident = str(celdas[0]).strip()
    pt = "" if celdas[2] is None else str(celdas[2])
    veredicto = str(celdas[4]).strip().upper() if len(celdas) > 4 and celdas[4] else ""
    
    # Recodificación de los 7 OTRO
    if veredicto == "OTRO":
        if ident in ["P45", "P124"]:
            veredicto = "ORIGEN"
        else:
            veredicto = "FALLO"
            
    es_defecto = veredicto in ["KG", "MARCADOR", "FALLO", "CONTENIDO", "PRESTAMO"]
    
    if detector.get(ident) == "identico_probable":
        if len(pt.split()) >= 4:
            largas += 1
            if es_defecto:
                aciertos_largas += 1
        else:
            cortas += 1
            if es_defecto:
                aciertos_cortas += 1

libro.close()

print("=== RENDIMIENTO DE identico_probable SEGÚN LONGITUD ===")
print(f"En oraciones (>= 4 palabras) : {largas} marcadas -> {aciertos_largas} defectos confirmados ({100.0*aciertos_largas/largas:.1f}%)" if largas else "0")
print(f"En glosas cortas (< 4 palabras): {cortas} marcadas -> {aciertos_cortas} defectos confirmados ({100.0*aciertos_cortas/cortas:.1f}%)" if cortas else "0")