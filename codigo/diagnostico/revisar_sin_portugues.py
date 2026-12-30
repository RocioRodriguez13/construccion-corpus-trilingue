"""
codigo/revisar_sin_portugues.py
Lista las 13 filas sin portugués con su contexto (fila anterior y siguiente)
para ver exactamente cuáles se pueden recuperar del diccionario.
"""

import fase5_traduccion as f

ruta_trilingue = f.DIR_RESULTADOS / "trilingue.tsv"

filas = []
with open(ruta_trilingue, "r", encoding="utf-8") as a:
    cabecera = a.readline()
    for num, linea in enumerate(a):
        partes = linea.rstrip("\n").split("\t")
        if len(partes) >= 2 and partes[0] != "kaingang":
            kg = partes[0]
            pt = partes[1]
            es = partes[2] if len(partes) > 2 else ""
            filas.append({"posicion": num, "kaingang": kg, "portugues": pt, "espanol": es})

vacias = [f for f in filas if f["portugues"].strip() == ""]

print(f"Total filas en trilingue.tsv: {len(filas)}")
print(f"Filas sin portugués encontradas: {len(vacias)}\n")

for item in vacias:
    pos = item["posicion"]
    print(f"=== POSICIÓN {pos} ===")
    print(f"   Kaingang   : {item['kaingang']}")
    print(f"   Portugués  : {repr(item['portugues'])}")
    print(f"   Español    : {repr(item['espanol'])}")
    
    # Contexto anterior
    if pos > 0:
        ant = filas[pos - 1]
        print(f"   [ANTERIOR] : {ant['kaingang'][:40]} | {ant['portugues'][:40]}")
    # Contexto siguiente
    if pos + 1 < len(filas):
        sig = filas[pos + 1]
        print(f"   [SIGUIENTE]: {sig['kaingang'][:40]} | {sig['portugues'][:40]}")
    print()