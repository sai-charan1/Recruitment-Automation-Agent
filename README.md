# Async Interviews

Send a candidate a private link. They answer one question at a time by video (or by typing). The server converts the audio, transcribes it, and scores each transcript against a rubric you can edit. Recruiters review everything on one page.

React + Vite + Tailwind frontend, FastAPI + SQLite backend, ffmpeg for audio, Whisper (hosted or local) for speech to text.

| Recruiter results | Candidate view |
|---|---|
| ![Results](docs/results.png) | ![Interview](docs/interview.png) |

## Run it

```bash
pip install -r backend/requirements.txt
cd frontend && npm ci && npm run build && cd ..
export RECRUITER_TOKEN=choose-a-long-random-string
uvicorn backend.main:app --port 8000        # open http://localhost:8000
```

ffmpeg must be on the PATH. Or with Docker: `RECRUITER_TOKEN=... docker compose up --build`.

| Variable | Purpose |
|---|---|
| `RECRUITER_TOKEN` | Bearer token for every recruiter endpoint. **If unset, the recruiter side is open. Use that for local development only.** |
| `FRONTEND_URL` | Base URL used in interview links (default `http://localhost:5173`; set it to the public URL when deployed) |
| `CORS_ORIGINS` | Comma-separated allowed origins (default: `FRONTEND_URL`) |
| `INTERVIEW_DB` / `INTERVIEW_DATA` | SQLite file and upload folder (defaults under `backend/`) |
| `OPENAI_API_KEY` | Hosted Whisper transcription (`pip install -r backend/requirements-stt.txt`) |

Development: run `uvicorn backend.main:app --reload` and `npm run dev` in `frontend/` (the dev server proxies `/api`).

## What it does

- **Candidate link** shows only that candidate's questions. It cannot list or read anyone else.
- **Video or typed answers.** If the camera or microphone is blocked, the page falls back to typing.
- **Re-recording** a question replaces the earlier answer in results (the latest answer counts).
- **Rubrics** per candidate: criteria with keywords and weights. Results show coverage per criterion, which keywords matched, and a 0 to 100 total.
- **Recruiter sign-in**, uploads limited (video 200 MB, resume 5 MB, typed answer 5,000 characters), file names sanitised, media links need the token.

## How scoring works, and what it is not

A criterion's coverage is the share of its keywords that appear in the transcript (light stemming, no synonyms). The total is the weighted average. It is a screening aid that shows exactly which terms were and were not mentioned. It does not judge answer quality, and a strong answer that uses different words scores low. Read the transcripts before deciding anything about a person. There is no LLM scoring in this version.

## Architecture

```
Candidate browser -- MediaRecorder (webm) --> POST /api/answer
   --> ffmpeg to 16 kHz mono wav --> OpenAI Whisper, else local whisper, else "no transcript" (reason shown)
   --> SQLite (candidates, answers, rubrics); media on disk
Recruiter browser --(bearer token)--> /api/candidates, /api/results, /api/rubric, /api/media
```

Code: `backend/main.py` (API, auth, transcription), `backend/db.py` (SQLite), `backend/scoring.py` (rubric scoring), `frontend/src/pages/`.

## Tested

```bash
pip install -r backend/requirements.txt pytest httpx ruff
ruff check backend tests e2e
pytest -q                                              # 20 tests
python e2e/run_flow.py http://localhost:8000 e2e/out   # add the recruiter token as a third argument if set
```

The unit tests cover persistence, auth, candidate privacy, validation, upload limits, filename sanitising, scoring, an ffmpeg conversion of a real clip, and the transcription fallbacks (with fake clients). The browser test records a real clip with Chrome's fake camera, runs it through ffmpeg, answers by typing, edits a rubric, and checks the score changes.

## Known limits

- **Transcription accuracy is not measured.** Spoken answers are transcribed with the OpenAI API (`whisper-1`) when `OPENAI_API_KEY` is set, otherwise with a local Whisper model (`pip install -r backend/requirements-stt.txt`, the model is loaded once and reused). The tests replace both with fakes, and the browser test records a clip, saves and converts it, and shows "no transcript" because no speech backend is installed there. So the recording, conversion, fallback and error reporting are tested, but no word-error rate is claimed.
- Scoring is keyword coverage only (see above).
- No candidate accounts, email sending, or per-recruiter users: one shared recruiter token.
- Question text is templated from the role name; there is no custom question editor yet.
- Media is stored on local disk, not object storage.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT [LICENSE](LICENSE).
