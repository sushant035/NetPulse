# Phase 4 NetPulse Capstone

This repository contains two NetPulse persistence variants and a React frontend.

- `fastapi/` - standalone in-memory FastAPI implementation.
- `netpluse_sql/` - FastAPI with MySQL and Alembic.
- `netplusse_mongodb/` - FastAPI with MongoDB collections and indexes.
- `frontend/` - React + Vite dashboard for the NetPulse API.

## Run the SQL variant

```bash
cd netpluse_sql
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run the MongoDB variant

```bash
cd netplusse_mongodb
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API will run at `http://localhost:8000`.

## Verify

```bash
cd netplusse_mongodb && python -m pytest -q
cd ../frontend && npm run build
```
