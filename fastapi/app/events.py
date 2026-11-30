from datetime import datetime, timezone


def create_offline_alert(repository, device_id):
    alert = {
        "device_id": device_id,
        "message": f"Device {device_id} transitioned from online to offline",
        "timestamp": datetime.now(timezone.utc),
    }
    return repository.save_alert(alert)
