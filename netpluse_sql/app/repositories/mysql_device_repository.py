from copy import deepcopy

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import Alert, Device
from app.services.device_service import DeviceAlreadyExistsError


class MySqlDeviceRepository:
    def __init__(self, session):
        self.session = session

    @staticmethod
    def _device_dict(device):
        if device is None:
            return None
        return {
            "device_id": device.device_id,
            "name": device.name,
            "device_type": device.device_type,
            "ip_address": device.ip_address,
            "status": device.status,
        }

    def add_device(self, device):
        try:
            row = Device(**device)
            self.session.add(row)
            self.session.commit()
            self.session.refresh(row)
            return deepcopy(self._device_dict(row))
        except IntegrityError as exc:
            self.session.rollback()
            raise DeviceAlreadyExistsError(device["device_id"]) from exc

    def list_devices(self):
        rows = self.session.scalars(select(Device)).all()
        return [self._device_dict(row) for row in rows]

    def get_device(self, device_id):
        row = self.session.scalar(select(Device).where(Device.device_id == device_id))
        return deepcopy(self._device_dict(row))

    def update_status(self, device_id, status):
        row = self.session.scalar(select(Device).where(Device.device_id == device_id))
        if row is None:
            return None
        row.status = status
        self.session.commit()
        self.session.refresh(row)
        return deepcopy(self._device_dict(row))

    def save_alert(self, alert):
        row = Alert(device_id=alert["device_id"], message=alert["message"], timestamp=alert["timestamp"])
        self.session.add(row)
        self.session.commit()
        self.session.refresh(row)
        return deepcopy({"device_id": row.device_id, "message": row.message, "timestamp": row.timestamp})

    def list_alerts(self):
        rows = self.session.scalars(select(Alert).order_by(Alert.timestamp)).all()
        return [{"device_id": row.device_id, "message": row.message, "timestamp": row.timestamp} for row in rows]
