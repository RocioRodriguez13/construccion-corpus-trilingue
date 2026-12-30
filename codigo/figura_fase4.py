"""
FIGURAS — Fase 4: composición del corpus

figura_composicion_corpus.png   glosas y ejemplos, con las remisiones aparte
figura_composicion_datos.csv
"""

import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from comun import DIR_FIGURAS
from fase4_corpus import (
    cargarEntradas,
    construirEjemplos,
    construirGlosasKgPt,
    construirGlosasPtKg,
)

COLOR_GLOSA = "#8c2f2f"
COLOR_EJEMPLO = "#2f5f7a"
COLOR_EXCLUIDO = "#8a8a8a"
COLOR_HUERFANO = "#c98b2f"


def numero(valor):
    return "{:,}".format(valor).replace(",", ".")


def figura(glosasKgPt, glosasPtKg, ejemplos, incompletos, remissoes):
    fig, (ejeA, ejeB) = plt.subplots(1, 2, figsize=(12, 5))

    # Panel A: glosas
    etiquetasA = ["Kg-Pt", "Pt-Kg", "Remisiones\n(excluidas)"]
    valoresA = [len(glosasKgPt), len(glosasPtKg), len(remissoes)]
    coloresA = [COLOR_GLOSA, COLOR_EJEMPLO, COLOR_EXCLUIDO]

    posicionesA = list(range(len(etiquetasA)))
    ejeA.bar(posicionesA, valoresA, color=coloresA, edgecolor="black",
             linewidth=0.6, width=0.55)

    maximoA = max(valoresA)
    for i in posicionesA:
        ejeA.text(posicionesA[i], valoresA[i] + maximoA * 0.02,
                  numero(valoresA[i]), ha="center", va="bottom", fontsize=9.5)

    ejeA.set_xticks(posicionesA)
    ejeA.set_xticklabels(etiquetasA, fontsize=9)
    ejeA.set_ylim(0, maximoA * 1.18)
    ejeA.set_ylabel("Pares lema -> traducción")
    ejeA.set_title("Glosas léxicas", fontsize=10.5)

    # Panel B: ejemplos
    etiquetasB = ["Completos", "Kaingang\nsin portugués", "Portugués\nsin kaingang"]
    valoresB = [len(ejemplos), 0, 0]
    for par in incompletos:
        if len(par["kaingang"]) > 0:
            valoresB[1] = valoresB[1] + 1
        else:
            valoresB[2] = valoresB[2] + 1
    coloresB = [COLOR_GLOSA, COLOR_HUERFANO, COLOR_EXCLUIDO]

    posicionesB = list(range(len(etiquetasB)))
    ejeB.bar(posicionesB, valoresB, color=coloresB, edgecolor="black",
             linewidth=0.6, width=0.55)

    maximoB = max(valoresB)
    for i in posicionesB:
        ejeB.text(posicionesB[i], valoresB[i] + maximoB * 0.02,
                  numero(valoresB[i]), ha="center", va="bottom", fontsize=9.5)

    ejeB.set_xticks(posicionesB)
    ejeB.set_xticklabels(etiquetasB, fontsize=9)
    ejeB.set_ylim(0, maximoB * 1.18)
    ejeB.set_ylabel("Pares de ejemplo")
    ejeB.set_title("Ejemplos de oración", fontsize=10.5)

    for eje in [ejeA, ejeB]:
        eje.spines["top"].set_visible(False)
        eje.spines["right"].set_visible(False)
        eje.grid(axis="y", linestyle=":", color="#cccccc")
        eje.set_axisbelow(True)

    fig.suptitle("Composición del corpus extraído del diccionario", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.93])

    salida = DIR_FIGURAS / "figura_composicion_corpus.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)

    csvSalida = DIR_FIGURAS / "figura_composicion_datos.csv"
    with open(csvSalida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["componente", "pares"])
        escritor.writerow(["glosas_kg_pt", len(glosasKgPt)])
        escritor.writerow(["glosas_pt_kg", len(glosasPtKg)])
        escritor.writerow(["remisiones_excluidas", len(remissoes)])
        escritor.writerow(["ejemplos_completos", len(ejemplos)])
        escritor.writerow(["kaingang_sin_portugues", valoresB[1]])
        escritor.writerow(["portugues_sin_kaingang", valoresB[2]])

    return salida, csvSalida


if __name__ == "__main__":
    entradas = cargarEntradas()

    ejemplos, incompletos = construirEjemplos(entradas)
    glosasKgPt, remissoes, _ = construirGlosasKgPt(entradas)
    glosasPtKg, _ = construirGlosasPtKg(entradas)

    print("Figura:", figura(glosasKgPt, glosasPtKg, ejemplos,
                           incompletos, remissoes))