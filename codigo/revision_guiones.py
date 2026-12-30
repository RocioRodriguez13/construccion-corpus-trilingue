import sys
from pathlib import Path

# Aseguramos que Python encuentre la carpeta 'codigo' sin importar desde dónde lo ejecutes
CARPETA_CODIGO = Path(__file__).resolve().parent
if str(CARPETA_CODIGO) not in sys.path:
    sys.path.insert(0, str(CARPETA_CODIGO))

from comun import (
    RUTA_PDF,
    PAGINA_INICIO,
    PAGINA_FIN,
    corregirTodasLasPalabras,
    armarLineasPorAltura,
)
from fase2_estructura import (
    extraerPalabrasConPosicion,
    borrarPaginaDeCopyright,
    borrarMargenesSuperiorEInferior,
    decidirSiElGuionSeBorra,
)

# 1. Cargamos y aplicamos los mismos filtros previos a juntarPalabrasPartidas
datos = extraerPalabrasConPosicion(RUTA_PDF)
datos = corregirTodasLasPalabras(datos)
datos = borrarPaginaDeCopyright(datos, maxPaginaPreliminar=5, mostrar=False)
datos = [p for p in datos if PAGINA_INICIO <= p["pagina"] <= PAGINA_FIN]
datos = borrarMargenesSuperiorEInferior(datos, corteSuperior=50, corteInferior=710, mostrar=False)

# 2. Buscamos las fusiones por guion de fin de línea
lineas = armarLineasPorAltura(datos, tolerancia=3)

conservados = []

for i in range(len(lineas) - 1):
    linea_actual = lineas[i]
    linea_sig = lineas[i + 1]

    if not linea_actual["palabras"] or not linea_sig["palabras"]:
        continue
    if linea_actual["pagina"] != linea_sig["pagina"] or linea_actual["columna"] != linea_sig["columna"]:
        continue

    ultima = linea_actual["palabras"][-1]
    if ultima["texto"].endswith("-") and len(ultima["texto"]) > 1:
        primera_sig = linea_sig["palabras"][0]
        fusion, se_conservo = decidirSiElGuionSeBorra(ultima["texto"], primera_sig["texto"])

        if se_conservo:
            conservados.append({
                "pagina": ultima["pagina"],
                "columna": ultima["columna"],
                "izq": ultima["texto"],
                "der": primera_sig["texto"],
                "resultado": fusion,
                "contexto": f"{linea_actual['texto']}  //  {linea_sig['texto']}"
            })

print(f"=== GUIONES CONSERVADOS ({len(conservados)}) ===\n")
for c in conservados:
    print(f"Pág. {c['pagina']} (Col. {c['columna']}): '{c['izq']}' + '{c['der']}'  ->  '{c['resultado']}'")
    print(f"   Líneas: {c['contexto']}\n")