# Corpus Paralelo Trilingüe Kaingang–Portugués–Español

**Autora:** Rocío Rodríguez  
**Contexto:** Trabajo Final — Universidad Nacional de Hurlingham (UNaHur), 2026  
**Tutor:** Emiliano Churruca  

> Proyecto desarrollado como Trabajo Final universitario.

Pipeline de extracción, normalización, traducción asistida con enmascarado de préstamos y validación formal de calidad para construir un corpus paralelo trilingüe a partir del *Dicionário Kaingang–Português / Português–Kaingang* de Ursula Wiesemann (2011).

> **Nota sobre datos y resguardo:** Por criterios de resguardo de la lengua originaria, este repositorio **no incluye** los datos de entrada (`datos/`), los registros de ejecución (`registro/`) ni los archivos del corpus generados (`resultados/`). Se publica el código completo reproducible, las auditorías, las pruebas de invariantes y las figuras de métricas.

* 📄 **[Ver presentación del proyecto (PDF)](docs/presentacion.pdf)**

---

## Arquitectura y Orden de Ejecución del Pipeline

Para reconstruir el corpus localmente desde la fuente hasta el archivo trilingüe final (`resultados/trilingue.tsv`):

1. `codigo/fase1_caracteres.py` — Mapa de reemplazo de nasales y métricas de daño inicial.
2. `codigo/fase2_estructura.py` — Limpieza estructural del cuerpo léxico (páginas 13 a 150).
3. `codigo/fase3_entradas.py` — Estructuración de entradas y campos.
4. `codigo/fase4_corpus.py` — Extracción de pares oracionales y glosas léxicas.
5. `codigo/fase5_traduccion.py` — Traducción automática al español con enmascarado de préstamos (requiere `MYMEMORY_EMAIL`).
6. `codigo/fase5_recuperacion.py` — Reconstrucción desde caché (sin llamadas a la API).
7. `codigo/generar_tabla_reparaciones.py` — Generación de la tabla auditable de reparaciones manuales (13 entradas).
8. `codigo/marcar_procedencia.py` — Ensamblado del corpus final de 4 columnas con trazabilidad de procedencia (`traduccion automatica` vs `manual`).
9. `codigo/verificar_fase5.py` — Comprobación formal de las 7 invariantes técnicas (`PASS`).
10. `codigo/figuras_fase1.py`, `codigo/figura_fase3.py`, `codigo/figura_fase4.py`, `codigo/figura_fase5.py`, `codigo/figura_ejemplos_corpus.py` — Generación de figuras del informe.
11. `codigo/m7_generar_hojas.py` y `codigo/m7_consolidar.py` — Hojas y consolidación estadística de la auditoría humana a ciegas (M7).

### Auditoría y Diagnóstico
* `diagnostico/auditoria_fase3.py` y `diagnostico/verificar_fase3.py` — Auditoría de extracción de entradas (Fase 3).
* `diagnostico/revision_caracteres_de_fase_dos.py` y `codigo/revision_guiones.py` — Verificación puntual de caracteres y guiones.

---

## Instalación y Configuración

```bash
pip install -r requirements.txt
```

Para ejecutar nuevas traducciones en la Fase 5 mediante la API de MyMemory:
* **Windows (PowerShell):** `$env:MYMEMORY_EMAIL="tu_correo@gmail.com"`
* **Linux / macOS:** `export MYMEMORY_EMAIL="tu_correo@gmail.com"`

---

## Trazabilidad de Métricas y Salidas Generadas Localmente

| Elemento en el Informe | Archivo de Respaldo |
| :--- | :--- |
| Corpus trilingüe final (6.418 filas) | `resultados/trilingue.tsv` *(generado localmente, no versionado)* |
| Tabla de reparaciones (13 entradas) | `resultados/reparaciones_manuales.tsv` *(generado localmente, no versionado)* |
| Auditoría M7 (Estrato Precisión, 279 filas) | `resultados/m7_precision_CLASIFICACION.xlsx` *(generado localmente, no versionado)* |
| Auditoría M7 (Estrato Cobertura, 100 filas) | `resultados/m7_cobertura_clasificacion.xlsx` *(generado localmente, no versionado)* |
| Registros de corrida y cobertura | `registro/registro_fase5_*.txt` *(generado localmente, no versionado)* |
| Figura 5.1 (Cobertura acumulada) | `figuras/figura_5_1_cobertura_acumulada.png` |
| Figura 5.2 (Préstamos con máscara) | `figuras/figura_5_2_corrupcion_prestamos.png` |
| Figura 5.3 (Defectos confirmados M7) | `figuras/figura_5_3_defectos_confirmados.png` |
| Hash final del corpus congelado | `SHA-256: 06011CEC1F16C95CD58B35168455AB82BFC206C2254F4DE0F2E52889D958D7C1` |

---

## Resultados Visuales

### Ejemplo de salida del corpus
![Ejemplo del corpus trilingüe](figuras/figura_ejemplo_corpus.png)

### Limpieza y composición (Fases 1 y 4)
![Normalización de nasales antes y después](figuras/figura_nasales_antes_despues.png)

![Composición del corpus](figuras/figura_composicion_corpus.png)

### Cobertura, control de préstamos y auditoría M7 (Fase 5)

![Defectos confirmados M7](figuras/figura_5_3_categorias_error.png)