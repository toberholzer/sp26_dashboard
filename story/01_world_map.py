"""Page 1: the world map.

Layers (dropdown), in all three views:
  Health      - premature deaths / childhood asthma per country    (ICCT health supplemental data)
  Vehicles    - electric share of new vehicles / vehicles on road  (ICCT Vision 2050, 27 markets)
  Electricity - share from renewables + nuclear, CO₂ per kWh       (IEA WEO 2025 free data, regions)

Snapshot: one layer for one situation (scenario + year), with a play button for the years.
Compare:  the change in a layer between two situations.
  Health layers:  red = more cases (worse), purple = fewer.
  Share layers:   the layer's own colour (blue EVs, green electricity) = higher share,
                  brown = lower. Change in percentage points.
  CO₂ per kWh:    grey = less CO₂, brown = more. Change in g/kWh.
Slider:   two situations on top of each other; a line dragged across shows one or the other.

Region-level layers paint every country in a market or region with that region's value.
"""
import difflib
import unicodedata

import pandas as pd
import streamlit as st

import streamlit.components.v1 as components

from src.charts import (TOOLTIP_JS, FRAME_JS, NO_DATA_JS, add_no_data, CO2_RAMP, LESS_SHARE, MIX, mix_pie_svg, DIVERGING, NO_CHANGE, POWER_RAMP, share_change_colors, THEME_JS, apply_theme, HARM_RAMP, MAP_CONFIG, MAP_RAMP, world_map,
                        world_map_animated)
from src.labels import SCENARIO_LONG, VEHICLES
from src.region_data import IEA_YEARS, V2050_YEARS, get_country_regions, get_iea, get_v2050
from src.supplemental import MODELLED_YEARS, get_supplemental
from src.layer_info import LAYER_INFO, LAYER_METHOD
from src.population import get_population
from src.questions import QUESTIONS
from src.tour import help_section, run_tour, tour_target
from src.country_profile import HINT, click_bridge, open_requested_profile, profile_picker

# steps for asthma per 100,000 under-20s (2024: median ~2, top countries 50-140)
RATE_BINS_ASTHMA = ([1, 5, 15, 40, 80],
                    ["< 1", "1–5", "5–15", "15–40", "40–80", "> 80"])

LAYERS = {
    "deaths": dict(group="Health", short="Premature deaths",
                   label="Premature deaths from traffic pollution per year", source="health",
                   outcome="premature_deaths", unit="premature deaths", colors=HARM_RAMP,
                   bins=([50, 500, 2_000, 10_000, 50_000],
                         ["< 50", "50–500", "500–2k", "2k–10k", "10k–50k", "> 50k"]),
                   rate_bins=([1, 5, 10, 20, 40],
                              ["< 1", "1–5", "5–10", "10–20", "20–40", "> 40"]),
                   rate_pop="population", rate_who="people"),
    "asthma": dict(group="Health", short="Childhood asthma",
                   label="New childhood asthma cases from traffic pollution per year", source="health",
                   outcome="new_pediatric_asthma_cases", unit="new childhood asthma cases",
                   colors=HARM_RAMP,
                   bins=([10, 100, 500, 2_000, 10_000],
                         ["< 10", "10–100", "100–500", "500–2k", "2k–10k", "> 10k"]),
                   rate_bins=RATE_BINS_ASTHMA,
                   # the ICCT counts asthma for under-20s (report p. 6), so the rate
                   # is per 100,000 under-20s, not per 100,000 people of all ages
                   rate_pop="population_under20", rate_who="under-20s"),
    "ev_new": dict(group="Vehicles", short="EVs: new sales",
                   label="Electric share of new vehicles", source="v2050",
                   column="new_sales_pct", colors=MAP_RAMP, bins=None),
    "ev_road": dict(group="Vehicles", short="EVs: on the road",
                   label="Electric share of vehicles on the road",
                    source="v2050", column="on_road_pct", colors=MAP_RAMP, bins=None),
    "clean_power": dict(group="Electricity", short="Electricity mix",
                   label="Electricity from renewables and nuclear",
                        source="iea", column="clean_pct", colors=POWER_RAMP, bins=None),
    "co2_power": dict(group="Electricity", short="CO₂ per kWh (g)",
                      label="Grams of CO₂ per kWh of electricity", source="iea",
                      column="co2_g_kwh",
                      colors=CO2_RAMP, unit="g/kWh",
                      bins=([50, 150, 300, 450, 600],
                            ["< 50", "50–150", "150–300", "300–450", "450–600", "> 600"])),
}
SCENARIOS = {
    "health": ["Baseline 2025", "Ambitious"],
    "v2050": ["Baseline 2025", "Momentum", "Ambitious"],
    # same order as the other layers: slowest first; Stated Policies stays the default
    "iea": ["Current Policies", "Stated Policies"],
}
YEARS = {"health": list(MODELLED_YEARS), "v2050": list(V2050_YEARS), "iea": list(IEA_YEARS)}

# Short explanations behind the small (?) next to the sidebar controls. Edit freely.
HELP = {
    "view": "**Snapshot:** one layer and one scenario; press Play or drag the year slider to "
            "go through the years.  \n"
            "**Compare:** the change between two years or scenarios that you pick.  \n"
            "**Slider:** two years or scenarios as maps on top of each other; drag the line "
            "in the middle to see one or the other.",
    "showas_people": "**Total:** the number of cases per country.  \n"
                     "**Per 100,000 people:** divided by the population, so that countries "
                     "of different size can be compared.",
    "showas_under20": "**Total:** the number of cases per country.  \n"
                      "**Per 100,000 under-20s:** divided by the number of under-20s, the age "
                      "group the ICCT counts for asthma.",
    "health": "**Baseline:** only the policies adopted by August 2025.  \n"
              "**Ambitious:** all new vehicles sold are zero-emission by 2045, in line with "
              "the Paris climate goals.",
    "v2050": "**Baseline:** only the policies adopted by August 2025.  \n"
             "**Momentum:** adopted policies plus targets that governments have announced but "
             "not yet made binding. In the United States, this means fewer electric vehicles "
             "than in the Baseline.  \n"
             "**Ambitious:** all new vehicles sold are zero-emission by 2045, in line with "
             "the Paris climate goals.",
    "iea": "**Current Policies:** only the policies already in force.  \n"
           "**Stated Policies:** policies in force plus those governments have planned. The "
           "ICCT uses this electricity for its Baseline.",
    "year": "2024 is the starting point and the same in every scenario. A scenario can be "
            "chosen for later years.",
    "year_iea": "2024 is measured data and the same in every scenario. A scenario can be "
                "chosen for later years.",
    "measure": "**Percent change:** how much the number changes, relative to the first "
               "situation.  \n"
               "**Number of cases:** the difference in cases, e.g. +500 deaths per year.",
}

IEA_DEFAULT = "Stated Policies"   # the electricity behind the ICCT Baseline

# Every map: (title above the map, legend under it). The legend only names the unit, so it
# does not repeat the title. "per year" is extended for "Per 100,000 ...".
MAP_TEXT = {
    "deaths": ("Premature deaths from traffic pollution", "Deaths per year"),
    "asthma": ("New childhood asthma cases from traffic pollution", "New cases per year"),
    "ev_new": ("Electric share of new vehicles", "% of new vehicles sold"),
    "ev_road": ("Electric share of vehicles on the road", "% of vehicles on the road"),
    "clean_power": ("Electricity from renewables and nuclear", "% of electricity generated"),
    "co2_power": ("CO₂ emissions from electricity generation", "Grams of CO₂ per kWh"),
}

CHANGE_BINS = {
    "percent": ([-75, -50, -10, 10, 100, 250],
                ["< −75%", "−75 to −50%", "−50 to −10%", "±10%", "+10 to +100%",
                 "+100 to +250%", "> +250%"]),
    ("absolute", "premature_deaths"): (
        [-10_000, -1_000, -100, 100, 1_000, 10_000],
        ["< −10k", "−10k to −1k", "−1k to −100", "±100", "+100 to +1k", "+1k to +10k", "> +10k"]),
    ("absolute", "new_pediatric_asthma_cases"): (
        [-5_000, -500, -50, 50, 500, 5_000],
        ["< −5k", "−5k to −500", "−500 to −50", "±50", "+50 to +500", "+500 to +5k", "> +5k"]),
    "points_up": ([1, 10, 25, 50, 75],
                  ["< +1", "+1 to +10", "+10 to +25", "+25 to +50", "+50 to +75", "> +75"]),
    "co2_down": ([-450, -300, -150, -50, -10],
                 ["< −450", "−450 to −300", "−300 to −150", "−150 to −50", "−50 to −10",
                  "±10"]),
    "co2": ([-300, -150, -10, 10, 50, 150],
            ["< −300", "−300 to −150", "−150 to −10", "±10", "+10 to +50", "+50 to +150",
             "> +150"]),
    "points": ([-10, -5, -1, 1, 10, 30],
               ["< −10", "−10 to −5", "−5 to −1", "±1", "+1 to +10", "+10 to +30", "> +30"]),
}

health = get_supplemental()
health = health[health["iso3"].notna()]
regions = get_country_regions()
population = get_population()


@st.cache_data
def _country_names() -> dict:
    """iso3 -> name for every country the map can draw: the ICCT's names where it has
    the country, otherwise the UN name (data/processed/country_names.csv)."""
    from src.icct_data import PROJECT_ROOT
    un = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "country_names.csv")
    names = dict(zip(un["iso3"], un["name"]))
    for table in (regions, health):
        names.update(dict(zip(table["iso3"], table["geography"].astype(str))))
    return names


COUNTRY_NAMES = _country_names()


# --- Helpers ----------------------------------------------------------------------
def income_text(inc) -> str:
    return "" if str(inc) in ("nan", "None") else "<br>" + str(inc).replace(" income", "-income country")


def signed(v) -> str:
    """Rounded number with its sign and a true minus sign, as in the legends: +1,200, −48."""
    return f"{v:+,.0f}".replace("-", "−")


def scenario_name(source: str, scenario: str) -> str:
    return SCENARIO_LONG.get(scenario, scenario) if source != "iea" else scenario


def layer_values(key: str, scenario: str, year: int, vehicle: str = None,
                 per_capita: bool = False) -> pd.DataFrame:
    """One row per country: iso3 | geography | area | income_group | value (| cases).

    per_capita=True (health only): value = cases per 100,000 people (deaths) or per
    100,000 under-20s (asthma), using UN population data.
    """
    layer = LAYERS[key]
    if layer["source"] == "health":
        s = health[(health["outcome"] == layer["outcome"]) & (health["scenario"] == scenario)
                   & (health["year"] == year)]
        out = s[["iso3", "geography", "income_group", "region", "cases"]].copy()
        if per_capita:
            col = layer["rate_pop"]
            pop = population[population["year"] == year][["iso3", col]].dropna()
            out = out.merge(pop, on="iso3", how="inner")
            out["value"] = out["cases"] / out[col] * 100_000
        else:
            out["value"] = out["cases"]
        out["area"] = out["geography"]
        return out
    if layer["source"] == "v2050":
        data, area_col = get_v2050(), "v2050_market"
        d = data[(data["scenario"] == scenario) & (data["vehicle"] == vehicle) & (data["year"] == year)]
    else:
        data, area_col = get_iea(), "iea_region"
        d = data[(data["scenario"] == scenario) & (data["year"] == year)]
    extra = [col for _, col, _ in MIX] if layer["source"] == "iea" else []
    d = d[["region", layer["column"], *extra]].rename(columns={layer["column"]: "value"})
    out = regions.merge(d, left_on=area_col, right_on="region", how="inner")
    out["area"] = out[area_col]
    out["income_group"] = None
    return out[["iso3", "geography", "area", "income_group", "value", *extra]]


def apply_question() -> None:
    """Clicking a question sets the sidebar controls (and the map's start year)."""
    q = st.session_state.get("question")
    if not q:
        return
    settings = QUESTIONS[q]["settings"]
    if "w_layer" in settings:      # keep the Compare years from being reset to defaults
        st.session_state["cmp_source"] = LAYERS[settings["w_layer"]]["source"]
    for k, v in settings.items():
        st.session_state[k] = v
    if QUESTIONS[q]["year"]:
        st.session_state["force_year"] = QUESTIONS[q]["year"]


def go_to_view(settings: dict, year) -> None:
    """A clickable line in an answer: set the sidebar controls and the map year."""
    if "w_layer" in settings:      # keep the Compare years from being reset to defaults
        st.session_state["cmp_source"] = LAYERS[settings["w_layer"]]["source"]
    for k, v in settings.items():
        st.session_state[k] = v
    if year:
        st.session_state["force_year"] = year


def link_button(label: str, key: str, **kwargs) -> None:
    """Button that looks like a text link."""
    st.button(label, key=key, type="tertiary", **kwargs)


def situation_controls(source: str, key_prefix: str, default_year: int):
    """Year first, then scenario. For IEA 2024 (measured data) there is no scenario."""
    years = YEARS[source]
    ykey = f"{key_prefix}_year"
    if st.session_state.get(ykey) not in years:          # first time, or layer changed
        st.session_state[ykey] = default_year if default_year in years else years[0]
    year = st.select_slider("Year", options=years, key=ykey)
    if year == 2024:      # the starting year is the same in every scenario
        return (IEA_DEFAULT if source == "iea" else SCENARIOS[source][0]), year
    if source == "iea":
        _valid(f"{key_prefix}_sc", SCENARIOS["iea"], IEA_DEFAULT)
        scenario = st.radio("IEA scenario", SCENARIOS["iea"], help=HELP["iea"],
                            key=f"{key_prefix}_sc")
    else:
        _valid(f"{key_prefix}_sc", SCENARIOS[source])
        scenario = st.radio("Scenario", SCENARIOS[source], help=HELP[source],
                            format_func=lambda s: SCENARIO_LONG.get(s, s), key=f"{key_prefix}_sc")
    return scenario, year


def _valid(key: str, options: list, default=None) -> None:
    """Drop a remembered choice that doesn't exist for the current layer. With a default,
    the choice is set to it instead. (Setting it here, not with the widget's index=,
    avoids Streamlit's warning when a guided question has already set the value.)"""
    if key in st.session_state and st.session_state[key] not in options:
        del st.session_state[key]
    if default is not None and key not in st.session_state:
        st.session_state[key] = default


DATA_LICENCE = ("Sources: Jin et al. (2026) and Sen et al. (2026), ICCT, CC BY-SA 4.0 · IEA "
                "(2025), World energy outlook 2025: Free dataset, CC BY-NC-SA 4.0 · UN (2024), "
                "World population prospects 2024, CC BY 3.0 IGO. "
                "Please cite the original sources when reusing these numbers.")


def is_dark() -> bool:
    """True when the viewer has switched Streamlit to dark mode (Settings → Theme)."""
    return st.context.theme.type == "dark"


def _plain(text) -> str:
    """Lower case without accents, so 'turkiye' finds 'Türkiye'."""
    text = unicodedata.normalize("NFKD", str(text))
    return text.encode("ascii", "ignore").decode().lower().strip()


def search_rows(table: pd.DataFrame, query: str):
    """Rows whose text contains the query. If there are none (e.g. a typo), use the
    closest country, region or income-group names instead. Returns (mask, close names)."""
    q = _plain(query)
    text_cols = [c for c in table.columns if not pd.api.types.is_numeric_dtype(table[c])]
    row_text = table[text_cols].astype(str).agg(" ".join, axis=1).map(_plain)
    hit = row_text.str.contains(q, regex=False)
    if hit.any():
        return hit, []
    names = {}
    for col in text_cols:
        for name in table[col].dropna().astype(str).unique():
            names[_plain(name)] = name
            for word in name.replace(",", " ").split():      # single words of longer names
                if len(word) >= 4:
                    names.setdefault(_plain(word), word)
    close = difflib.get_close_matches(q, list(names), n=5, cutoff=0.75)
    if not close:
        return hit, []
    hit = row_text.apply(lambda t: any(c in t for c in close))
    return hit, list(dict.fromkeys(names[c] for c in close))


def data_table(table: pd.DataFrame, file_name: str) -> None:
    """Collapsed section under the map: the numbers behind it, plus a CSV download."""
    with st.expander("Data table & download"):
        query = st.text_input("Search", placeholder="Search for a country, region or income "
                              "group, e.g. Switzerland", label_visibility="collapsed",
                              key="table_search")
        shown = table
        if query.strip():
            hit, close = search_rows(table, query)
            shown = table[hit]
            if close:
                st.caption(f"No exact match for “{query.strip()}”. Showing close matches: "
                           f"{', '.join(close)} ({len(shown)} rows).")
            else:
                st.caption(f"{len(shown)} of {len(table)} rows match “{query.strip()}”.")
        # the key changes with the theme, so the table is redrawn in the right colours
        theme = "dark" if is_dark() else "light"
        st.dataframe(shown, hide_index=True, width="stretch",
                     key=f"table_{file_name}_{theme}")
        st.download_button("Download CSV", shown.to_csv(index=False).encode("utf-8"),
                           file_name=file_name, mime="text/csv")
        st.caption(DATA_LICENCE)


GREY_ZONES = {
    "v2050": "Following the ICCT's own regions, Egypt is counted in the Middle East, Russia, "
             "Belarus and the Caucasus in Other Europe, and the Central Asian countries in "
             "Other Asia Pacific.",
    "iea": "Egypt is counted in Africa, and Türkiye and Israel in Europe, as in the IEA's regions. "
           "Belarus and the Caspian states are counted in Eurasia.",
}


def region_overview(source: str) -> str:
    """Markdown list: which countries are painted with which region's value."""
    col = "v2050_market" if source == "v2050" else "iea_region"
    groups = regions.groupby(col)["geography"].apply(lambda g: sorted(g.astype(str)))
    singles = sorted(r for r, members in groups.items() if len(members) == 1)
    lines = []
    for r, members in groups.items():
        if len(members) > 1:
            lines.append(f"**{r}** ({len(members)}): {', '.join(members)}")
    if singles:
        lines.append(f"**Single countries:** {', '.join(singles)}")
    note = ("The sources do not publish their country lists, so this assignment is "
            "approximate. " + GREY_ZONES[source])
    return "\n\n".join(lines + [f"*{note}*"])


def income_overview() -> str:
    """Markdown list of the World Bank income groups used in the ICCT health data."""
    g = health.drop_duplicates("geography")
    lines = []
    for group in ["Low income", "Lower middle income", "Upper middle income", "High income"]:
        members = sorted(g.loc[g["income_group"].astype(str) == group, "geography"].astype(str))
        if members:
            lines.append(f"**{group}** ({len(members)}): {', '.join(members)}")
    note = ("Income groups follow the World Bank classification, as used in the ICCT health "
            "study. They are fixed for all years, although countries can move between groups "
            "over time.")
    return "\n\n".join(lines + [f"*{note}*"])


def map_text(key: str, vehicle, per_capita: bool) -> tuple:
    """(title above the map, unit for the legend) for one layer, see MAP_TEXT."""
    title, unit = MAP_TEXT[key]
    if LAYERS[key]["source"] == "v2050":
        title += f": {VEHICLES[vehicle].lower()}"
    if per_capita:
        unit = unit.replace(" per year", f" per 100,000 {LAYERS[key]['rate_who']} per year")
    return title, unit


def map_title(text: str) -> None:
    """Small centred title just above a map frame."""
    st.markdown(f"<div style='text-align:center;font-weight:600;font-size:1.05rem;"
                f"margin-bottom:-0.6rem'>{text}</div>", unsafe_allow_html=True)



# --- Header (main area) ----------------------------------------------------------
st.title("Global health impacts of road transport electrification")

# --- Guided questions (main area, above the map) -------------------------------------
with tour_target("tour_questions"):
    q_options = list(QUESTIONS)
    q_label = lambda q: QUESTIONS[q]["label"]  # noqa: E731
    st.pills("Start with a question", q_options, format_func=q_label, key="question",
             on_change=apply_question, label_visibility="collapsed")
    active_q = st.session_state.get("question")
    if active_q:
        q = QUESTIONS[active_q]
        q_data = dict(health=health, population=population, v2050=get_v2050(), iea=get_iea())
        with st.container(border=True):
            st.markdown(q["answer"](**q_data))
            with st.expander("Read more"):
                if q.get("steps"):
                    if q.get("steps_title"):       # title + hint only if a title is set
                        st.markdown(f"**{q['steps_title']}**")
                        st.caption("Click a line to show it on the map.")
                    for n, (text, settings, year) in enumerate(q["steps"](**q_data)):
                        if settings is None:          # small heading between the lines
                            st.markdown(f"**{text}**")
                        else:
                            link_button(f"▸ {text}", key=f"step_{active_q}_{n}",
                                        on_click=go_to_view, args=(settings, year))
                st.markdown(q["more"](**q_data))
            # if the map was changed on the left, offer a way back to the question's view
            changed = any(st.session_state.get(k) != v for k, v in q["settings"].items())
            if changed:
                link_button("↺ Back to this question's map", key="q_reset",
                            on_click=apply_question)

# --- Controls (left sidebar) --------------------------------------------------------
with st.sidebar:
    st.markdown("### Map layers")
    with tour_target("tour_view"):
        view = st.radio("View", ["Snapshot", "Compare", "Slider"], key="w_view",
                        help=HELP["view"])
    with tour_target("tour_layers"):
        c_layer, c_info = st.columns([7, 1], vertical_alignment="bottom")
        key = c_layer.selectbox("Show", list(LAYERS), format_func=lambda k: LAYERS[k]["short"],
                                key="w_layer")
        layer = LAYERS[key]
        src = layer["source"]
        with c_info.popover("ⓘ", help="About this layer", width="stretch"):
            st.markdown(LAYER_INFO[key])
            if key in LAYER_METHOD:
                with st.expander("How is it calculated?"):
                    st.markdown(LAYER_METHOD[key])
            if src in ("v2050", "iea"):
                with st.expander("Which countries belong to which region?"):
                    st.markdown(region_overview(src))
            else:
                with st.expander("Which countries belong to which income group?"):
                    st.markdown(income_overview())
        # Look of the ⓘ button. INFO_NUDGE moves the ⓘ sideways inside the button:
        # larger = further right, smaller (or negative, e.g. "-0.3rem") = further left.
        INFO_NUDGE = "0.1rem"
        INFO_SIZE = "1.1rem"     # size of the ⓘ
        # The ⓘ box can be as tall as the window; longer text scrolls inside the box.
        # keep_popover_on_screen() at the end of this page moves it up or down if needed.
        INFO_MAX_HEIGHT = "calc(100vh - 4rem)"
        st.markdown(
            f"""<style>
            .st-key-tour_layers [data-testid="stPopover"] button [data-testid="stIconMaterial"],
            .st-key-tour_layers [data-testid="stPopover"] button svg {{ display: none; }}
            .st-key-tour_layers [data-testid="stPopover"] button p {{
                margin: 0 !important;
                padding-left: {INFO_NUDGE} !important;
                font-size: {INFO_SIZE} !important;
            }}
            /* no button look: only the clickable ⓘ */
            .st-key-tour_layers [data-testid="stPopover"] button {{
                border: none !important;
                background: transparent !important;
                box-shadow: none !important;
            }}
            .st-key-tour_layers [data-testid="stPopover"] button:hover p {{
                color: #1f6f8b !important;
            }}
            /* the box itself: never taller than the room on screen, scroll inside instead */
            [data-testid="stPopoverBody"] {{
                max-height: {INFO_MAX_HEIGHT} !important;
                overflow-y: auto !important;
            }}
            </style>""",
            unsafe_allow_html=True,
        )
        vehicle = None
        if src == "v2050":
            vehicle = st.selectbox("Vehicle type", ["Light-duty vehicles", "Heavy-duty vehicles",
                                                    "Two- and three-wheelers"],
                                   format_func=lambda v: VEHICLES[v], key="w_vehicle")

    with tour_target("tour_scenario"):
        per_capita = False
        if view in ("Snapshot", "Slider") and src == "health":
            # stored value stays "Per 100,000 people"; only the shown text follows the layer
            who = layer.get("rate_who", "people")
            per_capita = st.radio(
                "Show as", ["Total", "Per 100,000 people"], horizontal=True,
                format_func=lambda o: o if o == "Total" else f"Per 100,000 {who}",
                help=HELP["showas_under20" if who == "under-20s" else "showas_people"],
                key="w_showas") == "Per 100,000 people"
        if view == "Snapshot":
            if src == "iea":
                _valid("snap_sc", SCENARIOS["iea"], IEA_DEFAULT)
                scenario = st.radio("IEA scenario", SCENARIOS["iea"], help=HELP["iea"],
                                    key="snap_sc")
            else:
                _valid("snap_sc", SCENARIOS[src])
                scenario = st.radio("Scenario", SCENARIOS[src], help=HELP[src],
                                    format_func=lambda s: SCENARIO_LONG.get(s, s), key="snap_sc")
        else:
            st.divider()
            # new data source (e.g. health -> electricity): start again from 2024 -> 2050.
            # The values are set explicitly, because the year sliders change their options.
            if st.session_state.get("cmp_source") != src:
                st.session_state["cmp_source"] = src
                st.session_state["a_year"] = YEARS[src][0]
                st.session_state["b_year"] = YEARS[src][-1]
                for k in ("a_sc", "b_sc"):
                    st.session_state.pop(k, None)
            # one (?) for both years, next to "From" (Slider: "Left map")
            first, second = (("Left map", "Right map") if view == "Slider" else ("From", "To"))
            st.markdown(f"**{first}**", help=HELP["year_iea" if src == "iea" else "year"])
            sc_a, yr_a = situation_controls(src, "a", 2024)
            st.markdown(f"**{second}**")
            sc_b, yr_b = situation_controls(src, "b", 2050)
            measure = "points"
            if src == "health" and view == "Compare":
                st.divider()
                measure = st.radio("Change as", ["percent", "absolute"],
                                   format_func=lambda m: {"percent": "Percent change",
                                                          "absolute": "Number of cases"}[m],
                                   help=HELP["measure"], key="w_measure")

    st.divider()
    profile_picker(health)
    st.divider()
    help_section()

# =================================================================================
# hover text for one year's values (Snapshot and Slider)
def hover_for(y, t):
    # every hover box ends with the hint that a click opens the country profile
    return [h + HINT for h in _hover_text(y, t)]


def _hover_text(y, t):
    if src == "health":
        kind = "" if y in MODELLED_YEARS else " (interpolated)"
        if per_capita:
            return [f"<b>{g}</b><br>{v:,.1f} {layer['unit']} per 100,000 {layer['rate_who']} "
                    f"in {y}{kind}"
                    f"<br>({c:,.0f} in total){income_text(inc)}"
                    for g, v, c, inc in zip(t["geography"], t["value"], t["cases"],
                                            t["income_group"])]
        return [f"<b>{g}</b><br>{v:,.0f} {layer['unit']} in {y}{kind}{income_text(inc)}"
                for g, v, inc in zip(t["geography"], t["value"], t["income_group"])]
    if src == "v2050":
        where = "new" if layer["column"] == "new_sales_pct" else "on-road"
        return [f"<b>{g}</b><br>{a}: {v:.0f}% of {where} {VEHICLES[vehicle].lower()} "
                f"are electric in {y}"
                for g, a, v in zip(t["geography"], t["area"], t["value"])]
    # electricity layers: the value plus a small chart of the whole electricity mix
    if key == "co2_power":
        first = [f"<b>{g}</b><br>{a}: about {v:,.0f} g CO₂ per kWh in {y}"
                 for g, a, v in zip(t["geography"], t["area"], t["value"])]
    else:
        first = [f"<b>{g}</b><br>{a}: {v:.0f}% of electricity from renewables and nuclear in {y}"
                 for g, a, v in zip(t["geography"], t["area"], t["value"])]
    # The IEA data exist only for large regions, and show where electricity is produced
    # (not consumed). Say so, so that e.g. Switzerland is not read as having coal power.
    size = regions["iea_region"].value_counts()
    mixes = t[[col for _, col, _ in MIX]].to_dict("records")
    out = []
    for h, a, mx in zip(first, t["area"], mixes):
        whole = (f"<br><span style='font-size:12px;color:#8a8984'>Whole region of "
                 f"{int(size.get(a, 1))} countries, not this country alone</span>"
                 if size.get(a, 1) > 1 else "")
        out.append(f"{h}<br><span style='font-size:12px'>Electricity generated in {a} in {y}"
                   f" (production mix):</span>{mix_pie_svg(mx)}{whole}")
    return out



if view == "Snapshot":
    years = list(range(2024, 2051)) if src == "health" else YEARS[src]

    name = scenario_name(src, scenario)
    per_year = {y: layer_values(key, scenario, y, vehicle, per_capita).set_index("iso3")
                for y in years}
    iso3 = list(per_year[years[0]].index)
    frames = []
    for y in years:
        t = per_year[y].reindex(iso3)
        frames.append(dict(name=str(y), values={name: list(t["value"])},
                           hover={name: hover_for(y, t)}))

    title, legend = map_text(key, vehicle, per_capita)
    bins, bin_labels = layer["bins"] if layer["bins"] else (None, None)
    if per_capita:
        bins, bin_labels = layer["rate_bins"]
    MAP_HEIGHT = 700
    fig = world_map_animated(
        iso3, frames, bins, bin_labels, legend_title=legend, colors=layer["colors"],
        continuous=(0, 100) if bins is None else None,
        frame_ms=350 if src == "health" else 900, scenarios=[name], height=MAP_HEIGHT,
    )
    apply_theme(fig, is_dark())

    # Small browser script: remembers the shown year, and jumps back to it when the map
    # is redrawn (e.g. after changing the scenario). Uses the nearest year if the new
    # layer does not have the same years.
    remember_year = """
    var gd = document.getElementById('{plot_id}');
    var KEY = 'icct_map_year';
    function store(name) { try { window.sessionStorage.setItem(KEY, name); } catch (e) {} }
    var force = '__FORCE_YEAR__';          // set when a guided question was just clicked
    if (force) { store(force); }
    var names = ((gd._transitionData || {})._frames || []).map(function (f) { return f.name; });
    var saved = null;
    try { saved = window.sessionStorage.getItem(KEY); } catch (e) {}
    if (saved && names.length) {
        if (names.indexOf(saved) === -1) {
            var y = +saved;
            saved = names.reduce(function (a, b) {
                return Math.abs(+b - y) < Math.abs(+a - y) ? b : a; }, names[0]);
        }
        var idx = names.indexOf(saved);
        if (idx > 0) {
            Plotly.animate(gd, [saved], {frame: {duration: 0, redraw: true},
                                         transition: {duration: 0}, mode: 'immediate'});
            Plotly.relayout(gd, {'sliders[0].active': idx});
        }
    }
    gd.on('plotly_animatingframe', function (e) { store(e.name); });
    gd.on('plotly_sliderchange', function (e) { store(e.step.label); });
    """
    # table shown below the map: one row per country, one column per year
    decimals = 1 if (per_capita or src != "health") else 0
    wide = pd.DataFrame({str(y): per_year[y].reindex(iso3)["value"].round(decimals) for y in years})
    first = per_year[years[0]].reindex(iso3)
    info_cols = {"Country": first["geography"].values}
    if src == "health":
        info_cols["Region"] = first["region"].astype(str).values      # ICCT region
        info_cols["Income group"] = first["income_group"].astype(str).values
    else:
        info_cols["Region (value shown)"] = first["area"].values
    table = pd.concat([pd.DataFrame(info_cols), wide.reset_index(drop=True)], axis=1)

    force_year = st.session_state.pop("force_year", None)
    remember_year = remember_year.replace("__FORCE_YEAR__", str(force_year or ""))
    add_no_data(fig, iso3, COUNTRY_NAMES)
    fig.update_traces(hoverinfo="none")       # hover box drawn by TOOLTIP_JS instead
    html = fig.to_html(include_plotlyjs="cdn", full_html=False, config=MAP_CONFIG,
                       post_script=[THEME_JS, remember_year, TOOLTIP_JS, FRAME_JS, NO_DATA_JS],
                       auto_play=False)
    with tour_target("tour_map"):
        map_title(title)
        components.html(html, height=MAP_HEIGHT + 10)

    data_table(table.sort_values("Country"),
               file_name=f"{key}_{scenario.replace(' ', '_')}"
                         f"{'_per100k' if per_capita else ''}"
                         f"{'_' + vehicle.split(' ')[0] if vehicle else ''}.csv")

# =================================================================================
elif view == "Slider":
    # Two maps on top of each other; the top one (left) is cut off at the dragged line.
    def side_name(sc, yr):
        return "2024" if yr == 2024 else f"{scenario_name(src, sc)} {yr}"
    name_a, name_b = side_name(sc_a, yr_a), side_name(sc_b, yr_b)

    title, legend = map_text(key, vehicle, per_capita)
    bins, bin_labels = layer["bins"] if layer["bins"] else (None, None)
    if per_capita:
        bins, bin_labels = layer["rate_bins"]

    SLIDER_HEIGHT = 640
    tables, parts = [], []
    for side, sc, yr in (("a", sc_a, yr_a), ("b", sc_b, yr_b)):
        t = layer_values(key, sc, yr, vehicle, per_capita)
        tables.append(t)
        f = world_map(list(t["iso3"]), list(t["value"]), bins, bin_labels, hover_for(yr, t),
                      legend, height=SLIDER_HEIGHT, colors=layer["colors"],
                      continuous=(0, 100) if bins is None else None)
        apply_theme(f, is_dark())
        # plotly's own hover box would be cut off by the clipped left map,
        # so it is switched off here and drawn by the script below instead
        add_no_data(f, t["iso3"], COUNTRY_NAMES)
        f.update_traces(hoverinfo="none")
        # both maps keep their legend, so both have exactly the same size and position
        parts.append(f.to_html(include_plotlyjs="cdn" if side == "b" else False,
                               full_html=False, div_id=f"map_{side}", config=MAP_CONFIG,
                               post_script=[THEME_JS, NO_DATA_JS]))

    slider_html = """
    <style>
      /* zoom buttons in the bottom-right corner of the map frame instead of the top,
         so the labels at the top have the room */
      #sw .modebar-container { top: auto !important;
                               bottom: __MODEBAR_BOTTOM__px !important; right: 8px !important; }
      #sw .modebar { top: auto !important; bottom: 0 !important; }
    </style>
    <div id="sw" style="position:relative;width:100%;height:__H__px;user-select:none;
         font-family:'Source Sans Pro',sans-serif;">
      <!-- the right map gets diagonal stripes behind it, so the two sides look different -->
      <div style="position:absolute;top:0;left:0;right:0;bottom:__MAP_BOTTOM__px;border-radius:10px;
           background:repeating-linear-gradient(135deg,rgba(128,128,128,.16) 0 1px,
           transparent 1px 9px);"></div>
      <div id="layer_b" style="position:absolute;inset:0;">__B__</div>
      <!-- the left map has a plain background (the page colour) that covers the stripes -->
      <div id="layer_a" style="position:absolute;inset:0;clip-path:inset(0 50% 0 0);
           background:white;">__A__</div>
      <!-- fine outline around the map area (not the legend) -->
      <div style="position:absolute;top:0;left:0;right:0;bottom:__MAP_BOTTOM__px;z-index:4;
           border:1px solid rgba(128,128,128,.35);border-radius:10px;pointer-events:none;"></div>
      <div id="line" style="position:absolute;top:0;bottom:__MAP_BOTTOM__px;left:50%;width:18px;
           margin-left:-9px;cursor:ew-resize;z-index:5;touch-action:none;background:
           linear-gradient(to right,transparent 7.5px,#5f5e5a 7.5px,#5f5e5a 10.5px,transparent 10.5px);">
        <div style="position:absolute;top:45%;left:50%;transform:translate(-50%,-50%);
             width:22px;height:44px;border-radius:11px;background:white;border:1px solid #b8b7b2;
             box-shadow:0 1px 4px rgba(0,0,0,.2);display:flex;align-items:center;
             justify-content:center;color:#5f5e5a;font-size:13px;">&#8942;&#8942;</div>
      </div>
      <!-- colours and look of the two labels are set by the script below -->
      <div id="label_a" style="position:absolute;top:__LABEL_TOP__px;left:10px;z-index:6;
           font-size:14px;pointer-events:none;transition:opacity .15s;"><span>__NA__</span></div>
      <div id="label_b" style="position:absolute;top:__LABEL_TOP__px;right:10px;z-index:6;
           font-size:14px;pointer-events:none;transition:opacity .15s;"><span>__NB__</span></div>
      <div id="tip" style="position:absolute;display:none;z-index:7;pointer-events:none;
           background:white;color:#2c2c2a;border:1px solid #b8b7b2;border-radius:3px;
           padding:4px 8px;font-size:13px;line-height:1.4;white-space:nowrap;
           box-shadow:0 1px 4px rgba(0,0,0,.15);"></div>
    </div>
    <script>
    (function () {
        var sw = document.getElementById('sw'), line = document.getElementById('line'),
            top = document.getElementById('layer_a'), dragging = false,
            labelA = document.getElementById('label_a'), labelB = document.getElementById('label_b');
        function clamp01(v) { return Math.max(0, Math.min(1, v)); }
        // Labels: a coloured line from each edge to the slider line, with the name on it,
        // growing and shrinking as the slider line moves.
        [[labelA, '__COLOUR_A__', 'left'], [labelB, '__COLOUR_B__', 'right']].forEach(function (x) {
            var s = x[0].style;
            s.color = x[1]; s.borderBottom = '3px solid ' + x[1]; s.fontWeight = '600';
            s.padding = '0 2px 3px'; s.whiteSpace = 'nowrap'; s.overflow = 'hidden';
            s.textAlign = x[2]; s.boxSizing = 'border-box';
        });
        var current = 50;
        function setPct(pct) {
            current = pct;
            top.style.clipPath = 'inset(0 ' + (100 - pct) + '% 0 0)';
            line.style.left = pct + '%';
            var w = sw.getBoundingClientRect().width, x = w * pct / 100;
            // each line ends a little before the slider line; the name fades out once
            // there is no room left for it (fully left or right: one line only)
            var GAP = 12;
            var la = Math.max(0, x - GAP - labelA.offsetLeft);
            var lb = Math.max(0, w - 10 - x - GAP);
            labelA.style.width = la + 'px';
            labelB.style.width = lb + 'px';
            labelA.style.opacity = clamp01((la - labelA.firstChild.offsetWidth - 4) / 20);
            labelB.style.opacity = clamp01((lb - labelB.firstChild.offsetWidth - 4) / 20);
        }
        setPct(50);
        window.addEventListener('resize', function () { setPct(current); });
        function setPos(clientX) {
            var r = sw.getBoundingClientRect();
            setPct(Math.max(0, Math.min(100, (clientX - r.left) / r.width * 100)));
        }
        // the plain left side uses the page's own background colour (light or dark mode)
        function matchPage() {
            try {
                var doc = window.parent.document;
                var el = doc.querySelector('[data-testid="stApp"]') || doc.body;
                top.style.background = window.parent.getComputedStyle(el).backgroundColor;
            } catch (e) {}
        }
        matchPage();
        setInterval(matchPage, 1000);
        line.addEventListener('pointerdown', function (e) {
            dragging = true; line.setPointerCapture(e.pointerId); e.preventDefault();
        });
        line.addEventListener('pointermove', function (e) { if (dragging) { setPos(e.clientX); } });
        line.addEventListener('pointerup', function () { dragging = false; });
        // zooming or moving one map moves the other one too
        function link() {
            var a = document.getElementById('map_a'), b = document.getElementById('map_b');
            if (!a || !b || !a.on || !b.on) { setTimeout(link, 200); return; }
            // The map under the mouse leads; the other one follows. It follows already
            // while zooming or moving ("relayouting"), not only at the end, and at most once
            // per screen frame, so both maps move together smoothly.
            var leader = null, pending = null, drawing = false, follower = null;
            function lead(map) { leader = map; }
            [a, b].forEach(function (m) {
                m.addEventListener('wheel', function () { lead(m); }, true);
                m.addEventListener('mousedown', function () { lead(m); }, true);
                m.addEventListener('touchstart', function () { lead(m); }, true);
            });
            function geoKeys(ev) {
                var u = {};
                for (var k in ev) { if (k.indexOf('geo') === 0) { u[k] = ev[k]; } }
                return Object.keys(u).length ? u : null;
            }
            function draw() {
                if (drawing || !pending) { return; }
                var u = pending, to = follower;
                pending = null; drawing = true;
                Plotly.relayout(to, u).then(function () {
                    drawing = false;
                    if (pending) { window.requestAnimationFrame(draw); }   // newest position
                });
            }
            function follow(from, to) {
                function handler(ev) {
                    if (leader !== from) { return; }        // ignore the follower's own redraw
                    var u = geoKeys(ev);
                    if (!u) { return; }
                    pending = Object.assign(pending || {}, u);
                    follower = to;
                    window.requestAnimationFrame(draw);
                }
                from.on('plotly_relayouting', handler);
                from.on('plotly_relayout', handler);
            }
            follow(a, b); follow(b, a);
            // one shared hover box on top of both maps, so it is never cut off
            var tip = document.getElementById('tip');
            function place(cx, cy) {
                var r = sw.getBoundingClientRect(), x = cx - r.left, y = cy - r.top;
                // open to the left of the mouse when there is no room on the right
                var left = x + 14;
                if (left + tip.offsetWidth > r.width) { left = x - 14 - tip.offsetWidth; }
                tip.style.left = Math.max(0, left) + 'px';
                tip.style.top = Math.max(0, y - tip.offsetHeight - 10) + 'px';
            }
            function hover(map) {
                map.on('plotly_hover', function (ev) {
                    var p = ev.points[0], txt = p.data.hovertext[p.pointNumber];
                    if (!txt) { return; }
                    tip.innerHTML = txt; tip.style.display = 'block';
                    if (ev.event) { place(ev.event.clientX, ev.event.clientY); }
                });
                map.on('plotly_unhover', function () { tip.style.display = 'none'; });
            }
            hover(a); hover(b);
            sw.addEventListener('mousemove', function (e) {
                if (tip.style.display === 'block') { place(e.clientX, e.clientY); }
            });
            sw.addEventListener('mouseleave', function () { tip.style.display = 'none'; });
        }
        link();
    })();
    </script>
    """
    LABEL_TOP = 12   # distance of the labels from the top of the map frame
    # height of the legend below the map: the outline and line stop above it. 78 = the
    # bottom of plotly's plot area (74 px above the bottom here) plus a small gap, so the
    # legend sits right under the frame.
    MAP_BOTTOM = 78
    COLOUR_A, COLOUR_B = "#6f5fa8", "#b5892c"   # left line purple, right line gold
    slider_html = (slider_html.replace("__H__", str(SLIDER_HEIGHT))
                   .replace("__COLOUR_A__", COLOUR_A).replace("__COLOUR_B__", COLOUR_B)
                   .replace("__LABEL_TOP__", str(LABEL_TOP))
                   .replace("__MAP_BOTTOM__", str(MAP_BOTTOM))
                   .replace("__MODEBAR_BOTTOM__", str(MAP_BOTTOM + 8))
                   .replace("__NA__", name_a).replace("__NB__", name_b)
                   .replace("__A__", parts[0]).replace("__B__", parts[1]))
    with tour_target("tour_map"):
        map_title(title)
        components.html(slider_html, height=SLIDER_HEIGHT + 20)

    # table: both situations side by side
    ta = tables[0].set_index("iso3")
    tb = tables[1].set_index("iso3")["value"]
    decimals = 1 if (per_capita or src != "health") else 0
    table = pd.DataFrame({"Country": ta["geography"]})
    if src == "health":
        table["Region"] = ta["region"].astype(str)
        table["Income group"] = ta["income_group"].astype(str)
    else:
        table["Region (value shown)"] = ta["area"]
    table[name_a] = ta["value"].round(decimals)
    table[name_b if name_b != name_a else f"{name_b} "] = tb.reindex(ta.index).round(decimals)
    data_table(table.reset_index(drop=True).sort_values("Country"),
               f"{key}_slider_{yr_a}_{yr_b}")

else:
    # 2024 is the same in every scenario, so it is shown without a scenario name
    name_a = f"{scenario_name(src, sc_a)} {yr_a}" if yr_a != 2024 else "2024"
    name_b = f"{scenario_name(src, sc_b)} {yr_b}" if yr_b != 2024 else "2024"

    A = layer_values(key, sc_a, yr_a, vehicle).rename(columns={"value": "a"})
    B = layer_values(key, sc_b, yr_b, vehicle)[["iso3", "value"]].rename(columns={"value": "b"})
    m = A.merge(B, on="iso3")
    m["abs"] = m["b"] - m["a"]

    if src == "health":
        # Some small countries have 0 cases (e.g. asthma). From 0 to 0 is no change (0%);
        # from 0 to more than 0 has no percent change and is shown as no data.
        m["pct"] = (m["b"] / m["a"].where(m["a"] > 0) - 1) * 100
        m.loc[(m["a"] == 0) & (m["b"] == 0), "pct"] = 0.0
        if measure == "percent":
            m = m[m["pct"].notna()]
            m["value"] = m["pct"]
            bins, labels = CHANGE_BINS["percent"]
        else:
            m["value"] = m["abs"]
            bins, labels = CHANGE_BINS[("absolute", layer["outcome"])]
        colors = DIVERGING                     # purple = fewer cases, red = more
        hover = [f"<b>{g}</b><br>{name_a}: {va:,.0f}<br>{name_b}: {vb:,.0f}<br>"
                 f"Change: {signed(d)}{f' ({signed(p)}%)' if pd.notna(p) else ''}"
                 f"{income_text(inc)}"
                 for g, va, vb, d, p, inc in zip(m["geography"], m["a"], m["b"], m["abs"],
                                                 m["pct"], m["income_group"])]
        unit = MAP_TEXT[key][1]
        legend = ("Change in %" if measure == "percent"
                  else f"Change in {unit[0].lower()}{unit[1:]}")
    elif key == "co2_power":
        m["value"] = m["abs"]
        ramp = layer["colors"]                     # the same slate grey as Snapshot and Slider
        if m["abs"].max() <= 10:
            # CO₂ only falls (e.g. 2024 -> 2050): only the falling half of the scale,
            # darker grey = bigger drop
            bins, labels = CHANGE_BINS["co2_down"]
            colors = [ramp[5], ramp[4], ramp[3], ramp[2], ramp[1], NO_CHANGE]
        else:
            # some regions rise (e.g. Stated -> Current Policies): grey = less, brown = more
            bins, labels = CHANGE_BINS["co2"]
            colors = [ramp[5], ramp[3], ramp[1], NO_CHANGE] + LESS_SHARE[::-1]
        hover = [f"<b>{g}</b><br>{a}<br>{name_a}: {va:,.0f} g/kWh<br>{name_b}: {vb:,.0f} g/kWh"
                 f"<br>Change: {signed(d)} g/kWh"
                 for g, a, va, vb, d in zip(m["geography"], m["area"], m["a"], m["b"], m["abs"])]
        legend = "Change in grams of CO₂ per kWh"
    else:
        m["value"] = m["abs"]
        ramp = layer["colors"]                     # blue for EVs, green for electricity
        if m["abs"].min() >= -1:
            # shares only grow (e.g. 2024 -> 2050): the layer's own colour, darker = bigger rise
            bins, labels = CHANGE_BINS["points_up"]
            colors = [NO_CHANGE] + ramp[:4] + [ramp[-1]]
        else:
            # some regions go down (e.g. Baseline -> Momentum in the US): brown = lower
            bins, labels = CHANGE_BINS["points"]
            colors = share_change_colors(ramp)
        hover = [f"<b>{g}</b><br>{a}<br>{name_a}: {va:.0f}%<br>{name_b}: {vb:.0f}%<br>"
                 f"Change: {signed(d)} percentage points"
                 for g, a, va, vb, d in zip(m["geography"], m["area"], m["a"], m["b"], m["abs"])]
        legend = "Change in percentage points"

    # title above the map: what is shown and the two situations; the legend gives the unit
    title = f"{map_text(key, vehicle, False)[0]} · {name_a} → {name_b}"
    hover = [h + HINT for h in hover]
    fig = world_map(list(m["iso3"]), list(m["value"]), bins, labels, hover,
                    legend_title=legend, colors=colors, height=640)
    apply_theme(fig, is_dark())
    add_no_data(fig, m["iso3"], COUNTRY_NAMES)
    # drawn as a page of its own (like Snapshot and Slider) so it can use the same hover box
    fig.update_traces(hoverinfo="none")
    compare_html = fig.to_html(include_plotlyjs="cdn", full_html=False, config=MAP_CONFIG,
                               post_script=[THEME_JS, TOOLTIP_JS, FRAME_JS, NO_DATA_JS])
    with tour_target("tour_map"):
        map_title(title)
        components.html(compare_html, height=650)

    cmp = m[["geography", "a", "b", "abs"]].rename(columns={
        "geography": "Country", "a": f"From: {name_a}", "b": f"To: {name_b}", "abs": "Change"})
    if src == "health":
        cmp["Change (%)"] = m["pct"].round(1).values
        cmp = cmp.round({f"From: {name_a}": 0, f"To: {name_b}": 0, "Change": 0})
    else:
        cmp.insert(1, "Region (value shown)", m["area"].values)
        change_unit = "g/kWh" if key == "co2_power" else "percentage points"
        cmp = cmp.rename(columns={"Change": f"Change ({change_unit})"}).round(1)
    data_table(cmp.sort_values("Country"),
               file_name=f"{key}_compare_{name_a}_to_{name_b}.csv".replace(" ", "_"))

    if (sc_a, yr_a) == (sc_b, yr_b):
        st.info("Both situations are identical. Pick a different scenario or year on the left.")

# --- Country profile (click on a country, or choose one in the sidebar) -------------
click_bridge()
tour_opens = st.session_state.get("tour_open") or "tour_seen" not in st.session_state

# --- Guided tour (opens on first visit; restart via 'How to use') -------------------
run_tour()
# only one window can be open at a time, so the profile waits while the tour is open
open_requested_profile(health, population, allowed=not tour_opens)


# --- Keep the ⓘ box on screen --------------------------------------------------------
# Streamlit opens the box below or above the ⓘ. If neither side has enough room, part of
# the box ends up outside the window. This script watches the page and moves the box up
# or down so that it is always fully visible (it never changes its width or text).
def keep_popover_on_screen() -> None:
    components.html(
        """<script>
        (function () {
            var w = window.parent, d = w.document, GAP = 8;
            if (w.__keepPopoverOnScreen) { return; }     // install only once
            w.__keepPopoverOnScreen = true;
            function fix() {
                d.querySelectorAll('[data-testid="stPopoverBody"]').forEach(function (body) {
                    var box = body.closest('[data-baseweb="popover"]') || body;
                    var now = parseFloat(box.style.marginTop) || 0;
                    var r = box.getBoundingClientRect(), top = r.top - now, bottom = r.bottom - now;
                    var dy = 0;
                    if (bottom > w.innerHeight - GAP) { dy = w.innerHeight - GAP - bottom; }
                    if (top + dy < GAP) { dy = GAP - top; }
                    if (Math.abs(dy - now) > 0.5) { box.style.marginTop = dy + 'px'; }
                });
            }
            var queued = false;
            function later() {
                if (queued) { return; }
                queued = true;
                w.requestAnimationFrame(function () { queued = false; fix(); });
            }
            new w.MutationObserver(later).observe(d.body,
                {childList: true, subtree: true, attributes: true, attributeFilter: ['style', 'class']});
            w.addEventListener('scroll', later, true);
            w.addEventListener('resize', later);
        })();
        </script>""",
        height=0,
    )


keep_popover_on_screen()
