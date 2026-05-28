"""Test cases API — CRUD + namespace isolation + pagination/filter."""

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


async def _create_project(client: AsyncClient, token: str, name: str) -> int:
    """Helper: create a project and return its ID."""
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.post(
        "/api/v1/projects", json={"name": name}, headers=headers
    )
    assert response.status_code == 201
    return int(response.json()["data"]["id"])


class TestCaseAPI:
    """Case API tests — CRUD + filters + namespace permissions."""

    @pytest.mark.asyncio
    async def test_create_case(self, client: AsyncClient) -> None:
        """Create an API case and verify response fields."""
        token = await _register_and_login(
            client, "caseuser1", "caseuser1@example.com"
        )
        project_id = await _create_project(client, token, "Case Project")
        headers = {"Authorization": f"Bearer {token}"}

        payload = {
            "name": "Test API Case",
            "type": "api",
            "description": "A test API case",
            "yaml_content": "steps:\n  - name: step1",
            "tags": "smoke,p0",
        }
        response = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json=payload,
            headers=headers,
        )
        assert response.status_code == 201

        data = response.json()
        assert data["code"] == 0
        assert data["data"]["name"] == "Test API Case"
        assert data["data"]["type"] == "api"
        assert data["data"]["description"] == "A test API case"
        assert data["data"]["yaml_content"] == "steps:\n  - name: step1"
        assert data["data"]["tags"] == "smoke,p0"
        assert data["data"]["version"] == 1
        assert data["data"]["project_id"] == project_id
        assert data["data"]["id"] is not None
        assert "created_at" in data["data"]
        assert "updated_at" in data["data"]

    @pytest.mark.asyncio
    async def test_list_cases(self, client: AsyncClient) -> None:
        """Create 3 cases, list returns all 3."""
        token = await _register_and_login(
            client, "caseuser2", "caseuser2@example.com"
        )
        project_id = await _create_project(client, token, "List Project")
        headers = {"Authorization": f"Bearer {token}"}

        names = ["Case A", "Case B", "Case C"]
        for i, name in enumerate(names):
            payload = {
                "name": name,
                "type": "api",
                "yaml_content": f"steps:\n  - name: step{i}",
            }
            response = await client.post(
                f"/api/v1/projects/{project_id}/cases",
                json=payload,
                headers=headers,
            )
            assert response.status_code == 201

        response = await client.get(
            f"/api/v1/projects/{project_id}/cases", headers=headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert len(data["data"]["items"]) == 3
        returned_names = {c["name"] for c in data["data"]["items"]}
        assert returned_names == set(names)

    @pytest.mark.asyncio
    async def test_filter_by_type(self, client: AsyncClient) -> None:
        """Create api + ui cases, filter returns only matching type."""
        token = await _register_and_login(
            client, "caseuser3", "caseuser3@example.com"
        )
        project_id = await _create_project(client, token, "Filter Project")
        headers = {"Authorization": f"Bearer {token}"}

        # Create 2 api + 1 ui
        for i in range(2):
            await client.post(
                f"/api/v1/projects/{project_id}/cases",
                json={"name": f"API Case {i}", "type": "api"},
                headers=headers,
            )
        await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "UI Case", "type": "ui"},
            headers=headers,
        )

        # Filter by type=api
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"type": "api"},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 2
        for c in data["data"]["items"]:
            assert c["type"] == "api"

        # Filter by type=ui
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"type": "ui"},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 1
        assert data["data"]["items"][0]["type"] == "ui"

    @pytest.mark.asyncio
    async def test_get_case_detail(self, client: AsyncClient) -> None:
        """Get a single case by ID."""
        token = await _register_and_login(
            client, "caseuser4", "caseuser4@example.com"
        )
        project_id = await _create_project(client, token, "Detail Project")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={
                "name": "Detail Case",
                "type": "api",
                "description": "For detail test",
            },
            headers=headers,
        )
        case_id = create_resp.json()["data"]["id"]

        response = await client.get(
            f"/api/v1/projects/{project_id}/cases/{case_id}",
            headers=headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert data["data"]["id"] == case_id
        assert data["data"]["name"] == "Detail Case"
        assert data["data"]["description"] == "For detail test"

    @pytest.mark.asyncio
    async def test_update_case(self, client: AsyncClient) -> None:
        """Update yaml_content, verify the change is persisted."""
        token = await _register_and_login(
            client, "caseuser5", "caseuser5@example.com"
        )
        project_id = await _create_project(client, token, "Update Project")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={
                "name": "Update Case",
                "type": "api",
                "yaml_content": "steps:\n  - name: old",
                "tags": "smoke",
            },
            headers=headers,
        )
        case_id = create_resp.json()["data"]["id"]

        update_payload = {
            "yaml_content": "steps:\n  - name: new",
            "tags": "regression",
        }
        response = await client.put(
            f"/api/v1/projects/{project_id}/cases/{case_id}",
            json=update_payload,
            headers=headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["code"] == 0
        assert data["data"]["yaml_content"] == "steps:\n  - name: new"
        assert data["data"]["tags"] == "regression"
        # Unchanged fields should stay the same
        assert data["data"]["name"] == "Update Case"
        assert data["data"]["type"] == "api"

    @pytest.mark.asyncio
    async def test_delete_case(self, client: AsyncClient) -> None:
        """Delete a case, verify 404 on subsequent get."""
        token = await _register_and_login(
            client, "caseuser6", "caseuser6@example.com"
        )
        project_id = await _create_project(client, token, "Delete Project")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Delete Me", "type": "api"},
            headers=headers,
        )
        case_id = create_resp.json()["data"]["id"]

        # Delete the case
        del_resp = await client.delete(
            f"/api/v1/projects/{project_id}/cases/{case_id}",
            headers=headers,
        )
        assert del_resp.status_code == 200
        assert del_resp.json()["code"] == 0

        # Verify 404 on get
        get_resp = await client.get(
            f"/api/v1/projects/{project_id}/cases/{case_id}",
            headers=headers,
        )
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_non_member_cannot_access(self, client: AsyncClient) -> None:
        """User B cannot access cases in User A's project."""
        token_a = await _register_and_login(
            client, "caseuser7a", "caseuser7a@example.com"
        )
        token_b = await _register_and_login(
            client, "caseuser7b", "caseuser7b@example.com"
        )

        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # User A creates project + case
        project_id = await _create_project(client, token_a, "Private Cases")
        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Secret Case", "type": "api"},
            headers=headers_a,
        )
        case_id = create_resp.json()["data"]["id"]

        # User B tries to list cases in User A's project → 403
        list_resp = await client.get(
            f"/api/v1/projects/{project_id}/cases", headers=headers_b
        )
        assert list_resp.status_code == 403

        # User B tries to get a specific case → 403
        get_resp = await client.get(
            f"/api/v1/projects/{project_id}/cases/{case_id}",
            headers=headers_b,
        )
        assert get_resp.status_code == 403

        # User B tries to create a case → 403
        create_resp_b = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Intruder", "type": "api"},
            headers=headers_b,
        )
        assert create_resp_b.status_code == 403

    @pytest.mark.asyncio
    async def test_pagination(self, client: AsyncClient) -> None:
        """List with page/size params returns correct page."""
        token = await _register_and_login(
            client, "caseuser8", "caseuser8@example.com"
        )
        project_id = await _create_project(client, token, "Page Project")
        headers = {"Authorization": f"Bearer {token}"}

        # Create 5 cases
        for i in range(5):
            await client.post(
                f"/api/v1/projects/{project_id}/cases",
                json={"name": f"Page Case {i}", "type": "api"},
                headers=headers,
            )

        # Page 1, size 2
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"page": 1, "size": 2},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 2

        # Page 2, size 2
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"page": 2, "size": 2},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 2

        # Page 3, size 2 → should have 1 remaining
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"page": 3, "size": 2},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 1

    @pytest.mark.asyncio
    async def test_search_by_name(self, client: AsyncClient) -> None:
        """Search cases by name keyword."""
        token = await _register_and_login(
            client, "caseuser9", "caseuser9@example.com"
        )
        project_id = await _create_project(client, token, "Search Project")
        headers = {"Authorization": f"Bearer {token}"}

        await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Login Test", "type": "api"},
            headers=headers,
        )
        await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Logout Test", "type": "api"},
            headers=headers,
        )
        await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Signup Flow", "type": "ui"},
            headers=headers,
        )

        # Search for "Login"
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"search": "Login"},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 1
        assert data["data"]["items"][0]["name"] == "Login Test"

    @pytest.mark.asyncio
    async def test_filter_by_tag(self, client: AsyncClient) -> None:
        """Filter cases by tag keyword."""
        token = await _register_and_login(
            client, "caseuser10", "caseuser10@example.com"
        )
        project_id = await _create_project(client, token, "Tag Project")
        headers = {"Authorization": f"Bearer {token}"}

        await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Smoke Case", "type": "api", "tags": "smoke,p0"},
            headers=headers,
        )
        await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Regress Case", "type": "api", "tags": "regression"},
            headers=headers,
        )

        # Filter by tag=smoke
        response = await client.get(
            f"/api/v1/projects/{project_id}/cases",
            params={"tag": "smoke"},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["items"]) == 1
        assert data["data"]["items"][0]["name"] == "Smoke Case"

    @pytest.mark.asyncio
    async def test_create_case_validation(self, client: AsyncClient) -> None:
        """Create case with invalid type should fail."""
        token = await _register_and_login(
            client, "caseuser11", "caseuser11@example.com"
        )
        project_id = await _create_project(client, token, "Validation Project")
        headers = {"Authorization": f"Bearer {token}"}

        # Invalid type
        response = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Bad Case", "type": "invalid"},
            headers=headers,
        )
        assert response.status_code == 422

        # Empty name
        response = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "", "type": "api"},
            headers=headers,
        )
        assert response.status_code == 422


class TestCaseExecution:
    """Single-case execution API tests."""

    @pytest.mark.asyncio
    async def test_execute_case_creates_execution_record(
        self, client: AsyncClient
    ) -> None:
        """Execute a case returns 200 with execution_id and creates DB record."""
        token = await _register_and_login(
            client, "execuser1", "execuser1@example.com"
        )
        project_id = await _create_project(client, token, "Exec Project")
        headers = {"Authorization": f"Bearer {token}"}

        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={
                "name": "Exec Case",
                "type": "api",
                "yaml_content": (
                    "name: Health Check\n"
                    "type: api\n"
                    "steps:\n"
                    "  - name: GET /\n"
                    "    request:\n"
                    "      method: GET\n"
                    "      url: http://localhost:8000/health\n"
                ),
            },
            headers=headers,
        )
        case_id = create_resp.json()["data"]["id"]

        response = await client.post(
            f"/api/v1/projects/{project_id}/cases/{case_id}/execute",
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert data["data"]["execution_id"] > 0
        assert "message" in data["data"]

    @pytest.mark.asyncio
    async def test_execute_case_requires_editor_role(
        self, client: AsyncClient
    ) -> None:
        """Viewer cannot execute a case."""
        token1 = await _register_and_login(
            client, "execuser2a", "execuser2a@example.com"
        )
        token2 = await _register_and_login(
            client, "execuser2b", "execuser2b@example.com"
        )
        headers1 = {"Authorization": f"Bearer {token1}"}
        headers2 = {"Authorization": f"Bearer {token2}"}

        project_id = await _create_project(client, token1, "Editor Project")
        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Editor Case", "type": "api"},
            headers=headers1,
        )
        case_id = create_resp.json()["data"]["id"]

        # Add user2 as viewer
        await client.post(
            f"/api/v1/projects/{project_id}/members",
            json={"user_id": 2, "role": "viewer"},
            headers=headers1,
        )

        response = await client.post(
            f"/api/v1/projects/{project_id}/cases/{case_id}/execute",
            headers=headers2,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_execute_nonexistent_case_returns_404(
        self, client: AsyncClient
    ) -> None:
        """Executing a non-existent case returns 404."""
        token = await _register_and_login(
            client, "execuser3", "execuser3@example.com"
        )
        project_id = await _create_project(client, token, "404 Project")
        headers = {"Authorization": f"Bearer {token}"}

        response = await client.post(
            f"/api/v1/projects/{project_id}/cases/99999/execute",
            headers=headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_non_member_cannot_execute(self, client: AsyncClient) -> None:
        """Non-member cannot execute a case in another user's project."""
        token_a = await _register_and_login(
            client, "execuser4a", "execuser4a@example.com"
        )
        token_b = await _register_and_login(
            client, "execuser4b", "execuser4b@example.com"
        )
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        project_id = await _create_project(client, token_a, "Private Exec")
        create_resp = await client.post(
            f"/api/v1/projects/{project_id}/cases",
            json={"name": "Private Case", "type": "api"},
            headers=headers_a,
        )
        case_id = create_resp.json()["data"]["id"]

        response = await client.post(
            f"/api/v1/projects/{project_id}/cases/{case_id}/execute",
            headers=headers_b,
        )
        assert response.status_code == 403
