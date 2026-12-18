"""Country profile: one window with everything the dashboard shows about one country.

It is opened in two ways:
- by clicking a country on any map (Snapshot, Compare or Slider), see click_bridge()
- by choosing a country in the sidebar, see profile_picker()

open_requested_profile() is called once at the end of the page and opens the window if
one of the two was used in this run.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.charts import FEWER_CASES, HARM_RAMP, two_futures
from src.labels import VEHICLES
from src.region_data import get_country_regions, get_iea, get_v2050
from src.sources import fn
from src.supplemental import MODELLED_YEARS

BASELINE, AMBITIOUS = "Baseline 2025", "Ambitious"
HEALTH = {  # outcome: (name, population column, "per 100,000 ...")
    "premature_deaths": ("Premature deaths", "population", "people"),
    "new_pediatric_asthma_cases": ("New childhood asthma cases", "population_under20",
                                   "under-20s"),
}
CLICK_KEY = "clicked_country"      # hidden text box the map clicks are written into
PICK_KEY = "profile_pick"          # country dropdown in the sidebar
HINT = "<br><span style='color:#8a8984;font-size:12px'>Click for country profile</span>"


# --- Opening the window -------------------------------------------------------------
def _request(iso3: str) -> None:
    st.session_state["profile_request"] = iso3


def profile_picker(health: pd.DataFrame) -> None:
    """Country dropdown for the sidebar. Works in every view and on touch screens."""
    names = (pd.concat([health[["iso3", "geography"]], get_country_regions()[["iso3", "geography"]]])
             .drop_duplicates("iso3").dropna())
    to_iso = dict(zip(names["geography"].astype(str), names["iso3"]))

    def picked() -> None:
        name = st.session_state.get(PICK_KEY)
        if name:
            _request(to_iso[name])
        st.session_state[PICK_KEY] = None      # empty again, so the same country can be picked twice

    st.selectbox("Country profile", sorted(to_iso), index=None, key=PICK_KEY,
                 placeholder="Choose a country", on_change=picked,
                 help="Everything the dashboard shows about one country in one window. "
                      "You can also click on a country on the map.")


def click_bridge() -> None:
    """Hidden text box plus a small script: a click on a country writes its code into
    the box, which makes Streamlit run the page again and open the profile."""
    st.markdown(f"""<style>
        .st-key-{CLICK_KEY} {{ position: absolute !important; left: -10000px !important;
                               height: 0 !important; overflow: hidden !important; }}
        </style>""", unsafe_allow_html=True)
    value = st.text_input("clicked country", key=CLICK_KEY, label_visibility="collapsed")
    if value and value != st.session_state.get("_clicked_done"):
        st.session_state["_clicked_done"] = value
        _request(value.split("|")[0])

    components.html(f"""<script>
    (function () {{
        var w = window.parent, d = w.document;
        // Each new copy of this script takes over; older copies (e.g. from before an
        // update of the app) stop doing anything.
        var me = Date.now() + Math.random();
        w.__countryClickOwner = me;
        function active() {{ return w.__countryClickOwner === me; }}

        function send(iso) {{
            var box = d.querySelector('.st-key-{CLICK_KEY} input');
            if (!box) {{ return; }}
            var setValue = Object.getOwnPropertyDescriptor(w.HTMLInputElement.prototype, 'value').set;
            setValue.call(box, iso + '|' + Date.now());      // time stamp: same country twice
            box.dispatchEvent(new w.Event('input', {{bubbles: true}}));
            box.focus({{preventScroll: true}});
            ['keydown', 'keypress', 'keyup'].forEach(function (t) {{
                box.dispatchEvent(new w.KeyboardEvent(t, {{key: 'Enter', code: 'Enter',
                    keyCode: 13, which: 13, bubbles: true}}));
            }});
            box.blur();
        }}
        var lastSent = 0;
        function sendOnce(iso) {{
            if (!active() || Date.now() - lastSent < 400) {{ return; }}   // one click, one window
            lastSent = Date.now();
            send(iso);
        }}

        // Maps that can be moved with the mouse (Compare, Slider) do not report clicks to
        // Plotly. So a click is detected here as well: the button is pressed and released
        // at almost the same spot while the mouse is over a country.
        function hook(gd) {{
            if (!gd.on) {{ return; }}
            // Plotly events: added again whenever Plotly has redrawn the map from scratch
            var ev = gd._ev, has = ev && ev.listeners && gd.__profileHover &&
                ev.listeners('plotly_hover').indexOf(gd.__profileHover) !== -1;
            if (!has || gd.__profileOwner !== me) {{
                gd.__profileHover = function (e) {{
                    var p = e && e.points && e.points[0];
                    // countries without data ("No data" layer) open no profile
                    gd.__profileCountry = p && p.location && p.data.name !== 'No data'
                                          ? p.location : null;
                }};
                gd.on('plotly_hover', gd.__profileHover);
                gd.on('plotly_unhover', function () {{ gd.__profileCountry = null; }});
                gd.on('plotly_click', function (e) {{
                    var p = e && e.points && e.points[0];
                    if (p && p.location && p.data.name !== 'No data') {{ sendOnce(p.location); }}
                }});
            }}
            // mouse events: added once per map and per copy of this script
            if (gd.__profileOwner === me) {{ return; }}
            gd.__profileOwner = me;
            var downX = null, downY = null, downCountry = null;
            // remembered when the button is pressed: Plotly forgets the hovered country as
            // soon as the map starts to move, before the button is released
            gd.addEventListener('mousedown', function (e) {{
                downX = e.clientX; downY = e.clientY; downCountry = gd.__profileCountry;
            }}, true);
            // released anywhere in the window (the map may have caught the mouse)
            gd.ownerDocument.defaultView.addEventListener('mouseup', function (e) {{
                if (downX === null) {{ return; }}
                var moved = Math.abs(e.clientX - downX) + Math.abs(e.clientY - downY);
                var iso = downCountry;
                downX = null; downCountry = null;
                if (moved < 6 && iso) {{ sendOnce(iso); }}
            }}, true);
        }}
        function scan() {{
            if (!active()) {{ clearInterval(timer); return; }}
            d.querySelectorAll('.js-plotly-plot').forEach(hook);           // Compare map
            // the browser shows an iframe's title ("st.iframe") as a grey label on hover
            d.querySelectorAll('iframe[title="st.iframe"]').forEach(function (f) {{
                f.removeAttribute('title');
            }});
            d.querySelectorAll('iframe').forEach(function (f) {{            // Snapshot, Slider
                try {{
                    var doc = f.contentDocument;
                    if (doc) {{ doc.querySelectorAll('.js-plotly-plot').forEach(hook); }}
                }} catch (e) {{}}
            }});
        }}
        var timer = setInterval(scan, 1000);
        scan();
    }})();
    </script>""", height=0)


def open_requested_profile(health: pd.DataFrame, population: pd.DataFrame,
                           allowed: bool = True) -> None:
    iso3 = st.session_state.pop("profile_request", None)
    if iso3 and allowed:
        profile_dialog(iso3, health, population)


# --- The window ---------------------------------------------------------------------
def _fmt(v, decimals=0, suffix="") -> str:
    if v is None or pd.isna(v):
        return "–"
    return f"{v:,.{decimals}f}{suffix}"


def _health_part(iso3: str, health: pd.DataFrame, population: pd.DataFrame) -> None:
    h = health[health["iso3"] == iso3]
    if h.empty:
        st.markdown("No health results for this country in the ICCT data.")
        return

    def cases(outcome, scenario, year):
        s = h[(h["outcome"] == outcome) & (h["scenario"] == scenario) & (h["year"] == year)]
        return float(s["cases"].iloc[0]) if len(s) else None

    def pop(col, year):
        s = population[(population["iso3"] == iso3) & (population["year"] == year)]
        return float(s[col].iloc[0]) if len(s) and pd.notna(s[col].iloc[0]) else None

    columns = [("2024", BASELINE, 2024),
               ("2030 Baseline", BASELINE, 2030), ("2030 Ambitious", AMBITIOUS, 2030),
               ("2050 Baseline", BASELINE, 2050), ("2050 Ambitious", AMBITIOUS, 2050)]
    rows = []
    for outcome, (name, pop_col, who) in HEALTH.items():
        values = {label: cases(outcome, sc, yr) for label, sc, yr in columns}
        base, amb = values["2050 Baseline"], values["2050 Ambitious"]
        avoided = base - amb if base is not None and amb is not None else None

        def rate(v, y):
            p = pop(pop_col, y)
            return v / p * 100_000 if v is not None and p else None

        total_row, rate_row = {"": name}, {"": f"per 100,000 {who}"}
        for label, sc, yr in columns:
            total_row[label] = _fmt(values[label])
            rate_row[label] = _fmt(rate(values[label], yr), 1)
        total_row["Avoided in 2050"] = _fmt(avoided)
        rate_row["Avoided in 2050"] = _fmt(rate(avoided, 2050), 1)
        rows += [total_row, rate_row]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    outcome = st.radio("Show over time", list(HEALTH), horizontal=True,
                       format_func=lambda o: HEALTH[o][0], key="profile_outcome")
    years = list(range(2024, 2051))
    base = [cases(outcome, BASELINE, y) or 0 for y in years]
    amb = [cases(outcome, AMBITIOUS, y) or 0 for y in years]
    fig = two_futures(years, amb, base, "Ambitious", "Baseline", FEWER_CASES[1], HARM_RAMP[-2],
                      MODELLED_YEARS, "Avoided with Ambitious", value_label="per year",
                      height=300)
    st.plotly_chart(fig, config={"displayModeBar": False}, key="profile_chart")
    total_avoided = sum(b - a for b, a, y in zip(base, amb, years) if y >= 2025)
    st.caption(f"Added up over 2025–2050, the Ambitious scenario avoids about "
               f"{total_avoided:,.0f} {HEALTH[outcome][0].lower()} compared with the Baseline. "
               "Dots mark the modelled years; the years in between are interpolated by the "
               f"ICCT.{fn(1, 2)}")


def _group_note(col: str, area: str) -> str:
    n = int((get_country_regions()[col] == area).sum())
    return f"value for **{area}**, a group of {n} countries" if n > 1 else f"value for **{area}**"


def _vehicle_part(iso3: str) -> None:
    reg = get_country_regions()
    r = reg[reg["iso3"] == iso3]
    if r.empty or pd.isna(r["v2050_market"].iloc[0]):
        st.markdown("No vehicle data for this country.")
        return
    market = r["v2050_market"].iloc[0]
    d = get_v2050()
    d = d[d["region"] == market]
    st.caption(f"Electric share, {_group_note('v2050_market', market)}.{fn(3)}")

    def share(vehicle, col, scenario, year):
        s = d[(d["vehicle"] == vehicle) & (d["scenario"] == scenario) & (d["year"] == year)]
        return float(s[col].iloc[0]) if len(s) else None

    rows = []
    for vehicle, short in VEHICLES.items():
        for col, what in (("new_sales_pct", "new sales"), ("on_road_pct", "on the road")):
            rows.append({"": f"{short}: {what}",
                         "2024": _fmt(share(vehicle, col, BASELINE, 2024), 0, "%"),
                         "2050 Baseline": _fmt(share(vehicle, col, BASELINE, 2050), 0, "%"),
                         "2050 Momentum": _fmt(share(vehicle, col, "Momentum", 2050), 0, "%"),
                         "2050 Ambitious": _fmt(share(vehicle, col, AMBITIOUS, 2050), 0, "%")})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def _power_part(iso3: str) -> None:
    import plotly.graph_objects as go

    from src.charts import FONT, MIX, TEXT

    reg = get_country_regions()
    r = reg[reg["iso3"] == iso3]
    if r.empty or pd.isna(r["iea_region"].iloc[0]):
        st.markdown("No electricity data for this country.")
        return
    region = r["iea_region"].iloc[0]
    d = get_iea()
    d = d[d["region"] == region]
    st.caption(f"Electricity produced (production mix, imports not counted), "
               f"{_group_note('iea_region', region)}.{fn(4)}")

    situations = [("2024", "Stated Policies", 2024),            # 2024: measured, same in both
                  ("2050 Current Policies", "Current Policies", 2050),
                  ("2050 Stated Policies", "Stated Policies", 2050)]

    def value(col, scenario, year):
        s = d[(d["scenario"] == scenario) & (d["year"] == year)]
        return float(s[col].iloc[0]) if len(s) and pd.notna(s[col].iloc[0]) else None

    rows = [{"": "Renewables and nuclear",
             **{label: _fmt(value("clean_pct", sc, yr), 0, "%") for label, sc, yr in situations}},
            {"": "CO₂ per kWh (approx.)",
             **{label: _fmt(value("co2_g_kwh", sc, yr), 0, " g") for label, sc, yr in situations}}]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    # the whole electricity mix as stacked bars, one bar per situation
    fig = go.Figure()
    labels = [label for label, _, _ in situations][::-1]       # 2024 on top
    for name, col, colour in MIX:
        vals = [value(col, sc, yr) or 0 for _, sc, yr in situations][::-1]
        fig.add_trace(go.Bar(y=labels, x=vals, name=name, orientation="h",
                             marker=dict(color=colour, line=dict(color="white", width=1)),
                             hovertemplate=name + ": %{x:.0f}%<extra></extra>"))
    fig.update_layout(barmode="stack", height=200, margin=dict(l=10, r=10, t=30, b=10),
                      font=dict(family=FONT, color=TEXT, size=13),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                                  traceorder="normal"),
                      hoverlabel=dict(bgcolor="white", font=dict(color=TEXT, family=FONT)))
    fig.update_xaxes(range=[0, 100], ticksuffix="%", fixedrange=True, gridcolor="#e6e5e0")
    fig.update_yaxes(fixedrange=True)
    st.plotly_chart(fig, config={"displayModeBar": False}, key="profile_mix")


@st.dialog("Country profile", width="large")
def profile_dialog(iso3: str, health: pd.DataFrame, population: pd.DataFrame) -> None:
    reg = get_country_regions()
    h = health[health["iso3"] == iso3]
    name = (h["geography"].iloc[0] if len(h) else
            reg.loc[reg["iso3"] == iso3, "geography"].iloc[0] if (reg["iso3"] == iso3).any()
            else iso3)
    st.markdown(f"### {name}")
    if len(h):
        details = [str(h["region"].iloc[0])]
        if pd.notna(h["income_group"].iloc[0]):
            details.append(str(h["income_group"].iloc[0]).replace(" income", "-income country"))
        st.caption(" · ".join(details))

    st.markdown("#### Health effects of traffic pollution per year")
    _health_part(iso3, health, population)
    st.markdown("#### Electric vehicles")
    _vehicle_part(iso3)
    st.markdown("#### Electricity")
    _power_part(iso3)
    st.caption("The vehicle and electricity values are separate datasets shown for context; "
               "the health results are not calculated from them.")
