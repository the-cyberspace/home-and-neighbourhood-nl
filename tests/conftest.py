"""Fixtures for Home & Neighbourhood NL tests.

All fixtures were recorded from the live services for a PUBLIC demo address
(Markt 1, Gouda: the old town hall) with scripts/record_fixtures.py.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.const import (
    CONF_ADDRESS_ID,
    CONF_OBJECT_ID,
    CONF_OBJECT_TYPE,
    DOMAIN,
)

FIXTURES = Path(__file__).parent / "fixtures"
PDOK = "https://api.pdok.nl"
BAG = f"{PDOK}/kadaster/bag/ogc/v2/collections"
SEARCH_URL = f"{PDOK}/kadaster/location-api/v1/search"
DBAG_URL = "https://api.3dbag.nl/latest/features/collections/pand/items/NL.IMBAG.Pand.{pand_id}"
WKPB_URL = (
    f"{PDOK}/kadaster/brk-publiekrechtelijke-beperkingen-wkpb/ogc/v1/collections/"
    "{collection}/items"
)
SOIL_URL = "https://service.pdok.nl/bzk/bro-bodemkaart/wms/v1_0"

ADDRESS_ID = "245b5081-166e-54dd-aff5-cc7c3f101920"
OBJECT_ID = "0513010013060645"
PAND_ID = "0513100011122752"
LAT = 52.011528203506394
LON = 4.710473766836767


def load(name: str) -> Any:
    """Load a JSON fixture."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in all tests."""


@pytest.fixture
def entry_data() -> dict[str, Any]:
    """Config entry data for the demo address."""
    return {
        CONF_ADDRESS_ID: ADDRESS_ID,
        CONF_OBJECT_ID: OBJECT_ID,
        CONF_OBJECT_TYPE: "Verblijfsobject",
        CONF_LATITUDE: LAT,
        CONF_LONGITUDE: LON,
    }


@pytest.fixture
def mock_config_entry(entry_data: dict[str, Any]) -> MockConfigEntry:
    """A config entry for the demo address."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Gouda",
        unique_id=OBJECT_ID,
        data=entry_data,
        options={},
    )


def register_open_data(
    aioclient_mock: AiohttpClientMocker, *, status: int = 200
) -> None:
    """Answer every open-data request from the fixtures."""
    aioclient_mock.get(SEARCH_URL, status=status, json=load("search.json"))
    aioclient_mock.get(
        f"{BAG}/adres/items/{ADDRESS_ID}", status=status, json=load("adres.json")
    )
    aioclient_mock.get(
        f"{BAG}/verblijfsobject/items",
        status=status,
        json=load("verblijfsobject.json"),
    )
    pand = load("pand_0.json")
    aioclient_mock.get(f"{BAG}/pand/items/{pand['id']}", status=status, json=pand)
    aioclient_mock.get(
        DBAG_URL.format(pand_id=PAND_ID), status=status, json=load("3dbag.json")
    )
    for coll in ("pb_multipolygon", "pb_multilinestring"):
        aioclient_mock.get(
            WKPB_URL.format(collection=coll),
            status=status,
            json=load(f"wkpb_{coll}.json"),
        )
    aioclient_mock.get(SOIL_URL, status=status, json=load("soil_countryside.json"))
    for year in range(2030, 2015, -1):
        for coll in ("buurten", "gemeenten"):
            url = f"{PDOK}/cbs/wijken-en-buurten-{year}/ogc/v1/collections/{coll}/items"
            fixture = FIXTURES / f"kwb_{year}_{coll}.json"
            if fixture.exists():
                aioclient_mock.get(url, status=status, json=load(fixture.name))
            else:
                aioclient_mock.get(url, status=404)


@pytest.fixture
def open_data(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Mock all open-data services."""
    register_open_data(aioclient_mock)
    return aioclient_mock
