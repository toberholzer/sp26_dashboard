"""Load and lightly tidy the ICCT public dashboard workbook.

Everything here is a *reading* layer: no values are changed, imputed or
derived. Python 3.9 compatible.

Usage
-----
    from src.icct_data import load_icct, DEFAULT_PATH
    data = load_icct(DEFAULT_PATH)
    data["health_2024"].head()
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = PROJECT_ROOT / "data" / "raw" / "icct_public_dashboard_data_2026-11-03.xlsx"

# Excel sheet name -> short python key
SHEETS: Dict[str, str] = {
    "Data_catalog": "catalog",
    "Dashboard_metrics_long": "metrics_long",
    "Health_2024": "health_2024",
    "Avoided_2024_2050": "avoided_2024_2050",
    "Region_shares_2024": "region_shares_2024",
    "Vehicle_shares_2024": "vehicle_shares_2024",
    "Emission_scope_2024": "emission_scope_2024",
    "Exposure_2024": "exposure_2024",
    "Global_trends_2050": "global_trends_2050",
    "Geography_lookup": "geography_lookup",
    "Scenario_lookup": "scenario_lookup",
    "Companion_ghg_shares": "companion_ghg_shares",
    "Companion_ev_sales": "companion_ev_sales",
    "Companion_ambition_gaps": "companion_ambition_gaps",
    "Quality_flags": "quality_flags",
}

# Text columns that act as dimensions (filters / colour groups) in a dashboard
CATEGORICAL_COLS = [
    "geography", "geography_type", "income_group", "region", "health_outcome",
    "pollutants", "pollutant", "scenario", "reference_scenario",
    "comparison_scenario", "vehicle_class", "measure", "emissions_scope",
    "metric", "unit", "market", "source_dataset", "source_table",
    "source_figure", "model_version", "source_report",
]

# Rows that are sums of other rows; never add these to country rows
AGGREGATE_NAMES = {"European Union", "Global total", "Global", "World"}


def _tidy(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    for col in df.columns:
        if col in CATEGORICAL_COLS:
            df[col] = df[col].astype("category")
    for name_col in ("geography", "market"):
        if name_col in df.columns:
            df["is_aggregate"] = df[name_col].astype(str).isin(AGGREGATE_NAMES)
            if "geography_type" in df.columns:
                df["is_aggregate"] |= df["geography_type"].astype(str).str.contains(
                    "aggregate", case=False, na=False
                )
            break
    return df.reset_index(drop=True)


def load_icct(path: Path | str = DEFAULT_PATH) -> Dict[str, pd.DataFrame]:
    """Return {short_key: DataFrame} for every data sheet in the workbook."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Workbook not found at {path}. Put the ICCT .xlsx in data/raw/."
        )
    raw = pd.read_excel(path, sheet_name=None, engine="openpyxl")
    missing = [s for s in SHEETS if s not in raw]
    if missing:
        raise ValueError(f"Expected sheets missing from workbook: {missing}")
    return {key: _tidy(raw[sheet]) for sheet, key in SHEETS.items()}


def load_readme(path: Path | str = DEFAULT_PATH) -> pd.DataFrame:
    """The START_HERE sheet as a two-column key/value table (warnings, sources)."""
    df = pd.read_excel(path, sheet_name="START_HERE", header=None, engine="openpyxl")
    df = df.dropna(how="all").iloc[:, :2]
    df.columns = ["item", "value"]
    return df.reset_index(drop=True)
