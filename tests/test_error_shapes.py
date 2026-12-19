import pytest
from expense_tracker_api import create_app
from expense_tracker_api.extensions import db


@pytest.fixture
def client():
    app = create_app("testing")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"

    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _register_and_login(client, email: str, password: str = "strongpassword123") -> str:
    client.post("/auth/register", json={"email": email, "password": password})
    res = client.post("/auth/login", json={"email": email, "password": password})
    return res.get_json()["access_token"]


def test_400_validation_error_shape_on_create_expense(client):
    token = _register_and_login(client, "alice@example.com")
    res = client.post(
        "/api/expenses",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "", "amount": -5, "spent_on": "not-a-date"},
    )
    assert res.status_code == 400
    body = res.get_json()
    assert set(body.keys()) == {"code", "message", "fields"}
    assert body["code"] == "validation_error"
    assert body["message"] == "Invalid input"
    assert set(body["fields"].keys()) == {"title", "amount", "category", "spent_on"}


def test_404_not_found_shape_on_missing_and_unowned_expense(client):
    alice_token = _register_and_login(client, "alice@example.com")
    bob_token = _register_and_login(client, "bob@example.com")

    create_res = client.post(
        "/api/expenses",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"title": "Books", "amount": 25.0, "category": "Education", "spent_on": "2026-12-18"},
    )
    expense_id = create_res.get_json()["id"]

    # Missing ID -> 404
    missing_res = client.get(
        "/api/expenses/999999",
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert missing_res.status_code == 404
    assert missing_res.get_json() == {
        "code": "not_found",
        "message": "Expense not found",
        "fields": {},
    }

    # Unowned ID -> non-enumerating 404
    unowned_res = client.get(
        f"/api/expenses/{expense_id}",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert unowned_res.status_code == 404
    assert unowned_res.get_json() == {
        "code": "not_found",
        "message": "Expense not found",
        "fields": {},
    }


def test_403_forbidden_shape_for_non_admin(client):
    user_token = _register_and_login(client, "regular@example.com")
    res = client.get(
        "/api/admin/stats",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res.status_code == 403
    assert res.get_json() == {
        "code": "forbidden",
        "message": "Admin privileges required",
        "fields": {},
    }


def test_404_unknown_route_returns_json_not_html(client):
    res = client.get("/totally-made-up-path")
    assert res.status_code == 404
    assert res.is_json
    assert res.get_json() == {
        "code": "not_found",
        "message": "Resource not found",
        "fields": {},
    }
