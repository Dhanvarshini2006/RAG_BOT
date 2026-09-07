import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "Smart Document RAG Assistant" in data["app"]

import uuid

def test_auth_flow():
    # Register test user with unique email to prevent collision with persistent db
    unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    reg_data = {
        "full_name": "Test Engineer",
        "email": unique_email,
        "password": "SecretPassword123"
    }
    response = client.post("/api/v1/auth/register", json=reg_data)
    assert response.status_code == 200

    # Login
    login_data = {
        "username": unique_email,
        "password": "SecretPassword123"
    }
    response = client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 200
    token = response.json().get("access_token")
    assert token is not None

    # Get profile with bearer token
    headers = {"Authorization": f"Bearer {token}"}
    res_me = client.get("/api/v1/auth/me", headers=headers)
    assert res_me.status_code == 200
    assert res_me.json()["email"] == unique_email
