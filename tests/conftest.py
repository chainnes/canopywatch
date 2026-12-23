import os
import tempfile
from pathlib import Path

_TMP = tempfile.NamedTemporaryFile(prefix="canopywatch-", suffix=".db", delete=False)
os.environ["CANOPYWATCH_DB"] = _TMP.name

import pytest
from fastapi.testclient import TestClient

from canopywatch.api import app
from canopywatch.pipeline import run_pipeline


@pytest.fixture(scope="session")
def db_path() -> Path:
    return Path(os.environ["CANOPYWATCH_DB"])


@pytest.fixture(scope="session")
def client(db_path: Path) -> TestClient:
    run_pipeline(db_path)
    with TestClient(app) as test_client:
        yield test_client
