from carecompass.geo import miles
from carecompass.insurance import parse_roles
from carecompass.ranking import score


def network(name):
    return {"url": "http://hl7.org/fhir/us/davinci-pdex-plan-net/StructureDefinition/network-reference",
            "valueReference": {"display": name}}


def rating(kind, value):
    return {"url": "http://hl7.org/fhir/us/directory-query/StructureDefinition/rating", "extension": [
        {"url": "ratingType", "valueCodeableConcept": {"coding": [{"code": kind}]}},
        {"url": "ratingValue", "valueString": value}]}


def accepting(code):
    return {"url": "http://hl7.org/fhir/us/davinci-pdex-plan-net/StructureDefinition/newpatients", "extension": [
        {"url": "acceptingPatients", "valueCodeableConcept": {"coding": [{"code": code}]}}]}


def test_parse_roles_collects_networks_and_ratings():
    roles = [
        {"extension": [network("Medicare PPO"), accepting("newpt"),
                       rating("effectivenessDescription", "4 hearts"), rating("efficiencyDescription", "3 badges")]},
        {"extension": [network("Group Medicare PPO+"), network("Medicare PPO")]},
    ]
    assert parse_roles(roles) == {"networks": ["Group Medicare PPO+", "Medicare PPO"], "new_patients": True,
                                  "quality": "4 hearts", "cost": "3 badges"}


def test_miles_between_two_manhattan_points():
    assert 0.9 < miles((40.7484, -73.9967), (40.7614, -73.9776)) < 1.5


def ranked(*providers):
    return [p["name"] for p in sorted(providers, key=score)]


def test_in_network_beats_closer_out_of_network():
    near = {"name": "near", "miles": 0.2, "in_network": False}
    far = {"name": "far", "miles": 3.0, "in_network": True, "plan": {"new_patients": True}}
    assert ranked(near, far) == ["far", "near"]


def test_unknown_insurance_ranks_between_in_and_out():
    out = {"name": "out", "miles": 0.1, "in_network": False}
    unknown = {"name": "unknown", "miles": 5.0, "in_network": None}
    inside = {"name": "in", "miles": 9.0, "in_network": True, "plan": {}}
    assert ranked(out, unknown, inside) == ["in", "unknown", "out"]


def test_closed_to_new_patients_ranks_lower():
    closed = {"name": "closed", "miles": 0.1, "in_network": True, "plan": {"new_patients": False}}
    open_ = {"name": "open", "miles": 2.0, "in_network": True, "plan": {"new_patients": True}}
    assert ranked(closed, open_) == ["open", "closed"]


def test_quality_can_outweigh_a_short_extra_distance():
    ok = {"name": "ok", "miles": 1.0, "in_network": True, "plan": {"new_patients": True, "quality": "1 hearts"}}
    great = {"name": "great", "miles": 2.0, "in_network": True, "plan": {"new_patients": True, "quality": "5 hearts"}}
    assert ranked(ok, great) == ["great", "ok"]


def test_missing_distance_sorts_last():
    assert ranked({"name": "unknown", "miles": None}, {"name": "known", "miles": 20}) == ["known", "unknown"]
