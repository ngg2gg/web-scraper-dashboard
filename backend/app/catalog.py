# Offline fixtures. Each tuple is a SKU, public display name and USD list price.
CATALOG = [
    ("WH-1000XM5", "Sony WH-1000XM5", 349),
    ("APP2", "AirPods Pro 2", 229),
    ("MX-3S", "Logitech MX Master 3S", 99),
    ("AW-S10", "Apple Watch Series 10", 399),
    ("EOS-R50", "Canon EOS R50", 679),
    ("QC-ULTRA", "Bose QuietComfort Ultra", 429),
    ("IP-16", "iPhone 16", 799),
    ("MBA-M3", "MacBook Air M3", 1099),
    ("JBL-F6", "JBL Flip 6", 129),
    ("GAL-S24", "Samsung Galaxy S24", 799),
    ("IPAD-AIR", "iPad Air 11-inch", 599),
    ("MX-KEYS", "Logitech MX Keys S", 109),
    ("SONOS-ERA", "Sonos Era 100", 249),
    ("XM4", "Sony WH-1000XM4", 279),
    ("PS5-S", "PlayStation 5 Slim", 499),
    ("HERO13", "GoPro HERO13 Black", 399),
    ("BUDS3", "Samsung Galaxy Buds3", 179),
    ("KD-PW", "Kindle Paperwhite", 159),
    ("PIX-9", "Google Pixel 9", 749),
    ("BOSE-FLEX", "Bose SoundLink Flex", 149),
    ("FIT-6", "Fitbit Charge 6", 159),
    ("NIK-Z50", "Nikon Z50", 849),
    ("BEATS-S", "Beats Studio Pro", 299),
    ("ROG-M", "ASUS ROG Harpe Ace", 119),
]
STORES = ["Your store", "Amazon", "Best Buy", "Walmart"]
SELECTORS = dict(name="h1", price=".price", availability=".stock", out="Out of stock")


def path(i, k):
    return f"/products/{i}/{k}"


def price(i, k):
    if i == 0:
        return [34999, 32999, 35999, 33999][k]
    if i == 1:
        return [22900, 21900, 23900, 22400][k]
    if i == 2:
        return [9999, 8999, 9499, 8499][k]
    return (
        int(round(CATALOG[i][2] * (1 + ((i * 13 + k * 7) % 17 - 9) / 100))) * 100 + 99
    )


def stock(i, k):
    return (i * 5 + k) % 19 != 0 or i == 0
