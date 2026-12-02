from carecompass.app import app

client = app.test_client()


def test_home_page_loads():
    assert client.get("/").status_code == 200


def test_plan_shows_due_care():
    page = client.post("/", data={
        "birth_date": "1978-05-14",
        "sex": "female",
        "last_dental_cleaning": "2026-01-01",
    }).text
    assert "Mammogram" in page
    assert "Overdue" in page


def test_future_birth_date_is_rejected():
    page = client.post("/", data={"birth_date": "2999-01-01", "sex": "female"}).text
    assert "in the future" in page


def test_bad_date_is_rejected():
    page = client.post("/", data={"birth_date": "not-a-date", "sex": "male"}).text
    assert "YYYY-MM-DD" in page


def test_user_input_is_escaped():
    page = client.post("/", data={"name": "<script>", "birth_date": "1990-01-01", "sex": "male"}).text
    assert "<script>" not in page
