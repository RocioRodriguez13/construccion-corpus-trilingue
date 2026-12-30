"""
FASE 2 — Limpieza estructural del KGDict.pdf

Opera sobre la estructura del documento, no sobre caracteres individuales
(eso ya lo hizo la Fase 1, cuyo mapa se importa desde comun.py):

  1. Descartar las páginas preliminares (front matter).
  2. Eliminar encabezados, guías alfabéticas, pies de página y números
     por POSICIÓN geográfica (top), no por texto.
  3. Unir palabras partidas por guion de fin de línea, decidiendo si el
     guion se conserva (semántico) o se borra (corte silábico).
  4. Borrar los puntos de alineación de tablas (.....).
  5. Descartar el apéndice gramatical.
  6. Normalizar Unicode a NFC.

Escribe el detalle en registro/registro_fase2.txt y las métricas de la
fase en resultados/metricas.csv.
"""

import re
import unicodedata

import pdfplumber

from comun import (
    RUTA_PDF,
    DIR_REGISTRO,
    PAGINA_INICIO,
    PAGINA_FIN,
    corregirTodasLasPalabras,
    resumenDanio,
    informarDanio,
    guardarMetricas,
    iniciarLog,
    escribirLog,
    cerrarLog,
    guardarCuerpoLimpio,
    armarLineasPorAltura,
)


# ============================================================
# EXTRACCIÓN CON POSICIÓN
# ============================================================

def extraerPalabrasConPosicion(rutaPdf):
    """
    Igual que la extracción de la Fase 1, pero además guarda top,
    bottom, x0 y x1: necesarios para agrupar palabras en líneas y así
    detectar encabezados y guiones de fin de línea.
    """
    palabrasExtraidas = []

    with pdfplumber.open(rutaPdf) as pdf:
        for numeroPagina, pagina in enumerate(pdf.pages, start=1):
            palabrasDeEstaPagina = pagina.extract_words(
                extra_attrs=["fontname", "size"]
            )
            for palabra in palabrasDeEstaPagina:
                posicionHorizontal = palabra["x0"]
                mitadDeLaPagina = pagina.width / 2

                if posicionHorizontal < mitadDeLaPagina:
                    columna = 1
                else:
                    columna = 2

                palabraGuardada = {
                    "texto": palabra["text"],
                    "fontname": palabra["fontname"],
                    "size": palabra["size"],
                    "pagina": numeroPagina,
                    "columna": columna,
                    "x0": palabra["x0"],
                    "x1": palabra["x1"],
                    "top": palabra["top"],
                    "bottom": palabra["bottom"],
                }
                palabrasExtraidas.append(palabraGuardada)

    return palabrasExtraidas





# ============================================================
# FRONT MATTER
# ============================================================

TitulosFrontMatter = re.compile(
    r"sum[aá]rio|agradecimentos|hist[oó]rico|abreviatura|apresenta[çc][aã]o|introdu[çc][aã]o",
    re.IGNORECASE
)


def buscarPrimerPaginaDelDiccionario(datos, tolerancia=3):
    """
    Devuelve el número de la primera página que NO tiene un título de
    front matter y cuya primera línea está muy arriba (top < 45) y es
    corta (1-3 palabras): la señal de una guía alfabética, que indica
    que el diccionario ya empezó.
    """
    lineas = armarLineasPorAltura(datos, tolerancia=tolerancia)

    paginasUnicas = set()
    for l in lineas:
        paginasUnicas.add(l["pagina"])
    paginas = sorted(paginasUnicas)

    for pag in paginas:
        lineasDeEstaPagina = []
        for l in lineas:
            if l["pagina"] == pag:
                lineasDeEstaPagina.append(l)
        lineasDeEstaPagina.sort(key=lambda l: l["top"])

        if len(lineasDeEstaPagina) == 0:
            continue

        primeraLinea = lineasDeEstaPagina[0]

        esTituloFrontMatter = TitulosFrontMatter.search(primeraLinea["texto"])
        if esTituloFrontMatter:
            continue

        estaMuyArriba = primeraLinea["top"] < 45
        esCorta = len(primeraLinea["palabras"]) <= 3

        if estaMuyArriba and esCorta:
            return pag

    return None


PatronesCopyright = [
    re.compile(r"isbn", re.IGNORECASE),
    re.compile(r"todos\s+os\s+direitos", re.IGNORECASE),
    re.compile(r"cataloga[çc][aã]o", re.IGNORECASE),
    re.compile(r"editora", re.IGNORECASE),
]


def borrarPaginaDeCopyright(datos, maxPaginaPreliminar=5, mostrar=True):
    """
    Elimina la página de copyright con evaluación combinatoria: solo mira
    las páginas preliminares y exige '©' O 'copyright' junto con al menos
    un término editorial (ISBN, derechos, catalogación, editora). Así se
    protege la página 174, que tiene '=' pero es contenido real.
    """
    textoPorPagina = {}
    for p in datos:
        if p["pagina"] <= maxPaginaPreliminar:
            pag = p["pagina"]
            if pag in textoPorPagina:
                textoPorPagina[pag].append(p["texto"])
            else:
                textoPorPagina[pag] = [p["texto"]]

    paginasMarcadas = set()
    for numPag, palabras in textoPorPagina.items():
        contenido = " ".join(palabras)
        tieneAncla = ("©" in contenido) or bool(
            re.search(r"copyright", contenido, re.IGNORECASE)
        )
        coincidenciasClave = 0
        for patron in PatronesCopyright:
            if patron.search(contenido):
                coincidenciasClave = coincidenciasClave + 1
        if tieneAncla and coincidenciasClave >= 1:
            paginasMarcadas.add(numPag)

    datosFiltrados = []
    for p in datos:
        if p["pagina"] not in paginasMarcadas:
            datosFiltrados.append(p)

    eliminadas = len(datos) - len(datosFiltrados)

    if mostrar:
        escribirLog("Eliminación de página de copyright:")
        escribirLog(f"Páginas detectadas y eliminadas: {sorted(paginasMarcadas)}")
        escribirLog(f"Palabras eliminadas            : {eliminadas}")
        escribirLog()

    return datosFiltrados


def revisarPaginasSospechosas(datos, caracteresMarca="©@=", hastaPagina=12):
    """
    Auditoría: muestra el contenido de las páginas preliminares que
    tienen caracteres de copyright/intro, para confirmar que no
    contengan entradas reales antes de descartarlas. Se limita a las
    preliminares: en el cuerpo el '=' es notación lingüística normal.
    """
    hallazgosPorPagina = {}
    for p in datos:
        if p["pagina"] > hastaPagina:
            continue
        coincidencias = []
        for c in caracteresMarca:
            if c in p["texto"]:
                coincidencias.append(c)
        if len(coincidencias) > 0:
            pag = p["pagina"]
            if pag in hallazgosPorPagina:
                hallazgosPorPagina[pag].update(coincidencias)
            else:
                hallazgosPorPagina[pag] = set(coincidencias)

    paginasDetectadas = sorted(hallazgosPorPagina.keys())
    escribirLog(f"Páginas candidatas a eliminación: {paginasDetectadas}\n")

    if len(paginasDetectadas) == 0:
        escribirLog("No se detectaron páginas con caracteres de copyright/intro.")
        escribirLog()
        return

    for pag in paginasDetectadas:
        palabrasPag = []
        for p in datos:
            if p["pagina"] == pag:
                palabrasPag.append(p)
        palabrasPag.sort(key=lambda p: (p["top"], p["x0"]))
        textoCompleto = " ".join(p["texto"] for p in palabrasPag)

        escribirLog(f"Total palabras en la página {pag}: {len(palabrasPag)}")
        escribirLog("Texto extraído:")
        escribirLog(textoCompleto)
        escribirLog()


# ============================================================
# MÁRGENES
# ============================================================

def borrarMargenesSuperiorEInferior(datos, corteSuperior=50, corteInferior=710,
                                    mostrar=True):
    """
    Elimina encabezados, guías alfabéticas, pies de página y números
    basándose SOLO en la posición vertical (top). Es más robusto que
    buscar por texto porque no importa si el pie se parte entre las dos
    columnas. Los cortes se validan con revisarAlturasEnPaginas() sobre
    páginas de CUERPO real.
    """
    datosFiltrados = []
    eliminadosCabecera = 0
    eliminadosPie = 0

    for p in datos:
        posTop = p["top"]
        if posTop < corteSuperior:
            eliminadosCabecera = eliminadosCabecera + 1
        elif posTop > corteInferior:
            eliminadosPie = eliminadosPie + 1
        else:
            datosFiltrados.append(p)

    if mostrar:
        escribirLog("Limpieza estructural por posición:")
        escribirLog(f"Límite superior (top < {corteSuperior}) : {eliminadosCabecera} palabras eliminadas")
        escribirLog(f"Límite inferior (top > {corteInferior}) : {eliminadosPie} palabras eliminadas")
        escribirLog(f"Total palabras conservadas (cuerpo)      : {len(datosFiltrados)}")
        escribirLog()

    return datosFiltrados


def revisarAlturasEnPaginas(datos, paginas):
    """
    Muestra las posiciones top extremas de páginas de CUERPO, para
    confirmar que los cortes 50/710 no se comen contenido real.
    IMPORTANTE: hay que llamarla ANTES de recortar los márgenes; si se
    llama después, los extremos ya están recortados y siempre parece
    que los cortes son correctos.
    """
    for pag in paginas:
        palabrasPag = []
        for p in datos:
            if p["pagina"] == pag:
                palabrasPag.append(p)
        palabrasOrdenadas = sorted(palabrasPag, key=lambda p: p["top"])

        escribirLog(f"\nPÁGINA {pag}")
        escribirLog("Muestras SUPERIORES (primeras 3):")
        for p in palabrasOrdenadas[:3]:
            escribirLog(f"  top: {p['top']:.1f} | '{p['texto']}'")
        escribirLog("Muestras INFERIORES (últimas 3):")
        for p in palabrasOrdenadas[-3:]:
            escribirLog(f"  top: {p['top']:.1f} | '{p['texto']}'")
    escribirLog()


# ============================================================
# GUIONES DE FIN DE LÍNEA
# ============================================================

PronombresEncliticos = {
    "se", "lo", "la", "los", "las", "nos", "me", "te",
    "lhe", "lhes", "os", "as", "vos"
}


def decidirSiElGuionSeBorra(textoIzq, textoDer):
    """
    Decide si al unir dos tokens separados por guion de salto de línea
    hay que conservar el guion (era semántico) o eliminarlo (era corte
    silábico). Devuelve (textoFusionado, conservoElGuion).
    """
    baseIzq = textoIzq.rstrip("-").strip("(),;")
    baseDer = textoDer.strip(".,();:")

    # Heurística 1: rango numérico (1549-1640) -> conservar
    if baseIzq.isdigit() and baseDer.isdigit():
        return textoIzq + textoDer, True

    # Heurística 2: clítico pronominal (encontram-se) -> conservar
    if baseDer.lower() in PronombresEncliticos:
        return textoIzq + textoDer, True

    # Heurística 3: compuesto propio (Português-Kaingáng) -> conservar
    if len(baseIzq) > 0 and len(baseDer) > 0:
        if baseIzq[0].isupper() and baseDer[0].isupper():
            return textoIzq + textoDer, True

    # Caso por defecto: corte silábico (sur-presos) -> eliminar
    textoSinGuion = textoIzq[:-1]
    return textoSinGuion + textoDer, False


def juntarPalabrasPartidas(datos, tolerancia=3, mostrar=True):
    """
    Reconstruye palabras partidas por guion al final de una línea. Solo
    fusiona dentro de la misma página y la misma columna: un guion al
    final de una columna no continúa en la columna siguiente.

    Devuelve (datos, resumen), con resumen = {fusionadas, conservados,
    unidos}.
    """
    lineas = armarLineasPorAltura(datos, tolerancia=tolerancia)

    palabrasAEliminar = set()
    palabrasNuevas = []
    fusiones = []

    for i in range(len(lineas) - 1):
        lineaActual = lineas[i]
        lineaSiguiente = lineas[i + 1]

        if len(lineaActual["palabras"]) == 0:
            continue
        if len(lineaSiguiente["palabras"]) == 0:
            continue

        # Un salto de columna o de página no es una palabra partida.
        if lineaActual["pagina"] != lineaSiguiente["pagina"]:
            continue
        if lineaActual["columna"] != lineaSiguiente["columna"]:
            continue

        ultimaPalabra = lineaActual["palabras"][-1]
        textoUltima = ultimaPalabra["texto"]
        terminaEnGuion = textoUltima.endswith("-") and len(textoUltima) > 1

        if not terminaEnGuion:
            continue
        if id(ultimaPalabra) in palabrasAEliminar:
            continue

        primeraPalabraSiguiente = lineaSiguiente["palabras"][0]

        textoFusionado, conservoGuion = decidirSiElGuionSeBorra(
            textoUltima, primeraPalabraSiguiente["texto"]
        )

        nuevaPalabra = {
            "texto": textoFusionado,
            "fontname": ultimaPalabra["fontname"],
            "size": ultimaPalabra["size"],
            "pagina": ultimaPalabra["pagina"],
            "columna": ultimaPalabra["columna"],
            "x0": ultimaPalabra["x0"],
            "x1": ultimaPalabra["x1"],
            "top": ultimaPalabra["top"],
            "bottom": ultimaPalabra["bottom"],
        }

        palabrasAEliminar.add(id(ultimaPalabra))
        palabrasAEliminar.add(id(primeraPalabraSiguiente))
        palabrasNuevas.append(nuevaPalabra)

        estado = "Conservado" if conservoGuion else "Unido"
        fusiones.append((textoUltima, primeraPalabraSiguiente["texto"],
                         textoFusionado, estado))

    datosFiltrados = []
    for palabra in datos:
        if id(palabra) not in palabrasAEliminar:
            datosFiltrados.append(palabra)
    for nueva in palabrasNuevas:
        datosFiltrados.append(nueva)

    conservados = 0
    unidos = 0
    for f in fusiones:
        if f[3] == "Conservado":
            conservados = conservados + 1
        else:
            unidos = unidos + 1

    resumen = {
        "fusionadas": len(fusiones),
        "conservados": conservados,
        "unidos": unidos,
    }

    if mostrar:
        escribirLog("Unión de guiones de fin de línea")
        escribirLog(f"Palabras fusionadas          : {len(fusiones)}")
        escribirLog(f"Guion conservado (semántico) : {conservados}")
        escribirLog(f"Guion eliminado (silábico)   : {unidos}")
        escribirLog("Ejemplos:")
        for orig1, orig2, fusion, estado in fusiones[:10]:
            escribirLog(f"  '{orig1}' + '{orig2}'  ->  '{fusion}'  [{estado}]")
        escribirLog()

    return datosFiltrados, resumen


# ============================================================
# PUNTOS DE ALINEACIÓN
# ============================================================

PatronPuntos = re.compile(r"\.{3,}")


def borrarPuntosDeAlineacion(datos, mostrar=True):
    """
    Elimina los líderes de puntos ('.....') que alinean columnas en
    tablas. Si el token es SOLO puntos, se descarta; si los puntos están
    pegados a texto, se recortan y se conserva el resto.
    """
    eliminados = 0
    modificados = 0
    resultado = []

    for p in datos:
        texto = p["texto"]

        if PatronPuntos.fullmatch(texto):
            eliminados = eliminados + 1
            continue

        nuevoTexto = PatronPuntos.sub("", texto)
        if nuevoTexto != texto:
            modificados = modificados + 1
            if len(nuevoTexto) == 0:
                eliminados = eliminados + 1
                continue
            p = {
                "texto": nuevoTexto,
                "fontname": p["fontname"],
                "size": p["size"],
                "pagina": p["pagina"],
                "columna": p["columna"],
                "x0": p["x0"],
                "x1": p["x1"],
                "top": p["top"],
                "bottom": p["bottom"],
            }
        resultado.append(p)

    if mostrar:
        escribirLog("Colapso de puntos de alineación:")
        escribirLog(f"Tokens eliminados (solo puntos)      : {eliminados}")
        escribirLog(f"Tokens con puntos internos recortados: {modificados}")
        escribirLog()

    return resultado


# ============================================================
# NORMALIZACIÓN UNICODE
# ============================================================

def normalizarUnicode(datos, mostrar=True):
    """
    Normaliza cada texto a NFC (precompuesta). 'ẽ' puede estar como un
    codepoint o como 'e' + tilde combinante (NFD); queremos siempre NFC
    para que las búsquedas y comparaciones funcionen.
    """
    cambios = 0
    resultado = []

    for p in datos:
        textoNfc = unicodedata.normalize("NFC", p["texto"])
        if textoNfc != p["texto"]:
            cambios = cambios + 1
            if cambios == 1:
                original = p["texto"]
            p = {
                "texto": textoNfc,
                "fontname": p["fontname"],
                "size": p["size"],
                "pagina": p["pagina"],
                "columna": p["columna"],
                "x0": p["x0"],
                "x1": p["x1"],
                "top": p["top"],
                "bottom": p["bottom"],
            }
        resultado.append(p)

    if mostrar:
        escribirLog("Normalización Unicode a NFC")
        escribirLog(f"Palabras que cambiaron de forma: {cambios}")
        escribirLog()

    return resultado


# ============================================================
# EJECUCIÓN PRINCIPAL
# ============================================================

if __name__ == "__main__":

    CorteSuperior = 50
    CorteInferior = 710

    print("Iniciando Fase 2...")
    print("PDF:", RUTA_PDF)

    rutaRegistro = DIR_REGISTRO / "registro_fase2.txt"

    with open(rutaRegistro, "w", encoding="utf-8") as log:
        iniciarLog(log)

        escribirLog(f"FASE 2 — Limpieza estructural de {RUTA_PDF.name}\n")

        datosRaw = extraerPalabrasConPosicion(RUTA_PDF)
        escribirLog(f"Total de palabras extraídas inicialmente: {len(datosRaw)}")

        datos = corregirTodasLasPalabras(datosRaw)
        escribirLog("Mapa de reemplazo de la Fase 1 aplicado.\n")

        revisarPaginasSospechosas(datos)

        inicioCuerpo = buscarPrimerPaginaDelDiccionario(datos)
        escribirLog(f"Inicio del diccionario detectado: página {inicioCuerpo}")

        datos = borrarPaginaDeCopyright(datos, maxPaginaPreliminar=5)

        # Preliminares
        antes = len(datos)
        datosFiltrados = []
        for p in datos:
            if p["pagina"] >= PAGINA_INICIO:
                datosFiltrados.append(p)
        datos = datosFiltrados
        preliminaresDescartadas = antes - len(datos)
        escribirLog(
            f"Páginas preliminares descartadas (páginas < {PAGINA_INICIO}): "
            f"{preliminaresDescartadas} palabras\n"
        )

        # Auditoría de los cortes: ANTES de recortar
        revisarAlturasEnPaginas(datos, [PAGINA_INICIO, 50, 100, PAGINA_FIN])

        # Márgenes
        antes = len(datos)
        datos = borrarMargenesSuperiorEInferior(
            datos,
            corteSuperior=CorteSuperior,
            corteInferior=CorteInferior
        )
        margenesDescartadas = antes - len(datos)

        # Guiones
        antes = len(datos)
        datos, resumenFusiones = juntarPalabrasPartidas(datos)
        palabrasFusionadas = antes - len(datos)

        # Puntos de alineación
        antes = len(datos)
        datos = borrarPuntosDeAlineacion(datos)
        puntosEliminados = antes - len(datos)

        # Apéndice gramatical
        antes = len(datos)
        datosFiltrados = []
        for p in datos:
            if p["pagina"] <= PAGINA_FIN:
                datosFiltrados.append(p)
        datos = datosFiltrados
        apendiceDescartadas = antes - len(datos)
        escribirLog(
            f"Apéndice descartado (páginas > {PAGINA_FIN}): "
            f"{apendiceDescartadas} palabras\n"
        )

        datos = normalizarUnicode(datos)

        escribirLog(f"Total de palabras limpias en el cuerpo: {len(datos)}\n")

        residual = resumenDanio(datos)
        escribirLog("Daño residual sobre el cuerpo:")
        escribirLog(f"  Caracteres analizados : {residual['caracteres']}")
        escribirLog(f"  Caracteres raros      : {residual['raros']}")
        escribirLog(f"  Tasa                  : {residual['tasa']:.4f} %")
        if residual["detalle"]:
            ordenado = sorted(residual["detalle"].items(),
                              key=lambda par: par[1], reverse=True)
            for caracter, cantidad in ordenado:
                escribirLog(
                    f"    {caracter!r} (U+{ord(caracter):04X}): {cantidad}"
        
                )

        rutaCuerpo = guardarCuerpoLimpio(datos)
        cerrarLog()
    informarDanio(residual)

    guardarMetricas("fase2", [
        ("palabras_extraidas", len(datosRaw), "palabras", "documento"),
        ("palabras_preliminares_descartadas", preliminaresDescartadas, "palabras", "documento"),
        ("palabras_margenes_descartadas", margenesDescartadas, "palabras", "documento"),
        ("palabras_apendice_descartadas", apendiceDescartadas, "palabras", "documento"),
        ("palabras_fusionadas", resumenFusiones["fusionadas"], "palabras", "cuerpo"),
        ("guiones_conservados", resumenFusiones["conservados"], "guiones", "cuerpo"),
        ("guiones_unidos", resumenFusiones["unidos"], "guiones", "cuerpo"),
        ("tokens_puntos_eliminados", puntosEliminados, "tokens", "cuerpo"),
        ("palabras_cuerpo_final", len(datos), "palabras", "cuerpo"),
        ("caracteres_cuerpo", residual["caracteres"], "caracteres", "13-150"),
        ("caracteres_raros", residual["raros"], "caracteres", "13-150"),
        ("tasa_danio_residual", round(residual["tasa"], 4), "%", "13-150"),
    ])

    print("Fase 2 finalizada.")
    print("Registro:", rutaRegistro)
    print("Corpus limpio guardado en:", rutaCuerpo)
    print("Métricas agregadas a resultados/metricas.csv")