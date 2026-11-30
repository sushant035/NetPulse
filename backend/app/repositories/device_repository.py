from copy import deepcopy


class InMemoryDeviceRepository:
    def __init__(self):
        self._devices = {}
        self._alerts = []

    def add_device(self, device):
        if device["device_id"] in self._devices:
            return None
        self._devices[device["device_id"]] = deepcopy(device)
        return deepcopy(self._devices[device["device_id"]])

    def list_devices(self):
        return deepcopy(list(self._devices.values()))

    def get_device(self, device_id):
        device = self._devices.get(device_id)
        return deepcopy(device) if device is not None else None

    def update_status(self, device_id, status):
        device = self._devices.get(device_id)
        if device is None:
            return None
        device["status"] = status
        return deepcopy(device)

    def save_alert(self, alert):
        stored = deepcopy(alert)
        self._alerts.append(stored)
        return deepcopy(stored)

    def list_alerts(self):
        return deepcopy(self._alerts)
