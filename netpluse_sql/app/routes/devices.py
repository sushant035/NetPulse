from fastapi import APIRouter, Depends, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

router = APIRouter()


def get_service() -> DeviceService:
    from app.main import get_device_service

    return get_device_service()


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED,
            responses={409: {"description": "Device ID already exists"}})
def register_device(payload: DeviceCreate, service: DeviceService = Depends(get_service)):
    try:
        return service.register(payload.model_dump())
    except DeviceAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=f"Device {exc.args[0]} already exists") from exc


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(service: DeviceService = Depends(get_service)):
    return service.list()


@router.get("/devices/{device_id}", response_model=DeviceResponse,
            responses={404: {"description": "Device not found"}})
def get_device(device_id: str, service: DeviceService = Depends(get_service)):
    try:
        return service.get(device_id)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Device {exc.args[0]} not found") from exc


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse,
              responses={404: {"description": "Device not found"}})
def update_status(device_id: str, payload: StatusUpdate, service: DeviceService = Depends(get_service)):
    try:
        return service.update_status(device_id, payload.status)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Device {exc.args[0]} not found") from exc


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(service: DeviceService = Depends(get_service)):
    return service.list_alerts()


@router.get("/health")
def health():
    return {"status": "ok"}
