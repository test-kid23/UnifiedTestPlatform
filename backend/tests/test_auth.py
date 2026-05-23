import pytest
from httpx import AsyncClient


class TestAuthAPI:
    """Authentication API tests — register, login, /me"""

    @pytest.mark.asyncio
    async def test_register(self, client: AsyncClient) -> None:
        payload = {
            "username": "testuser1",
            "email": "testuser1@example.com",
            "password": "securepassword123",
        }
        response = await client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"
        assert data["data"]["user"]["username"] == "testuser1"
        assert data["data"]["user"]["email"] == "testuser1@example.com"
        assert "password" not in data["data"]["user"]

    @pytest.mark.asyncio
    async def test_login(self, client: AsyncClient) -> None:
        # Register first
        payload = {
            "username": "testuser2",
            "email": "testuser2@example.com",
            "password": "securepassword123",
        }
        await client.post("/api/v1/auth/register", json=payload)

        # Now login
        login_payload = {"username": "testuser2", "password": "securepassword123"}
        response = await client.post("/api/v1/auth/login", json=login_payload)
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]
        assert data["data"]["user"]["username"] == "testuser2"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient) -> None:
        # Register first
        payload = {
            "username": "testuser3",
            "email": "testuser3@example.com",
            "password": "securepassword123",
        }
        await client.post("/api/v1/auth/register", json=payload)

        # Try login with wrong password
        login_payload = {"username": "testuser3", "password": "wrongpassword"}
        response = await client.post("/api/v1/auth/login", json=login_payload)
        assert response.status_code == 401

        data = response.json()
        assert data["code"] == 401

    @pytest.mark.asyncio
    async def test_register_duplicate(self, client: AsyncClient) -> None:
        payload = {
            "username": "testuser4",
            "email": "testuser4@example.com",
            "password": "securepassword123",
        }
        # First registration
        response1 = await client.post("/api/v1/auth/register", json=payload)
        assert response1.status_code == 200

        # Duplicate registration
        response2 = await client.post("/api/v1/auth/register", json=payload)
        assert response2.status_code == 409

        data = response2.json()
        assert data["code"] == 409

    @pytest.mark.asyncio
    async def test_me(self, client: AsyncClient) -> None:
        # Register first to get token
        payload = {
            "username": "testuser5",
            "email": "testuser5@example.com",
            "password": "securepassword123",
        }
        register_resp = await client.post("/api/v1/auth/register", json=payload)
        token = register_resp.json()["data"]["access_token"]

        # Get /me with token
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert data["data"]["username"] == "testuser5"
        assert data["data"]["email"] == "testuser5@example.com"

    @pytest.mark.asyncio
    async def test_me_no_token(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401

        data = response.json()
        assert data["code"] == 401
