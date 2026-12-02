"""Web interface: python -m carecompass.app, then open http://127.0.0.1:5001"""

import os
from datetime import date

import anthropic
from flask import Flask, Response, render_template, request

from carecompass import agent
from carecompass.models import Profile
from carecompass.insurance import INSURERS
from carecompass.providers import SPECIALTY
from carecompass.ranking import rank_providers
from carecompass.reminders import to_ics
from carecompass.rules import build_care_plan

app = Flask(__name__)


def parse_profile(form, today: date) -> Profile:
    """Turn submitted form fields into a Profile. Never trust form input."""
    try:
        birth_date = date.fromisoformat(form.get("birth_date", ""))
        # Each plan row submits its last-done date as "last_<rule id>".
        history = {
            key.removeprefix("last_"): date.fromisoformat(value)
            for key, value in form.items()
            if key.startswith("last_") and value
        }
    except ValueError:
        raise ValueError("Please enter dates as YYYY-MM-DD.")
    if form.get("sex") not in ("female", "male"):
        raise ValueError("Please choose a sex.")
    if birth_date > today or any(d > today for d in history.values()):
        raise ValueError("Dates can't be in the future.")
    conditions = ["diabetes"] if form.get("diabetes") else []
    return Profile(form.get("name", "").strip(), birth_date, form["sex"], conditions, history)


@app.route("/", methods=["GET", "POST"])
def home():
    today, form = date.today(), request.form
    plan, error, providers, provider_error, answer = None, None, None, None, None
    if request.method == "POST":
        try:
            profile = parse_profile(form, today)
            plan = build_care_plan(profile, today)
        except ValueError as e:
            error = str(e)

    if plan and "calendar" in form:
        return Response(to_ics(plan, today), mimetype="text/calendar",
                        headers={"Content-Disposition": "attachment; filename=carecompass-reminders.ics"})

    zip_code = form.get("zip", "").strip()
    valid_zip = len(zip_code) == 5 and zip_code.isdigit()
    insurer = form.get("insurer") if form.get("insurer") in INSURERS else None

    question = form.get("question", "").strip()
    if plan and "ask" in form and question:
        answer = ask_assistant(question[:1000], profile, zip_code if valid_zip else "", insurer, today)

    # A row's "Find providers" button submits find=<rule id>.
    if plan and form.get("find") in SPECIALTY:
        if not valid_zip:
            provider_error = "Enter a 5-digit ZIP code above to find providers."
        else:
            try:
                providers = rank_providers(form["find"], zip_code, insurer)
            except LookupError as e:  # e.g. a ZIP code that doesn't exist
                provider_error = str(e)
            except (OSError, ValueError):  # network down, timeout, or a bad response
                provider_error = "Couldn't reach the provider directory. Try again in a moment."

    return render_template("index.html", form=form, plan=plan, error=error, today=today,
                           providers=providers, provider_error=provider_error, insurers=INSURERS, answer=answer)


def ask_assistant(question, profile, zip_code, insurer, today) -> str:
    """The assistant's reply, or a plain message about what went wrong."""
    # shortcut: only checks environment variables, not saved `ant auth login` profiles
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return "The assistant isn't set up yet: set ANTHROPIC_API_KEY and restart the app."
    try:
        return agent.ask(question, profile, zip_code, insurer, today)
    except anthropic.AuthenticationError:
        return "The assistant's API key isn't valid. Check ANTHROPIC_API_KEY."
    except anthropic.RateLimitError:
        return "The assistant is busy right now. Try again in a minute."
    except anthropic.APIConnectionError:
        return "Couldn't reach the assistant. Check your internet connection."
    except anthropic.APIStatusError as e:
        return f"The assistant had a problem ({e.status_code}). Try again later."
    except anthropic.AnthropicError:
        return "The assistant had a problem. Try again later."


if __name__ == "__main__":
    app.run(debug=True, port=5001)  # 5000 is taken by AirPlay on Macs
