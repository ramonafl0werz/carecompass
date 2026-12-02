"""
Data models: the "shapes" of the information our app works with.

A dataclass is a simple way to bundle related values together.
Think of it like a form with labeled fields.
"""

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Profile:
    """Everything we know about the person."""

    name: str
    birth_date: date
    sex: str  # "female" or "male" (sex assigned at birth, used for screenings)
    conditions: list[str] = field(default_factory=list)  # e.g. ["diabetes"]

    # Maps a care item's id to the last date it was done.
    # Example: {"dental_cleaning": date(2026, 3, 1)}
    history: dict[str, date] = field(default_factory=dict)

    def age_on(self, today: date) -> int:
        """Age in whole years on a given day."""
        had_birthday_this_year = (today.month, today.day) >= (
            self.birth_date.month,
            self.birth_date.day,
        )
        return today.year - self.birth_date.year - (0 if had_birthday_this_year else 1)


@dataclass
class CareRule:
    """One kind of recommended care, e.g. 'Dental cleaning every 6 months'."""

    id: str  # short machine-friendly name, e.g. "dental_cleaning"
    name: str  # human-friendly name shown in the app
    interval_months: int  # how often it should happen
    source: str  # where the guideline comes from (always cite!)


@dataclass
class CarePlanItem:
    """One line of someone's care plan: what's due and when."""

    rule: CareRule
    status: str  # "overdue", "due_soon", "up_to_date", or "never_done"
    last_done: date | None
    due_date: date | None
