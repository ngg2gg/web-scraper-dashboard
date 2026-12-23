"""Self-contained retail fixture. All product data is synthetic."""

import json

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse

from .catalog import CATALOG, STORES, path, price, stock

app = FastAPI(title="PricePilot demo mall")
sale = set()


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return "User-agent: *\nAllow: /products/\nDisallow: /private/\nDisallow: /sale/\nCrawl-delay: 2\n"


def page(body):
    return f"""<!doctype html><html lang="en"><meta charset=utf-8><title>Demo mall</title>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>body{{font:16px/1.7 system-ui;color:#14213b;background:#f2f6ff;max-width:860px;margin:6vh auto;padding:20px}}
    article{{background:white;border:1px solid #ddd;border-radius:18px;padding:32px}} a,.price{{color:#2058eb}}
    .price{{font-size:32px;font-weight:bold}} button{{padding:12px;border:0;background:#2058eb;color:white;border-radius:8px;cursor:pointer}}
    td{{padding:5px 12px}} a{{text-decoration:none}}</style><article><a href="/">◈ Demo mall</a> · Local test fixture
    {body}<hr>Automated collection of product pages permitted at one request every two seconds. Simulated offers only.</article></html>"""


@app.get("/", response_class=HTMLResponse)
def catalog():
    rows = "".join(
        "<tr><td>"
        + name
        + "</td>"
        + "".join(
            f'<td><a href="{path(i, k)}">{s}</a></td>' for k, s in enumerate(STORES)
        )
        + "</tr>"
        for i, (_, name, _) in enumerate(CATALOG)
    )
    return page(
        "<h1>Electronics</h1><p>Walmart listings use client-side rendering.</p><table>"
        + rows
        + "</table>"
    )


@app.post("/sale/{i}/{k}")
def toggle(i: int, k: int):
    check(i, k)
    sale.symmetric_difference_update({(i, k)})
    return {"sale": (i, k) in sale}


def check(i, k):
    if not (0 <= i < len(CATALOG) and 0 <= k < len(STORES)):
        raise HTTPException(404)


@app.get("/products/{i}/{k}", response_class=HTMLResponse)
def product(i: int, k: int):
    check(i, k)
    cents = price(i, k) - (1000 if (i, k) in sale else 0)
    detail = f'<h1>{CATALOG[i][1]}</h1><div class="price">${cents / 100:,.2f}</div><p class="stock">{"In stock" if stock(i, k) else "Out of stock"}</p>'
    if k == 3:
        detail = f'<main></main><script>setTimeout(()=>document.querySelector("main").innerHTML={json.dumps(detail)},180)</script>'
    return page(
        f"<p>{STORES[k]}</p>"
        + detail
        + f"""<button onclick="fetch('/sale/{i}/{k}',{{method:'POST'}}).then(()=>location.reload())">Toggle $10 discount</button>"""
    )
