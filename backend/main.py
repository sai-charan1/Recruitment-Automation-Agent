"""Interview backend: candidate links, answer capture, transcription, rubric scoring.

Run: uvicorn backend.main:app   (from the repository root)
Env: RECRUITER_TOKEN  bearer token for recruiter endpoints (unset = open, development only)
     INTERVIEW_DB     SQLite path (default backend/interviews.sqlite3)
     INTERVIEW_DATA   directory for uploaded media (default backend/uploads)
     FRONTEND_URL     base URL used in interview links (default http://localhost:5173)
"""

from __future__ import annotations

import hmac
import logging
import os
import re
import secrets
import subprocess
import traceback
import uuid
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:  # package import (uvicorn backend.main:app) or flat import (cd backend)
    from .db import Store
    from .scoring import DEFAULT_RUBRIC, score_text
except ImportError:
    from db import Store
    from scoring import DEFAULT_RUBRIC, score_text

# Optional transcription libraries
try:
    import openai
except ImportError:
    openai = None

try:
    import whisper
except ImportError:
    whisper = None

logger = logging.getLogger("uvicorn.error")

APP_DIR = Path(__file__).parent.resolve()
MAX_VIDEO_BYTES = 200 * 1024 * 1024
MAX_RESUME_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 5000
SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


# --- ffmpeg conversion (webm -> mono 16k wav) ---
def convert_webm_to_wav(src: Path, dst: Path):
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(src),
        "-ar",
        "16000",
        "-ac",
        "1",
        str(dst),
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode(errors="ignore")[:1000])


_whisper_models: dict = {}


def get_whisper_model(name: str = "small"):
    """Load the local Whisper model once and reuse it; loading takes seconds per call."""
    if name not in _whisper_models:
        _whisper_models[name] = whisper.load_model(name)
    return _whisper_models[name]


# --- verbose transcription helper ---
def transcribe_audio_verbose(path: Path):
    """
    Try OpenAI first (if api key set and package installed). If that fails, try local whisper.
    Returns: (transcript, transcription_error_or_None)
    """
    # 1) OpenAI path (openai>=1.0 client)
    openai_error = None
    key = os.environ.get("OPENAI_API_KEY")
    if key and openai is not None:
        try:
            client = openai.OpenAI(api_key=key)
            with open(path, "rb") as fh:
                resp = client.audio.transcriptions.create(model="whisper-1", file=fh)
            return (getattr(resp, "text", "") or "").strip(), None
        except Exception as e:
            openai_error = f"OpenAI transcription failed: {type(e).__name__}: {e}"
            logger.error(openai_error)
            logger.error(traceback.format_exc())
            # fall through to local whisper attempt

    # 2) Local whisper
    if whisper is not None:
        try:
            model = get_whisper_model("small")
            result = model.transcribe(str(path))
            return (result.get("text") or "").strip(), None
        except Exception as e:
            logger.error("Local whisper exception: %s", e)
            logger.error(traceback.format_exc())
            return "", f"Local whisper failed: {type(e).__name__}: {e}"

    # 3) nothing available
    if openai_error:
        return "", openai_error
    return "", "No transcription backend available. Set OPENAI_API_KEY and install 'openai', or install 'openai-whisper'."


class TypedAnswer(BaseModel):
    token: str
    question: str = Field("", max_length=500)
    text: str = Field(..., max_length=MAX_TEXT_CHARS)


class Criterion(BaseModel):
    text: str = Field(..., min_length=1, max_length=200)
    weight: float = Field(1, gt=0, le=10)
    keywords: list[Annotated[str, Field(min_length=1, max_length=60)]] = Field(default_factory=list, max_length=30)


class RubricIn(BaseModel):
    token: str
    criteria: list[Criterion] = Field(..., max_length=20)


def safe_name(name: str | None) -> str:
    """Strip any directory part and unsafe characters from an uploaded file name."""
    base = Path(name or "file").name
    return SAFE_NAME.sub("_", base)[:80] or "file"


async def save_upload(file: UploadFile, dst: Path, limit: int) -> None:
    size = 0
    with dst.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > limit:
                out.close()
                dst.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail=f"File is larger than {limit // (1024 * 1024)} MB")
            out.write(chunk)


def create_app(
    db_path: Path | str | None = None,
    data_dir: Path | str | None = None,
    recruiter_token: str | None = None,
    frontend_url: str | None = None,
) -> FastAPI:
    store = Store(db_path or os.environ.get("INTERVIEW_DB") or APP_DIR / "interviews.sqlite3")
    upload_dir = Path(data_dir or os.environ.get("INTERVIEW_DATA") or APP_DIR / "uploads")
    video_dir, audio_dir, resume_dir = upload_dir / "video", upload_dir / "audio", upload_dir / "resume"
    for d in (video_dir, audio_dir, resume_dir):
        d.mkdir(parents=True, exist_ok=True)
    token_required = recruiter_token if recruiter_token is not None else os.environ.get("RECRUITER_TOKEN", "")
    base_url = (frontend_url or os.environ.get("FRONTEND_URL") or "http://localhost:5173").rstrip("/")

    app = FastAPI(title="Interview Backend")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o for o in os.environ.get("CORS_ORIGINS", base_url).split(",") if o],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def recruiter(request: Request, access_token: str | None = Query(None)) -> None:
        """Bearer header, or ?access_token= for media links that cannot send headers."""
        if not token_required:
            return
        header = request.headers.get("authorization", "")
        supplied = header[7:] if header.lower().startswith("bearer ") else (access_token or "")
        if not hmac.compare_digest(supplied.encode(), token_required.encode()):
            raise HTTPException(status_code=401, detail="Recruiter token required")

    R = [Depends(recruiter)]

    def questions_for(role: str, limit: int) -> list[str]:
        r = (role or "candidate").strip()
        base = [
            f"Tell us about your experience as a {r}.",
            f"Which tools and technologies do you use as a {r}?",
            f"Describe a challenging problem you solved in a {r} role.",
            f"How do you keep up with best practices for {r} work?",
            f"Why do you want to work as a {r} at our company?",
        ]
        return base[: max(1, min(int(limit), len(base)))]

    def require_candidate(token: str) -> dict[str, Any]:
        cand = store.get_candidate(token)
        if not cand:
            raise HTTPException(status_code=404, detail="Candidate token not found")
        return cand

    # ---- public ----
    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "recruiter_auth": bool(token_required),
            "transcription": {"openai": bool(os.environ.get("OPENAI_API_KEY")) and openai is not None, "whisper": whisper is not None},
        }

    @app.get("/api/auth")
    def auth_info():
        return {"required": bool(token_required)}

    @app.get("/api/questions")
    def get_questions(role: str | None = None, limit: int = 5):
        return {"questions": questions_for(role or "candidate", limit)}

    @app.get("/api/interview/{token}")
    def interview(token: str):
        """Everything a candidate needs, and nothing about other candidates."""
        cand = require_candidate(token)
        return {
            "name": cand["name"],
            "role": cand["role"],
            "questions": questions_for(cand["role"], cand["q_limit"]),
            "answered": [a["q_text"] for a in store.latest_answers(token)],
        }

    @app.post("/api/answer")
    async def receive_answer(file: UploadFile = File(...), token: str = Form(...), question: str = Form(..., max_length=500)):
        require_candidate(token)
        vid_name = f"{token}_{uuid.uuid4().hex}.webm"
        vid_path = video_dir / vid_name
        await save_upload(file, vid_path, MAX_VIDEO_BYTES)
        wav_path = audio_dir / vid_name.replace(".webm", ".wav")
        try:
            convert_webm_to_wav(vid_path, wav_path)
        except (RuntimeError, OSError) as e:
            logger.error("Conversion failed: %s", e)
            vid_path.unlink(missing_ok=True)
            raise HTTPException(status_code=422, detail="Could not read the recording. Try again or type your answer.") from e
        transcript, error = transcribe_audio_verbose(wav_path)
        store.add_answer(token, question, transcript, vid_name, error, "video")
        return JSONResponse({"transcript": transcript, "transcription_error": error})

    @app.post("/api/answer-text")
    def receive_text_answer(body: TypedAnswer):
        """Typed answer, for candidates without a working camera or mic."""
        require_candidate(body.token)
        text = body.text.strip()
        if not text:
            raise HTTPException(status_code=400, detail="Answer text is empty")
        store.add_answer(body.token, body.question, text, None, None, "typed")
        return {"transcript": text}

    # ---- recruiter ----
    @app.get("/api/me", dependencies=R)
    def me():
        return {"ok": True}

    @app.get("/api/candidates", dependencies=R)
    def get_candidates():
        return {"candidates": [{**c, "interview_link": f"{base_url}/candidate/{c['token']}"} for c in store.list_candidates()]}

    @app.post("/api/candidates", dependencies=R)
    async def create_candidate(
        name: str = Form(..., min_length=1, max_length=120),
        role: str = Form(..., min_length=1, max_length=120),
        limit: int = Form(5, ge=1, le=5),
        resume: UploadFile | None = None,
    ):
        token = secrets.token_urlsafe(16)
        resume_name = None
        if resume and resume.filename:
            resume_name = f"{token}_{safe_name(resume.filename)}"
            await save_upload(resume, resume_dir / resume_name, MAX_RESUME_BYTES)
        cand = store.add_candidate(token, name.strip(), role.strip(), limit, resume_name)
        return {**cand, "interview_link": f"{base_url}/candidate/{token}"}

    @app.get("/api/media/video/{fn}", dependencies=R)
    def serve_video(fn: str):
        if safe_name(fn) != fn:
            raise HTTPException(status_code=404, detail="File not found")
        path = video_dir / fn
        if not path.is_file():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(path, media_type="video/webm")

    @app.get("/api/results", dependencies=R)
    def results():
        out = []
        for cand in store.list_candidates():
            token = cand["token"]
            answers = store.latest_answers(token)
            criteria = store.get_rubric(token) or DEFAULT_RUBRIC
            scored = []
            for a in answers:
                r = score_text(a["transcript"], criteria)
                scored.append(
                    {
                        "q_text": a["q_text"],
                        "transcript": a["transcript"],
                        "source": a["source"],
                        "transcription_error": a["transcription_error"],
                        "media_url": f"/api/media/video/{a['media_filename']}" if a["media_filename"] else None,
                        "score": r["total"],
                        "matched": sorted({m for c in r["criteria"] for m in c["matched"]}),
                    }
                )
            overall = score_text(" ".join(a["transcript"] for a in answers), criteria)
            out.append(
                {
                    "token": token,
                    "name": cand["name"],
                    "role": cand["role"],
                    "answers": scored,
                    "expected_answers": min(cand["q_limit"], 5),
                    "total_score": overall["total"],
                    "criteria": overall["criteria"],
                    "interview_link": f"{base_url}/candidate/{token}",
                }
            )
        return {"candidates": out}

    @app.get("/api/rubric/{token}", dependencies=R)
    def get_rubric(token: str):
        require_candidate(token)
        return {"criteria": store.get_rubric(token) or DEFAULT_RUBRIC}

    @app.post("/api/rubric", dependencies=R)
    def save_rubric(body: RubricIn):
        require_candidate(body.token)
        store.set_rubric(body.token, [c.model_dump() for c in body.criteria])
        return {"ok": True}

    # Built frontend, when present (single-process deployment)
    dist = APP_DIR.parent / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            if path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Not found")
            target = (dist / path).resolve()
            if path and target.is_file() and dist.resolve() in target.parents:
                return FileResponse(target)
            return FileResponse(dist / "index.html")

    return app


app = create_app()
