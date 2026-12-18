"""Population per country and year (UN World Population Prospects 2024, Medium variant).

Used to turn totals into rates:
- deaths per 100,000 people           -> data/processed/population_wpp2024.csv
  (made by scripts/02_extract_population.py)
- asthma cases per 100,000 under-20s  -> data/processed/population_under20_wpp2024.csv
  (made by scripts/03_extract_under20.py; the ICCT counts asthma for under-20s)
"""
from __future__ import annotations

import pandas as pd

from src.icct_data import PROJECT_ROOT

POP_PATH = PROJECT_ROOT / "data" / "processed" / "population_wpp2024.csv"
UNDER20_PATH = PROJECT_ROOT / "data" / "processed" / "population_under20_wpp2024.csv"


def load_population(path=POP_PATH, under20_path=UNDER20_PATH) -> pd.DataFrame:
    """iso3 | year | population | population_under20"""
    pop = pd.read_csv(path)
    if under20_path.exists():
        pop = pop.merge(pd.read_csv(under20_path), on=["iso3", "year"], how="left")
    return pop


def get_population() -> pd.DataFrame:
    import streamlit as st

    @st.cache_data
    def _c():
        return load_population()
    return _c()
