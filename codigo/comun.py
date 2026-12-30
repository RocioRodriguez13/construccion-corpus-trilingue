"""
COMÚN — rutas, mapa de reemplazo, alfabeto esperado, métricas y registro.

"""

import csv
import sys
from pathlib import Path
import json

if hasattr(sys.stdout, "reconfigure"):   # Si la terminal de Python permite reconfigurar la salida...
    sys.stdout.reconfigure(encoding="utf-8")  # ...la fuerza a UTF-8 para que ẽ, ĩ, ũ, ỹ no salgan rotas al imprimir


# .resolve() da la ruta absoluta; primer .parent es /codigo; segundo .parent es la raíz del proyecto
BASE = Path(__file__).resolve().parent.parent

DIR_DATOS = BASE / "datos" # Carpeta donde vive el PDF original
DIR_RESULTADOS = BASE / "resultados"
DIR_FIGURAS = BASE / "figuras"
DIR_REGISTRO = BASE / "registro"

for _carpeta in (DIR_DATOS, DIR_RESULTADOS, DIR_FIGURAS, DIR_REGISTRO):
    _carpeta.mkdir(parents=True, exist_ok=True) # Crea las 4 carpetas si no existen; no falla si ya existen


RUTA_PDF = DIR_DATOS / "KGDict.pdf"  # Ruta esperada del diccionario
if not RUTA_PDF.exists():
    RUTA_PDF = BASE / "resultado" / "KGDict.pdf"



PAGINA_INICIO = 13  # Primera página del diccionario propiamente dicho
PAGINA_FIN = 150  # Última página del cuerpo (151-176 es el apéndice gramatical)


# Diccionario {glifo_roto_del_PDF : carácter_real_kaingang}
MapeoSustitucion = {
    "æ": "ẽ",   # e con tilde nasal
    "Æ": "Ẽ",
    "ð": "ĩ",   # i con tilde nasal
    "Ð": "Ĩ",
    "ø": "ũ",   # u con tilde nasal
    "Ø": "Ũ",
    "ÿ": "ỹ",   # y con tilde nasal
    "\uf0d8": "",  # glifo de fuente de símbolos -> se elimina
}

# Conjunto (set) con las 8 claves corruptas originales para búsquedas rápidas
CaracteresCorruptosOriginales = set(MapeoSustitucion.keys())

GlifosAEliminar = set()  # Guardará solo los glifos que se reemplazan por "" ('\uf0d8')
for corrupto, correcto in MapeoSustitucion.items():
    if correcto == "":
        GlifosAEliminar.add(corrupto)

CaracteresCorregidos = set() #  # Guardará las 7 nasales destino válidas (ẽ, Ẽ, ĩ, Ĩ, ũ, Ũ, ỹ)
for correcto in MapeoSustitucion.values():
    if correcto != "":
        CaracteresCorregidos.add(correcto)


# El alfabeto legítimo con letras, acentos del portugués, nasales del
# kaingang, puntuación y notación lingüística del diccionario.
ALFABETO_ESPERADO = (
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789"
    "áàâãéêíóôõúçü"
    "ÁÀÂÃÉÊÍÓÔÕÚÇÜ"
    "ẽĩũỹ"
    "ẼĨŨỸ"
    "ýỳÝỲ"
    ".,;:()?!'\"-–—‘’“”«»/ªº°§•#+=<>|~→←[]{}"
)



def corregirCaracteres(texto):
    """Reemplaza cada glifo corrupto por el correcto, según el mapa."""
    for corrupto, correcto in MapeoSustitucion.items():  # Recorre cada par del mapa
        if corrupto in texto:
            texto = texto.replace(corrupto, correcto)  # ...reemplaza todas sus apariciones
    return texto  # Devuelve el string corregido


def corregirTodasLasPalabras(datosPalabras):
    """
    Devuelve una NUEVA lista con el mapa aplicado, conservando todas
    las claves de cada palabra (posición, fuente, etc.).
    """
    listaNueva = []  # No modifica la lista original, crea una nueva
    for palabra in datosPalabras: # Cada 'palabra' es un diccionario {texto, fontname, pagina, ...}
        copia = dict(palabra)  # Clona el diccionario para no pisar el original
        copia["texto"] = corregirCaracteres(palabra["texto"])  # Corrige solo el campo "texto"
        listaNueva.append(copia)   # Agrega la palabra corregida a la nueva lista
    return listaNueva


# MEDICIÓN (las usa Fase 1 y Fase 2)

def contarCaracteres(datosPalabras):
    """
    Cuenta cada carácter y el total. Cuenta SOLO los caracteres que
    están en las palabras: no agrega espacios entre ellas, para que
    el denominador sea el texto real del PDF.
    """
    conteo = {}  # Diccionario {caracter: cantidad}
    totalCaracteres = 0

    for palabra in datosPalabras:  # Recorre cada diccionario de palabra (contiene info de la palabra)
        for caracter in palabra["texto"]:  # Recorre letra por letra (sin sumar espacios entre palabras)
            totalCaracteres = totalCaracteres + 1
            if caracter in conteo:
                conteo[caracter] = conteo[caracter] + 1
            else:
                conteo[caracter] = 1

    return conteo, totalCaracteres  # Devuelve tabla de frecuencias y el total


def tasaDanio(datosPalabras, paginaInicio=PAGINA_INICIO, paginaFin=PAGINA_FIN):
    """
    Tasa de daño = glifos corruptos / caracteres totales, en porcentaje.
    Se mide sobre un rango explícito para comparar el antes y el
    después sobre la misma base.
    """
    totalCaracteres = 0
    totalCorruptos = 0

    for palabra in datosPalabras:
        if palabra["pagina"] < paginaInicio or palabra["pagina"] > paginaFin: # Ignora preliminares (<13) y apéndice (>150)
            continue
        for caracter in palabra["texto"]:
            totalCaracteres = totalCaracteres + 1
            if caracter in CaracteresCorruptosOriginales:  # Si la letra está en {æ, Æ, ð, Ð, ø, Ø, ÿ, \uf0d8}
                totalCorruptos = totalCorruptos + 1

    if totalCaracteres == 0:  # Evita división por cero si viniera vacío
        tasa = 0.0
    else:
        tasa = (totalCorruptos / totalCaracteres) * 100 # Porcentaje de daño

    return {
        "tasa": tasa,
        "corruptos": totalCorruptos,
        "caracteres": totalCaracteres,
    }


def resumenDanio(datosPalabras, paginaInicio=PAGINA_INICIO, paginaFin=PAGINA_FIN):
    """
    Daño residual: caracteres fuera del alfabeto esperado, medidos
    sobre el mismo rango que la tasa de daño, para que las dos cifras
    del informe sean comparables entre fases.
    """
    conteo, totalCaracteres = contarCaracteres([   # Llama a contarCaracteres filtrando solo las palabras entre páginas 13 y 150
        p for p in datosPalabras
        if paginaInicio <= p["pagina"] <= paginaFin
    ])

    raros = {}  # Guardará caracteres fuera de ALFABETO_ESPERADO
    for caracter, cantidad in conteo.items(): 
        if caracter in ALFABETO_ESPERADO:
            continue  # Si es un carácter esperado, lo salta
        raros[caracter] = cantidad  # Si no, lo anota como atípico/raro

    totalRaros = 0
    for cantidad in raros.values():
        totalRaros = totalRaros + cantidad # Suma total de apariciones raras (en el cuerpo limpio fueron 3)

    if totalCaracteres == 0:
        tasa = 0.0
    else:
        tasa = (totalRaros / totalCaracteres) * 100

    return {
        "caracteres": totalCaracteres,
        "raros": totalRaros,
        "tasa": tasa,
        "detalle": raros,
    }


def informarDanio(resumen):
    print("Daño residual") # Imprime el diccionario que devolvió resumenDanio()
    print(f"  Caracteres analizados : {resumen['caracteres']}")
    print(f"  Caracteres raros      : {resumen['raros']}")
    print(f"  Tasa de daño residual : {resumen['tasa']:.4f} %")

    if resumen["detalle"]:  # Si hubo caracteres raros, los ordena de mayor a menor
        print("  Caracteres atípicos remanentes:")
        ordenado = sorted(
            resumen["detalle"].items(), key=lambda par: par[1], reverse=True
        )
        for caracter, cantidad in ordenado[:10]:  # Muestra hasta los 10 primeros con su código Unicode (U+XXXX)
            print(f"    {caracter!r} (U+{ord(caracter):04X}): {cantidad} apariciones")
    print()


def guardarMetricas(fase, filas):
    """
    Escribe las métricas de una fase en resultados/metricas.csv.
    Si la fase ya tenía filas de una corrida anterior, las reemplaza:
    así el archivo refleja siempre la última corrida y no acumula
    duplicados al reprocesar el pipeline.
    """
    ruta = DIR_RESULTADOS / "metricas.csv"

    filasPrevias = []
    if ruta.exists(): # Si ya existe metricas.csv...
        with open(ruta, "r", encoding="utf-8", newline="") as archivo:
            lector = csv.reader(archivo, delimiter=";")
            next(lector, None) # ...salta la cabecera
            for fila in lector:
                if len(fila) > 0 and fila[0] != fase: # Conserva las filas de OTRAS fases, descarta las viejas de ESTA fase
                    filasPrevias.append(fila)

    with open(ruta, "w", encoding="utf-8", newline="") as archivo:  # Reescribe el CSV limpio sin duplicados
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(["fase", "metrica", "valor", "unidad", "base"])
        for fila in filasPrevias:
            escritor.writerow(fila)
        for nombre, valor, unidad, base in filas: # Agrega las métricas nuevas de esta corrida
            escritor.writerow([fase, nombre, valor, unidad, base])

#Agrupar palabras en líneas (lo usan Fase 2 y Fase 3)

def juntarPalabrasEnLinea(pagina, columna, palabras):
    """Construye el diccionario de una línea a partir de sus palabras."""
    palabrasOrdenadas = sorted(palabras, key=lambda p: p["x0"]) # Ordena de izquierda a derecha según x0
    texto = " ".join(p["texto"] for p in palabrasOrdenadas) # Une los textos con un espacio


    sumaTops = 0
    for p in palabrasOrdenadas:
        sumaTops = sumaTops + p["top"]
    topPromedio = sumaTops / len(palabrasOrdenadas)    # Calcula la altura vertical promedio de la línea

    return {
        "pagina": pagina,
        "columna": columna,
        "top": topPromedio,
        "palabras": palabrasOrdenadas,
        "texto": texto,
    }

def armarLineasPorAltura(datos, tolerancia=3):
    """
    Agrupa palabras en líneas según su posición vertical (top), separadas
    por página y columna. Dos palabras están en la misma línea si su top
    difiere en menos de 'tolerancia' puntos.
    """
    grupos = {} # Agrupa primero por (pagina, columna) para no mezclar columnas
    for palabra in datos:
        clave = (palabra["pagina"], palabra["columna"])
        if clave in grupos:
            grupos[clave].append(palabra)
        else:
            grupos[clave] = [palabra]

    lineas = []
    for (pagina, columna), palabras in grupos.items():
        palabrasOrdenadas = sorted(palabras, key=lambda p: (p["top"], p["x0"]))  # Ordena de arriba hacia abajo (top) y de izquierda a derecha (x0)
        lineaActual = []
        topReferencia = None

        for palabra in palabrasOrdenadas:
            if topReferencia is None: # Primera palabra de la primera línea
                lineaActual.append(palabra)
                topReferencia = palabra["top"]
            else:
                diferencia = abs(palabra["top"] - topReferencia)
                if diferencia <= tolerancia:  # Si difiere <= 3 puntos en vertical, pertenece a la misma línea
                    lineaActual.append(palabra)
                else: # Si bajó más de 3 pt, cierra la línea anterior y abre otra
                    lineas.append(juntarPalabrasEnLinea(pagina, columna, lineaActual))
                    lineaActual = [palabra]
                    topReferencia = palabra["top"]

        if len(lineaActual) > 0:   # Cierra la última línea que quedó abierta en esa columna
            lineas.append(juntarPalabrasEnLinea(pagina, columna, lineaActual))

    lineas.sort(key=lambda l: (l["pagina"], l["columna"], l["top"]))  # Ordena todo el libro: pág -> col 1/2 -> arriba/abajo
    return lineas



def guardarCuerpoLimpio(palabras, nombre="cuerpo_limpio.json"):
    """Guarda la lista de palabras limpias para la fase siguiente."""
    ruta = DIR_RESULTADOS / nombre
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(palabras, archivo, ensure_ascii=False)  # ensure_ascii=False guarda ẽ, ã, ç reales y no '\u1ebd'
    return ruta


def cargarCuerpoLimpio(nombre="cuerpo_limpio.json"):
    """
    Carga el corpus limpio de la Fase 2. Si no existe, corta con un
    mensaje claro: hay que correr la Fase 2 antes que la Fase 3.
    """
    ruta = DIR_RESULTADOS / nombre
    if not ruta.exists():
        raise FileNotFoundError(
            "No se encontró " + str(ruta)
            + ". Corré primero fase2_estructura.py."
        )
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)

#REGISTRO (LOG): las fases escriben acá en vez de usar print() para el detalle.

_archivoLog = None  # Variable global que apunta al .txt abierto mientras corre una fase


def iniciarLog(archivo):
    """Registra el archivo (ya abierto) donde escribir el detalle."""
    global _archivoLog
    _archivoLog = archivo # Asigna el archivo abierto


def escribirLog(mensaje=""):
    """Escribe una línea en el registro, o imprime si no hay archivo."""
    if _archivoLog is not None:
        _archivoLog.write(str(mensaje) + "\n") # Escribe en el archivo .txt si hay log activo
    else:
        print(mensaje)


def cerrarLog():
    """Deja de apuntar al archivo: lo cierra el 'with' que lo abrió."""
    global _archivoLog
    _archivoLog = None  