# NetPulse repository rules

## Architecture
- SQL variant: Python FastAPI in `/netpluse_sql`, running at `http://localhost:8000`.
- MongoDB variant: Python FastAPI in `/netplusse_mongodb`, running at `http://localhost:8000`.
- Frontend: React + Vite in `/frontend`, running at `http://localhost:5173`.

## Frontend conventions
- Keep all HTTP calls in `frontend/src/api/`.
- Read the API base URL only from `import.meta.env.VITE_API_BASE_URL`.
- Match requests and responses to the Pydantic schemas and routes in the selected NetPulse backend folder.
- Use functional React components, hooks, and explicit loading/error states.
- Never hardcode `http://localhost:8000` in UI components.
- Never commit `.env`; keep `.env.example` current.
