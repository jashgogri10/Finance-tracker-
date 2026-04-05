"""Integration tests for the /analytics endpoints, validating RBAC access."""

import pytest
from httpx import AsyncClient

_INCOME_PAYLOAD = {
    "amount": 5000.00,
    "type": "income",
    "category": "salary",
    "date": "2024-03-10",
    "description": "Monthly salary",
}

_EXPENSE_PAYLOAD = {
    "amount": 1200.00,
    "type": "expense",
    "category": "housing",
    "date": "2024-03-15",
    "description": "Rent",
}


async def _seed_transactions(client: AsyncClient, headers: dict) -> None:
    """Helper: seed income + expense transactions for a user."""
    await client.post("/api/v1/transactions/", json=_INCOME_PAYLOAD, headers=headers)
    await client.post("/api/v1/transactions/", json=_EXPENSE_PAYLOAD, headers=headers)


@pytest.mark.asyncio
async def test_viewer_cannot_access_analytics(
    client: AsyncClient,
    viewer_headers: dict,
) -> None:
    """Viewers are denied access to all analytics endpoints (403)."""
    for path in ["/balance", "/breakdown", "/monthly", "/dashboard"]:
        resp = await client.get(f"/api/v1/analytics{path}", headers=viewer_headers)
        assert resp.status_code == 403, f"Expected 403 for {path}, got {resp.status_code}"


@pytest.mark.asyncio
async def test_analyst_can_access_balance(
    client: AsyncClient,
    analyst_headers: dict,
) -> None:
    """Analyst can retrieve the balance summary."""
    await _seed_transactions(client, analyst_headers)
    resp = await client.get("/api/v1/analytics/balance", headers=analyst_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_income"] == 5000.00
    assert data["total_expenses"] == 1200.00
    assert data["net_balance"] == 3800.00


@pytest.mark.asyncio
async def test_analyst_can_access_category_breakdown(
    client: AsyncClient,
    analyst_headers: dict,
) -> None:
    """Analyst receives a non-empty category breakdown for expenses."""
    await _seed_transactions(client, analyst_headers)
    resp = await client.get(
        "/api/v1/analytics/breakdown?type=expense",
        headers=analyst_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["category"] == "housing"
    assert data[0]["total"] == 1200.00
    assert data[0]["percentage"] == 100.0


@pytest.mark.asyncio
async def test_analyst_can_access_monthly_summaries(
    client: AsyncClient,
    analyst_headers: dict,
) -> None:
    """Analyst receives monthly summaries grouped by calendar month."""
    await _seed_transactions(client, analyst_headers)
    resp = await client.get(
        "/api/v1/analytics/monthly?year=2024",
        headers=analyst_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    march = next((m for m in data if m["year"] == 2024 and m["month"] == 3), None)
    assert march is not None
    assert march["total_income"] == 5000.00
    assert march["total_expenses"] == 1200.00


@pytest.mark.asyncio
async def test_admin_can_access_full_dashboard(
    client: AsyncClient,
    admin_headers: dict,
) -> None:
    """Admin receives the full analytics dashboard with all sections populated."""
    await _seed_transactions(client, admin_headers)
    resp = await client.get("/api/v1/analytics/dashboard", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "balance" in data
    assert "income_breakdown" in data
    assert "expense_breakdown" in data
    assert "monthly_summaries" in data
    assert data["balance"]["net_balance"] == 3800.00


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    """Health check endpoint is publicly accessible and returns OK."""
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
