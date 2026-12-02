"""
Prints a care plan for a FAKE demo person.

Run it with:  python -m carecompass.demo
"""

from datetime import date

from carecompass.models import Profile
from carecompass.rules import build_care_plan

ICONS = {"overdue": "🔴", "never_done": "⚪", "due_soon": "🟡", "up_to_date": "🟢"}


def main() -> None:
    # Fake data only. Never put real health information in a code repo.
    demo = Profile(
        name="Jordan Demo",
        birth_date=date(1978, 5, 14),
        sex="female",
        conditions=["diabetes"],
        history={
            "dental_cleaning": date(2026, 2, 10),
            "eye_exam": date(2026, 11, 20),
            "flu_shot": date(2025, 10, 1),
            "annual_physical": date(2026, 1, 15),
        },
    )

    today = date.today()
    print(f"\nCare plan for {demo.name} (age {demo.age_on(today)})\n")

    for item in build_care_plan(demo, today):
        icon = ICONS[item.status]
        due = item.due_date.isoformat() if item.due_date else "schedule a first visit"
        print(f"  {icon} {item.rule.name:<40} {item.status:<11} due: {due}")

    print("\nThis is not medical advice. Talk to your doctor.\n")


if __name__ == "__main__":
    main()
