import pytest

import app as budget


@pytest.fixture
def client(tmp_path):
    budget.DATABASE = str(tmp_path / "test.db")
    budget.create_database()
    return budget.app.test_client()


def add(client, amount, category_id, date="2026-12-10"):
    return client.post("/api/transactions", json={
        "amount": amount, "date": date, "category_id": category_id, "description": "test"})


def test_add_edit_delete(client):
    response = add(client, 12.5, 2)
    assert response.status_code == 201
    assert response.json["category"] == "Food"

    response = client.put("/api/transactions/1", json={
        "amount": 20, "date": "2026-12-11", "category_id": 3})
    assert response.json["amount"] == 20

    assert client.delete("/api/transactions/1").status_code == 204
    assert client.get("/api/transactions/1").status_code == 404


def test_wrong_data(client):
    assert add(client, -5, 2).status_code == 400
    assert add(client, "abc", 2).status_code == 400
    assert add(client, "nan", 2).status_code == 400
    assert add(client, 10, 999).status_code == 400
    assert add(client, 10, 2, "10.12.2026").status_code == 400


def test_filter(client):
    add(client, 10, 2, "2026-11-30")
    add(client, 20, 2, "2026-12-01")
    add(client, 30, 3, "2026-12-02")
    assert len(client.get("/api/transactions").json) == 3
    assert len(client.get("/api/transactions?month=2026-12").json) == 2
    assert len(client.get("/api/transactions?month=2026-12&category_id=2").json) == 1


def test_summary(client):
    add(client, 5000, 1)
    add(client, 150, 3)
    summary = client.get("/api/summary?month=2026-12").json
    assert summary["balance"] == 4850
    transport = [c for c in summary["categories"] if c["name"] == "Transport"][0]
    assert transport["over_limit"] == False

    add(client, 1, 3)
    summary = client.get("/api/summary?month=2026-12").json
    transport = [c for c in summary["categories"] if c["name"] == "Transport"][0]
    assert transport["over_limit"] == True


def test_categories(client):
    response = client.post("/api/categories", json={"name": "Books", "type": "expense"})
    assert response.status_code == 201
    assert client.post("/api/categories", json={"name": "Books", "type": "expense"}).status_code == 409
    assert client.put("/api/categories/5", json={"monthly_limit": 50}).json["monthly_limit"] == 50

    add(client, 10, 5)
    assert client.delete("/api/categories/5").status_code == 409
    client.delete("/api/transactions/1")
    assert client.delete("/api/categories/5").status_code == 204
