from io import BytesIO

from openpyxl import load_workbook
from sqlalchemy import select

from app import tasks
from app.catalog import SELECTORS
from app.collector import Blocked
from app.config import SHOP
from app.exports import safe
from app.models import Delivery, Job, Listing, Session, now

payload = dict(
    url=SHOP + "/products/0/1",
    sku="A",
    store="Test",
    hours=1,
    render=False,
    permission=True,
    selectors=SELECTORS,
)


def create(client):
    res = client.post("/api/listings", json=payload)
    assert res.status_code == 200, res.text
    return res.json()["id"]


def test_permissions(client):
    for update in [
        dict(permission=False),
        dict(url="http://localhost:9000/x"),
        dict(selectors={}),
    ]:
        assert (
            client.post("/api/listings", json={**payload, **update}).status_code == 422
        )
    create(client)
    assert client.post("/api/listings", json=payload).status_code == 409
    assert client.get("/api/dashboard?days=300").status_code == 422


def test_queue_collection_and_exports(client, monkeypatch):
    id = create(client)
    monkeypatch.setattr(tasks.run, "delay", tasks.run.run)
    monkeypatch.setattr(tasks, "collect", lambda *_: ("Device", 1025, True))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "test")
    for _ in range(2):
        client.post(f"/api/listings/{id}/run")
    tasks.poll()
    assert len(client.get("/api/dashboard").json()["jobs"]) == 1
    with Session() as s:
        assert not s.scalar(select(Delivery))
        s.get(Listing, id).due = now()
        s.commit()
    monkeypatch.setattr(tasks, "collect", lambda *_: ("Device", 900, False))
    tasks.poll()
    data = client.get("/api/dashboard").json()
    assert data["changes"][0]["previous"] == 1025
    assert data["listings"][0]["history"][-1] == 900
    assert not data["listings"][0]["available"]
    assert data["deliveries"][0]["channel"] == "telegram"
    assert b"Device,Test,9.0,Out of stock" in client.get("/api/export/csv").content
    wb = load_workbook(BytesIO(client.get("/api/export/xlsx").content))
    assert wb.active["D2"].value == 9
    assert safe("  =1").startswith("'")
    assert len(client.get("/api/export/csv?ids=999").text.splitlines()) == 1


def test_retry(client, monkeypatch):
    create(client)
    monkeypatch.setattr(tasks.run, "delay", tasks.run.run)

    def fail(*_):
        raise TimeoutError()

    monkeypatch.setattr(tasks, "collect", fail)
    for i in range(3):
        tasks.poll()
        with Session() as s:
            j = s.scalar(select(Job))
            assert j.attempt == i + 1
            assert j.state == ("retry" if i < 2 else "failed")
            j.updated = now()
            s.commit()
    assert "TimeoutError" in j.error


def test_no_retry_on_denial(client, monkeypatch):
    create(client)
    monkeypatch.setattr(tasks.run, "delay", tasks.run.run)

    def fail(*_):
        raise Blocked("robots.txt")

    monkeypatch.setattr(tasks, "collect", fail)
    tasks.poll()
    j = client.get("/api/dashboard").json()["jobs"][0]
    assert j["state"] == "failed" and "robots" in j["error"]
