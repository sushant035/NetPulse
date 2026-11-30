from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import NETPULSE_STORAGE
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import router
from app.services.device_service import DeviceService


repository = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global repository
    if NETPULSE_STORAGE == "mysql":
        from app.db.session import SessionLocal
        from app.repositories.mysql_device_repository import MySqlDeviceRepository

        mysql_session = SessionLocal()
        repository = MySqlDeviceRepository(mysql_session)
    elif NETPULSE_STORAGE == "mongodb":
        from app.db.collections import ensure_indexes
        from app.db.mongo import close_mongo_client, get_db
        from app.repositories.mongo_device_repository import MongoDeviceRepository

        database = get_db()
        ensure_indexes(database)
        repository = MongoDeviceRepository(database)
    else:
        repository = InMemoryDeviceRepository()

    app.state.repository = repository
    try:
        yield
    finally:
        if NETPULSE_STORAGE == "mysql":
            mysql_session.close()
        elif NETPULSE_STORAGE == "mongodb":
            close_mongo_client()


app = FastAPI(title="NetPulse Network Monitoring", lifespan=lifespan)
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
