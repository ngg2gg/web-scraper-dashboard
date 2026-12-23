"""Robots-aware, GET-only collector. Every network fetch passes through Gate."""

import os
import re
import time
from datetime import UTC, datetime
from decimal import Decimal
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import httpx
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from protego import Protego

from . import config


class Blocked(ValueError):
    """A policy or extraction error that should never be retried automatically."""


def origin(url):
    u = urlsplit(url)
    host = f"{u.scheme}://{u.netloc}"
    if (
        host not in config.ORIGINS
        or (u.scheme != "https" and host != config.SHOP)
        or not u.hostname
        or u.username is not None
        or u.fragment
        or "\\" in url
        or any(c.isspace() for c in url)
        or str(httpx.URL(url)).split("/", 3)[:3] != host.split("/")
    ):
        raise Blocked(
            "Only authorized origins are allowed. Check ALLOWED_ORIGINS and the exact URL."
        )
    return host


def cooldown(value):
    """Delay at least as long as the server asks, including HTTP dates."""
    if value.isdigit():
        return max(3600, int(value))
    try:
        until = parsedate_to_datetime(value)
        return max(3600, int((until - datetime.now(UTC)).total_seconds()) + 1)
    except (ValueError, TypeError, OverflowError):
        return 86400


class Gate:
    def __init__(self, url, redis):
        self.host = origin(url)
        self.key = "gate:" + urlsplit(url).hostname
        self.redis = redis
        self.delay = config.GAP
        self.rules = None
        key = f"robots:{self.host}"
        cached = redis.get(key)
        if cached is None:
            body, _ = self.get(self.host + "/robots.txt", robots=True)
            if body.lstrip().startswith("<"):
                raise Blocked("Invalid robots.txt response")
            redis.setex(key, 1800, body)
        else:
            body = cached.decode()
        self.rules = Protego.parse(body)
        self.delay = max(self.delay, self.rules.crawl_delay(config.AGENT) or 0)
        rate = self.rules.request_rate(config.AGENT)
        if rate and rate.requests <= 0:
            raise Blocked("Requests not permitted")
        if rate:
            self.delay = max(self.delay, rate.seconds / max(1, rate.requests))
        if rate and (rate.start_time or rate.end_time):
            raise Blocked("Time-restricted crawling is not supported")
        if self.rules.visit_time(config.AGENT):
            raise Blocked("Time-restricted crawling is not supported")
        if self.delay > 60:
            raise Blocked("Site requests a longer interval than this worker supports")

    def get(self, url, robots=False):
        if origin(url) != self.host:
            raise Blocked("Cross-origin request denied")
        if not robots and not self.rules.can_fetch(url, config.AGENT):
            raise Blocked("Disallowed by robots.txt")
        # Atomically reserve the next request, including across worker processes.
        with self.redis.lock(self.key, timeout=155, blocking_timeout=65):
            remaining = self.redis.pttl(self.key + ":wait")
            if remaining > 60000:
                raise Blocked("Site requested a cooldown")
            time.sleep(
                max(
                    remaining / 1000,
                    self.delay
                    if not robots and remaining > 0 and self.delay > config.GAP
                    else 0,
                )
            )
            self.redis.psetex(self.key + ":wait", int(self.delay * 1000), 1)
            with httpx.stream(
                "GET",
                url,
                headers={"User-Agent": config.AGENT + "/1.0"},
                timeout=12,
                follow_redirects=False,
                trust_env=False,
            ) as r:
                if robots and r.status_code in (404, 410):
                    return "", "text/plain"
                if r.status_code == 429 or "retry-after" in r.headers:
                    self.redis.setex(
                        self.key + ":wait",
                        cooldown(r.headers.get("retry-after", "0")),
                        1,
                    )
                    raise Blocked("Server requested a cooldown")
                if r.status_code >= 500:
                    r.raise_for_status()
                if r.status_code != 200:
                    raise Blocked(
                        f"HTTP {r.status_code} (redirects and access restrictions are not followed)"
                    )
                buf = bytearray()
                for chunk in r.iter_bytes(65536):
                    buf.extend(chunk)
                    if len(buf) > 3_000_000:
                        raise Blocked("Response exceeds 3 MB")
                return buf.decode(
                    r.encoding or "utf-8", errors="replace"
                ), r.headers.get("content-type", "text/html")


def check_wall(html):
    soup = BeautifulSoup(html, "html.parser")
    if soup.select_one(
        'input[type="password"],iframe[src*="captcha" i],.g-recaptcha,[id*="challenge-form"]'
    ) or re.search(
        r"verify (that )?you are human|access denied|captcha|sign in to continue|just a moment\.\.\.",
        soup.get_text(" ", strip=True),
        re.IGNORECASE,
    ):
        raise Blocked("Access challenge detected")
    return soup


def extract(html, selectors):
    soup = check_wall(html)

    def field(key):
        node = soup.select_one(selectors[key])
        if node is None:
            raise Blocked(f"No match for {key} selector")
        text = (node.get("content") or node.get_text(" ", strip=True)).strip()
        if not text:
            raise Blocked(f"Empty {key}")
        return text

    name, raw, stock = field("name"), field("price"), field("availability")
    match = re.fullmatch(
        r"(?:USD\s*)?\$?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)(?:\s*USD)?", raw
    )
    if not match:
        raise Blocked("Expected a single US dollar price")
    cents = int(Decimal(match[1].replace(",", "")) * 100)
    if not 0 < cents <= 2_000_000_000:
        raise Blocked("Invalid price")
    if selectors["out"].casefold() in stock.casefold() or re.search(
        r"\b(not available|unavailable|sold out|not in stock|outofstock)\b",
        stock,
        re.IGNORECASE,
    ):
        available = False
    elif re.search(r"\b(in\s?stock|available|ships today)\b", stock, re.IGNORECASE):
        available = True
    else:
        raise Blocked("Unknown availability. Check the out-of-stock phrase.")
    return name[:240], cents, available


def collect(listing, redis):
    gate = Gate(listing.url, redis)
    html, mime = gate.get(listing.url)
    if "html" not in mime.lower():
        raise Blocked("Expected HTML")
    check_wall(html)
    if listing.render:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None,
                args=["--disable-webrtc"],
            )
            ctx = browser.new_context(
                user_agent=config.AGENT + "/1.0",
                service_workers="block",
                accept_downloads=False,
            )
            ctx.route_web_socket("**/*", lambda ws: ws.close())
            page = ctx.new_page()
            main = [True]
            failures = []

            def route(r):
                req = r.request
                if main and req.resource_type == "document":
                    main.pop()
                    return r.fulfill(body=html, content_type="text/html; charset=utf-8")
                if (
                    req.method != "GET"
                    or req.resource_type not in ("script", "xhr", "fetch")
                    or not req.url.startswith(gate.host + "/")
                ):
                    return r.abort()
                try:
                    body, typ = gate.get(req.url)
                    r.fulfill(body=body, content_type=typ)
                except Exception as exc:
                    failures.append(exc)
                    r.abort()

            ctx.route("**/*", route)
            page.goto(listing.url, wait_until="domcontentloaded", timeout=30000)
            try:
                for key in ("name", "price", "availability"):
                    page.wait_for_selector(
                        listing.selectors[key], state="attached", timeout=8000
                    )
            except Exception:
                if failures:
                    raise failures[0]
                check_wall(page.content())
                raise
            html = page.content()
            browser.close()
            if failures:
                raise failures[0]
    return extract(html, listing.selectors)
