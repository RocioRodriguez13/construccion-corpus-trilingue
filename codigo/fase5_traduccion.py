
import html
import json
import os
import re
import shutil
import time

import requests

from comun import (
    DIR_RESULTADOS,
    DIR_REGISTRO,
    iniciarLog,
    escribirLog,
    cerrarLog,
    guardarMetricas,
)


ORIGEN = "pt"
DESTINO = "es"


CORREO = os.environ.get("MYMEMORY_EMAIL", "")

# Se sube a mano en cada corrida: da un registro por corrida en lugar de
# sobrescribir siempre el mismo. La figura 5.1 lee estos archivos.
CORRIDA = 3

SEGUNDOS_ESPERA = 1.0
MAX_REINTENTOS = 4
MAX_BYTES = 500

# Por encima de esta fracción, la fila es casi todo kaingang: enmascararla borra justamente lo que había que traducir y el resultado empeora.
MAX_FRACCION_PROTEGIDA = 40.0

NASALES = ["ẽ", "ĩ", "ũ", "ỹ", "ŋ"]
MARCAS_PORTUGUESAS = ["ç", "nh", "lh", "ã", "õ"]
MARCADOR = "QZ{:03d}ZX"
MAX_MARCADORES = 99

RUTA_CACHE = DIR_RESULTADOS / "cache_traduccion.json"

# El préstamo es el token, no la puntuación que lo rodea: en '(kãgtỹgãr)'
# se protege solo kãgtỹgãr y el paréntesis queda a la vista del motor.
PATRON_PRESTAMO = re.compile(
    r"[^\s,.;:!?¡¿\"“”()\[\]]*[ẽĩũỹŋ][^\s,.;:!?¡¿\"“”()\[\]]*"
)


# MÁSCARA Y PROTECCIÓN DE PRÉSTAMOS

def proteger(texto):
    mapa = {}
    partes = []
    ultimo = 0

    for coincidencia in PATRON_PRESTAMO.finditer(texto):
        if len(mapa) >= MAX_MARCADORES:
            break
        clave = MARCADOR.format(len(mapa))
        mapa[clave] = coincidencia.group(0)
        partes.append(texto[ultimo:coincidencia.start()])
        partes.append(clave)
        ultimo = coincidencia.end()

    partes.append(texto[ultimo:])
    return "".join(partes), mapa


def restaurarCaja(original, marcador_encontrado):
    """Preserva mayúsculas si el motor alteró la caja del marcador."""
    if marcador_encontrado.isupper():
        return original
    if marcador_encontrado.islower():
        return original.lower()
    if marcador_encontrado.istitle():
        return original.capitalize()
    return original


def restaurar(traduccion, mapa):
    texto = traduccion
    perdidos = []
    claves = list(mapa.keys())
    claves.sort(key=len, reverse=True)

    for clave in claves:
        # Búsqueda  a mayúsculas por si la API cambió QZ000ZX por qz000zx
        patron_clave = re.compile(re.escape(clave), re.IGNORECASE)
        coincidencia = patron_clave.search(texto)
        if coincidencia:
            marcador_hallado = coincidencia.group(0)
            reemplazo = restaurarCaja(mapa[clave], marcador_hallado)
            texto = texto[:coincidencia.start()] + reemplazo + texto[coincidencia.end():]
        else:
            perdidos.append(clave)

    return texto, perdidos


def fraccionProtegida(texto, mapa):
    "Porcentaje de caracteres que quedaron dentro de la máscara."
    total = 0
    for valor in mapa.values():
        total = total + len(valor)
    if len(texto) == 0:
        return 0.0
    return 100.0 * total / len(texto)


# CACHE Y PURGA
def cargarCache():
    if os.path.exists(RUTA_CACHE):
        with open(RUTA_CACHE, "r", encoding="utf-8") as archivo:
            return json.load(archivo)
    return {}


def guardarCache(cache):
    with open(RUTA_CACHE, "w", encoding="utf-8") as archivo:
        json.dump(cache, archivo, ensure_ascii=False)


def prestamosPerdidos(portugues, espanol):
    "Préstamos del portugués que no sobrevivieron en el español."
    perdidos = []
    for coincidencia in PATRON_PRESTAMO.finditer(portugues):
        if coincidencia.group(0) not in espanol:
            perdidos.append(coincidencia.group(0))
    return perdidos


def limpiarCache(cache):
    limpio = {}
    sospechosas = 0
    sinPrestamo = 0

    for portugues in cache:
        espanol = cache[portugues]

        if tieneSospechoso(espanol, portugues):
            sospechosas = sospechosas + 1
            continue

        perdidos = prestamosPerdidos(portugues, espanol)
        if len(perdidos) > 0:
            sinPrestamo = sinPrestamo + 1
            continue

        limpio[portugues] = espanol

    return limpio, sospechosas, sinPrestamo


# LECTURA

def leerPares(ruta):
    "Lee un TSV de dos columnas sin la cabecera."
    filas = []
    with open(ruta, "r", encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.rstrip("\n")
            if len(linea) == 0:
                continue
            columnas = linea.split("\t")
            if len(columnas) < 2:
                continue
            if columnas[0] == "kaingang":
                continue
            filas.append({"kaingang": columnas[0], "portugues": columnas[1]})
    return filas


# API Y CLASIFICACIÓN DE ESTADOS

def clasificar(datos):
    estado = str(datos.get("responseStatus", ""))
    detalle = str(datos.get("responseDetails", "")).upper()
    texto = str(datos.get("responseData", {}).get("translatedText", "")).upper()

    if "INVALID LANGUAGE PAIR" in detalle or "INVALID LANGUAGE PAIR" in texto:
        return "rechazado"
    if "MYMEMORY WARNING" in texto or "QUOTA" in detalle:
        return "limite"
    if estado != "200":
        return "error"
    return "ok"


def pedirTraduccion(texto):
    """
    Devuelve (traduccion, estado).
    Estado: 'ok', 'limite', 'error', 'largo', 'rechazado'.
    """
    if len(texto.encode("utf-8")) > MAX_BYTES:
        return "", "largo"

    url = "https://api.mymemory.translated.net/get"
    parametros = {
        "q": texto,
        "langpair": ORIGEN + "|" + DESTINO,
    }
    if CORREO:
        parametros["de"] = CORREO

    for intento in range(MAX_REINTENTOS):
        try:
            respuesta = requests.get(url, params=parametros, timeout=30)

            if respuesta.status_code == 429:
                espera = 10 * (intento + 1)
                escribirLog("    tope de uso, esperando " + str(espera) + "s")
                time.sleep(espera)
                continue

            datos = respuesta.json()
            estado = clasificar(datos)

            if estado == "limite" or estado == "rechazado":
                return "", estado
            if estado == "error":
                time.sleep(3)
                continue

            traduccion = datos["responseData"]["translatedText"]
            traduccion = html.unescape(traduccion)
            traduccion = " ".join(traduccion.split())

            if len(traduccion) == 0:
                return "", "error"
            return traduccion, "ok"

        except Exception as error:
            escribirLog("    error de red: " + str(error)[:70])
            time.sleep(3)

    return "", "error"


def traducirProtegido(texto):
    enmascarado, mapa = proteger(texto)

    if fraccionProtegida(texto, mapa) > MAX_FRACCION_PROTEGIDA:
        return "", "sospechoso_origen"

    traduccion, estado = pedirTraduccion(enmascarado)

    if estado != "ok":
        return "", estado

    restaurado, perdidos = restaurar(traduccion, mapa)

    if len(perdidos) > 0:
        escribirLog("    marcador perdido: " + ", ".join(perdidos))
        return "", "marcador"

    return restaurado, "ok"


# VALIDACIÓN

def contarNasales(texto):
    total = 0
    for caracter in texto:
        if caracter in NASALES:
            total = total + 1
    return total


def tieneSospechoso(texto, referencia=""):
    """
    Marca corrupción comparando contra la referencia (el portugués):
    solo es sospechoso lo que aparece en el texto y no en la referencia.
    Así una pregunta con '?' no se confunde con una corrupción.
    """
    if "..." in texto and "..." not in referencia:
        return True
    if "ε" in texto and "ε" not in referencia:
        return True
    if texto.count("?") > referencia.count("?"):
        return True
    return False


def motivoRevision(portugues, espanol, prestamos, estado):
    if len(portugues.strip()) == 0:
        return "sin_portugues"
    if estado == "largo":
        return "demasiado_largo"
    if estado == "marcador":
        return "marcador_perdido"
    if estado == "sospechoso_origen":
        return "sospechoso_origen"
    if estado == "rechazado":
        return "rechazado_por_api"
    if len(espanol) == 0:
        return "pendiente"

    # Se sacan los préstamos restituidos por ej. una nasal que no vino de la
    # máscara es corrupción por definición.
    sinPrestamos = espanol
    for prestamo in prestamos:
        sinPrestamos = sinPrestamos.replace(prestamo, " ")

    if contarNasales(sinPrestamos) > 0:
        return "kaingang_sin_traducir"
    if tieneSospechoso(sinPrestamos, portugues):
        return "corrupcion"

    if portugues.lower().strip() == espanol.lower().strip():
        for marca in MARCAS_PORTUGUESAS:
            if marca in portugues:
                return "identico_fallo"
        if contarNasales(portugues) > 0:
            return "identico_fallo"
        return "identico_probable"

    if portugues.strip().endswith((".", "?", "!", ":")):
        if not espanol.strip().endswith((".", "?", "!", ":", '"', "”")):
            if len(espanol) < len(portugues) * 0.6:
                return "perdida"

    return ""


# ESCRITURA Y MÉTRICAS

def escribirTrilingue(rutaFuente, rutaSalida, rutaRevision, cache, control):
    filas = leerPares(rutaFuente)
    revisiones = []

    # Se escribe en un archivo temporal, el definitivo solo se reemplaza  si la escritura terminó entera.
    rutaTemporal = str(rutaSalida) + ".tmp"
    with open(rutaTemporal, "w", encoding="utf-8") as archivo:
        archivo.write("kaingang\tportugues\tespanol\n")

        for numero in range(len(filas)):
            fila = filas[numero]
            portugues = fila["portugues"]
            espanol = cache.get(portugues, "")
            estado = "cache"

            if len(espanol) == 0 and not control["detenido"]:
                espanol, estado = traducirProtegido(portugues)
                control["caracteres"] = control["caracteres"] + len(portugues)

                if estado == "ok":
                    cache[portugues] = espanol
                    control["nuevas"] = control["nuevas"] + 1
                    time.sleep(SEGUNDOS_ESPERA)
                    if control["nuevas"] % 50 == 0:
                        guardarCache(cache)
                        escribirLog("    nuevas traducciones: "
                                    + str(control["nuevas"]))
                elif estado == "limite":
                    control["detenido"] = True
                    escribirLog("    tope diario alcanzado: se corta acá,"
                                " se retoma en la próxima corrida")
                elif estado == "rechazado":
                    control["detenido"] = True
                    escribirLog("    la API rechazó el par de idiomas:"
                                " revisar ORIGEN y DESTINO")
                elif estado == "sospechoso_origen":
                    control["sospechosas"] = control["sospechosas"] + 1
                else:
                    control["errores"] = control["errores"] + 1
            elif len(espanol) == 0:
                estado = "pendiente"

            if len(espanol) > 0:
                control["con_espanol"] = control["con_espanol"] + 1

            prestamos = []
            for coincidencia in PATRON_PRESTAMO.finditer(portugues):
                prestamos.append(coincidencia.group(0))

            archivo.write(fila["kaingang"] + "\t" + portugues + "\t"
                          + espanol + "\n")

            motivo = motivoRevision(portugues, espanol, prestamos, estado)
            if len(motivo) > 0:
                revisiones.append({
                    "id": numero + 1,
                    "motivo": motivo,
                    "kaingang": fila["kaingang"],
                    "portugues": portugues,
                    "espanol": espanol,
                })

    os.replace(rutaTemporal, rutaSalida)
    guardarCache(cache)

    with open(rutaRevision, "w", encoding="utf-8") as archivo:
        archivo.write("id\tmotivo\tkaingang\tportugues\tespanol\n")
        for r in revisiones:
            archivo.write(str(r["id"]) + "\t" + r["motivo"] + "\t"
                          + r["kaingang"] + "\t" + r["portugues"] + "\t"
                          + r["espanol"] + "\n")

    return revisiones, len(filas)


def contarMotivos(revisiones):
    conteo = {}
    for r in revisiones:
        motivo = r["motivo"]
        if motivo in conteo:
            conteo[motivo] = conteo[motivo] + 1
        else:
            conteo[motivo] = 1
    return conteo


def estimarTrabajo(filas, cache):
    """
    Cuenta cadenas únicas pendientes y sus caracteres. Las que superan
    MAX_BYTES se informan aparte: nunca se van a poder enviar.
    """
    unicas = {}
    caracteres = 0
    largas = 0

    for fila in filas:
        portugues = fila["portugues"]
        if portugues in cache:
            continue
        if portugues in unicas:
            continue
        if len(portugues.encode("utf-8")) > MAX_BYTES:
            largas = largas + 1
            continue
        unicas[portugues] = True
        caracteres = caracteres + len(portugues)

    return len(unicas), caracteres, largas


def medirIntegridadPrestamos(cache):
    total = 0
    intactos = 0

    for portugues in cache:
        espanol = cache[portugues]
        for coincidencia in PATRON_PRESTAMO.finditer(portugues):
            total = total + 1
            if coincidencia.group(0) in espanol:
                intactos = intactos + 1

    if total == 0:
        return 0, 0, 0.0
    return total, intactos, 100.0 * intactos / total


# EJECUCIÓN PRINCIPAL

if __name__ == "__main__":

    rutaRegistro = DIR_REGISTRO / f"registro_fase5_{CORRIDA:02d}.txt"

    print("Iniciando Fase 5: traducción al español con MyMemory...")

    if len(CORREO) == 0:
        print("AVISO: MYMEMORY_EMAIL está vacía. La API va a responder 429"
              " y la corrida no va a traducir nada.")

    with open(rutaRegistro, "w", encoding="utf-8") as log:
        iniciarLog(log)
        escribirLog("FASE 5 — Traducción al español (MyMemory, pt|es)\n")
        escribirLog(f"Corrida: {CORRIDA}\n")

        cache = cargarCache()
        if os.path.exists(RUTA_CACHE):
            shutil.copy2(RUTA_CACHE, str(RUTA_CACHE) + ".bak")
        cache, sospechosas, sinPrestamo = limpiarCache(cache)
        guardarCache(cache)
        escribirLog(f"Cadenas en cache: {len(cache)} "
                    f"(purgadas por corrupción: {sospechosas}, "
                    f"por préstamo perdido: {sinPrestamo})\n")

        ejemplos = leerPares(DIR_RESULTADOS / "ejemplos.tsv")
        glosas = leerPares(DIR_RESULTADOS / "glosas_kg_pt.tsv")

        unicasEj, caracteresEj, largasEj = estimarTrabajo(ejemplos, cache)
        unicasGl, caracteresGl, largasGl = estimarTrabajo(glosas, cache)

        escribirLog("=== TRABAJO PENDIENTE ===")
        escribirLog(f"Ejemplos: {len(ejemplos)} filas, "
                    f"{unicasEj} cadenas únicas, {caracteresEj} caracteres, "
                    f"{largasEj} demasiado largas")
        escribirLog(f"Glosas  : {len(glosas)} filas, "
                    f"{unicasGl} cadenas únicas, {caracteresGl} caracteres, "
                    f"{largasGl} demasiado largas")
        escribirLog(f"Ahorro por deduplicación en ejemplos: "
                    f"{len(ejemplos) - unicasEj} llamadas")
        escribirLog(f"Ahorro por deduplicación en glosas  : "
                    f"{len(glosas) - unicasGl} llamadas")
        escribirLog()

        control = {"nuevas": 0, "errores": 0, "caracteres": 0,
                   "detenido": False, "rechazado": False,
                   "sospechosas": 0, "con_espanol": 0}

        print("Traduciendo ejemplos...")
        revisionEjemplos, totalEjemplos = escribirTrilingue(
            DIR_RESULTADOS / "ejemplos.tsv",
            DIR_RESULTADOS / "ejemplos_trilingue.tsv",
            DIR_RESULTADOS / "revision_ejemplos.tsv",
            cache, control,
        )

        print("Traduciendo glosas...")
        revisionGlosas, totalGlosas = escribirTrilingue(
            DIR_RESULTADOS / "glosas_kg_pt.tsv",
            DIR_RESULTADOS / "glosas_trilingue.tsv",
            DIR_RESULTADOS / "revision_glosas.tsv",
            cache, control,
        )

        motivosEjemplos = contarMotivos(revisionEjemplos)
        motivosGlosas = contarMotivos(revisionGlosas)

        totalPres, presIntactos, tasaPres = medirIntegridadPrestamos(cache)
        escribirLog(f"Prestamos: {presIntactos} de {totalPres} intactos "
                    f"({tasaPres:.1f}%)")

        escribirLog("=== REVISIÓN ===")
        escribirLog(f"Ejemplos: {len(revisionEjemplos)} de {totalEjemplos}")
        for motivo in motivosEjemplos:
            escribirLog(f"  {motivo}: {motivosEjemplos[motivo]}")
        escribirLog(f"Glosas: {len(revisionGlosas)} de {totalGlosas}")
        for motivo in motivosGlosas:
            escribirLog(f"  {motivo}: {motivosGlosas[motivo]}")
        escribirLog()
        escribirLog(f"Traducciones nuevas en esta corrida: {control['nuevas']}")
        escribirLog(f"Errores de red: {control['errores']}")
        escribirLog(f"Filas sospechosas de origen: {control['sospechosas']}")
        escribirLog(f"Caracteres enviados: {control['caracteres']}")
        escribirLog(f"Cadenas en cache al terminar: {len(cache)}")
        escribirLog(f"Filas con español al terminar: {control['con_espanol']}")
        escribirLog(f"Corrida detenida por tope de API: {control['detenido']}")

        cerrarLog()

    guardarMetricas("fase5", [
        ("ejemplos_traducidos", totalEjemplos, "pares", "cuerpo"),
        ("glosas_traducidas", totalGlosas, "pares", "cuerpo"),
        ("cadenas_unicas", len(cache), "cadenas", "cuerpo"),
        ("ejemplos_a_revisar", len(revisionEjemplos), "pares", "cuerpo"),
        ("glosas_a_revisar", len(revisionGlosas), "pares", "cuerpo"),
        ("caracteres_enviados", control["caracteres"], "caracteres", "cuerpo"),
        ("filas_con_espanol", control["con_espanol"], "pares", "cuerpo"),
        ("prestamos_intactos", presIntactos, "tokens", "cuerpo"),
        ("tasa_integridad_prestamos", round(tasaPres, 1), "porcentaje", "cuerpo"),
    ])

    print("Filas con español :", control["con_espanol"])
    print("Ejemplos a revisar:", len(revisionEjemplos))
    print("Glosas a revisar  :", len(revisionGlosas))
    print("Corrida detenida  :", control["detenido"])
    print("Registro          :", rutaRegistro)