# Compliance audit huis-en-buurt-nl — 13 December 2026

Licences, terms of use, data usage, code/IP, privacy, Marketplace and the Home Assistant guidelines.
Checked against version 0.1.0. All sources were consulted on **2026-12-13**. This is not legal advice, but a check
against the primary sources.

Legend: **OK** = compliant · **UNCERTAIN** = not confirmed in writing · **OPEN** = still to do · **n/a** = not
applicable.

## 0. Summary

| # | Topic | Verdict |
|---|---|---|
| 1 | Data licences and attribution | OK — PDM (BAG), CC BY 4.0 (CBS, Location API, 3DBAG); attribution per sensor, in the README and THIRD_PARTY_NOTICES |
| 2 | Terms of use of the services | OK · UNCERTAIN: PDOK and 3DBAG publish no fair-use limit; the question is already covered by the draft emails for sun-shadow-card |
| 3 | Data usage and load | OK — ≈ 33 kB / 9 requests per 30 days per installation; 0 on restart; 6-hour back-off on outages |
| 4 | Code licence and IP | OK — MIT, no bundled libraries, own brand icon |
| 5 | Privacy (GDPR) | OK — address not stored or logged, diagnostics redacted, own consumption stays local; 0 hits on owner data |
| 6 | Marketplace | OK as far as it can be checked while private — hacs.json, brand, releases; `hacs/action` only runs once the repo is public (OPEN) |
| 7 | HA guidelines (Integration Quality Scale) | OK — Bronze, Silver, Gold and Platinum according to `quality_scale.yaml`; hassfest 0 errors; sandbox test 0 errors |

## 1. Data licences

All endpoints (grep for `https://` in `custom_components/`): `api.pdok.nl` (Location API, BAG OGC API v2, CBS Wijken en
Buurten 2023–2026) and `api.3dbag.nl`. No other hosts, no telemetry.

| Source | Licence (primary source) | Requirement | Implementation |
|---|---|---|---|
| PDOK Location API | CC BY 4.0 — `license` link in https://api.pdok.nl/kadaster/location-api/v1?f=json | attribution + licence + changes | Only in the config flow (search); credited in the README and THIRD_PARTY_NOTICES — **OK** |
| BAG (address, residential object, building) | Public Domain Mark 1.0 — `license` link in https://api.pdok.nl/kadaster/bag/ogc/v2?f=json | none | Credited anyway: "Bron: Kadaster/PDOK (BAG)" — **OK** |
| CBS Wijken en Buurten 2023, 2024, 2025, 2026 | CC BY 4.0 — `license` link on every OGC landing page (checked for all four). CBS copyright page: reuse allowed "mits CBS als bron wordt vermeld" [provided CBS is credited as the source]; do not suggest that CBS endorses the derived work | CBS as source + licence + changes + no endorsement | `attribution` "Bron: CBS, Kadaster/PDOK (CBS Wijken en Buurten, CC BY 4.0)" on every neighbourhood sensor; README block "Bron: CBS, Kadaster/PDOK"; changes and "No endorsement" in THIRD_PARTY_NOTICES; comparison sensors explicitly labelled as derived figures, not CBS figures — **OK** |
| 3DBAG | CC BY 4.0 — https://docs.3dbag.nl/en/copyright/ ("give credit …, provide a link to this license, indicate if you made any changes"); API description api.3dbag.nl/api: `CC-BY-4.0` | credit "© 3DBAG by tudelft3d and 3DGI" + link + changes | `attribution` on the roof sensors; the README links the copyright page; changes (NAP → above ground level, rounding, 70th percentile for flat roofs, sum of roof surfaces) in THIRD_PARTY_NOTICES; can be turned off with the option — **OK** |

Test fixtures (`tests/fixtures/*.json`) are responses for a public building (Markt 1, Gouda, the old town hall),
without KWB geometry. Licence and source are in THIRD_PARTY_NOTICES §Test fixtures — **OK**.

The README image `docs/images/example-cards.png` shows CBS and 3DBAG values for that demo address; the attribution
is directly below the image — **OK**.

## 2. Terms of use

- **PDOK** (PDC for users, Oct. 2023): free of charge, no key. §5.2.1 asks for a referer for *websites*; this
  integration runs server-side and identifies itself with a descriptive User-Agent
  `HomeAssistant-HuisEnBuurtNL/<versie> (+https://github.com/the-cyberspace/home-and-neighbourhood-nl)`. No rate limit
  published. PDOK itself sends `Cache-Control: public, max-age=3600`; we cache for 30 days (no prohibition found).
  **UNCERTAIN:** no written confirmation of fair use for many installations. The same question is in the
  draft email to PDOK for sun-shadow-card (not sent).
- **3DBAG API**: no terms of use or limits published, contact info@3dbag.nl. One request per building per
  30 days. **UNCERTAIN** as above.
- **CBS**: data via PDOK; no separate API terms.

## 3. Data usage and load

Measured with curl (compressed) for the demo address; details in `docs/data-usage.md`.

| Situation | Requests | Data |
|---|---|---|
| Config flow (search + choose) | 2 | ≈ 1.9 kB |
| Refreshing open data (at most once per 30 days) | 9 (8 without 3DBAG) | ≈ 33 kB (≈ 27 kB) |
| Daily wake-up, restart, reload, options house type/meter | 0 | 0 |
| PDOK/3DBAG outage | at most 1 attempt per 6 hours, cache is kept | – |

The flow only searches after "Submit", not while typing. Tested (pytest `test_cache_survives_restart_and_outage`):
reload = 0 requests, daily runs = 0, outage → 1 INFO line, back-off, recovery → 1 INFO line.
Projection: 1,000 installations ≈ 300 requests/day, ≈ 1.1 MB/day. Negligible.

## 4. Code licence and IP

- MIT (`LICENSE`). No requirements beyond Home Assistant; no copied code. The point-in-polygon test is the
  standard even-odd rule, written from scratch.
- `scripts/record_fixtures.py` and the rest of the code are original work. Ideas and endpoints come from the owner's
  own homelab scripts (not published), rewritten as an async integration.
- Brand icons (`brand/icon.png`, `icon@2x.png`, `dark_icon.png`, `dark_icon@2x.png`; SVG sources in `assets/`) were drawn
  for this project (simple shapes), MIT.
- The names PDOK, Kadaster, CBS and 3DBAG are used descriptively only; "No endorsement" in THIRD_PARTY_NOTICES — **OK**.

## 5. Privacy (GDPR)

| Item | Implementation | Tested |
|---|---|---|
| Address only sent to PDOK | Search text → Location API; after that only BAG ids and a ±1 m bbox to PDOK, building id to 3DBAG | code review + sandbox |
| Address not stored | Config entry contains `address_id`, `object_id`, `object_type`, lat/lon; title = town | `test_full_flow` |
| Not logged | Error messages only contain the host (`HTTP 503 from api.pdok.nl`); no address/coordinates/ids in own log lines | `test_connection_errors`, `test_cache_survives_restart_and_outage`; sandbox log: 0 hits on street, coordinates, ids |
| Diagnostics | Title, unique_id, ids, coordinates, meters, own/reference consumption redacted; building and neighbourhood figures only as a list of keys + years | `test_diagnostics_redacted`; sandbox: 0 hits |
| Own consumption | Only from recorder statistics, never sent | code review |
| Cache | `.storage/huis_en_buurt.<entry>`; deleted when the entry is removed | `test_remove_entry_deletes_cache` |
| Owner data in the repo | `scripts/check_release.py --extra-words <local file, not in git>` with town, street, postcode, building id, parcel, coordinates (3 dec.), surname, domain, region name: **0 hits** in the work tree and all commits; commit author only `the-cyberspace` noreply | 2026-12-13 |

## 6. Marketplace

Sources: https://www.hacs.xyz/docs/publish/include/ and /integration/, https://contributors.home-assistant.io/marketplace/.

| Requirement | Status |
|---|---|
| Repo structure `custom_components/huis_en_buurt/` with `manifest.json` (domain, documentation, issue_tracker, codeowners, version) | OK — hassfest 0 errors |
| `hacs.json` with `name`, `homeassistant` 2026.12.0, `country: ["NL"]` | OK |
| Brand images | OK — own `brand/` folder; HA 2026.12.2 serves them via `/api/brands/integration/huis_en_buurt/icon.png` (sandbox: 200, also `dark_icon@2x` via fallback) and shows them in the UI |
| README with description, installation, image | OK |
| Licence (OSI) | OK — MIT |
| GitHub release | OK — v0.1.0 (private) |
| `hacs/action` without errors/ignores | **OPEN** — the action refuses private repos; the job is ready and runs as soon as the repo is public |
| Installation via the real Marketplace | **OPEN** — only possible once the repo is public (or with a linked GitHub account) |
| Default catalogue (`hacs/default`) | Not submitted (only after making it public + green action + new release) |

## 7. Home Assistant guidelines

Source: https://developers.home-assistant.io/docs/core/integration-quality-scale/ and `script/hassfest/quality_scale.py`
(dev, 2026-12-11). Full list with status per rule: `custom_components/huis_en_buurt/quality_scale.yaml`.

| Tier | Result |
|---|---|
| Bronze (20 rules) | All done or exempt (no actions/triggers/conditions/events) — config flow with search + selection list, 100 % flow coverage, unique id = BAG object, `runtime_data`, first refresh → `ConfigEntryNotReady`, no YAML |
| Silver | done — unload, `PARALLEL_UPDATES = 0`, log-when-unavailable (1× INFO on outage, 1× on recovery), test coverage **99 %**; reauth exempt (no key) |
| Gold | done — 2 service devices (Woning, Buurt), diagnostics, entity category, device classes, disabled by default (5 less-used sensors), entity/exception/icon translations (nl/en), reconfigure flow, repair issue (meter gone), docs sections; discovery/dynamic/stale devices exempt |
| Platinum | done — no external dependency, `async_get_clientsession`, `mypy --strict` 0 errors |

Other checks: `probatio` schemas (HA has replaced voluptuous), `OptionsFlowWithReload`, icons checked
against the MDI meta (1 error found and replaced: `home-currency-usd` → `currency-eur`), ruff clean.

### Sandbox test (LXC 107, clean HA 2026.12.2, container `buurt-ha`)

| Step | Result |
|---|---|
| `check_config` | OK |
| Config flow: nonsense address → `no_results`; "Markt 1 Gouda" → selection list (3); choose → entry "Gouda" | OK |
| Entities | 14 enabled (+5 disabled by default), values equal to the fixtures (construction year 1459, 1,311 m², ridge 21.9 m, neighbourhood Nieuwe Markt e.o.) |
| Options: terraced house + gas meter | +3 sensors; without statistics `reason: no_statistics` |
| 400 days of statistics imported (2 m³/day), reload | comparison 74 % (731 m³ / 990 m³, 365 days); 0 requests (cache) |
| Diagnostics | 0 hits on address, ids, coordinates, neighbourhood, meter |
| Brand icon in the UI and via `/api/brands` | OK |
| README example card (grid with 2 entities cards) | 0 error cards, 0 console errors |
| Log | 0 ERROR/WARNING from the integration (only the standard "custom integration not tested" message) |

## 8. Open before making the repo public

1. Owner approval ("make public?").
2. Repo public → `hacs/action` green → new release (v0.1.1) after that green run.
3. Installation via the real Marketplace in the sandbox (custom repository, update path).
4. Optional: answer from PDOK/3DBAG to the fair-use question.
