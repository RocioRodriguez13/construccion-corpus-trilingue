"""
codigo/ver_los_17_guiones.py
Busca en los registros de la Fase 2 / Fase 3 los 17 casos de guiones eliminados.
"""

from pathlib import Path
import json

print("Buscando registros de guiones en el proyecto...\n")

# 1. Buscar en archivos de registro (.txt)
archivos_registro = list(Path("../registro").glob("*.txt")) + list(Path(".").glob("*.txt"))
for ruta in archivos_registro:
    with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
        texto = f.read()
        if "guion" in texto.lower() or "verde-azuis" in texto or "verdeazuis" in texto or "17" in texto:
            lineas = texto.split("\n")
            for i, l in enumerate(lineas):
                if any(k in l.lower() for k in ["guion", "hífen", "verde", "fusin", "fusión"]):
                    print(f"[{ruta.name} | Línea {i+1}]")
                    for j in range(max(0, i-1), min(len(lineas), i+3)):
                        print("   ", lineas[j])
                    print()

# 2. Buscar en métricas guardadas (.json)
archivos_metricas = list(Path("../resultados").glob("*.json")) + list(Path(".").glob("*.json"))
for ruta in archivos_metricas:
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
            if isinstance(datos, dict):
                for k, v in datos.items():
                    if "guion" in str(k).lower() or "hifen" in str(k).lower():
                        print(f"Encontrado en {ruta.name}: {k} = {v}")
    except:
        pass