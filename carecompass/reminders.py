"""Builds an .ics calendar file that Apple, Google and Outlook calendars can import."""

from datetime import date, datetime, timezone

from carecompass.models import CarePlanItem


def to_ics(plan: list[CarePlanItem], today: date) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CareCompass//EN"]
    for item in plan:
        # Overdue or never done: remind today. Otherwise remind on the due date.
        day = item.due_date if item.status in ("due_soon", "up_to_date") else today
        lines += [
            "BEGIN:VEVENT",
            f"UID:{item.rule.id}-{day:%Y%m%d}@carecompass",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
            f"RRULE:FREQ=MONTHLY;INTERVAL={item.rule.interval_months}",
            f"SUMMARY:Book: {item.rule.name}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"  # the .ics standard requires CRLF line endings
