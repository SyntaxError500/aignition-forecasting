from fastapi import APIRouter, Depends, Query

from backend.app.api.deps import get_store, validate_horizon
from backend.app.core.state import ModelStore
from backend.app.schemas.allocation import AllocationResponse
from backend.app.services import allocation_service

router = APIRouter()


@router.get("/allocation", response_model=AllocationResponse)
def read_allocation(horizon: int = Query(30),
                    store: ModelStore = Depends(get_store)) -> AllocationResponse:
    validate_horizon(store, horizon)
    return allocation_service.get_allocation(store, horizon)
