import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from httpx import ASGITransport, AsyncClient

from app.database import Base, engine
from app.main import app


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


async def register_and_login(client, username="madhav", email="madhav@example.com"):
    register_response = await client.post(
        "/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "strong-password",
            "full_name": "Madhav",
        },
    )
    assert register_response.status_code == 200

    login_response = await client.post(
        "/auth/login",
        json={"username": username, "password": "strong-password"},
    )
    assert login_response.status_code == 200
    return {"Authorization": f"Bearer {login_response.json()['access_token']}"}


@pytest.mark.anyio
async def test_user_can_register_login_and_read_profile(client):
    headers = await register_and_login(client)

    response = await client.get("/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["username"] == "madhav"
    assert response.json()["is_active"] is True


@pytest.mark.anyio
async def test_transaction_filters_and_summary(client):
    headers = await register_and_login(client)
    transactions = [
        {"amount": 100, "transaction_type": "credit", "description": "salary"},
        {"amount": 25, "transaction_type": "debit", "description": "coffee"},
        {
            "amount": 40,
            "transaction_type": "transfer",
            "description": "split bill",
            "sender_account": "acc-1",
            "recipient_account": "acc-2",
        },
    ]

    for payload in transactions:
        response = await client.post("/transactions/", json=payload, headers=headers)
        assert response.status_code == 200

    filtered = await client.get(
        "/transactions/?transaction_type=credit&min_amount=50",
        headers=headers,
    )
    summary = await client.get("/transactions/summary", headers=headers)

    assert filtered.status_code == 200
    assert [item["description"] for item in filtered.json()] == ["salary"]
    assert summary.status_code == 200
    assert summary.json()["total_transactions"] == 3
    assert summary.json()["pending_transactions"] == 3
    assert summary.json()["cancelled_transactions"] == 0


@pytest.mark.anyio
async def test_transfer_requires_sender_and_recipient_accounts(client):
    headers = await register_and_login(client)

    response = await client.post(
        "/transactions/",
        json={"amount": 40, "transaction_type": "transfer"},
        headers=headers,
    )

    assert response.status_code == 422
    assert "Transfers require sender_account and recipient_account" in str(response.json()["detail"])


@pytest.mark.anyio
async def test_amount_range_validation(client):
    headers = await register_and_login(client)

    response = await client.get(
        "/transactions/?min_amount=100&max_amount=10",
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "min_amount cannot be greater than max_amount"


@pytest.mark.anyio
async def test_duplicate_registration_is_rejected(client):
    await register_and_login(client)

    response = await client.post(
        "/auth/register",
        json={
            "username": "madhav",
            "email": "madhav@example.com",
            "password": "strong-password",
            "full_name": "Madhav Again",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Username or email already registered"


@pytest.mark.anyio
async def test_cancel_transaction_writes_audit_log(client):
    headers = await register_and_login(client)
    created = await client.post(
        "/transactions/",
        json={"amount": 25, "transaction_type": "debit", "description": "coffee"},
        headers=headers,
    )
    transaction_id = created.json()["id"]

    cancelled = await client.delete(f"/transactions/{transaction_id}", headers=headers)
    logs = await client.get(f"/transactions/{transaction_id}/logs", headers=headers)

    assert cancelled.status_code == 200
    assert cancelled.json()["message"] == "Transaction cancelled successfully"
    assert logs.status_code == 200
    assert logs.json()[0]["action"] == "cancelled"
    assert logs.json()[0]["old_status"] == "pending"
    assert logs.json()[0]["new_status"] == "cancelled"
