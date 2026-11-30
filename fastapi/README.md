# NetPulse FastAPI

Standalone in-memory FastAPI implementation for NetPulse.

## Start

```bash
cd fastapi
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs`.

## Test

```bash
python -m pytest -q
```

This variant uses only an in-memory repository. Device and alert data reset whenever the server restarts.
