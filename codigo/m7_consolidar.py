"""
codigo/m7_consolidar.py
Consolida M7 con la categoría 'REPARADO' y estima la tasa del corpus MT.
"""

import random
from openpyxl import load_workbook
import fase5_traduccion as f

ARCHIVO_PRECISION = f.DIR_RESULTADOS / "m7_precision_CLASIFICACION.xlsx"
ARCHIVO_COBERTURA = f.DIR_RESULTADOS / "m7_cobertura_clasificacion.xlsx"
ARCHIVO_DETECTOR = f.DIR_RESULTADOS / "m7_categorias_detector.tsv"

DEFECTOS = ["KG", "MARCADOR", "FALLO", "CONTENIDO", "PRESTAMO"]
NO_DEFECTOS = ["REPARADO", "ORIGEN", "OK"]
VALIDOS = DEFECTOS + NO_DEFECTOS

TOTAL_CORPUS = 6418
MANUAL = 13
MT = TOTAL_CORPUS - MANUAL             # 6405
MARCADAS = 279
MARCADAS_MANUAL = 13
MARCADAS_MT = MARCADAS - MARCADAS_MANUAL  # 266

# Cargar las categorías del detector
detector = {}
if ARCHIVO_DETECTOR.exists():
    with open(ARCHIVO_DETECTOR, "r", encoding="utf-8") as arch:
        arch.readline()
        for linea in arch:
            partes = linea.rstrip("\n").split("\t")
            if len(partes) >= 2:
                detector[partes[0]] = partes[1]

def leerHojaXlsx(ruta):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    hoja = libro.active
    filas = []
    encabezado = []
    for numero, celdas in enumerate(hoja.iter_rows(values_only=True), 1):
        if numero == 1:
            for celda in celdas:
                encabezado.append(str(celda).strip().lower() if celda else "")
            continue
        fila = {}
        vacia = True
        for i, valor in enumerate(celdas):
            if i >= len(encabezado):
                break
            texto = "" if valor is None else str(valor).strip()
            fila[encabezado[i]] = texto
            if texto != "":
                vacia = False
        if not vacia:
            filas.append(fila)
    libro.close()
    return filas

def normalizar(filas, etiqueta):
    buenas = []
    problemas = []
    for fila in filas:
        bruto = fila.get("veredicto", "")
        codigo = bruto.strip().upper().replace(".", "")
        ident = fila.get("id", "?")
        
        # Las 13 reparadas pasan a ser formalmente REPARADO
        if detector.get(ident) == "sin_portugues":
            codigo = "REPARADO"
        elif codigo == "OTRO":
            if ident in ["P45", "P124"]:
                codigo = "ORIGEN"
            else:
                codigo = "FALLO"
                
        fila["veredicto"] = codigo
        if codigo == "":
            problemas.append((ident, "sin veredicto"))
        elif codigo not in VALIDOS:
            problemas.append((ident, "no reconocido: '" + bruto + "'"))
        else:
            buenas.append(fila)
    print(f"{etiqueta}: {len(filas)} filas, {len(buenas)} clasificadas")
    return buenas

def contar(filas):
    conteo = {}
    for fila in filas:
        codigo = fila["veredicto"]
        conteo[codigo] = conteo.get(codigo, 0) + 1
    return conteo

print("=== LECTURA ===")
precision = normalizar(leerHojaXlsx(ARCHIVO_PRECISION), "precision")
cobertura = normalizar(leerHojaXlsx(ARCHIVO_COBERTURA), "cobertura")

print("\n=== ESTRATO 1: PRECISION (censo) ===")
conteo1 = contar(precision)
for codigo in ["FALLO", "CONTENIDO", "ORIGEN", "OK", "REPARADO"]:
    print(f"  {codigo.ljust(12)}: {conteo1.get(codigo, 0)}")

d1 = sum(conteo1.get(k, 0) for k in DEFECTOS)
print(f"  defectos confirmados: {d1} de {MARCADAS} ({100.0 * d1 / MARCADAS:.1f}%)")

print("\n=== ESTRATO 2: COBERTURA (muestra) ===")
conteo2 = contar(cobertura)
for codigo in ["FALLO", "OK"]:
    print(f"  {codigo.ljust(12)}: {conteo2.get(codigo, 0)}")

k2 = conteo2.get("FALLO", 0)
n2 = len(cobertura)
N2 = MT - MARCADAS_MT  # 6139

assert MARCADAS_MT + N2 == MT, "los estratos no particionan el corpus MT"

estimado = d1 + N2 * (k2 / n2)
print("\n=== ESTIMACIÓN DEL CORPUS AUTOMÁTICO (MT) ===")
print(f"  Censo MT : {d1} en {MARCADAS_MT} marcadas MT (+ 13 manuales)")
print(f"  Muestra  : {k2} en {n2} -> extrapola a {N2 * k2 / n2:.1f} en {N2}")
print(f"  Total    : {estimado:.1f} de {MT} -> {100.0 * estimado / MT:.2f} %")

# Bootstrap
random.seed(20261103)
valores = [1 if f["veredicto"] in DEFECTOS else 0 for f in cobertura]
tasas = []
for _ in range(5000):
    remuestra = random.choices(valores, k=n2)
    total = d1 + N2 * (sum(remuestra) / n2)
    tasas.append(100.0 * total / MT)
tasas.sort()
print(f"  IC 95 %  : {tasas[125]:.2f} - {tasas[4874]:.2f} % (piso estructural: {100.0*d1/MT:.2f} %)")

print("\n=== MATRIZ: detector vs revision ===")
cruce = {}
for fila in precision:
    ident = fila["id"]
    clave = detector.get(ident, "sin categoria")
    if clave not in cruce:
        cruce[clave] = [0, 0, 0, 0] # defecto, ok, origen, reparado
    v = fila["veredicto"]
    if v in DEFECTOS:
        cruce[clave][0] += 1
    elif v == "OK":
        cruce[clave][1] += 1
    elif v == "ORIGEN":
        cruce[clave][2] += 1
    elif v == "REPARADO":
        cruce[clave][3] += 1

print(f"  {'categoria'.ljust(22)} defecto     ok  origen  reparado")
for clave, vals in cruce.items():
    print(f"  {clave.ljust(22)} {vals[0]:7d} {vals[1]:6d} {vals[2]:7d} {vals[3]:9d}")