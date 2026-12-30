"""
FASE 4 — Corpus: ejemplos y glosas

Construye, desde resultados/diccionario_entradas.json, los insumos del
bitexto:

  resultados/ejemplos.tsv            pares de ejemplo completos (Kg -> Pt)
  resultados/ejemplos_meta.tsv       metadatos, mismo orden de filas
  resultados/pares_incompletos.tsv   pares con un solo lado, para alinear
  resultados/glosas_kg_pt.tsv        lema kaingang -> traducción portuguesa
  resultados/glosas_kg_pt_meta.tsv   metadatos, mismo orden de filas
  resultados/glosas_pt_kg.tsv        lema portugués -> traducción kaingang
  resultados/glosas_pt_kg_meta.tsv   metadatos, mismo orden de filas
  resultados/remissoes.tsv           remisiones ortográficas (kẽ -> kã)

"""

from comun import (
    DIR_RESULTADOS,
    DIR_REGISTRO,
    iniciarLog,
    escribirLog,
    cerrarLog,
    guardarMetricas,
)

import json


# Signos que nunca llevan espacio delante
SIGNOS_SIN_ESPACIO_PREVIO = [".", ",", ";", ":", "?", "!", "’", "”", "»"]

# Signos que nunca llevan espacio detrás
SIGNOS_SIN_ESPACIO_POSTERIOR = ["“", "«", "("]



def normalizarTexto(texto):
    """
    Deja el texto listo para un TSV: espacios colapsados, puntuación
    pegada a la palabra anterior y sin espacios de apertura.
    """
    limpio = " ".join(texto.split())

    for signo in SIGNOS_SIN_ESPACIO_PREVIO:
        limpio = limpio.replace(" " + signo, signo)

    for signo in SIGNOS_SIN_ESPACIO_POSTERIOR:
        limpio = limpio.replace(signo + " ", signo)

    # Espacio después de coma y punto y coma: sí corresponde
    limpio = limpio.replace(",", ", ")
    limpio = limpio.replace("; ", "; ")

    # Colapsar otra vez por si quedaron dobles
    limpio = " ".join(limpio.split())
    return limpio


def limpiarCampo(texto):
    """Un campo de TSV no puede contener tabuladores ni saltos de línea."""
    return texto.replace("\t", " ").replace("\n", " ").replace("\r", " ")


def sinPuntoFinal(texto):
    """Quita el punto final de una traducción o remisión."""
    if texto.endswith("."):
        return texto[:-1].strip()
    return texto



def cargarEntradas():
    ruta = DIR_RESULTADOS / "diccionario_entradas.json"
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)




def agregarPar(completos, incompletos, par, lema, categoria,
               parte, pagina, columna, tipo):
    """
    Clasifica un par según tenga los dos lados o uno solo.
    Se recorren tanto los ejemplos de la entrada como los de sus
    sub-entradas: son 51 pares que antes quedaban fuera del bitexto.
    """
    kaingang = normalizarTexto(par["kaingang"])
    portugues = normalizarTexto(par["portugues"])

    registro = {
        "kaingang": kaingang,
        "portugues": portugues,
        "lema": lema,
        "categoria": categoria,
        "parte": parte,
        "tipo": tipo,
        "pagina": pagina,
        "columna": columna,
    }

    if len(kaingang) > 0 and len(portugues) > 0:
        completos.append(registro)
    elif len(kaingang) > 0 or len(portugues) > 0:
        incompletos.append(registro)


def construirEjemplos(entradas):
    completos = []
    incompletos = []

    for entrada in entradas:
        for par in entrada["ejemplos"]:
            agregarPar(
                completos, incompletos, par,
                entrada["lema"], entrada["categoria"], entrada["parte"],
                entrada["pagina_inicio"], entrada["columna_inicio"], "entrada",
            )

        for sub in entrada["subentradas"]:
            for par in sub["ejemplos"]:
                agregarPar(
                    completos, incompletos, par,
                    entrada["lema"], sub["categoria"], entrada["parte"],
                    entrada["pagina_inicio"], entrada["columna_inicio"],
                    "subentrada",
                )

    return completos, incompletos


def construirGlosasKgPt(entradas):
    glosas = []
    remissoes = []
    descartadasOracion = 0

    for entrada in entradas:
        if entrada["parte"] != "Kg-Pt":
            continue

        if entrada.get("lemaEsOracion", False):
            descartadasOracion = descartadasOracion + 1
            continue

        lema = normalizarTexto(entrada["lema"])
        categoria = entrada["categoria"]
        traduccion = normalizarTexto(entrada["traduccion"])

        # Remisión ortográfica: no es una traducción
        if categoria.startswith("veja"):
            remissoes.append({
                "forma": lema,
                "remision": sinPuntoFinal(traduccion),
                "pagina": entrada["pagina_inicio"],
                "columna": entrada["columna_inicio"],
            })
            continue

        # Entrada con definición
        if len(traduccion) > 0:
            glosas.append({
                "kaingang": lema,
                "portugues": sinPuntoFinal(traduccion),
                "lema": lema,
                "categoria": categoria,
                "tipo": "entrada",
                "pagina": entrada["pagina_inicio"],
                "columna": entrada["columna_inicio"],
            })

        # Sub-entradas: otra acepción del mismo lema
        for sub in entrada["subentradas"]:
            traduccionSub = normalizarTexto(sub["traduccion"])
            if len(traduccionSub) == 0:
                continue
            glosas.append({
                "kaingang": lema,
                "portugues": sinPuntoFinal(traduccionSub),
                "lema": lema,
                "categoria": sub["categoria"],
                "tipo": "subentrada",
                "pagina": entrada["pagina_inicio"],
                "columna": entrada["columna_inicio"],
            })

    return glosas, remissoes, descartadasOracion



def construirGlosasPtKg(entradas):
    glosas = []
    descartadasOracion = 0

    for entrada in entradas:
        if entrada["parte"] != "Pt-Kg":
            continue

        if entrada.get("lemaEsOracion", False):
            descartadasOracion = descartadasOracion + 1
            continue

        lema = normalizarTexto(entrada["lema"])
        traduccion = normalizarTexto(entrada["traduccion"])

        if len(traduccion) > 0:
            glosas.append({
                "portugues": lema,
                "kaingang": sinPuntoFinal(traduccion),
                "lema": lema,
                "categoria": entrada["categoria"],
                "tipo": "entrada",
                "pagina": entrada["pagina_inicio"],
                "columna": entrada["columna_inicio"],
            })

        for sub in entrada["subentradas"]:
            traduccionSub = normalizarTexto(sub["traduccion"])
            if len(traduccionSub) == 0:
                continue
            glosas.append({
                "portugues": lema,
                "kaingang": sinPuntoFinal(traduccionSub),
                "lema": lema,
                "categoria": sub["categoria"],
                "tipo": "subentrada",
                "pagina": entrada["pagina_inicio"],
                "columna": entrada["columna_inicio"],
            })

    return glosas, descartadasOracion


def escribirPares(rutaPares, rutaMeta, filas, campoUno, campoDos):
    """
    Escribe dos archivos con el mismo orden de filas: el par puro de
    dos columnas y sus metadatos con un id que los vincula.
    """
    with open(rutaPares, "w", encoding="utf-8") as archivo:
        for fila in filas:
            archivo.write(
                limpiarCampo(fila[campoUno]) + "\t"
                + limpiarCampo(fila[campoDos]) + "\n"
            )

    with open(rutaMeta, "w", encoding="utf-8") as archivo:
        archivo.write(
            "id\tlema\tcategoria\ttipo\tparte\tpagina\tcolumna\t"
            + campoUno + "\t" + campoDos + "\n"
        )
        numeroFila = 1
        for fila in filas:
            archivo.write(
                str(numeroFila) + "\t"
                + limpiarCampo(fila.get("lema", "")) + "\t"
                + limpiarCampo(fila.get("categoria", "")) + "\t"
                + limpiarCampo(fila.get("tipo", "")) + "\t"
                + limpiarCampo(fila.get("parte", "")) + "\t"
                + str(fila.get("pagina", "")) + "\t"
                + str(fila.get("columna", "")) + "\t"
                + limpiarCampo(fila[campoUno]) + "\t"
                + limpiarCampo(fila[campoDos]) + "\n"
            )
            numeroFila = numeroFila + 1


def escribirRemisiones(remissoes):
    salida = DIR_RESULTADOS / "remissoes.tsv"

    with open(salida, "w", encoding="utf-8") as archivo:
        archivo.write("forma\tremision\tpagina\tcolumna\n")
        for r in remissoes:
            archivo.write(
                limpiarCampo(r["forma"]) + "\t"
                + limpiarCampo(r["remision"]) + "\t"
                + str(r["pagina"]) + "\t"
                + str(r["columna"]) + "\n"
            )
    return salida


def contarPorTipo(glosas):
    """Cuenta cuántos pares vienen de entrada y cuántos de sub-entrada."""
    entradas = 0
    subentradas = 0
    for glosa in glosas:
        if glosa["tipo"] == "entrada":
            entradas = entradas + 1
        else:
            subentradas = subentradas + 1
    return entradas, subentradas



if __name__ == "__main__":

    rutaRegistro = DIR_REGISTRO / "registro_fase4.txt"

    print("Iniciando Fase 4...")

    with open(rutaRegistro, "w", encoding="utf-8") as log:
        iniciarLog(log)
        escribirLog("FASE 4 — Corpus: ejemplos y glosas\n")

        entradas = cargarEntradas()
        escribirLog(f"Entradas cargadas: {len(entradas)}\n")

        # --- Ejemplos ---
        ejemplosCompletos, paresIncompletos = construirEjemplos(entradas)
        escribirLog("=== EJEMPLOS ===")
        escribirLog(f"Pares completos      : {len(ejemplosCompletos)}")
        escribirLog(f"Pares incompletos    : {len(paresIncompletos)}\n")

        # --- Glosas ---
        glosasKgPt, remissoes, descartadasKgPt = construirGlosasKgPt(entradas)
        glosasPtKg, descartadasPtKg = construirGlosasPtKg(entradas)

        escribirLog("=== GLOSAS ===")
        escribirLog(f"Kg-Pt: {len(glosasKgPt)}")
        escribirLog(f"Pt-Kg: {len(glosasPtKg)}")
        escribirLog(f"Remisiones exportadas aparte: {len(remissoes)}")
        escribirLog(f"Lemas-oración descartados: "
                    f"{descartadasKgPt + descartadasPtKg}")
        escribirLog()

        # --- Escritura ---
        rutaEjemplos = DIR_RESULTADOS / "ejemplos.tsv"
        rutaEjemplosMeta = DIR_RESULTADOS / "ejemplos_meta.tsv"
        escribirPares(rutaEjemplos, rutaEjemplosMeta, ejemplosCompletos,
                      "kaingang", "portugues")

        rutaIncompletos = DIR_RESULTADOS / "pares_incompletos.tsv"
        rutaIncompletosMeta = DIR_RESULTADOS / "pares_incompletos_meta.tsv"
        escribirPares(rutaIncompletos, rutaIncompletosMeta, paresIncompletos,
                      "kaingang", "portugues")

        rutaGlosasKgPt = DIR_RESULTADOS / "glosas_kg_pt.tsv"
        rutaGlosasKgPtMeta = DIR_RESULTADOS / "glosas_kg_pt_meta.tsv"
        escribirPares(rutaGlosasKgPt, rutaGlosasKgPtMeta, glosasKgPt,
                      "kaingang", "portugues")

        rutaGlosasPtKg = DIR_RESULTADOS / "glosas_pt_kg.tsv"
        rutaGlosasPtKgMeta = DIR_RESULTADOS / "glosas_pt_kg_meta.tsv"
        escribirPares(rutaGlosasPtKg, rutaGlosasPtKgMeta, glosasPtKg,
                      "portugues", "kaingang")

        rutaRemissoes = escribirRemisiones(remissoes)

        escribirLog("Archivos generados:")
        for ruta in [rutaEjemplos, rutaEjemplosMeta, rutaIncompletos,
                     rutaIncompletosMeta, rutaGlosasKgPt, rutaGlosasKgPtMeta,
                     rutaGlosasPtKg, rutaGlosasPtKgMeta, rutaRemissoes]:
            escribirLog(f"  {ruta}")

        cerrarLog()

    entradasKgPt, subentradasKgPt = contarPorTipo(glosasKgPt)
    entradasPtKg, subentradasPtKg = contarPorTipo(glosasPtKg)

    print("Ejemplos completos:", len(ejemplosCompletos))
    print("Pares incompletos :", len(paresIncompletos))
    print("Glosas Kg-Pt      :", len(glosasKgPt))
    print("Glosas Pt-Kg      :", len(glosasPtKg))
    print("Remisiones        :", len(remissoes))
    print("Registro          :", rutaRegistro)

    guardarMetricas("fase4", [
        ("ejemplos_completos", len(ejemplosCompletos), "pares", "cuerpo"),
        ("pares_incompletos", len(paresIncompletos), "pares", "cuerpo"),
        ("glosas_kg_pt", len(glosasKgPt), "pares", "cuerpo"),
        ("glosas_pt_kg", len(glosasPtKg), "pares", "cuerpo"),
        ("remisiones_excluidas", len(remissoes), "entradas", "cuerpo"),
        ("lemas_oracion_descartados",
         descartadasKgPt + descartadasPtKg, "entradas", "cuerpo"),
        ("glosas_kg_pt_desde_entrada", entradasKgPt, "pares", "cuerpo"),
        ("glosas_kg_pt_desde_subentrada", subentradasKgPt, "pares", "cuerpo"),
        ("glosas_pt_kg_desde_entrada", entradasPtKg, "pares", "cuerpo"),
        ("glosas_pt_kg_desde_subentrada", subentradasPtKg, "pares", "cuerpo"),
    ])

    print("Fase 4 finalizada.")