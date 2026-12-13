# Compliance-audit huis-en-buurt-nl — 13 december 2026

Licenties, gebruiksvoorwaarden, dataverbruik, code/IP, privacy, Marketplace en de Home Assistant-richtlijnen.
Gecontroleerd tegen versie 0.1.0. Alle bronnen zijn geraadpleegd op **13-12-2026**. Dit is geen juridisch advies,
maar een controle tegen de primaire bronnen.

Legenda: **OK** = voldoet · **ONZEKER** = niet schriftelijk bevestigd · **OPEN** = nog te doen · **n.v.t.** = niet van
toepassing.

## 0. Samenvatting

| # | Onderwerp | Oordeel |
|---|---|---|
| 1 | Datalicenties en naamsvermelding | OK — PDM (BAG), CC BY 4.0 (CBS, Location API, 3DBAG); attributie per sensor, in README en THIRD_PARTY_NOTICES |
| 2 | Gebruiksvoorwaarden diensten | OK · ONZEKER: PDOK en 3DBAG publiceren geen fair-use-grens; vraag loopt al via de concept-mails van sun-shadow-card |
| 3 | Dataverbruik en belasting | OK — ≈ 33 kB / 9 requests per 30 dagen per installatie; 0 bij herstart; back-off 6 uur bij storing |
| 4 | Code-licentie en IP | OK — MIT, geen meegeleverde libraries, eigen brand-icoon |
| 5 | Privacy (AVG) | OK — adres niet opgeslagen of gelogd, diagnostics geredigeerd, eigen verbruik blijft lokaal; 0 treffers op eigenaarsgegevens |
| 6 | Marketplace | OK voor zover privé te toetsen — hacs.json, brand, releases; `hacs/action` draait pas als de repo openbaar is (OPEN) |
| 7 | HA-richtlijnen (Integration Quality Scale) | OK — Bronze, Silver, Gold en Platinum volgens `quality_scale.yaml`; hassfest 0 fouten; sandbox-test 0 fouten |

## 1. Datalicenties

Alle endpoints (grep op `https://` in `custom_components/`): `api.pdok.nl` (Location API, BAG OGC API v2, CBS Wijken en
Buurten 2023–2026) en `api.3dbag.nl`. Geen andere hosts, geen telemetrie.

| Bron | Licentie (primaire bron) | Eis | Invulling |
|---|---|---|---|
| PDOK Location API | CC BY 4.0 — `license`-link in https://api.pdok.nl/kadaster/location-api/v1?f=json | naamsvermelding + licentie + bewerkingen | Alleen in de config flow (zoeken); vermeld in README en THIRD_PARTY_NOTICES — **OK** |
| BAG (adres, verblijfsobject, pand) | Public Domain Mark 1.0 — `license`-link in https://api.pdok.nl/kadaster/bag/ogc/v2?f=json | geen | Toch vermeld: "Bron: Kadaster/PDOK (BAG)" — **OK** |
| CBS Wijken en Buurten 2023, 2024, 2025, 2026 | CC BY 4.0 — `license`-link op elke OGC-landingspagina (gecontroleerd voor alle vier). CBS-copyrightpagina: hergebruik toegestaan "mits CBS als bron wordt vermeld"; geen indruk wekken dat CBS het afgeleide werk onderschrijft | bron CBS + licentie + bewerkingen + geen endorsement | `attribution` "Bron: CBS, Kadaster/PDOK (CBS Wijken en Buurten, CC BY 4.0)" op elke buurtsensor; README-blok "Bron: CBS, Kadaster/PDOK"; bewerkingen en "No endorsement" in THIRD_PARTY_NOTICES; vergelijkingssensoren expliciet als afgeleide cijfers, geen CBS-cijfers — **OK** |
| 3DBAG | CC BY 4.0 — https://docs.3dbag.nl/en/copyright/ ("give credit …, provide a link to this license, indicate if you made any changes"); API-beschrijving api.3dbag.nl/api: `CC-BY-4.0` | credit "© 3DBAG by tudelft3d and 3DGI" + link + bewerkingen | `attribution` op de dak-sensoren; README linkt de copyrightpagina; bewerkingen (NAP → boven maaiveld, afronding, 70e percentiel bij platte daken, som dakvlakken) in THIRD_PARTY_NOTICES; uit te zetten met de optie — **OK** |

Testfixtures (`tests/fixtures/*.json`) zijn antwoorden voor een openbaar gebouw (Markt 1, Gouda, het oude stadhuis),
zonder KWB-geometrie. Licentie en bron staan in THIRD_PARTY_NOTICES §Test fixtures — **OK**.

De README-afbeelding `docs/images/example-cards.png` toont CBS- en 3DBAG-waarden van dat demo-adres; de bronvermelding
staat direct onder de afbeelding — **OK**.

## 2. Gebruiksvoorwaarden

- **PDOK** (PDC afnemers okt. 2023): kosteloos, geen sleutel. §5.2.1 vraagt een referer voor *websites*; deze
  integratie draait server-side en identificeert zich met een beschrijvende User-Agent
  `HomeAssistant-HuisEnBuurtNL/<versie> (+https://github.com/the-cyberspace/huis-en-buurt-nl)`. Geen rate limit
  gepubliceerd. PDOK stuurt zelf `Cache-Control: public, max-age=3600`; wij cachen 30 dagen (geen verbod gevonden).
  **ONZEKER:** geen schriftelijke bevestiging van fair use voor veel installaties. Dezelfde vraag staat in de
  concept-mail aan PDOK voor sun-shadow-card (niet verzonden).
- **3DBAG API**: geen gebruiksvoorwaarden of limieten gepubliceerd, contact info@3dbag.nl. Eén request per pand per
  30 dagen. **ONZEKER** als hierboven.
- **CBS**: data via PDOK; geen aparte API-voorwaarden.

## 3. Dataverbruik en belasting

Gemeten met curl (gecomprimeerd) voor het demo-adres; details in `docs/data-usage.md`.

| Situatie | Requests | Data |
|---|---|---|
| Config flow (zoeken + kiezen) | 2 | ≈ 1,9 kB |
| Verversen open data (max. eens per 30 dagen) | 9 (8 zonder 3DBAG) | ≈ 33 kB (≈ 27 kB) |
| Dagelijkse wake-up, herstart, herladen, opties woningtype/meter | 0 | 0 |
| Storing PDOK/3DBAG | max. 1 poging per 6 uur, cache blijft | – |

De flow zoekt pas na "Verzenden", niet tijdens het typen. Getest (pytest `test_cache_survives_restart_and_outage`):
herladen = 0 requests, dagelijkse runs = 0, storing → 1 INFO-regel, back-off, herstel → 1 INFO-regel.
Doorrekening: 1.000 installaties ≈ 300 requests/dag, ≈ 1,1 MB/dag. Verwaarloosbaar.

## 4. Code-licentie en IP

- MIT (`LICENSE`). Geen requirements buiten Home Assistant; geen gekopieerde code. De punt-in-polygoon-test is de
  standaard even-oneven-regel, zelf geschreven.
- `scripts/record_fixtures.py` en de rest van de code zijn eigen werk. Ideeën en endpoints komen uit de eigen
  homelab-scripts van de eigenaar (niet gepubliceerd), herschreven als async integratie.
- Brand-iconen (`brand/icon.png`, `icon@2x.png`) zijn voor dit project getekend (eenvoudige vormen), MIT.
- Namen PDOK, Kadaster, CBS, 3DBAG alleen beschrijvend; "No endorsement" in THIRD_PARTY_NOTICES — **OK**.

## 5. Privacy (AVG)

| Punt | Invulling | Getest |
|---|---|---|
| Adres alleen naar PDOK | Zoektekst → Location API; daarna alleen BAG-ids en een bbox van ±1 m naar PDOK, pand-id naar 3DBAG | code-review + sandbox |
| Adres niet opgeslagen | Config entry bevat `address_id`, `object_id`, `object_type`, lat/lon; titel = woonplaats | `test_full_flow` |
| Niet gelogd | Foutmeldingen bevatten alleen de host (`HTTP 503 from api.pdok.nl`); geen adres/coördinaten/ids in eigen logregels | `test_connection_errors`, `test_cache_survives_restart_and_outage`; sandbox-log: 0 treffers op straat, coördinaten, ids |
| Diagnostics | Titel, unique_id, ids, coördinaten, meters, eigen/referentieverbruik geredigeerd; gebouw- en buurtcijfers alleen als lijst van sleutels + jaren | `test_diagnostics_redacted`; sandbox: 0 treffers |
| Eigen verbruik | Alleen uit recorder-statistieken, nooit verstuurd | code-review |
| Cache | `.storage/huis_en_buurt.<entry>`; verwijderd bij het verwijderen van de entry | `test_remove_entry_deletes_cache` |
| Gegevens eigenaar in repo | `scripts/check_release.py --extra-words <lokaal bestand, niet in git>` met woonplaats, straat, postcode, pand-id, perceel, coördinaten (3 dec.), achternaam, domein, regionaam: **0 treffers** in de werkboom en alle commits; commitauteur alleen `the-cyberspace` noreply | 13-12-2026 |

## 6. Marketplace

Bronnen: https://www.hacs.xyz/docs/publish/include/ en /integration/, https://contributors.home-assistant.io/marketplace/.

| Eis | Status |
|---|---|
| Repo-structuur `custom_components/huis_en_buurt/` met `manifest.json` (domain, documentation, issue_tracker, codeowners, version) | OK — hassfest 0 fouten |
| `hacs.json` met `name`, `homeassistant` 2026.12.0, `country: ["NL"]` | OK |
| Brand-afbeeldingen | OK — eigen `brand/` map; HA 2026.12.2 serveert ze via `/api/brands/integration/huis_en_buurt/icon.png` (sandbox: 200, ook `dark_icon@2x` via fallback) en toont ze in de UI |
| README met beschrijving, installatie, afbeelding | OK |
| Licentie (OSI) | OK — MIT |
| GitHub-release | OK — v0.1.0 (privé) |
| `hacs/action` zonder fouten/ignores | **OPEN** — de action weigert privé-repo's; de job staat klaar en draait zodra de repo openbaar is |
| Installatie via de echte Marketplace | **OPEN** — kan pas als de repo openbaar is (of met een gekoppeld GitHub-account) |
| Standaardcatalogus (`hacs/default`) | Niet ingediend (pas na openbaar maken + groene action + nieuwe release) |

## 7. Home Assistant-richtlijnen

Bron: https://developers.home-assistant.io/docs/core/integration-quality-scale/ en `script/hassfest/quality_scale.py`
(dev, 11-12-2026). Volledige lijst met status per regel: `custom_components/huis_en_buurt/quality_scale.yaml`.

| Niveau | Resultaat |
|---|---|
| Bronze (20 regels) | Alles done of exempt (geen acties/triggers/condities/events) — config flow met zoeken + keuzelijst, 100 % flow-coverage, unique id = BAG-object, `runtime_data`, first refresh → `ConfigEntryNotReady`, geen YAML |
| Silver | done — unload, `PARALLEL_UPDATES = 0`, log-when-unavailable (1× INFO bij storing, 1× bij herstel), test-coverage **99 %**; reauth exempt (geen sleutel) |
| Gold | done — 2 service-devices (Woning, Buurt), diagnostics, entity-categorie, device classes, standaard uit (5 minder gebruikte sensoren), entity-/exception-/icon-vertalingen (nl/en), reconfigure-flow, repair issue (meter verdwenen), docs-secties; discovery/dynamic/stale devices exempt |
| Platinum | done — geen externe dependency, `async_get_clientsession`, `mypy --strict` 0 fouten |

Overige controles: `probatio`-schema's (HA heeft voluptuous vervangen), `OptionsFlowWithReload`, iconen gecontroleerd
tegen de MDI-meta (1 fout gevonden en vervangen: `home-currency-usd` → `currency-eur`), ruff schoon.

### Sandbox-test (LXC 107, schone HA 2026.12.2, container `buurt-ha`)

| Stap | Resultaat |
|---|---|
| `check_config` | OK |
| Config flow: onzin-adres → `no_results`; "Markt 1 Gouda" → keuzelijst (3); kiezen → entry "Gouda" | OK |
| Entiteiten | 14 actief (+5 standaard uit), waarden gelijk aan de fixtures (bouwjaar 1459, 1.311 m², nok 21,9 m, buurt Nieuwe Markt e.o.) |
| Opties: tussenwoning + gasmeter | +3 sensoren; zonder statistieken `reason: no_statistics` |
| 400 dagen statistiek geïmporteerd (2 m³/dag), herladen | vergelijking 74 % (731 m³ / 990 m³, 365 dagen); 0 requests (cache) |
| Diagnostics | 0 treffers op adres, ids, coördinaten, buurt, meter |
| Brand-icoon in de UI en via `/api/brands` | OK |
| README-voorbeeldkaart (grid met 2 entities-kaarten) | 0 foutkaarten, 0 console-fouten |
| Log | 0 ERROR/WARNING van de integratie (alleen de standaardmelding "custom integration not tested") |

## 8. Openstaand vóór openbaar maken

1. Eigenaar akkoord ("openbaar maken?").
2. Repo openbaar → `hacs/action` groen → nieuwe release (v0.1.1) na die groene run.
3. Installatie via de echte Marketplace in de sandbox (custom repository, update-pad).
4. Optioneel: antwoord van PDOK/3DBAG op de fair-use-vraag.
