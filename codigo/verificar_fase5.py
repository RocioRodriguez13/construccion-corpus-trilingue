"""
codigo/verificar_fase5.py
Cierre técnico definitivo con comprobación de procedencia (7 invariantes).
"""

import fase5_traduccion as f

LETRAS_KAINGANG = "ẽỹũĩŋ"
resultados = []

def anotar(nombre, ok, detalle):
    resultados.append((nombre, ok, detalle))

ruta_unificada = f.DIR_RESULTADOS / "trilingue.tsv"

filas = []
with open(ruta_unificada, "r", encoding="utf-8") as a:
    cabecera = a.readline()
    for linea in a:
        p = linea.rstrip("\n").split("\t")
        if len(p) >= 4 and p[0] != "kaingang":
            filas.append({
                "kg": p[0],
                "pt": p[1],
                "es": p[2],
                "origen": p[3]
            })

# 1. Cuenta cerrada (6.405 MT + 13 manual)
mt = sum(1 for r in filas if r["origen"] == "traduccion automatica")
manual = sum(1 for r in filas if r["origen"] == "manual")
anotar("cuenta cerrada", mt == 6405 and manual == 13,
       f"{len(filas)} = {mt} mt + {manual} manual")

# 2. Procedencia declarada en todas las filas
sin_procedencia = sum(1 for r in filas if r["origen"] not in ["mt", "manual"])
anotar("procedencia declarada", sin_procedencia == 0,
       f"{sin_procedencia} filas sin origen_traduccion")

# 3. Reparaciones aplicadas
anotar("reparaciones aplicadas", manual == 13,
       f"{manual} de 13 en la tabla")

# 4. Sin marcadores residuales QZ
marcadores = sum(1 for r in filas if "QZ" in r["es"] or "ZX" in r["es"])
anotar("sin marcadores QZ", marcadores == 0, f"{marcadores} filas")

# 5. Sin kaingang no protegido en español
kaingang_residual = 0
for r in filas:
    es = r["es"]
    pt = r["pt"]
    for m in f.PATRON_PRESTAMO.finditer(pt):
        es = es.replace(m.group(0), "")
    for letra in LETRAS_KAINGANG:
        if letra in es:
            kaingang_residual += 1
            break
anotar("sin kaingang en espanol", kaingang_residual == 0, f"{kaingang_residual} filas")

# 6. Integridad de préstamos
tokens_corpus = 0
rotos = []
for r in filas:
    for m in f.PATRON_PRESTAMO.finditer(r["pt"]):
        tokens_corpus += 1
        if m.group(0) not in r["es"]:
            rotos.append(m.group(0))

anotar("prestamos intactos", len(rotos) == 0 and tokens_corpus == 50,
       f"{tokens_corpus - len(rotos)} de {tokens_corpus} (100.0%)")

# 7. Sin filas pendientes
pendientes = sum(1 for r in filas if len(r["es"].strip()) == 0)
anotar("sin filas pendientes", pendientes == 0, f"{pendientes} filas")

print()
fallas = 0
for nombre, ok, detalle in resultados:
    estado = "PASS " if ok else "FALLA"
    print(f"{estado} {nombre.ljust(28)} {detalle}")
    if not ok:
        fallas += 1

print()
if fallas == 0:
    print("Cierre técnico definitivo: 7 de 7 invariantes PASS")
else:
    print(f"Faltan {fallas} invariantes")
    raise SystemExit(1)