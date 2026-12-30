import pandas as pd
from pathlib import Path

for path in Path(".").rglob("*"):
    if path.suffix.lower() not in {".csv", ".tsv", ".xlsx"}:
        continue
    try:
        if path.suffix.lower() == ".xlsx":
            df = pd.read_excel(path)
        else:
            df = pd.read_csv(path, sep=None, engine="python")
    except Exception:
        continue

    for col in df.columns:
        mask = df[col].astype(str).str.contains("origen", case=False, na=False)
        if mask.any():
            print(f"\n=== {path.name} | columna: {col} | {mask.sum()} filas")
            print(df[mask].to_string())