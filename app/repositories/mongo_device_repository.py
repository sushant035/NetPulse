from copy import deepcopy

from pymongo.errors import DuplicateKeyError

from app.services.device_service import DeviceAlreadyExistsError


class MongoDeviceRepository:
    def __init__(self, db):
        self.devices = db.devices
        self.alerts = db.alerts

    def add_device(self, device):
        document = deepcopy(device)
        document.setdefault("location", None)
        try:
            self.devices.insert_one(document)
        except DuplicateKeyError as exc:
            raise DeviceAlreadyExistsError(device["device_id"]) from exc
        document.pop("_id", None)
        return deepcopy(document)

    def list_devices(self):
        from app.db.collections import serialize_device

        return [serialize_device(document) for document in self.devices.find({}, {"_id": 0})]

    def get_device(self, device_id):
        from app.db.collections import serialize_device

        return serialize_device(self.devices.find_one({"device_id": device_id}, {"_id": 0}))

    def update_status(self, device_id, status):
        from app.db.collections import serialize_device

        document = self.devices.find_one_and_update(
            {"device_id": device_id},
            {"$set": {"status": status}},
            return_document=True,
            projection={"_id": 0},
        )
        return serialize_device(document)

    def save_alert(self, alert):
        document = deepcopy(alert)
        self.alerts.insert_one(document)
        document.pop("_id", None)
        return deepcopy(document)

    def list_alerts(self):
        return [
            {"device_id": row["device_id"], "message": row["message"], "timestamp": row["timestamp"]}
            for row in self.alerts.find({}, {"_id": 0}).sort("timestamp", 1)
        ]
