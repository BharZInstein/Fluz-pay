import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models import User


def test_register_success(client: TestClient, db_session: Session):
    """Test successful user registration"""
    user_data = {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "newpassword",
        "full_name": "New User"
    }
    
    response = client.post("/auth/register", json=user_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "newuser"
    assert data["email"] == "newuser@example.com"
    assert data["full_name"] == "New User"
    assert "id" in data
    assert "created_at" in data


def test_register_duplicate_username(client: TestClient, test_user):
    """Test registration with duplicate username"""
    user_data = {
        "username": "testuser",  # Same as test_user
        "email": "different@example.com",
        "password": "password",
        "full_name": "Different User"
    }
    
    response = client.post("/auth/register", json=user_data)
    
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]


def test_register_duplicate_email(client: TestClient, test_user):
    """Test registration with duplicate email"""
    user_data = {
        "username": "differentuser",
        "email": "test@example.com",  # Same as test_user
        "password": "password",
        "full_name": "Different User"
    }
    
    response = client.post("/auth/register", json=user_data)
    
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]


def test_login_success(client: TestClient, test_user):
    """Test successful login"""
    login_data = {
        "username": "testuser",
        "password": "testpassword"
    }
    
    response = client.post("/auth/login", data=login_data)
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_username(client: TestClient):
    """Test login with invalid username"""
    login_data = {
        "username": "nonexistent",
        "password": "password"
    }
    
    response = client.post("/auth/login", data=login_data)
    
    assert response.status_code == 401
    assert "Incorrect username or password" in response.json()["detail"]


def test_login_invalid_password(client: TestClient, test_user):
    """Test login with invalid password"""
    login_data = {
        "username": "testuser",
        "password": "wrongpassword"
    }
    
    response = client.post("/auth/login", data=login_data)
    
    assert response.status_code == 401
    assert "Incorrect username or password" in response.json()["detail"]


def test_get_current_user_success(client: TestClient, auth_headers, test_user):
    """Test getting current user info with valid token"""
    response = client.get("/auth/me", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == test_user.username
    assert data["email"] == test_user.email


def test_get_current_user_invalid_token(client: TestClient):
    """Test getting current user info with invalid token"""
    headers = {"Authorization": "Bearer invalid_token"}
    response = client.get("/auth/me", headers=headers)
    
    assert response.status_code == 401


def test_get_current_user_no_token(client: TestClient):
    """Test getting current user info without token"""
    response = client.get("/auth/me")
    
    assert response.status_code == 401
