"""Idempotent demo timeline. No external network requests."""

from datetime import timedelta
from random import Random

from sqlalchemy import select

from .catalog import CATALOG, SELECTORS, STORES, path, price, stock
from .config import DEMO, SHOP
from .models import Listing, Preferences, Quote, Session, now


def seed(s):
    if not s.get(Preferences, 1):
        s.add(Preferences(id=1))
    if not DEMO or s.scalar(select(Listing.id).limit(1)):
        s.commit()
        return
    rng = Random(41)
    today = now()
    latest = [
        (0, 1, 5, 2000),
        (1, 2, 18, -1000),
        (2, 3, 36, 1000),
        (3, 1, 58, -1500),
        (4, 2, 104, 3200),
    ]
    for i, (sku, title, base) in enumerate(CATALOG):
        for k, store in enumerate(STORES):
            start = 181 if i < 19 else [27, 21, 15, 11, 4][i - 19]
            item = Listing(
                sku=sku,
                store=store,
                title=title,
                url=SHOP + path(i, k),
                selectors=SELECTORS,
                render=k == 3,
                hours=12,
                due=today + timedelta(minutes=30 + i * 12 + 3 * k),
                created=today - timedelta(days=start),
            )
            s.add(item)
            s.flush()
            current = price(i, k)
            extra = next(((m, d) for a, b, m, d in latest if (a, b) == (i, k)), None)
            prev = None
            # Walk backwards from the known price so older promotions roll off
            # naturally instead of all expiring on the penultimate day.
            values = [current, current + (extra[1] if extra else 0)]
            for _ in range(2, start + 1):
                drift = rng.randint(-6, 7)
                values.append(
                    current + round(base * drift / 500) * 500
                    if rng.random() < 0.34
                    else values[-1]
                )
            for day in range(start, -1, -1):
                at = today - timedelta(days=day)
                if day == 0:
                    at -= timedelta(
                        minutes=extra[0] if extra else rng.randint(130, 420)
                    )
                if i == 0 and day < 31:
                    curves = [
                        [
                            349,
                            349,
                            349,
                            344,
                            345,
                            349,
                            349,
                            355,
                            359,
                            359,
                            354,
                            349,
                            349,
                            349,
                            342,
                            339,
                            339,
                            345,
                            349,
                            349,
                            349,
                            359,
                            359,
                            354,
                            349,
                            349,
                            349,
                            355,
                            355,
                            349,
                            349,
                        ],
                        [
                            327,
                            329,
                            329,
                            335,
                            329,
                            325,
                            319,
                            319,
                            323,
                            329,
                            329,
                            329,
                            335,
                            339,
                            329,
                            326,
                            319,
                            319,
                            329,
                            335,
                            329,
                            329,
                            329,
                            322,
                            320,
                            329,
                            335,
                            339,
                            349,
                            349,
                            329,
                        ],
                        [
                            369,
                            369,
                            364,
                            359,
                            359,
                            359,
                            369,
                            374,
                            369,
                            369,
                            369,
                            364,
                            359,
                            359,
                            369,
                            374,
                            374,
                            369,
                            369,
                            365,
                            359,
                            359,
                            365,
                            369,
                            375,
                            375,
                            369,
                            369,
                            359,
                            359,
                            359,
                        ],
                        [
                            339,
                            339,
                            345,
                            349,
                            349,
                            339,
                            335,
                            329,
                            335,
                            335,
                            339,
                            339,
                            345,
                            345,
                            339,
                            335,
                            329,
                            334,
                            339,
                            345,
                            345,
                            349,
                            339,
                            339,
                            339,
                            347,
                            349,
                            345,
                            339,
                            339,
                            339,
                        ],
                    ]
                    value = curves[k][30 - day] * 100 + 99
                else:
                    value = values[day]
                if day == 0:
                    value = current
                s.add(
                    Quote(
                        listing_id=item.id,
                        cents=value,
                        previous=prev,
                        available=stock(i, k),
                        at=at,
                    )
                )
                prev = value
    s.commit()


if __name__ == "__main__":
    with Session() as session:
        seed(session)
