from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from sqlalchemy import select

from app import notifications, tasks
from app.models import Delivery, Listing, Preferences, Quote, Session


def test_delivery_threshold_and_failure(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "mail.example")
    monkeypatch.setenv("EMAIL_FROM", "sender@example.com")
    monkeypatch.setenv("EMAIL_TO", "inbox@example.com")
    monkeypatch.setenv("SHEET_ID", "id")
    with Session() as s:
        s.get(Preferences, 1).threshold = 5
        s.add(
            Listing(
                id=1,
                sku="P",
                url="https://example.com/item",
                store="Seller",
                title="Pen",
                selectors={},
                render=False,
                hours=6,
            )
        )
        for i, price in enumerate([101, 105], 1):
            q = Quote(id=i, listing_id=1, available=True, cents=price, previous=100)
            s.add(q)
            s.flush()
            notifications.enqueue(s, q)
        s.commit()
        items = list(s.scalars(select(Delivery)))
        assert sorted((d.channel, d.quote_id) for d in items) == [
            ("email", 2),
            ("sheets", 1),
            ("sheets", 2),
        ]
        delivery = next(d for d in items if d.channel == "email")
        delivery.state = "sending"
        s.commit()
    with patch.object(tasks, "send", side_effect=RuntimeError("secret token")):
        tasks.deliver(delivery.id)
    with Session() as s:
        entry = s.get(Delivery, delivery.id)
        assert entry.error == "RuntimeError" and entry.state == "pending"


def test_transports(monkeypatch):
    x = SimpleNamespace(
        sku="P", store="Shop", title="Pen", url="https://example.com/item"
    )
    q = SimpleNamespace(
        id=1, at=datetime(2026, 1, 2), cents=900, previous=1000, available=True
    )
    for key in [v for fields in notifications.CHANNELS.values() for v in fields]:
        monkeypatch.setenv(key, "fixture")
    monkeypatch.setenv("EMAIL_TO", "team@example.com")
    monkeypatch.setenv("EMAIL_FROM", "pilot@example.com")
    monkeypatch.delenv("SMTP_USERNAME", raising=False)
    with patch.object(notifications.smtplib, "SMTP") as smtp:
        notifications.send("email", x, q)
        mailer = smtp.return_value.__enter__.return_value
        mailer.starttls.assert_called_once()
        assert "Pen at Shop" in mailer.send_message.call_args.args[0].get_content()
    with patch.object(notifications.httpx, "post") as post:
        notifications.send("telegram", x, q)
        assert "-10.0%" in post.call_args.kwargs["json"]["text"]
    with (
        patch.object(notifications.Credentials, "from_service_account_file"),
        patch.object(notifications, "AuthorizedSession", MagicMock()) as session,
    ):
        notifications.send("sheets", x, q)
        args = session.return_value.__enter__.return_value.post.call_args.kwargs
        assert args["json"]["values"][0][5:] == [9.0, True, x.url]
        assert args["params"]["valueInputOption"] == "RAW"
