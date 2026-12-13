# Data usage

Measured on 13-12-2026 with curl (`--compressed`, bytes on the wire) for the public demo address Markt 1, Gouda.

## Setup flow

| Request | Host | Bytes |
|---|---|---|
| Address search (`/kadaster/location-api/v1/search`, max 10 results) | api.pdok.nl | 1 156 |
| Chosen address (`/kadaster/bag/ogc/v2/collections/adres/items/{id}`) | api.pdok.nl | 699 |
| **Total** | 2 requests | **≈ 1.9 kB** |

Each extra search (a typo) costs one search request. The flow does not search while you type.

## Open-data refresh (at most once every 30 days)

| Request | Host | Bytes |
|---|---|---|
| Verblijfsobject by `identificatie` | api.pdok.nl | 827 |
| Pand (one per building of the address, max 5; usually 1) | api.pdok.nl | 816 |
| 3DBAG pand (only when the option is on) | api.3dbag.nl | 6 210 |
| KWB buurten 2026, 2025, 2024, 2023, 2022 (2022 = 404) | api.pdok.nl | 1 078 + 1 501 + 3 680 + 3 700 + 19 |
| KWB gemeenten (one edition, for the municipality average) | api.pdok.nl | 15 218 |
| **Total** | 9 requests (8 without 3DBAG) | **≈ 33 kB** (≈ 27 kB without 3DBAG) |

The KWB loop stops early when every figure has a value. The municipality item is the largest because it includes
the municipality outline; it is fetched once per refresh.

## Everything else

| Situation | Requests |
|---|---|
| Daily wake-up (comparison with own use) | 0 (local recorder query) |
| Home Assistant restart, reload of the entry | 0 (cache in `.storage`) |
| Options changed: house type or meters | 0 |
| Options changed: 3DBAG on/off, or address changed | one refresh |
| PDOK/3DBAG down | one refresh attempt per 6 hours at most, cached data stays in use |

## Scaled up

| Installations | Requests per day (average) | Data per day |
|---|---|---|
| 100 | ≈ 30 | ≈ 110 kB |
| 1 000 | ≈ 300 | ≈ 1.1 MB |
| 10 000 | ≈ 3 000 | ≈ 11 MB |

PDOK states that it serves millions of requests per day; this is negligible.
