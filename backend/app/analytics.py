from collections import defaultdict
from datetime import timedelta

from sqlalchemy import func, select

from .models import Listing, Quote, now
from .notifications import public


def latest(s):
    ids = select(func.max(Quote.id)).group_by(Quote.listing_id)
    return {q.listing_id: q for q in s.scalars(select(Quote).where(Quote.id.in_(ids)))}


def snapshot(s, days):
    end = now().date()
    start = end - timedelta(days=2 * days - 1)
    items = list(s.scalars(select(Listing).order_by(Listing.id)))
    listings = {x.id: x for x in items}
    last = latest(s)
    history = defaultdict(dict)
    rises = [0] * (days * 2)
    falls = rises.copy()
    changes = []
    for q in s.scalars(
        select(Quote).where(Quote.at >= start).order_by(Quote.at, Quote.id)
    ):
        day = (q.at.date() - start).days
        history[q.listing_id][day] = q.cents
        if (
            q.previous
            and q.cents != q.previous
            and listings[q.listing_id].store != "Your store"
        ):
            (rises if q.cents > q.previous else falls)[day] += 1
            if day >= days:
                changes.append(
                    dict(
                        id=q.id,
                        listing=q.listing_id,
                        at=q.at.isoformat() + "Z",
                        price=q.cents,
                        previous=q.previous,
                    )
                )
    products = {}
    rows = []
    for x in items:
        q = last.get(x.id)
        products[x.sku] = min(products.get(x.sku, x.created), x.created)
        rows.append(
            dict(
                id=x.id,
                sku=x.sku,
                store=x.store,
                title=x.title,
                render=x.render,
                hours=x.hours,
                enabled=x.enabled,
                due=x.due.isoformat() + "Z",
                selectors=x.selectors,
                url=public(x.url),
                price=q.cents if q else None,
                available=q.available if q else None,
                at=q.at.isoformat() + "Z" if q else None,
                history=[history[x.id].get(i) for i in range(days, 2 * days)],
            )
        )
    counts = []
    gaps = []
    seen = {}
    for day in range(days * 2):
        counts.append(
            sum(1 for t in products.values() if (t.date() - start).days <= day)
        )
        offers = defaultdict(list)
        own = {}
        for x in items:
            if day in history[x.id]:
                seen[x.id] = history[x.id][day]
            if x.id not in seen:
                continue
            if x.store == "Your store":
                own[x.sku] = seen[x.id]
            else:
                offers[x.sku].append(seen[x.id])
        values = [
            (price * len(offers[k]) / sum(offers[k]) - 1) * 100
            for k, price in own.items()
            if offers[k]
        ]
        gaps.append(round(sum(values) / len(values), 2) if values else None)
    return dict(
        listings=rows,
        changes=changes[::-1][:200],
        dates=[(start + timedelta(days=i)).isoformat() for i in range(days, 2 * days)],
        metrics=[counts, falls, rises, gaps],
    )
