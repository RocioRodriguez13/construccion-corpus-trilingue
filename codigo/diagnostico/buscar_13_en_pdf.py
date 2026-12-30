"""
codigo/buscar_13_en_pdf.py
Busca automáticamente las 13 palabras en el PDF del diccionario y muestra el texto.
"""

from pathlib import Path

# Palabras a buscar  con los caracteres corruptos
LEMAS = [
    "hæ ri ke",
    "vænh kagtðg",
    "vænh kri fæ",
    "vænh kri fæg ja",
    "vænh kri ven ja",
    "vænh kugjer",
    "vænh kujer",
    "vænh kurynh ja",
    "vænh nðg ja",
    "vænh nðgre",
    "vænh nyg",
    "vænh prøg",
    "vænh vð"
]

# Intentamos localizar el archivo PDF en el proyecto
rutas_posibles = list(Path("..").glob("**/*.pdf")) + list(Path(".").glob("**/*.pdf"))
if not rutas_posibles:
    print("No se encontró ningún archivo .pdf en el proyecto.")
    print("Por favor, indicá la ruta de tu PDF.")
    raise SystemExit(1)

ruta_pdf = rutas_posibles[0]
print(f"Usando PDF encontrado: {ruta_pdf}\n")

# Intentamos usar pdfplumber o pypdf
lector_usado = None
paginas_texto = []

try:
    import pdfplumber
    lector_usado = "pdfplumber"
    with pdfplumber.open(ruta_pdf) as pdf:
        for num, pag in enumerate(pdf.pages, 1):
            t = pag.extract_text() or ""
            paginas_texto.append((num, t))
except ImportError:
    try:
        import pypdf
        lector_usado = "pypdf"
        reader = pypdf.PdfReader(str(ruta_pdf))
        for num, pag in enumerate(reader.pages, 1):
            t = pag.extract_text() or ""
            paginas_texto.append((num, t))
    except ImportError:
        print("Instalá pdfplumber o pypdf para leer el PDF:")
        print("pip install pdfplumber")
        raise SystemExit(1)

print(f"Lector: {lector_usado} | Total páginas leídas: {len(paginas_texto)}\n")

for lema in LEMAS:
    print(f"==================================================")
    print(f"BUSCANDO: {lema}")
    print(f"==================================================")
    encontrado = False
    for num_pag, texto in paginas_texto:
        if lema in texto:
            encontrado = True
            lineas = texto.split("\n")
            print(f"--- Página {num_pag} ---")
            for i, l in enumerate(lineas):
                if lema in l:
                    desde = max(0, i - 1)
                    hasta = min(len(lineas), i + 3)
                    for j in range(desde, hasta):
                        prefix = " >> " if j == i else "    "
                        print(f"{prefix}{lineas[j]}")
            print()
    if not encontrado:
        print("   (No se encontró coincidencia exacta en el texto del PDF)\n")