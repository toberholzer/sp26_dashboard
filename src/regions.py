"""Which Vision 2050 market and which IEA region each country belongs to.

Neither source publishes its country lists, so the assignment below is built from
(1) the ICCT region of each country in the health report's Geography_lookup and
(2) well-known groupings (EU-27, ASEAN). It is an approximation, stated as such on
the map. Known grey zones: Israel and Türkiye (the IEA counts both in "Europe"),
Belarus and the Caspian states (IEA "Eurasia"), Egypt (ICCT "Middle East",
IEA "Africa").

Use country_regions() -> DataFrame: iso3 | geography | icct_region | v2050_market | iea_region
"""
from __future__ import annotations

import pandas as pd

from src.icct_data import DEFAULT_PATH

EU27 = {"AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU", "GRC",
        "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD", "POL", "PRT", "ROU", "SVK",
        "SVN", "ESP", "SWE"}
ASEAN = {"BRN", "KHM", "IDN", "LAO", "MYS", "MMR", "PHL", "SGP", "THA", "VNM"}
CASPIAN_EURASIA = {"ARM", "AZE", "BLR", "GEO", "KAZ", "KGZ", "TJK", "TKM", "UZB"}

# --- Vision 2050: single-country markets ---------------------------------------
V2050_SINGLE = {
    "AUS": "Australia", "BRA": "Brazil", "CAN": "Canada", "CHL": "Chile", "CHN": "China",
    "COL": "Colombia", "ISL": "Iceland", "IND": "India", "IDN": "Indonesia", "JPN": "Japan",
    "MEX": "Mexico", "NZL": "New Zealand", "NOR": "Norway", "KOR": "South Korea",
    "CHE": "Switzerland", "THA": "Thailand", "TUR": "Turkey", "GBR": "United Kingdom",
    "USA": "United States", "VNM": "Vietnam",
}


def _v2050_market(iso3: str, icct_region: str) -> str:
    if iso3 in V2050_SINGLE:
        return V2050_SINGLE[iso3]
    if iso3 in EU27:
        return "European Union"
    if iso3 in ASEAN:
        return "Other ASEAN"
    return {
        "Africa": "Africa",
        "Middle East": "Middle East",
        "Europe": "Other Europe",
        "Latin America": "Other Latin America",
        "Asia Pacific": "Other Asia Pacific",
    }.get(icct_region, "")


# --- IEA: most specific region; "Rest of …" are computed as parent minus children ---
def _iea_region(iso3: str, icct_region: str) -> str:
    single = {"USA": "United States", "BRA": "Brazil", "RUS": "Russia", "JPN": "Japan",
              "CHN": "China", "IND": "India"}
    if iso3 in single:
        return single[iso3]
    if iso3 in EU27:
        return "European Union"
    if iso3 in ASEAN:
        return "Southeast Asia"
    if iso3 in CASPIAN_EURASIA:
        return "Rest of Eurasia"
    if iso3 in ("CAN", "MEX"):
        return "Canada and Mexico"
    if iso3 == "EGY":
        return "Africa"
    if iso3 in ("TUR", "ISR"):
        return "Rest of Europe"
    return {
        "Africa": "Africa",
        "Middle East": "Middle East",
        "Europe": "Rest of Europe",
        "Latin America": "Rest of Central and South America",
        "Asia Pacific": "Rest of Asia Pacific",
    }.get(icct_region, "")


def country_regions(lookup_path=DEFAULT_PATH) -> pd.DataFrame:
    lk = pd.read_excel(lookup_path, sheet_name="Geography_lookup", engine="openpyxl")
    lk = lk[lk["geography_type"] == "country_or_territory"].dropna(subset=["iso3"])
    out = lk[["iso3", "geography", "region"]].rename(columns={"region": "icct_region"}).copy()
    out["v2050_market"] = [_v2050_market(i, r) for i, r in zip(out["iso3"], out["icct_region"])]
    out["iea_region"] = [_iea_region(i, r) for i, r in zip(out["iso3"], out["icct_region"])]
    return out.reset_index(drop=True)
