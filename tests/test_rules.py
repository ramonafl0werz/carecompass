"""
Tests: small programs that check our code gives the right answers.

pytest finds every function whose name starts with "test_" and runs it.
`assert` means "this must be true, or the test fails".
"""

from datetime import date

from carecompass.models import Profile
from carecompass.rules import add_months, applicable_rules, build_care_plan

# A fixed "today" so tests give the same result no matter when they run.
TODAY = date(2026, 12, 1)


def make_profile(birth_year, sex="male", conditions=None, history=None):
    return Profile(
        name="Test Person",
        birth_date=date(birth_year, 1, 1),
        sex=sex,
        conditions=conditions or [],
        history=history or {},
    )


def rule_ids(profile):
    return {rule.id for rule in applicable_rules(profile, TODAY)}


# --- Age calculation ---

def test_age_before_and_after_birthday():
    p = Profile("X", date(2000, 6, 15), "male")
    assert p.age_on(date(2026, 6, 14)) == 25
    assert p.age_on(date(2026, 6, 15)) == 26


# --- Date math ---

def test_add_months_handles_short_months():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_add_months_crosses_year():
    assert add_months(date(2026, 11, 1), 6) == date(2027, 5, 1)


# --- Which rules apply ---

def test_everyone_gets_dental():
    assert "dental_cleaning" in rule_ids(make_profile(2010))


def test_colonoscopy_starts_at_45():
    assert "colonoscopy" not in rule_ids(make_profile(1982))  # age 44
    assert "colonoscopy" in rule_ids(make_profile(1981))  # age 45


def test_mammogram_only_for_women_40_plus():
    assert "mammogram" in rule_ids(make_profile(1980, sex="female"))
    assert "mammogram" not in rule_ids(make_profile(1980, sex="male"))
    assert "mammogram" not in rule_ids(make_profile(1995, sex="female"))


def test_diabetes_means_yearly_eye_exam():
    rules = applicable_rules(make_profile(1990, conditions=["diabetes"]), TODAY)
    eye = next(r for r in rules if r.id == "eye_exam")
    assert eye.interval_months == 12


# --- Statuses ---

def status_of(profile, rule_id):
    plan = build_care_plan(profile, TODAY)
    return next(item.status for item in plan if item.rule.id == rule_id)


def test_never_done():
    assert status_of(make_profile(1990), "dental_cleaning") == "never_done"


def test_overdue():
    p = make_profile(1990, history={"dental_cleaning": date(2026, 1, 1)})
    assert status_of(p, "dental_cleaning") == "overdue"


def test_due_soon():
    p = make_profile(1990, history={"dental_cleaning": date(2026, 6, 15)})
    assert status_of(p, "dental_cleaning") == "due_soon"


def test_up_to_date():
    p = make_profile(1990, history={"dental_cleaning": date(2026, 10, 1)})
    assert status_of(p, "dental_cleaning") == "up_to_date"


def test_plan_lists_overdue_first():
    p = make_profile(1990, history={
        "dental_cleaning": date(2026, 10, 1),  # up to date
        "flu_shot": date(2024, 10, 1),  # overdue
    })
    plan = build_care_plan(p, TODAY)
    assert plan[0].status == "overdue"
