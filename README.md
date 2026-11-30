# NetPulse

A FastAPI and React network-monitoring monorepo.

## Run

Backend:

```bash
cd backend
../.venv/bin/python -m pip install -r requirements.txt
../.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` and the API docs at `http://localhost:8000/docs`.

## Verify

```bash
cd backend
../.venv/bin/python -m pytest -q
cd ../frontend
npm run build
```
