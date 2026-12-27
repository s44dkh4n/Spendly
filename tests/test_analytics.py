"""The /analytics coming soon page and its navbar link."""

from tests.html_page import parse


def _analytics_link(response):
    links = parse(response.get_data(as_text=True)).find_all("a")
    return next((a for a in links if a.text().strip() == "Analytics"), None)


def test_signed_out_visitor_is_redirected_to_login(client):
    response = client.get("/analytics")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_deleted_user_is_signed_out(client):
    with client.session_transaction() as session:
        session["user_id"] = 999999

    response = client.get("/analytics")

    assert response.headers["Location"] == "/login"
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_signed_in_user_sees_coming_soon(auth_client):
    response = auth_client.get("/analytics")

    assert response.status_code == 200
    assert b"See where your money goes" in response.data


def test_link_hidden_when_signed_out(client):
    assert _analytics_link(client.get("/")) is None


def test_link_is_current_only_on_analytics(auth_client):
    assert _analytics_link(auth_client.get("/analytics")).attrs["aria-current"] == "page"
    assert "aria-current" not in _analytics_link(auth_client.get("/profile")).attrs
