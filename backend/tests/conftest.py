from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path) -> Settings:
    # .invalid never resolves, so a test that forgets to fake an upstream fails
    # instead of calling the real one.
    return Settings(
        yahoo_base_url="http://yahoo.invalid",
        coingecko_base_url="http://coingecko.invalid",
        database_path=str(tmp_path / "test.db"),
    )


@pytest.fixture
def client(settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client
