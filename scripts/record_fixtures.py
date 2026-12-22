#!/usr/bin/env python3
"""Record test fixtures from the live open-data services (maintainers only).

Uses a PUBLIC demo address only: Markt 1, Gouda (the old town hall).
Never run this with a private address; the files end up in the repository.

    python3 scripts/record_fixtures.py
"""

from __future__ import annotations

import json
from pathlib import Path
import urllib.parse
import urllib.request

DEMO_QUERY = "Markt 1 Gouda"
OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
UA = {
    "User-Agent": "huis-en-buurt-nl-fixtures (+https://github.com/the-cyberspace/home-and-neighbourhood-nl)"
}


def get(url: str, params: dict[str, str] | None = None) -> tuple[int, object]:
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as err:
        return err.code, None


def save(name: str, data: object) -> None:
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print("saved", name)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    _, search = get(
        "https://api.pdok.nl/kadaster/location-api/v1/search",
        {"q": DEMO_QUERY, "adres[version]": "1", "limit": "10", "f": "json"},
    )
    search = {"type": "FeatureCollection", "features": search["features"][:3]}
    save("search.json", search)
    address_id = search["features"][0]["id"]
    bag = "https://api.pdok.nl/kadaster/bag/ogc/v2/collections"
    _, adres = get(f"{bag}/adres/items/{address_id}", {"f": "json"})
    adres.pop("links", None)
    save("adres.json", adres)
    lon, lat = adres["geometry"]["coordinates"]
    _, vbo = get(
        f"{bag}/verblijfsobject/items",
        {
            "f": "json",
            "identificatie": adres["properties"]["adresseerbaar_object_identificatie"],
        },
    )
    vbo.pop("links", None)
    save("verblijfsobject.json", vbo)
    pand_ids = []
    for i, href in enumerate(vbo["features"][0]["properties"]["pand.href"][:5]):
        _, pand = get(href, {"f": "json"})
        pand.pop("links", None)
        save(f"pand_{i}.json", pand)
        pand_ids.append(pand["properties"]["identificatie"])
    _, dbag = get(
        f"https://api.3dbag.nl/collections/pand/items/NL.IMBAG.Pand.{pand_ids[0]}"
    )
    dbag.pop("links", None)
    save("3dbag.json", dbag)
    d = 0.00001
    bbox = f"{lon - d:.6f},{lat - d:.6f},{lon + d:.6f},{lat + d:.6f}"
    for year in range(2026, 2021, -1):
        for coll in ("buurten", "gemeenten"):
            status, kwb = get(
                f"https://api.pdok.nl/cbs/wijken-en-buurten-{year}/ogc/v1/collections/{coll}/items",
                {"f": "json", "limit": "1", "bbox": bbox},
            )
            if status != 200:
                print(year, coll, status)
                continue
            for feature in kwb.get("features", []):
                feature["geometry"] = None  # not used; keeps the fixtures small
            kwb.pop("links", None)
            save(f"kwb_{year}_{coll}.json", kwb)


if __name__ == "__main__":
    main()
