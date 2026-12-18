"""Load the ICCT supplemental health data (all countries, 2024-2050).

Source: ICCT (2026), supplemental data to "Health benefits of zero-emission
transport through 2050", published on the report's landing page.

Returns ONE long table with a row per scenario x country x outcome x year:

    scenario | geography | iso3 | income_group | region | outcome | year | cases

- outcome:  "premature_deaths" or "new_pediatric_asthma_cases"
- year:     only MODELLED_YEARS (2024, 2030, 2040, 2050) are separate model runs. The
            years in between are straight-line interpolations in the source file.
- iso3 / region come from the Geography_lookup sheet of the first ICCT workbook.

No values are changed. Country totals summed over all rows reproduce the report's
global numbers (e.g. 692,119 deaths in 2024 vs 692,200 in the report).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.icct_data import DEFAULT_PATH, PROJECT_ROOT

SUPP_PATH = PROJECT_ROOT / "data" / "raw" / "2026_global_health_study_supplemental_data.xlsx"
MODELLED_YEARS = (2024, 2030, 2040, 2050)
SHEETS = {
    "Premature deaths": "premature_deaths",
    "New pediatric asthma cases": "new_pediatric_asthma_cases",
}
INCOME_ORDER = ["Low income", "Lower middle income", "Upper middle income", "High income"]


def _norm(name: str) -> str:
    """Make names comparable across files (curly vs straight apostrophes)."""
    return str(name).replace("’", "'").strip()


def load_supplemental(path: Path | str = SUPP_PATH,
                      lookup_path: Path | str = DEFAULT_PATH) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Supplemental data not found at {path}. Put the ICCT file in data/raw/."
        )

    parts = []
    for sheet, outcome in SHEETS.items():
        wide = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
        year_cols = [c for c in wide.columns if str(c).isdigit()]
        long = wide.melt(
            id_vars=["Scenario", "Country/Territory", "Income group"],
            value_vars=year_cols, var_name="year", value_name="cases",
        )
        long["outcome"] = outcome
        parts.append(long)
    df = pd.concat(parts, ignore_index=True)
    df = df.rename(columns={"Scenario": "scenario", "Country/Territory": "geography",
                            "Income group": "income_group"})
    df["year"] = df["year"].astype(int)

    # add iso3 + ICCT region from the first workbook's lookup table
    lookup = pd.read_excel(lookup_path, sheet_name="Geography_lookup", engine="openpyxl")
    lookup = lookup[lookup["geography_type"] == "country_or_territory"]
    lookup = lookup.assign(key=lookup["geography"].map(_norm))[["key", "iso3", "region"]]
    df = df.assign(key=df["geography"].map(_norm)).merge(lookup, on="key", how="left")
    df = df.drop(columns="key")

    df["income_group"] = pd.Categorical(df["income_group"], categories=INCOME_ORDER, ordered=True)
    for c in ("scenario", "outcome", "region"):
        df[c] = df[c].astype("category")
    cols = ["scenario", "geography", "iso3", "income_group", "region", "outcome",
            "year", "cases"]
    return df[cols].sort_values(["outcome", "scenario", "geography", "year"]).reset_index(drop=True)


def get_supplemental() -> pd.DataFrame:
    """Cached version for the Streamlit app (loads the Excel file only once)."""
    import streamlit as st

    @st.cache_data(show_spinner="Loading ICCT country data…")
    def _cached() -> pd.DataFrame:
        return load_supplemental()

    return _cached()


if __name__ == "__main__":
    # Quick self-check: python -m src.supplemental
    df = load_supplemental()
    print(df.head(), "\n")
    print("rows:", len(df), "| countries:", df["geography"].nunique(),
          "| missing iso3:", df.loc[df["iso3"].isna(), "geography"].unique().tolist())
    world = df.groupby(["outcome", "scenario", "year"], observed=True)["cases"].sum()
    print("\nWorld deaths 2024 / 2050:")
    print(world.loc["premature_deaths"].unstack("year")[[2024, 2050]].round())
