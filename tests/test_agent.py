import json
from datetime import date

import anthropic
import httpx2

import carecompass.agent as agent
import carecompass.app as web
from carecompass.models import Profile
from carecompass.providers import SPECIALTY

TODAY = date(2026, 12, 1)
PROFILE = Profile("Jordan", date(1978, 5, 14), "female", history={"dental_cleaning": date(2026, 1, 1)})
FORM = {"birth_date": "1978-05-14", "sex": "female", "question": "What's due?", "ask": "1"}


def tools(zip_code="10001", insurer="humana"):
    plan_tool, provider_tool = agent.make_tools(PROFILE, zip_code, insurer, TODAY)
    return plan_tool, provider_tool


def test_care_plan_tool_returns_the_real_plan():
    plan = json.loads(tools()[0]())
    dental = next(item for item in plan if item["care_item"] == "dental_cleaning")
    assert dental["status"] == "overdue"
    assert dental["next_due"] == "2026-07-01"


def test_provider_tool_lists_every_care_item():
    assert all(care_item in tools()[1].__doc__ for care_item in SPECIALTY)


def test_provider_tool_rejects_unknown_care_item():
    assert tools()[1]("brain_surgery").startswith("Error")


def test_provider_tool_needs_a_zip():
    assert "ZIP" in tools(zip_code="")[1]("dental_cleaning")


def test_provider_tool_uses_ranking(monkeypatch):
    monkeypatch.setattr(agent, "rank_providers", lambda care_item, zip_code, insurer: [{"name": "Dr. Test"}])
    assert json.loads(tools()[1]("dental_cleaning")) == [{"name": "Dr. Test"}]


def test_page_shows_the_answer(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(agent, "ask", lambda *args: "Your dental cleaning is overdue.")
    page = web.app.test_client().post("/", data=FORM).text
    assert "Your dental cleaning is overdue." in page


def test_page_explains_missing_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    page = web.app.test_client().post("/", data=FORM).text
    assert "ANTHROPIC_API_KEY" in page


def test_page_explains_bad_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    def bad_key(*args):
        response = httpx2.Response(401, request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
        raise anthropic.AuthenticationError("bad key", response=response, body=None)
    monkeypatch.setattr(agent, "ask", bad_key)
    assert "isn&#39;t valid" in web.app.test_client().post("/", data=FORM).text
