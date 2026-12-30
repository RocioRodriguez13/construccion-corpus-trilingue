import fase5_traduccion as f

cache = f.cargarCache()
conservar = {}
purgadas = 0

for portugues in cache:
    # Si contiene nasal kaingang (préstamo), la sacamos para retraducirla con máscara
    if f.PATRON_PRESTAMO.search(portugues):
        purgadas = purgadas + 1
        continue
    conservar[portugues] = cache[portugues]

f.guardarCache(conservar)
print(f"Conservadas: {len(conservar)} | Purgadas: {purgadas}")