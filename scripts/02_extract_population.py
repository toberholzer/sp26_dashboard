"""Extract the population numbers the dashboard needs from the UN file.

Input:  data/raw/WPP2024_TotalPopulationBySex.gz   (UN World Population Prospects 2024,
        "Total Population on 01 July", all scenarios, 1950-2100, ~17 MB)
Output: data/processed/population_wpp2024.csv      (countries only, Medium variant,
        2024-2050: iso3 | year | population)

Run once from the project root:  python scripts/02_extract_population.py
Licence of the UN data: CC BY 3.0 IGO.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "WPP2024_TotalPopulationBySex.gz"
OUT = ROOT / "data" / "processed" / "population_wpp2024.csv"

df = pd.read_csv(SRC, compression="gzip", low_memory=False)
df = df[(df["Variant"] == "Medium") & (df["LocTypeName"] == "Country/Area")
        & df["ISO3_code"].notna() & df["Time"].between(2024, 2050)]
out = pd.DataFrame({
    "iso3": df["ISO3_code"],
    "year": df["Time"].astype(int),
    "population": (df["PopTotal"] * 1000).round().astype(int),   # file is in thousands
})
OUT.parent.mkdir(parents=True, exist_ok=True)
out.sort_values(["iso3", "year"]).to_csv(OUT, index=False)
print(f"Saved {len(out)} rows for {out['iso3'].nunique()} countries to {OUT}")
