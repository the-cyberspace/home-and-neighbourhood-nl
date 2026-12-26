"""Small async client for the open data used by Home & Neighbourhood NL.

Only public, keyless open-data endpoints are used:

* PDOK Location API (address search, CC BY 4.0)
* BAG OGC API v2 via PDOK (address, verblijfsobject, pand; Public Domain Mark 1.0)
* CBS Wijken en Buurten via PDOK (neighbourhood key figures; CC BY 4.0)
* 3DBAG API (roof heights; CC BY 4.0), optional
* Kadaster WKPB via PDOK (public-law restrictions on parcels; CC BY 4.0)
* BRO Bodemkaart via PDOK (soil map, WMS GetFeatureInfo; CC0 1.0)

Nothing in this module logs an address or coordinates.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any
from urllib.parse import urlsplit

import aiohttp

PDOK: str = "https://api.pdok.nl"
LOCATION_SEARCH: str = f"{PDOK}/kadaster/location-api/v1/search"
BAG: str = f"{PDOK}/kadaster/bag/ogc/v2/collections"
KWB: str = PDOK + "/cbs/wijken-en-buurten-{year}/ogc/v1/collections/{collection}/items"
# 3DBAG moved its endpoints in release v20261215; "latest" follows new releases. The old
# /collections/... path redirects to a frozen archive of v20250903 for a migration period only.
DBAG: str = "https://api.3dbag.nl/latest/features/collections/pand/items/NL.IMBAG.Pand.{pand_id}"
WKPB: str = (
    PDOK + "/kadaster/brk-publiekrechtelijke-beperkingen-wkpb/ogc/v1/collections/"
    "{collection}/items"
)
WKPB_COLLECTIONS: tuple[str, ...] = ("pb_multipolygon", "pb_multilinestring")
SOIL_WMS: str = "https://service.pdok.nl/bzk/bro-bodemkaart/wms/v1_0"
PROJECT_URL: str = "https://github.com/the-cyberspace/home-and-neighbourhood-nl"

TIMEOUT = aiohttp.ClientTimeout(total=30)
MAX_SUGGESTIONS = 10
MAX_PANDEN = 5
# How many KWB editions (years) are tried, newest first. The newest editions are
# mostly empty at first; values are filled in over the following years.
KWB_YEARS = 5

# Public-law restrictions are looked up within this radius of the address.
RESTRICTION_RADIUS_M = 250
# One page per collection; a historic town centre can reach this.
RESTRICTION_LIMIT = 500
# How many of the nearest restrictions are listed in the attributes.
RESTRICTION_LIST = 10
METERS_PER_DEGREE_LAT = 111_320

# Soil groups, matched in this order against the texture and then the soil name.
SOIL_GROUPS: tuple[tuple[str, str], ...] = (
    ("veen", "peat"),
    ("klei", "clay"),
    ("zand", "sand"),
    ("leem", "loam"),
)

# CBS uses negative codes for "secret", "not available", etc.
CBS_MISSING = frozenset({-99995, -99996, -99997, -99998, -99999})

_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_BAG_ID = re.compile(r"^\d{16}$")

# Neighbourhood figures: our key -> CBS field
ENERGY_FIELDS: dict[str, str] = {
    "gas": "gemiddeld_aardgasverbruik",
    "electricity": "gemiddelde_elektriciteitslevering",
    "electricity_return": "gemiddelde_elektriciteitsteruglevering",
}
GAS_BY_TYPE: dict[str, str] = {
    "terraced": "gemiddeld_gasverbruik_tussenwoning",
    "corner": "gemiddeld_gasverbruik_hoekwoning",
    "semi_detached": "gemiddeld_gasverbruik_2_onder_1_kap_woning",
    "detached": "gemiddeld_gasverbruik_vrijstaande_woning",
    "apartment": "gemiddeld_gasverbruik_appartement",
}
ELECTRICITY_BY_TYPE: dict[str, str] = {
    "terraced": "gemiddeld_elektriciteitsverbruik_tussenwoning",
    "corner": "gemiddeld_elektriciteitsverbruik_hoekwoning",
    "semi_detached": "gem_elektriciteitsverbruik_2_onder_1_kap_woning",
    "detached": "gem_elektriciteitsverbruik_vrijstaande_woning",
    "apartment": "gemiddeld_elektriciteitsverbruik_appartement",
}
PROFILE_FIELDS: dict[str, str] = {
    "residents": "aantal_inwoners",
    "households": "aantal_huishoudens",
    "household_size": "gemiddelde_huishoudsgrootte",
    "dwellings": "woningvoorraad",
    "home_value": "gemiddelde_woningwaarde",
    "solar_share": "percentage_woningen_met_zonnestroom",
    "gas_free_share": "percentage_aardgasvrije_woningen",
    "owner_occupied_share": "percentage_koopwoningen",
    "density": "bevolkingsdichtheid_inwoners_per_km2",
}
ALL_FIELDS: dict[str, str] = {
    **ENERGY_FIELDS,
    **{f"gas_{k}": v for k, v in GAS_BY_TYPE.items()},
    **{f"electricity_{k}": v for k, v in ELECTRICITY_BY_TYPE.items()},
    **PROFILE_FIELDS,
}


class PdokError(Exception):
    """Base error."""


class PdokConnectionError(PdokError):
    """The service could not be reached or answered with a server error."""


class PdokNotFoundError(PdokError):
    """The requested object does not exist."""


class PdokDataError(PdokError):
    """The service answered with data we cannot use."""


@dataclass(frozen=True, slots=True)
class AddressSuggestion:
    """One result of the address search."""

    address_id: str
    label: str


@dataclass(frozen=True, slots=True)
class Address:
    """A resolved BAG address. Kept in the config entry, never logged."""

    address_id: str
    object_id: str
    object_type: str
    city: str
    latitude: float
    longitude: float


def cbs_value(value: Any) -> float | int | None:
    """Return a CBS value, or None for CBS 'missing/secret' codes."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value in CBS_MISSING:
        return None
    return value


def point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    """Return whether the point lies inside the ring (even-odd rule)."""
    inside = False
    count = len(ring)
    for i in range(count):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[i - 1][0], ring[i - 1][1]
        if (y1 > lat) != (y2 > lat):
            cross = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < cross:
                inside = not inside
    return inside


def _bbox(lat: float, lon: float) -> str:
    """Return a tiny bounding box (about 1 m) around a point."""
    d = 0.00001
    return f"{lon - d:.6f},{lat - d:.6f},{lon + d:.6f},{lat + d:.6f}"


def _uuid_from_href(href: str) -> str | None:
    """Last path segment of a PDOK item link, if it is a UUID."""
    tail = href.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]
    return tail if _UUID.match(tail) else None


def _bbox_around(lat: float, lon: float, meters: float) -> str:
    """Return a bounding box of about +/- meters around a point (lon/lat)."""
    dlat = meters / METERS_PER_DEGREE_LAT
    dlon = dlat / math.cos(math.radians(lat))
    return f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"


def _segment_distance(px: float, py: float, a: list[float], b: list[float]) -> float:
    """Distance from (px, py) to segment a-b, all in local metres."""
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    t = (
        0.0
        if length == 0
        else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
    )
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _parts(geometry: dict[str, Any]) -> tuple[list[Any], list[Any]] | None:
    """Split a geometry into its polygons and its lines (rings count as lines)."""
    kind = geometry.get("type")
    coords = geometry.get("coordinates")
    if not coords:
        return None
    if kind in ("Polygon", "MultiPolygon"):
        polygons = [coords] if kind == "Polygon" else coords
        return polygons, [ring for polygon in polygons for ring in polygon]
    if kind in ("LineString", "MultiLineString"):
        return [], [coords] if kind == "LineString" else coords
    return None


def _inside(lat: float, lon: float, polygons: list[Any]) -> bool:
    return any(
        polygon
        and point_in_ring(lon, lat, polygon[0])
        and not any(point_in_ring(lon, lat, hole) for hole in polygon[1:])
        for polygon in polygons
    )


def distance_to_geometry(
    lat: float, lon: float, geometry: dict[str, Any]
) -> int | None:
    """Metres from the point to a (multi)polygon or (multi)line; 0 when inside.

    Uses a local flat projection around the point, which is accurate to well
    under a metre over a few hundred metres.
    """
    parts = _parts(geometry)
    if parts is None:
        return None
    polygons, lines = parts
    if _inside(lat, lon, polygons):
        return 0
    kx = METERS_PER_DEGREE_LAT * math.cos(math.radians(lat))
    ky = METERS_PER_DEGREE_LAT
    best: float | None = None
    for line in lines:
        pts = [[(p[0] - lon) * kx, (p[1] - lat) * ky] for p in line if len(p) >= 2]
        if len(pts) == 1:
            pts.append(pts[0])
        for i in range(1, len(pts)):
            dist = _segment_distance(0.0, 0.0, pts[i - 1], pts[i])
            if best is None or dist < best:
                best = dist
    return None if best is None else round(best)


def soil_group(name: str, texture: str) -> str:
    """Map a BRO soil name to sand, clay, peat, loam or other."""
    for text in (texture.lower(), name.lower()):
        for needle, group in SOIL_GROUPS:
            if needle in text:
                return group
    return "other"


class HuisEnBuurtClient:
    """Async client. All requests share Home Assistant's aiohttp session."""

    def __init__(self, session: aiohttp.ClientSession, user_agent: str) -> None:
        """Initialise the client."""
        self._session = session
        # PDOK asks for a Referer to see where requests come from (no rate
        # limits): the project page, never anything personal.
        self._headers = {
            "User-Agent": user_agent,
            "Accept": "application/json",
            "Referer": PROJECT_URL,
        }

    async def _get(self, url: str, params: dict[str, str] | None = None) -> Any:
        """GET JSON. Raises PdokNotFoundError on 404."""
        try:
            async with self._session.get(
                url, params=params, headers=self._headers, timeout=TIMEOUT
            ) as resp:
                # Only the host goes into errors (and so into logs): paths
                # and query strings can contain object ids or coordinates.
                host = urlsplit(url).netloc
                if resp.status == 404:
                    raise PdokNotFoundError(f"HTTP 404 from {host}")
                if resp.status >= 400:
                    raise PdokConnectionError(f"HTTP {resp.status} from {host}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PdokConnectionError(type(err).__name__) from err
        except ValueError as err:
            raise PdokDataError("invalid JSON") from err

    # ----- address search ------------------------------------------------- #
    async def async_search(self, query: str) -> list[AddressSuggestion]:
        """Search addresses with the PDOK Location API."""
        data = await self._get(
            LOCATION_SEARCH,
            {
                "q": query[:200],
                "adres[version]": "1",
                "limit": str(MAX_SUGGESTIONS),
                "f": "json",
            },
        )
        out: list[AddressSuggestion] = []
        for feature in (data or {}).get("features", []):
            fid = str(feature.get("id", ""))
            label = (feature.get("properties") or {}).get("display_name")
            if _UUID.match(fid) and label:
                out.append(AddressSuggestion(fid, str(label)))
        return out

    async def async_get_address(self, address_id: str) -> Address:
        """Resolve a BAG address (from the search) to its addressable object."""
        if not _UUID.match(address_id):
            raise PdokDataError("invalid address id")
        data = await self._get(f"{BAG}/adres/items/{address_id}", {"f": "json"})
        props = data.get("properties") or {}
        coords = (data.get("geometry") or {}).get("coordinates") or []
        object_id = str(props.get("adresseerbaar_object_identificatie") or "")
        if not _BAG_ID.match(object_id) or len(coords) < 2:
            raise PdokDataError("address without addressable object")
        return Address(
            address_id=address_id,
            object_id=object_id,
            object_type=str(props.get("adresseerbaar_object_type") or ""),
            city=str(props.get("woonplaats_naam") or ""),
            latitude=float(coords[1]),
            longitude=float(coords[0]),
        )

    # ----- BAG building ---------------------------------------------------- #
    async def async_get_building(
        self, object_id: str, latitude: float, longitude: float
    ) -> dict[str, Any] | None:
        """Floor area and use of the verblijfsobject, build year of its pand.

        Returns None for addresses that are not a verblijfsobject (a houseboat
        berth or a caravan pitch has no building in the BAG).
        """
        if not _BAG_ID.match(object_id):
            raise PdokDataError("invalid object id")
        data = await self._get(
            f"{BAG}/verblijfsobject/items",
            {"f": "json", "identificatie": object_id},
        )
        features = data.get("features") or []
        if not features:
            return None
        vbo = features[0].get("properties") or {}
        pand_ids = [
            uid
            for href in (vbo.get("pand.href") or [])[:MAX_PANDEN]
            if (uid := _uuid_from_href(str(href)))
        ]
        panden: list[dict[str, Any]] = []
        for uid in pand_ids:
            try:
                panden.append(await self._get(f"{BAG}/pand/items/{uid}", {"f": "json"}))
            except PdokNotFoundError:
                continue
        main = None
        for pand in panden:
            geom = pand.get("geometry") or {}
            if (
                geom.get("type") == "Polygon"
                and geom.get("coordinates")
                and point_in_ring(longitude, latitude, geom["coordinates"][0])
            ):
                main = pand
                break
        if main is None and panden:
            main = panden[0]
        pprops = (main or {}).get("properties") or {}
        purposes = vbo.get("gebruiksdoel") or ""
        if isinstance(purposes, list):
            purposes = ", ".join(str(p) for p in purposes)
        pand_id = str(pprops.get("identificatie") or "")
        return {
            "floor_area": vbo.get("oppervlakte"),
            "intended_use": str(purposes) or None,
            "object_status": vbo.get("status"),
            "build_year": pprops.get("bouwjaar"),
            "pand_id": pand_id if _BAG_ID.match(pand_id) else None,
            "pand_status": pprops.get("status"),
            "pand_count": len(panden),
            "units_in_pand": pprops.get("aantal_verblijfsobjecten"),
        }

    # ----- 3DBAG roof ------------------------------------------------------ #
    async def async_get_roof(self, pand_id: str) -> dict[str, Any] | None:
        """Roof heights of one pand from the 3DBAG (heights above ground)."""
        if not _BAG_ID.match(pand_id):
            return None
        try:
            data = await self._get(DBAG.format(pand_id=pand_id))
        except PdokNotFoundError:
            return None
        objects = (data.get("feature") or {}).get("CityObjects") or {}
        attrs = (objects.get(f"NL.IMBAG.Pand.{pand_id}") or {}).get("attributes") or {}

        def height(name: str) -> Any:
            # Since 3DBAG v20261215 the NAP heights are b3_z_*; older releases used b3_h_*.
            val = attrs.get(f"b3_z_{name}")
            return val if val is not None else attrs.get(f"b3_h_{name}")

        ground = height("maaiveld")
        if not isinstance(ground, (int, float)):
            return None

        def above(name: str) -> float | None:
            val = height(name)
            return round(val - ground, 1) if isinstance(val, (int, float)) else None

        ridge = above("nok")
        ridge_source = "ridge"
        if ridge is None:
            # Flat roofs have no ridge; 3DBAG advises the 70th percentile there.
            ridge = above("dak_70p")
            ridge_source = "roof_70p"
        flat = attrs.get("b3_opp_dak_plat")
        slanted = attrs.get("b3_opp_dak_schuin")
        area = None
        if isinstance(flat, (int, float)) or isinstance(slanted, (int, float)):
            area = round((flat or 0) + (slanted or 0), 1)
        return {
            "ridge_height": ridge,
            "ridge_source": ridge_source,
            "roof_height_median": above("dak_50p"),
            "roof_area": area,
            "roof_area_flat": flat,
            "roof_area_slanted": slanted,
            "roof_type": attrs.get("b3_dak_type"),
            "floors": attrs.get("b3_bouwlagen"),
            "point_cloud": attrs.get("b3_pw_bron"),
            "point_cloud_year": attrs.get("b3_pw_datum"),
        }

    # ----- CBS Wijken en Buurten ------------------------------------------ #
    async def _kwb_item(
        self, year: int, collection: str, latitude: float, longitude: float
    ) -> dict[str, Any] | None:
        try:
            data = await self._get(
                KWB.format(year=year, collection=collection),
                {"f": "json", "limit": "1", "bbox": _bbox(latitude, longitude)},
            )
        except PdokNotFoundError:
            return None
        features = data.get("features") or []
        return (features[0].get("properties") or {}) if features else None

    async def async_get_neighbourhood(
        self, latitude: float, longitude: float, current_year: int
    ) -> dict[str, Any] | None:
        """Neighbourhood figures; per figure the newest edition that has a value."""
        values: dict[str, dict[str, Any]] = {}
        meta: dict[str, Any] = {}
        found_any = False
        for year in range(current_year, current_year - KWB_YEARS, -1):
            props = await self._kwb_item(year, "buurten", latitude, longitude)
            if props is None:
                continue
            found_any = True
            if not meta and props.get("buurtnaam"):
                meta = {
                    "name": props.get("buurtnaam"),
                    "code": props.get("buurtcode"),
                    "district_code": props.get("wijkcode"),
                    "municipality_name": props.get("gemeentenaam"),
                    "municipality_code": props.get("gemeentecode"),
                    "edition": year,
                }
            for key, field in ALL_FIELDS.items():
                if key in values:
                    continue
                if (val := cbs_value(props.get(field))) is not None:
                    values[key] = {"value": val, "year": year}
            if len(values) == len(ALL_FIELDS):
                break
        if not found_any:
            return None

        municipality: dict[str, Any] = {}
        energy_year = (values.get("gas") or values.get("electricity") or {}).get("year")
        if energy_year:
            props = await self._kwb_item(energy_year, "gemeenten", latitude, longitude)
            if props:
                municipality = {
                    "year": energy_year,
                    "gas": cbs_value(props.get(ENERGY_FIELDS["gas"])),
                    "electricity": cbs_value(props.get(ENERGY_FIELDS["electricity"])),
                }
        return {**meta, "values": values, "municipality": municipality}

    # ----- WKPB: public-law restrictions ------------------------------------ #
    async def async_get_restrictions(
        self, latitude: float, longitude: float
    ) -> dict[str, Any]:
        """Public-law restrictions (WKPB) at the address and within the radius.

        A restriction is registered on a cadastral parcel; its geometry is the
        parcel, so "at the address" means the address point lies inside it.
        """
        found: dict[str, dict[str, Any]] = {}
        truncated = False
        bbox = _bbox_around(latitude, longitude, RESTRICTION_RADIUS_M)
        for collection in WKPB_COLLECTIONS:
            try:
                data = await self._get(
                    WKPB.format(collection=collection),
                    {"f": "json", "limit": str(RESTRICTION_LIMIT), "bbox": bbox},
                )
            except PdokNotFoundError:
                continue
            features = data.get("features") or []
            truncated = truncated or len(features) >= RESTRICTION_LIMIT
            for feature in features:
                props = feature.get("properties") or {}
                if props.get("datum_beeindiging"):
                    continue
                dist = distance_to_geometry(
                    latitude, longitude, feature.get("geometry") or {}
                )
                if dist is None or dist > RESTRICTION_RADIUS_M:
                    continue
                rid = str(props.get("identificatie") or feature.get("id") or "")
                basis = str(props.get("grondslag_omschrijving") or "").strip()
                found[rid] = {
                    "id": rid,
                    "group": props.get("naam_groep") or props.get("code_groep"),
                    "legal_basis": basis[:160] or None,
                    "basis_code": props.get("grondslag_code"),
                    "distance": dist,
                    "since": str(props.get("datum_in_werking") or "")[:10] or None,
                    "authority": props.get("statutaire_naam_rechtspersoon"),
                    "monument_number": props.get("monumentnummer"),
                }
        items = sorted(
            found.values(), key=lambda x: (x["distance"], x["since"] or "", x["id"])
        )
        groups: dict[str, int] = {}
        for item in items:
            key = str(item["group"] or "")
            groups[key] = groups.get(key, 0) + 1
        return {
            "at_address": [x for x in items if x["distance"] == 0],
            "nearest": items[:RESTRICTION_LIST],
            "count": len(items),
            "groups": groups,
            "radius": RESTRICTION_RADIUS_M,
            "truncated": truncated,
        }

    # ----- BRO Bodemkaart: soil type ---------------------------------------- #
    async def async_get_soil(
        self, latitude: float, longitude: float
    ) -> dict[str, Any] | None:
        """Soil type at the point from the BRO soil map (WMS GetFeatureInfo).

        Built-up areas are not mapped; those return None.
        """
        dlat = 10 / METERS_PER_DEGREE_LAT
        dlon = dlat / math.cos(math.radians(latitude))
        data = await self._get(
            SOIL_WMS,
            {
                "SERVICE": "WMS",
                "VERSION": "1.3.0",
                "REQUEST": "GetFeatureInfo",
                "LAYERS": "soilarea",
                "QUERY_LAYERS": "soilarea",
                "STYLES": "",
                "CRS": "EPSG:4326",
                "BBOX": (
                    f"{latitude - dlat:.7f},{longitude - dlon:.7f},"
                    f"{latitude + dlat:.7f},{longitude + dlon:.7f}"
                ),
                "WIDTH": "21",
                "HEIGHT": "21",
                "I": "10",
                "J": "10",
                "INFO_FORMAT": "application/json",
            },
        )
        features = (data or {}).get("features") or []
        if not features:
            return None
        props = features[0].get("properties") or {}
        name = str(
            props.get("first_soilname") or props.get("normal_soilprofile_name") or ""
        )
        if not name:
            return None
        soil_type, _, texture = name.partition(";")
        return {
            "group": soil_group(soil_type, texture),
            "name": soil_type.strip(),
            "texture": texture.strip() or None,
            "code": props.get("first_soilcode") or props.get("soilcode"),
            "survey": props.get("maparea_collection") or None,
        }
