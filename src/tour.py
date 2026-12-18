"""Guided tour ("How to use") shown as a step-by-step popup.

- Opens automatically the first time someone opens the dashboard (per visit).
- Can be restarted with the "How to use" button in the sidebar.
- While a step is shown, the part of the page it explains gets a coloured frame.
  Pages mark those parts with keyed containers:  with tour_target("tour_map"): ...

Edit the texts in TOUR_STEPS below. "target" is the key of the part to frame (or None).
"""
from __future__ import annotations

import base64
from contextlib import contextmanager

import streamlit as st

from src.icct_data import PROJECT_ROOT
from src.sources import SOURCES, fn

# The written report. Put the final PDF at this path and the "Report" button offers it
# for download; until then the button says it will follow.
REPORT_PATH = PROJECT_ROOT / "docs" / "report.pdf"
# Figure 2 of the report: how the ICCT gets from vehicles to health results
FLOWCHART_PATH = PROJECT_ROOT / "assets" / "model_flowchart.png"
REPORT_TITLE = ("Science Communication Through Interactive Data Visualization: "
                "The Health Impacts of Road Transport Electrification")

HIGHLIGHT = "#1f6f8b"

TOUR_STEPS = [
    dict(
        title="Welcome",
        text="This dashboard shows how air pollution from road traffic affects health "
             "around the world, and how switching to zero-emission vehicles could change "
             "that. It presents published results from the ICCT and the IEA.\n\n"
             "This short tour shows you around. You can skip it at any time.",
        target=None,
    ),
    dict(
        title="Start with a question",
        text="Not sure where to begin? Click one of the **questions above the map**. The map "
             "switches to the matching view and a short answer appears. **Read more** gives "
             "the background.\n\n"
             "The answer stays open while you explore the map. **↺ Back to this question's "
             "map** takes you back to its view, and clicking the question again closes it.",
        target="tour_questions",
    ),
    dict(
        title="Choose a view",
        text="**Snapshot** shows one map layer for one scenario, year by year.\n\n"
             "**Compare** shows how a layer changes between two years or scenarios that "
             "you pick.\n\n"
             "**Slider** puts the two maps on top of each other: drag the line in the "
             "middle to see one or the other.",
        target="tour_view",
    ),
    dict(
        title="Choose a map layer",
        text="**Health:** premature deaths and new childhood asthma cases caused by "
             "traffic pollution, per country.\n\n"
             "**Vehicles:** the share of electric vehicles among new sales and among all "
             "vehicles on the road.\n\n"
             "**Electricity:** the share of electricity from renewables and nuclear, and the CO₂ "
             "emitted per kWh of electricity.\n\n"
             "The **ⓘ** next to the layer explains what it shows and how to read it.",
        target="tour_layers",
    ),
    dict(
        title="Pick a future",
        text="Each layer can be shown for different futures:\n"
             "- **Baseline:** only the policies adopted so far.\n"
             "- **Momentum** (vehicle layers only): adopted policies plus targets that "
             "governments have announced.\n"
             "- **Ambitious:** all new vehicles are zero-emission by 2045.\n\n"
             "The electricity layers use the IEA's own scenarios instead: **Current "
             "Policies** and **Stated Policies**.\n\n"
             "Not sure what a setting means? The small **(?)** next to it explains it.",
        target="tour_scenario",
    ),
    dict(
        title="Play through the years",
        text="In **Snapshot**, press **▶ Play** below the map to watch the years go by, or "
             "drag the year slider yourself.\n\n"
             "Scroll or use **+ / −** to zoom, and drag to move the map.",
        target="tour_map",
    ),
    dict(
        title="Hover for details",
        text="Hover over a country to see its exact numbers. Click on it to open its "
             "**country profile** with everything the dashboard shows about it.\n\n"
             "Below the map, **Data table & download** lists all numbers, lets you search "
             "for a country and download them as a file.",
        target="tour_map",
    ),
    dict(
        title="Help is always here",
        text="**About the tool** explains what this dashboard is, **Report** has the "
             "written report behind it, and **Sources** lists where every number comes "
             "from. The footnotes in the texts (e.g. ¹) refer to that list.\n\n"
             "You can restart this tour at any time with **How to use**.",
        target="tour_help",
    ),
]


@contextmanager
def tour_target(key: str):
    """Container that the tour can frame (it gets the CSS class .st-key-<key>)."""
    with st.container(key=key):
        yield


def start_tour() -> None:
    st.session_state["tour_step"] = 0
    st.session_state["tour_open"] = True


DIM = "rgba(38, 39, 48, 0.45)"   # the grey around the spotlight


def _read_page_colours() -> None:
    """Tiny invisible script: copies the page and sidebar colours of the current theme
    (light or dark) into CSS variables, so the spotlight matches the theme."""
    import streamlit.components.v1 as components
    components.html(
        """<script>
        (function () {
            var doc = window.parent.document;
            function copy() {
                // first element in the list that actually has a colour (not transparent)
                function colour(selectors) {
                    for (var i = 0; i < selectors.length; i++) {
                        var el = doc.querySelector(selectors[i]);
                        if (!el) { continue; }
                        var c = getComputedStyle(el).backgroundColor;
                        if (c && c !== 'transparent' && c !== 'rgba(0, 0, 0, 0)') { return c; }
                    }
                    return null;
                }
                var root = doc.documentElement.style;
                var main = colour(['[data-testid="stApp"]', '.stApp', 'body']);
                var side = colour(['section[data-testid="stSidebar"]',
                                   'section[data-testid="stSidebar"] > div',
                                   '[data-testid="stSidebarContent"]']);
                if (main) { root.setProperty('--tour-main-bg', main); }
                if (side) { root.setProperty('--tour-side-bg', side); }
            }
            copy();
            setInterval(copy, 1000);
        })();
        </script>""",
        height=0,
    )


def _highlight(target: str) -> None:
    """Spotlight: everything is greyed out except the target, which stays white.

    1. Streamlit's own grey layer behind the popup is made transparent; the popup
       stays white, rounded and on top.
    2. The sidebar and the main area each get a full grey layer of their own.
    3. The target is lifted above that grey layer and framed.
    """
    radius = "0.75rem"
    _read_page_colours()
    st.markdown(
        f"""<style>
        /* 1. popup: no grey layer of its own, stays white, rounded and on top */
        div[data-baseweb="modal"] {{
            z-index: 1000000 !important;
        }}
        div[data-baseweb="modal"],
        div[data-baseweb="modal"] > div {{
            background-color: transparent !important;
        }}
        div[data-baseweb="modal"] div[role="dialog"] {{
            background-color: var(--tour-main-bg, white) !important;
            border-radius: {radius} !important;
            overflow: hidden !important;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25) !important;
            opacity: 1 !important;
        }}
        div[data-baseweb="modal"] div[role="dialog"] > div {{
            background-color: var(--tour-main-bg, white) !important;
            border-radius: {radius} !important;
        }}
        /* 2. grey layer over the sidebar and the main area */
        section[data-testid="stSidebar"],
        section[data-testid="stMain"],
        section.main {{
            position: relative;
        }}
        section[data-testid="stSidebar"]::after,
        section[data-testid="stMain"]::after,
        section.main::after {{
            content: "";
            position: absolute;
            inset: 0;
            background: {DIM};
            z-index: 998;
            pointer-events: none;
        }}
        /* the main area scrolls: "fixed" keeps the grey layer on screen at any scroll
           position (with "absolute" it only covered the top of the page) */
        section[data-testid="stMain"]::after,
        section.main::after {{
            position: fixed;
        }}
        /* 3. the highlighted part sits above the grey layer, white and framed */
        .st-key-{target} {{
            position: relative;
            z-index: 999;
            background: var(--tour-main-bg, white);
            border-radius: 10px;
            outline: 3px solid {HIGHLIGHT};
            outline-offset: 6px;
            box-shadow: 0 0 0 6px var(--tour-main-bg, white);
        }}
        /* in the sidebar, use the sidebar's own colour (light grey or dark grey) */
        section[data-testid="stSidebar"] .st-key-{target} {{
            background: var(--tour-side-bg, white);
            box-shadow: 0 0 0 6px var(--tour-side-bg, white);
        }}
        </style>""",
        unsafe_allow_html=True,
    )


def _allow_scrolling() -> None:
    """Let the page behind the tour window scroll.

    Normally the window's invisible background catches the mouse wheel. Here that background
    lets everything through, and only the window itself reacts to the mouse.
    """
    st.markdown(
        """<style>
        div[data-baseweb="modal"],
        div[data-baseweb="modal"] > div {
            pointer-events: none !important;
        }
        div[data-baseweb="modal"] div[role="dialog"] {
            pointer-events: auto !important;
        }
        </style>""",
        unsafe_allow_html=True,
    )


# on_dismiss="rerun": closing with X (or Esc) runs the page again, so the grey layer and
# the frame of the highlight disappear with the window, as with Skip.
@st.dialog("How to use this dashboard", on_dismiss="rerun")
def _tour_dialog() -> None:
    i = st.session_state.get("tour_step", 0)
    step = TOUR_STEPS[i]
    n = len(TOUR_STEPS)

    st.markdown(f"#### {step['title']}")
    st.markdown(step["text"])
    dots = " ".join("●" if k == i else "○" for k in range(n))
    st.markdown(f"<div style='text-align:center;color:{HIGHLIGHT};letter-spacing:0.2rem;"
                f"margin:0.75rem 0'>{dots}</div>", unsafe_allow_html=True)

    c_skip, c_back, c_next = st.columns([1, 1, 1])
    if c_skip.button("Skip", key="tour_skip", width="stretch"):
        st.session_state["tour_open"] = False
        st.rerun()
    if i > 0 and c_back.button("Back", key="tour_back", width="stretch"):
        st.session_state["tour_step"] = i - 1
        st.session_state["tour_open"] = True
        st.rerun()
    last = i == n - 1
    if c_next.button("Done" if last else "Next", key="tour_next", type="primary",
                     width="stretch"):
        if last:
            st.session_state["tour_open"] = False
        else:
            st.session_state["tour_step"] = i + 1
            st.session_state["tour_open"] = True
        st.rerun()


def run_tour() -> None:
    """Call once per page run, after the page is drawn (so the frame can find its target)."""
    if "tour_seen" not in st.session_state:          # first visit in this browser session
        st.session_state["tour_seen"] = True
        start_tour()
    if st.session_state.get("tour_open"):
        # Consume the flag: if the popup is closed with X or a click outside, it stays closed.
        # The Back/Next buttons set it again before re-running.
        st.session_state["tour_open"] = False
        target = TOUR_STEPS[st.session_state.get("tour_step", 0)]["target"]
        if target:
            _highlight(target)
        _allow_scrolling()
        _tour_dialog()


def help_section() -> None:
    """'Documents & help' block for the bottom of the sidebar."""
    with tour_target("tour_help"):
        st.markdown("### Documents & help")
        if st.button("About the tool", key="help_about", width="stretch"):
            _about_dialog()
        if st.button("Report", key="help_report", width="stretch"):
            _report_dialog()
        if st.button("Sources", key="help_sources", width="stretch"):
            _sources_dialog()
        if st.button("How to use", key="help_tour", width="stretch"):
            start_tour()
            st.rerun()


@st.dialog("About the tool", width="large")
def _about_dialog() -> None:
    st.markdown(
        "This dashboard was created as a semester project at ETH Zürich. It presents "
        "published results from the International Council on Clean Transportation (ICCT) "
        "and the International Energy Agency (IEA), together with population data from the "
        "United Nations, in an interactive form.\n\n"
        "It does not calculate new model results: every number comes from the sources "
        "listed under *Sources* or is calculated directly from them, such as the rates per "
        "100,000 people.\n\n"
        "**Created by** Timothy Oberholzer  \n"
        "**Supervised by** Dr. Inga Mareike Nienkerke, Climate Policy Group, ETH Zürich"
    )
    st.caption("Not affiliated with or endorsed by the ICCT or the IEA.")
    with st.expander("How the ICCT gets from vehicles to health results"):
        # embedded directly instead of st.image(), which needs the Pillow library
        data = base64.b64encode(FLOWCHART_PATH.read_bytes()).decode()
        st.markdown(f'<img src="data:image/png;base64,{data}" alt="Flowchart: from scenario '
                    f'to vehicle fleet and electricity, emissions, air pollution, exposure and '
                    f'health outcomes" style="width:100%;height:auto">', unsafe_allow_html=True)
        st.caption("Only the vehicle fleet (its electric share) and the electricity change "
                   "between the scenarios. The blue boxes are shown in the dashboard. "
                   "Simplified from Jin et al. (2026) and the ICCT's Roadmap model "
                   f"documentation.{fn(1, 11)}")


@st.dialog("Report")
def _report_dialog() -> None:
    st.markdown(f"*{REPORT_TITLE}*  \nSemester project, ETH Zürich, 2026")
    if REPORT_PATH.exists():
        st.download_button("Download the report (PDF)", REPORT_PATH.read_bytes(),
                           file_name="Oberholzer_2026_Health_impacts_of_road_transport_"
                                     "electrification.pdf",
                           mime="application/pdf",
                           icon=":material/download:", width="stretch")
    else:
        st.info("The final report will be available here soon.")


@st.dialog("Sources", width="large")
def _sources_dialog() -> None:
    for i, src in enumerate(SOURCES, start=1):
        st.markdown(f"{fn(i)} {src['text']} [Link]({src['url']})")
