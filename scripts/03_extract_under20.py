"""Extract the number of children and teenagers (under 20) per country and year.

Why: the ICCT counts new asthma cases for people under 20 (report p. 6), so the asthma
rate is "per 100,000 under-20s", not per 100,000 people of all ages.

Input:  data/raw/WPP2024_PopulationExposureByAge5GroupSex_Medium.gz
        (UN World Population Prospects 2024, population by 5-year age groups, Medium variant)
        data/processed/population_wpp2024.csv   (total population on 1 July, script 02)
Output: data/processed/population_under20_wpp2024.csv   (iso3 | year | population_under20)

Method: the age file gives person-years lived per age group during the year, which is
almost identical to the mid-year population (differences ~0.2%). To stay consistent with
the total population used elsewhere, we take the SHARE of under-20s from the age file
and multiply it by the 1 July total population.

Run once from the project root:  python scripts/03_extract_under20.py
Licence of the UN data: CC BY 3.0 IGO.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "WPP2024_PopulationExposureByAge5GroupSex_Medium.gz"
TOTAL = ROOT / "data" / "processed" / "population_wpp2024.csv"
OUT = ROOT / "data" / "processed" / "population_under20_wpp2024.csv"

cols = ["ISO3_code", "LocTypeName", "Variant", "Time", "AgeGrpStart", "PopTotal"]
df = pd.read_csv(SRC, compression="gzip", usecols=cols, low_memory=False)
df = df[(df["Variant"] == "Medium") & (df["LocTypeName"] == "Country/Area")
        & df["ISO3_code"].notna() & df["Time"].between(2024, 2050)]

all_ages = df.groupby(["ISO3_code", "Time"])["PopTotal"].sum()
under20 = df[df["AgeGrpStart"] < 20].groupby(["ISO3_code", "Time"])["PopTotal"].sum()
share = (under20 / all_ages).rename("share").reset_index()
share.columns = ["iso3", "year", "share"]

total = pd.read_csv(TOTAL)
out = total.merge(share, on=["iso3", "year"], how="inner")
out["population_under20"] = (out["population"] * out["share"]).round().astype(int)
out = out[["iso3", "year", "population_under20"]].sort_values(["iso3", "year"])
OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False)
print(f"Saved {len(out)} rows for {out['iso3'].nunique()} countries to {OUT}")
