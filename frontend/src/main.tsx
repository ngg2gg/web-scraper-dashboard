import { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  Package,
  Store,
  Bell,
  Settings2,
  History as Clock,
  Search,
  ChevronDown,
  Download,
  CalendarDays,
  Plus,
  X,
  Menu,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Globe2,
  CircleHelp,
  ArrowUpRight,
  ChevronRight,
  PanelLeft,
  FlaskConical,
  Activity,
  Play,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./style.css";
import {
  type Dashboard,
  type Listing,
  request,
  group,
  compare,
  money,
  own,
  age,
} from "./data";
import { Changes, History, Metrics, Thumb } from "./charts";
import { Comparison, Jobs, Sources, StoreMark } from "./tables";
import { Settings, SourceForm } from "./forms";

const nav = [
  ["Overview", LayoutDashboard],
  ["Products", Package],
  ["Competitors", Store],
  ["Price alerts", Bell],
  ["Scrapers", Globe2],
  ["Job history", Clock],
  ["Settings", Settings2],
] as const;
const readPage = () =>
  Math.max(
    0,
    nav.findIndex(([s]) => s === decodeURIComponent(location.hash.slice(1))),
  );
function App() {
  const [data, setData] = useState<Dashboard>(),
    [error, setError] = useState(""),
    [days, period] = useState(30);
  const [page, setPage] = useState(readPage),
    [menu, setMenu] = useState(""),
    [mobile, show] = useState(false),
    [collapsed, collapse] = useState(false);
  const [modal, setModal] = useState(""),
    [source, edit] = useState<Listing>(),
    [detail, open] = useState(""),
    [sku, choose] = useState(""),
    [toast, notify] = useState("");
  const [query, setQuery] = useState(""),
    [filter, setFilter] = useState("All products"),
    [sort, setSort] = useState(""),
    [asc, dir] = useState(true),
    [search, setSearch] = useState("");
  const [seen, mark] = useState(Number(localStorage.getItem("seen") || 0));
  const ref = useRef<HTMLInputElement>(null);
  const fetchId = useRef(0);
  const refresh = useCallback(async () => {
    const n = ++fetchId.current;
    try {
      const d = await request("dashboard?days=" + days);
      if (n === fetchId.current) {
        setData(d);
        setError("");
      }
    } catch {
      if (n === fetchId.current)
        setError("Could not reach PricePilot. Retrying…");
    }
  }, [days]);
  const working = data?.jobs.some(
    (j) => !["success", "failed"].includes(j.state),
  );
  useEffect(() => {
    refresh();
    const t = setInterval(refresh, working ? 2500 : 30000);
    return () => clearInterval(t);
  }, [refresh, working]);
  function close() {
    setModal("");
    open("");
    setMenu("");
    show(false);
  }
  function go(p: number) {
    close();
    setQuery("");
    setSearch("");
    setFilter("All products");
    setPage(p);
    location.hash = nav[p][0];
    window.scrollTo(0, 0);
  }
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        close();
        ref.current?.blur();
      }
      if (e.key === "k" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        ref.current?.focus();
      }
    };
    const hash = () => {
      setPage(readPage());
      close();
    };
    const click = (e: MouseEvent) => {
      if (!(e.target as Element).closest(".drop")) setMenu("");
    };
    window.addEventListener("keydown", key);
    window.addEventListener("hashchange", hash);
    window.addEventListener("click", click);
    return () => {
      window.removeEventListener("keydown", key);
      window.removeEventListener("hashchange", hash);
      window.removeEventListener("click", click);
    };
  }, []);
  useEffect(() => {
    const t = setTimeout(() => notify(""), 3600);
    return () => clearTimeout(t);
  }, [toast]);
  useEffect(() => {
    if (page === 3 && data?.changes.length) {
      const n = Math.max(...data.changes.map((c) => c.id));
      mark(n);
      localStorage.setItem("seen", String(n));
    }
  }, [page, data]);
  if (!data)
    return (
      <div className="h-screen grid place-items-center">
        {error || "Loading PricePilot…"}
      </div>
    );
  const profile =
    localStorage.getItem("displayName") ||
    (data.demo ? "Alex Morgan" : "My workspace");
  const d = data,
    products = group(d.listings),
    stores = Array.from(new Set(d.listings.map((x) => x.store))).sort(
      (a, b) => Number(b === own) - Number(a === own),
    );
  const filtered = compare(products, query, filter, sort, asc),
    detailProduct = products.find((p) => p.sku === detail);
  const results = compare(products, search, "All products", "", true);
  const newCount = d.changes.filter(
    (c) => Date.now() - Date.parse(c.at) < 86400000 && c.id > seen,
  ).length;
  const change = (s: string) => {
    dir(s !== sort || !asc);
    setSort(s);
  };
  const toggle = (s: string) => setMenu(menu === s ? "" : s);
  const save = (msg: string) => {
    close();
    notify(msg);
    refresh();
  };
  async function run(x: Listing) {
    try {
      const j = await request("listings/" + x.id + "/run", "POST");
      save("Job #" + j.id + " queued · " + x.title);
      go(5);
    } catch (e) {
      notify((e as Error).message);
    }
  }
  const newSource = (x?: Listing) => {
    edit(x);
    setModal("edit");
  };
  const navItem = (i: number) => {
    const [name, Icon] = nav[i];
    return (
      <button
        key={i}
        className={"nav " + (page === i ? "selected" : "")}
        onClick={() => go(i)}
      >
        <Icon size={19} />
        {name}
        {i === 3 && !!newCount && <span className="count">{newCount}</span>}
      </button>
    );
  };
  const ids = filtered
    .flatMap((p) => p.offers.map((o) => "ids=" + o.id))
    .join("&");
  return (
    <div
      className={
        "app " + (mobile ? "show " : "") + (collapsed ? "collapsed" : "")
      }
    >
      {mobile && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => show(false)}
        />
      )}
      <aside>
        <button className="brand" onClick={() => go(0)}>
          <img src="/logo.svg" alt="" />
          PricePilot
        </button>
        <div className="navGroup">Workspace</div>
        {[0, 1, 2, 3].map(navItem)}
        <div className="navGroup">Automation</div>
        {[4, 5].map(navItem)}
        <div className="grow" />
        {d.demo && (
          <a
            href="http://127.0.0.1:8181"
            className="storeLink"
            target="_blank"
            rel="noreferrer"
          >
            <span className="dot" />
            <span>Local demo store</span>
            <ArrowUpRight size={16} />
          </a>
        )}
        <div className="divider" />
        {navItem(6)}
        <button className="nav" onClick={() => setModal("help")}>
          <CircleHelp size={19} />
          Help & resources
        </button>
      </aside>
      <main>
        <header>
          <button
            className="desk icon"
            aria-label="Toggle sidebar"
            onClick={() => collapse(!collapsed)}
          >
            <PanelLeft size={19} />
          </button>
          <button
            className="mobile icon"
            aria-label="Open navigation"
            onClick={() => show(true)}
          >
            <Menu size={22} />
          </button>
          <div className="drop global">
            <Search size={18} />
            <input
              ref={ref}
              type="search"
              aria-label="Global product search"
              placeholder="Search products..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setMenu("search");
              }}
              onFocus={() => setMenu("search")}
              onClick={() => setMenu("search")}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  go(1);
                  setQuery(search);
                  ref.current?.blur();
                }
              }}
            />
            <kbd>Ctrl K</kbd>
            {menu === "search" && (
              <div className="popover">
                {results.slice(0, 6).map((p) => (
                  <button
                    key={p.sku}
                    onClick={() => {
                      open(p.sku);
                      setMenu("");
                    }}
                  >
                    <Thumb title={p.title} />
                    {p.title}
                  </button>
                ))}
                {!results.length && <p className="p-4">No products found</p>}
              </div>
            )}
          </div>
          <div className="grow" />
          {d.demo && (
            <button className="demo" onClick={() => setModal("help")}>
              <FlaskConical size={14} />
              Demo mode
            </button>
          )}
          <button
            className="icon relative"
            aria-label="Notifications"
            onClick={() => go(3)}
          >
            <Bell size={21} />
            {newCount > 0 && <i />}
          </button>
          <button
            className="profile"
            onClick={() => go(6)}
            aria-label="Workspace settings"
          >
            <span>
              {profile
                .split(/\s+/)
                .slice(0, 2)
                .map((x) => x[0])
                .join("")
                .toUpperCase()}
            </span>
            <b>{profile}</b>
            <ChevronDown size={15} />
          </button>
        </header>
        <div className="workspace">
          {error && (
            <div role="alert" className="red">
              {error}
            </div>
          )}
          <div className="title">
            <h1>{page === 0 ? "Market overview" : nav[page][0]}</h1>
            <div className="flex gap-3">
              {[0, 1, 2, 3].includes(page) && (
                <label className="btn picker">
                  <CalendarDays size={16} />
                  Last {days} days
                  <ChevronDown size={15} />
                  <select
                    aria-label="Date range"
                    value={days}
                    onChange={(e) => period(+e.target.value)}
                  >
                    {[7, 14, 30, 90].map((n) => (
                      <option key={n} value={n}>
                        Last {n} days
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {[0, 1, 2].includes(page) && (
                <div className="drop">
                  <button
                    disabled={!filtered.length}
                    className="btn primary"
                    onClick={() => toggle("export")}
                  >
                    <Download size={16} />
                    Export
                    <ChevronDown size={15} />
                  </button>
                  {menu === "export" && (
                    <div className="popover right-0">
                      {["csv", "xlsx"].map((kind, i) => (
                        <a
                          key={kind}
                          href={
                            "/api/export/" +
                            kind +
                            (query || filter !== "All products"
                              ? "?" + ids
                              : "")
                          }
                          onClick={() => setMenu("")}
                        >
                          {i ? (
                            <FileSpreadsheet size={16} />
                          ) : (
                            <FileText size={16} />
                          )}
                          {i ? "Excel (.xlsx)" : "CSV (.csv)"}
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              )}
              {[1, 4].includes(page) && (
                <button className="btn primary" onClick={() => newSource()}>
                  <Plus size={16} />
                  Add scraper
                </button>
              )}
            </div>
          </div>
          {page === 0 && (
            <>
              <Metrics data={d} />
              <section className="middle">
                <History {...{ data: d, products, sku, choose }} />
                <Changes data={d} open={open} more={() => go(3)} />
              </section>
            </>
          )}
          {page <= 1 && (
            <Comparison
              {...{
                products: filtered,
                stores,
                sort,
                change,
                asc,
                query,
                setQuery,
                filter,
                setFilter,
                open,
              }}
            />
          )}
          {page === 2 && (
            <section className="grid gap-5">
              <div className="grid gap-5 md:grid-cols-3">
                {stores
                  .filter((s) => s !== own)
                  .map((s) => {
                    const list = d.listings.filter((o) => o.store === s);
                    return (
                      <button
                        className="card p-6 text-left hover:border-blue-400!"
                        key={s}
                        onClick={() => {
                          go(1);
                          setQuery(s);
                        }}
                      >
                        <h2 className="flex gap-3 items-center">
                          <StoreMark name={s} />
                          {s}
                          <ChevronRight className="ml-auto" size={17} />
                        </h2>
                        <p className="mt-4">
                          {list.length} listings ·{" "}
                          {list.filter((o) => o.available).length} in stock
                        </p>
                      </button>
                    );
                  })}
              </div>
              <History {...{ data: d, products, sku, choose }} />
            </section>
          )}
          {page === 3 && (
            <Changes data={d} all open={open} more={() => go(3)} />
          )}
          {page === 4 && (
            <Sources items={d.listings} edit={newSource} run={run} />
          )}
          {page === 5 && <Jobs data={d} run={run} />}
          {page === 6 && <Settings profile={profile} data={d} saved={save} />}
        </div>
      </main>
      {(modal || detailProduct) && (
        <div
          className="overlay"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) close();
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            className={"dialog " + (detailProduct ? "wide" : "")}
          >
            <button className="icon close" aria-label="Close" onClick={close}>
              <X size={20} />
            </button>
            {modal === "edit" ? (
              <SourceForm x={source} data={d} saved={save} />
            ) : modal === "help" ? (
              <div className="grid gap-4 pr-5">
                <h2>Using PricePilot</h2>
                {d.demo && (
                  <p>
                    Demo mode uses synthetic prices and simulated retailer
                    names. Toggle a discount on a local store page, then run its
                    scraper to collect a new price.
                  </p>
                )}
                <p>
                  Match the same SKU across stores. “Your store” is the
                  baseline. Price gap compares your price with the mean
                  competitor price. A positive gap means your listing costs
                  more.
                </p>
                <p>
                  Click a chart legend to hide a store. Select a product row for
                  its history and source links. All prices are USD and daily
                  observations use UTC.
                </p>
                <a className="link" target="_blank" href="/docs">
                  <Activity size={16} />
                  API reference <ExternalLink size={15} />
                </a>
              </div>
            ) : (
              detailProduct && (
                <>
                  <h2>{detailProduct.title}</h2>
                  <small>{detailProduct.sku}</small>
                  <History
                    data={d}
                    products={[detailProduct]}
                    sku={detail}
                    choose={() => {}}
                  />
                  {detailProduct.offers.map((o) => (
                    <div key={o.id} className="offer">
                      <a
                        href={o.url}
                        target="_blank"
                        rel="noreferrer"
                        className="link"
                      >
                        {o.store}
                        <ExternalLink size={14} />
                      </a>
                      <b>{money(o.price)}</b>
                      <small>
                        {o.available == null
                          ? "Unknown"
                          : o.available
                            ? "In stock"
                            : "Out of stock"}
                      </small>
                      <small>{o.at ? age(o.at) : "Never"}</small>
                      <button className="btn" onClick={() => run(o)}>
                        <Play size={13} />
                        Run
                      </button>
                    </div>
                  ))}
                </>
              )
            )}
          </section>
        </div>
      )}
      {toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
