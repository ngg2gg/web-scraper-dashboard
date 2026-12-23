import { useState } from "react";
import {
  ArrowUpDown,
  ArrowDown,
  ArrowUp,
  ChevronRight,
  ChevronLeft,
  Play,
  RotateCw,
  SlidersHorizontal,
  SquarePen,
  ExternalLink,
  Search,
  Store,
} from "lucide-react";
import {
  type Dashboard,
  type Listing,
  type Product,
  money,
  pct,
  age,
  own,
} from "./data";
import { Thumb } from "./charts";

export function StoreMark({ name }: { name: string }) {
  if (name === own) return <Store size={16} color="#2b64f4" />;
  if (name === "Amazon") return <span className="amazon">a</span>;
  if (name === "Walmart")
    return (
      <svg width="17" height="17" viewBox="0 0 20 20">
        {Array.from({ length: 6 }, (_, i) => (
          <path
            key={i}
            transform={"rotate(" + i * 60 + " 10 10)"}
            d="M10 2V6"
            stroke="#f5a811"
            strokeWidth="3"
            strokeLinecap="round"
          />
        ))}
      </svg>
    );
  if (name === "Best Buy")
    return (
      <span className="best">
        BEST
        <br />
        BUY
      </span>
    );
  return <Store size={15} />;
}
export function SortButton({
  value,
  name,
  sort,
  change,
  asc,
}: {
  value: string;
  name: string;
  sort: string;
  change: (s: string) => void;
  asc: boolean;
}) {
  const Icon = value === sort ? (asc ? ArrowUp : ArrowDown) : ArrowUpDown;
  return (
    <button className="flex items-center gap-2" onClick={() => change(value)}>
      {name === value && <StoreMark name={name} />}
      {name}
      <Icon size={13} />
    </button>
  );
}
export function SearchBox({
  value,
  onChange,
}: {
  value: string;
  onChange: (s: string) => void;
}) {
  return (
    <label className="search">
      <Search size={16} />
      <input
        type="search"
        placeholder="Search products..."
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  );
}
export function Comparison({
  products,
  stores,
  sort,
  change,
  asc,
  open,
  query,
  setQuery,
  filter,
  setFilter,
}: {
  products: Product[];
  stores: string[];
  sort: string;
  change: (s: string) => void;
  asc: boolean;
  open: (sku: string) => void;
  query: string;
  setQuery: (s: string) => void;
  filter: string;
  setFilter: (s: string) => void;
}) {
  const [page, setPage] = useState(0);
  const index = Math.max(0, Math.min(page, Math.ceil(products.length / 8) - 1));
  return (
    <article className="card comparison">
      <div className="row flex-wrap gap-3">
        <h2>Competitor comparison</h2>
        <div className="flex gap-2">
          <SearchBox
            value={query}
            onChange={(s) => {
              setQuery(s);
              setPage(0);
            }}
          />
          <label className="btn picker">
            <SlidersHorizontal size={15} />
            {filter === "All products" ? "Filter" : filter}
            <select
              aria-label="Filter products"
              value={filter}
              onChange={(e) => {
                setFilter(e.target.value);
                setPage(0);
              }}
            >
              {[
                "All products",
                "Above market",
                "Below market",
                "Out of stock",
              ].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
        </div>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                ["title", "Product"],
                ...stores.map((s) => [s, s]),
                ["gap", "Price gap"],
              ].map(([value, name]) => (
                <th key={value}>
                  <SortButton {...{ value, name, sort, change, asc }} />
                </th>
              ))}
              <th />
            </tr>
          </thead>
          <tbody>
            {products.slice(index * 8, index * 8 + 8).map((p) => (
              <tr
                key={p.sku}
                className="interactive"
                onClick={() => open(p.sku)}
              >
                <td>
                  <button className="flex items-center gap-3 font-semibold">
                    <Thumb title={p.title} />
                    {p.title}
                  </button>
                </td>
                {stores.map((s) => {
                  const o = p.offers.find((x) => x.store === s);
                  return (
                    <td key={s} className={s === own ? "font-semibold" : ""}>
                      {o?.available === false ? (
                        <span title={money(o.price)} className="muted">
                          Out of stock
                        </span>
                      ) : (
                        money(o?.price)
                      )}
                    </td>
                  );
                })}
                <td>
                  {p.gap == null ? (
                    "—"
                  ) : (
                    <span className={"delta " + (p.gap > 0 ? "red" : "green")}>
                      {pct(p.gap)}
                    </span>
                  )}
                </td>
                <td>
                  <ChevronRight size={16} color="#8b96a9" />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!products.length && <p className="empty">No matching products.</p>}
      <footer className="row">
        <small>
          {products.length ? index * 8 + 1 : 0}–
          {Math.min((index + 1) * 8, products.length)} of {products.length}{" "}
          products
        </small>
        <div className="flex items-center gap-3">
          <button
            className="btn"
            aria-label="Previous page"
            disabled={!index}
            onClick={() => setPage(index - 1)}
          >
            <ChevronLeft size={15} />
          </button>
          {index + 1}
          <button
            className="btn"
            aria-label="Next page"
            disabled={(index + 1) * 8 >= products.length}
            onClick={() => setPage(index + 1)}
          >
            <ChevronRight size={15} />
          </button>
        </div>
      </footer>
    </article>
  );
}
export function Jobs({
  data,
  run,
}: {
  data: Dashboard;
  run: (o: Listing) => void;
}) {
  return (
    <article className="card scroll">
      <table>
        <thead>
          <tr>
            {[
              "Job",
              "Product",
              "Store",
              "Queued",
              "Status",
              "Attempts",
              "Error log",
              "",
            ].map((s) => (
              <th key={s}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.jobs.map((j) => {
            const x = data.listings.find((o) => o.id === j.listing)!;
            return (
              <tr key={j.id}>
                <td>#{j.id}</td>
                <td>{x.title}</td>
                <td>{x.store}</td>
                <td title={j.created}>{age(j.created)}</td>
                <td>
                  <span
                    className={
                      "delta " +
                      (j.state === "success"
                        ? "green"
                        : j.state === "failed"
                          ? "red"
                          : "blue")
                    }
                  >
                    {j.state}
                  </span>
                </td>
                <td>{j.attempt}</td>
                <td className="whitespace-pre-wrap! max-w-72">
                  {j.error || "—"}
                </td>
                <td>
                  {["failed", "success"].includes(j.state) && (
                    <button className="btn" onClick={() => run(x)}>
                      <RotateCw size={14} />
                      {j.state === "failed" ? "Retry" : "Run again"}
                    </button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {!data.jobs.length && (
        <p className="empty">No jobs yet. Start a collection from Scrapers.</p>
      )}
    </article>
  );
}
export function Sources({
  items,
  edit,
  run,
}: {
  items: Listing[];
  edit: (x: Listing) => void;
  run: (x: Listing) => void;
}) {
  const [q, set] = useState("");
  const filtered = items.filter((o) =>
    (o.title + " " + o.store + " " + o.sku)
      .toLowerCase()
      .includes(q.toLowerCase()),
  );
  return (
    <article className="card">
      <div className="row">
        <h2>Sources ({filtered.length})</h2>
        <SearchBox value={q} onChange={set} />
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Product",
                "Store",
                "Price",
                "Method",
                "Schedule",
                "Last checked",
                "Actions",
              ].map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((x) => (
              <tr key={x.id}>
                <td>
                  <a
                    href={x.url}
                    className="flex items-center gap-2 hover:text-blue-600"
                    target="_blank"
                    rel="noreferrer"
                  >
                    {x.title}
                    <ExternalLink size={13} />
                  </a>
                </td>
                <td>{x.store}</td>
                <td>{money(x.price)}</td>
                <td>{x.render ? "Playwright" : "Static HTML"}</td>
                <td title={"Next check " + x.due}>
                  {x.enabled ? "Every " + x.hours + "h" : "Paused"}
                </td>
                <td>{x.at ? age(x.at) : "Never"}</td>
                <td>
                  <div className="flex gap-2">
                    <button className="btn" onClick={() => run(x)}>
                      <Play size={13} />
                      Run
                    </button>
                    <button
                      className="btn"
                      aria-label={"Edit " + x.title + " " + x.store}
                      onClick={() => edit(x)}
                    >
                      <SquarePen size={15} />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!filtered.length && <p className="empty">No sources found.</p>}
    </article>
  );
}
