import fase5_traduccion as f

for nombre in ["ejemplos", "glosas_kg_pt"]:
    filas = f.leerPares(f.DIR_RESULTADOS / (nombre + ".tsv"))
    marcadas = []
    for fila in filas:
        if "v1:" in fila["portugues"]:
            marcadas.append(fila)
    print(f"\n{nombre} -> {len(marcadas)} filas con 'v1:'")
    for fila in marcadas[:5]:
        print("   ", fila["kaingang"], "|", fila["portugues"][:90])