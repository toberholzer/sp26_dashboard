"""Texts for the "About this layer" button (ⓘ) on the map page.

LAYER_INFO: shown directly in the box, one entry per layer ("deaths", "asthma", "ev_new",
"ev_road", "clean_power", "co2_power", the same keys as LAYERS on the map page).
LAYER_METHOD: "How is it calculated?", shown as an expandable section below.
Edit freely: **bold** (only for titles), - bullet points, \n\n = new paragraph,
{fn(1)} = footnote to source 1 (see src/sources.py).
"""

from src.sources import fn

LAYER_INFO = {
    "deaths": f"""
**What is counted**
- Premature deaths caused by air pollution from road traffic, not all deaths. A death is
  premature if it happens earlier than it would have without the pollution.
- Deaths among adults aged 25 and older from fine particles (PM2.5) and ozone, and among
  adults aged 35 and older from nitrogen dioxide (NO₂).{fn(1)}
- Pollution from exhausts and from producing the fuel and electricity the vehicles use.{fn(1)}

**What is not included**
- Particles from brakes, tyres and road dust.{fn(11)}
- Building vehicles and batteries, including mining the minerals for batteries such as
  cobalt, lithium and nickel. The health burden of mining falls mainly on the countries
  where these minerals are mined, so the benefits shown may be too high for them.
- Other effects of road traffic on health, such as noise, road accidents or climate change.

**How to read it**
- Total shows the number of deaths per country. Per 100,000 people divides the deaths by
  the country's population in the same year.{fn(5)} This makes countries of different size
  comparable.
- Only 2024, 2030, 2040 and 2050 were calculated by the model. The years in between are
  linear interpolations by the ICCT and are marked as interpolated.
- The numbers are model estimates. The ICCT gives no uncertainty ranges for them, so small
  differences between countries or years should not be over-interpreted.
""",
    "asthma": f"""
**What is counted**
- New cases of childhood asthma caused by air pollution from road traffic: children and
  young people under 20 who develop asthma in that year, not everyone living with asthma.
- Only nitrogen dioxide (NO₂) is counted as a cause of asthma.{fn(1)}
- Pollution from exhausts and from producing the fuel and electricity the vehicles use.{fn(1)}

**What is not included**
- Particles from brakes, tyres and road dust.{fn(11)}
- Building vehicles and batteries, including mining the minerals for batteries such as
  cobalt, lithium and nickel. The health burden of mining falls mainly on the countries
  where these minerals are mined, so the benefits shown may be too high for them.
- Other effects of road traffic on health, such as noise, road accidents or climate change.

**How to read it**
- Total shows the number of new cases per country. Per 100,000 under-20s divides the cases
  by the country's number of under-20s in the same year.{fn(5)} Only under-20s are used,
  because the ICCT counts asthma for this age group only.
- Only 2024, 2030, 2040 and 2050 were calculated by the model. The years in between are
  linear interpolations by the ICCT and are marked as interpolated.
- The numbers are model estimates. The ICCT gives no uncertainty ranges for them, so small
  differences between countries or years should not be over-interpreted.
""",
    "ev_new": f"""
**What is shown**
- The share of electric vehicles among all new vehicles sold in that year, for the chosen
  vehicle type: cars and vans, trucks and buses, or motorbikes and tuk-tuks.{fn(3)}
- New sales show how fast the market changes. They react quickly to new rules, but say
  little yet about the vehicles that are on the road today.

**How to read it**
- Values exist for 27 markets: 20 single countries and 7 groups such as “Africa”,
  “Middle East” or “Other Asia Pacific”. Every country in a group shows the group's value.
- Only 2024, 2030, 2035, 2040, 2045 and 2050 are available. There are no values for the
  years in between.
- The scenarios reflect policies as of August 2025. Later changes are not included.
""",
    "ev_road": f"""
**What is shown**
- The share of electric vehicles among all vehicles on the road, for the chosen vehicle
  type: cars and vans, trucks and buses, or motorbikes and tuk-tuks.{fn(3)}
- It is this share, not new sales, that matters for traffic pollution and so for the
  health results. It grows much more slowly than the share of new sales, because older
  vehicles stay in use for many years.

**How to read it**
- Values exist for 27 markets: 20 single countries and 7 groups such as “Africa”,
  “Middle East” or “Other Asia Pacific”. Every country in a group shows the group's value.
- Only 2024, 2030, 2035, 2040, 2045 and 2050 are available. There are no values for the
  years in between.
- The scenarios reflect policies as of August 2025. Later changes are not included.
""",
    "clean_power": f"""
**What is shown**
- The share of electricity generated from renewables and nuclear power, which produce
  little or no air pollution when they run.{fn(4)}
- This matters for health because electric vehicles are charged from the grid: the cleaner
  the electricity, the less pollution from power plants.

**How to read it**
- Values exist for the IEA's world regions. Every country in a region shows the region's
  value.
- 2024 is measured data; 2035 and 2050 are IEA projections. There are no values for the
  years in between.
- Renewables also include burning biomass, which does cause air pollution. A high share
  therefore does not always mean no pollution at all.
- Hover over a country to see the whole electricity mix: coal, natural gas, oil and other,
  nuclear and renewables.
- All values describe where electricity is produced (production mix), not what is consumed:
  imports and exports are not counted. They are for the whole region, so a single country
  can look very different. Switzerland, for example, produces no electricity from coal,
  but its region “Rest of Europe” also includes Türkiye, Serbia and Ukraine.
""",
    "co2_power": f"""
**What is shown**
- How much CO₂ is emitted for each kilowatt-hour (kWh) of electricity, in grams.{fn(4)}
- The lower the value, the cleaner the electricity that electric vehicles are charged with.
  It mainly depends on how much electricity comes from coal and gas.

**How to read it**
- Values exist for the IEA's world regions. Every country in a region shows the region's
  value.
- 2024 is measured data; 2035 and 2050 are IEA projections. There are no values for the
  years in between.
- The values are approximate: they also include the CO₂ from heat produced in combined heat
  and power plants. Regions that use a lot of such plants for district heating, such as
  Russia, therefore appear higher than for electricity alone.
- Hover over a country to see the whole electricity mix. Like the values, it describes
  where electricity is produced in the whole region, not what a single country consumes.
""",
}


_METHOD_STEPS = f"""
The ICCT calculates the health results in four steps.{fn(1)}

1. **Vehicles and emissions.** A transport model estimates how many vehicles of each type
   are sold and driven in each scenario, how quickly old vehicles are replaced, and how
   much they emit. It uses real-world emission measurements instead of legal limits, and
   also counts the emissions from producing fuel and electricity.
2. **Air pollution.** An atmospheric model (GEOS-Chem) turns the emissions into
   concentrations of PM2.5, ozone and NO₂ for 2024, 2030, 2040 and 2050, refined to about
   1 km with satellite data. Weather and natural sources such as wildfires are kept at
   today's level in all years.
3. **Exposure.** The concentrations are combined with where people live, to find out how
   much pollution each person breathes.
4. **Health.** __HEALTH_STEP__
   The results are added up per country.

**Which part comes from traffic?** The ICCT runs the calculation a second time without
emissions from road transport. The difference between the two runs gives the cases
caused by road traffic.

**Why do the scenarios differ?** The scenarios differ mainly in how many vehicles are
electric and how clean the electricity is. Population growth and ageing change over time
but in the same way in every scenario.__AGEING__
"""

_EV_METHOD = f"""
The vehicle data come from the ICCT's Vision 2050 study, which uses the same transport
model and the same scenarios as the health study.{fn(3)}

1. **New sales.** For each market and vehicle type, the model sets how many new vehicles
   are electric, based on the policies of each scenario, such as electric-vehicle mandates
   and emission and fuel-efficiency standards.
2. **Vehicles on the road.** Each year, the new vehicles join the fleet and old ones are
   scrapped, based on how long vehicles of each type usually stay in use. The share on
   the road therefore follows the share of new sales with a delay of many years.

**Why do the scenarios differ?**
- *Baseline:* only the policies adopted by August 2025.
- *Momentum:* adopted policies plus targets that governments have announced or proposed.
  In the United States this means fewer electric vehicles than in the Baseline, because
  proposals to weaken existing rules are included.
- *Ambitious:* all new vehicles sold worldwide are zero-emission by 2045.

**How does this relate to the health layers?** The share of electric vehicles is one of the
two main reasons why the health results differ between scenarios. The map shows it next to
the health results, but it is a separate dataset: the health numbers are not calculated
from this map.
"""

_POWER_METHOD = f"""
The data come from the free dataset of the IEA World Energy Outlook 2025.{fn(4)}

1. **The share.** For each region, the electricity generated from renewables and nuclear is
   divided by all electricity generated.
2. **Smaller regions.** Where the IEA gives a large region and some of its parts, the
   remaining part is calculated by subtraction, for example Asia Pacific minus China,
   India, Japan and Southeast Asia gives “Rest of Asia Pacific”.

**The two scenarios**
- *Current Policies:* only the policies already in force.
- *Stated Policies:* policies in force plus those governments have planned.

**How does this relate to the health layers?** The ICCT uses the IEA's electricity
scenarios to calculate the emissions from charging electric vehicles: Stated Policies for
the Baseline, Announced Pledges for Momentum and Net Zero Emissions for Ambitious.{fn(1)}
Only Current and Stated Policies are available per region in the free data, so only the
electricity behind the Baseline can be shown. The ICCT also uses the emissions per unit of
electricity, not this share, so the map is an indicator of how clean the electricity is,
not the exact input of the health model.
"""

_CO2_METHOD = f"""
The data come from the free dataset of the IEA World Energy Outlook 2025.{fn(4)}

1. **The value.** For each region, the CO₂ emitted by the power sector is divided by all
   electricity generated. This gives the grams of CO₂ per kWh.
2. **Smaller regions.** Where the IEA gives a large region and some of its parts, the
   remaining part is calculated by subtraction, for example Asia Pacific minus China,
   India, Japan and Southeast Asia gives “Rest of Asia Pacific”.

**The two scenarios**
- *Current Policies:* only the policies already in force.
- *Stated Policies:* policies in force plus those governments have planned.

**How does this relate to the health layers?** The ICCT calculates the emissions from
charging electric vehicles with the emissions per unit of electricity from the IEA's
scenarios: Stated Policies for the Baseline, Announced Pledges for Momentum and Net Zero
Emissions for Ambitious.{fn(1)} This map is the closest measure to that input in the free
data, but not the same: it shows CO₂, while the health results depend on air pollutants
such as nitrogen oxides and particles, which the free data do not include. As for the
electricity mix, only Current and Stated Policies are available per region, so only the
electricity behind the Baseline can be shown.
"""

LAYER_METHOD = {
    "deaths": _METHOD_STEPS.replace(
        "__HEALTH_STEP__",
        "Exposure is translated into premature deaths using relationships between pollution "
        "and death rates from the Global Burden of Disease study 2021, together with each "
        "country's normal death rates.").replace(
        "__AGEING__",
        " Ageing is one reason why deaths rise under the Baseline, because older people have "
        f"a higher risk of dying from diseases linked to air pollution.{fn(1)}"),
    "asthma": _METHOD_STEPS.replace(
        "__HEALTH_STEP__",
        "Exposure to NO₂ is translated into new asthma cases using a relationship between "
        "NO₂ and asthma risk, together with each country's normal asthma rates from the "
        "Global Burden of Disease study 2021.").replace("__AGEING__", ""),
    "ev_new": _EV_METHOD,
    "ev_road": _EV_METHOD,
    "clean_power": _POWER_METHOD,
    "co2_power": _CO2_METHOD,
}
