from dataclasses import dataclass, field
from datetime import date


@dataclass
class Profile:
    name: str
    birth_date: date
    sex: str  # "female" or "male": sex assigned at birth, drives screenings
    conditions: list[str] = field(default_factory=list)  # e.g. ["diabetes"]
    history: dict[str, date] = field(default_factory=dict)  # rule id -> last done

    def age_on(self, today: date) -> int:
        before_birthday = (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        return today.year - self.birth_date.year - before_birthday


@dataclass
class CareRule:
    id: str
    name: str
    interval_months: int
    source: str  # guideline it comes from


@dataclass
class CarePlanItem:
    rule: CareRule
    status: str  # "overdue", "due_soon", "up_to_date" or "never_done"
    last_done: date | None
    due_date: date | None
