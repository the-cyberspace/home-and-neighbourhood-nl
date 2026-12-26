#!/usr/bin/env python3
"""Record test fixtures from the live open-data services (maintainers only).

Uses a PUBLIC demo address only: Markt 1, Gouda (the old town hall).
Never run this with a private address; the files end up in the repository.

    python3 scripts/record_fixtures.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import urllib.parse
import urllib.request

DEMO_QUERY = "Markt 1 Gouda"
OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
UA = {
    "User-Agent": "huis-en-buurt-nl-fixtures (+https://github.com/the-cyberspace/home-and-neighbourhood-nl)",
    "Referer": "https://github.com/the-cyberspace/home-and-neighbourhood-nl",
}
# A public point in the countryside (Veluwe, no address): the soil map does not
# cover built-up areas such as the Gouda town centre.
SOIL_DEMO = (52.10, 5.80)
# Keep the restriction fixture small: only the nearest ones around the demo.
KEEP_RESTRICTIONS = 12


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
        f"https://api.3dbag.nl/latest/features/collections/pand/items/NL.IMBAG.Pand.{pand_ids[0]}"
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
    record_restrictions(lat, lon)
    save("soil_demo.json", soil(lat, lon))
    save("soil_countryside.json", soil(*SOIL_DEMO))


def _vertices(coords: object) -> list[list[float]]:
    if isinstance(coords, list) and coords and isinstance(coords[0], (int, float)):
        return [coords]
    out: list[list[float]] = []
    for item in coords if isinstance(coords, list) else []:
        out.extend(_vertices(item))
    return out


def _round(coords: object) -> object:
    if isinstance(coords, list):
        return [_round(c) for c in coords]
    return round(coords, 7) if isinstance(coords, float) else coords


def record_restrictions(lat: float, lon: float) -> None:
    """WKPB around the demo, trimmed to the nearest few features."""
    dlat = 250 / 111320
    dlon = dlat / math.cos(math.radians(lat))
    bbox = f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"
    base = "https://api.pdok.nl/kadaster/brk-publiekrechtelijke-beperkingen-wkpb/ogc/v1/collections"
    for coll in ("pb_multipolygon", "pb_multilinestring"):
        _, data = get(
            f"{base}/{coll}/items", {"f": "json", "limit": "500", "bbox": bbox}
        )

        def near(feature: dict) -> float:
            pts = _vertices((feature.get("geometry") or {}).get("coordinates"))
            return min((math.hypot(p[0] - lon, p[1] - lat) for p in pts), default=9)

        features = sorted(data.get("features") or [], key=near)[:KEEP_RESTRICTIONS]
        for feature in features:
            feature["geometry"]["coordinates"] = _round(
                feature["geometry"]["coordinates"]
            )
            feature.pop("links", None)
        save(f"wkpb_{coll}.json", {"type": "FeatureCollection", "features": features})


def soil(lat: float, lon: float) -> object:
    """BRO soil map GetFeatureInfo; geometry dropped (not used)."""
    dlat = 10 / 111320
    dlon = dlat / math.cos(math.radians(lat))
    _, data = get(
        "https://service.pdok.nl/bzk/bro-bodemkaart/wms/v1_0",
        {
            "SERVICE": "WMS",
            "VERSION": "1.3.0",
            "REQUEST": "GetFeatureInfo",
            "LAYERS": "soilarea",
            "QUERY_LAYERS": "soilarea",
            "STYLES": "",
            "CRS": "EPSG:4326",
            "BBOX": f"{lat - dlat:.7f},{lon - dlon:.7f},{lat + dlat:.7f},{lon + dlon:.7f}",
            "WIDTH": "21",
            "HEIGHT": "21",
            "I": "10",
            "J": "10",
            "INFO_FORMAT": "application/json",
        },
    )
    for feature in data.get("features") or []:
        feature["geometry"] = None
    return data


if __name__ == "__main__":
    main()
