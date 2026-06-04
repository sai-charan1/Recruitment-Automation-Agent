<p align="center">
  <h1 align="center">🎥 AI Interview Dashboard</h1>
  <p align="center"><strong>Full-stack async video interviews with AI transcription and evaluation</strong></p>
  <p align="center">React · FastAPI · Whisper · Groq</p>
</p>

---

## Problem statement

Technical hiring at scale needs **structured async interviews**: one question at a time, recorded answers, automatic transcription, and recruiter-ready summaries. This project delivers a production-shaped full-stack flow from candidate recording to recruiter review.

## Features

- **Candidate flow**: sequential questions, browser video recording, optional resume upload
- **Recruiter dashboard**: create interviews, edit rubrics, review AI summaries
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

## Quickstart

1. Recruiter creates a candidate → receives token/link
2. Candidate opens link → records answers per question
3. Backend transcribes audio → stores in `backend/db.json`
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
