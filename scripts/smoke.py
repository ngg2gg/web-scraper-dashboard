"""Exercise the running demo only. Changes one fixture price, then restores it."""

import json
import time
import urllib.request

API = "http://127.0.0.1:8180/api"
SHOP = "http://127.0.0.1:8181"


def get(url, method="GET"):
    req = urllib.request.Request(url, headers={"X-PricePilot": "1"}, method=method)
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.load(response)


def snapshot():
    data = get(API + "/dashboard?days=7")
    assert data["demo"] and not any(data["channels"].values()), (
        "Use a demo stack without outbound channels"
    )
    return data


def run(item):
    id = get(API + "/listings/" + str(item["id"]) + "/run", "POST")["id"]
    for _ in range(90):
        time.sleep(1)
        data = snapshot()
        job = next(j for j in data["jobs"] if j["id"] == id)
        if job["state"] == "failed":
            raise AssertionError(job)
        if job["state"] == "success":
            offer = next(x for x in data["listings"] if x["id"] == item["id"])
            print(
                f"Job #{id}: {offer['title']} / {offer['store']} / USD {offer['price'] / 100:.2f} / in stock: {offer['available']}",
                flush=True,
            )
            assert offer["available"] and offer["title"] == "Sony WH-1000XM5"
            return offer["price"]
    raise TimeoutError(job)


if __name__ == "__main__":
    items = {x["url"]: x for x in snapshot()["listings"]}
    static = items[SHOP + "/products/0/1"]
    dynamic = items[SHOP + "/products/0/3"]
    assert dynamic["render"] and not static["render"]
    assert run(static) > 0
    before = run(dynamic)
    toggle = SHOP + "/sale/0/3"
    sale = get(toggle, "POST")["sale"]
    try:
        new = run(dynamic)
        assert new == before + (-1000 if sale else 1000)
        change = snapshot()["changes"][0]
        assert (change["listing"], change["price"], change["previous"]) == (
            dynamic["id"],
            new,
            before,
        )
    finally:
        get(toggle, "POST")
        assert run(dynamic) == before
    print("Static and rendered collection, price change and restoration passed.")
