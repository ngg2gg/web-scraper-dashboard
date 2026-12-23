export type Listing = {
  id: number;
  sku: string;
  title: string;
  store: string;
  price: number | null;
  available: boolean | null;
  history: (number | null)[];
  at: string | null;
  url: string;
  render: boolean;
  hours: number;
  enabled: boolean;
  selectors: Record<string, string>;
  due: string;
};
export type Product = {
  sku: string;
  title: string;
  offers: Listing[];
  gap: number | null;
};
export type Dashboard = {
  demo: boolean;
  dates: string[];
  listings: Listing[];
  changes: {
    id: number;
    listing: number;
    at: string;
    price: number;
    previous: number;
  }[];
  metrics: number[][];
  jobs: {
    id: number;
    listing: number;
    created: string;
    attempt: number;
    error: string;
    state: string;
  }[];
  channels: Record<string, boolean>;
  enabled: string[];
  threshold: number;
  origins: string[];
  deliveries: {
    id: number;
    channel: string;
    state: string;
    attempt: number;
    error: string;
    quote: number;
  }[];
};
export const own = "Your store";
export const money = (v: number | null | undefined) =>
  v == null
    ? "—"
    : (v / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });
export const pct = (n: number) =>
  (n > 0 ? "+" : "") + Number(n.toFixed(1)) + "%";
export function age(date: string) {
  const mins = Math.max(0, Math.floor((Date.now() - Date.parse(date)) / 60000));
  return mins < 1
    ? "Just now"
    : mins < 60
      ? mins + "m ago"
      : mins < 1440
        ? Math.floor(mins / 60) + "h ago"
        : Math.floor(mins / 1440) + "d ago";
}
export function group(items: Listing[]) {
  const groups = new Map<string, Listing[]>();
  for (const x of items) {
    if (!groups.has(x.sku)) groups.set(x.sku, []);
    groups.get(x.sku)!.push(x);
  }
  return Array.from(groups, ([sku, offers]) => {
    const mine = offers.find((o) => o.store === own);
    const comps = offers.filter((o) => o.store !== own && o.price);
    const mean = comps.reduce((sum, o) => sum + o.price!, 0) / comps.length;
    return {
      sku,
      title: mine?.title || offers[0].title,
      offers,
      gap: mine?.price && mean ? (mine.price / mean - 1) * 100 : null,
    };
  });
}
export function compare(
  products: Product[],
  query: string,
  filter: string,
  sort: string,
  asc: boolean,
) {
  const value = (p: Product) =>
    sort === "title"
      ? p.title
      : sort === "gap"
        ? p.gap
        : p.offers.find((x) => x.store === sort)?.price;
  return products
    .filter(
      (p) =>
        (p.sku + " " + p.title + " " + p.offers.map((o) => o.store).join(" "))
          .toLowerCase()
          .includes(query.trim().toLowerCase()) &&
        (filter === "All products" ||
          (filter === "Above market"
            ? p.gap != null && p.gap > 0
            : filter === "Below market"
              ? p.gap != null && p.gap < 0
              : p.offers.some((o) => o.available === false))),
    )
    .sort((a, b) => {
      const x = value(a),
        y = value(b);
      return x == null
        ? y == null
          ? 0
          : 1
        : y == null
          ? -1
          : (asc ? 1 : -1) * (x < y ? -1 : x > y ? 1 : 0);
    });
}
export async function request(url: string, method = "GET", body?: unknown) {
  const r = await fetch("/api/" + url, {
    method,
    headers: { "X-PricePilot": "1", "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Request failed. Check the fields and try again.",
    );
  }
  return r.json();
}
