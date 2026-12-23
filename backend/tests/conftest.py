import os
import tempfile
from pathlib import Path

import pytest

temp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + str(Path(temp.name) / "tests.db"),
    DEMO_MODE="true",
    DEMO_ORIGIN="http://127.0.0.1:8181",
    ALLOWED_ORIGINS="",
    TRUSTED_HOSTS="testserver,localhost,127.0.0.1",
)


@pytest.fixture()
def client(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.models import Base, Preferences, Session, engine

    for k in ["SMTP_HOST", "TELEGRAM_BOT_TOKEN", "SHEET_ID"]:
        monkeypatch.delenv(k, raising=False)
    assert engine.url.database == str(Path(temp.name) / "tests.db")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session() as s:
        s.add(Preferences(id=1))
        s.commit()
    with TestClient(app, headers={"X-PricePilot": "1"}) as c:
        yield c
    engine.dispose()
