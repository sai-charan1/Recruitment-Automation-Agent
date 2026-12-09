<p align="center">
  <h1 align="center">🎥 AI Interview Dashboard</h1>
  <p align="center"><strong>Full-stack async video interviews with AI transcription and evaluation</strong></p>
  <p align="center">React · FastAPI · Whisper</p>
</p>

---

## Problem statement

Technical hiring at scale needs **structured async interviews**: one question at a time, recorded answers, automatic transcription, and recruiter review. This project covers the full flow from candidate recording to recruiter review.

## Features

- **Candidate flow**: sequential questions, browser video recording, optional resume upload
- **Recruiter dashboard**: create interviews, edit rubrics, review answers and transcripts
- **Backend**: FastAPI with JSON persistence, ffmpeg audio conversion, Whisper/OpenAI STT
- **Frontend**: React + Vite + Tailwind with API proxy
- **Health checks** and CI for backend + frontend build

## Architecture

```mermaid
flowchart LR
    C[Candidate Browser] --> F[React Frontend]
    F --> B[FastAPI Backend]
    B --> V[Video Storage]
    B --> A[ffmpeg → WAV]
    A --> STT[Whisper / OpenAI]
    STT --> DB[JSON DB]
    R[Recruiter Dashboard] --> F
    R --> DB
```

## Installation

### Backend

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend && npm install && npm run dev
```

## Scoring and typed answers

- Each candidate has a rubric: criteria with keywords and weights (a sensible default is used until you edit it). Results show per-criterion coverage, which keywords matched, and a 0-100 total.
- Scores are keyword coverage. They show which terms an answer mentioned, not how good it was. Treat them as a screening aid.
- Candidates without a camera or microphone can type answers instead. Recorded answers need a speech-to-text backend (see above).
- `python e2e/run_flow.py` drives the whole flow in a real browser (create candidate, answer, edit rubric, view results). Start the API on :8000 and Vite on :5173 first.
- Set `FRONTEND_URL` if the frontend is not on `http://localhost:5173`.

### Speech to text

Transcription needs one backend. Without it the interview still records, and the UI shows why no transcript came back.

```bash
pip install -r backend/requirements-stt.txt   # hosted Whisper via the openai package
export OPENAI_API_KEY=...                      # or install openai-whisper for local transcription
```

The frontend calls `http://localhost:8000` by default. Set `VITE_API_URL` to point it elsewhere.

## Quickstart

1. Recruiter creates a candidate → receives token/link
2. Candidate opens link → records answers per question
3. Backend transcribes audio → stores in `backend/db.json` (created on first run, not tracked by git)
4. Recruiter reviews results at `/api/results`

## Environment variables

```env
GROQ_API_KEY=
OPENAI_API_KEY=
ASSEMBLYAI_API_KEY=
```

## Testing

```bash
pytest tests/ -v
```

## Roadmap

- [ ] PostgreSQL + S3 media storage
- [ ] Groq LLM rubric scoring in backend
- [ ] Sanity CMS for rubrics
- [ ] Docker Compose one-command deploy

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT [LICENSE](LICENSE).
