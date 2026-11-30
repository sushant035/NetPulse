# NetPulse repository rules

## Architecture
- Backend: Python FastAPI in `/backend`, running at `http://localhost:8000`.
- Frontend: React + Vite in `/frontend`, running at `http://localhost:5173`.

## Frontend conventions
- Keep all HTTP calls in `frontend/src/api/`.
- Read the API base URL only from `import.meta.env.VITE_API_BASE_URL`.
- Match requests and responses to the Pydantic schemas in `backend/app/models.py` and the routes in `backend/app/routes/`.
- Use functional React components, hooks, and explicit loading/error states.
- Never hardcode `http://localhost:8000` in UI components.
- Never commit `.env`; keep `.env.example` current.
