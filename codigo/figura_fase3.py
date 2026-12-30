"""
FIGURAS — Fase 3: estructuración de entradas

Lee resultados/diccionario_entradas.json y genera en figuras/:
  figura_cobertura_entradas.png   cobertura de campos por parte
  figura_cobertura_datos.csv
  figura_categorias.png           etiquetas gramaticales más frecuentes
  figura_categorias_datos.csv
  figura_pares_ejemplo.png        estado de los pares kaingang/portugués
  figura_pares_datos.csv
"""

import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from comun import DIR_RESULTADOS, DIR_FIGURAS,PAGINA_INICIO,PAGINA_FIN

COLOR_KG_PT = "#8c2f2f"
COLOR_PT_KG = "#2f5f7a"
COLOR_UNO = "#8c2f2f"
COLOR_DOS = "#c98b2f"
COLOR_TRES = "#3f6b8a"


def cargarEntradas():
    ruta = DIR_RESULTADOS / "diccionario_entradas.json"
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


def numero(valor):
    return "{:,}".format(valor).replace(",", ".")


def porcentaje(parte, total):
    if total == 0:
        return 0.0
    return (parte / total) * 100


def filtrarParte(entradas, parte):
    grupo = []
    for e in entradas:
        if e["parte"] == parte:
            grupo.append(e)
    return grupo



def calcularCobertura(entradas):
    campos = ["categoria", "traduccion", "ejemplos", "subentradas"]
    nombres = ["Etiqueta", "Traducción", "Ejemplos", "Sub-entradas"]

    kgPt = filtrarParte(entradas, "Kg-Pt")
    ptKg = filtrarParte(entradas, "Pt-Kg")

    filas = []
    for i in range(len(campos)):
        campo = campos[i]
        conKg = 0
        for e in kgPt:
            if len(e[campo]) > 0:
                conKg = conKg + 1
        conPt = 0
        for e in ptKg:
            if len(e[campo]) > 0:
                conPt = conPt + 1
        filas.append({
            "campo": nombres[i],
            "kgPt": conKg,
            "ptKg": conPt,
            "kgPtPct": porcentaje(conKg, len(kgPt)),
            "ptKgPct": porcentaje(conPt, len(ptKg)),
        })
    return filas, len(kgPt), len(ptKg)


def figuraCobertura(filas, totalKgPt, totalPtKg):
    fig, eje = plt.subplots(figsize=(9.5, 5))

    posiciones = list(range(len(filas)))
    ancho = 0.36

    izquierda = []
    derecha = []
    for p in posiciones:
        izquierda.append(p - ancho / 2)
        derecha.append(p + ancho / 2)

    valoresKg = []
    valoresPt = []
    for fila in filas:
        valoresKg.append(fila["kgPtPct"])
        valoresPt.append(fila["ptKgPct"])

    eje.bar(izquierda, valoresKg, ancho, color=COLOR_KG_PT,
            edgecolor="black", linewidth=0.6,
            label="Kg-Pt (" + numero(totalKgPt) + " entradas)")
    eje.bar(derecha, valoresPt, ancho, color=COLOR_PT_KG,
            edgecolor="black", linewidth=0.6,
            label="Pt-Kg (" + numero(totalPtKg) + " entradas)")

    for i in posiciones:
        eje.text(izquierda[i], valoresKg[i] + 1.5,
                 "%.0f %%" % valoresKg[i], ha="center", va="bottom", fontsize=8.5)
        eje.text(derecha[i], valoresPt[i] + 1.5,
                 "%.0f %%" % valoresPt[i], ha="center", va="bottom", fontsize=8.5)

    eje.set_xticks(posiciones)
    eje.set_xticklabels([f["campo"] for f in filas], fontsize=10)
    eje.set_ylim(0, 112)
    eje.set_ylabel("Entradas con el campo completo (%)")
    eje.set_title(
        "Cobertura de campos en la estructuración de entradas",
        fontsize=11,
    )

    eje.spines["top"].set_visible(False)
    eje.spines["right"].set_visible(False)
    eje.grid(axis="y", linestyle=":", color="#cccccc")
    eje.set_axisbelow(True)
    eje.legend(fontsize=8.5, frameon=False, loc="upper right")

    fig.tight_layout()
    salida = DIR_FIGURAS / "figura_cobertura_entradas.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)

    csvSalida = DIR_FIGURAS / "figura_cobertura_datos.csv"
    with open(csvSalida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["campo", "kg_pt", "kg_pt_porcentaje",
                           "pt_kg", "pt_kg_porcentaje"])
        for fila in filas:
            escritor.writerow([
                fila["campo"], fila["kgPt"], round(fila["kgPtPct"], 2),
                fila["ptKg"], round(fila["ptKgPct"], 2),
            ])
    return salida, csvSalida


def calcularCategorias(entradas, maximo=15):
    conteo = {}
    sinCategoria = 0

    for e in entradas:
        categoria = e["categoria"]
        if len(categoria) == 0:
            sinCategoria = sinCategoria + 1
            continue
        if categoria in conteo:
            conteo[categoria] = conteo[categoria] + 1
        else:
            conteo[categoria] = 1

    ordenado = sorted(conteo.items(), key=lambda par: par[1], reverse=True)
    return ordenado[:maximo], sinCategoria, len(conteo)


def figuraCategorias(top, sinCategoria, distintas):
    etiquetas = []
    valores = []
    for categoria, cantidad in reversed(top):
        etiquetas.append(categoria)
        valores.append(cantidad)

    fig, eje = plt.subplots(figsize=(9.5, 6))
    posiciones = list(range(len(valores)))

    eje.barh(posiciones, valores, color=COLOR_UNO,
             edgecolor="black", linewidth=0.6)

    maximo = max(valores)
    for i in posiciones:
        eje.text(valores[i] + maximo * 0.012, i, numero(valores[i]),
                 va="center", fontsize=8.5)

    eje.set_yticks(posiciones)
    eje.set_yticklabels(etiquetas, fontsize=9)
    eje.set_xlim(0, maximo * 1.18)
    eje.set_xlabel("Entradas")
    eje.set_title(
        "Etiquetas gramaticales más frecuentes\n"
        + numero(distintas) + " etiquetas distintas; "
        + numero(sinCategoria) + " entradas sin etiqueta",
        fontsize=11,
    )

    eje.spines["top"].set_visible(False)
    eje.spines["right"].set_visible(False)
    eje.grid(axis="x", linestyle=":", color="#cccccc")
    eje.set_axisbelow(True)

    fig.tight_layout()
    salida = DIR_FIGURAS / "figura_categorias.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)

    csvSalida = DIR_FIGURAS / "figura_categorias_datos.csv"
    with open(csvSalida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["categoria", "entradas"])
        for categoria, cantidad in top:
            escritor.writerow([categoria, cantidad])
    return salida, csvSalida




def calcularPares(entradas):
    completos = 0
    sinPortugues = 0
    sinKaingang = 0

    for e in entradas:
        for par in e["ejemplos"]:
            tieneK = len(par["kaingang"]) > 0
            tieneP = len(par["portugues"]) > 0
            if tieneK and tieneP:
                completos = completos + 1
            elif tieneK:
                sinPortugues = sinPortugues + 1
            else:
                sinKaingang = sinKaingang + 1

    return completos, sinPortugues, sinKaingang


def figuraPares(completos, sinPortugues, sinKaingang):
    etiquetas = ["Completos", "Kaingang sin\nportugués", "Portugués sin\nkaingang"]
    valores = [completos, sinPortugues, sinKaingang]
    colores = [COLOR_KG_PT, COLOR_DOS, COLOR_TRES]

    fig, eje = plt.subplots(figsize=(8, 4.6))
    posiciones = list(range(len(etiquetas)))

    eje.bar(posiciones, valores, color=colores, edgecolor="black",
            linewidth=0.6, width=0.55)

    maximo = max(valores)
    if maximo == 0:
        maximo = 1
    for i in posiciones:
        eje.text(posiciones[i], valores[i] + maximo * 0.02, numero(valores[i]),
                 ha="center", va="bottom", fontsize=10)

    eje.set_xticks(posiciones)
    eje.set_xticklabels(etiquetas, fontsize=9.5)
    eje.set_ylim(0, maximo * 1.18)
    eje.set_ylabel("Pares de ejemplo")
    eje.set_title(
        "Estado de los pares de ejemplo extraídos\n"
        + numero(completos + sinPortugues + sinKaingang) + " pares en total",
        fontsize=11,
    )

    eje.spines["top"].set_visible(False)
    eje.spines["right"].set_visible(False)
    eje.grid(axis="y", linestyle=":", color="#cccccc")
    eje.set_axisbelow(True)

    fig.tight_layout()
    salida = DIR_FIGURAS / "figura_pares_ejemplo.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)

    csvSalida = DIR_FIGURAS / "figura_pares_datos.csv"
    with open(csvSalida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["estado", "pares"])
        escritor.writerow(["completos", completos])
        escritor.writerow(["kaingang_sin_portugues", sinPortugues])
        escritor.writerow(["portugues_sin_kaingang", sinKaingang])
    return salida, csvSalida

def calcularEntradasPorPagina(entradas):
    conteo = {}
    for e in entradas:
        pag = e["pagina_inicio"]
        if pag not in conteo:
            conteo[pag] = {"Kg-Pt": 0, "Pt-Kg": 0}
        conteo[pag][e["parte"]] = conteo[pag][e["parte"]] + 1
    return conteo


def figuraEntradasPorPagina(conteo):
    paginas = list(range(PAGINA_INICIO, PAGINA_FIN + 1))

    valoresKg = []
    valoresPt = []
    for pag in paginas:
        if pag in conteo:
            valoresKg.append(conteo[pag]["Kg-Pt"])
            valoresPt.append(conteo[pag]["Pt-Kg"])
        else:
            valoresKg.append(0)
            valoresPt.append(0)

    total = 0
    for valor in valoresKg:
        total = total + valor
    for valor in valoresPt:
        total = total + valor
    promedio = total / len(paginas)

    fig, eje = plt.subplots(figsize=(12, 4.6))

    eje.bar(paginas, valoresKg, color=COLOR_KG_PT, width=0.85, label="Kg-Pt")
    eje.bar(paginas, valoresPt, bottom=valoresKg, color=COLOR_PT_KG,
            width=0.85, label="Pt-Kg")
    eje.axhline(promedio, color="#444444", linestyle="--", linewidth=1,
                label="Promedio: %.1f" % promedio)
    eje.axvline(102.5, color="#888888", linestyle=":", linewidth=1)

    eje.set_xlabel("Página")
    eje.set_ylabel("Entradas")
    eje.set_title(
        "Distribución de entradas por página\n"
        + numero(total) + " entradas en "
        + str(len(paginas)) + " páginas del cuerpo",
        fontsize=11,
    )

    eje.spines["top"].set_visible(False)
    eje.spines["right"].set_visible(False)
    eje.grid(axis="y", linestyle=":", color="#cccccc")
    eje.set_axisbelow(True)
    eje.legend(fontsize=8.5, frameon=False, loc="upper right")

    fig.tight_layout()
    salida = DIR_FIGURAS / "figura_entradas_por_pagina.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)

    csvSalida = DIR_FIGURAS / "figura_entradas_por_pagina_datos.csv"
    with open(csvSalida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["pagina", "kg_pt", "pt_kg", "total"])
        for i in range(len(paginas)):
            escritor.writerow([
                paginas[i], valoresKg[i], valoresPt[i],
                valoresKg[i] + valoresPt[i],
            ])
    return salida, csvSalida



if __name__ == "__main__":

    print("Leyendo entradas estructuradas...")
    entradas = cargarEntradas()
    print("Entradas cargadas:", len(entradas))
    print()

    filas, totalKgPt, totalPtKg = calcularCobertura(entradas)
    print("Cobertura de campos")
    for fila in filas:
        print("  " + fila["campo"].ljust(16)
              + "Kg-Pt " + "%5.1f %%" % fila["kgPtPct"]
              + "  |  Pt-Kg " + "%5.1f %%" % fila["ptKgPct"])
    print()
    print("Figura 1:", figuraCobertura(filas, totalKgPt, totalPtKg))
    print()

    top, sinCategoria, distintas = calcularCategorias(entradas)
    print("Categorías distintas:", distintas)
    print("Entradas sin categoría:", sinCategoria)
    print("Figura 2:", figuraCategorias(top, sinCategoria, distintas))
    print()

    completos, sinPortugues, sinKaingang = calcularPares(entradas)
    print("Pares completos:", completos)
    print("Kaingang sin portugués:", sinPortugues)
    print("Portugués sin kaingang:", sinKaingang)
    print("Figura 3:", figuraPares(completos, sinPortugues, sinKaingang))
    conteoPaginas = calcularEntradasPorPagina(entradas)
    print("Figura 4:", figuraEntradasPorPagina(conteoPaginas))
