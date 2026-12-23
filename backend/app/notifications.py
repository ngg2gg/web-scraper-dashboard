"""Credentials are read only in the worker. Never log provider payloads."""

import os
import smtplib
import ssl
from email.message import EmailMessage

import httpx
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

from .config import SHOP
from .models import Delivery, Preferences

CHANNELS = {
    "telegram": ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"],
    "email": ["SMTP_HOST", "EMAIL_FROM", "EMAIL_TO"],
    "sheets": ["SHEET_ID"],
}


def configured():
    return {k: all(os.getenv(x) for x in fields) for k, fields in CHANNELS.items()}


def enqueue(s, q):
    prefs = s.get(Preferences, 1)
    for channel, ready in configured().items():
        if not ready or channel not in prefs.enabled:
            continue
        if channel == "sheets" or (
            q.previous
            and q.cents != q.previous
            and abs(q.cents - q.previous) * 100 >= q.previous * prefs.threshold
        ):
            s.add(Delivery(quote_id=q.id, channel=channel))


def public(url):
    return (
        url.replace(SHOP + "/", "http://127.0.0.1:8181/", 1)
        if url.startswith(SHOP + "/")
        else url
    )


def send(channel, item, q):
    env = os.environ
    if channel == "sheets":
        creds = Credentials.from_service_account_file(
            env.get("SHEET_CREDENTIALS", "/run/secrets/sheets.json"),
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )
        row = [
            q.id,
            q.at.isoformat() + "Z",
            item.sku,
            item.title,
            item.store,
            q.cents / 100,
            q.available,
            public(item.url),
        ]
        with AuthorizedSession(creds) as client:
            client.post(
                f"https://sheets.googleapis.com/v4/spreadsheets/{env['SHEET_ID']}/values/A:H:append",
                params={"valueInputOption": "RAW", "insertDataOption": "INSERT_ROWS"},
                json={"values": [row]},
                timeout=15,
            ).raise_for_status()
        return
    message = f"{item.title} at {item.store}\n${q.previous / 100:,.2f} → ${q.cents / 100:,.2f} ({(q.cents / q.previous - 1):+.1%})\n{public(item.url)}"
    if channel == "telegram":
        r = httpx.post(
            f"https://api.telegram.org/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage",
            json={
                "chat_id": env["TELEGRAM_CHAT_ID"],
                "text": message,
                "disable_web_page_preview": True,
            },
            timeout=15,
        )
        r.raise_for_status()
        if not r.json()["ok"]:
            raise ValueError("Telegram rejected the alert")
    else:
        mail = EmailMessage()
        mail["Subject"] = "PricePilot price change"
        mail["From"] = env["EMAIL_FROM"]
        mail["To"] = env["EMAIL_TO"]
        mail.set_content(message)
        with smtplib.SMTP(
            env["SMTP_HOST"], int(env.get("SMTP_PORT", "587")), timeout=15
        ) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if env.get("SMTP_USERNAME"):
                smtp.login(env["SMTP_USERNAME"], env["SMTP_PASSWORD"])
            smtp.send_message(mail)
