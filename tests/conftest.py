import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from db import get_connection, init_db  # noqa: E402


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test.db"   # a fresh database for every test
    init_db(path)
    return path


@pytest.fixture
def client(db_path):
    return create_app(db_path).test_client()


@pytest.fixture
def conn(db_path):
    c = get_connection(db_path)
    yield c
    c.close()
