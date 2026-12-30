"""
FIGURAS — Fase 1: recuperación de las vocales nasales del kaingang

Genera en figuras/:
  figura_nasales_antes_despues.png  estado del corpus antes y después
  figura_nasales_datos.csv          los números de esa figura
  figura_ejemplo_oracion.png        una línea real, cruda y corregida
  figura_fuentes_corrupcion.png     aporte de cada fuente tipográfica
  figura_fuentes_datos.csv          los números de esa figura

Base: cuerpo del diccionario, páginas 13 a 150 (definidas en comun.py).
"""

import csv

import pdfplumber
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from comun import (
    RUTA_PDF,
    DIR_FIGURAS,
    PAGINA_INICIO,
    PAGINA_FIN,
    MapeoSustitucion,
    CaracteresCorruptosOriginales,
    CaracteresCorregidos,
    corregirCaracteres,
)

COLOR_ANTES = "#953735"
COLOR_DESPUES = "#2f5f7a"
COLOR_SOPHIA = "#8c2f2f"
COLOR_OTRAS = "#8a8a8a"


# ============================================================
# VOCALES A GRAFICAR (derivadas del mapa)
# ============================================================

def armarVocalesDesdeElMapa():
    """
    Agrupa el mapa por nasal de destino: cada nasal junta sus glifos
    corruptos. Así la figura no puede desincronizarse del mapa.
    """
    grupos = {}
    for glifo, nasal in MapeoSustitucion.items():
        if nasal == "":
            continue
        clave = nasal.lower()
        if clave not in grupos:
            grupos[clave] = {"nasal": clave, "glifos": []}
        grupos[clave]["glifos"].append(glifo)

    vocales = []
    for clave in ["ẽ", "ĩ", "ũ", "ỹ"]:
        if clave in grupos:
            vocales.append(grupos[clave])
    return vocales


VOCALES = armarVocalesDesdeElMapa()




def extraerPalabras(rutaPdf, paginaInicio, paginaFin):
    """Extrae las palabras del cuerpo, con página, columna y altura."""
    palabras = []

    with pdfplumber.open(rutaPdf) as pdf:
        for numeroPagina, pagina in enumerate(pdf.pages, start=1):
            if numeroPagina < paginaInicio:
                continue
            if numeroPagina > paginaFin:
                continue

            mitad = pagina.width / 2

            for palabra in pagina.extract_words(extra_attrs=["fontname"]):
                if palabra["x0"] < mitad:
                    columna = 1
                else:
                    columna = 2

                palabras.append({
                    "texto": palabra["text"],
                    "fontname": palabra["fontname"],
                    "pagina": numeroPagina,
                    "columna": columna,
                    "top": palabra["top"],
                    "x0": palabra["x0"],
                })

    return palabras


def extraerTodasLasPalabras(rutaPdf):
    """Extrae el documento completo (para la figura de fuentes)."""
    palabras = []

    with pdfplumber.open(rutaPdf) as pdf:
        for numeroPagina, pagina in enumerate(pdf.pages, start=1):
            for palabra in pagina.extract_words(extra_attrs=["fontname"]):
                palabras.append({
                    "texto": palabra["text"],
                    "fontname": palabra["fontname"],
                    "pagina": numeroPagina,
                })

    return palabras


def contarCaracteres(palabras):
    """Cuenta cada carácter y el total, sin agregar espacios."""
    conteo = {}
    total = 0
    for palabra in palabras:
        for caracter in palabra["texto"]:
            total = total + 1
            if caracter in conteo:
                conteo[caracter] = conteo[caracter] + 1
            else:
                conteo[caracter] = 1
    return conteo, total


def corregirPalabras(palabras):
    """Aplica el mapa de la Fase 1 a una lista de palabras."""
    corregidas = []
    for palabra in palabras:
        copia = dict(palabra)
        copia["texto"] = corregirCaracteres(palabra["texto"])
        corregidas.append(copia)
    return corregidas


def numero(valor):
    """1234 -> '1.234'"""
    return "{:,}".format(valor).replace(",", ".")



def armarFilas(conteoCrudo, conteoLimpio):
    """Arma una fila por vocal, con los cuatro números que importan."""
    filas = []

    for vocal in VOCALES:
        nasal = vocal["nasal"]
        nasalMayuscula = nasal.upper()

        glifosAntes = 0
        glifosDespues = 0
        for glifo in vocal["glifos"]:
            glifosAntes = glifosAntes + conteoCrudo.get(glifo, 0)
            glifosDespues = glifosDespues + conteoLimpio.get(glifo, 0)

        nasalesAntes = conteoCrudo.get(nasal, 0) + conteoCrudo.get(nasalMayuscula, 0)
        nasalesDespues = conteoLimpio.get(nasal, 0) + conteoLimpio.get(nasalMayuscula, 0)

        filas.append({
            "vocal": nasal,
            "glifos": vocal["glifos"],
            "glifosAntes": glifosAntes,
            "glifosDespues": glifosDespues,
            "nasalesAntes": nasalesAntes,
            "nasalesDespues": nasalesDespues,
        })

    return filas


def etiquetarBarras(eje, posiciones, valores):
    maximo = max(valores)
    if maximo == 0:
        maximo = 1
    for i in range(len(posiciones)):
        if valores[i] == 0:
            texto = "0"
            color = "#999999"
        else:
            texto = numero(valores[i])
            color = "#222222"
        eje.text(
            posiciones[i],
            valores[i] + maximo * 0.02,
            texto,
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=color,
        )


def figuraNasales(filas, totalCaracteres, cantidadPaginas):
    fig, (ejeA, ejeB) = plt.subplots(1, 2, figsize=(12, 5.4))

    categorias = []
    for fila in filas:
        categorias.append(fila["vocal"] + "  (" + "/".join(fila["glifos"]) + ")")

    posiciones = list(range(len(filas)))
    ancho = 0.38

    izquierda = []
    derecha = []
    for p in posiciones:
        izquierda.append(p - ancho / 2)
        derecha.append(p + ancho / 2)

    # Panel A: glifos corruptos
    glifosAntes = []
    glifosDespues = []
    for fila in filas:
        glifosAntes.append(fila["glifosAntes"])
        glifosDespues.append(fila["glifosDespues"])

    ejeA.bar(izquierda, glifosAntes, ancho, color=COLOR_ANTES,
             edgecolor="black", linewidth=0.6, label="Antes del mapeo")
    ejeA.bar(derecha, glifosDespues, ancho, color=COLOR_DESPUES,
             edgecolor="black", linewidth=0.6, label="Después del mapeo")
    etiquetarBarras(ejeA, izquierda, glifosAntes)
    etiquetarBarras(ejeA, derecha, glifosDespues)

    ejeA.set_title("Glifos corruptos en la capa de texto", fontsize=10.5)
    ejeA.set_ylabel("Apariciones")
    ejeA.set_xticks(posiciones)
    ejeA.set_xticklabels(categorias, fontsize=9)
    ejeA.set_xlabel("Vocal nasal (glifos que la representan)")

    # Panel B: nasales correctas
    nasalesAntes = []
    nasalesDespues = []
    for fila in filas:
        nasalesAntes.append(fila["nasalesAntes"])
        nasalesDespues.append(fila["nasalesDespues"])

    ejeB.bar(izquierda, nasalesAntes, ancho, color=COLOR_ANTES,
             edgecolor="black", linewidth=0.6, label="Antes del mapeo")
    ejeB.bar(derecha, nasalesDespues, ancho, color=COLOR_DESPUES,
             edgecolor="black", linewidth=0.6, label="Después del mapeo")
    etiquetarBarras(ejeB, izquierda, nasalesAntes)
    etiquetarBarras(ejeB, derecha, nasalesDespues)

    ejeB.set_title("Vocales nasales del kaingang", fontsize=10.5)
    ejeB.set_xticks(posiciones)
    ejeB.set_xticklabels([f["vocal"] for f in filas], fontsize=11)
    ejeB.set_xlabel("Vocal nasal correcta")

    for eje in [ejeA, ejeB]:
        eje.spines["top"].set_visible(False)
        eje.spines["right"].set_visible(False)
        eje.grid(axis="y", linestyle=":", color="#cccccc")
        eje.set_axisbelow(True)
        eje.legend(fontsize=8.5, frameon=False)

    fig.suptitle(
        "Efecto del mapa de reemplazo sobre las vocales nasales\n"
        + numero(totalCaracteres) + " caracteres analizados en "
        + str(cantidadPaginas) + " páginas del cuerpo",
        fontsize=11,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.9])
    salida = DIR_FIGURAS / "figura_nasales_antes_despues.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)
    return salida


def escribirCsvNasales(filas):
    salida = DIR_FIGURAS / "figura_nasales_datos.csv"
    with open(salida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow([
            "vocal", "glifos_corruptos", "glifos_antes", "glifos_despues",
            "nasales_antes", "nasales_despues",
        ])
        for fila in filas:
            escritor.writerow([
                fila["vocal"],
                " ".join(fila["glifos"]),
                fila["glifosAntes"],
                fila["glifosDespues"],
                fila["nasalesAntes"],
                fila["nasalesDespues"],
            ])
    return salida




def armarLineas(palabras, tolerancia=3):
    """Agrupa palabras en líneas por página, columna y altura."""
    grupos = {}
    for palabra in palabras:
        clave = (palabra["pagina"], palabra["columna"])
        if clave in grupos:
            grupos[clave].append(palabra)
        else:
            grupos[clave] = [palabra]

    lineas = []
    for clave in grupos:
        pagina, columna = clave
        ordenadas = sorted(grupos[clave], key=lambda p: (p["top"], p["x0"]))

        actual = []
        referencia = None
        for palabra in ordenadas:
            if referencia is None:
                actual.append(palabra)
                referencia = palabra["top"]
            else:
                if abs(palabra["top"] - referencia) <= tolerancia:
                    actual.append(palabra)
                else:
                    lineas.append(armarLinea(pagina, columna, actual))
                    actual = [palabra]
                    referencia = palabra["top"]
        if len(actual) > 0:
            lineas.append(armarLinea(pagina, columna, actual))

    return lineas


def armarLinea(pagina, columna, palabras):
    ordenadas = sorted(palabras, key=lambda p: p["x0"])
    texto = " ".join(p["texto"] for p in ordenadas)
    return {
        "pagina": pagina,
        "columna": columna,
        "palabras": ordenadas,
        "texto": texto,
        "fuente": ordenadas[0]["fontname"],
    }


def elegirOracion(lineas):
    """
    Busca la línea con más glifos corruptos que todavía se lea como una
    oración: entre 4 y 14 palabras y no demasiado larga.
    """
    limites = [(14, 62), (18, 80)]

    for maximoPalabras, maximoCaracteres in limites:
        mejor = None
        mejorPuntaje = 0

        for linea in lineas:
            cantidadPalabras = len(linea["palabras"])
            if cantidadPalabras < 4 or cantidadPalabras > maximoPalabras:
                continue
            if len(linea["texto"]) > maximoCaracteres:
                continue

            corruptos = 0
            for caracter in linea["texto"]:
                if caracter in CaracteresCorruptosOriginales:
                    corruptos = corruptos + 1

            if corruptos > mejorPuntaje:
                mejorPuntaje = corruptos
                mejor = linea

        if mejor is not None and mejorPuntaje >= 2:
            return mejor, mejorPuntaje

    return None, 0


def dibujarTexto(eje, texto, resaltados, colorResalte, tamanoMaximo=19):
    """Dibuja el texto carácter por carácter, resaltando los del conjunto."""
    eje.set_xlim(0, 1)
    eje.set_ylim(0, 1)
    eje.axis("off")

    total = len(texto)
    if total == 0:
        return

    anchoPulgadas = eje.get_position().width * eje.figure.get_size_inches()[0]
    tamano = anchoPulgadas * 72.0 / (0.62 * total)
    if tamano > tamanoMaximo:
        tamano = tamanoMaximo
    if tamano < 7:
        tamano = 7

    for i in range(total):
        caracter = texto[i]
        if caracter in resaltados:
            color = colorResalte
            peso = "bold"
        else:
            color = "#222222"
            peso = "normal"

        eje.text(
            (i + 0.5) / total, 0.5, caracter,
            transform=eje.transAxes,
            ha="center", va="center",
            family="monospace",
            fontsize=tamano,
            fontweight=peso,
            color=color,
        )


def figuraOracion(linea, puntaje):
    textoOriginal = linea["texto"]
    textoCorregido = corregirCaracteres(textoOriginal)

    fig, (ejeArriba, ejeAbajo) = plt.subplots(2, 1, figsize=(11, 4.4))

    ejeArriba.set_title(
        "Capa de texto original — página " + str(linea["pagina"])
        + ", columna " + str(linea["columna"]),
        loc="left", fontsize=10,
    )
    dibujarTexto(ejeArriba, textoOriginal, CaracteresCorruptosOriginales, COLOR_ANTES)

    ejeAbajo.set_title("Después del mapa de reemplazo", loc="left", fontsize=10)
    dibujarTexto(ejeAbajo, textoCorregido, CaracteresCorregidos, COLOR_DESPUES)

    fig.text(
        0.01, 0.02,
        "En rojo: glifos mal mapeados por la familia KgK2SIL Sophia ("
        + str(puntaje) + " en esta línea). En azul: vocales nasales recuperadas.",
        fontsize=8.5, color="#555555",
    )

    fig.tight_layout(rect=[0, 0.05, 1, 1])
    salida = DIR_FIGURAS / "figura_ejemplo_oracion.png"
    fig.savefig(salida, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return salida




def contarPorFuente(palabras):
    """Cuenta glifos corruptos por familia tipográfica."""
    conteo = {}

    for palabra in palabras:
        glifos = 0
        for caracter in palabra["texto"]:
            if caracter in CaracteresCorruptosOriginales:
                glifos = glifos + 1
        if glifos == 0:
            continue

        nombre = palabra["fontname"].split("+")[-1]
        if nombre not in conteo:
            conteo[nombre] = {"glifos": 0, "palabras": 0,
                              "enCuerpo": 0, "fuera": 0}

        conteo[nombre]["glifos"] = conteo[nombre]["glifos"] + glifos
        conteo[nombre]["palabras"] = conteo[nombre]["palabras"] + 1

        if palabra["pagina"] < PAGINA_INICIO or palabra["pagina"] > PAGINA_FIN:
            conteo[nombre]["fuera"] = conteo[nombre]["fuera"] + glifos
        else:
            conteo[nombre]["enCuerpo"] = conteo[nombre]["enCuerpo"] + glifos

    return conteo


def figuraFuentes(conteo):
    filas = sorted(conteo.items(), key=lambda par: par[1]["glifos"])

    etiquetas = []
    valores = []
    colores = []
    for nombre, datos in filas:
        etiquetas.append(nombre)
        valores.append(datos["glifos"])
        if "Sophia" in nombre:
            colores.append(COLOR_SOPHIA)
        else:
            colores.append(COLOR_OTRAS)

    fig, eje = plt.subplots(figsize=(10, 4.6))
    posiciones = list(range(len(filas)))

    eje.barh(posiciones, valores, color=colores, edgecolor="black", linewidth=0.6)
    eje.set_yticks(posiciones)
    eje.set_yticklabels(etiquetas, fontsize=9)
    eje.set_xscale("log")
    eje.set_xlim(0.8, max(valores) * 5)

    for i in posiciones:
        datos = filas[i][1]
        texto = (str(datos["glifos"]) + " glifos / "
                 + str(datos["palabras"]) + " palabras")
        if datos["fuera"] > 0 and datos["enCuerpo"] == 0:
            texto = texto + "  (solo preliminares)"
        eje.text(valores[i] * 1.25, i, texto, va="center", fontsize=8.5)

    eje.set_xlabel("Glifos corruptos (escala logarítmica)")
    eje.set_title(
        "Origen tipográfico de los glifos corruptos\n"
        "Familia KgK2SIL Sophia, en sus cuatro variantes",
        fontsize=11,
    )
    eje.spines["top"].set_visible(False)
    eje.spines["right"].set_visible(False)
    eje.grid(axis="x", linestyle=":", color="#cccccc")
    eje.set_axisbelow(True)

    leyenda = [
        Patch(facecolor=COLOR_SOPHIA, edgecolor="black", label="KgK2SIL Sophia"),
        Patch(facecolor=COLOR_OTRAS, edgecolor="black", label="Otras fuentes"),
    ]
    eje.legend(handles=leyenda, loc="lower right", fontsize=8.5, frameon=False)

    fig.tight_layout()
    salida = DIR_FIGURAS / "figura_fuentes_corrupcion.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)
    return salida


def escribirCsvFuentes(conteo):
    salida = DIR_FIGURAS / "figura_fuentes_datos.csv"
    with open(salida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["fuente", "glifos", "palabras",
                           "glifos_en_cuerpo", "glifos_fuera"])
        for nombre, datos in sorted(conteo.items(),
                                    key=lambda p: p[1]["glifos"],
                                    reverse=True):
            escritor.writerow([nombre, datos["glifos"], datos["palabras"],
                               datos["enCuerpo"], datos["fuera"]])
    return salida





def figuraFuentesResumen(conteo):
    # 1. Agrupar los conteos en solo dos categorías
    glifos_kaingang = 0
    glifos_otras = 0

    for nombre, datos in conteo.items():
        if "Sophia" in nombre:
            glifos_kaingang += datos["glifos"]
        else:
            glifos_otras += datos["glifos"]

    total_glifos = glifos_kaingang + glifos_otras
    pct_kaingang = (glifos_kaingang / total_glifos) * 100
    pct_otras = (glifos_otras / total_glifos) * 100

    # Orden de abajo hacia arriba (para que "Fuente del kaingang" quede arriba)
    etiquetas = ["Otras fuentes", "Fuente usada para el kaingang\n(KgK2SIL Sophia)"]
    valores = [glifos_otras, glifos_kaingang]
    porcentajes = [pct_otras, pct_kaingang]
    colores = [COLOR_OTRAS, COLOR_SOPHIA]

    # 2. Dibujar el gráfico simplificado
    fig, eje = plt.subplots(figsize=(9, 3.2))
    posiciones = [0, 1]

    eje.barh(posiciones, valores, height=0.52, color=colores, edgecolor="black", linewidth=0.6)
    eje.set_yticks(posiciones)
    eje.set_yticklabels(etiquetas, fontsize=10)
    eje.set_xlim(0, max(valores) * 1.55)

    # Etiquetas con porcentaje y cantidad en formato español
    for i in posiciones:
        pct_texto = f"{porcentajes[i]:.1f}".replace(".", ",")
        texto = f"{pct_texto} %  ({numero(valores[i])} caracteres)"
        eje.text(valores[i] + max(valores) * 0.02, i, texto, va="center", fontsize=9.5, fontweight="bold" if i == 1 else "normal")

    eje.set_title("Caracteres dañados en todo el documento", fontsize=11, pad=10)
    
    # Ocultar números crudos del eje X para limpiar la lectura (ya están en las barras)
    eje.set_xticks([])
    eje.spines["top"].set_visible(False)
    eje.spines["right"].set_visible(False)
    eje.spines["bottom"].set_visible(False)

    fig.tight_layout()
    salida = DIR_FIGURAS / "figura_fuentes_resumen.png"
    fig.savefig(salida, dpi=200)
    plt.close(fig)
    return salida



if __name__ == "__main__":

    print("Extrayendo el cuerpo del diccionario (páginas "
          + str(PAGINA_INICIO) + " a " + str(PAGINA_FIN) + ")...")

    palabras = extraerPalabras(RUTA_PDF, PAGINA_INICIO, PAGINA_FIN)
    palabrasLimpias = corregirPalabras(palabras)

    conteoCrudo, totalCaracteres = contarCaracteres(palabras)
    conteoLimpio, _ = contarCaracteres(palabrasLimpias)

    cantidadPaginas = PAGINA_FIN - PAGINA_INICIO + 1

    print("Palabras leídas       :", len(palabras))
    print("Caracteres analizados :", totalCaracteres)
    print("Páginas analizadas    :", cantidadPaginas)
    print()

    # --- Figura 1 ---
    filas = armarFilas(conteoCrudo, conteoLimpio)

    print("Vocal | glifos antes | glifos después | nasales antes | nasales después")
    for fila in filas:
        print(
            "  " + fila["vocal"]
            + "   | " + str(fila["glifosAntes"]).rjust(8)
            + "     | " + str(fila["glifosDespues"]).rjust(8)
            + "      | " + str(fila["nasalesAntes"]).rjust(8)
            + "     | " + str(fila["nasalesDespues"]).rjust(8)
        )

    totalGlifosAntes = 0
    for fila in filas:
        totalGlifosAntes = totalGlifosAntes + fila["glifosAntes"]
    print()
    print("Total glifos corruptos antes :", totalGlifosAntes)
    if totalCaracteres > 0:
        print("Tasa sobre el cuerpo         : %.4f %%" %
              ((totalGlifosAntes / totalCaracteres) * 100))
    print()

    print("Figura 1:", figuraNasales(filas, totalCaracteres, cantidadPaginas))
    print("Datos   :", escribirCsvNasales(filas))
    print()

    # --- Figura 2 ---
    print("Buscando una oración de ejemplo...")
    lineas = armarLineas(palabras)
    oracion, puntaje = elegirOracion(lineas)

    if oracion is None:
        print("No se encontró una línea con suficientes glifos corruptos.")
    else:
        print("Página", oracion["pagina"], "| columna", oracion["columna"])
        print("Fuente   :", oracion["fuente"])
        print("Original :", oracion["texto"])
        print("Corregido:", corregirCaracteres(oracion["texto"]))
        print("Figura 2 :", figuraOracion(oracion, puntaje))
    print()

    # --- Figura 3 ---
    print("Contando glifos por fuente en el documento completo...")
    conteoFuentes = contarPorFuente(extraerTodasLasPalabras(RUTA_PDF))

    print("Fuente | glifos | palabras | en cuerpo | fuera")
    for nombre, datos in sorted(conteoFuentes.items(),
                                key=lambda p: p[1]["glifos"], reverse=True):
        print("  " + nombre.ljust(28)
              + str(datos["glifos"]).rjust(7)
              + str(datos["palabras"]).rjust(10)
              + str(datos["enCuerpo"]).rjust(11)
              + str(datos["fuera"]).rjust(8))

    print()
    print("Figura 3:", figuraFuentes(conteoFuentes))
    print("Datos   :", escribirCsvFuentes(conteoFuentes))
    print("Figura 3b:", figuraFuentesResumen(conteoFuentes))




