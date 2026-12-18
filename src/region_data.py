"""Loaders for the two region-level datasets.

Vision 2050 (ICCT, Jan 2026): electric share of new sales and of the vehicle stock,
  27 markets x 5 scenarios x 6 years x 3 vehicle types.  File: data/raw/Supplementary_data_2025_readme.xlsx
IEA World Energy Outlook 2025, free dataset (regional tables, CC BY-NC-SA 4.0):
  electricity generation by source.  File: data/raw/iea_weo2025_free_regions.csv
  "Rest of …" regions are computed as parent region minus its sub-regions
  (generation in TWh adds up, so this is exact).
"""
from __future__ import annotations

import pandas as pd

from src.icct_data import PROJECT_ROOT

V2050_PATH = PROJECT_ROOT / "data" / "raw" / "Supplementary_data_2025_readme.xlsx"
IEA_PATH = PROJECT_ROOT / "data" / "raw" / "iea_weo2025_free_regions.csv"

V2050_YEARS = (2024, 2030, 2035, 2040, 2045, 2050)
IEA_YEARS = (2024, 2035, 2050)
IEA_SCENARIOS = {
    "Stated Policies Scenario": "Stated Policies",
    "Current Policies Scenario": "Current Policies",
}
RESIDUALS = {  # new region: (parent, [children])
    "Rest of Asia Pacific": ("Asia Pacific", ["China", "India", "Japan", "Southeast Asia"]),
    "Canada and Mexico": ("North America", ["United States"]),
    "Rest of Central and South America": ("Central and South America", ["Brazil"]),
    "Rest of Europe": ("Europe", ["European Union"]),
    "Rest of Eurasia": ("Eurasia", ["Russia"]),
}


def load_v2050(path=V2050_PATH) -> pd.DataFrame:
    """region | scenario | vehicle | year | new_sales_pct | on_road_pct (0-100)."""
    sales = pd.read_excel(path, sheet_name="EV Sales Shares (3 segments)", usecols="A:E")
    stock = pd.read_excel(path, sheet_name="EV Stock share (3 segments)", usecols="A:E")
    sales = sales.rename(columns={"% of Total New Sales": "new_sales_pct"})
    stock = stock.rename(columns={"% of Total Stock": "on_road_pct"})
    df = sales.merge(stock, on=["Year", "Region", "Scenario", "Category"], how="outer")
    df = df.rename(columns={"Year": "year", "Region": "region", "Scenario": "scenario",
                            "Category": "vehicle"})
    df["vehicle"] = df["vehicle"].replace({"Two-and three-wheelers": "Two- and three-wheelers"})
    for c in ("new_sales_pct", "on_road_pct"):
        df[c] = df[c] * 100
    return df


def load_iea(path=IEA_PATH) -> pd.DataFrame:
    """One row per region, scenario and year:

    region | scenario | year | clean_pct | renewables_pct | nuclear_pct | coal_pct | gas_pct
           | other_pct | co2_g_kwh

    - The shares are of all electricity generated. other_pct = oil and small sources the
      IEA does not list separately (total minus the listed ones).
    - co2_g_kwh = CO₂ from the power sector divided by electricity generated. Approximate:
      the IEA's power-sector CO₂ also includes heat from combined heat and power plants.
    - 2024 is historical (same for every scenario); 2035 and 2050 are projections.
    """
    raw = pd.read_csv(path)
    gen = raw[raw["FLOW"] == "Electricity generation"].pivot_table(
        index=["SCENARIO", "YEAR", "REGION"], columns="PRODUCT", values="VALUE", aggfunc="sum")
    co2 = raw[(raw["CATEGORY"] == "CO2 total") & (raw["FLOW"] == "Power sector inputs")
              ].pivot_table(index=["SCENARIO", "YEAR", "REGION"], values="VALUE", aggfunc="sum")
    gen = gen.join(co2.rename(columns={"VALUE": "CO2"}), how="left")

    rows = []
    for scen_raw, scen in IEA_SCENARIOS.items():
        for year in IEA_YEARS:
            key = ("Historical", 2024) if year == 2024 else (scen_raw, year)
            if key not in gen.index.droplevel(2):
                continue
            tab = gen.loc[key].copy()
            # "Rest of ..." regions: parent minus its listed parts (TWh and Mt add up)
            for new, (parent, kids) in RESIDUALS.items():
                if parent in tab.index and all(k in tab.index for k in kids):
                    tab.loc[new] = tab.loc[parent] - tab.loc[kids].sum()
            for region, r in tab.iterrows():
                total = r.get("Total")
                if not total or pd.isna(total):
                    continue
                share = lambda p: float(r.get(p, 0) or 0) / total * 100  # noqa: E731
                listed = share("Coal") + share("Natural gas") + share("Nuclear") + share("Renewables")
                co2_mt = r.get("CO2")
                rows.append(dict(
                    region=region, scenario=scen, year=year,
                    clean_pct=share("Renewables") + share("Nuclear"),
                    renewables_pct=share("Renewables"), nuclear_pct=share("Nuclear"),
                    coal_pct=share("Coal"), gas_pct=share("Natural gas"),
                    other_pct=max(0.0, 100 - listed),
                    # Mt / TWh = 10^12 g / 10^9 kWh = 1000 g/kWh
                    co2_g_kwh=float(co2_mt) / total * 1000 if pd.notna(co2_mt) else None,
                ))
    return pd.DataFrame(rows)


def get_v2050() -> pd.DataFrame:
    import streamlit as st

    @st.cache_data(show_spinner="Loading vehicle data…")
    def _c():
        return load_v2050()
    return _c()


def get_iea() -> pd.DataFrame:
    import streamlit as st

    @st.cache_data(show_spinner="Loading electricity data…")
    def _c(version):
        return load_iea()
    return _c("mix+co2")      # change the text when load_iea gets new columns


def get_country_regions() -> pd.DataFrame:
    import streamlit as st

    from src.regions import country_regions

    @st.cache_data
    def _c():
        return country_regions()
    return _c()
