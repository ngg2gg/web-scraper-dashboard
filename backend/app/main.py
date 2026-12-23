import os
from pathlib import Path
from typing import Annotated, Literal

import soupsieve
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .analytics import snapshot
from .collector import origin
from .config import DEMO, ORIGINS, SHOP
from .exports import export
from .models import Delivery, Job, Listing, Preferences, Session, db, now
from .notifications import configured
from .tasks import redis, schedule

app = FastAPI(title="PricePilot")
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=os.getenv("TRUSTED_HOSTS", "127.0.0.1,localhost,testserver").split(
        ","
    ),
)
DB = Annotated[Session, Depends(db)]


@app.middleware("http")
async def guard(request: Request, call_next):
    if (
        request.method not in ("GET", "HEAD")
        and request.headers.get("X-PricePilot") != "1"
    ):
        return JSONResponse({"detail": "Missing X-PricePilot header"}, 403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/api/health")
def health(s: DB):
    s.execute(text("select 1"))
    return {"database": True, "redis": redis.ping()}


@app.get("/api/dashboard")
def dashboard(s: DB, days: int = Query(default=30, ge=1, le=90)):
    prefs = s.get(Preferences, 1)
    return {
        **snapshot(s, days),
        "demo": DEMO,
        "threshold": prefs.threshold,
        "enabled": prefs.enabled,
        "channels": configured(),
        "origins": sorted("http://127.0.0.1:8181" if o == SHOP else o for o in ORIGINS),
        "jobs": [
            dict(
                id=j.id,
                listing=j.listing_id,
                state=j.state,
                created=j.created.isoformat() + "Z",
                error=j.error,
                attempt=j.attempt,
            )
            for j in s.scalars(select(Job).order_by(Job.id.desc()).limit(200))
        ],
        "deliveries": [
            dict(
                id=d.id,
                channel=d.channel,
                quote=d.quote_id,
                state=d.state,
                error=d.error,
                attempt=d.attempt,
            )
            for d in s.scalars(select(Delivery).order_by(Delivery.id.desc()).limit(50))
        ],
    }


@app.get("/api/export/{kind}")
def download(kind: Literal["csv", "xlsx"], s: DB, ids: list[int] = Query(default=[])):
    return export(s, kind, ids)


class Settings(BaseModel):
    enabled: list[Literal["email", "telegram", "sheets"]]
    threshold: float = Field(ge=0, le=100)


@app.put("/api/settings")
def settings(data: Settings, s: DB):
    prefs = s.get(Preferences, 1)
    prefs.threshold = data.threshold
    prefs.enabled = data.enabled
    s.commit()
    return {"saved": True}


class Source(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    sku: str = Field(min_length=1, max_length=60)
    store: str = Field(min_length=1, max_length=50)
    url: str = Field(max_length=2048)
    hours: int = Field(ge=1, le=720)
    render: bool
    selectors: dict[str, str]
    permission: Literal[True]


def get_item(s, id):
    x = s.get(Listing, id, with_for_update=True)
    if not x:
        raise HTTPException(404, "Scraper not found")
    return x


@app.post("/api/listings")
def create(source: Source, s: DB):
    if DEMO and source.url.startswith("http://127.0.0.1:8181/"):
        source.url = SHOP + source.url[len("http://127.0.0.1:8181") :]
    try:
        origin(source.url)
        for key in ["name", "price", "availability", "out"]:
            selector = source.selectors[key]
            if not selector.strip() or len(selector) > 200:
                raise ValueError("Invalid selector or stock phrase")
            if key != "out":
                soupsieve.compile(selector)
    except (ValueError, KeyError, soupsieve.SelectorSyntaxError) as e:
        raise HTTPException(422, str(e))
    item = Listing(**source.model_dump(exclude={"permission"}), title=source.sku)
    s.add(item)
    try:
        s.flush()
        schedule(s, item)
        s.commit()
    except IntegrityError:
        raise HTTPException(
            409, "This URL or SKU and store combination already exists."
        )
    return {"id": item.id}


class Edit(BaseModel):
    enabled: bool
    hours: int = Field(ge=1, le=720)
    render: bool
    selectors: dict[str, str]


@app.put("/api/listings/{id}")
def edit(id: int, data: Edit, s: DB):
    item = get_item(s, id)
    for key in ["name", "price", "availability", "out"]:
        val = data.selectors.get(key, "")
        if not val.strip() or len(val) > 200:
            raise HTTPException(422, "Invalid field")
        if key != "out":
            try:
                soupsieve.compile(val)
            except soupsieve.SelectorSyntaxError:
                raise HTTPException(422, "Invalid CSS selector")
    if data.enabled and (not item.enabled or item.hours != data.hours):
        item.due = now()
    item.enabled = data.enabled
    item.hours = data.hours
    item.render = data.render
    item.selectors = data.selectors
    s.commit()
    return {"saved": True}


@app.post("/api/listings/{id}/run")
def start(id: int, s: DB):
    job = schedule(s, get_item(s, id))
    s.commit()
    return {"id": job.id}


if Path("public").is_dir():
    app.mount("/", StaticFiles(directory="public", html=True))
