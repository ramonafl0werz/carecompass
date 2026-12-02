"""
Decides what preventive care someone needs and when.

Plain code on purpose: the AI agent added later explains these results but
never decides them, because schedules must be correct and testable.
Simplified guidelines for a portfolio project. Not medical advice.
"""

import calendar
from datetime import date

from carecompass.models import CarePlanItem, CareRule, Profile

DUE_SOON_DAYS = 30
URGENCY = {"overdue": 0, "never_done": 1, "due_soon": 2, "up_to_date": 3}


def add_months(start: date, months: int) -> date:
    """Jan 31 + 1 month -> Feb 28 (clamps to the month's last day)."""
    year, month = divmod(start.month - 1 + months, 12)
    year, month = start.year + year, month + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def applicable_rules(profile: Profile, today: date) -> list[CareRule]:
    age = profile.age_on(today)
    female = profile.sex == "female"
    eye_months = 12 if "diabetes" in profile.conditions or age >= 65 else 24

    # (applies?, rule). USPSTF = U.S. Preventive Services Task Force.
    candidates = [
        (True, CareRule("dental_cleaning", "Dental cleaning", 6, "American Dental Association")),
        (True, CareRule("flu_shot", "Flu shot", 12, "CDC")),
        (True, CareRule("eye_exam", "Eye exam", eye_months, "American Academy of Ophthalmology")),
        (age >= 18, CareRule("annual_physical", "Annual physical", 12, "General primary care")),
        (female and 21 <= age <= 65, CareRule("cervical_screening", "Cervical cancer screening (Pap test)", 36, "USPSTF")),
        (female and 40 <= age <= 74, CareRule("mammogram", "Mammogram", 24, "USPSTF")),
        (45 <= age <= 75, CareRule("colonoscopy", "Colonoscopy", 120, "USPSTF")),
    ]
    return [rule for applies, rule in candidates if applies]


def build_care_plan(profile: Profile, today: date) -> list[CarePlanItem]:
    plan = []
    for rule in applicable_rules(profile, today):
        last_done = profile.history.get(rule.id)
        if last_done is None:
            plan.append(CarePlanItem(rule, "never_done", None, None))
            continue
        due_date = add_months(last_done, rule.interval_months)
        days_left = (due_date - today).days
        status = "overdue" if days_left < 0 else "due_soon" if days_left <= DUE_SOON_DAYS else "up_to_date"
        plan.append(CarePlanItem(rule, status, last_done, due_date))
    return sorted(plan, key=lambda item: URGENCY[item.status])
