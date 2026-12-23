from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import DATABASE


def now():
    return datetime.now(UTC).replace(tzinfo=None)


engine = create_engine(DATABASE, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


def db():
    with Session() as s:
        yield s


class Base(DeclarativeBase):
    pass


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("sku", "store"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(60))
    store: Mapped[str] = mapped_column(String(50))
    url: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str]
    selectors: Mapped[dict] = mapped_column(JSON)
    render: Mapped[bool]
    hours: Mapped[int]
    enabled: Mapped[bool] = mapped_column(default=True)
    due: Mapped[datetime] = mapped_column(DateTime, index=True, default=now)
    created: Mapped[datetime] = mapped_column(default=now)


class Quote(Base):
    __tablename__ = "quotes"
    __table_args__ = (Index("quote_history", "listing_id", "at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"))
    cents: Mapped[int]
    previous: Mapped[int | None]
    available: Mapped[bool]
    at: Mapped[datetime] = mapped_column(default=now, index=True)


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"))
    state: Mapped[str] = mapped_column(default="queued")
    attempt: Mapped[int] = mapped_column(default=0)
    created: Mapped[datetime] = mapped_column(default=now, index=True)
    updated: Mapped[datetime] = mapped_column(default=now, onupdate=now)
    error: Mapped[str] = mapped_column(Text, default="")


class Delivery(Base):
    __tablename__ = "deliveries"
    id: Mapped[int] = mapped_column(primary_key=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id"))
    channel: Mapped[str]
    state: Mapped[str] = mapped_column(default="pending")
    attempt: Mapped[int] = mapped_column(default=0)
    due: Mapped[datetime] = mapped_column(default=now)
    error: Mapped[str] = mapped_column(default="")


class Preferences(Base):
    __tablename__ = "preferences"
    id: Mapped[int] = mapped_column(primary_key=True)
    threshold: Mapped[float] = mapped_column(default=0.0)
    enabled: Mapped[list] = mapped_column(
        JSON, default=lambda: ["email", "telegram", "sheets"]
    )
