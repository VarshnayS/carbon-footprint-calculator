from pathlib import Path

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path: Path):
    app = create_app()
    app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret",
        USERS_DATA_FILE=tmp_path / "users.json",
    )
    return app


@pytest.fixture
def client(app):
    return app.test_client()
