"""
The rules engine: decides what care someone needs and when.

This part is plain, predictable code on purpose. The AI agent we add later
will EXPLAIN these results, but it will never decide them. Medical schedules
must be correct every time, and plain code can be tested.

NOTE: These rules are simplified for a portfolio project and are not
medical advice.
"""

import calendar
from datetime import date

from carecompass.models import CarePlanItem, CareRule, Profile

# How many days ahead counts as "due soon".
DUE_SOON_DAYS = 30


def add_months(start: date, months: int) -> date:
    """Add a number of months to a date, e.g. Jan 31 + 1 month -> Feb 28."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    last_day_of_month = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day_of_month))


def applicable_rules(profile: Profile, today: date) -> list[CareRule]:
    """Return the care rules that apply to this person right now."""
    age = profile.age_on(today)
    rules = []

    # --- Everyone ---
    rules.append(CareRule(
        "dental_cleaning", "Dental cleaning", 6,
        "American Dental Association",
    ))
    rules.append(CareRule(
        "flu_shot", "Flu shot", 12,
        "CDC",
    ))

    # --- Adults ---
    if age >= 18:
        rules.append(CareRule(
            "annual_physical", "Annual physical", 12,
            "General primary-care practice",
        ))

    # --- Eye exams: more often with diabetes or age 65+ ---
    if "diabetes" in profile.conditions or age >= 65:
        rules.append(CareRule("eye_exam", "Eye exam", 12, "American Academy of Ophthalmology"))
    else:
        rules.append(CareRule("eye_exam", "Eye exam", 24, "American Academy of Ophthalmology"))

    # --- Cancer screenings (USPSTF = U.S. Preventive Services Task Force) ---
    if profile.sex == "female" and 21 <= age <= 65:
        rules.append(CareRule("cervical_screening", "Cervical cancer screening (Pap test)", 36, "USPSTF"))

    if profile.sex == "female" and 40 <= age <= 74:
        rules.append(CareRule("mammogram", "Mammogram", 24, "USPSTF"))

    if 45 <= age <= 75:
        rules.append(CareRule("colonoscopy", "Colonoscopy", 120, "USPSTF"))

    return rules


def build_care_plan(profile: Profile, today: date) -> list[CarePlanItem]:
    """Turn the applicable rules + the person's history into a care plan."""
    plan = []

    for rule in applicable_rules(profile, today):
        last_done = profile.history.get(rule.id)

        if last_done is None:
            status, due_date = "never_done", None
        else:
            due_date = add_months(last_done, rule.interval_months)
            days_until_due = (due_date - today).days

            if days_until_due < 0:
                status = "overdue"
            elif days_until_due <= DUE_SOON_DAYS:
                status = "due_soon"
            else:
                status = "up_to_date"

        plan.append(CarePlanItem(rule, status, last_done, due_date))

    # Most urgent first.
    urgency = {"overdue": 0, "never_done": 1, "due_soon": 2, "up_to_date": 3}
    plan.sort(key=lambda item: urgency[item.status])
    return plan
