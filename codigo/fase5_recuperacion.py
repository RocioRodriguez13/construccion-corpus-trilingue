from comun import DIR_RESULTADOS
import fase5_traduccion as fase5

cache = fase5.cargarCache()
control = {"nuevas": 0, "errores": 0, "caracteres": 0,
           "detenido": True, "rechazado": False}

fase5.escribirTrilingue(
    DIR_RESULTADOS / "ejemplos.tsv",
    DIR_RESULTADOS / "ejemplos_trilingue.tsv",
    DIR_RESULTADOS / "revision_ejemplos.tsv",
    cache, control,
)

fase5.escribirTrilingue(
    DIR_RESULTADOS / "glosas_kg_pt.tsv",
    DIR_RESULTADOS / "glosas_trilingue.tsv",
    DIR_RESULTADOS / "revision_glosas.tsv",
    cache, control,
)

print("Reconstruido sin llamadas a la API.")


import fase5_traduccion as f
cache = f.cargarCache()
limpio, borradas = f.limpiarCache(cache)
print("en cache:", len(cache), "quedarian:", len(limpio), "borradas:", borradas)