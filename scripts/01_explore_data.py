"""Step 1: look at what's in the ICCT workbook before designing anything.

Run from the project root:
    python scripts/01_explore_data.py            # prints everything
    python scripts/01_explore_data.py health_2024  # one table only

Prints, per table: size, columns + dtypes, missing values, the distinct
values of each dimension, the numeric range, and a preview. Then runs a few
consistency checks. Also writes outputs/data_overview.md with the same info.
"""
from __future__ import annotations

import sys
from io import StringIO
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.icct_data import CATEGORICAL_COLS, DEFAULT_PATH, PROJECT_ROOT, load_icct, load_readme  # noqa: E402

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_colwidth", 60)

SKIP_DIMS = {"source_url", "source_dataset", "source_report", "model_version"}
VALUE_COLS_HINT = ("value", "cases", "percent", "share", "thousand", "points")

out = StringIO()


def say(text: str = "") -> None:
    print(text)
    out.write(text + "\n")


def describe_table(key: str, df: pd.DataFrame) -> None:
    say(f"\n{'=' * 90}\n{key}  —  {len(df)} rows x {df.shape[1]} columns\n{'=' * 90}")

    info = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "missing": df.isna().sum(),
        "n_unique": df.nunique(),
    })
    say(info.to_string())

    dims = [c for c in df.columns if c in CATEGORICAL_COLS and c not in SKIP_DIMS]
    if dims:
        say("\nDimensions (distinct values):")
        for c in dims:
            vals = [str(v) for v in df[c].dropna().unique()]
            shown = ", ".join(vals[:12]) + (f" … (+{len(vals) - 12} more)" if len(vals) > 12 else "")
            say(f"  {c:<22} [{len(vals)}] {shown}")

    nums = [c for c in df.select_dtypes("number").columns
            if any(h in c for h in VALUE_COLS_HINT)]
    if nums:
        say("\nValue columns:")
        say(df[nums].describe().T[["count", "min", "50%", "max"]].to_string())

    preview_cols = [c for c in df.columns if c not in SKIP_DIMS and c != "source_url"]
    say("\nFirst rows:")
    say(df[preview_cols].head(6).to_string(index=False))


def checks(d: dict) -> None:
    say(f"\n{'#' * 90}\nCONSISTENCY CHECKS\n{'#' * 90}")

    # 1. Shares that should sum to ~100 within a group
    for key, group, col in [
        ("vehicle_shares_2024", ["measure"], "share_percent"),
        ("emission_scope_2024", ["pollutant"], "share_percent"),
        ("region_shares_2024", ["measure", "pollutant"], "share_of_global_percent"),
    ]:
        df = d[key].copy()
        df[group] = df[group].astype(str)
        sums = df.groupby(group, observed=True)[col].sum()
        off = sums[(sums - 100).abs() > 2]
        say(f"\n[{key}] groups summing to 100 ±2: {len(sums) - len(off)}/{len(sums)}")
        if len(off):
            say("  not summing to ~100 (rounding or incomplete coverage):")
            say("  " + off.to_string().replace("\n", "\n  "))

    # 2. Country coverage per table
    geo = d["geography_lookup"]
    say(f"\n[coverage] countries in lookup: {geo['iso3'].notna().sum()}")
    for key in ["health_2024", "avoided_2024_2050", "companion_ghg_shares", "companion_ev_sales"]:
        df = d[key]
        n = df.loc[~df["is_aggregate"], "iso3"].nunique()
        say(f"  {key:<24} distinct countries with a value: {n}")

    # 3. Aggregates that must not be summed with countries
    for key in ["health_2024", "avoided_2024_2050", "companion_ev_sales"]:
        df = d[key]
        name_col = "geography" if "geography" in df.columns else "market"
        aggs = df.loc[df["is_aggregate"], name_col].astype(str).unique().tolist()
        say(f"  {key:<24} aggregate rows present: {aggs}")

    # 4. Top-20 sum vs reported global total (how much the top 20 cover)
    h = d["health_2024"]
    for outcome in h["health_outcome"].dropna().unique():
        sub = h[h["health_outcome"] == outcome]
        glob = sub.loc[sub["geography"].astype(str).str.startswith("Global"), "annual_cases"].sum()
        countries = sub.loc[~sub["is_aggregate"], "annual_cases"].sum()
        if glob:
            say(f"\n[health_2024 / {outcome}] global={glob:,.0f}; listed countries "
                f"(excl. EU) sum={countries:,.0f} ({countries / glob:.0%} of global)")

    # 5. Does metrics_long hold the same number of rows as its sources?
    ml = d["metrics_long"]
    counts = ml["source_dataset"].astype(str).value_counts()
    say("\n[metrics_long] rows per source dataset vs catalog:")
    cat = d["catalog"].set_index("file")["data_rows"]
    cmp_ = pd.DataFrame({"metrics_long": counts, "catalog": cat}).dropna(how="all")
    say(cmp_.to_string())

    # 6. Units in metrics_long: never add across these
    say("\n[metrics_long] metric -> unit:")
    mu = ml[["metric", "unit"]].astype(str).drop_duplicates().sort_values("metric")
    say(mu.to_string(index=False))

    say("\n[quality_flags]")
    say(d["quality_flags"][["market", "field", "observation"]].to_string(index=False))


def main() -> None:
    only = sys.argv[1] if len(sys.argv) > 1 else None
    data = load_icct(DEFAULT_PATH)

    if only:
        describe_table(only, data[only])
        return

    say("ICCT workbook overview\n")
    say(load_readme(DEFAULT_PATH).to_string(index=False))
    for key, df in data.items():
        describe_table(key, df)
    checks(data)

    target = PROJECT_ROOT / "outputs" / "data_overview.md"
    target.parent.mkdir(exist_ok=True)
    target.write_text("```\n" + out.getvalue() + "```\n", encoding="utf-8")
    print(f"\nSaved overview to {target}")


if __name__ == "__main__":
    main()
