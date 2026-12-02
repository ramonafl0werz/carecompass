"""Checks a doctor against an insurer's public provider directory.

US law (the CMS Interoperability Rule) requires Medicare Advantage, Medicaid and
ACA marketplace insurers to publish these as FHIR APIs. Humana's is open with no key.
"""

import json
from urllib.request import Request, urlopen

HUMANA = "https://fhir.humana.com/api"
INSURERS = {"humana": "Humana"}  # insurers we can check today


def fhir(path: str) -> dict:
    request = Request(f"{HUMANA}/{path}", headers={"Accept": "application/fhir+json"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def humana_lookup(npi: str) -> dict | None:
    """The doctor's Humana networks and ratings, or None if Humana doesn't list them."""
    found = fhir(f"Practitioner?identifier=http://hl7.org/fhir/sid/us-npi%7C{npi}").get("entry", [])
    if not found:
        return None
    roles = fhir(f"PractitionerRole?practitioner=Practitioner/{found[0]['resource']['id']}").get("entry", [])
    return parse_roles([e["resource"] for e in roles if e["resource"].get("active")])


def parse_roles(roles: list[dict]) -> dict:
    networks, accepting, ratings = set(), set(), {}
    for role in roles:
        for ext in role.get("extension", []):
            kind = ext["url"].rsplit("/", 1)[-1]
            if kind == "network-reference":
                networks.add(ext["valueReference"]["display"])
            elif kind == "newpatients":
                accepting.add(ext["extension"][0]["valueCodeableConcept"]["coding"][0]["code"])
            elif kind == "rating":
                parts = {e["url"]: e for e in ext["extension"]}
                rating_type = parts["ratingType"]["valueCodeableConcept"]["coding"][0]["code"]
                ratings[rating_type] = parts["ratingValue"]["valueString"]
    return {
        "networks": sorted(networks),
        "new_patients": "newpt" in accepting,  # other codes: existptonly, existptofnew, nopt
        "quality": ratings.get("effectivenessDescription"),  # e.g. "4 hearts"
        "cost": ratings.get("efficiencyDescription"),  # e.g. "3 badges": Humana's cost-efficiency rating
    }
