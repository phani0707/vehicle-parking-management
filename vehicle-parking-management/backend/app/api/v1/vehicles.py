"""
Vehicle management routes: register, list, search, update, delete.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.vehicle import VehicleCreate, VehicleResponse, VehicleUpdate
from app.services.vehicle_service import VehicleService

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.post(
    "/",
    response_model=VehicleResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_vehicle(
    data: VehicleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> VehicleResponse:
    """Register a new car or bike."""
    vehicle = VehicleService(db).register_vehicle(data)
    return VehicleResponse.model_validate(vehicle)


@router.get("/", response_model=PaginatedResponse[VehicleResponse])
def list_vehicles(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    vehicle_type: Optional[str] = Query(default=None, pattern="^(car|bike)$"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PaginatedResponse[VehicleResponse]:
    """List registered vehicles with pagination and optional vehicle type filter."""
    return VehicleService(db).list_vehicles(
        page=page, page_size=page_size, vehicle_type=vehicle_type
    )


@router.get("/search", response_model=PaginatedResponse[VehicleResponse])
def search_vehicles(
    q: str = Query(..., min_length=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PaginatedResponse[VehicleResponse]:
    """Search registered vehicles by registration number or owner name."""
    return VehicleService(db).search_vehicles(query=q, page=page, page_size=page_size)


@router.get("/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle(
    vehicle_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> VehicleResponse:
    """Get details of a single registered vehicle."""
    vehicle = VehicleService(db).get_vehicle(vehicle_id)
    return VehicleResponse.model_validate(vehicle)


@router.put("/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle(
    vehicle_id: UUID,
    data: VehicleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> VehicleResponse:
    """Update owner details for a registered vehicle."""
    vehicle = VehicleService(db).update_vehicle(vehicle_id, data)
    return VehicleResponse.model_validate(vehicle)


@router.delete("/{vehicle_id}", response_model=MessageResponse)
def delete_vehicle(
    vehicle_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> MessageResponse:
    """Delete a registered vehicle record."""
    VehicleService(db).delete_vehicle(vehicle_id)
    return MessageResponse(message="Vehicle deleted successfully.")
