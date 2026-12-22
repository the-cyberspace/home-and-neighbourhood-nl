# Third-party notices

The MIT licence in [LICENSE](LICENSE) covers the code in this repository. The integration bundles **no third-party
libraries**; it only uses Home Assistant itself. At runtime it downloads open data directly from the services below.
That data is not part of this repository (except small test fixtures for a public building, see below) and keeps its
own licence.

## Data

| Data | Provider | Licence (checked 13-12-2026) | Credit shown |
|---|---|---|---|
| Address search (PDOK Location API) | Kadaster via PDOK | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (`license` link on https://api.pdok.nl/kadaster/location-api/v1) | Only used in the setup flow; credited in this file and the README |
| BAG: adres, verblijfsobject, pand (OGC API v2) | Kadaster via PDOK | [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/) (`license` link on https://api.pdok.nl/kadaster/bag/ogc/v2) | `attribution`: "Bron: Kadaster/PDOK (BAG)" |
| CBS Wijken en Buurten 2023–2026 (Kerncijfers) | CBS via PDOK | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (`license` link on https://api.pdok.nl/cbs/wijken-en-buurten-2024/ogc/v1 and the other editions); CBS: reuse allowed "mits CBS als bron wordt vermeld" (https://www.cbs.nl/nl-nl/over-ons/website/copyright) | `attribution`: "Bron: CBS, Kadaster/PDOK (CBS Wijken en Buurten, CC BY 4.0)" |
| 3DBAG (roof heights, roof area) | 3D geoinformation research group (TU Delft) and 3DGI | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), https://docs.3dbag.nl/en/copyright/ | `attribution`: "© 3DBAG by tudelft3d and 3DGI (CC BY 4.0)" |
| Publiekrechtelijke beperkingen Wkpb (OGC API) | Kadaster via PDOK | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (`license` link on https://api.pdok.nl/kadaster/brk-publiekrechtelijke-beperkingen-wkpb/ogc/v1, checked 22-12-2026) | `attribution`: "Bron: Kadaster/PDOK (Wkpb, publiekrechtelijke beperkingen, CC BY 4.0)" |
| BRO Bodemkaart (WMS GetFeatureInfo, layer `soilarea`) | BRO (TNO/WUR) via PDOK | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (`AccessConstraints` in the WMS capabilities, checked 22-12-2026) | `attribution`: "Bron: BRO Bodemkaart (TNO/WUR) via PDOK" |

**Changes to the data** (CC BY 4.0 §3(a)(1)(B)). The integration does not redistribute the data unchanged:

- BAG: of an address only the build year of the building that contains the address point, the floor area, intended
  use and status are kept.
- CBS: CBS codes for secret or missing values (−99995 … −99999) become *unknown*. For each figure the newest
  edition with a value is used, so figures of one neighbourhood can come from different years (each sensor shows its
  `year`). The average WOZ value is converted from thousands of euros to euros. The comparison sensors are derived
  figures: own use ÷ CBS average × 100. They are not CBS figures, and CBS does not endorse them.
- 3DBAG: heights are converted from NAP to "above ground level" (roof height minus `b3_h_maaiveld`) and rounded to
  0.1 m; for roofs without a ridge the 70th percentile roof height is used; flat and slanted roof areas are added up.

- Wkpb: only restrictions that have not ended are kept; per restriction the group, legal basis (shortened to 160
  characters), code, start date, authority and monument number, plus the distance from the address point to the
  restricted parcel (computed, rounded to 1 m). Geometries are not stored.

The data is provided "as is" by its licensors, without warranties; see the licences linked above.

**No endorsement.** This integration is an independent project. It is not made, endorsed or supported by CBS,
Kadaster, PDOK, BRO, TNO, WUR, TU Delft, 3DGI or the Home Assistant project. Their names are used only to credit the data.

## Test fixtures

`tests/fixtures/*.json` are responses of the services above for a public building (Markt 1, Gouda: the old town hall),
recorded on 13-12-2026 with `scripts/record_fixtures.py`. The KWB geometries were removed. The Wkpb fixtures
(22-12-2026) keep only the 12 restrictions nearest to that building, with coordinates rounded to 7 decimals. The soil
fixtures (22-12-2026) are for the same building (empty: built-up area) and for a point without an address in the
countryside (52.10 N, 5.80 E); their geometries were removed. Same licences and credits
as above: Bron: CBS, Kadaster/PDOK; © 3DBAG by tudelft3d and 3DGI.

## Brand images

`custom_components/huis_en_buurt/brand/*icon*.png` and their SVG sources in `assets/` were drawn for this project
(simple shapes) and are covered by the MIT licence.
