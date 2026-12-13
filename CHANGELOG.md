# Changelog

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
