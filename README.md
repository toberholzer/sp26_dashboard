# Global Health Impacts of Road Transport Electrification

An interactive dashboard on how air pollution from road traffic affects health around the
world, and how switching to zero-emission vehicles could change that through 2050.

**Live dashboard:** https://global-transport-health-dashboard.streamlit.app

Semester project at ETH Zürich. The dashboard calculates no new results: it presents
published results from the International Council on Clean Transportation (ICCT), the
International Energy Agency (IEA) and the United Nations in an interactive form.

This project is not affiliated with or endorsed by the ICCT or the IEA.

## What it shows

One world map with six layers:

| Group       | Layer                         | Level   | Source                         |
|-------------|-------------------------------|---------|--------------------------------|
| Health      | Premature deaths              | Country | Jin et al. (2026), ICCT        |
| Health      | New childhood asthma cases    | Country | Jin et al. (2026), ICCT        |
| Vehicles    | Electric share of new sales   | Region  | Sen et al. (2026), ICCT        |
| Vehicles    | Electric share on the road    | Region  | Sen et al. (2026), ICCT        |
| Electricity | Renewables and nuclear share  | Region  | IEA (2025)                     |
| Electricity | CO₂ per kWh of electricity    | Region  | IEA (2025)                     |

Each layer can be seen in three views:

- **Snapshot:** one scenario and year, with a play button to run through the years.
- **Compare:** the change between two situations (e.g. Baseline 2050 vs Ambitious 2050).
- **Slider:** two maps on top of each other, with a line you drag to reveal one or the other.

The health layers can be shown as totals or per 100,000 people. For the region layers,
every country shows the value of the market or region it belongs to. Clicking a country
opens its profile. Guided questions and a short tour help first-time visitors.

## Run it locally

Python 3.9–3.12 (the online version runs on 3.12).

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Project layout

```
app.py                  entry point: page setup and navigation
story/
  01_world_map.py       the dashboard page (map, views, country profile)
src/
  charts.py             maps, colours and the small browser scripts that go with them
  country_profile.py    the country profile window
  supplemental.py       loader for the ICCT health data per country
  region_data.py        loaders for the Vision 2050 and IEA region data
  regions.py            which market and IEA region each country belongs to
  population.py         population numbers for the per-100,000 rates
  icct_data.py          loader for the ICCT public dashboard workbook
  questions.py          guided questions above the map
  layer_info.py         texts for the "About this layer" button
  tour.py               the "How to use" tour, the about text and the sources list
  sources.py            all sources, numbered for the footnotes
  labels.py             names shown to readers for scenarios and vehicle types
docs/report.pdf         the written report (offered by the Report button)
assets/                 images, e.g. the model flowchart in "About the tool"
data/raw/               source files as downloaded
data/processed/         population tables extracted from the UN files
scripts/                helper scripts: explore the data, extract population numbers
.streamlit/config.toml  theme
```

The scripts in `scripts/` only need to be run again if the raw UN files change. They
write the tables in `data/processed/`.

## Data and sources

| Data | Source | Licence |
|------|--------|---------|
| Premature deaths and childhood asthma by country, 2024–2050 | Jin, L., et al. (2026). *Health benefits of zero-emission transport through 2050*. ICCT. | CC BY-SA 4.0 |
| Electric share of sales and stock, 27 markets | Sen, A., et al. (2026). *Vision 2050: Update on the global zero-emission vehicle transition in 2025*. ICCT. | CC BY-SA 4.0 |
| Electricity mix and CO₂ intensity by region | IEA (2025). *World energy outlook 2025: Free dataset*. | CC BY-NC-SA 4.0 |
| Population (for rates per 100,000) | UN (2024). *World population prospects 2024*, medium variant. | CC BY 3.0 IGO |

The full list, with links, is under **Documents & help → Sources** in the dashboard.

## Notes on the data

- Only 2024, 2030, 2040 and 2050 are modelled years in the ICCT health data. The years in
  between are straight-line interpolations from the source file.
- Neither the ICCT nor the IEA publishes which countries belong to each region. The
  assignment in `src/regions.py` was reconstructed and is described in the report's
  appendix.
- Countries shown in white have no data. Some disputed areas (e.g. the Kashmir region)
  are drawn by the base map without a country, so they are white as well.
