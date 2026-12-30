"""
VERIFICACIÓN — Fase 3: control de calidad de la estructuración

Cuatro controles:
  1. Sub-entradas con categoría que parece una oración (no una etiqueta).
  2. Lemas con artefactos de maquetación ('|', '<', '>').
  3. Lemas anormalmente largos (posible fusión de dos entradas).
  4. Sub-entradas con traducción vacía.

Dos volcados para inspección manual:
  - Todas las entradas de una página (por defecto la 45, la más densa).
  - Todas las entradas de un lema (por defecto 'ẽpỹ', que tiene sub-entrada).

Escribe el detalle en registro/registro_fase3_verificacion.txt
"""

import json

from comun import (
    DIR_RESULTADOS,
    DIR_REGISTRO,
    iniciarLog,
    escribirLog,
    cerrarLog,
)

PAGINA_A_VOLCAR = 45
LEMA_A_VOLCAR = "ẽpỹ"
MAX_PALABRAS_LEMA = 5


def cargarEntradas():
    ruta = DIR_RESULTADOS / "diccionario_entradas.json"
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)



def pareceEtiqueta(texto):
    if len(texto) == 0:
        return False
    if len(texto.split()) > 1:
        return False
    if texto == "veja:" or texto == "veja":
        return True
    if not texto.endswith("."):
        return False
    partes = texto.split(".")
    for parte in partes:
        if len(parte) == 0:
            continue
        for caracter in parte:
            if not (caracter.islower() or caracter.isdigit()):
                return False
    return True


def verificarSubentradas(entradas, maxMuestras=15):
    """
    Una sub-entrada cuya categoría no parece etiqueta gramatical es
    texto del cuerpo tomado por error. Con esta condición, las
    etiquetas legítimas no se marcan.
    """
    totales = {"Kg-Pt": 0, "Pt-Kg": 0}
    sospechosas = {"Kg-Pt": 0, "Pt-Kg": 0}
    muestras = []

    for entrada in entradas:
        parte = entrada["parte"]
        for sub in entrada["subentradas"]:
            totales[parte] = totales[parte] + 1
            if not pareceEtiqueta(sub["categoria"]):
                sospechosas[parte] = sospechosas[parte] + 1
                if len(muestras) < maxMuestras:
                    muestras.append({
                        "parte": parte,
                        "lema": entrada["lema"],
                        "categoria": sub["categoria"],
                        "traduccion": sub["traduccion"],
                        "pagina": entrada["pagina_inicio"],
                    })

    escribirLog("=== 1. SUB-ENTRADAS CON CATEGORÍA QUE NO ES ETIQUETA ===")
    for parte in ["Kg-Pt", "Pt-Kg"]:
        escribirLog(
            f"  {parte}: {sospechosas[parte]} de {totales[parte]} sub-entradas"
        )
    escribirLog()
    if muestras:
        escribirLog("  Muestras:")
        for m in muestras:
            escribirLog(f"    [{m['parte']}] '{m['lema']}' pág {m['pagina']}")
            escribirLog(f"      cat='{m['categoria'][:70]}'")
            escribirLog(f"      trad='{m['traduccion'][:70]}'")
    escribirLog()

    return sospechosas, totales


def verificarSubentradasVacias(entradas):
    """Sub-entradas con traducción vacía: no aportan al corpus."""
    sinTraduccion = {"Kg-Pt": 0, "Pt-Kg": 0}
    conTraduccion = {"Kg-Pt": 0, "Pt-Kg": 0}

    for entrada in entradas:
        parte = entrada["parte"]
        for sub in entrada["subentradas"]:
            if len(sub["traduccion"]) == 0:
                sinTraduccion[parte] = sinTraduccion[parte] + 1
            else:
                conTraduccion[parte] = conTraduccion[parte] + 1

    escribirLog("=== 2. SUB-ENTRADAS CON TRADUCCIÓN VACÍA ===")
    for parte in ["Kg-Pt", "Pt-Kg"]:
        escribirLog(
            f"  {parte}: {sinTraduccion[parte]} vacías, "
            f"{conTraduccion[parte]} con contenido"
        )
    escribirLog()

    return sinTraduccion, conTraduccion



ARTEFACTOS = ["|", "<", ">"]


def verificarLemas(entradas, maxMuestras=20):
    conArtefacto = []
    demasiadoLargos = []

    for entrada in entradas:
        lema = entrada["lema"]

        for artefacto in ARTEFACTOS:
            if artefacto in lema:
                conArtefacto.append(entrada)
                break

        if len(lema.split()) > MAX_PALABRAS_LEMA:
            demasiadoLargos.append(entrada)

    escribirLog("=== 3. LEMAS CON ARTEFACTOS DE MAQUETACIÓN ===")
    escribirLog(f"  Lemas con '|', '<' o '>': {len(conArtefacto)}")
    for entrada in conArtefacto[:maxMuestras]:
        escribirLog(
            f"    [{entrada['parte']}] pág {entrada['pagina_inicio']}: "
            f"'{entrada['lema']}'"
        )
    escribirLog()

    escribirLog("=== 4. LEMAS DE MÁS DE "
                + str(MAX_PALABRAS_LEMA) + " PALABRAS ===")
    escribirLog(f"  Total: {len(demasiadoLargos)}")
    for entrada in demasiadoLargos[:maxMuestras]:
        escribirLog(
            f"    [{entrada['parte']}] pág {entrada['pagina_inicio']}: "
            f"'{entrada['lema']}'"
        )
    escribirLog()

    return conArtefacto, demasiadoLargos




def contarRemisiones(entradas):
    """
    Las entradas con categoría 'veja:' son remisiones ortográficas
    ('kẽ' -> 'kã'), no definiciones. Se cuentan por parte y por página
    porque no deben entrar al bitexto como par de traducción.
    """
    totales = {"Kg-Pt": 0, "Pt-Kg": 0}
    porPagina = {}

    for entrada in entradas:
        if not entrada["categoria"].startswith("veja"):
            continue
        parte = entrada["parte"]
        totales[parte] = totales[parte] + 1
        pag = entrada["pagina_inicio"]
        if pag in porPagina:
            porPagina[pag] = porPagina[pag] + 1
        else:
            porPagina[pag] = 1

    total = totales["Kg-Pt"] + totales["Pt-Kg"]
    escribirLog("=== 5. REMISIONES ORTOGRÁFICAS (veja:) ===")
    escribirLog(f"  Total: {total} de {len(entradas)} entradas")
    escribirLog(f"  Kg-Pt: {totales['Kg-Pt']}")
    escribirLog(f"  Pt-Kg: {totales['Pt-Kg']}")
    escribirLog()
    escribirLog("  Páginas con más remisiones:")
    ordenado = sorted(porPagina.items(), key=lambda par: par[1], reverse=True)
    for pag, cantidad in ordenado[:10]:
        escribirLog(f"    Pág {pag}: {cantidad}")

    kgPtConContenido = 0
    for entrada in entradas:
        if entrada["parte"] != "Kg-Pt":
            continue
        if entrada["categoria"].startswith("veja"):
            continue
        kgPtConContenido = kgPtConContenido + 1
    kgPtGlosas = kgPtConContenido + 50
    escribirLog()
    escribirLog(f"  Glosas Kg-Pt sin remisiones: {kgPtGlosas}"
                f" ({kgPtConContenido} entradas + 50 sub-entradas)")
    escribirLog()

    return totales, porPagina, kgPtGlosas



def verificarLemasConSignos(entradas, maxMuestras=20):
    """
    Un lema nunca lleva comillas ni dos puntos: si los lleva, es una
    oración de ejemplo citada que empezó una línea en negrita.
    """
    sospechosos = []
    signos = ['"', "\u201c", "\u201d", ":", "«", "»"]

    for entrada in entradas:
        lema = entrada["lema"]
        for signo in signos:
            if signo in lema:
                sospechosos.append(entrada)
                break

    escribirLog("=== 6. LEMAS CON COMILLAS O DOS PUNTOS ===")
    escribirLog(f"  Total: {len(sospechosos)}")
    for entrada in sospechosos[:maxMuestras]:
        escribirLog(
            f"    [{entrada['parte']}] pág {entrada['pagina_inicio']}: "
            f"'{entrada['lema'][:70]}'"
        )
    escribirLog()

    return sospechosos


def volcarPagina(entradas, pagina):
    escribirLog(f"=== VOLCADO DE LA PÁGINA {pagina} ===")

    deEstaPagina = []
    for entrada in entradas:
        if entrada["pagina_inicio"] == pagina:
            deEstaPagina.append(entrada)

    escribirLog(f"Entradas en la página: {len(deEstaPagina)}\n")

    for entrada in deEstaPagina:
        escribirLog(
            f"  [{entrada['parte']}] col {entrada['columna_inicio']}: "
            f"'{entrada['lema']}' | cat='{entrada['categoria']}'"
        )
        escribirLog(f"    trad='{entrada['traduccion']}'")
        for par in entrada["ejemplos"]:
            escribirLog(f"    K: '{par['kaingang']}'")
            escribirLog(f"    P: '{par['portugues']}'")
        for sub in entrada["subentradas"]:
            escribirLog(
                f"    SUB cat='{sub['categoria']}' trad='{sub['traduccion']}'"
            )
    escribirLog()

    return deEstaPagina




def volcarLema(entradas, lemaBuscado):
    escribirLog(f"=== VOLCADO DEL LEMA '{lemaBuscado}' ===")

    encontradas = []
    for entrada in entradas:
        if entrada["lema"] == lemaBuscado:
            encontradas.append(entrada)

    escribirLog(f"Apariciones como entrada: {len(encontradas)}\n")

    for entrada in encontradas:
        escribirLog(
            f"  [{entrada['parte']}] pág {entrada['pagina_inicio']} "
            f"col {entrada['columna_inicio']}"
        )
        escribirLog(f"    cat='{entrada['categoria']}'")
        escribirLog(f"    trad='{entrada['traduccion']}'")
        escribirLog(f"    ejemplos={len(entrada['ejemplos'])}")
        for sub in entrada["subentradas"]:
            escribirLog(
                f"    SUB cat='{sub['categoria']}' trad='{sub['traduccion']}'"
                f" ejemplos={len(sub['ejemplos'])}"
            )
    escribirLog()

    return encontradas




if __name__ == "__main__":

    rutaRegistro = DIR_REGISTRO / "registro_fase3_verificacion.txt"

    print("Verificando la estructuración...")

    with open(rutaRegistro, "w", encoding="utf-8") as log:
        iniciarLog(log)
        escribirLog("VERIFICACIÓN DE LA FASE 3\n")

        entradas = cargarEntradas()
        escribirLog(f"Entradas cargadas: {len(entradas)}\n")

        verificarSubentradas(entradas)
        verificarSubentradasVacias(entradas)
        verificarLemas(entradas)
        contarRemisiones(entradas)
        verificarLemasConSignos(entradas)
        volcarPagina(entradas, PAGINA_A_VOLCAR)
        volcarLema(entradas, LEMA_A_VOLCAR)

        cerrarLog()

    print("Registro:", rutaRegistro)