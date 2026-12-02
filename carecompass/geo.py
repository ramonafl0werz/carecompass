"""Distances. ZIP -> coordinates via Zippopotam.us, address -> coordinates via the
US Census Geocoder. Both are free and need no key."""

import json
import math
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen


def get_json(url: str):
    with urlopen(url, timeout=15) as response:
        return json.load(response)


def zip_coords(zip_code: str) -> tuple[float, float]:
    try:
        place = get_json(f"https://api.zippopotam.us/us/{zip_code}")["places"][0]
    except HTTPError as e:
        if e.code == 404:
            raise LookupError("We couldn't find that ZIP code.")
        raise
    return float(place["latitude"]), float(place["longitude"])


def address_coords(address: str) -> tuple[float, float] | None:
    query = urlencode({"address": address, "benchmark": "Public_AR_Current", "format": "json"})
    matches = get_json(f"https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?{query}")["result"]["addressMatches"]
    if not matches:
        return None
    return matches[0]["coordinates"]["y"], matches[0]["coordinates"]["x"]


def miles(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Straight-line distance on the Earth's surface (haversine formula)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))
