# NetPulse MongoDB

A layered FastAPI device-monitoring API with in-memory baseline tests and MongoDB collection/index persistence.

## Start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Test

```bash
python -m pytest -q
```

## Persistence options

The default storage is `memory`. Copy `.env.example` to `.env` and set `NETPULSE_STORAGE` to `mysql` or `mongodb` before starting the server.

### MySQL

```bash
NETPULSE_STORAGE=mysql alembic upgrade head
NETPULSE_STORAGE=mysql uvicorn app.main:app --reload
NETPULSE_STORAGE=mysql alembic downgrade -1
NETPULSE_STORAGE=mysql alembic upgrade head
```

### MongoDB

```bash
NETPULSE_STORAGE=mongodb python -c "from app.db.mongo import get_db; from app.db.collections import ensure_indexes; db=get_db(); ensure_indexes(db); print(db.list_collection_names(), db.devices.index_information())"
NETPULSE_STORAGE=mongodb uvicorn app.main:app --reload
```

## Architecture

- `app/routes` translates HTTP requests and service exceptions.
- `app/services` owns device and offline-transition business rules.
- `app/repositories` owns in-memory, MySQL, or MongoDB persistence.
- `app/events` records offline alerts through the repository interface.
- Alembic manages MySQL schema evolution; MongoDB uses idempotent collection/index initialization.
