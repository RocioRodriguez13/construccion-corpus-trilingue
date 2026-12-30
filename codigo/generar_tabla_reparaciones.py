"""
codigo/generar_tabla_reparaciones.py
Genera la tabla auditable de reparación para las 13 entradas perdidas por etiquetas POS.
"""

import fase5_traduccion as f

REPARACIONES = [
    (3635, "hẽ ri ke?", "fazendo o quê?", "¿haciendo qué?", "etiqueta cir. pág 24"),
    (6266, "vẽnh kagtĩg", "bobo, ignorância", "tonto, ignorancia", "etiqueta sub.dep. pág 95"),
    (6284, "vẽnh kri fẽ", "vestido", "vestido", "etiqueta sub. pág 96"),
    (6285, "vẽnh kri fẽg ja", "emenda", "enmienda, remiendo", "corte pie pág 96"),
    (6286, "vẽnh kri ven ja", "sombrinha, guarda chuva", "sombrilla, paraguas", "etiqueta sub. pág 96"),
    (6288, "vẽnh kugjer", "lençóis", "sábanas", "etiqueta sub.pl. pág 96"),
    (6290, "vẽnh kujer", "lençol", "sábana", "etiqueta sub. pág 96"),
    (6292, "vẽnh kurynh ja", "pente", "peine", "etiqueta sub. pág 96"),
    (6304, "vẽnh nĩg ja", "aposento, moradia, residência", "aposento, morada, residencia", "etiqueta sub. pág 97"),
    (6305, "vẽnh nĩgre", "lençol, colchão", "sábana, colchón", "etiqueta sub. pág 97"),
    (6309, "vẽnh nyg", "risada", "risa, risotada", "etiqueta sub. pág 97"),
    (6325, "vẽnh prũg", "casamento", "boda, matrimonio", "etiqueta sub. pág 97"),
    (6337, "vẽnh vĩ", "fala, voz, verdade", "habla, voz, verdad", "etiqueta sub. pág 98")
]

ruta_salida = f.DIR_RESULTADOS / "reparaciones_manuales.tsv"
with open(ruta_salida, "w", encoding="utf-8") as a:
    a.write("posicion\tkaingang\tportugues\tespanol\tnota\n")
    for pos, kg, pt, es, nota in REPARACIONES:
        a.write(f"{pos}\t{kg}\t{pt}\t{es}\t{nota}\n")

print(f"Tabla auditable guardada en: {ruta_salida}")
print(f"Total entradas reparadas: {len(REPARACIONES)}")