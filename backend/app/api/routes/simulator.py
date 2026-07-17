from fastapi import APIRouter, Depends, Query

from backend.app.api.deps import get_store, validate_horizon
from backend.app.core.state import ModelStore
from backend.app.schemas.simulator import SimulatorResponse
from backend.app.services import simulator_service

router = APIRouter()


@router.get("/response-curves", response_model=SimulatorResponse)
def read_response_curves(horizon: int = Query(30),
                         store: ModelStore = Depends(get_store)) -> SimulatorResponse:
    validate_horizon(store, horizon)
    return simulator_service.get_curves(store, horizon)
