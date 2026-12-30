"""
FASE 1 — Extracción y corrección de caracteres corruptos del KGDict.pdf

Extrae todas las palabras del PDF en memoria,
verifica qué fuente está rota, aplica el mapa de comun.py, y hace 3 chequeos matemáticos
para demostrar que no se perdió ni se inventó ni una sola nasal.
No genera TSV ni JSON, solo imprime en consola y guarda sus métricas en metricas.csv.
"""

from collections import Counter # Para contar cuántas palabras rotas tiene cada fuente tipográfica

import pdfplumber

from comun import (
    RUTA_PDF,
    PAGINA_INICIO,
    PAGINA_FIN,
    CaracteresCorruptosOriginales,
    CaracteresCorregidos,
    GlifosAEliminar,
    corregirCaracteres,
    corregirTodasLasPalabras,
    contarCaracteres,
    tasaDanio, # (mide el 4,94 % antes, sobre págs. 13-150)
    resumenDanio,
    informarDanio,
    guardarMetricas,
)



def extraerPalabrasConFuente(rutaPdf): #datosOriginales (105.760 dicts)
    """
    Abre el PDF y devuelve una lista de diccionarios, uno por palabra.
    Cada diccionario tiene: texto, fontname, size, pagina y columna.
    La columna (1 o 2) se decide según la posición horizontal (x0).
    """
    palabrasExtraidas = []

    with pdfplumber.open(rutaPdf) as pdf: #  # Abre las 176 páginas del PDF
        for numeroPagina, pagina in enumerate(pdf.pages, start=1):# Recorre desde página 1
            # Extrae cada token/palabra conservando el nombre de fuente y el tamaño
            palabrasDeEstaPagina = pagina.extract_words(
                extra_attrs=["fontname", "size"]
            )

            for palabra in palabrasDeEstaPagina:
                posicionHorizontal = palabra["x0"]  # Coordenada X izquierda de la palabra
                mitadDeLaPagina = pagina.width / 2  # Línea divisoria entre columna 1 y 2

                if posicionHorizontal < mitadDeLaPagina:
                    columna = 1
                else:
                    columna = 2

                palabraGuardada = {  # Arma el diccionario estándar de palabra
                    "texto": palabra["text"],
                    "fontname": palabra["fontname"],
                    "size": palabra["size"],
                    "pagina": numeroPagina,
                    "columna": columna,
                }
                palabrasExtraidas.append(palabraGuardada)

    return palabrasExtraidas # Devuelve las 105.760 palabras


def buscarCorrupcionPorFuente(palabras): # (confirma que el fallo vive en KgK2SIL Sophia)
    """
    Busca palabras con glifos corruptos y reporta qué fuente las usa.
    Sirve para confirmar sobre qué fuentes se distribuye la corrupción.
    Devuelve la cantidad de palabras afectadas.
    """
    fuentesEncontradas = []  # Lista con el fontname de cada palabra afectada
    muestras = []  # Guarda hasta 10 ejemplos para imprimir

    for palabra in palabras:
        texto = palabra["texto"]

        tieneCorrupto = False
        for caracter in CaracteresCorruptosOriginales:  # Guarda hasta 10 ejemplos para imprimir
            if caracter in texto:
                tieneCorrupto = True
                break  # Con uno alcanza; corta el bucle interno

        if tieneCorrupto:
            fuentesEncontradas.append(palabra["fontname"])
            if len(muestras) < 10:
                muestras.append(palabra)

    conteoFuentes = Counter(fuentesEncontradas) # Cuenta apariciones por cada fuente
    # Imprime total, desglose por fuente y las 10 muestras

    print(f"Total de palabras con caracteres corruptos: {len(fuentesEncontradas)}")
    for fuente, cantidad in conteoFuentes.items():
        print(f"  Fuente: {fuente} | Cantidad: {cantidad}")

    for muestra in muestras:
        print(
            "  Texto: " + muestra["texto"]
            + " | Fuente: " + muestra["fontname"]
            + " | Página: " + str(muestra["pagina"])
        )
    print()

    return len(fuentesEncontradas)


# ============================================================
# 2. VERIFICACIÓN
# ============================================================

def verificarQueNoQuedenCorruptos(datosLimpios):
    """
    CHEQUEO A: después del mapeo, ¿queda alguna palabra con glifos
    corruptos originales? Si es 0, el reemplazo cubrió el conjunto.
    """
    residuales = []

    for palabra in datosLimpios:
        texto = palabra["texto"]
        for caracter in CaracteresCorruptosOriginales:
            if caracter in texto:
                residuales.append(palabra)
                break

    print("CHEQUEO A: glifos corruptos residuales")
    print(f"  Palabras con corruptos remanentes: {len(residuales)}")
    if residuales:
        for palabra in residuales[:10]: # Si quedó alguno, muestra los primeros 10
            print(
                "    - " + palabra["texto"]
                + " | Fuente: " + palabra["fontname"]
                + " | Página: " + str(palabra["pagina"])
            )
    else:
        print("  Ningún carácter corrupto original remanente.")
    print()

    return residuales


def contarNasalesRecuperadas(datosLimpios, nombreFuenteAfectada="Sophia"):
    """
    CHEQUEO B: cuenta cuántas palabras de la familia afectada tienen
    ahora nasales recuperadas (ẽ, ĩ, ũ, ỹ). Se restringe a esa fuente
    para no confundir con las nasales portuguesas (ã, õ) legítimas.
    """
    recuperadas = []
    nasalesDelMapa = set() # Normaliza CaracteresCorregidos a minúsculas
    for destino in CaracteresCorregidos:
        nasalesDelMapa.add(destino.lower())

    for palabra in datosLimpios:
        esFuenteAfectada = nombreFuenteAfectada in palabra["fontname"] # Filtra por "Sophia" para no mezclar otras fuentes
        tieneCorregido = False
        for caracter in palabra["texto"]:
            if caracter.lower() in nasalesDelMapa:
                tieneCorregido = True
                break
        if esFuenteAfectada and tieneCorregido:
            recuperadas.append(palabra)

    print(f"CHEQUEO B: nasales recuperadas en la fuente '{nombreFuenteAfectada}'")
    print(f"  Palabras con nasales corregidas: {len(recuperadas)}")
    print("  Ejemplos:")
    for palabra in recuperadas[:10]:
        print(f"    - {palabra['texto']} | Página: {palabra['pagina']}")
    print()

    return recuperadas


def balanceDelMapeo(datosOriginales, datosLimpios):
    """
    CHEQUEO C: cada glifo corrupto tiene que haber producido exactamente
    una nasal. Se compara, glifo por glifo:

        después = glifos del original + nasales que ya existían antes

    Si algún par no cierra, hubo pérdida o duplicación. Devuelve la
    cantidad de pares con problema.
    """
    conteoOriginal, _ = contarCaracteres(datosOriginales) # Ignora el total (_,) porque solo necesita el diccionario
    conteoLimpio, _ = contarCaracteres(datosLimpios)

    pares = [
        ("æ", "ẽ"), ("Æ", "Ẽ"),
        ("ð", "ĩ"), ("Ð", "Ĩ"),
        ("ø", "ũ"), ("Ø", "Ũ"),
        ("ÿ", "ỹ"),
    ]

    totalGlifos = 0
    totalPrevios = 0
    totalDespues = 0
    paresConProblema = 0

    print("CHEQUEO C: balance del mapeo")
    for origen, destino in pares:
        glifos = conteoOriginal.get(origen, 0)  # Cuántos glifos corruptos había antes
        previos = conteoOriginal.get(destino, 0) # Cuántas nasales correctas ya existían antes (fue 0)
        despues = conteoLimpio.get(destino, 0) # Cuántas nasales correctas hay después
        esperado = glifos + previos

        if despues == esperado:  # Si la suma cierra exacto -> OK
            estado = "OK"
        else:
            estado = "REVISAR"
            paresConProblema = paresConProblema + 1

        print(
            f"  {origen} -> {destino}"
            f" | glifos: {glifos}"
            f" | ya existían: {previos}"
            f" | después: {despues}"
            f" | {estado}"
        )

        totalGlifos = totalGlifos + glifos
        totalPrevios = totalPrevios + previos
        totalDespues = totalDespues + despues

    print(f"  Total glifos reemplazados : {totalGlifos}")
    print(f"  Total nasales antes       : {totalPrevios}")
    print(f"  Total nasales después     : {totalDespues}")

    borrados = 0
    for glifo in GlifosAEliminar:  # Verifica que '\uf0d8' haya quedado en 0 después del mapeo
        borrados = borrados + conteoOriginal.get(glifo, 0)
        if conteoLimpio.get(glifo, 0) != 0:
            print(f"  ATENCIÓN: quedan {conteoLimpio.get(glifo, 0)} glifos {glifo!r}")
            paresConProblema = paresConProblema + 1
    print(f"  Glifos eliminados         : {borrados}")
    print(f"  Pares con problema        : {paresConProblema}")
    print()

    return paresConProblema


def mostrarAntesYDespues(datosOriginales, limite=15, soloPagina=None):
    """Compara el texto original contra el texto después del mapeo."""
    contador = 0

    for palabra in datosOriginales:
        if soloPagina is not None and palabra["pagina"] != soloPagina:
            continue

        textoOriginal = palabra["texto"]
        textoLimpio = corregirCaracteres(textoOriginal)

        if textoOriginal != textoLimpio:
            print(
                f"  {textoOriginal}  ->  {textoLimpio}"
                f" | Fuente: {palabra['fontname']}"
                f" | Página: {palabra['pagina']}"
            )
            contador = contador + 1

        if contador >= limite:
            break

    if contador == 0:
        print("  No se encontraron diferencias en el texto analizado")
    print()


# Solo se ejecuta si corrés fase1_caracteres.py directamente
if __name__ == "__main__":

    print("Iniciando Fase 1...")
    print("PDF:", RUTA_PDF)
    print()

    datosOriginales = extraerPalabrasConFuente(RUTA_PDF)  # 1. Extrae palabras del PDF completo
    print(f"Palabras extraídas del PDF: {len(datosOriginales)}")
    print()

    palabrasAfectadas = buscarCorrupcionPorFuente(datosOriginales) # 2. Confirma qué fuentes fallan

    medidaAntes = tasaDanio(datosOriginales) # (mide el 4,94 % antes, sobre págs. 13-150) # 3. Mide daño ANTES en el cuerpo (págs. 13-150)
    print("Tasa de daño ANTES del mapeo (cuerpo, páginas "
          + str(PAGINA_INICIO) + "-" + str(PAGINA_FIN) + ")")
    print(f"  Glifos corruptos      : {medidaAntes['corruptos']}")
    print(f"  Caracteres analizados : {medidaAntes['caracteres']}")
    print(f"  Tasa de daño          : {medidaAntes['tasa']:.4f} %")
    print()

    datosLimpios = corregirTodasLasPalabras(datosOriginales) #datosLimpios  # 4. Aplica el mapeo de comun.py


    medidaDespues = tasaDanio(datosLimpios) #(mide 0,0000 % después)  # 5. Vuelve a medir daño DESPUÉS sobre las mismas págs. 13-150
    print("Tasa de daño DESPUÉS del mapeo (misma base)")
    print(f"  Glifos corruptos      : {medidaDespues['corruptos']}") #(mide caracteres fuera del alfabeto)
    print(f"  Caracteres analizados : {medidaDespues['caracteres']}") #(Chequeo A)
    print(f"  Tasa de daño          : {medidaDespues['tasa']:.4f} %") # (Chequeo B)
    print()

    residual = resumenDanio(datosLimpios) # 6. Revisa caracteres fuera del alfabeto esperado
    informarDanio(residual)

    verificarQueNoQuedenCorruptos(datosLimpios)   # 7. Corre los 3 chequeos de integridad
    recuperadas = contarNasalesRecuperadas(datosLimpios, nombreFuenteAfectada="Sophia")
    paresConProblema = balanceDelMapeo(datosOriginales, datosLimpios) #(Chequeo C: cierra 18.936 = 18.936)

    print("Antes y después, palabra por palabra (página 13):")
    mostrarAntesYDespues(datosOriginales, limite=15, soloPagina=13) # 8. Muestra 15 ejemplos de la pág. 13

 # 9. Guarda las 11 métricas de Fase 1 en resultados/metricas.csv
    guardarMetricas("fase1", [
        ("palabras_extraidas", len(datosOriginales), "palabras", "documento"),
        ("palabras_afectadas", palabrasAfectadas, "palabras", "documento"),
        ("caracteres_cuerpo", medidaAntes["caracteres"], "caracteres", "13-150"),
        ("glifos_corruptos_antes", medidaAntes["corruptos"], "glifos", "13-150"),
        ("tasa_danio_antes", round(medidaAntes["tasa"], 4), "%", "13-150"),
        ("glifos_corruptos_despues", medidaDespues["corruptos"], "glifos", "13-150"),
        ("tasa_danio_despues", round(medidaDespues["tasa"], 4), "%", "13-150"),
        ("caracteres_raros", residual["raros"], "caracteres", "13-150"),
        ("tasa_danio_residual", round(residual["tasa"], 4), "%", "13-150"),
        ("palabras_nasales_recuperadas", len(recuperadas), "palabras", "documento"),
        ("pares_balance_con_problema", paresConProblema, "pares", "documento"),
    ])

    print("Fase 1 finalizada. Métricas agregadas a resultados/metricas.csv")

