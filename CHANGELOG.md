# Changelog

## 0.1.0 (2026-12-13)

First version (private).

- Config flow: address search with the PDOK Location API and a list to choose from; reconfigure flow.
- Home: build year, floor area, intended use (BAG); ridge height, median roof height, roof area (3DBAG, optional).
- Neighbourhood: CBS Kerncijfers Wijken en Buurten (newest edition per figure), energy per home, per house type and
  for the municipality.
- Optional local comparison of your own gas and electricity use (long-term statistics) with the neighbourhood.
- Open data cached for 30 days in `.storage`; daily local update; back-off when PDOK is down.
- Diagnostics with redaction, repair issue for a removed meter, nl/en translations, icons, brand images.
