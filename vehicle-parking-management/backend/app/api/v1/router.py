"""
Aggregated API v1 router combining auth, vehicles, parking, and reports.
"""

from fastapi import APIRouter

from app.api.v1 import auth, parking, payments, reports, vehicles

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(vehicles.router)
api_v1_router.include_router(parking.router)
api_v1_router.include_router(payments.router)
api_v1_router.include_router(reports.router)
