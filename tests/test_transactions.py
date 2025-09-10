import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models import Transaction, TransactionLog


def test_create_transaction_success(client: TestClient, auth_headers, test_user):
    """Test successful transaction creation"""
    transaction_data = {
        "amount": 150.0,
        "transaction_type": "debit",
        "description": "Test transaction",
        "recipient_account": "ACC123"
    }
    
    response = client.post("/transactions/", json=transaction_data, headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == 150.0
    assert data["transaction_type"] == "debit"
    assert data["description"] == "Test transaction"
    assert data["user_id"] == test_user.id
    assert data["status"] == "pending"
    assert "reference_id" in data


def test_create_transaction_invalid_amount(client: TestClient, auth_headers):
    """Test transaction creation with invalid amount"""
    transaction_data = {
        "amount": -50.0,  # Negative amount
        "transaction_type": "debit",
        "description": "Invalid transaction"
    }
    
    response = client.post("/transactions/", json=transaction_data, headers=auth_headers)
    
    assert response.status_code == 400
    assert "Amount must be greater than 0" in response.json()["detail"]


def test_create_transaction_zero_amount(client: TestClient, auth_headers):
    """Test transaction creation with zero amount"""
    transaction_data = {
        "amount": 0.0,
        "transaction_type": "debit",
        "description": "Zero amount transaction"
    }
    
    response = client.post("/transactions/", json=transaction_data, headers=auth_headers)
    
    assert response.status_code == 400
    assert "Amount must be greater than 0" in response.json()["detail"]


def test_create_transaction_unauthorized(client: TestClient):
    """Test transaction creation without authentication"""
    transaction_data = {
        "amount": 100.0,
        "transaction_type": "debit",
        "description": "Unauthorized transaction"
    }
    
    response = client.post("/transactions/", json=transaction_data)
    
    assert response.status_code == 401


def test_get_transactions_success(client: TestClient, auth_headers, test_user, db_session):
    """Test getting user transactions"""
    # Create some test transactions
    for i in range(3):
        transaction = Transaction(
            user_id=test_user.id,
            amount=100.0 + i * 10,
            transaction_type="debit",
            status="pending",
            description=f"Test transaction {i}",
            reference_id=f"TXN_TEST{i}"
        )
        db_session.add(transaction)
    db_session.commit()
    
    response = client.get("/transactions/", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    assert all(t["user_id"] == test_user.id for t in data)


def test_get_transactions_pagination(client: TestClient, auth_headers, test_user, db_session):
    """Test transaction pagination"""
    # Create 5 test transactions
    for i in range(5):
        transaction = Transaction(
            user_id=test_user.id,
            amount=100.0 + i * 10,
            transaction_type="debit",
            status="pending",
            description=f"Test transaction {i}",
            reference_id=f"TXN_TEST{i}"
        )
        db_session.add(transaction)
    db_session.commit()
    
    # Test first page
    response = client.get("/transactions/?skip=0&limit=2", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    
    # Test second page
    response = client.get("/transactions/?skip=2&limit=2", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_get_transaction_by_id_success(client: TestClient, auth_headers, test_transaction):
    """Test getting specific transaction by ID"""
    response = client.get(f"/transactions/{test_transaction.id}", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_transaction.id
    assert data["amount"] == test_transaction.amount


def test_get_transaction_by_id_not_found(client: TestClient, auth_headers):
    """Test getting non-existent transaction"""
    response = client.get("/transactions/99999", headers=auth_headers)
    
    assert response.status_code == 404
    assert "Transaction not found" in response.json()["detail"]


def test_get_transaction_by_id_unauthorized(client: TestClient, test_transaction, test_user2, db_session):
    """Test getting transaction belonging to different user"""
    # Login as different user
    login_response = client.post(
        "/auth/login",
        data={"username": "testuser2", "password": "testpassword2"}
    )
    auth_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    
    response = client.get(f"/transactions/{test_transaction.id}", headers=auth_headers)
    
    assert response.status_code == 404  # Should not find transaction from other user


def test_update_transaction_success(client: TestClient, auth_headers, test_transaction):
    """Test successful transaction update"""
    update_data = {
        "status": "completed",
        "description": "Updated description"
    }
    
    response = client.put(
        f"/transactions/{test_transaction.id}",
        json=update_data,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["description"] == "Updated description"


def test_update_transaction_not_found(client: TestClient, auth_headers):
    """Test updating non-existent transaction"""
    update_data = {"status": "completed"}
    
    response = client.put("/transactions/99999", json=update_data, headers=auth_headers)
    
    assert response.status_code == 404
    assert "Transaction not found" in response.json()["detail"]


def test_delete_transaction_success(client: TestClient, auth_headers, test_transaction):
    """Test successful transaction deletion (cancellation)"""
    response = client.delete(f"/transactions/{test_transaction.id}", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Transaction cancelled successfully"


def test_delete_transaction_not_found(client: TestClient, auth_headers):
    """Test deleting non-existent transaction"""
    response = client.delete("/transactions/99999", headers=auth_headers)
    
    assert response.status_code == 404
    assert "Transaction not found" in response.json()["detail"]


def test_get_transaction_summary(client: TestClient, auth_headers, test_user, db_session):
    """Test getting transaction summary"""
    # Create transactions with different statuses
    transactions = [
        Transaction(user_id=test_user.id, amount=100.0, transaction_type="debit", status="pending", reference_id="TXN1"),
        Transaction(user_id=test_user.id, amount=200.0, transaction_type="credit", status="completed", reference_id="TXN2"),
        Transaction(user_id=test_user.id, amount=150.0, transaction_type="debit", status="failed", reference_id="TXN3"),
    ]
    
    for transaction in transactions:
        db_session.add(transaction)
    db_session.commit()
    
    response = client.get("/transactions/summary", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["total_transactions"] == 3
    assert data["total_amount"] == 450.0
    assert data["pending_transactions"] == 1
    assert data["completed_transactions"] == 1
    assert data["failed_transactions"] == 1


def test_get_transaction_logs(client: TestClient, auth_headers, test_transaction, db_session):
    """Test getting transaction logs"""
    # Create some logs for the transaction
    log1 = TransactionLog(
        transaction_id=test_transaction.id,
        action="created",
        details="Transaction created"
    )
    log2 = TransactionLog(
        transaction_id=test_transaction.id,
        action="updated",
        details="Status updated",
        old_status="pending",
        new_status="completed"
    )
    
    db_session.add(log1)
    db_session.add(log2)
    db_session.commit()
    
    response = client.get(f"/transactions/{test_transaction.id}/logs", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["action"] == "updated"  # Should be ordered by created_at desc
    assert data[1]["action"] == "created"


def test_get_transaction_logs_not_found(client: TestClient, auth_headers):
    """Test getting logs for non-existent transaction"""
    response = client.get("/transactions/99999/logs", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 0  # Should return empty list for non-existent transaction
