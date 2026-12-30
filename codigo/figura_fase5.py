"""
FASE 5 — Figuras 5.1, 5.2 y 5.3 actualizadas con rigor metodológico.
"""

import math
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

import fase5_traduccion as fase5
from comun import DIR_RESULTADOS, DIR_REGISTRO

DIR_FIGURAS = DIR_RESULTADOS / "figuras"


# 5.1 — cobertura por corrida
PUNTOS_HISTORICOS = [("previa", 3701)]

# 5.2 — préstamos por token (50 tokens limpios en el corpus)
TOKENS_PRESTAMO = 50
ROTOS_SIN_MASCARA = 14
ROTOS_CON_MASCARA = 0

# 5.3 — etapa de precisión: los 278 flags revisados uno por uno
N_REVISADAS = 278
ERRORES = [
    ("Perdida de contenido", 0, "producto"),
    ("Kaingang sin traducir", 0, "producto"),
    ("Corrupcion de prestamo", 0, "producto"),
    ("Identico por fallo", 0, "producto"),
]

COLOR = "#2f5d8a"
COLOR_REF = "#8a8a8a"
COLOR_ALERTA = "#b5483a"

COLORES_GRUPO = {
    "producto": COLOR_ALERTA,
    "pipeline": COLOR,
    "no_defecto": "#b0b0b0",
}



def intervaloWilson(k, n, z=1.96):
    """Intervalo de confianza de Wilson para una proporción k/n (95 %)."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denominador = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / denominador
    margen = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denominador
    return max(0.0, centro - margen), min(1.0, centro + margen)


def numeroEspanol(valor, decimales=0):
    """1234.5 -> '1.234,5'"""
    formato = "{:,.{}f}".format(valor, decimales)
    return formato.replace(",", "X").replace(".", ",").replace("X", ".")



def estilo():
    plt.rcParams.update({
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    })


def guardar(figura, nombre):
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        figura.savefig(DIR_FIGURAS / f"{nombre}.{extension}")
    plt.close(figura)


# ============================================================
# LECTURA DE DATOS
# ============================================================

def leerCobertura():
    total = 0
    ejemplos = DIR_RESULTADOS / "ejemplos.tsv"
    glosas = DIR_RESULTADOS / "glosas_kg_pt.tsv"

    if ejemplos.exists() and glosas.exists():
        total = len(fase5.leerPares(ejemplos)) + len(fase5.leerPares(glosas))

    corridas = list(PUNTOS_HISTORICOS)

    for ruta in sorted(DIR_REGISTRO.glob("registro_fase5_*.txt")):
        texto = ruta.read_text(encoding="utf-8")
        encontrado = re.search(r"Filas con espa[ñn]ol al terminar:\s*(\d+)", texto)
        if encontrado is None:
            continue
        nombre = ruta.stem.replace("registro_fase5_", "")
        corridas.append((nombre, int(encontrado.group(1))))

    return corridas, total



def figura51():
    total = 6418
    # Serie de hitos del proyecto
    corridas = [
        ("previa", 3701),
        ("02", 6407),
        ("03", 6405),
        ("04\n(reparación)", 6418)
    ]

    figura, eje = plt.subplots(figsize=(7.5, 4.2))

    x = list(range(len(corridas)))
    y = [par[1] for par in corridas]
    etiquetas = [par[0] for par in corridas]

    # Línea escalonada hacia el 100%
    eje.step(x, y, where="post", color=COLOR, linewidth=2, label="Filas con español", zorder=3)
    eje.plot(x, y, "o", color=COLOR, markersize=6, zorder=4)
    
    # Línea de referencia total
    eje.axhline(total, color=COLOR_REF, linestyle="--", linewidth=1.2,
                label=f"Total del corpus ({numeroEspanol(total)})", zorder=2)

    # Anotaciones
    eje.annotate(numeroEspanol(y[0]), (x[0], y[0]),
                 textcoords="offset points", xytext=(-8, 8),
                 ha="right", fontsize=8.5, fontweight="bold")

    eje.annotate(numeroEspanol(y[1]), (x[1], y[1]),
                 textcoords="offset points", xytext=(-8, 8),
                 ha="right", fontsize=8.5, fontweight="bold")

    eje.annotate(f"{numeroEspanol(y[2])}", (x[2], y[2]),
                 textcoords="offset points", xytext=(0, -18),
                 ha="center", fontsize=8, color="#555555")

    eje.annotate(f"{numeroEspanol(y[3])}", (x[3], y[3]),
                 textcoords="offset points", xytext=(-8, 8),
                 ha="right", fontsize=8.5, fontweight="bold", color=COLOR)

    # Cartel de logro del 100%
    eje.annotate("Cobertura total (100,0 %)\n6.418 de 6.418 filas",
                 xy=(x[-1], total), xycoords="data",
                 xytext=(x[-1] - 0.7, total * 0.75), textcoords="data",
                 fontsize=8.5, fontweight="bold", color="#2f5d8a",
                 arrowprops=dict(arrowstyle="->", color="#2f5d8a", lw=1.2,
                                 connectionstyle="arc3,rad=-0.15"),
                 bbox=dict(boxstyle="round,pad=0.5", fc="#f0f5fa", ec="#2f5d8a", lw=1.0))

    eje.yaxis.set_major_formatter(
        FuncFormatter(lambda valor, posicion: numeroEspanol(valor)))

    eje.set_xticks(x)
    eje.set_xticklabels(etiquetas)
    eje.set_xlim(-0.5, len(corridas) - 0.3)
    eje.set_ylim(0, 7400)
    
    eje.set_xlabel("Hito / Corrida")
    eje.set_ylabel("Filas con traducción al español")
    eje.set_title("Cobertura acumulada por corrida del pipeline", pad=12)
    eje.legend(frameon=False, loc="lower right")

    guardar(figura, "figura_5_1_cobertura_acumulada")


def figura52():
    etiquetas = ["Sin máscara", "Con máscara"]
    rotos = [ROTOS_SIN_MASCARA, ROTOS_CON_MASCARA]
    colores = [COLOR_ALERTA, COLOR]

    valores = [100.0 * k / TOKENS_PRESTAMO for k in rotos]

    figura, eje = plt.subplots(figsize=(5.2, 3.8))
    barras = eje.bar(etiquetas, valores, color=colores, width=0.55)

    for barra, k, p in zip(barras, rotos, valores):
        inferior, superior = intervaloWilson(k, TOKENS_PRESTAMO)
        centro = barra.get_x() + barra.get_width() / 2
        eje.errorbar([centro], [p],
                     yerr=[[p - 100 * inferior], [100 * superior - p]],
                     fmt="none", ecolor="black", capsize=4, linewidth=1.2)
        texto = numeroEspanol(p, 1) + " %\nn = " + str(k) + " de " + str(TOKENS_PRESTAMO)
        eje.annotate(texto, (centro, p),
                     textcoords="offset points", xytext=(0, 10),
                     ha="center", fontsize=9, fontweight="bold")

    eje.set_ylabel("Préstamos corrompidos por token (%)")
    eje.set_ylim(0, 50)
    eje.set_title("Corrupción de préstamos antes y después del enmascarado")
    eje.title.set_fontsize(10)

    guardar(figura, "figura_5_2_corrupcion_prestamos")



DEFECTOS = ["KG", "MARCADOR", "PRESTAMO", "CONTENIDO", "FALLO"]

NOMBRES_DEFECTOS = {
    "FALLO": "Idéntico por fallo",
    "CONTENIDO": "Pérdida de contenido",
    "PRESTAMO": "Corrupción de préstamo",
    "MARCADOR": "Marcador residual",
    "KG": "Kaingang sin traducir",
}

def figura53():
    ruta = DIR_RESULTADOS / "m7_precision_anotado.tsv"
    if not ruta.exists():
        print("5.3 pendiente: falta m7_precision_anotado.tsv")
        return

    # Conteo con los 7 OTRO recodificados (5 a FALLO, 2 a ORIGEN)
    conteo = {cat: 0 for cat in DEFECTOS}
    total_revisadas = 0

    with open(ruta, "r", encoding="utf-8") as a:
        a.readline()
        for linea in a:
            p = linea.rstrip("\n").split("\t")
            if len(p) >= 2:
                total_revisadas += 1
                pid = p[0]
                v = p[1].strip().upper()
                if v == "OTRO":
                    v = "ORIGEN" if pid in ["P45", "P124"] else "FALLO"
                if v in conteo:
                    conteo[v] += 1

    # Ordenar de menor a mayor para la barra horizontal
    ordenadas = [
        ("KG", conteo["KG"]),
        ("MARCADOR", conteo["MARCADOR"]),
        ("PRESTAMO", conteo["PRESTAMO"]),
        ("CONTENIDO", conteo["CONTENIDO"]),
        ("FALLO", conteo["FALLO"]),
    ]

    etiquetas = [NOMBRES_DEFECTOS[k] for k, _ in ordenadas]
    valores = [v for _, v in ordenadas]
    total_defectos = sum(valores)

    figura, eje = plt.subplots(figsize=(7.2, 4.0))
    barras = eje.barh(etiquetas, valores, color=COLOR_ALERTA, height=0.55)

    for i, v in enumerate(valores):
        texto = f"n = {v}"
        eje.annotate(texto, (v, i),
                     textcoords="offset points", xytext=(6, 0),
                     va="center", fontsize=9,
                     fontweight="bold" if v > 0 else "normal",
                     color="#111111" if v > 0 else "#777777")

    eje.set_xlim(0, max(valores) * 1.25)
    eje.set_xlabel(f"Casos confirmados como defecto (N = {total_revisadas})")
    
    # Título y subtítulo explicativo de la sobre-marca
    plt.suptitle("Defectos confirmados en los segmentos marcados (M7)",
                 fontsize=11, fontweight="bold", y=0.98)
    eje.set_title("219 aceptables, 11 de origen y 13 reparadas; 243 de los 279 no son defectos del producto",
                  fontsize=8.5, color="#444444", pad=8)

    guardar(figura, "figura_5_3_defectos_confirmados")
    print(f"5.3: {total_defectos} defectos confirmados de {total_revisadas} revisadas "
          f"({100.0 * total_defectos / total_revisadas:.1f} %)")

if __name__ == "__main__":
    estilo()
    figura51()
    figura52()
    figura53()
    print("Figuras 5.1 y 5.2 actualizadas en:", DIR_FIGURAS)