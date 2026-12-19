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

def _auth_headers(client, email: str = "pager@example.com") -> dict:
    client.post("/auth/register", json={"email": email, "password": "strongpassword123"})
    res = client.post("/auth/login", json={"email": email, "password": "strongpassword123"})
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_pagination_pages_and_past_end(client):
    headers = _auth_headers(client)
    for i in (1, 2, 3):
        client.post(
            "/api/expenses",
            headers=headers,
            json={"title": f"Item {i}", "amount": 10.0 * i, "category": "Food", "spent_on": "2026-12-18"},
        )

    # First page
    r1 = client.get("/api/expenses?page=1&per_page=2", headers=headers)
    assert r1.status_code == 200
    b1 = r1.get_json()
    assert b1["page"] == 1
    assert b1["per_page"] == 2
    assert b1["total"] == 3
    assert b1["pages"] == 2
    assert [e["title"] for e in b1["expenses"]] == ["Item 1", "Item 2"]

    # Last page
    r2 = client.get("/api/expenses?page=2&per_page=2", headers=headers)
    assert r2.status_code == 200
    b2 = r2.get_json()
    assert b2["page"] == 2
    assert b2["pages"] == 2
    assert [e["title"] for e in b2["expenses"]] == ["Item 3"]

    # Past-end page
    r3 = client.get("/api/expenses?page=3&per_page=2", headers=headers)
    assert r3.status_code == 200
    b3 = r3.get_json()
    assert b3 == {"expenses": [], "page": 3, "per_page": 2, "total": 3, "pages": 2}

def test_pagination_validation_errors(client):
    headers = _auth_headers(client)

    res_high = client.get("/api/expenses?per_page=999", headers=headers)
    assert res_high.status_code == 400
    assert res_high.get_json() == {
        "code": "validation_error",
        "message": "Invalid input",
        "fields": {"per_page": "Per page must be at most 50"},
    }

    res_bad = client.get("/api/expenses?page=0&per_page=abc", headers=headers)
    assert res_bad.status_code == 400
    assert res_bad.get_json() == {
        "code": "validation_error",
        "message": "Invalid input",
        "fields": {
            "page": "Page must be a positive integer",
            "per_page": "Per page must be a positive integer",
        },
    }
