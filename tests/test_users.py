"""Integration tests for the /users admin endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_admin_can_list_users(
    client: AsyncClient,
    admin_headers: dict,
    viewer_user,
) -> None:
    """Admin can list all users."""
    resp = await client.get("/api/v1/users/", headers=admin_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_viewer_cannot_list_users(
    client: AsyncClient,
    viewer_headers: dict,
) -> None:
    """Viewer is denied access to the user list (403)."""
    resp = await client.get("/api/v1/users/", headers=viewer_headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_analyst_cannot_list_users(
    client: AsyncClient,
    analyst_headers: dict,
) -> None:
    """Analyst is denied access to the user list (403)."""
    resp = await client.get("/api/v1/users/", headers=analyst_headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_update_user_role(
    client: AsyncClient,
    admin_headers: dict,
    viewer_user,
) -> None:
    """Admin can elevate a Viewer to Analyst role."""
    resp = await client.patch(
        f"/api/v1/users/{viewer_user.id}",
        json={"role": "analyst"},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "analyst"


@pytest.mark.asyncio
async def test_admin_cannot_delete_self(
    client: AsyncClient,
    admin_headers: dict,
    admin_user,
) -> None:
    """Admin cannot delete their own account (403)."""
    resp = await client.delete(
        f"/api/v1/users/{admin_user.id}",
        headers=admin_headers,
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_delete_another_user(
    client: AsyncClient,
    admin_headers: dict,
    viewer_user,
) -> None:
    """Admin can delete another user's account (204)."""
    resp = await client.delete(
        f"/api/v1/users/{viewer_user.id}",
        headers=admin_headers,
    )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_get_nonexistent_user_returns_404(
    client: AsyncClient,
    admin_headers: dict,
) -> None:
    """Fetching a user that doesn't exist returns 404."""
    resp = await client.get("/api/v1/users/99999", headers=admin_headers)
    assert resp.status_code == 404
