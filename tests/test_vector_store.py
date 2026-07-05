from __future__ import annotations

import json
import os
from src.config import CONFIG, AppConfig
from src.vector_store import _metadata_path, _load_metadata, _save_metadata


def test_metadata_path():
    assert _metadata_path() == os.path.join(CONFIG.index_dir, "metadata.json")


def test_save_and_load_metadata(tmp_path, mocker):
    # Mock CONFIG inside src.vector_store to point to an isolated temporary test directory
    test_index_dir = str(tmp_path / "indexes")
    os.makedirs(test_index_dir, exist_ok=True)
    mocker.patch("src.vector_store.CONFIG", AppConfig(index_dir=test_index_dir))

    # Save metadata
    test_data = {"test_resume_id": {"index_path": "some_path", "created_at": 12345}}
    _save_metadata(test_data)

    # Load metadata and assert parity
    loaded = _load_metadata()
    assert loaded == test_data

