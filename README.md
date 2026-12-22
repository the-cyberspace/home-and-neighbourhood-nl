# Home & Neighbourhood NL

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="custom_components/huis_en_buurt/brand/dark_icon.png">
  <img src="custom_components/huis_en_buurt/brand/icon.png" alt="Home & Neighbourhood NL icon: a house next to a grid of neighbourhood blocks" width="96">
</picture>

<!-- Marketplace badge: change it to [![Marketplace: available](https://img.shields.io/badge/Marketplace-available-41BDF5)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=home-and-neighbourhood-nl&category=integration) once hacs/default pull request 16338 is merged. -->
[![Marketplace: pending approval](https://img.shields.io/badge/Marketplace-pending%20approval-orange)](https://github.com/hacs/default/pull/16338)
[![Latest release](https://img.shields.io/github/v/release/the-cyberspace/home-and-neighbourhood-nl?label=release)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/releases/latest)
[![Minimum Home Assistant version (from hacs.json)](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fthe-cyberspace%2Fhome-and-neighbourhood-nl%2Fmain%2Fhacs.json&query=%24.homeassistant&label=Home%20Assistant&prefix=%E2%89%A5%20&color=41BDF5&logo=homeassistant&logoColor=white)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/blob/main/hacs.json)
[![Validate workflow status](https://img.shields.io/github/actions/workflow/status/the-cyberspace/home-and-neighbourhood-nl/validate.yml?branch=main&label=validate)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/actions/workflows/validate.yml)
[![Licence](https://img.shields.io/github/license/the-cyberspace/home-and-neighbourhood-nl?label=licence)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/blob/main/LICENSE)

[![GitHub stars](https://img.shields.io/github/stars/the-cyberspace/home-and-neighbourhood-nl?style=flat&label=stars)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/stargazers)
[![Downloads of all releases](https://img.shields.io/github/downloads/the-cyberspace/home-and-neighbourhood-nl/total?label=downloads)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/releases)
[![Last commit](https://img.shields.io/github/last-commit/the-cyberspace/home-and-neighbourhood-nl?label=last%20commit)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/commits/main)
[![Open issues](https://img.shields.io/github/issues/the-cyberspace/home-and-neighbourhood-nl?label=open%20issues)](https://github.com/the-cyberspace/home-and-neighbourhood-nl/issues)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/home-and-neighbourhood-dark.png">
  <img alt="Two entities cards for a public demo address (Markt 1, Gouda): the building with build year, floor area, ridge height and roof area, and the neighbourhood with residents, homes, average WOZ value, solar panels, gas-free homes and average energy use" src="docs/images/home-and-neighbourhood-light.png">
</picture>

*Demo for a public building (Markt 1, Gouda: the old town hall) in a test installation; the 74 % uses imported demo
statistics. Bron: CBS, Kadaster/PDOK; roof data © 3DBAG by tudelft3d and 3DGI.*

**See it in action.** Screenshots from a clean Home Assistant 2026.12 test instance, with public demo locations
only. Setup: search for the address, then pick the right match from the PDOK results.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/setup-pick-address-dark.png">
  <img alt="Setup dialog: after searching for an address, pick the right one from the list of matches from PDOK" src="docs/images/setup-pick-address-light.png" width="270">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/integration-page-dark.png">
  <img alt="The Home & Neighbourhood NL integration page in Home Assistant with its icon and one entry for the public demo address in Gouda" src="docs/images/integration-page-light.png" width="560">
</picture>

A Home Assistant integration that shows **facts about your home and your neighbourhood** from Dutch open data:

- **Your home (BAG, 3DBAG):** build year, floor area and intended use of the address, plus the ridge height, the
  median roof height and the roof area of the building.
- **Your neighbourhood (CBS Kerncijfers Wijken en Buurten):** name, residents, homes, households, average WOZ value,
  share of homes with solar panels, gas-free homes, owner-occupied homes, population density.
- **Energy in the neighbourhood:** average gas and electricity use per home, also per house type (terraced, end-of-terrace,
  semi-detached, detached, apartment) and for the whole municipality.
- **Your plot (Kadaster WKPB, BRO soil map):** public-law restrictions registered on the parcel of the address and
  within 250 m (for example a listed monument, a municipal enforcement decision or a pre-emption right), and the soil
  type at the address (sand, clay, peat, loam).
- **Optional comparison:** your own gas and electricity use over the last 365 days against the neighbourhood average
  for your house type, as a percentage. This is computed locally from Home Assistant's long-term statistics.

It only works for addresses in the Netherlands. No account, no API key, no cloud service of the maker.

> **Bron: CBS, Kadaster/PDOK, BRO.** Roof heights: © 3DBAG by tudelft3d and 3DGI. See [Data and attribution](#data-sources-and-attribution).

## Installation

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=home-and-neighbourhood-nl&category=integration)
[![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=huis_en_buurt)

### Home Assistant Marketplace

1. Open **Settings → Marketplace**, search for **Home & Neighbourhood NL** and install it.
   Until it is listed in the Marketplace catalogue, add it from its link: select **Add from link** (top
   right), paste `https://github.com/the-cyberspace/home-and-neighbourhood-nl` and select **Add**. The type is detected automatically. Adding from a
   link asks you to connect a GitHub account to the Marketplace first (you enter a one-time code on GitHub).
   The first time you open the Marketplace, it asks you to confirm that you understand the risks of community content.
2. Restart Home Assistant.

### Manual

1. Copy `custom_components/huis_en_buurt` from the [latest release](https://github.com/the-cyberspace/home-and-neighbourhood-nl/releases)
   to `<config>/custom_components/huis_en_buurt`.
2. Restart Home Assistant.

Requires Home Assistant 2026.12 or newer.

## What you can do with it

- See at a glance how old your home is, how big it is and how high the roof is, for example when you plan solar panels or a heat pump.
- Compare your own gas use with similar homes in your neighbourhood (100 % = average for your house type).
- Get a notification when your yearly gas use is clearly above the neighbourhood average.

Minimal example: the two cards at the top of this page, for an entry named "Gouda" (entity IDs as created with an
English user interface; check yours under Settings → Entities):

```yaml
type: grid
columns: 2
square: false
cards:
  - type: entities
    title: My home
    entities:
      - entity: sensor.gouda_home_build_year
        name: Build year
      - entity: sensor.gouda_home_floor_area
        name: Floor area
      - entity: sensor.gouda_home_ridge_height
        name: Ridge height
      - entity: sensor.gouda_home_roof_area
        name: Roof area
      - entity: sensor.gouda_home_gas_use_compared_to_neighbourhood
        name: My gas use vs. similar homes
  - type: entities
    title: My neighbourhood
    entities:
      - entity: sensor.gouda_neighbourhood_name
        name: Neighbourhood
      - entity: sensor.gouda_neighbourhood_residents
        name: Residents
      - entity: sensor.gouda_neighbourhood_average_home_value_woz
        name: Average WOZ value
      - entity: sensor.gouda_neighbourhood_homes_with_solar_panels
        name: Homes with solar panels
      - entity: sensor.gouda_neighbourhood_average_gas_use_per_home
        name: Gas per home
      - entity: sensor.gouda_neighbourhood_average_gas_use_for_my_house_type
        name: Gas per terraced house
      - entity: sensor.gouda_neighbourhood_average_electricity_use_per_home
        name: Electricity per home
```

The comparison row needs a gas meter in the options, the "terraced house" row a house type.

## What you get

Three service devices are created per entry, named after the entry title (the town of the address): for example
**Gouda home**, **Gouda neighbourhood** and **Gouda plot**. With an English user interface this gives entity IDs such as
`sensor.gouda_home_build_year` and `sensor.gouda_neighbourhood_name`, unique per entry. Rename the entry before you add
it, or rename the devices later, to get other entity IDs. Every sensor has an `attribution` attribute.
Neighbourhood figures carry a `year` attribute: CBS fills in figures over several years, so each figure comes from the
newest edition that has a value (for example residents 2025, energy 2024, energy per house type 2023).

| Sensor | Device | Unit | Notes |
|---|---|---|---|
| Build year | Home | – | `bouwjaar` of the building (pand). Attributes: status, number of buildings of the address, units in the building. |
| Floor area | Home | m² | `oppervlakte` of the verblijfsobject. |
| Intended use | Home | – | Enum sensor from the BAG `gebruiksdoel`: `residential`, `assembly`, `detention`, `healthcare`, `industrial`, `office`, `lodging`, `education`, `sport`, `retail`, `other`, or `mixed` when the address has more than one use. Shown translated (for example *Residential*). Attributes: `uses` (all uses as the keys above) and `bag_codes` (the raw BAG codes). |
| Ridge height | Home | m | 3DBAG ridge above ground level; for flat roofs the 70th percentile roof height (attribute `method`). Attributes: roof type, floors, point cloud and year. |
| Median roof height | Home | m | Disabled by default. |
| Roof area | Home | m² | Flat + slanted roof area (attributes). |
| Gas / Electricity use compared to neighbourhood | Home | % | Only with a meter in the options. 100 % = equal to the reference. Attributes: own use, reference use, reference (house type or neighbourhood), reference year, days, reason when there is no value. |
| Name | Neighbourhood | – | The name of the CBS neighbourhood. Attributes: CBS neighbourhood code, district code, municipality, edition. |
| Average gas use per home | Neighbourhood | m³ | Per year. Attributes: municipality average, averages per house type with year. |
| Average electricity use per home | Neighbourhood | kWh | Supplied by the grid, per year. Attributes as above plus the average return to the grid. |
| Average gas / electricity use for my house type | Neighbourhood | m³ / kWh | Only with a house type in the options. |
| Residents, Homes | Neighbourhood | – | |
| Households, Average household size, Owner-occupied homes, Population density | Neighbourhood | – / % / inhabitants/km² | Disabled by default. |
| Average home value (WOZ) | Neighbourhood | EUR | CBS publishes it in thousands of euros; shown in euros. |
| Homes with solar panels, Gas-free homes | Neighbourhood | % | |
| Open data fetched | Neighbourhood | timestamp | Diagnostic. |
| Public restrictions on the parcel | Plot | – | Number of public-law restrictions (Wkpb) on the cadastral parcel that contains the address point. Attribute `restrictions`: per restriction the `group` (for example *Erfgoedwet*, *Gemeentewet*), `legal_basis`, `basis_code`, `since`, `authority` and `monument_number` where given. |
| Public restrictions nearby | Plot | – | Number of restrictions within 250 m, the parcel itself included. Attributes: `radius`, `by_group` (count per group), `nearest` (the 10 nearest, with `distance` in m; 0 = on the parcel) and `incomplete` (true when PDOK returned its maximum of 500 in one go, which only happens in dense historic centres). |
| Soil type | Plot | – | Enum sensor from the BRO soil map: `sand`, `clay`, `peat`, `loam` or `other`, shown translated. Attributes: `soil_name` (for example *Duinvaaggronden*), `texture`, `soil_code`, `survey`. *Unknown* in built-up areas: the soil map does not cover them. |

A value is *unknown* when CBS keeps it secret (small neighbourhoods, code −99997) or has not published it yet.

### Upgrading to 0.3.0

0.3.0 adds the *plot* device with the three sensors above. Nothing else changes: existing entities and entity IDs stay
as they are. The cached data of 0.2.x is kept; only the restrictions and the soil type are downloaded once after the
update.

### Upgrading from 0.1.x

Version 0.2.0 names the devices after the entry title and gives the neighbourhood name sensor the short name *Name*.
The unique IDs did not change, so Home Assistant keeps your existing entities, their history and your **existing entity
IDs** (for example `sensor.home_build_year` stays `sensor.home_build_year`); dashboards and automations keep working.
Only the displayed names change (for example *Gouda home Build year* instead of *Home Build year*), unless you renamed
them yourself. New installations get the new entity IDs. If you want the new IDs on an existing installation, use
**Settings → Devices & services → Home & Neighbourhood NL → (each of the two devices) → ⋮ → Recreate entity IDs**, and update
your dashboards and automations afterwards.

*Intended use* now has readable states (`residential`, `office`, `mixed`, …) instead of the raw BAG codes. If an
automation or template compared the state with a BAG code such as `woonfunctie`, compare with the new key instead, or
use the `bag_codes` attribute.

## Setup

**Settings → Devices & services → Add integration → Home & Neighbourhood NL.**

1. Enter an address: street and house number with the town (`Markt 1 Gouda`), or postcode and house number
   (`2801 JG 1`).
2. Pick the right address from the list of results (PDOK address search, at most 10 results).

The entry is named after the town only. One entry per address; you can add several addresses.
YAML configuration is not supported.

### Options

**Settings → Devices & services → Home & Neighbourhood NL → Configure.**

| Option | Default | Description |
|---|---|---|
| House type | Not set | Terraced, end-of-terrace, semi-detached, detached or apartment. Adds two sensors with the neighbourhood average for that house type, and makes the comparison use it. |
| Gas meter | – | A sensor with total gas use in m³ and long-term statistics (for example the gas meter of your P1/DSMR integration). Adds *Gas use compared to neighbourhood*. |
| Electricity meter (from grid) | – | A sensor with total electricity taken from the grid in kWh. CBS publishes electricity *supplied by the grid* per home, so use your grid import, not your total consumption. |
| Roof heights from 3DBAG | On | Off = no request to api.3dbag.nl and no roof sensors. |

Changing the address later: **⋮ → Reconfigure**.

## How the data is updated

- The integration wakes up **once a day**. Then it only recomputes the comparison with your own use, locally.
- The open data is downloaded again **at most once every 30 days**, and right after you change the address or the
  3DBAG option. Public-law restrictions change more often and are refreshed **once a week**; the soil type once every
  30 days. It is cached in `.storage/huis_en_buurt.<entry id>`, so a restart does not download it again.
- If PDOK or 3DBAG cannot be reached, the cached data stays in use and the integration retries after 6 hours at the
  earliest (one INFO line in the log, and one when it works again). Without any cached data the entry is set up
  again later by Home Assistant.

## Use cases and examples

- Show the build year and floor area on a "home" dashboard, next to the energy label.
- Keep an eye on your gas use: a weekly notification when you use more than the neighbourhood average for your
  house type.
- Use the ridge height and roof area when planning solar panels or a heat pump.

Example automation (entity IDs for an entry named "Gouda"; check yours under Settings → Entities):

```yaml
automation:
  - alias: "Gas use above neighbourhood"
    triggers:
      - trigger: time
        at: "19:00:00"
    conditions:
      - condition: time
        weekday: [sun]
      - condition: numeric_state
        entity_id: sensor.gouda_home_gas_use_compared_to_neighbourhood
        above: 110
    actions:
      - action: notify.notify
        data:
          title: "Gas use"
          message: >-
            Over the last year you used
            {{ states('sensor.gouda_home_gas_use_compared_to_neighbourhood') }} % of the
            neighbourhood average for your house type.
```

Show the attribution "Bron: CBS, Kadaster/PDOK" (and "© 3DBAG by tudelft3d and 3DGI" for roof data) when you publish
screenshots of these values.

## Privacy and data use

- During setup the text you type is sent to the **PDOK Location API**, and the chosen address is looked up in the BAG.
- The integration stores only the BAG ids of the address and its coordinates (in the config entry) plus the
  downloaded open data (in `.storage`). The street address itself is not stored; the entry title is the town.
- Once a month the integration sends to **PDOK** (Kadaster, a Dutch government agency) the BAG ids of the address and
  its building and a tiny box (about 1 m) around the address point, and to **3DBAG** (if enabled) the BAG id of the
  building. Once a week (restrictions) and once a month (soil map) it sends PDOK a box of about 250 m resp. 10 m
  around the address point. Like any web request this includes your IP address and a User-Agent
  `HomeAssistant-HuisEnBuurtNL/<version>` and, as PDOK asks, a `Referer` with the project page. Nothing else is sent; there is no telemetry and nothing goes to the maker.
- Your own consumption is read from Home Assistant's statistics and **never leaves Home Assistant**.
- The address, coordinates, ids and exact figures are not written to the log and are left out of diagnostics.

### Data usage

Measured on 13 December 2026 (compressed, demo address):

| Moment | Requests | Data |
|---|---|---|
| Setup (search + choose) | 2 | ≈ 2 kB |
| Open-data refresh (at most every 30 days) | 9 (8 without 3DBAG) | ≈ 33 kB (≈ 27 kB without 3DBAG) |
| Restrictions (once a week) | 2 | ≈ 1–10 kB for a typical home; up to ≈ 130 kB in a historic town centre (Gouda demo) |
| Soil type (once every 30 days) | 1 | ≈ 13 kB |
| Daily wake-up, restart, reload | 0 | 0 |

See [docs/data-usage.md](docs/data-usage.md).

## Data sources and attribution

| Data | Provider | Licence | Used for |
|---|---|---|---|
| PDOK Location API (address search) | Kadaster via PDOK | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Finding the address in the setup flow |
| BAG (adres, verblijfsobject, pand) | Kadaster via PDOK | [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/) | Build year, floor area, intended use |
| CBS Wijken en Buurten (Kerncijfers, editions 2023–2026) | CBS via PDOK | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Neighbourhood figures |
| 3DBAG | 3D geoinformation research group (TU Delft) and 3DGI | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), credit "© 3DBAG by tudelft3d and 3DGI", [copyright page](https://docs.3dbag.nl/en/copyright/) | Roof heights and roof area |
| Publiekrechtelijke beperkingen (Wkpb, OGC API) | Kadaster via PDOK | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Restrictions on and near the parcel |
| BRO Bodemkaart (WMS) | BRO (TNO/WUR) via PDOK | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | Soil type |

**Bron: CBS, Kadaster/PDOK.** Details, the changes made to the data and the disclaimer are in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). This project is not made, endorsed or supported by CBS, Kadaster,
PDOK, TU Delft, 3DGI or the Home Assistant project.

## Known limitations

- Only addresses in the Netherlands. Houseboat berths (ligplaats) and caravan pitches (standplaats) have no building
  in the BAG: you get the neighbourhood figures only.
- An address with several buildings (pand) uses the building that contains the address point.
- CBS figures lag behind: energy figures are about two years old, figures per house type often three. Many figures
  are secret in small neighbourhoods; the comparison then falls back to the neighbourhood average.
- The comparison needs at least 330 days of long-term statistics for the meter. The neighbourhood figure is for a
  calendar year, your own figure for the last 365 days, so weather differences are not corrected.
- The Wkpb register shows restrictions registered with the Kadaster, not every rule that applies to a plot: the
  rules of the municipal environmental plan (omgevingsplan) are not in it. A restriction on a neighbouring parcel is
  shown with its distance to the nearest edge of that parcel.
- The soil map has a scale of 1:50,000 and does not cover built-up areas, so the soil type is a general indication.
- 3DBAG heights come from the AHN point cloud of a given year (attribute `point_cloud_year`); recent changes to the
  roof are not in it.

## Troubleshooting

- **"Could not reach PDOK"** during setup: PDOK is down or your Home Assistant has no internet. Try again later.
- **"No address found":** try postcode and house number (`2801JG 1`), and add a house letter or addition if there is
  one.
- **A sensor is unknown:** CBS keeps the value secret or has not published it; check the `year` attributes.
- **Comparison is unknown:** see its `reason` attribute: `no_statistics` (the meter has no long-term statistics),
  `not_enough_history` (less than 330 days), `no_reference` (no neighbourhood figure), `entity_not_ready` (Home Assistant is still
  starting or the meter has not loaded yet; the comparison is redone as soon as it has), `entity_missing` (the meter
  was removed or disabled; a repair issue explains how to fix it).
- Diagnostics: **Settings → Devices & services → Home & Neighbourhood NL → ⋮ → Download diagnostics** (address and figures
  are redacted).

## Removal

Settings → Devices & services → Home & Neighbourhood NL → ⋮ → **Delete**. This also removes the cached data in `.storage`.
Then uninstall it in the Marketplace (or delete `custom_components/huis_en_buurt`) and restart Home Assistant.

## Languages

The integration (setup, options, entity names, errors and repairs) is available in **English, Dutch (Nederlands),
French (Français) and German (Deutsch)**. Home Assistant picks the language of your user profile; other languages fall
back to English.

Improvements and new languages are welcome. Copy `custom_components/huis_en_buurt/translations/en.json` to
`<language code>.json`, translate the values (keep the keys and placeholders such as `{entity_id}` unchanged) and open
a pull request. `tests/test_translations.py` checks that every language has exactly the keys and placeholders of
English. Please follow the Home Assistant terminology of your language (for example informal *du* in German, *vous* in
French).

### Nederlands

Home & Neighbourhood NL toont **feiten over je woning en je buurt** uit Nederlandse open data: bouwjaar, gebruiksoppervlakte,
gebruiksdoel en dakhoogtes van je adres (BAG, 3DBAG), en buurtcijfers van het CBS zoals inwoners, gemiddelde
WOZ-waarde, woningen met zonnepanelen en het gemiddelde gas- en stroomverbruik per woning en per woningtype. Sinds
0.3.0 ook de publiekrechtelijke beperkingen (Wkpb) op je perceel en binnen 250 m, en de bodemsoort (BRO Bodemkaart). Optioneel
vergelijkt de integratie lokaal je eigen verbruik (langetermijnstatistieken) met het buurtgemiddelde; je verbruik gaat
nergens naartoe. Installeren via **Instellingen → Marketplace** (of handmatig), daarna **Instellingen → Apparaten &
diensten → Integratie toevoegen → Home & Neighbourhood NL** en je adres zoeken. De integratie is beschikbaar in het Engels,
Nederlands, Frans en Duits; verbeteringen aan de vertalingen zijn welkom via een pull request.

## Development

```bash
python3.14 -m venv .venv && .venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest --cov
```

The test fixtures were recorded from the live services for a public building (Markt 1, Gouda: the old town hall)
with `scripts/record_fixtures.py`. CI runs hassfest, the Marketplace validation action (`hacs/action`, once the
repository is public), ruff, mypy `--strict` and pytest (including the translation check).

## Support this project

⭐ If this project is useful to you, please give it a star on GitHub. It helps other Home Assistant users find it,
and it keeps me motivated to keep improving it. Bug reports, ideas and pull requests are just as
welcome: open an issue or a discussion.

## Contributing

Bug reports, ideas, translations and pull requests are welcome. Please read the short
[contributing guide](https://github.com/the-cyberspace/.github/blob/main/CONTRIBUTING.md) first.

New ideas and extensions are always welcome. Open a
[feature request](https://github.com/the-cyberspace/home-and-neighbourhood-nl/issues/new?template=feature_request.yml) and describe what you would like to see.

This project builds on other open source projects and open data. You can find them in
[Why open source](https://the-cyberspace.github.io/open-koppelingen/en/open-source/).

## Licence

The code is [MIT](LICENSE). The open data keeps its own licence, see [Data and attribution](#data-sources-and-attribution).
