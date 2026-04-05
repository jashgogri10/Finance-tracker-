"""Aggregates all v1 API routers into a single mountable router."""

from fastapi import APIRouter

from app.api.v1 import analytics, auth, transactions, users

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(transactions.router)
api_router.include_router(analytics.router)
