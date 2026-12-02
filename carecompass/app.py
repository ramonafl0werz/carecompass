"""Web interface: python -m carecompass.app, then open http://127.0.0.1:5001"""

from datetime import date

from flask import Flask, render_template, request

from carecompass.models import Profile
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
    today = date.today()
    plan, error = None, None
    if request.method == "POST":
        try:
            plan = build_care_plan(parse_profile(request.form, today), today)
        except ValueError as e:
            error = str(e)
    return render_template("index.html", form=request.form, plan=plan, error=error, today=today)


if __name__ == "__main__":
    app.run(debug=True, port=5001)  # 5000 is taken by AirPlay on Macs
