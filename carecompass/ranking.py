"""Picks the top providers for a care item: in network first, then taking new
patients, then a blend of distance and quality. Plain code on purpose: the AI agent
will explain this ranking, never invent it."""

from concurrent.futures import ThreadPoolExecutor

from carecompass.geo import address_coords, miles, zip_coords
from carecompass.insurance import humana_lookup
from carecompass.providers import find_providers

LOOKUP_ERRORS = (OSError, ValueError, KeyError, IndexError)  # network trouble or an unexpected response
MILES_PER_HEART = 0.5  # one extra quality "heart" is worth traveling half a mile further


def rank_providers(rule_id: str, zip_code: str, insurer: str | None = None, top: int = 5) -> list[dict]:
    home = zip_coords(zip_code)
    found = find_providers(rule_id, zip_code)
    if len(found) < 10:
        found += find_providers(rule_id, zip_code[:4] + "*")  # nearby ZIPs usually share the first 4 digits
    found = list({p["npi"]: p for p in found}.values())  # drop duplicates

    # Each lookup is a slow network call, so run up to 20 side by side.
    with ThreadPoolExecutor(20) as pool:
        for p, coords in zip(found, pool.map(locate, found)):
            p["miles"] = round(miles(home, coords), 1) if coords else None
        nearest = sorted(found, key=lambda p: p["miles"] if p["miles"] is not None else 999)[:20]
        if insurer == "humana":
            for p, plan in zip(nearest, pool.map(check_humana, nearest)):
                p["in_network"], p["plan"] = plan
    return sorted(nearest, key=score)[:top]


def locate(provider: dict):
    try:
        return address_coords(f"{provider['address']} {provider['zip']}")
    except LOOKUP_ERRORS:
        return None


def check_humana(provider: dict) -> tuple[bool | None, dict | None]:
    """(True, plan) if listed, (False, None) if not, (None, None) if we couldn't tell."""
    try:
        plan = humana_lookup(provider["npi"])
    except LOOKUP_ERRORS:
        return None, None
    return plan is not None, plan


def score(p: dict) -> tuple:
    """Lower sorts first."""
    plan = p.get("plan") or {}
    network_rank = {True: 0, None: 1, False: 2}[p.get("in_network")]
    closed_to_new = plan.get("new_patients") is False
    quality = (plan.get("quality") or "0").split()[0]  # "4 hearts" -> "4"
    hearts = int(quality) if quality.isdigit() else 0
    distance = p["miles"] if p.get("miles") is not None else 999
    return network_rank, closed_to_new, distance - MILES_PER_HEART * hearts
