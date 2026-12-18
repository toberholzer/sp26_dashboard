"""Shared chart pieces: the world maps, the country-profile line chart, the colours of
every layer, and the small browser scripts that go with the maps.
"""
from __future__ import annotations

import plotly.graph_objects as go

ACCENT = "#1f6f8b"        # same as primaryColor in .streamlit/config.toml
TEXT = "#0b0b0b"
TEXT_MUTED = "#52514e"
GRID = "#e6e5e0"
FONT = "Source Sans Pro, sans-serif"   # Streamlit's default font


def two_futures(years, low, high, low_name, high_name, low_color, high_color,
                modelled_years, gap_name, value_label="per year", height=380) -> go.Figure:
    """Two lines over time with the area between them shaded (the 'gap').

    Dots mark the modelled years; the straight segments between them are
    interpolated in the source data, which the caption should say.
    """
    fig = go.Figure()
    # lower line first, so the shaded area can fill up to the upper line
    fig.add_trace(go.Scatter(
        x=years, y=low, name=low_name, mode="lines",
        line=dict(color=low_color, width=2.5),
        hovertemplate=low_name + ": %{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=years, y=high, name=gap_name, mode="lines",
        line=dict(color=high_color, width=0), fill="tonexty",
        fillcolor="rgba(235,104,52,0.15)", hoverinfo="skip", showlegend=True,
    ))
    fig.add_trace(go.Scatter(
        x=years, y=high, name=high_name, mode="lines",
        line=dict(color=high_color, width=2.5),
        hovertemplate=high_name + ": %{y:,.0f}<extra></extra>",
    ))
    # dots on modelled years only
    idx = [i for i, y in enumerate(years) if y in modelled_years]
    for vals, color in ((low, low_color), (high, high_color)):
        fig.add_trace(go.Scatter(
            x=[years[i] for i in idx], y=[vals[i] for i in idx], mode="markers",
            marker=dict(color=color, size=9, line=dict(color="white", width=2)),
            hoverinfo="skip", showlegend=False,
        ))
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10),
        font=dict(family=FONT, color=TEXT_MUTED, size=13),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, traceorder="normal",
                    font=dict(color=TEXT, size=13)),
        hoverlabel=dict(bgcolor="white", font=dict(color=TEXT, family=FONT)),
    )
    fig.update_xaxes(showgrid=False, fixedrange=True, tickvals=list(modelled_years),
                     tickfont=dict(color=TEXT, size=13), showspikes=True,
                     spikecolor=TEXT_MUTED, spikethickness=1, spikedash="dot", spikemode="across")
    fig.update_yaxes(gridcolor=GRID, zeroline=False, fixedrange=True, rangemode="tozero",
                     tickformat="~s", title=dict(text=value_label, font=dict(size=12)))
    return fig


# One colour family per meaning, the same in every view:
#   health (harm)        yellow -> red      fewer cases (Compare): purple
#   electric vehicles    light -> dark blue
#   clean electricity    light -> dark green
#   less EVs / less clean electricity (Compare, rare): brown
#   no change: light grey        no data: white with a grey outline
MAP_RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#104281"]  # blue: EVs
POWER_RAMP = ["#dff0d8", "#b5dca3", "#82c26c", "#4fa03f", "#2f7d2a", "#1a5418"]  # green: clean power
HARM_RAMP = ["#fde9a9", "#fbc65e", "#f39a3c", "#e3612f", "#c03328", "#8c1d1d"]  # yellow -> red: harm
NO_CHANGE = "#f0efec"
LESS_SHARE = ["#6b4423", "#a8754a", "#dcc1a4"]          # brown, dark -> light: a share went down
FEWER_CASES = ["#3f2a7a", "#7b64c0", "#c7bce9"]         # purple, dark -> light: fewer cases
NO_DATA = "#ffffff"
CO2_RAMP = ["#e6e9ed", "#c3c9d1", "#98a2ae", "#6b7684", "#454e5a", "#262c33"]  # light -> dark slate: CO₂ per kWh

# Electricity mix: fossil in greys/brown, clean sources in the green of the electricity layer
MIX = [  # (name, column in get_iea(), colour)
    ("Coal", "coal_pct", "#3d3d3b"),
    ("Natural gas", "gas_pct", "#a39a8c"),
    ("Oil and other", "other_pct", "#d9d6d0"),
    ("Nuclear", "nuclear_pct", "#82c26c"),
    ("Renewables", "renewables_pct", "#2f7d2a"),
]


def mix_pie_svg(shares: dict, size: int = 64) -> str:
    """Small donut chart of the electricity mix plus a legend, as HTML for a hover box.

    shares: {column: percent} for the columns in MIX.
    """
    import math

    r_out, r_in, c = size / 2, size / 2 * 0.55, size / 2
    total = sum(max(0.0, float(shares.get(col) or 0)) for _, col, _ in MIX) or 1
    parts, angle = [], -math.pi / 2           # start at the top, clockwise
    for _, col, colour in MIX:
        frac = max(0.0, float(shares.get(col) or 0)) / total
        if frac <= 0:
            continue
        if frac >= 0.999:                       # one source only: a full ring
            parts.append(f"<circle cx='{c}' cy='{c}' r='{(r_out + r_in) / 2}' fill='none' "
                         f"stroke='{colour}' stroke-width='{r_out - r_in}'/>")
            break
        end = angle + frac * 2 * math.pi
        large = 1 if frac > 0.5 else 0
        pts = [(c + r_out * math.cos(angle), c + r_out * math.sin(angle)),
               (c + r_out * math.cos(end), c + r_out * math.sin(end)),
               (c + r_in * math.cos(end), c + r_in * math.sin(end)),
               (c + r_in * math.cos(angle), c + r_in * math.sin(angle))]
        parts.append(
            f"<path d='M{pts[0][0]:.1f},{pts[0][1]:.1f} A{r_out},{r_out} 0 {large} 1 "
            f"{pts[1][0]:.1f},{pts[1][1]:.1f} L{pts[2][0]:.1f},{pts[2][1]:.1f} "
            f"A{r_in},{r_in} 0 {large} 0 {pts[3][0]:.1f},{pts[3][1]:.1f} Z' fill='{colour}' "
            f"stroke='white' stroke-width='0.8'/>")
        angle = end
    pie = (f"<svg width='{size}' height='{size}' viewBox='0 0 {size} {size}' "
           f"style='flex:none'>{''.join(parts)}</svg>")
    legend = "".join(
        f"<div><span style='display:inline-block;width:9px;height:9px;background:{colour};"
        f"margin-right:5px;border-radius:2px'></span>{name} "
        f"{max(0.0, float(shares.get(col) or 0)):.0f}%</div>"
        for name, col, colour in MIX)
    return (f"<div style='display:flex;align-items:center;gap:10px;margin-top:6px;"
            f"font-size:12px;line-height:1.35'>{pie}<div>{legend}</div></div>")


def world_map(iso3, values, bins, bin_labels, hover_text, legend_title, height=560,
              colors=None, continuous=None) -> go.Figure:
    """Zoomable world map, coloured in fixed steps from light (low) to dark (high).

    Countries that are not in the data are drawn in white ("no data").
    Use with MAP_CONFIG so scroll-zoom and the zoom buttons work.
    """
    import bisect

    if continuous:
        # smooth scale, e.g. continuous=(0, 100) for percentages
        ramp = colors or MAP_RAMP
        z, zmin, zmax = list(values), continuous[0], continuous[1]
        scale = [[k / (len(ramp) - 1), c] for k, c in enumerate(ramp)]
        span = zmax - zmin
        ticks = [zmin + span * f for f in (0, 0.25, 0.5, 0.75, 1)]
        tickvals, ticktext = ticks, [f"{t:g}%" for t in ticks]
    else:
        n = len(bin_labels)
        z = [bisect.bisect_right(bins, v) for v in values]
        zmin, zmax = -0.5, n - 0.5
        scale = []
        for k, c in enumerate(colors or MAP_RAMP[:n]):
            scale += [[k / n, c], [(k + 1) / n, c]]
        tickvals, ticktext = list(range(n)), bin_labels
    fig = go.Figure(go.Choropleth(
        locations=iso3, z=z, zmin=zmin, zmax=zmax, colorscale=scale,
        marker=dict(line=dict(color="white", width=0.5)),
        hovertext=hover_text, hoverinfo="text",
        colorbar=dict(
            title=dict(text=legend_title, side="top", font=dict(size=13, color=TEXT)),
            tickvals=tickvals, ticktext=ticktext, tickfont=dict(size=12, color=TEXT),
            orientation="h", x=0.5, xanchor="center", y=-0.02, yanchor="top",
            thickness=14, len=0.7, outlinewidth=0,
        ),
    ))
    fig.update_geos(
        projection_type="natural earth", showframe=False, showcoastlines=False,
        showland=True, landcolor=NO_DATA, showcountries=True, countrycolor="#b8b7b2",
        showocean=False, bgcolor="rgba(0,0,0,0)", lataxis_range=[-58, 85],
    )
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), dragmode="pan",
        uirevision="keep",   # keep zoom and position when the map is redrawn
        font=dict(family=FONT, color=TEXT_MUTED, size=13), paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", font=dict(color=TEXT, family=FONT)),
    )
    return fig


def world_map_animated(iso3, frames, bins, bin_labels, legend_title, colors=None,
                       continuous=None, frame_ms=500, height=700, scenarios=None) -> go.Figure:
    """World map with scenario buttons above it, and play button + year slider below it.

    scenarios: list of display names, e.g. ["Baseline", "Ambitious"] (one trace each).
    frames:    list of dicts {"name": "2030",
                              "values": {scenario: [...]}, "hover": {scenario: [...]}},
               values/hover in the same country order as iso3.
    Switching scenario only changes which trace is visible, so the chosen year is kept.
    Colours work as in world_map(): fixed steps (bins) or continuous=(min, max).
    """
    import bisect

    LEGEND_Y = -0.13   # vertical position of the colour legend (more negative = lower)

    if continuous:
        ramp = colors or MAP_RAMP
        to_z = lambda vals: list(vals)  # noqa: E731
        zmin, zmax = continuous
        scale = [[k / (len(ramp) - 1), c] for k, c in enumerate(ramp)]
        span = zmax - zmin
        tickvals = [zmin + span * f for f in (0, 0.25, 0.5, 0.75, 1)]
        ticktext = [f"{t:g}%" for t in tickvals]
    else:
        n = len(bin_labels)
        to_z = lambda vals: [bisect.bisect_right(bins, v) for v in vals]  # noqa: E731
        zmin, zmax = -0.5, n - 0.5
        scale = []
        for k, c in enumerate(colors or MAP_RAMP[:n]):
            scale += [[k / n, c], [(k + 1) / n, c]]
        tickvals, ticktext = list(range(n)), bin_labels

    colorbar = dict(
        title=dict(text=legend_title, side="top", font=dict(size=13, color=TEXT)),
        tickvals=tickvals, ticktext=ticktext, tickfont=dict(size=12, color=TEXT),
        orientation="h", x=0.5, xanchor="center", y=LEGEND_Y, yanchor="top",
        thickness=14, len=0.7, outlinewidth=0,
    )
    first = frames[0]
    traces = [
        go.Choropleth(
            locations=iso3, z=to_z(first["values"][sc]), zmin=zmin, zmax=zmax,
            colorscale=scale, marker=dict(line=dict(color="white", width=0.5)),
            hovertext=first["hover"][sc], hoverinfo="text", name=sc,
            visible=(k == 0), colorbar=colorbar,
        )
        for k, sc in enumerate(scenarios)
    ]
    fig = go.Figure(
        data=traces,
        frames=[go.Frame(
            name=f["name"], traces=list(range(len(scenarios))),
            data=[go.Choropleth(z=to_z(f["values"][sc]), hovertext=f["hover"][sc])
                  for sc in scenarios],
        ) for f in frames],
    )
    play_args = [None, dict(frame=dict(duration=frame_ms, redraw=True), fromcurrent=True,
                            transition=dict(duration=0), mode="immediate")]
    pause_args = [[None], dict(frame=dict(duration=0, redraw=False), mode="immediate",
                               transition=dict(duration=0))]
    menus = [dict(
        type="buttons", direction="left", showactive=False,
        x=0.0, xanchor="left", y=-0.02, yanchor="top", pad=dict(r=10, t=0),
        bgcolor="white", bordercolor=GRID, font=dict(color=TEXT, size=13),
        buttons=[dict(label="▶ Play", method="animate", args=play_args),
                 dict(label="❚❚ Pause", method="animate", args=pause_args)],
    )]
    if len(scenarios) > 1:
        menus.append(dict(
            type="buttons", direction="left", showactive=True, active=0,
            x=0.0, xanchor="left", y=1.0, yanchor="bottom", pad=dict(b=8),
            bgcolor="white", bordercolor=GRID, font=dict(color=TEXT, size=13),
            buttons=[dict(label=sc, method="restyle",
                          args=[{"visible": [k == m for m in range(len(scenarios))]}])
                     for k, sc in enumerate(scenarios)],
        ))
    fig.update_layout(
        updatemenus=menus,
        sliders=[dict(
            active=0, x=0.17, len=0.8, y=-0.02, yanchor="top", pad=dict(t=0, b=10),
            # clean look: no year labels or ticks along the line, current year in blue
            currentvalue=dict(prefix="Year  ", font=dict(size=14, color=ACCENT)),
            font=dict(size=1, color="rgba(0,0,0,0)"),
            ticklen=0, minorticklen=0, tickcolor="rgba(0,0,0,0)",
            bgcolor="#e6e6eb", bordercolor="#e6e6eb", borderwidth=0, activebgcolor=ACCENT,
            steps=[dict(label=f["name"], method="animate",
                        args=[[f["name"]], dict(frame=dict(duration=0, redraw=True),
                                                mode="immediate", transition=dict(duration=0))])
                   for f in frames],
        )],
    )
    fig.update_geos(
        projection_type="natural earth", showframe=False, showcoastlines=False,
        showland=True, landcolor=NO_DATA, showcountries=True, countrycolor="#b8b7b2",
        showocean=False, bgcolor="rgba(0,0,0,0)", lataxis_range=[-58, 85],
    )
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=140), dragmode="pan",
        font=dict(family=FONT, color=TEXT_MUTED, size=13), paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", font=dict(color=TEXT, family=FONT)),
    )
    return fig



def apply_theme(fig: go.Figure, dark: bool = False) -> go.Figure:
    """Readable hover boxes and legend text in both light and dark mode."""
    if dark:
        text, muted = "#fafafa", "#c9c9cc"
        hover = dict(bgcolor="#262730", bordercolor="#5a5a66", font=dict(color=text, family=FONT))
    else:
        text, muted = TEXT, TEXT_MUTED
        hover = dict(bgcolor="#ffffff", bordercolor=GRID, font=dict(color=text, family=FONT))
    fig.update_layout(hoverlabel=hover, font=dict(color=muted))
    fig.update_traces(hoverlabel=hover,                      # per trace, so it never falls back
                      colorbar=dict(title=dict(font=dict(color=text)),
                                    tickfont=dict(color=text)))
    return fig


# Script for maps drawn inside an iframe (components.html): Streamlit's light/dark choice
# does not reach the iframe, so the script reads the page's background colour and
# recolours the hover box and legend text to match. It checks again every second,
# so switching the theme while the page is open also works.
THEME_JS = """
(function () {
    var gd = document.getElementById('{plot_id}');
    function pageIsDark() {
        try {
            var doc = window.parent.document;
            var el = doc.querySelector('[data-testid="stApp"]') || doc.querySelector('.stApp') || doc.body;
            var rgb = window.parent.getComputedStyle(el).backgroundColor.match(/\\d+/g);
            if (!rgb) { return false; }
            return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] < 128;
        } catch (e) {
            return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        }
    }
    var last = null;
    function recolour() {
        var dark = pageIsDark();
        if (dark === last) { return; }
        last = dark;
        var text = dark ? '#fafafa' : '#0b0b0b';
        var box = {
            'hoverlabel.bgcolor': dark ? '#262730' : '#ffffff',
            'hoverlabel.bordercolor': dark ? '#5a5a66' : '#e6e5e0',
            'hoverlabel.font.color': text
        };
        Plotly.relayout(gd, Object.assign({'font.color': dark ? '#c9c9cc' : '#52514e'}, box));
        Plotly.restyle(gd, Object.assign({'colorbar.title.font.color': text,
                                          'colorbar.tickfont.color': text}, box));
    }
    recolour();
    setInterval(recolour, 1000);
})();
"""


# Compare view for health: purple = fewer cases, grey = little change, red = more cases
DIVERGING = FEWER_CASES + [NO_CHANGE] + ["#f5b8b4", "#e34948", "#a52626"]


def share_change_colors(ramp: list) -> list:
    """Compare view for EVs / electricity when some regions go down:
    brown = lower share, grey = little change, the layer's own colour = higher share."""
    return LESS_SHARE + [NO_CHANGE] + [ramp[1], ramp[3], ramp[5]]


def add_no_data(fig: go.Figure, iso3_with_data, names: dict) -> go.Figure:
    """Countries without data (white) become hoverable: '<name> / No data'.

    names: {iso3: country name} for all countries that can appear on the map.
    Added as the last trace, so the frames of an animated map still change trace 0.
    """
    have = set(iso3_with_data)
    names = {**names, **UNASSIGNED_AREAS}
    missing = [i for i in names if i not in have]
    fig.add_trace(go.Choropleth(
        locations=missing, z=[0] * len(missing), zmin=0, zmax=1,
        colorscale=[[0, NO_DATA], [1, NO_DATA]], showscale=False, name="No data",
        hovertext=[f"<b>{names[i]}</b><br>No data" for i in missing], hoverinfo="none",
        marker=dict(line=dict(color="#b8b7b2", width=0.5)),
    ))
    return fig


# Areas the base map draws as shapes of their own, with a made-up code instead of a
# country's. No source has data for them. They are added to the "No data" trace, so
# they get a hover text with exactly their own outline.
UNASSIGNED_AREAS = {
    "XJK": "Kashmir region",
    "XAC": "Aksai Chin",
    "XAP": "Arunachal Pradesh",
    "XHT": "Halaib Triangle",
    "XBT": "Bir Tawil",
    "XIT": "Ilemi Triangle",
}


# Hover box that follows the mouse, the same as in the Slider view. Use it as a
# post_script in fig.to_html(...) after fig.update_traces(hoverinfo="none").
TOOLTIP_JS = """
(function () {
    var gd = document.getElementById('{plot_id}');
    var tip = document.createElement('div');
    tip.style.cssText = 'position:fixed;display:none;z-index:1000;pointer-events:none;' +
        'background:white;color:#2c2c2a;border:1px solid #b8b7b2;border-radius:3px;' +
        'padding:4px 8px;font-size:13px;line-height:1.4;white-space:nowrap;' +
        'box-shadow:0 1px 4px rgba(0,0,0,.15);font-family:"Source Sans Pro",sans-serif;';
    document.body.appendChild(tip);
    function place(cx, cy) {
        // above the mouse; opens to the left when there is no room on the right
        var width = document.documentElement.clientWidth, left = cx + 14;
        if (left + tip.offsetWidth > width) { left = cx - 14 - tip.offsetWidth; }
        tip.style.left = Math.max(0, left) + 'px';
        tip.style.top = Math.max(0, cy - tip.offsetHeight - 10) + 'px';
    }
    function hide() { tip.style.display = 'none'; }
    gd.on('plotly_hover', function (ev) {
        var p = ev.points[0];
        var txt = p.hovertext || (p.data.hovertext || [])[p.pointNumber];
        if (!txt) { return; }
        tip.innerHTML = txt; tip.style.display = 'block';
        if (ev.event) { place(ev.event.clientX, ev.event.clientY); }
    });
    gd.on('plotly_unhover', hide);
    document.addEventListener('mousemove', function (e) {
        if (tip.style.display === 'block') { place(e.clientX, e.clientY); }
    });
    gd.addEventListener('mouseleave', hide);
})();
"""

# "No data" key drawn just left of the colour bar, on the same line, instead of on a line
# of its own below the map. It follows the bar (and the legend text colour in dark mode).
# Use as a post_script in fig.to_html(...).
NO_DATA_JS = """
(function () {
    var gd = document.getElementById('{plot_id}');
    var key = document.createElement('div');
    key.style.cssText = 'position:absolute;display:flex;align-items:center;gap:6px;' +
        'pointer-events:none;font-size:12px;white-space:nowrap;' +
        'font-family:"Open Sans",verdana,arial,sans-serif;';
    key.innerHTML = '<span style="display:inline-block;width:12px;height:12px;' +
        'box-sizing:border-box;background:__NO_DATA__;border:1px solid #b8b7b2"></span>No data';
    gd.style.position = 'relative';
    gd.appendChild(key);
    function place() {
        var bar = gd.querySelector('.colorbar .cbfills');
        if (!bar) { return; }
        var g = gd.getBoundingClientRect(), b = bar.getBoundingClientRect();
        key.style.left = (b.left - g.left - key.offsetWidth - 18) + 'px';
        key.style.top = (b.top - g.top + b.height / 2 - key.offsetHeight / 2) + 'px';
        var tick = gd.querySelector('.colorbar text');      // same colour as the legend text
        if (tick) { key.style.color = getComputedStyle(tick).fill; }
    }
    place();
    gd.on('plotly_afterplot', place);
    window.addEventListener('resize', place);
})();
""".replace("__NO_DATA__", NO_DATA)


# Fine grey outline around the map area (not the play button, year slider or legend below
# it), placed where plotly actually draws the map. The zoom buttons move into its
# bottom-right corner, as in the Slider view. Use as a post_script in fig.to_html(...).
FRAME_JS = """
(function () {
    var gd = document.getElementById('{plot_id}');
    var box = document.createElement('div');
    box.style.cssText = 'position:absolute;border:1px solid rgba(128,128,128,.35);' +
        'border-radius:10px;pointer-events:none;z-index:1;';
    gd.style.position = 'relative';
    gd.appendChild(box);
    function place() {
        var s = gd._fullLayout && gd._fullLayout._size;
        if (!s) { return; }
        box.style.left = s.l + 'px'; box.style.top = s.t + 'px';
        box.style.width = s.w + 'px'; box.style.height = s.h + 'px';
        var bar = gd.querySelector('.modebar-container'), inner = gd.querySelector('.modebar');
        if (bar && inner) {
            bar.style.setProperty('top', (s.t + s.h - 8) + 'px', 'important');
            bar.style.setProperty('right', '8px', 'important');
            inner.style.setProperty('top', 'auto', 'important');
            inner.style.setProperty('bottom', '0', 'important');
        }
    }
    place();
    gd.on('plotly_afterplot', place);
    window.addEventListener('resize', place);
})();
"""

# Map toolbar: only zoom in / zoom out / reset, plus scroll-wheel zoom
MAP_CONFIG = {
    "scrollZoom": True,
    "displaylogo": False,
    "modeBarButtonsToRemove": ["pan2d", "select2d", "lasso2d", "toImage", "hoverClosestGeo"],
}
