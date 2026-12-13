"""Client edge cases."""

from __future__ import annotations

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.api import (
    HuisEnBuurtClient,
    PdokConnectionError,
    PdokDataError,
    cbs_value,
    point_in_ring,
)

from .conftest import BAG, DBAG_URL, LAT, LON, OBJECT_ID, PAND_ID, load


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
