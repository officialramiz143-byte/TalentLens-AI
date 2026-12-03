from pathlib import Path

import pytest

from app import main


class FakeProfile:
    def model_dump(self):
        return {"name": "Test Candidate"}


def test_resume_file_deleted_after_success(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)

    monkeypatch.setattr(
        main,
        "extract_resume",
        lambda path: "Sample resume text",
    )

    monkeypatch.setattr(
        main,
        "extract_candidate_profile",
        lambda text: FakeProfile(),
    )

    result = main.process_resume_file(
        "sample.pdf",
        b"%PDF-sample",
    )

    assert result["candidate_profile"] == {"name": "Test Candidate"}
    assert list(tmp_path.iterdir()) == []


def test_resume_file_deleted_after_processing_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)

    def fail_extraction(path):
        raise RuntimeError("Simulated extraction failure")

    monkeypatch.setattr(main, "extract_resume", fail_extraction)

    with pytest.raises(main.HTTPException) as exc:
        main.process_resume_file("sample.pdf", b"%PDF-sample")

    assert exc.value.status_code == 500
    assert list(tmp_path.iterdir()) == []
