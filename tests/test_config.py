"""Settings: where the data directory comes from."""

from pathlib import Path

import pytest

from anamne.config import Settings


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    # Isolate from the developer's real environment and .env files.
    monkeypatch.delenv("ANAMNE_DATA_DIR", raising=False)
    monkeypatch.delenv("DATA_DIR", raising=False)
    monkeypatch.chdir(tmp_path)


def _settings() -> Settings:
    return Settings(_env_file=None)


def test_default_data_dir_is_home_anamne():
    assert _settings().data_dir == Path.home() / ".anamne"


def test_anamne_data_dir_env_var_is_read(monkeypatch, tmp_path):
    # The name documented in .env.example.
    monkeypatch.setenv("ANAMNE_DATA_DIR", str(tmp_path / "store"))
    assert _settings().data_dir == tmp_path / "store"


def test_legacy_data_dir_env_var_still_works(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "legacy"))
    assert _settings().data_dir == tmp_path / "legacy"


def test_anamne_data_dir_wins_over_legacy(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "legacy"))
    monkeypatch.setenv("ANAMNE_DATA_DIR", str(tmp_path / "preferred"))
    assert _settings().data_dir == tmp_path / "preferred"


def test_anamne_data_dir_read_from_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(f"ANAMNE_DATA_DIR={tmp_path / 'from-file'}\n", encoding="utf-8")
    assert Settings(_env_file=str(env_file)).data_dir == tmp_path / "from-file"


def test_constructor_keyword_still_works(tmp_path):
    assert Settings(_env_file=None, data_dir=tmp_path / "kw").data_dir == tmp_path / "kw"
