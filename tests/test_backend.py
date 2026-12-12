"""Backend API tests: storage, auth, privacy, validation, scoring, transcription fallbacks."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

import main as backend_main  # noqa: E402
from main import create_app  # noqa: E402
from scoring import score_text  # noqa: E402

TOKEN = "s3cret"


@pytest.fixture()
def client(tmp_path):
    app = create_app(db_path=tmp_path / "t.sqlite3", data_dir=tmp_path / "up", recruiter_token="")
    return TestClient(app)


@pytest.fixture()
def secured(tmp_path):
    app = create_app(db_path=tmp_path / "s.sqlite3", data_dir=tmp_path / "up", recruiter_token=TOKEN)
    c = TestClient(app)
    c.hdr = {"Authorization": f"Bearer {TOKEN}"}
    return c


def make_candidate(client, headers=None, **kw):
    data = {"name": "Test", "role": "Engineer", "limit": 3, **kw}
    r = client.post("/api/candidates", data=data, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_health(client) -> None:
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["recruiter_auth"] is False


def test_get_questions(client) -> None:
    assert len(client.get("/api/questions", params={"role": "engineer", "limit": 3}).json()["questions"]) == 3


def test_candidate_persists_in_sqlite(tmp_path) -> None:
    kw = {"db_path": tmp_path / "p.sqlite3", "data_dir": tmp_path / "up", "recruiter_token": ""}
    tok = make_candidate(TestClient(create_app(**kw)))["token"]
    rows = TestClient(create_app(**kw)).get("/api/candidates").json()["candidates"]  # fresh app, same file
    assert [r["token"] for r in rows] == [tok]


# --- transcription backends -------------------------------------------------

from types import SimpleNamespace  # noqa: E402


def _fake_openai(text=None, error=None):
    class Transcriptions:
        def create(self, model, file):
            if error:
                raise error
            return SimpleNamespace(text=text)

    class Client:
        def __init__(self, api_key):
            self.audio = SimpleNamespace(transcriptions=Transcriptions())

    return SimpleNamespace(OpenAI=Client)


def test_transcribe_with_openai_client(tmp_path, monkeypatch) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(backend_main, "openai", _fake_openai(text="  hello world "))
    monkeypatch.setattr(backend_main, "whisper", None)
    assert backend_main.transcribe_audio_verbose(wav) == ("hello world", None)


def test_transcribe_reports_openai_failure(tmp_path, monkeypatch) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(backend_main, "openai", _fake_openai(error=RuntimeError("quota")))
    monkeypatch.setattr(backend_main, "whisper", None)
    text, err = backend_main.transcribe_audio_verbose(wav)
    assert text == "" and "OpenAI transcription failed" in err and "quota" in err


def test_transcribe_without_any_backend(tmp_path, monkeypatch) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(backend_main, "openai", None)
    monkeypatch.setattr(backend_main, "whisper", None)
    text, err = backend_main.transcribe_audio_verbose(wav)
    assert text == "" and "No transcription backend" in err


def test_local_whisper_model_is_loaded_once(tmp_path, monkeypatch) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF")
    loads = []

    class Model:
        def transcribe(self, path):
            return {"text": " spoken words "}

    def load_model(name):
        loads.append(name)
        return Model()

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(backend_main, "openai", None)
    monkeypatch.setattr(backend_main, "whisper", SimpleNamespace(load_model=load_model))
    monkeypatch.setattr(backend_main, "_whisper_models", {})
    assert backend_main.transcribe_audio_verbose(wav) == ("spoken words", None)
    assert backend_main.transcribe_audio_verbose(wav) == ("spoken words", None)
    assert loads == ["small"]


# --- scoring and typed answers ---------------------------------------------


def test_score_text_reports_matches_and_misses() -> None:
    crit = [{"text": "Tools", "weight": 3, "keywords": ["python", "docker", "kubernetes"]}]
    r = score_text("I mostly use Python and Docker.", crit)
    assert r["total"] == 67
    assert r["criteria"][0]["matched"] == ["python", "docker"]
    assert r["criteria"][0]["missing"] == ["kubernetes"]


def test_score_is_none_for_empty_answer() -> None:
    assert score_text("", [{"text": "x", "keywords": ["a"]}])["total"] is None


def test_typed_answer_flows_into_scored_results(client) -> None:
    tok = make_candidate(client)["token"]
    rubric = {"token": tok, "criteria": [{"text": "Python", "weight": 1, "keywords": ["python", "fastapi"]}]}
    assert client.post("/api/rubric", json=rubric).status_code == 200
    r = client.post("/api/answer-text", json={"token": tok, "question": "q", "text": "I build APIs in Python."})
    assert r.status_code == 200
    row = client.get("/api/results").json()["candidates"][0]
    assert row["total_score"] == 50 and row["answers"][0]["matched"] == ["python"]


def test_reanswering_a_question_keeps_only_the_latest(client) -> None:
    tok = make_candidate(client)["token"]
    for text in ("first try", "second try with python"):
        client.post("/api/answer-text", json={"token": tok, "question": "q1", "text": text})
    answers = client.get("/api/results").json()["candidates"][0]["answers"]
    assert [a["transcript"] for a in answers] == ["second try with python"]


def test_typed_answer_validation(client) -> None:
    assert client.post("/api/answer-text", json={"token": "nope", "text": "x"}).status_code == 404
    tok = make_candidate(client)["token"]
    assert client.post("/api/answer-text", json={"token": tok, "text": "  "}).status_code == 400
    assert client.post("/api/answer-text", json={"token": tok, "text": "x" * 6000}).status_code == 422


def test_rubric_validation(client) -> None:
    tok = make_candidate(client)["token"]
    bad = {"token": tok, "criteria": [{"text": "", "weight": 1, "keywords": []}]}
    assert client.post("/api/rubric", json=bad).status_code == 422
    assert client.post("/api/rubric", json={"token": "nope", "criteria": []}).status_code == 404


# --- privacy and auth ---------------------------------------------------------


def test_candidate_endpoint_exposes_only_own_interview(client) -> None:
    a = make_candidate(client, name="Alice")["token"]
    make_candidate(client, name="Bob")
    body = client.get(f"/api/interview/{a}").json()
    assert body["name"] == "Alice" and len(body["questions"]) == 3
    assert "Bob" not in str(body)
    assert client.get("/api/interview/unknown").status_code == 404


def test_recruiter_endpoints_need_token(secured) -> None:
    for method, url in [("get", "/api/candidates"), ("get", "/api/results"), ("post", "/api/rubric"), ("get", "/api/me")]:
        assert getattr(secured, method)(url).status_code == 401, url
    assert secured.get("/api/candidates", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert secured.get("/api/candidates", headers=secured.hdr).status_code == 200
    assert secured.get("/api/auth").json() == {"required": True}


def test_candidate_routes_stay_public_when_auth_is_on(secured) -> None:
    tok = make_candidate(secured, headers=secured.hdr)["token"]
    assert secured.get(f"/api/interview/{tok}").status_code == 200
    r = secured.post("/api/answer-text", json={"token": tok, "question": "q", "text": "hello"})
    assert r.status_code == 200


def test_media_needs_token_and_rejects_traversal(secured, tmp_path) -> None:
    (tmp_path / "up" / "video" / "a.webm").write_bytes(b"x")
    assert secured.get("/api/media/video/a.webm").status_code == 401
    assert secured.get("/api/media/video/a.webm", params={"access_token": TOKEN}).status_code == 200
    assert secured.get("/api/media/video/..%2Fa.webm", headers=secured.hdr).status_code == 404


def test_resume_name_is_sanitised_and_size_limited(client, tmp_path, monkeypatch) -> None:
    r = client.post(
        "/api/candidates",
        data={"name": "T", "role": "R"},
        files={"resume": ("../../evil name.pdf", b"%PDF-1.4", "application/pdf")},
    )
    name = r.json()["resume_filename"]
    assert "/" not in name and " " not in name and (tmp_path / "up" / "resume" / name).is_file()
    monkeypatch.setattr(backend_main, "MAX_RESUME_BYTES", 10)
    big = client.post("/api/candidates", data={"name": "T", "role": "R"}, files={"resume": ("a.pdf", b"x" * 50, "application/pdf")})
    assert big.status_code == 413


def test_unreadable_recording_is_rejected_cleanly(client, tmp_path) -> None:
    tok = make_candidate(client)["token"]
    r = client.post("/api/answer", data={"token": tok, "question": "q"}, files={"file": ("a.webm", b"not video", "video/webm")})
    assert r.status_code == 422
    assert list((tmp_path / "up" / "video").iterdir()) == []


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_real_recording_is_converted_stored_and_listed(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(backend_main, "transcribe_audio_verbose", lambda path: ("I use python daily", None))
    clip = tmp_path / "clip.webm"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:a", "libopus", str(clip)],
        check=True,
        capture_output=True,
    )
    tok = make_candidate(client)["token"]
    r = client.post("/api/answer", data={"token": tok, "question": "q"}, files={"file": ("a.webm", clip.read_bytes(), "video/webm")})
    assert r.status_code == 200 and r.json()["transcript"] == "I use python daily"
    ans = client.get("/api/results").json()["candidates"][0]["answers"][0]
    assert ans["source"] == "video" and ans["media_url"].startswith("/api/media/video/")
    assert client.get(ans["media_url"]).status_code == 200
