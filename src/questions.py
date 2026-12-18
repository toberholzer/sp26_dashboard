"""Guided questions shown above the map.

Each question has
  - "label":    the text on the button
  - "settings": what the map should show (written into the sidebar controls)
  - "year":     the year the map jumps to (snapshot view), or None
  - "answer":   short visible answer (1-2 sentences), always naming year and scenario
  - "more":     "Read more" text: how it evolves in both scenarios, and why

Numbers in curly braces are calculated from the data; the sentences can be edited freely.
Text marked "outside sources" is context from other publications, not ICCT results.
"""
from __future__ import annotations

import pandas as pd

from src.sources import fn



def _k(n: float) -> str:
    """Rounded to the nearest thousand, e.g. 171,811 -> 172,000."""
    return f"{round(n, -3):,.0f}"


def _pct(v: int) -> str:
    """Signed percentage with a true minus sign, as in the map legends: +62%, −48%."""
    return f"{v:+d}%".replace("-", "−")


def _deaths_with_rates(health: pd.DataFrame, population: pd.DataFrame) -> pd.DataFrame:
    d = health[health["outcome"] == "premature_deaths"].merge(population, on=["iso3", "year"])
    d["rate"] = d["cases"] / d["population"] * 100_000
    return d


# --- 1. Where is traffic pollution deadliest? -------------------------------------
def answer_deadliest(health, population, **_) -> str:
    d = _deaths_with_rates(health, population)
    s = d[(d["scenario"] == "Baseline 2025") & (d["year"] == 2024)]
    t = s.nlargest(2, "cases")
    r = s.nlargest(2, "rate")
    return (f"In 2024, {t.iloc[0]['geography']} and {t.iloc[1]['geography']} had the "
            f"most premature deaths from traffic pollution (about {_k(t.iloc[0]['cases'])} and "
            f"{_k(t.iloc[1]['cases'])}). Per person, south-eastern Europe had the highest rates, "
            f"led by {r.iloc[0]['geography']} (about {r.iloc[0]['rate']:.0f}) and "
            f"{r.iloc[1]['geography']} (about {r.iloc[1]['rate']:.0f} deaths per 100,000 people)."
            f"{fn(2, 5)}")


def more_deadliest(health, population, **_) -> str:
    return f"""
**Why do death rates differ so much between countries?**
- Older vehicles, weaker or later emission standards and lower fuel quality make vehicles
  in some regions far more polluting.{fn(1)}
- How many people die depends not only on how polluted the air is, but also on how old
  the population is and how common heart and lung disease already are. Older people are
  the most vulnerable, and the world is ageing: by 2050 the number of people over 80
  nearly triples, and under the Baseline, traffic-related deaths in that age group
  nearly double.{fn(1)}

**What makes south-eastern Europe stand out?**
- Many cars were bought second-hand from Western Europe. In 2018, Serbia imported more
  used cars from the EU than any other country.{fn(6)}
- Old cars were built to earlier, weaker emission standards. The region's fleet is among
  the oldest in Europe: in 2022, about a third of the cars in Bosnia and Herzegovina were
  over 20 years old, and almost nine in ten in North Macedonia were over 10 years old.{fn(7)}
- The region also has some of the highest rates in Europe of early death from chronic
  diseases such as heart and lung disease,{fn(8)} and its population is ageing.{fn(5)}
  Because the model counts deaths using each country's disease rates and age structure,
  the same pollution leads to more deaths per person there.{fn(1)}
- Estimates for fine particles (PM2.5) from all sources, not only traffic, show the same
  pattern: outside the EU, the highest death rates in 2023 were in the regions around
  Skopje (North Macedonia), Tirana (Albania) and Niš (Serbia).{fn(9)}
"""


# --- 2. Where will traffic-related deaths rise by 2050? ---------------------------
REGION_NAMES = {"Asia Pacific": "the rest of Asia Pacific", "Middle East": "the Middle East",
                "USA and Canada": "the USA and Canada"}


def _income_change(health, scenario):
    d = health[(health["outcome"] == "premature_deaths") & (health["scenario"] == scenario)
               & health["year"].isin([2024, 2050])]
    inc = d.pivot_table(index="income_group", columns="year", values="cases", aggfunc="sum",
                        observed=True)
    return ((inc[2050] / inc[2024] - 1) * 100).round().astype(int)


def _region_change(health, scenario):
    d = health[(health["outcome"] == "premature_deaths") & (health["scenario"] == scenario)
               & health["year"].isin([2024, 2050])]
    reg = d.pivot_table(index="region", columns="year", values="cases", aggfunc="sum",
                        observed=True)
    return ((reg[2050] / reg[2024] - 1) * 100).round().astype(int).sort_values(ascending=False)


def _rising(health, scenario):
    d = health[(health["outcome"] == "premature_deaths") & (health["scenario"] == scenario)]
    w = d.pivot_table(index="geography", columns="year", values="cases", aggfunc="sum")
    return int((w[2050] > w[2024]).sum()), len(w)


def answer_who_pays(health, **_) -> str:
    up, n = _rising(health, "Baseline 2025")
    reg = _region_change(health, "Baseline 2025")
    name = lambda r: REGION_NAMES.get(r, r)  # noqa: E731
    top3 = reg.head(3)
    falling = reg[reg < 0]
    parts = [f"{name(r)} ({_pct(v)})" for r, v in top3.items()]
    rise = ", ".join(parts[:-1]) + " and " + parts[-1]
    fall = " and ".join(f"{name(r)} ({_pct(v)})" for r, v in falling.items())
    inc = _income_change(health, "Baseline 2025")
    return (f"Under the Baseline, premature deaths from traffic pollution rise in {up} of {n} "
            f"countries by 2050, and the burden shifts to poorer countries: deaths roughly "
            f"triple in low-income ({_pct(inc['Low income'])}) and lower-middle-income "
            f"countries ({_pct(inc['Lower middle income'])}), but fall by about half in "
            f"high-income countries ({_pct(inc['High income'])}). By region, they rise most "
            f"in {rise}, and fall in {fall}.{fn(2)}")


def more_who_pays(health, population, **_) -> str:
    b = _income_change(health, "Baseline 2025")
    a = _income_change(health, "Ambitious")
    up_a, n = _rising(health, "Ambitious")
    d = _deaths_with_rates(health, population)
    s50 = d[(d["scenario"] == "Baseline 2025") & (d["year"] == 2050)]
    t50 = s50.nlargest(3, "cases")
    s40 = d[(d["scenario"] == "Baseline 2025") & (d["year"] == 2040)].nlargest(2, "cases")
    r24 = d[(d["scenario"] == "Baseline 2025") & (d["year"] == 2024)].nlargest(1, "rate").iloc[0]
    r50 = s50.nlargest(1, "rate").iloc[0]
    a50 = d[(d["scenario"] == "Ambitious") & (d["year"] == 2050)]
    ar50 = a50.nlargest(1, "rate").iloc[0]
    return f"""
**All income groups (Baseline, 2024 → 2050)**
- Low-income {_pct(b['Low income'])} · lower-middle-income {_pct(b['Lower middle income'])} ·
  upper-middle-income {_pct(b['Upper middle income'])} · high-income {_pct(b['High income'])}.

**Which countries will have the most premature deaths in 2050 (Baseline)?**
- In total: by 2040, {s40.iloc[0]['geography']} overtakes {s40.iloc[1]['geography']}. In 2050, the
  most deaths are in {t50.iloc[0]['geography']} (about {_k(t50.iloc[0]['cases'])}),
  {t50.iloc[1]['geography']} ({_k(t50.iloc[1]['cases'])}) and {t50.iloc[2]['geography']}
  ({_k(t50.iloc[2]['cases'])}).
- Per person: {r50['geography']} stays the worst and gets worse, from about {r24['rate']:.0f}
  deaths per 100,000 people in 2024 to about {r50['rate']:.0f} in 2050.

**What changes in the Ambitious scenario?**
- Deaths rise in only {up_a} of {n} countries by 2050, and fall in every income group:
  low-income {_pct(a['Low income'])} · lower-middle-income {_pct(a['Lower middle income'])} ·
  upper-middle-income {_pct(a['Upper middle income'])} · high-income {_pct(a['High income'])}.
- No country is above about {ar50['rate']:.0f} deaths per 100,000 people in 2050
  (highest: {ar50['geography']}).

**Why does the burden shift to poorer countries?**
- Under current policies, vehicle emissions fall in high- and upper-middle-income regions but
  rise in low- and lower-middle-income regions. There, vehicle numbers and driving grow faster,
  emission controls are weaker and old vehicles are replaced more slowly.{fn(1)}
- Populations grow fastest where traffic emissions are high and still rising, such as in
  Africa and the Middle East, and an ageing world population is more vulnerable to
  polluted air.{fn(1)}
- This is unequal: low- and lower-middle-income countries account for only about an eighth of
  the world's road traffic (measured by fuel and electricity use in 2024), but would suffer
  about half of all traffic-related deaths in 2050.{fn(1)}
"""


# --- 3. How fast are cars going electric? -----------------------------------------
def _cars(v2050, scenario, year):
    return v2050[(v2050["vehicle"] == "Light-duty vehicles") & (v2050["scenario"] == scenario)
                 & (v2050["year"] == year)].set_index("region")


def answer_ev_speed(v2050, **_) -> str:
    c = _cars(v2050, "Baseline 2025", 2030)
    eu, ind, afr = c.loc["European Union"], c.loc["India"], c.loc["Africa"]
    return (f"New car sales go electric much faster than the cars on the road. Under the Baseline, "
            f"{eu['new_sales_pct']:.0f}% of new cars sold in the EU in 2030 are electric, but "
            f"because older petrol and diesel cars stay in use for many years, only "
            f"{eu['on_road_pct']:.0f}% of all cars on EU roads are. In India and Africa, both "
            f"shares are still low in 2030: {ind['new_sales_pct']:.0f}% of new cars and "
            f"{ind['on_road_pct']:.0f}% of cars on the road in India, "
            f"{afr['new_sales_pct']:.0f}% and {afr['on_road_pct']:.0f}% in Africa.{fn(3)}")


def steps_ev_speed(v2050, **_) -> list:
    """Clickable lines under "How does this develop?": each one sets the map to that view.
    Returns (text, settings, year) per line; settings=None makes the line a small heading."""
    r = ["European Union", "India", "Africa"]
    line = lambda t, col: " · ".join(f"{x} {t.loc[x, col]:.0f}%" for x in r)  # noqa: E731
    cars = {"w_view": "Snapshot", "w_vehicle": "Light-duty vehicles"}
    scenarios = [("Baseline", "Baseline 2025"), ("Momentum", "Momentum"),
                 ("Ambitious", "Ambitious")]
    steps = [("Electric share of new cars in 2030", None, None)]
    for name, sc in scenarios:
        steps.append((f"{name}: {line(_cars(v2050, sc, 2030), 'new_sales_pct')}",
                      {**cars, "w_layer": "ev_new", "snap_sc": sc}, 2030))
    steps.append(("Electric share of all cars on the road in 2050", None, None))
    for name, sc in scenarios:
        steps.append((f"{name}: {line(_cars(v2050, sc, 2050), 'on_road_pct')}",
                      {**cars, "w_layer": "ev_road", "snap_sc": sc}, 2050))
    return steps


def more_ev_speed(v2050, **_) -> str:
    return f"""
**Why are the three scenarios almost the same for the EU?**
- The EU had already made into law what the other scenarios add: CO₂ rules that require
  all new cars to be zero-emission from 2035. So there was nothing left to announce
  (Momentum), and the EU was already on the Ambitious path.{fn(3)}
- The data reflect policies as of August 2025. In December 2025, the European Commission
  proposed relaxing the 2035 target from a 100% to a 90% cut in CO₂ emissions. If adopted,
  fewer new cars in the EU would be fully electric after 2035 than shown here.{fn(10)}

**Why do the cars on the road lag behind?**
- This is due to fleet turnover: a car stays in use for many years before it is
  replaced. So even when most new cars are electric, it takes one to two decades until most
  cars on the road are. That is why the health benefits of electrification arrive years after
  sales switch.
"""


# --- 4. How clean will the electricity be? ----------------------------------------
def _clean(iea, region, scenario, year):
    d = iea[(iea["region"] == region) & (iea["year"] == year)]
    if year != 2024:
        d = d[d["scenario"] == scenario]
    return float(d["clean_pct"].iloc[0])


def answer_clean_power(iea, **_) -> str:
    now = _clean(iea, "World", None, 2024)
    later = _clean(iea, "World", "Stated Policies", 2050)
    return (f"Worldwide, the share of electricity from renewables and nuclear rises from "
            f"{now:.0f}% in 2024 to {later:.0f}% in 2050 under the IEA's Stated Policies,{fn(4)} "
            f"the electricity the ICCT assumes for its Baseline. This matters for health because the "
            f"ICCT counts not only exhaust fumes, but also the pollution from producing the fuel "
            f"and electricity that vehicles use.{fn(1)}")


def more_clean_power(iea, **_) -> str:
    s50 = iea[(iea["year"] == 2050) & (iea["scenario"] == "Stated Policies")
              & (iea["region"] != "World")]
    lo, hi = s50.nsmallest(1, "clean_pct").iloc[0], s50.nlargest(1, "clean_pct").iloc[0]
    cps = _clean(iea, "World", "Current Policies", 2050)
    return f"""
**How much does this depend on policies and regions?**
- With only the policies already in force (IEA Current Policies), the world share in 2050
  is about {cps:.0f}% instead of {_clean(iea, "World", "Stated Policies", 2050):.0f}%.
- Between regions (Stated Policies, 2050), it ranges from about {lo['clean_pct']:.0f}%
  ({lo['region']}) to {hi['clean_pct']:.0f}% ({hi['region']}).{fn(4)}

**How much does cleaner electricity matter for health?**
- Today, most air pollution from road transport comes from the exhaust, not from producing
  fuel and electricity. Only for sulphur dioxide are fuel and power production the larger
  source (57%).{fn(1)}
- So the biggest health gain comes from replacing combustion engines. Cleaner electricity
  makes sure that electric vehicles do not shift the pollution to power plants instead.
"""


# --- Questions -------------------------------------------------------------------
# settings use the keys of the sidebar controls on the map page
QUESTIONS = {
    "deadliest": dict(
        label="Where is traffic pollution deadliest?",
        settings={"w_view": "Snapshot", "w_layer": "deaths", "w_showas": "Per 100,000 people",
                  "snap_sc": "Baseline 2025"},
        year=2024, answer=answer_deadliest, more=more_deadliest,
    ),
    "who_pays": dict(
        label="Where will traffic-related deaths rise by 2050?",
        settings={"w_view": "Compare", "w_layer": "deaths", "a_sc": "Baseline 2025",
                  "a_year": 2024, "b_sc": "Baseline 2025", "b_year": 2050,
                  "w_measure": "percent"},
        year=None, answer=answer_who_pays, more=more_who_pays,
    ),
    "ev_speed": dict(
        label="How fast are cars going electric?",
        settings={"w_view": "Snapshot", "w_layer": "ev_road", "w_vehicle": "Light-duty vehicles",
                  "snap_sc": "Baseline 2025"},
        year=2030, answer=answer_ev_speed, more=more_ev_speed,
        # optional: clickable lines shown at the top of "Read more"
        steps_title="How does this develop?", steps=steps_ev_speed,
    ),
    "clean_power": dict(
        label="How clean will the electricity be?",
        settings={"w_view": "Snapshot", "w_layer": "clean_power", "snap_sc": "Stated Policies"},
        year=2050, answer=answer_clean_power, more=more_clean_power,
    ),
}
