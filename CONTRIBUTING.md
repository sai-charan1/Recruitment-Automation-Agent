# Contributing

## Backend

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt pytest httpx
pytest tests/ -v
uvicorn backend.main:app --reload --port 8000
```

## Frontend

```bash
cd frontend && npm install && npm run dev
```

## Guidelines

- API changes require updates to frontend proxy paths or tests.
- Prefer structured logging over print statements in backend code.
