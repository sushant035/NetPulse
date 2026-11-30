from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import router
from app.services.device_service import DeviceService


repository = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global repository
    repository = InMemoryDeviceRepository()
    app.state.repository = repository
    try:
        yield
    finally:
        repository = None


app = FastAPI(title="NetPulse FastAPI", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


def get_device_service():
    return DeviceService(app.state.repository)
