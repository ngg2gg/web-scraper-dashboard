import csv
from io import BytesIO, StringIO

from fastapi import Response
from openpyxl import Workbook
from sqlalchemy import select

from .analytics import latest
from .models import Listing
from .notifications import public


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export(s, kind, ids):
    rows = [
        ["SKU", "Product", "Store", "USD", "Availability", "Last checked (UTC)", "URL"]
    ]
    quotes = latest(s)
    for x in s.scalars(select(Listing).order_by(Listing.id)):
        if ids and x.id not in ids:
            continue
        q = quotes.get(x.id)
        rows.append(
            list(
                map(
                    safe,
                    [
                        x.sku,
                        x.title,
                        x.store,
                        q.cents / 100 if q else None,
                        ("In stock" if q.available else "Out of stock")
                        if q
                        else "Unknown",
                        q.at.isoformat() if q else None,
                        public(x.url),
                    ],
                )
            )
        )
    if kind == "csv":
        buf = StringIO()
        csv.writer(buf).writerows(rows)
        body = buf.getvalue().encode("utf-8-sig")
        mime = "text/csv"
    else:
        wb = Workbook()
        sheet = wb.active
        sheet.title = "Competitor prices"
        for row in rows:
            sheet.append(row)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for col, width in zip("ABCDEFG", [18, 36, 22, 16, 20, 30, 60]):
            sheet.column_dimensions[col].width = width
        for c in sheet["D"][1:]:
            c.number_format = '"$"#,##0.00'
        buf = BytesIO()
        wb.save(buf)
        body = buf.getvalue()
        mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        body,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="pricepilot.{kind}"'},
    )
