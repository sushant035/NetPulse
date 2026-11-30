
def ensure_indexes(db):
    db.devices.create_index("device_id", unique=True, name="device_id_1")
    db.alerts.create_index("device_id", name="device_id_1")
    db.alerts.create_index("timestamp", name="timestamp_1")


def serialize_device(document):
    if document is None:
        return None
    return {
        "device_id": document["device_id"],
        "name": document["name"],
        "device_type": document["device_type"],
        "ip_address": document["ip_address"],
        "status": document["status"],
        "location": document.get("location"),
    }
