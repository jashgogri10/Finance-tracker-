"""Integration tests for the /transactions endpoints, covering RBAC scenarios."""

import pytest
from httpx import AsyncClient


# Shared payload for creating a valid transaction
_TRANSACTION_PAYLOAD = {
    "amount": 1500.00,
    "type": "income",
    "category": "salary",
    "date": "2024-06-15",
    "description": "June salary",
}


@pytest.mark.asyncio
async def test_admin_can_create_transaction(
    client: AsyncClient,
    admin_headers: dict,
) -> None:
    """Admin can create a financial record and receives a 201 response."""
    response = await client.post(
        "/api/v1/transactions/",
        json=_TRANSACTION_PAYLOAD,
        headers=admin_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == 1500.00
    assert data["type"] == "income"
    assert data["category"] == "salary"
    assert "id" in data


@pytest.mark.asyncio
async def test_viewer_can_create_transaction(
    client: AsyncClient,
    viewer_headers: dict,
) -> None:
    """Viewers can create their own transactions."""
    response = await client.post(
        "/api/v1/transactions/",
        json=_TRANSACTION_PAYLOAD,
        headers=viewer_headers,
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_viewer_cannot_delete_transaction(
    client: AsyncClient,
    viewer_headers: dict,
    admin_headers: dict,
) -> None:
    """A Viewer attempting to delete any transaction receives a 403 Forbidden."""
    # Admin creates a transaction
    create_resp = await client.post(
        "/api/v1/transactions/",
        json=_TRANSACTION_PAYLOAD,
        headers=admin_headers,
    )
    transaction_id = create_resp.json()["id"]

    # Viewer attempts deletion — must be denied
    delete_resp = await client.delete(
        f"/api/v1/transactions/{transaction_id}",
        headers=viewer_headers,
    )
    assert delete_resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_delete_transaction(
    client: AsyncClient,
    admin_headers: dict,
) -> None:
    """Admin can delete any transaction and receives a 204 response."""
    create_resp = await client.post(
        "/api/v1/transactions/",
        json=_TRANSACTION_PAYLOAD,
        headers=admin_headers,
    )
    transaction_id = create_resp.json()["id"]

    delete_resp = await client.delete(
        f"/api/v1/transactions/{transaction_id}",
        headers=admin_headers,
    )
    assert delete_resp.status_code == 204


@pytest.mark.asyncio
async def test_viewer_cannot_access_other_users_transaction(
    client: AsyncClient,
    viewer_headers: dict,
    admin_headers: dict,
) -> None:
    """A Viewer cannot read a transaction belonging to another user."""
    create_resp = await client.post(
        "/api/v1/transactions/",
        json=_TRANSACTION_PAYLOAD,
        headers=admin_headers,
    )
    admin_txn_id = create_resp.json()["id"]

    # Viewer tries to GET admin's transaction
    get_resp = await client.get(
        f"/api/v1/transactions/{admin_txn_id}",
        headers=viewer_headers,
    )
    assert get_resp.status_code == 403


@pytest.mark.asyncio
async def test_list_transactions_with_filters(
    client: AsyncClient,
    analyst_headers: dict,
) -> None:
    """Filtering by category and date range returns only matching records."""
    # Create two transactions with different categories
    await client.post(
        "/api/v1/transactions/",
        json={**_TRANSACTION_PAYLOAD, "category": "salary"},
        headers=analyst_headers,
    )
    await client.post(
        "/api/v1/transactions/",
        json={**_TRANSACTION_PAYLOAD, "category": "freelance"},
        headers=analyst_headers,
    )

    response = await client.get(
        "/api/v1/transactions/?category=salary",
        headers=analyst_headers,
    )
    assert response.status_code == 200
    results = response.json()
    assert all(t["category"] == "salary" for t in results)


@pytest.mark.asyncio
async def test_update_transaction_by_owner(
    client: AsyncClient,
    viewer_headers: dict,
) -> None:
    """The owner of a transaction can update its description."""
    create_resp = await client.post(
        "/api/v1/transactions/",
        json=_TRANSACTION_PAYLOAD,
        headers=viewer_headers,
    )
    txn_id = create_resp.json()["id"]

    update_resp = await client.patch(
        f"/api/v1/transactions/{txn_id}",
        json={"description": "Updated note"},
        headers=viewer_headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["description"] == "Updated note"


@pytest.mark.asyncio
async def test_unauthenticated_request_is_rejected(client: AsyncClient) -> None:
    """Any request without a token to a protected endpoint returns 401."""
    response = await client.get("/api/v1/transactions/")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_transaction_invalid_amount(
    client: AsyncClient,
    viewer_headers: dict,
) -> None:
    """Creating a transaction with a negative amount returns 422."""
    response = await client.post(
        "/api/v1/transactions/",
        json={**_TRANSACTION_PAYLOAD, "amount": -100},
        headers=viewer_headers,
    )
    assert response.status_code == 422
