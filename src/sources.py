"""All sources used in the dashboard, numbered for footnotes.

In texts, refer to a source with its superscript number, e.g. f"...polluting.{fn(1)}"
The "Sources" button in "Documents & help" lists them in this order.
"""

SOURCES = [
    dict(text="Jin, L., et al. (2026). *Health benefits of zero-emission transport through 2050* "
              "(Tech. Rep.). ICCT.",
         url="https://theicct.org/publication/health-benefits-of-zero-emission-transport-through-2050/"),
    dict(text="Jin, L., et al. (2026). *Health benefits of zero-emission transport through 2050: "
              "Supplemental data* [Data set]. ICCT.",
         url="https://theicct.org/wp-content/uploads/2026/06/2026_global_health_study_supplemental_data.xlsx"),
    dict(text="Sen, A., et al. (2026). *Vision 2050: "
              "Update on the global zero-emission vehicle transition in 2025* (Tech. Rep.). "
              "ICCT.",
         url="https://theicct.org/publication/vision-2050-update-on-the-global-zev-transition-in-2025/"),
    # The IEA took this page down when it published the 2026 edition (Nov 2026), so the
    # link goes to the Internet Archive's copy of the page as it was.
    dict(text="IEA. (2025). *World energy outlook 2025: Free dataset*.",
         url="https://web.archive.org/web/20261029050248/https://www.iea.org/data-and-statistics/data-product/world-energy-outlook-2025-free-dataset"),
    dict(text="UN. (2024). *World population prospects 2024*. United Nations, Department of "
              "Economic and Social Affairs, Population Division.",
         url="https://population.un.org/wpp/"),
    dict(text="UNEP. (2020). *Used vehicles and the environment: A global overview of used light "
              "duty vehicles – flow, scale and regulation* (Tech. Rep.). United Nations "
              "Environment Programme.",
         url="https://wedocs.unep.org/20.500.11822/34175"),
    dict(text="Eurostat. (2025). *Passenger cars, by age (road_eqs_carage)*.",
         url="https://ec.europa.eu/eurostat/databrowser/view/road_eqs_carage/default/table"),
    dict(text="World Bank. (2024). *Mortality from CVD, cancer, diabetes or CRD between exact ages "
              "30 and 70 (%)*.",
         url="https://data.worldbank.org/indicator/SH.DYN.NCOM.ZS"),
    dict(text="EEA. (2025). *Premature deaths due to exposure to fine particulate matter in "
              "Europe* (8th Environment Action Programme headline indicator). European "
              "Environment Agency.",
         url="https://www.eea.europa.eu/en/analysis/publications/monitoring-report-on-progress-towards-the-8th-eap-objectives-2025/indicators/07-premature-deaths-due-to-exposure-to-fine-particulate-matter-in-europe_ind.pdf/@@download/file"),
    dict(text="Dornoff, J., et al. (2025). *Unwrapping the package: A review of the European "
              "Commission's CO₂ standards proposal* (Policy brief). ICCT.",
         url="https://theicct.org/publication/european-commissions-risks-and-opportunities-of-the-proposed-co2-standards-dec25/"),
    dict(text="ICCT. (2025). *Roadmap model documentation* [Computer software manual].",
         url="https://theicct.github.io/roadmap-doc/"),
]


_SUP = str.maketrans("0123456789,", "⁰¹²³⁴⁵⁶⁷⁸⁹˒")


def fn(*numbers: int) -> str:
    """Superscript footnote marker, e.g. fn(1) -> '¹', fn(6, 7) -> '⁶˒⁷'."""
    return ",".join(str(n) for n in numbers).translate(_SUP)
