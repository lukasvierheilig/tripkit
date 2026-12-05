from pathlib import Path

import pytest

from tripkit import config


def test_database_url_uses_env_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db = tmp_path / "nested" / "trips.db"
    monkeypatch.setenv("TRIPKIT_DB", str(db))

    assert config.database_url() == f"sqlite:///{db}"
    assert db.parent.is_dir()


def test_api_url_defaults_to_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TRIPKIT_API_URL", raising=False)

    assert config.api_url() == "http://127.0.0.1:8000"
