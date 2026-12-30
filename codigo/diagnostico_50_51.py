import fase5_traduccion as f

filas = []
with open(f.DIR_RESULTADOS / "trilingue.tsv", "r", encoding="utf-8") as a:
    cabecera = a.readline()
    for linea in a:
        partes = linea.rstrip("\n").split("\t")
        if len(partes) >= 3 and partes[0] != "kaingang":
            filas.append({"kaingang": partes[0], "portugues": partes[1], "espanol": partes[2]})

cache = f.cargarCache()

tokens_corpus = []
for fila in filas:
    for m in f.PATRON_PRESTAMO.finditer(fila["portugues"]):
        tokens_corpus.append((m.group(0), fila["portugues"], fila["espanol"]))

tokens_cache = []
for portugues in cache:
    for m in f.PATRON_PRESTAMO.finditer(portugues):
        tokens_cache.append((m.group(0), portugues, cache[portugues]))

print(f"Tokens de préstamo en CORPUS (trilingue.tsv) : {len(tokens_corpus)}")
print(f"Tokens de préstamo en CACHÉ                  : {len(tokens_cache)}")

en_corpus_set = {t[0] + "||" + t[1] for t in tokens_corpus}
en_cache_set = {t[0] + "||" + t[1] for t in tokens_cache}

solo_en_cache = en_cache_set - en_corpus_set
solo_en_corpus = en_corpus_set - en_cache_set

if solo_en_cache:
    print("\nTokens que están en la CACHÉ pero NO en el CORPUS final:")
    for item in solo_en_cache:
        prestamo, pt = item.split("||")
        print(f"  -> Préstamo: {prestamo} | Portugués: {pt}")

if solo_en_corpus:
    print("\nTokens que están en el CORPUS pero NO en la CACHÉ:")
    for item in solo_en_corpus:
        prestamo, pt = item.split("||")
        print(f"  -> Préstamo: {prestamo} | Portugués: {pt}")

if not solo_en_cache and not solo_en_corpus:
    print("\n¡Ambos tienen exactamente los mismos tokens!")