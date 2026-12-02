"""Finds providers near a ZIP code in the free, public NPI Registry (CMS)."""

import json
from string import capwords
from urllib.parse import urlencode
from urllib.request import urlopen

NPI_API = "https://npiregistry.cms.hhs.gov/api/"

# Care item -> the NPI specialty that provides it.
SPECIALTY = {
    "dental_cleaning": "Dentist",
    "eye_exam": "Optometrist",
    "annual_physical": "Family Medicine",
    "flu_shot": "Pharmacy",
    "cervical_screening": "Obstetrics & Gynecology",
    "mammogram": "Radiology",
    "colonoscopy": "Gastroenterology",
}


def find_providers(rule_id: str, zip_code: str, limit: int = 50) -> list[dict]:
    """zip_code may end in * to match every ZIP that starts the same way. Results come sorted by name."""
    query = {"version": "2.1", "taxonomy_description": SPECIALTY[rule_id], "postal_code": zip_code, "limit": limit}
    if rule_id != "flu_shot":
        query["enumeration_type"] = "NPI-1"  # individual clinicians: who you book, and who insurer directories list
    query = urlencode(query)
    with urlopen(f"{NPI_API}?{query}", timeout=10) as response:
        return parse_providers(json.load(response))


def parse_providers(data: dict) -> list[dict]:
    providers = []
    for result in data.get("results", []):
        basic = result["basic"]
        name = basic.get("organization_name") or f"{basic.get('first_name', '')} {basic.get('last_name', '')}"
        office = next((a for a in result["addresses"] if a["address_purpose"] == "LOCATION"), result["addresses"][0])
        providers.append({
            "npi": result["number"],
            "zip": office["postal_code"][:5],
            "name": capwords(name.lower()) + (f", {basic['credential']}" if basic.get("credential") else ""),
            "address": f"{capwords(office['address_1'].lower())}, {office['city'].title()}, {office['state']}",
            "phone": office.get("telephone_number", ""),
        })
    return providers
