"""
guardar_figura_muestra.py
Genera una muestra aleatoria reproducible de 10 registros del corpus trilingüe
(oraciones + glosas) sin que ningún texto quede cortado.
"""

from pathlib import Path
import random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 1. Localizar archivos
if Path("figuras").exists():
    dir_figuras = Path("figuras")
    ruta_tsv = Path("resultados/trilingue.tsv")
else:
    dir_figuras = Path("../figuras")
    ruta_tsv = Path("../resultados/trilingue.tsv")

dir_figuras.mkdir(exist_ok=True)

if not ruta_tsv.exists():
    print(f"Error: No se encontró {ruta_tsv}")
    raise SystemExit(1)

# 2. Leer todas las filas del corpus
oraciones_mt = []
glosas_mt = []
manuales = []

with open(ruta_tsv, "r", encoding="utf-8") as f:
    cabecera = f.readline()
    for num, linea in enumerate(f):
        p = linea.rstrip("\n").split("\t")
        if len(p) >= 4:
            kg, pt, es, origen = p[0].strip(), p[1].strip(), p[2].strip(), p[3].strip()
            
            # Normalizar procedencia para mostrar prolijo
            if "manual" in origen.lower():
                etiqueta = "MANUAL"
            else:
                etiqueta = "TRADUCCIÓN\nAUTOMÁTICA"
                
            item = [kg, pt, es, etiqueta]
            
            if "manual" in origen.lower():
                manuales.append(item)
            elif num < 3203: # Primera mitad: oraciones
                oraciones_mt.append(item)
            else: # Segunda mitad: glosas
                glosas_mt.append(item)

# 3. Muestreo aleatorio reproducible (Semilla fija 42)
random.seed(42)
# Tomamos 5 oraciones al azar, 4 glosas al azar y 1 manual
muestra_oraciones = random.sample(oraciones_mt, 5)
muestra_glosas = random.sample(glosas_mt, 4)
muestra_manual = random.sample(manuales, 1)

# Unimos y barajamos los 10 ejemplos finales
filas_finales = muestra_oraciones + muestra_glosas + muestra_manual
random.shuffle(filas_finales)

# 4. Función de salto de línea inteligente
def envolver(txt, limite=30):
    palabras = txt.split()
    lineas, act = [], []
    longitud = 0
    for p in palabras:
        if longitud + len(p) + 1 <= limite:
            act.append(p)
            longitud += len(p) + 1
        else:
            lineas.append(" ".join(act))
            act = [p]
            longitud = len(p)
    if act:
        lineas.append(" ".join(act))
    return "\n".join(lineas)

datos_tabla = []
for r in filas_finales:
    datos_tabla.append([
        envolver(r[0], 28),
        envolver(r[1], 30),
        envolver(r[2], 30),
        r[3]
    ])

cabeceras = ["Kaingang (Fuente)", "Portugués (Original)", "Español (Derivado)", "Procedencia"]

# 5. Dibujar tabla ampliada y espaciosa
fig, ax = plt.subplots(figsize=(11.5, 7.5), dpi=300)
ax.axis("off")

# Anchos de columna proporcionales (la procedencia ahora tiene 0.18 para no cortarse)
tabla = ax.table(
    cellText=datos_tabla,
    colLabels=cabeceras,
    cellLoc="left",
    colLoc="left",
    loc="center",
    colWidths=[0.27, 0.28, 0.28, 0.17]
)

tabla.auto_set_font_size(False)
tabla.set_fontsize(8.5)
tabla.scale(1.0, 1.8)

# Colores y bordes elegantes
COLOR_HEADER = "#1b365d"
for col_idx in range(len(cabeceras)):
    c = tabla[0, col_idx]
    c.set_facecolor(COLOR_HEADER)
    c.get_text().set_color("white")
    c.get_text().set_weight("bold")
    c.set_height(0.08)

for r_idx in range(1, len(datos_tabla) + 1):
    bg = "#f9fafb" if r_idx % 2 == 0 else "#ffffff"
    for col_idx in range(len(cabeceras)):
        c = tabla[r_idx, col_idx]
        c.set_facecolor(bg)
        c.set_edgecolor("#e5e7eb")
        if col_idx == 3:
            c.get_text().set_weight("bold")
            if "MANUAL" in c.get_text().get_text():
                c.get_text().set_color("#8a3b2f") # Bordó/rojo para manual
            else:
                c.get_text().set_color("#1b365d") # Azul oscuro para automática

plt.title("Muestra aleatoria representativa de 10 registros del Corpus Trilingüe (Semilla: 42)",
          fontsize=11.5, fontweight="bold", pad=16, color="#111111")

salida_png = dir_figuras / "figura_ejemplo_corpus.png"
salida_pdf = dir_figuras / "figura_ejemplo_corpus.pdf"

plt.savefig(salida_png, bbox_inches="tight")
plt.savefig(salida_pdf, bbox_inches="tight")
plt.close(fig)

print(f"¡Éxito! 10 ejemplos generados y guardados sin cortes en:")
print(f"  -> {salida_png.resolve()}")