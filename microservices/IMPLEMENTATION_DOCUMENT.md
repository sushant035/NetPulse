# NetPulse FastAPI and SQLAlchemy Lab - Implementation Document

Date: 2026-12-03

## Overview

This folder contains a standalone FastAPI + SQLAlchemy 2.0 microservice implementing device and alert operations. The default database is isolated SQLite. The application is also configured to use MySQL through `DATABASE_URL` and supports a separate MySQL test database through `TEST_DATABASE_URL`.

## Files Created

- `fastapi_sqlalchemy_lab.py` - FastAPI application, SQLAlchemy models, Pydantic schemas, lifespan setup, session dependency, and endpoints.
- `test_fastapi_sqlalchemy.py` - Async integration tests using HTTPX and an isolated test database.
- `requirements.txt` - Runtime and test dependencies.
- `README.md` - Setup, run, test, MySQL, and curl instructions.
- `.venv/` - Local Python virtual environment.
- `netpulse_lab.db` - SQLite database created during live application startup.
- `test_netpulse.db` - SQLite database used by the test suite.

## Implemented Application

The service provides:

- `POST /devices` - Atomically creates a device and an initial `INFO` alert.
- `GET /devices` - Lists devices with alerts eagerly loaded.
- `PATCH /devices/{device_id}/status` - Updates a device status and adds a `WARNING` alert.
- Duplicate hostname handling - Returns `409 Conflict` through `IntegrityError` handling.
- Missing device handling - Returns `404 Not Found`.

SQLAlchemy features demonstrated:

- Async engine and async sessions.
- SQLAlchemy 2.0 declarative models.
- Explicit `select()` queries.
- `selectinload()` eager loading.
- Async transaction blocks.
- Cascade and relationship configuration.
- `expire_on_commit=False`.
- MySQL pool settings including `pool_pre_ping` and `pool_recycle`.

## Implementation Changes Made During Validation

1. Corrected test fixture session boundaries to roll back or commit between HTTP requests.
2. Changed status updates to append alerts through `node.alerts`, keeping relationship state synchronized in the PATCH response.
3. Changed the default SQLite database URL to use an absolute path beside `fastapi_sqlalchemy_lab.py`, making startup independent of the terminal working directory.

## Verification Performed

### Dependency installation

A virtual environment was created and dependencies were installed from `requirements.txt`.

### Automated tests

Command:

```bash
cd /home/suspodda615/NetPulse/microservices
.venv/bin/pytest test_fastapi_sqlalchemy.py -q
```

Final result:

```text
4 passed in 1.01s
```

Tests cover:

- Device and initial alert creation.
- Duplicate hostname rejection and alert rollback behavior.
- Status updates and warning alert creation.
- Listing devices with eagerly loaded alerts.
- Missing-device status update behavior.

### Live server startup

Command:

```bash
cd /
/home/suspodda615/NetPulse/microservices/.venv/bin/uvicorn fastapi_sqlalchemy_lab:app --app-dir /home/suspodda615/NetPulse/microservices --host 127.0.0.1 --port 8000
```

The server started successfully and initialized the SQLite schema.

### Live endpoint exercise

Created a device:

```text
POST /devices
Status: 201
Hostname: edge-sw-live
Initial alert: INFO
```

Repeated the same POST:

```text
Status: 409
Detail: Hostname 'edge-sw-live' already exists.
```

Updated the device status:

```text
PATCH /devices/1/status?new_status=MAINTENANCE
Status: 200
Final status: MAINTENANCE
Alerts: INFO plus WARNING
```

Listed devices:

```text
GET /devices
Status: 200
The device and both alerts were returned.
```

## Run Instructions

### SQLite

```bash
cd /home/suspodda615/NetPulse/microservices
.venv/bin/uvicorn fastapi_sqlalchemy_lab:app --host 127.0.0.1 --port 8000
```

Open the API documentation at:

```text
http://127.0.0.1:8000/docs
```

### Tests

```bash
cd /home/suspodda615/NetPulse/microservices
.venv/bin/pytest test_fastapi_sqlalchemy.py -v
```

### MySQL

Docker and MySQL client binaries were not available in the current environment, so MySQL provisioning and live MySQL testing could not be executed. The application remains configured for MySQL:

```bash
export DATABASE_URL="mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_db?charset=utf8mb4"
.venv/bin/uvicorn fastapi_sqlalchemy_lab:app --host 127.0.0.1 --port 8000
```

For MySQL tests:

```bash
export TEST_DATABASE_URL="mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_test_db?charset=utf8mb4"
.venv/bin/pytest test_fastapi_sqlalchemy.py -v
```
