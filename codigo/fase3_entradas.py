"""
FASE 3 — Estructuración de entradas del diccionario Kaingang-Português
y Português-Kaingang.

Consume resultados/cuerpo_limpio.json (salida de la Fase 2) y no vuelve
a tocar el PDF: cada fase trabaja sobre la salida de la anterior.

Dos partes del diccionario, con estructura tipográfica invertida:

  Kg-Pt (pág 13-102):   lema bold (kaingang), etiqueta italic,
                        traducción regular (português).
                        Ejemplos: bold (kaingang) -> regular (português).

  Pt-Kg (pág 103-150):  lema regular (português), etiqueta italic,
                        traducción bold (kaingang).
                        Sin ejemplos de oración: el cuerpo de Pt-Kg no
                        trae pares, solo acepciones y sub-entradas.

Escribe resultados/diccionario_entradas.json y .tsv.
"""

import json

from comun import (
    DIR_RESULTADOS,
    PAGINA_INICIO,
    PAGINA_FIN,
    cargarCuerpoLimpio,
    guardarMetricas,
    armarLineasPorAltura,
    iniciarLog,
    escribirLog,
    cerrarLog,
    DIR_REGISTRO,
)

PAGINA_INICIO_PT_KG = 103


# ============================================================
# ABREVIATURAS GRAMATICALES CONOCIDAS
# ============================================================

ABREVIATURAS_GRAMATICALES = {
    "sub.", "sub.dep.", "sub.poss.",
    "sub.sg.", "sub.pl.",
    "sub.dep.sg.", "sub.dep.pl.",
    "sub.1.", "sub.2.", "sub.3.",
    "sub.dep.1.", "sub.dep.2.", "sub.dep.3.",
    "sup.dep.", "sup.dep.1.", "sup.dep.2.",
    "sub1.", "sub2.",
    "adj.", "adv.",
    "v.", "v.t.", "v.tr.", "v.i.", "v.intr.",
    "v.tr.sg.", "v.i.sg.", "v.tr.pl.", "v.i.pl.",
    "v.s.", "v.s.sg.", "v.s.pl.", "v.s.1.", "v.s.2.", "v.c.",
    "v.i.1.", "v.i.2.", "v.i.sg.1.", "v.i.sg.2.",
    "v.tr.sg.1.", "v.tr.sg.2.", "v.tr.pl.1.", "v.tr.pl.2.",
    "pr.", "pr.pes.", "pr.pos.", "pr.dem.", "pr.int.",
    "pr.ref.", "pr.ind.", "pr.rel.",
    "prep.", "posp.", "cir.", "ind.cir.",
    "conj.", "interj.", "intj.",
    "num.", "art.",
    "ind.m.", "ind.a.", "ind.o.", "ind.s.", "ind.int.", "ind.fut.",
    "ind.a.1.", "ind.a.2.",
    "voc.", "nom.", "veja:", "suf.", "pref.",
}

MAPEO_NORMALIZACION_OCR = {
    "sup.dep.": "sub.dep.",
    "sup.dep.1.": "sub.dep.1.",
    "sup.dep.2.": "sub.dep.2.",
    "sup.dep.sg.": "sub.dep.sg.",
    "sup.dep.pl.": "sub.dep.pl.",
}


def normalizarCategoriaOcr(categoria):
    """Corrige variantes de OCR en las etiquetas gramaticales."""
    if categoria in MAPEO_NORMALIZACION_OCR:
        return MAPEO_NORMALIZACION_OCR[categoria]
    return categoria


# ============================================================
# CONFIGURACIÓN DE CADA PARTE
# ============================================================
# fuentePrimera = fuente del primer elemento del par ejemplo (pendiente)
# fuenteSegunda = fuente del segundo elemento del par y de la traducción
# primeraEs     = a qué lengua mapea el pendiente
# segundaEs     = a qué lengua mapea la respuesta/traducción

CONFIG_PARTE = {
    "Kg-Pt": {
        "fuentePrimera": "bold",
        "fuenteSegunda": "regular",
        "primeraEs": "kaingang",
        "segundaEs": "portugues",
        "capturarEjemplos": True,
    },
    "Pt-Kg": {
        "fuentePrimera": "regular",
        "fuenteSegunda": "bold",
        "primeraEs": "portugues",
        "segundaEs": "kaingang",
        "capturarEjemplos": False,
    },
}



def esFuenteNegrita(fontname):
    return "bold" in fontname.lower()


def esFuenteItalica(fontname):
    nombre = fontname.lower()
    return "italic" in nombre or "oblique" in nombre


def esFuenteItalicapuro(fontname):
    return esFuenteItalica(fontname) and not esFuenteNegrita(fontname)


def esFuenteRegular(fontname):
    """Regular = ni bold ni italic."""
    return not esFuenteNegrita(fontname) and not esFuenteItalica(fontname)


def esFuenteLema(fontname, parte):
    """En Kg-Pt el lema es bold; en Pt-Kg es regular."""
    if parte == "Kg-Pt":
        return esFuenteNegrita(fontname)
    return esFuenteRegular(fontname)


def esAbreviaturaconocida(texto):
    if texto in ABREVIATURAS_GRAMATICALES:
        return True
    if texto + "." in ABREVIATURAS_GRAMATICALES:
        return True
    return False



def esInicioDeEntradaKgPt(linea):
    """Kg-Pt: lema en bold y etiqueta en italic puro a continuación."""
    if len(linea["palabras"]) == 0:
        return False
    if not esFuenteNegrita(linea["palabras"][0]["fontname"]):
        return False
    for i in range(1, len(linea["palabras"])):
        palabra = linea["palabras"][i]
        if not esFuenteNegrita(palabra["fontname"]):
            return esFuenteItalicapuro(palabra["fontname"])
    return False


def esInicioDeEntradaPtKg(linea):
    """Pt-Kg: lema regular y etiqueta en italic puro, sin bold antes."""
    if len(linea["palabras"]) == 0:
        return False
    if not esFuenteRegular(linea["palabras"][0]["fontname"]):
        return False
    for i in range(1, len(linea["palabras"])):
        palabra = linea["palabras"][i]
        if esFuenteItalicapuro(palabra["fontname"]):
            return True
        if esFuenteNegrita(palabra["fontname"]):
            return False
    return False


def detectarParteDeEntrada(linea):
    """Devuelve 'Kg-Pt', 'Pt-Kg' o None según página y estructura."""
    pag = linea["pagina"]
    if pag < PAGINA_INICIO or pag > PAGINA_FIN:
        return None
    if pag >= PAGINA_INICIO_PT_KG:
        if esInicioDeEntradaPtKg(linea):
            return "Pt-Kg"
        return None
    if esInicioDeEntradaKgPt(linea):
        return "Kg-Pt"
    return None


def esEncabezadoDeSeccion(linea):
    """Encabezado alfabético: una sola palabra, no cursiva."""
    if len(linea["palabras"]) != 1:
        return False
    palabra = linea["palabras"][0]
    if esFuenteItalicapuro(palabra["fontname"]):
        return False
    if esFuenteNegrita(palabra["fontname"]):
        return True
    return len(palabra["texto"]) <= 2



def agruparLineasEnEntradas(datos, tolerancia=3):
    lineas = armarLineasPorAltura(datos, tolerancia=tolerancia)

    entradas = []
    entradaActual = None

    for linea in lineas:
        if len(linea["palabras"]) == 0:
            continue
        parte = detectarParteDeEntrada(linea)
        if parte is not None:
            if entradaActual is not None:
                entradas.append(entradaActual)
            entradaActual = {
                "lineas": [linea],
                "parte": parte,
                "pagina_inicio": linea["pagina"],
                "columna_inicio": linea["columna"],
                "top_inicio": linea["top"],
            }
        elif esEncabezadoDeSeccion(linea):
            continue
        elif entradaActual is not None:
            entradaActual["lineas"].append(linea)

    if entradaActual is not None:
        entradas.append(entradaActual)
    return entradas




def contarLemaYEtiqueta(primeraLinea, parte):
    """
    Cuenta palabras de lema y de etiqueta. La etiqueta es italic puro en
    ambas partes; se unen sin espacios para tolerar abreviaturas
    partidas en varios tokens.
    """
    cantidadLema = 0
    for palabra in primeraLinea["palabras"]:
        if esFuenteLema(palabra["fontname"], parte):
            cantidadLema = cantidadLema + 1
        else:
            break

    indicesCandidatos = []
    encontroPrimeraCursiva = False
    for i in range(cantidadLema, len(primeraLinea["palabras"])):
        palabra = primeraLinea["palabras"][i]
        if esFuenteItalicapuro(palabra["fontname"]):
            indicesCandidatos.append(i)
            encontroPrimeraCursiva = True
        elif encontroPrimeraCursiva:
            break

    mejorCantidadValida = 0
    tokensAcumulados = []
    for indice in indicesCandidatos:
        tokensAcumulados.append(primeraLinea["palabras"][indice]["texto"])
        if esAbreviaturaconocida("".join(tokensAcumulados)):
            mejorCantidadValida = len(tokensAcumulados)

    return cantidadLema, mejorCantidadValida


def extraerLemadeEntrada(entrada):
    primeraLinea = entrada["lineas"][0]
    cantidadLema, _ = contarLemaYEtiqueta(primeraLinea, entrada["parte"])
    palabrasLema = []
    for i in range(cantidadLema):
        palabrasLema.append(primeraLinea["palabras"][i]["texto"])
    return " ".join(palabrasLema)




def limpiarLema(texto):
   
    limpio = texto.replace("|", " ")
    limpio = " ".join(limpio.split())
    return limpio


def lemaEsOracion(texto):
  
    for signo in ['"', "\u201c", "\u201d", "«", "»"]:
        if signo in texto:
            return True
    return False


def extraerCategoriaDeentrada(entrada):
    primeraLinea = entrada["lineas"][0]
    parte = entrada["parte"]
    cantidadLema, cantidadEtiqueta = contarLemaYEtiqueta(primeraLinea, parte)
    palabrasCategoria = []
    for i in range(cantidadLema, cantidadLema + cantidadEtiqueta):
        palabrasCategoria.append(primeraLinea["palabras"][i]["texto"])
    return normalizarCategoriaOcr("".join(palabrasCategoria))


def extraerPalabrasDelCuerpo(entrada):
    """Todo lo que sigue al lema y la etiqueta: cuerpo de la entrada."""
    primeraLinea = entrada["lineas"][0]
    parte = entrada["parte"]
    cantidadLema, cantidadEtiqueta = contarLemaYEtiqueta(primeraLinea, parte)
    inicioCuerpo = cantidadLema + cantidadEtiqueta

    palabrasCuerpo = []
    for i in range(inicioCuerpo, len(primeraLinea["palabras"])):
        palabrasCuerpo.append(primeraLinea["palabras"][i])
    for indiceLinea in range(1, len(entrada["lineas"])):
        for palabra in entrada["lineas"][indiceLinea]["palabras"]:
            palabrasCuerpo.append(palabra)
    return palabrasCuerpo



def dividirCuerpoEnOraciones(palabrasCuerpo):
    """
    Corta en '.', '?' y '!' (fin de oración) y también en ';'
    (separador de acepciones en Pt-Kg).
    """
    oraciones = []
    oracionActual = []

    for palabra in palabrasCuerpo:
        texto = palabra["texto"]
        oracionActual.append(palabra)
        esFinal = (
            texto == "." or texto == "?" or texto == "!" or texto == ";"
            or texto.endswith(".") or texto.endswith("?")
            or texto.endswith("!") or texto.endswith(";")
        )
        if esFinal:
            oraciones.append(oracionActual)
            oracionActual = []

    if len(oracionActual) > 0:
        oraciones.append(oracionActual)
    return oraciones


def clasificarFuenteOracion(palabrasOracion):
    contadorBold = 0
    contadorRegular = 0
    contadorItalic = 0

    for palabra in palabrasOracion:
        if esFuenteNegrita(palabra["fontname"]):
            contadorBold = contadorBold + 1
        elif esFuenteItalicapuro(palabra["fontname"]):
            contadorItalic = contadorItalic + 1
        else:
            contadorRegular = contadorRegular + 1

    if contadorItalic > 0 and contadorBold == 0 and contadorRegular == 0:
        return "italic"
    if contadorBold >= contadorRegular and contadorBold > 0:
        return "bold"
    return "regular"


def textoDeOracion(palabrasOracion):
    textos = []
    for palabra in palabrasOracion:
        textos.append(palabra["texto"])
    oracion = " ".join(textos)
    oracion = oracion.replace(" .", ".").replace(" ,", ",")
    oracion = oracion.replace(" ;", ";").replace(" ?", "?").replace(" !", "!")
    oracion = oracion.strip()
    if oracion.endswith(";"):
        oracion = oracion[:-1].strip()
    return oracion



def esMarcadorSubentrada(palabrasOracion):
    """Sub-entrada Kg-Pt: empieza con '—' en cursiva."""
    if len(palabrasOracion) == 0:
        return False
    primera = palabrasOracion[0]
    if primera["texto"] == "—":
        if esFuenteItalicapuro(primera["fontname"]):
            return True
        if len(palabrasOracion) >= 2:
            if esAbreviaturaconocida(palabrasOracion[1]["texto"]):
                return True
    return False


def extraerCategoriaSubentrada(palabrasOracion):
    textos = []
    for palabra in palabrasOracion:
        if palabra["texto"] == "—":
            continue
        textos.append(palabra["texto"])
    categoria = " ".join(textos)
    if len(categoria) == 0:
        categoria = textoDeOracion(palabrasOracion)
    return normalizarCategoriaOcr(categoria)


def esSubentradaPtKg(oracion):
  
    if len(oracion) == 0:
        return False
    tokensItalic = []
    indice = 0
    while indice < len(oracion):
        if not esFuenteItalicapuro(oracion[indice]["fontname"]):
            break
        tokensItalic.append(oracion[indice]["texto"])
        indice = indice + 1
        if esAbreviaturaconocida("".join(tokensItalic)):
            return True
    return False


def extraerSubentradaPtKg(oracion):
    """Devuelve (categoria, traduccion) de una sub-entrada Pt-Kg."""
    tokensItalic = []
    indice = 0
    while indice < len(oracion):
        if not esFuenteItalicapuro(oracion[indice]["fontname"]):
            break
        tokensItalic.append(oracion[indice]["texto"])
        indice = indice + 1
        if esAbreviaturaconocida("".join(tokensItalic)):
            categoria = normalizarCategoriaOcr("".join(tokensItalic))
            textosBold = []
            for j in range(indice, len(oracion)):
                p = oracion[j]
                if p["texto"] in (";", ".", ",", "?", "!"):
                    continue
                textosBold.append(p["texto"])
            return categoria, " ".join(textosBold).strip()
    return "", ""


def iniciarSubentrada(estado, categoriaSub):
    if estado["subentradaActual"] is not None:
        estado["subentradas"].append(estado["subentradaActual"])
    estado["ejemploPendiente"] = None
    estado["subentradaActual"] = {
        "categoria": categoriaSub,
        "traduccion": "",
        "ejemplos": [],
    }
    estado["yaCapturamosTraduccion"] = True


def manejarOracionItalica(estado, texto):
    if estado["subentradaActual"] is not None:
        if len(estado["subentradaActual"]["categoria"]) == 0:
            estado["subentradaActual"]["categoria"] = normalizarCategoriaOcr(texto)
    elif len(estado["traduccion"]) == 0:
        estado["traduccion"] = texto
    else:
        estado["traduccion"] = estado["traduccion"] + " " + texto


def manejarOracionSegunda(estado, texto, config):
    """Oración en fuenteSegunda: traducción o respuesta del par ejemplo."""
    primeraEs = config["primeraEs"]
    segundaEs = config["segundaEs"]

    if estado["subentradaActual"] is not None:
        sub = estado["subentradaActual"]
        if estado["ejemploPendiente"] is not None:
            sub["ejemplos"].append({
                primeraEs: estado["ejemploPendiente"],
                segundaEs: texto,
            })
            estado["ejemploPendiente"] = None
        elif len(sub["traduccion"]) == 0:
            sub["traduccion"] = texto
        else:
            sub["ejemplos"].append({primeraEs: "", segundaEs: texto})
        return

    if estado["ejemploPendiente"] is not None:
        estado["ejemplos"].append({
            primeraEs: estado["ejemploPendiente"],
            segundaEs: texto,
        })
        estado["ejemploPendiente"] = None
    elif not estado["yaCapturamosTraduccion"]:
        if len(estado["traduccion"]) == 0:
            estado["traduccion"] = texto
        else:
            estado["traduccion"] = estado["traduccion"] + " " + texto
        estado["yaCapturamosTraduccion"] = True
    elif config["capturarEjemplos"]:
        estado["ejemplos"].append({primeraEs: "", segundaEs: texto})


def manejarOracionPrimera(estado, texto, config):
    """Oración en fuentePrimera: primer elemento del par (queda pendiente)."""
    if not config["capturarEjemplos"]:
        return

    if estado["subentradaActual"] is not None:
        destino = estado["subentradaActual"]["ejemplos"]
    else:
        destino = estado["ejemplos"]

    if estado["ejemploPendiente"] is not None:
        destino.append({
            config["primeraEs"]: estado["ejemploPendiente"],
            config["segundaEs"]: "",
        })
    estado["ejemploPendiente"] = texto

    if estado["subentradaActual"] is None:
        estado["yaCapturamosTraduccion"] = True


def finalizarEstructuracion(estado, config):
    primeraEs = config["primeraEs"]
    segundaEs = config["segundaEs"]

    if estado["ejemploPendiente"] is not None:
        parSuelto = {primeraEs: estado["ejemploPendiente"], segundaEs: ""}
        if estado["subentradaActual"] is not None:
            estado["subentradaActual"]["ejemplos"].append(parSuelto)
        else:
            estado["ejemplos"].append(parSuelto)

    if estado["subentradaActual"] is not None:
        estado["subentradas"].append(estado["subentradaActual"])


def estructurarCuerpo(palabrasCuerpo, parte):
    """Devuelve (traduccion, ejemplos, subentradas) de una entrada."""
    config = CONFIG_PARTE[parte]
    oraciones = dividirCuerpoEnOraciones(palabrasCuerpo)

    estado = {
        "traduccion": "",
        "ejemplos": [],
        "subentradas": [],
        "yaCapturamosTraduccion": False,
        "subentradaActual": None,
        "ejemploPendiente": None,
    }

    for oracion in oraciones:
        if len(oracion) == 0:
            continue

        texto = textoDeOracion(oracion)
        if len(texto) == 0:
            continue

        if texto.startswith("v1:") or texto.startswith("v2:") or texto.startswith("v3:"):
            continue

        if parte == "Kg-Pt" and esMarcadorSubentrada(oracion):
            iniciarSubentrada(estado, extraerCategoriaSubentrada(oracion))
            continue

        if parte == "Pt-Kg" and esSubentradaPtKg(oracion):
            catSub, tradSub = extraerSubentradaPtKg(oracion)
            iniciarSubentrada(estado, catSub)
            if len(tradSub) > 0:
                estado["subentradaActual"]["traduccion"] = tradSub
            continue

        fuente = clasificarFuenteOracion(oracion)
        if fuente == "italic":
            manejarOracionItalica(estado, texto)
        elif fuente == config["fuenteSegunda"]:
            manejarOracionSegunda(estado, texto, config)
        elif fuente == config["fuentePrimera"]:
            manejarOracionPrimera(estado, texto, config)

    finalizarEstructuracion(estado, config)
    return estado["traduccion"], estado["ejemplos"], estado["subentradas"]




def estructurar_entradas(datos, tolerancia=3):
    """Agrupa, extrae y estructura. Devuelve la lista de entradas."""
    entradasCrudas = agruparLineasEnEntradas(datos, tolerancia=tolerancia)
    escribirLog("=== ESTRUCTURACIÓN DE ENTRADAS ===")
    escribirLog(f"Entradas detectadas (agrupación inicial): {len(entradasCrudas)}")

    entradas = []
    descartadas = 0

    for entrada in entradasCrudas:
        lema = limpiarLema(extraerLemadeEntrada(entrada))
        if len(lema) == 0:
            descartadas = descartadas + 1
            continue

        categoria = extraerCategoriaDeentrada(entrada)
        palabrasCuerpo = extraerPalabrasDelCuerpo(entrada)
        traduccion, ejemplos, subentradas = estructurarCuerpo(
            palabrasCuerpo, entrada["parte"]
        )

        entradas.append({
            "lema": lema,
            "lemaEsOracion": lemaEsOracion(lema),
            "categoria": categoria,
            "traduccion": traduccion,
            "ejemplos": ejemplos,
            "subentradas": subentradas,
            "parte": entrada["parte"],
            "pagina_inicio": entrada["pagina_inicio"],
            "columna_inicio": entrada["columna_inicio"],
        })

    escribirLog(f"Entradas sin lema descartadas: {descartadas}")
    escribirLog(f"Entradas estructuradas: {len(entradas)}\n")
    return entradas, descartadas



def calcularMetricas(entradas, descartadas):
    """Cuenta la cobertura de campos y el estado de los pares de ejemplo."""
    metricas = {
        "entradas": len(entradas),
        "descartadas": descartadas,
        "kgPt": 0,
        "ptKg": 0,
        "conCategoria": 0,
        "conTraduccion": 0,
        "conEjemplos": 0,
        "conSubentradas": 0,
        "subentradas": 0,
        "pares": 0,
        "paresCompletos": 0,
        "paresSinPortugues": 0,
        "paresSinKaingang": 0,
        "paresEnSubentradas": 0,
        "lemasDuplicados": 0,
    }

    vistos = {}

    for entrada in entradas:
        if entrada["parte"] == "Kg-Pt":
            metricas["kgPt"] = metricas["kgPt"] + 1
        else:
            metricas["ptKg"] = metricas["ptKg"] + 1

        if len(entrada["categoria"]) > 0:
            metricas["conCategoria"] = metricas["conCategoria"] + 1
        if len(entrada["traduccion"]) > 0:
            metricas["conTraduccion"] = metricas["conTraduccion"] + 1
        if len(entrada["ejemplos"]) > 0:
            metricas["conEjemplos"] = metricas["conEjemplos"] + 1
        if len(entrada["subentradas"]) > 0:
            metricas["conSubentradas"] = metricas["conSubentradas"] + 1

        metricas["subentradas"] = metricas["subentradas"] + len(entrada["subentradas"])

        clave = (entrada["parte"], entrada["lema"])
        if clave in vistos:
            metricas["lemasDuplicados"] = metricas["lemasDuplicados"] + 1
        else:
            vistos[clave] = True

        for par in entrada["ejemplos"]:
            metricas["pares"] = metricas["pares"] + 1
            tieneK = len(par["kaingang"]) > 0
            tieneP = len(par["portugues"]) > 0
            if tieneK and tieneP:
                metricas["paresCompletos"] = metricas["paresCompletos"] + 1
            elif tieneK:
                metricas["paresSinPortugues"] = metricas["paresSinPortugues"] + 1
            else:
                metricas["paresSinKaingang"] = metricas["paresSinKaingang"] + 1

        for sub in entrada["subentradas"]:
            metricas["paresEnSubentradas"] = (
                metricas["paresEnSubentradas"] + len(sub["ejemplos"])
            )

    return metricas


def informarMetricas(m):
    escribirLog("=== COBERTURA ===")
    escribirLog(f"  Entradas totales      : {m['entradas']}")
    escribirLog(f"  Kg-Pt                 : {m['kgPt']}")
    escribirLog(f"  Pt-Kg                 : {m['ptKg']}")
    escribirLog(f"  Con etiqueta          : {m['conCategoria']}")
    escribirLog(f"  Con traducción        : {m['conTraduccion']}")
    escribirLog(f"  Con sub-entradas      : {m['conSubentradas']}")
    escribirLog(f"  Sub-entradas totales  : {m['subentradas']}")
    escribirLog(f"  Con ejemplos          : {m['conEjemplos']}")
    escribirLog(f"  Pares de ejemplo      : {m['pares']}")
    escribirLog(f"    completos           : {m['paresCompletos']}")
    escribirLog(f"    sin portugués       : {m['paresSinPortugues']}")
    escribirLog(f"    sin kaingang        : {m['paresSinKaingang']}")
    escribirLog(f"  Pares en sub-entradas : {m['paresEnSubentradas']}")
    escribirLog(f"  Lemas duplicados      : {m['lemasDuplicados']}")
    escribirLog()




def exportarJson(entradas, ruta):
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(entradas, archivo, ensure_ascii=False, indent=2)
    escribirLog(f"JSON guardado: {ruta}")
    escribirLog(f"Entradas exportadas: {len(entradas)}")


def exportarTsv(entradas, ruta):
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(
            "parte\tlema\tlema_es_oracion\tcategoria\ttraduccion\t"
            "ejemplos_kaingang\tejemplos_portugues\tsubentradas\t"
            "pagina\tcolumna\n"
        )
        for e in entradas:
            textosKaingang = []
            textosPortugues = []
            for par in e["ejemplos"]:
                textosKaingang.append(par["kaingang"])
                textosPortugues.append(par["portugues"])

            partesSubentradas = []
            for sub in e["subentradas"]:
                partesEjemplos = []
                for par in sub["ejemplos"]:
                    partesEjemplos.append(
                        par["kaingang"] + " || " + par["portugues"]
                    )
                partesSubentradas.append(
                    "[" + sub["categoria"] + "] " + sub["traduccion"]
                    + " {" + " | ".join(partesEjemplos) + "}"
                )

            archivo.write(
                e["parte"] + "\t"
                + e["lema"] + "\t"
                + str(e["lemaEsOracion"]) + "\t"
                + e["categoria"] + "\t"
                + e["traduccion"] + "\t"
                + " | ".join(textosKaingang) + "\t"
                + " | ".join(textosPortugues) + "\t"
                + " ;; ".join(partesSubentradas) + "\t"
                + str(e["pagina_inicio"]) + "\t"
                + str(e["columna_inicio"]) + "\n"
            )

    escribirLog(f"TSV guardado: {ruta}")
    escribirLog(f"Entradas exportadas: {len(entradas)}\n")


if __name__ == "__main__":

    rutaRegistro = DIR_REGISTRO / "registro_fase3.txt"

    print("Iniciando Fase 3...")

    with open(rutaRegistro, "w", encoding="utf-8") as log:
        iniciarLog(log)
        escribirLog("FASE 3 — Estructuración de entradas\n")

        datos = cargarCuerpoLimpio()
        escribirLog(f"Corpus limpio cargado: {len(datos)} palabras\n")

        entradas, descartadas = estructurar_entradas(datos)

        metricas = calcularMetricas(entradas, descartadas)
        informarMetricas(metricas)

        rutaJson = DIR_RESULTADOS / "diccionario_entradas.json"
        rutaTsv = DIR_RESULTADOS / "diccionario_entradas.tsv"

        exportarJson(entradas, rutaJson)
        exportarTsv(entradas, rutaTsv)

        cerrarLog()

    guardarMetricas("fase3", [
        ("entradas", metricas["entradas"], "entradas", "cuerpo"),
        ("entradas_descartadas", metricas["descartadas"], "entradas", "cuerpo"),
        ("entradas_kg_pt", metricas["kgPt"], "entradas", "cuerpo"),
        ("entradas_pt_kg", metricas["ptKg"], "entradas", "cuerpo"),
        ("entradas_con_categoria", metricas["conCategoria"], "entradas", "cuerpo"),
        ("entradas_con_traduccion", metricas["conTraduccion"], "entradas", "cuerpo"),
        ("entradas_con_ejemplos", metricas["conEjemplos"], "entradas", "cuerpo"),
        ("entradas_con_subentradas", metricas["conSubentradas"], "entradas", "cuerpo"),
        ("subentradas", metricas["subentradas"], "sub-entradas", "cuerpo"),
        ("pares_ejemplo", metricas["pares"], "pares", "cuerpo"),
        ("pares_completos", metricas["paresCompletos"], "pares", "cuerpo"),
        ("pares_sin_portugues", metricas["paresSinPortugues"], "pares", "cuerpo"),
        ("pares_sin_kaingang", metricas["paresSinKaingang"], "pares", "cuerpo"),
        ("pares_en_subentradas", metricas["paresEnSubentradas"], "pares", "cuerpo"),
        ("lemas_duplicados", metricas["lemasDuplicados"], "lemas", "cuerpo"),
    ])

    print("Fase 3 finalizada.")
    print("Registro :", rutaRegistro)
    print("JSON     :", rutaJson)
    print("TSV      :", rutaTsv)