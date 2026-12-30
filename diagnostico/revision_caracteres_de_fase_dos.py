import json
from comun import DIR_RESULTADOS

ruta = DIR_RESULTADOS / "cuerpo_limpio.json"

with open(ruta, "r", encoding="utf-8") as f:
    datos = json.load(f)

CARACTERES_RAROS = {"ò", "ß"}

print(f"Total de palabras en cuerpo_limpio.json: {len(datos)}\n")

for i, p in enumerate(datos):
    texto = p["texto"]
    encontrados = [c for c in texto if c in CARACTERES_RAROS]
    
    if encontrados:
        # Contexto: 3 palabras antes y 3 palabras después
        vecinas = " ".join(
            datos[j]["texto"] for j in range(max(0, i - 3), min(len(datos), i + 4))
        )
        print(
            f"Pág. {p['pagina']} | Col. {p['columna']} | top: {p['top']:.1f} | "
            f"Fuente: {p['fontname']}"
        )
        print(f"  Palabra   : {texto!r}  (caracteres: {encontrados})")
        print(f"  Contexto  : '...{vecinas}...'\n")