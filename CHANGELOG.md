# Changelog

## 0.3.2 (unreleased)

- 3DBAG changed its endpoints in release v20261215. The roof sensors now use
  `api.3dbag.nl/latest/features/...`; the old path only redirects to a frozen archive of release v20250903 for a
  migration period. The new release names the NAP heights `b3_z_*` instead of `b3_h_*`; both are read, so the roof
  sensors keep working before and after the switch.

## 0.3.1 (2026-12-24)

- New entities get English entity IDs in every language. Home Assistant derives entity IDs from the translated names,
  so a Dutch installation got IDs such as `sensor.gouda_woning_bouwjaar`; they are now the same as in English
  (`sensor.gouda_home_build_year`, `sensor.gouda_plot_soil_type`). Existing entities keep their entity IDs.

## 0.3.0 (2026-12-22)

- The repository is now called `home-and-neighbourhood-nl` and the integration shows as
  **Home & Neighbourhood NL**. The domain stays `huis_en_buurt`, so existing entries and entity IDs do not change.
- New device *<town> plot* with three sensors:
  - **Public restrictions on the parcel** and **Public restrictions nearby** (within 250 m) from the Kadaster
    register of public-law restrictions (Wkpb, PDOK OGC API): group, legal basis, authority, start date, monument
    number and distance. Refreshed once a week.
  - **Soil type** from the BRO soil map (PDOK WMS): an enum sensor `sand`, `clay`, `peat`, `loam`, `other`, with the
    soil name, texture and code as attributes. Refreshed once every 30 days; unknown in built-up areas.
- A failure of these extra sources never affects the other sensors; the previous values are kept and retried after
  6 hours. After an update from 0.2.x only the new data is downloaded.
- Requests send a `Referer` with the project page, as PDOK asks (PDOK, December 2026: no rate limits, Referer
  welcome).
- Translations (en/nl/de/fr), diagnostics (only counts and the soil group), tests and fixtures for the new sensors.

## 0.2.1 (2026-12-18)

- Documentation only (the integration itself only gets the new version number): the README has the downloads badge,
  like the other projects of the-cyberspace. This release makes the current README visible in the Marketplace.

## 0.2.0 (2026-12-14)

- Devices are named after the entry title (the town of the address), following the usual Home Assistant naming:
  *Gouda home* and *Gouda neighbourhood* instead of *Home* and *Neighbourhood*. New installations get meaningful entity
  IDs that are unique per entry, for example `sensor.gouda_home_build_year` instead of `sensor.home_build_year`.
- The neighbourhood name sensor is now called *Name* on the neighbourhood device (no more "Neighbourhood Neighbourhood
  name"); new entity ID `sensor.<town>_neighbourhood_name`.
- *Intended use* is an enum sensor with readable, translated states (en/nl/de/fr): `residential`, `assembly`,
  `detention`, `healthcare`, `industrial`, `office`, `lodging`, `education`, `sport`, `retail`, `other`, and `mixed`
  for addresses with more than one use. New attributes `uses` (all uses) and `bag_codes` (the raw BAG codes).
- **Upgrading:** the unique IDs did not change, so the entity registry keeps your entities, history and existing entity
  IDs; Home Assistant does not rename them. Only the displayed names change. Automations that compared *Intended use*
  with a raw BAG code (such as `woonfunctie`) must use the new state key or the `bag_codes` attribute. See "Upgrading
  from 0.1.x" in the README.
- Tests for the device names, kept entity IDs after an update, and the intended use states and translations.

- README: status and statistics badges, the main screenshot and a short "See it in action" gallery at the top.
  Documentation only.

## 0.1.4 (2026-12-13)

- New icon in a light and a dark variant (`brand/icon.png`, `icon@2x.png`, `dark_icon.png`, `dark_icon@2x.png`),
  part of one calm icon family for all projects of the-cyberspace. SVG sources in `assets/`, rendered with
  `scripts/render_icons.py`.
- README: the icon at the top (light or dark, following the colour scheme of the reader), My Home Assistant badges
  to open the repository in the Marketplace and to start the setup, and a new screenshot of the integration page.
- No functional changes.

## 0.1.3 (2026-12-13)

- Manifest: `categories` set (`energy`, `productivity_information`), so the Marketplace and the integrations page can
  group the integration. No functional changes.

## 0.1.2 (2026-12-13)

- Fix: no more false "meter not found" repair issues after a Home Assistant restart. While Home Assistant starts, or
  while a meter is in the entity registry but its integration has not loaded yet, the comparison waits (reason
  `entity_not_ready`) and is redone as soon as the meter has a state or Home Assistant has started. This uses the
  cached open data, so no extra requests are made. A repair issue is only raised after the start, when the meter is
  not in the entity registry (or is disabled there); it clears by itself when the meter comes back.
- Tests for a meter that is not loaded yet at startup, a meter that is really gone or disabled, and a meter that
  appears later.

## 0.1.1 (2026-12-13)

- Translations: French and German added; English and Dutch reviewed (clearer option descriptions, "end-of-terrace
  house", no abbreviations in sensor names). All four languages have the same keys and placeholders.
- Test `tests/test_translations.py` (runs in CI): missing or extra keys compared with English, equal placeholders,
  `strings.json` equal to `en.json`.
- README: supported languages, how to contribute translations, short Dutch section.

## 0.1.0 (2026-12-13)

First version (private).

- Config flow: address search with the PDOK Location API and a list to choose from; reconfigure flow.
- Home: build year, floor area, intended use (BAG); ridge height, median roof height, roof area (3DBAG, optional).
- Neighbourhood: CBS Kerncijfers Wijken en Buurten (newest edition per figure), energy per home, per house type and
  for the municipality.
- Optional local comparison of your own gas and electricity use (long-term statistics) with the neighbourhood.
- Open data cached for 30 days in `.storage`; daily local update; back-off when PDOK is down.
- Diagnostics with redaction, repair issue for a removed meter, nl/en translations, icons, brand images.
