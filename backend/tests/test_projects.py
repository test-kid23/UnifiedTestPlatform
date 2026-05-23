import pytest
from httpx import AsyncClient


async def _register_and_login(
    client: AsyncClient, username: str, email: str
) -> str:
    """Helper: register a user and return an access token."""
    payload = {
        "username": username,
        "email": email,
        "password": "securepassword123",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    return str(response.json()["data"]["access_token"])


class TestProjectAPI:
    """Project API tests — CRUD + member management + namespace permissions."""

    @pytest.mark.asyncio
    async def test_create_project(self, client: AsyncClient) -> None:
        token = await _register_and_login(client, "projuser1", "projuser1@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        payload = {"name": "My Project", "description": "A test project"}
        response = await client.post("/api/v1/projects", json=payload, headers=headers)
        assert response.status_code == 201

        data = response.json()
        assert data["code"] == 0
        assert data["data"]["name"] == "My Project"
        assert data["data"]["description"] == "A test project"
        assert data["data"]["owner_id"] is not None
        assert "id" in data["data"]
        assert "created_at" in data["data"]
        assert "updated_at" in data["data"]

    @pytest.mark.asyncio
    async def test_list_projects(self, client: AsyncClient) -> None:
        token = await _register_and_login(client, "projuser2", "projuser2@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        # Create 2 projects
        await client.post("/api/v1/projects", json={"name": "Project A"}, headers=headers)
        await client.post("/api/v1/projects", json={"name": "Project B"}, headers=headers)

        response = await client.get("/api/v1/projects", headers=headers)
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert len(data["data"]) == 2
        names = {p["name"] for p in data["data"]}
        assert names == {"Project A", "Project B"}

    @pytest.mark.asyncio
    async def test_get_project_detail(self, client: AsyncClient) -> None:
        token = await _register_and_login(client, "projuser3", "projuser3@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        # Create a project
        create_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Detail Project", "description": "for detail test"},
            headers=headers,
        )
        project_id = create_resp.json()["data"]["id"]

        # Get by ID
        response = await client.get(f"/api/v1/projects/{project_id}", headers=headers)
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert data["data"]["id"] == project_id
        assert data["data"]["name"] == "Detail Project"
        assert data["data"]["description"] == "for detail test"

    @pytest.mark.asyncio
    async def test_non_member_cannot_access(self, client: AsyncClient) -> None:
        token1 = await _register_and_login(client, "projuser4a", "projuser4a@example.com")
        token2 = await _register_and_login(client, "projuser4b", "projuser4b@example.com")

        headers1 = {"Authorization": f"Bearer {token1}"}
        headers2 = {"Authorization": f"Bearer {token2}"}

        # User1 creates a project
        create_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Private Project"},
            headers=headers1,
        )
        project_id = create_resp.json()["data"]["id"]

        # User2 tries to access user1's project → 403
        response = await client.get(
            f"/api/v1/projects/{project_id}", headers=headers2
        )
        assert response.status_code == 403
        data = response.json()
        assert data["code"] == 403

    @pytest.mark.asyncio
    async def test_add_member(self, client: AsyncClient) -> None:
        token1 = await _register_and_login(client, "projuser5a", "projuser5a@example.com")
        token2 = await _register_and_login(client, "projuser5b", "projuser5b@example.com")

        headers1 = {"Authorization": f"Bearer {token1}"}
        headers2 = {"Authorization": f"Bearer {token2}"}

        # User1 creates a project (auto-added as owner)
        create_resp = await client.post(
            "/api/v1/projects",
            json={"name": "Team Project"},
            headers=headers1,
        )
        project_id = create_resp.json()["data"]["id"]

        # User1 adds user2 as editor
        add_member_resp = await client.post(
            f"/api/v1/projects/{project_id}/members",
            json={"user_id": 2, "role": "editor"},
            headers=headers1,
        )
        assert add_member_resp.status_code == 201
        member_data = add_member_resp.json()
        assert member_data["data"]["role"] == "editor"
        assert member_data["data"]["user_id"] == 2

        # User2 can now access the project
        response = await client.get(
            f"/api/v1/projects/{project_id}", headers=headers2
        )
        assert response.status_code == 200

        # Verify member list
        members_resp = await client.get(
            f"/api/v1/projects/{project_id}/members", headers=headers1
        )
        assert members_resp.status_code == 200
        members = members_resp.json()["data"]
        assert len(members) == 2
