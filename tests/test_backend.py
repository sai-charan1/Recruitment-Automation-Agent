"""Backend API smoke tests."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_get_questions() -> None:
    resp = client.get("/api/questions", params={"role": "engineer", "limit": 3})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["questions"]) == 3


def test_get_candidates_empty() -> None:
    resp = client.get("/api/candidates")
    assert resp.status_code == 200
    assert isinstance(resp.json(), dict)


# --- transcription backends -------------------------------------------------

import main as backend_main  # noqa: E402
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
