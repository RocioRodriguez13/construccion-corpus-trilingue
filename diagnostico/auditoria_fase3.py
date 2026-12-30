
"""
AUDITORÍA — Fase 3: control de calidad de la estructuración

Responde tres preguntas sobre resultados/diccionario_entradas.json:

  1. Los lemas duplicados, ¿son homógrafos reales o entradas partidas?
  2. Las 48 sub-entradas de Kg-Pt frente a las 831 de Pt-Kg, ¿son una
     asimetría del original o un error de detección?
  3. ¿Cuántas entradas salen por página? Un valor atípico delata
     sobre-fragmentación o líneas mal agrupadas.

Escribe el detalle en registro/registro_fase3_auditoria.txt
"""

import json

from comun import (
    DIR_RESULTADOS,
    DIR_REGISTRO,
    iniciarLog,
    escribirLog,
    cerrarLog,
)


def cargarEntradas():
    ruta = DIR_RESULTADOS / "diccionario_entradas.json"
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)




def agruparPorLema(entradas):
    grupos = {}
    for e in entradas:
        clave = (e["parte"], e["lema"])
        if clave in grupos:
            grupos[clave].append(e)
        else:
            grupos[clave] = [e]
    return grupos


def clasificarDuplicado(grupo):
    """
    'exacto'    misma categoría y misma traducción: casi seguro una
                entrada partida en dos por la agrupación de líneas.
    'acepcion'  misma categoría, distinta traducción: homógrafo, o dos
                acepciones que deberían ser una sola entrada.
    'categoria' distinta categoría: homógrafo legítimo del original.
    """
    categorias = set()
    traducciones = set()
    for e in grupo:
        categorias.add(e["categoria"])
        traducciones.add(e["traduccion"])

    if len(categorias) > 1:
        return "categoria"
    if len(traducciones) > 1:
        return "acepcion"
    return "exacto"


def auditarDuplicados(entradas):
    grupos = agruparPorLema(entradas)

    exactos = []
    acepciones = []
    categoricos = []

    for clave in grupos:
        grupo = grupos[clave]
        if len(grupo) < 2:
            continue
        tipo = clasificarDuplicado(grupo)
        if tipo == "exacto":
            exactos.append((clave, grupo))
        elif tipo == "acepcion":
            acepciones.append((clave, grupo))
        else:
            categoricos.append((clave, grupo))

    total = len(exactos) + len(acepciones) + len(categoricos)

    escribirLog("=== 1. LEMAS DUPLICADOS ===")
    escribirLog(f"Pares de lema repetidos (por parte): {total}")
    escribirLog(f"  duplicado exacto    : {len(exactos)}")
    escribirLog(f"  distinta traducción : {len(acepciones)}")
    escribirLog(f"  distinta categoría  : {len(categoricos)}")
    escribirLog()

    escribirLog("Duplicados exactos (revisar: probable entrada partida):")
    for clave, grupo in exactos[:25]:
        parte, lema = clave
        paginas = []
        for e in grupo:
            paginas.append(str(e["pagina_inicio"]))
        escribirLog(
            f"  [{parte}] '{lema}' cat='{grupo[0]['categoria']}'"
            f" trad='{grupo[0]['traduccion'][:50]}'"
            f" pág={','.join(paginas)}"
        )
    escribirLog()

    escribirLog("Distinta traducción (homógrafo o acepción separada):")
    for clave, grupo in acepciones[:25]:
        parte, lema = clave
        paginas = []
        for e in grupo:
            paginas.append(str(e["pagina_inicio"]))
        escribirLog(f"  [{parte}] '{lema}' pág={','.join(paginas)}")
        for e in grupo:
            escribirLog(
                f"      cat='{e['categoria']}' trad='{e['traduccion'][:60]}'"
            )
    escribirLog()

    return exactos, acepciones, categoricos


def auditarSubentradas(entradas, maxMuestras=12):
    conSubKg = 0
    conSubPt = 0
    totalSubKg = 0
    totalSubPt = 0

    muestrasKg = []
    muestrasPt = []

    for e in entradas:
        cantidad = len(e["subentradas"])
        if cantidad == 0:
            continue
        if e["parte"] == "Kg-Pt":
            conSubKg = conSubKg + 1
            totalSubKg = totalSubKg + cantidad
            if len(muestrasKg) < maxMuestras:
                muestrasKg.append(e)
        else:
            conSubPt = conSubPt + 1
            totalSubPt = totalSubPt + cantidad
            if len(muestrasPt) < maxMuestras:
                muestrasPt.append(e)

    escribirLog("=== 2. SUB-ENTRADAS ===")
    escribirLog(f"Kg-Pt: {conSubKg} entradas con sub-entradas, {totalSubKg} en total")
    escribirLog(f"Pt-Kg: {conSubPt} entradas con sub-entradas, {totalSubPt} en total")
    escribirLog()

    escribirLog("Muestras Kg-Pt:")
    for e in muestrasKg:
        escribirLog(f"  '{e['lema']}' cat='{e['categoria']}' trad='{e['traduccion'][:50]}'")
        for sub in e["subentradas"]:
            escribirLog(f"    -> cat='{sub['categoria']}' trad='{sub['traduccion'][:60]}'")
    escribirLog()

    escribirLog("Muestras Pt-Kg:")
    for e in muestrasPt:
        escribirLog(f"  '{e['lema']}' cat='{e['categoria']}' trad='{e['traduccion'][:50]}'")
        for sub in e["subentradas"]:
            escribirLog(f"    -> cat='{sub['categoria']}' trad='{sub['traduccion'][:60]}'")
    escribirLog()

    return muestrasKg, muestrasPt



def auditarPorPagina(entradas, desdePagina=13, hastaPagina=150):
    conteo = {}
    for e in entradas:
        pag = e["pagina_inicio"]
        if pag in conteo:
            conteo[pag] = conteo[pag] + 1
        else:
            conteo[pag] = 1

    escribirLog("=== 3. ENTRADAS POR PÁGINA ===")

    vacias = []
    for pag in range(desdePagina, hastaPagina + 1):
        if pag not in conteo:
            vacias.append(pag)

    total = 0
    for pag in conteo:
        total = total + conteo[pag]

    cantidadPaginas = hastaPagina - desdePagina + 1
    promedio = total / cantidadPaginas

    minimo = None
    maximo = 0
    paginaMaximo = 0
    for pag in conteo:
        valor = conteo[pag]
        if minimo is None or valor < minimo:
            minimo = valor
        if valor > maximo:
            maximo = valor
            paginaMaximo = pag

    escribirLog(f"Páginas del cuerpo: {cantidadPaginas}")
    escribirLog(f"Páginas sin ninguna entrada: {len(vacias)} {vacias}")
    escribirLog(f"Entradas por página: promedio {promedio:.1f}, "
                f"mínimo {minimo}, máximo {maximo} (pág {paginaMaximo})")
    escribirLog()

    escribirLog("Páginas con más entradas (posible sobre-fragmentación):")
    ordenado = sorted(conteo.items(), key=lambda par: par[1], reverse=True)
    for pag, cantidad in ordenado[:10]:
        escribirLog(f"  Pág {pag}: {cantidad} entradas")
    escribirLog()

    return conteo



if __name__ == "__main__":

    rutaRegistro = DIR_REGISTRO / "registro_fase3_auditoria.txt"

    print("Auditando la estructuración de entradas...")

    with open(rutaRegistro, "w", encoding="utf-8") as log:
        iniciarLog(log)
        escribirLog("AUDITORÍA DE LA FASE 3\n")

        entradas = cargarEntradas()
        escribirLog(f"Entradas cargadas: {len(entradas)}\n")

        exactos, acepciones, categoricos = auditarDuplicados(entradas)
        auditarSubentradas(entradas)
        auditarPorPagina(entradas)

        cerrarLog()

    print("Registro:", rutaRegistro)