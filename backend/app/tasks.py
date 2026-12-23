"""Database-backed queue. Beat dispatches work and recovers abandoned jobs."""

import logging
from datetime import timedelta

from celery import Celery
from redis import Redis
from sqlalchemy import select

from .collector import Blocked, collect
from .config import REDIS
from .models import Delivery, Job, Listing, Quote, Session, now
from .notifications import enqueue, send

# URL paths can contain a Telegram token. Do not emit HTTPX request lines.
logging.getLogger("httpx").setLevel(logging.WARNING)

celery = Celery("pricepilot", broker=REDIS)
celery.conf.update(
    task_ignore_result=True,
    worker_prefetch_multiplier=1,
    task_time_limit=150,
    beat_schedule={"poll": {"task": "pilot.poll", "schedule": 5.0}},
)
redis = Redis.from_url(REDIS, socket_connect_timeout=3, socket_timeout=4)
active = ("queued", "sent", "running", "retry")


def schedule(s, item):
    existing = s.scalar(
        select(Job).where(Job.listing_id == item.id, Job.state.in_(active))
    )
    if existing:
        return existing
    job = Job(listing_id=item.id)
    s.add(job)
    item.due = now() + timedelta(hours=item.hours)
    s.flush()
    return job


@celery.task(name="pilot.poll")
def poll():
    t = now()
    with Session() as s:
        for item in s.scalars(
            select(Listing)
            .where(Listing.enabled, Listing.due <= t)
            .with_for_update(skip_locked=True)
            .limit(20)
        ):
            schedule(s, item)
        jobs = []
        for job in s.scalars(
            select(Job)
            .where(
                (Job.state == "queued")
                | ((Job.state == "retry") & (Job.updated <= t))
                | (
                    Job.state.in_(["sent", "running"])
                    & (Job.updated < t - timedelta(minutes=5))
                )
            )
            .order_by(Job.created)
            .with_for_update(skip_locked=True)
            .limit(10)
        ):
            if job.attempt >= 3:
                job.state = "failed"
                job.error += "Worker timed out"
                continue
            job.state = "sent"
            job.updated = t
            jobs.append(job.id)
        deliveries = []
        for d in s.scalars(
            select(Delivery)
            .where(Delivery.state.in_(["pending", "sending"]), Delivery.due <= t)
            .with_for_update(skip_locked=True)
            .limit(20)
        ):
            d.state = "sending"
            d.due = t + timedelta(minutes=5)
            deliveries.append(d.id)
        s.commit()
    for id in jobs:
        run.delay(id)
    for id in deliveries:
        deliver.delay(id)


@celery.task
def run(id):
    with Session() as s:
        job = s.get(Job, id, with_for_update=True)
        if not job or job.state != "sent":
            return
        job.attempt += 1
        job.state = "running"
        item = s.get(Listing, job.listing_id)
        s.commit()
        try:
            title, cents, available = collect(item, redis)
        except Exception as e:
            terminal = isinstance(e, Blocked) or job.attempt >= 3
            job.state = "failed" if terminal else "retry"
            reason = str(e)[:300] if isinstance(e, Blocked) else type(e).__name__
            job.error += f"Attempt {job.attempt}: {reason}\n"
            job.updated = now() + timedelta(seconds=0 if terminal else 30 * job.attempt)
            s.commit()
            return
        last = s.scalar(
            select(Quote)
            .where(Quote.listing_id == item.id)
            .order_by(Quote.at.desc())
            .limit(1)
        )
        item.title = title
        q = Quote(
            listing_id=item.id,
            cents=cents,
            available=available,
            previous=last.cents if last else None,
        )
        s.add(q)
        s.flush()
        enqueue(s, q)
        job.state = "success"
        s.commit()


@celery.task
def deliver(id):
    with Session() as s:
        d = s.get(Delivery, id, with_for_update=True)
        if not d or d.state != "sending":
            return
        q = s.get(Quote, d.quote_id)
        d.attempt += 1
        try:
            send(d.channel, s.get(Listing, q.listing_id), q)
            d.state = "delivered"
            d.error = ""
        except Exception as e:
            d.error = type(e).__name__
            d.state = "failed" if d.attempt >= 3 else "pending"
            d.due = now() + timedelta(minutes=d.attempt)
        s.commit()
