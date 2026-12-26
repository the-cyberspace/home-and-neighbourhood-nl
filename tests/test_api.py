"""Client edge cases."""

from __future__ import annotations

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.api import (
    PROJECT_URL,
    HuisEnBuurtClient,
    PdokConnectionError,
    PdokDataError,
    cbs_value,
    distance_to_geometry,
    point_in_ring,
    soil_group,
)

from .conftest import (
    BAG,
    DBAG_URL,
    LAT,
    LON,
    OBJECT_ID,
    PAND_ID,
    SOIL_URL,
    WKPB_URL,
    load,
)


@pytest.fixture
async def client(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> HuisEnBuurtClient:
    """A client on the mocked session."""
    return HuisEnBuurtClient(async_get_clientsession(hass), "test")


def test_cbs_value() -> None:
    """CBS 'secret' codes and non-numbers become None."""
    assert cbs_value(-99997) is None
    assert cbs_value(-99995) is None
    assert cbs_value(None) is None
    assert cbs_value(True) is None
    assert cbs_value("12") is None
    assert cbs_value(0) == 0
    assert cbs_value(1.5) == 1.5


def test_point_in_ring() -> None:
    """Even-odd rule on a square."""
    ring = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]
    assert point_in_ring(0.5, 0.5, ring)
    assert not point_in_ring(1.5, 0.5, ring)


async def test_invalid_ids(client: HuisEnBuurtClient) -> None:
    """Ids are validated before they are put in a URL."""
    with pytest.raises(PdokDataError):
        await client.async_get_address("../../etc")
    with pytest.raises(PdokDataError):
        await client.async_get_building("12/34", LAT, LON)
    assert await client.async_get_roof("x") is None


async def test_connection_errors(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Timeouts, client errors and bad JSON map to our errors, host only."""
    aioclient_mock.get(f"{BAG}/verblijfsobject/items", exc=aiohttp.ClientError())
    with pytest.raises(PdokConnectionError):
        await client.async_get_building(OBJECT_ID, LAT, LON)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BAG}/verblijfsobject/items", text="<html>")
    with pytest.raises(PdokDataError):
        await client.async_get_building(OBJECT_ID, LAT, LON)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BAG}/verblijfsobject/items", status=500)
    with pytest.raises(PdokConnectionError) as err:
        await client.async_get_building(OBJECT_ID, LAT, LON)
    assert str(err.value) == "HTTP 500 from api.pdok.nl"


async def test_no_verblijfsobject(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Berths and pitches have no building: None."""
    aioclient_mock.get(f"{BAG}/verblijfsobject/items", json={"features": []})
    assert await client.async_get_building(OBJECT_ID, LAT, LON) is None


async def test_building_pand_fallbacks(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Missing pand → skipped; point outside all panden → first pand."""
    vbo = load("verblijfsobject.json")
    props = vbo["features"][0]["properties"]
    pand = load("pand_0.json")
    gone = "00000000-0000-0000-0000-000000000000"
    props["pand.href"] = [
        f"{BAG}/pand/items/{gone}",
        f"{BAG}/pand/items/{pand['id']}",
        "bad",
    ]
    props["gebruiksdoel"] = ["woonfunctie", "kantoorfunctie"]
    aioclient_mock.get(f"{BAG}/verblijfsobject/items", json=vbo)
    aioclient_mock.get(f"{BAG}/pand/items/{gone}", status=404)
    aioclient_mock.get(f"{BAG}/pand/items/{pand['id']}", json=pand)
    building = await client.async_get_building(OBJECT_ID, 0.0, 0.0)
    assert building is not None
    assert building["pand_count"] == 1
    assert building["build_year"] == 1459
    assert building["intended_use"] == "woonfunctie, kantoorfunctie"


async def test_roof_variants(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Flat roofs use the 70th percentile; unknown pand → None."""
    data = load("3dbag.json")
    attrs = data["feature"]["CityObjects"][f"NL.IMBAG.Pand.{PAND_ID}"]["attributes"]
    attrs["b3_h_nok"] = None
    attrs["b3_opp_dak_schuin"] = None
    aioclient_mock.get(DBAG_URL.format(pand_id=PAND_ID), json=data)
    roof = await client.async_get_roof(PAND_ID)
    assert roof is not None
    assert roof["ridge_source"] == "roof_70p"
    assert roof["roof_area"] == round(attrs["b3_opp_dak_plat"], 1)

    aioclient_mock.clear_requests()
    attrs["b3_h_maaiveld"] = None
    aioclient_mock.get(DBAG_URL.format(pand_id=PAND_ID), json=data)
    assert await client.async_get_roof(PAND_ID) is None

    aioclient_mock.clear_requests()
    aioclient_mock.get(DBAG_URL.format(pand_id=PAND_ID), status=404)
    assert await client.async_get_roof(PAND_ID) is None


async def test_roof_new_attribute_names(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """3DBAG v20261215 renamed the NAP heights from b3_h_* to b3_z_*; both work."""
    data = load("3dbag.json")
    attrs = data["feature"]["CityObjects"][f"NL.IMBAG.Pand.{PAND_ID}"]["attributes"]
    old = {k: attrs.pop(k) for k in [k for k in attrs if k.startswith("b3_h_")]}
    attrs.update({"b3_z_" + k[5:]: v for k, v in old.items()})
    aioclient_mock.get(DBAG_URL.format(pand_id=PAND_ID), json=data)
    roof = await client.async_get_roof(PAND_ID)
    assert roof is not None
    assert roof["ridge_source"] == "ridge"
    assert roof["ridge_height"] == round(old["b3_h_nok"] - old["b3_h_maaiveld"], 1)
    assert roof["roof_height_median"] == round(
        old["b3_h_dak_50p"] - old["b3_h_maaiveld"], 1
    )


async def test_neighbourhood_outside_nl(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """No edition answers → None; empty editions are skipped."""
    for year in range(2026, 2021, -1):
        aioclient_mock.get(
            f"https://api.pdok.nl/cbs/wijken-en-buurten-{year}/ogc/v1/collections/buurten/items",
            status=404 if year % 2 else 200,
            json={"features": []},
        )
    assert await client.async_get_neighbourhood(LAT, LON, 2026) is None


def test_distance_to_geometry() -> None:
    """Inside a polygon is 0; holes, lines and odd geometries are handled."""
    # A square of about 111 m x 69 m around (52.0, 5.0) with a hole in the middle.
    outer = [[4.999, 51.9995], [5.001, 51.9995], [5.001, 52.0005], [4.999, 52.0005]]
    hole = [[4.9999, 51.9999], [5.0001, 51.9999], [5.0001, 52.0001], [4.9999, 52.0001]]
    poly = {"type": "Polygon", "coordinates": [outer]}
    assert distance_to_geometry(52.0, 5.0, poly) == 0
    holed = {"type": "MultiPolygon", "coordinates": [[outer, hole]]}
    # In the hole: about 7 m to the hole's edge (0.0001 degree of longitude).
    assert distance_to_geometry(52.0, 5.0, holed) == 7
    # 0.001 degree north of the square: about 111 m.
    assert distance_to_geometry(52.0015, 5.0, poly) == 111
    line = {"type": "LineString", "coordinates": [[4.99, 52.001], [5.01, 52.001]]}
    assert distance_to_geometry(52.0, 5.0, line) == 111
    multi = {
        "type": "MultiLineString",
        "coordinates": [[[5.0, 52.002]], [[4.99, 52.001], [5.01, 52.001]]],
    }
    assert distance_to_geometry(52.0, 5.0, multi) == 111
    assert (
        distance_to_geometry(52.0, 5.0, {"type": "Point", "coordinates": [5, 52]})
        is None
    )
    assert distance_to_geometry(52.0, 5.0, {"type": "Polygon"}) is None
    assert (
        distance_to_geometry(52.0, 5.0, {"type": "LineString", "coordinates": [[]]})
        is None
    )


def test_soil_group() -> None:
    """Texture first, then the soil name; unknown soils are 'other'."""
    assert soil_group("Duinvaaggronden", "leemarm en zwak lemig fijn zand") == "sand"
    assert soil_group("Poldervaaggronden", "zware klei") == "clay"
    assert soil_group("Koopveengronden", "") == "peat"
    assert soil_group("Leekeerdgronden", "zwak zandige leem") == "sand"
    assert soil_group("Brikgronden", "leem") == "loam"
    assert soil_group("Moerige gronden", "") == "other"


async def test_restrictions(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Ended, far-away and duplicate restrictions are left out; 404 is skipped."""
    near = load("wkpb_pb_multipolygon.json")["features"][0]
    ended = {
        **near,
        "properties": {
            **near["properties"],
            "identificatie": "x1",
            "datum_beeindiging": "2020-01-01",
        },
    }
    far = {
        "type": "Feature",
        "properties": {"identificatie": "x2", "naam_groep": "Gemeentewet"},
        "geometry": {
            "type": "LineString",
            "coordinates": [[LON + 0.01, LAT], [LON + 0.02, LAT]],
        },
    }
    line = {
        "type": "Feature",
        "id": "line-1",
        "properties": {"code_groep": "OW"},
        "geometry": {
            "type": "MultiLineString",
            "coordinates": [[[LON - 0.001, LAT], [LON - 0.001, LAT + 0.001]]],
        },
    }
    aioclient_mock.get(
        WKPB_URL.format(collection="pb_multipolygon"),
        json={"features": [near, near, ended, far]},
    )
    aioclient_mock.get(
        WKPB_URL.format(collection="pb_multilinestring"), json={"features": [line]}
    )
    data = await client.async_get_restrictions(LAT, LON)
    assert data["count"] == 2
    assert [x["distance"] for x in data["nearest"]] == [0, 69]
    assert data["at_address"][0]["group"] == "Erfgoedwet"
    assert data["nearest"][1]["group"] == "OW"
    assert data["nearest"][1]["id"] == "line-1"
    assert data["groups"] == {"Erfgoedwet": 1, "OW": 1}
    assert data["truncated"] is False
    # PDOK asks for a Referer; it is the project page.
    assert aioclient_mock.mock_calls[0][3]["Referer"] == PROJECT_URL

    aioclient_mock.clear_requests()
    aioclient_mock.get(WKPB_URL.format(collection="pb_multipolygon"), status=404)
    aioclient_mock.get(
        WKPB_URL.format(collection="pb_multilinestring"),
        json={"features": [line] * 500},
    )
    data = await client.async_get_restrictions(LAT, LON)
    assert data["count"] == 1
    assert data["at_address"] == []
    assert data["truncated"] is True


async def test_soil(
    client: HuisEnBuurtClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Soil from the BRO soil map; built-up areas and nameless areas give None."""
    aioclient_mock.get(SOIL_URL, json=load("soil_countryside.json"))
    soil = await client.async_get_soil(52.1, 5.8)
    assert soil == {
        "group": "sand",
        "name": "Duinvaaggronden",
        "texture": "leemarm en zwak lemig fijn zand",
        "code": "Zd21",
        "survey": "Eerste opname met uitgebreide veldverkenning",
    }
    aioclient_mock.clear_requests()
    aioclient_mock.get(SOIL_URL, json=load("soil_demo.json"))
    assert await client.async_get_soil(LAT, LON) is None
    aioclient_mock.clear_requests()
    aioclient_mock.get(SOIL_URL, json={"features": [{"properties": {}}]})
    assert await client.async_get_soil(LAT, LON) is None
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        SOIL_URL,
        json={
            "features": [
                {
                    "properties": {
                        "normal_soilprofile_name": "Moerige gronden",
                        "soilcode": "W",
                    }
                }
            ]
        },
    )
    soil = await client.async_get_soil(LAT, LON)
    assert soil is not None
    assert soil["group"] == "other"
    assert soil["texture"] is None
    assert soil["code"] == "W"
    assert soil["survey"] is None
