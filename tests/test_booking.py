from datetime import date

import carecompass.app as web
from carecompass.models import CarePlanItem, CareRule
from carecompass.providers import parse_providers
from carecompass.reminders import to_ics

PROFILE = {"birth_date": "1978-05-14", "sex": "female"}


def test_parse_providers_prefers_office_address():
    data = {"results": [{
        "number": "1234567890",
        "basic": {"first_name": "ELLEN", "last_name": "BRAND", "credential": "O.D."},
        "addresses": [
            {"address_purpose": "MAILING", "address_1": "1 HOME RD", "city": "ELSEWHERE", "state": "NY"},
            {"address_purpose": "LOCATION", "address_1": "901 6TH AVE", "city": "NEW YORK", "state": "NY",
             "postal_code": "100013505", "telephone_number": "212-555-0100"},
        ],
    }]}
    assert parse_providers(data) == [{
        "npi": "1234567890", "zip": "10001", "name": "Ellen Brand, O.D.", "address": "901 6th Ave, New York, NY", "phone": "212-555-0100",
    }]


def test_ics_reminds_today_when_overdue_and_repeats():
    rule = CareRule("dental_cleaning", "Dental cleaning", 6, "ADA")
    ics = to_ics([CarePlanItem(rule, "overdue", date(2026, 1, 1), date(2026, 7, 1))], date(2026, 12, 1))
    assert "DTSTART;VALUE=DATE:20261201" in ics
    assert "RRULE:FREQ=MONTHLY;INTERVAL=6" in ics
    assert ics.startswith("BEGIN:VCALENDAR\r\n")


def test_calendar_button_downloads_ics():
    response = web.app.test_client().post("/", data={**PROFILE, "calendar": "1"})
    assert response.mimetype == "text/calendar"
    assert "SUMMARY:Book: Mammogram" in response.text


def test_find_providers_shows_results(monkeypatch):
    monkeypatch.setattr(web, "rank_providers", lambda rule_id, zip_code, insurer: [
        {"name": "Smile Dental", "address": "1 Main St, Town, NY", "phone": "212-555-0100", "miles": 0.4}])
    page = web.app.test_client().post("/", data={**PROFILE, "zip": "10001", "find": "dental_cleaning"}).text
    assert "Smile Dental" in page
    assert "tel:212-555-0100" in page


def test_find_providers_needs_zip():
    page = web.app.test_client().post("/", data={**PROFILE, "find": "dental_cleaning"}).text
    assert "5-digit ZIP" in page


def test_find_providers_handles_network_failure(monkeypatch):
    def offline(rule_id, zip_code, insurer):
        raise OSError("no network")
    monkeypatch.setattr(web, "rank_providers", offline)
    page = web.app.test_client().post("/", data={**PROFILE, "zip": "10001", "find": "dental_cleaning"}).text
    assert "Couldn" in page
