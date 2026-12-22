"""Constants for Home & Neighbourhood NL."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "huis_en_buurt"

# Config entry data
CONF_ADDRESS_ID: Final = "address_id"
CONF_OBJECT_ID: Final = "object_id"
CONF_OBJECT_TYPE: Final = "object_type"

# Options
CONF_HOUSE_TYPE: Final = "house_type"
CONF_GAS_ENTITY: Final = "gas_entity"
CONF_ELECTRICITY_ENTITY: Final = "electricity_entity"
CONF_USE_3DBAG: Final = "use_3dbag"

HOUSE_TYPE_NONE: Final = "none"
HOUSE_TYPES: Final = (
    HOUSE_TYPE_NONE,
    "terraced",
    "corner",
    "semi_detached",
    "detached",
    "apartment",
)

# The coordinator wakes up once a day. Only the comparison with your own
# consumption is computed then (locally, from the recorder). The open data
# itself is downloaded again at most once every REMOTE_REFRESH.
UPDATE_INTERVAL: Final = timedelta(days=1)
REMOTE_REFRESH: Final = timedelta(days=30)
RETRY_AFTER_FAILURE: Final = timedelta(hours=6)
# Public-law restrictions change more often than the other open data; the soil
# map hardly ever. Both are refreshed on their own, after the main data.
RESTRICTIONS_REFRESH: Final = timedelta(days=7)
SOIL_REFRESH: Final = timedelta(days=30)

STORAGE_VERSION: Final = 1

ATTRIBUTION: Final = (
    "Bron: CBS, Kadaster/PDOK (BAG, CBS Wijken en Buurten, WKPB), "
    "BRO Bodemkaart. Daken: © 3DBAG by tudelft3d and 3DGI"
)
ATTRIBUTION_NO_3DBAG: Final = (
    "Bron: CBS, Kadaster/PDOK (BAG, CBS Wijken en Buurten, WKPB), BRO Bodemkaart"
)
