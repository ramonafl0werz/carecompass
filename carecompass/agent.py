"""The CareCompass assistant: Claude answers questions using the app's own tools.

Claude never invents a schedule, a doctor or an insurance status. It calls
get_care_plan and find_providers, which run the same tested code as the page.
"""

import json
from datetime import date

import anthropic
from anthropic import beta_tool

from carecompass.insurance import INSURERS
from carecompass.models import Profile
from carecompass.providers import SPECIALTY
from carecompass.ranking import rank_providers
from carecompass.rules import build_care_plan

MODEL = "claude-opus-5-5"

SYSTEM = """You are CareCompass, a friendly guide to preventive healthcare.

- For anything about which checkups or screenings are due, call get_care_plan.
- To recommend providers, call find_providers. Never invent doctors, ratings, prices or
  insurance status. Explain why the top choices rank where they do.
- Insurance networks can only be checked for Humana. For other insurance, tell the user
  to confirm coverage when they call.
- You may share general wellness information, such as nutrients commonly discussed for
  someone's age, framed as questions to ask their doctor. Never give doses or diagnoses.
- You are not a doctor. For symptoms, tell them to see a clinician; for emergencies, 911.
- Reply in plain text without markdown, in under 150 words unless asked for more."""


def make_tools(profile: Profile, zip_code: str, insurer: str | None, today: date) -> list:
    """Tools bound to this user's details, so Claude can't look up anyone else."""

    def get_care_plan() -> str:
        """The user's preventive care plan: each care item's status (overdue, due_soon,
        up_to_date or never_done), last and next due dates, how often, and its guideline source."""
        return json.dumps([{
            "care_item": item.rule.id, "name": item.rule.name, "status": item.status,
            "last_done": item.last_done, "next_due": item.due_date,
            "every_months": item.rule.interval_months, "source": item.rule.source,
        } for item in build_care_plan(profile, today)], default=str)

    def find_providers(care_item: str) -> str:
        """The top 5 providers near the user for one care item, ranked by insurance network,
        taking new patients, distance and quality. Takes a few seconds.

        Args:
            care_item: One of dental_cleaning, eye_exam, annual_physical, flu_shot,
                cervical_screening, mammogram, colonoscopy.
        """
        if care_item not in SPECIALTY:
            return f"Error: care_item must be one of {', '.join(SPECIALTY)}."
        if not zip_code:
            return "Error: no ZIP code yet. Ask the user to add one in the form above."
        try:
            return json.dumps(rank_providers(care_item, zip_code, insurer))
        except LookupError as e:
            return f"Error: {e}"
        except (OSError, ValueError):
            return "Error: the provider directory couldn't be reached right now."

    return [get_care_plan, find_providers]


def ask(question: str, profile: Profile, zip_code: str, insurer: str | None, today: date) -> str:
    about = (f"Today is {today}. The user is {profile.age_on(today)}, {profile.sex}"
             f"{', with diabetes' if 'diabetes' in profile.conditions else ''}. "
             f"ZIP: {zip_code or 'not given'}. Insurance: {INSURERS.get(insurer, 'not listed')}.")
    runner = anthropic.Anthropic().beta.messages.tool_runner(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": "medium"},
        # If Claude declines for safety reasons, the API retries on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        tools=[beta_tool(tool) for tool in make_tools(profile, zip_code, insurer, today)],
        messages=[{"role": "user", "content": f"{about}\n\nQuestion: {question}"}],
        max_iterations=8,  # cap tool calls so one question can't run up the bill
    )
    message = runner.until_done()
    if message.stop_reason == "refusal":
        return "Sorry, I can't help with that one. Please ask a clinician."
    return "".join(block.text for block in message.content if block.type == "text").strip()
