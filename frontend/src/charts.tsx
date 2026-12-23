import { useId, useState } from "react";
import {
  Area,
  ComposedChart,
  CartesianGrid,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowDownRight,
  ArrowUpRight,
  Package,
  TrendingDown,
  TrendingUp,
  ChartNoAxesCombined,
  ChevronDown,
  ArrowRight,
  Box,
} from "lucide-react";
import { type Dashboard, type Product, money, pct, age } from "./data";
const palette = [
  "#3268f6",
  "#f69a2c",
  "#8955ed",
  "#10b69b",
  "#e55071",
  "#4e7080",
];
export function Thumb({ title }: { title: string }) {
  const icon = /sony|headphone|quietcomfort|beats/i.test(title)
    ? "headset"
    : /airpods|buds/i.test(title)
      ? "buds"
      : /mouse|master|harpe/i.test(title)
        ? "mouse"
        : /watch|fitbit/i.test(title)
          ? "watch"
          : /canon|nikon|gopro/i.test(title)
            ? "camera"
            : /iphone|pixel|galaxy/i.test(title)
              ? "phone"
              : null;
  return (
    <span className="thumb">
      {icon ? <img alt="" src={"/" + icon + ".svg"} /> : <Box size={20} />}
    </span>
  );
}
export function Spark({ values, color }: { values: number[]; color: string }) {
  const id = useId();
  if (!values.length) return null;
  const max = Math.max(...values),
    min = Math.min(...values);
  const points = values.map((v, i) => [
    (i * 100) / (values.length - 1 || 1),
    34 - (30 * (v - min)) / (max - min || 1),
  ]);
  let d = "M" + points[0].join(" ");
  for (let i = 1; i < points.length; i++) {
    const [x, y] = points[i],
      [a, b] = points[i - 1],
      mid = (a + x) / 2;
    d += " C" + mid + " " + b + " " + mid + " " + y + " " + x + " " + y;
  }
  return (
    <svg
      className="spark"
      viewBox="0 0 100 44"
      preserveAspectRatio="none"
      aria-hidden
    >
      <defs>
        <linearGradient id={id} x2="0" y2="1">
          <stop stopColor={color} stopOpacity=".22" />
          <stop offset="1" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={d + " L100 44H0Z"} fill={"url(#" + id + ")"} />
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth="2"
        vectorEffect="non-scaling-stroke"
        strokeLinecap="round"
      />
    </svg>
  );
}
export function Metrics({ data }: { data: Dashboard }) {
  return (
    <section className="metrics">
      {[
        "Tracked products",
        "Price drops",
        "Price increases",
        "Avg. price gap",
      ].map((label, i) => {
        const Icon = [Package, TrendingDown, TrendingUp, ChartNoAxesCombined][
          i
        ];
        const color = ["#3066fd", "#0bb682", "#f15e58", "#8a56ed"][i];
        const all = data.metrics[i],
          cur = all.slice(all.length / 2),
          prev = all.slice(0, all.length / 2);
        const stat = (a: number[]) =>
          i === 1 || i === 2 ? a.reduce((n, x) => n + x, 0) : a.at(-1);
        const n = stat(cur),
          p = stat(prev);
        const diff =
          n == null || p == null
            ? null
            : i === 3
              ? n - p
              : p
                ? (n / p - 1) * 100
                : null;
        const Arrow = (diff ?? 0) < 0 ? ArrowDownRight : ArrowUpRight;
        return (
          <article
            className="card metric"
            key={label}
            title={
              i === 3
                ? "Mean difference between your price and the average competitor price by SKU. Change in percentage points."
                : i
                  ? "Competitor changes in this period compared with the preceding period"
                  : "Distinct SKUs compared with the previous period"
            }
          >
            <div className="flex items-center gap-2.5">
              <span
                className="metricIcon"
                style={{ color, background: color + "15" }}
              >
                <Icon size={19} />
              </span>
              {label}
            </div>
            <strong>
              {n == null ? "—" : i === 3 ? pct(n) : n.toLocaleString("en-US")}
            </strong>
            <div className="flex items-center gap-1.5">
              <span className={"delta " + ((diff ?? 0) < 0 ? "red" : "green")}>
                {diff == null ? (
                  "—"
                ) : (
                  <>
                    {diff !== 0 && <Arrow size={14} />}
                    {Math.abs(diff).toFixed(1)}
                    {i === 3 ? " pp" : "%"}
                  </>
                )}
              </span>
              <small>vs prev.</small>
            </div>
            <Spark
              color={color}
              values={cur.filter((v) => v != null).slice(i === 0 ? -30 : -18)}
            />
          </article>
        );
      })}
    </section>
  );
}
type ChartProps = {
  data: Dashboard;
  products: Product[];
  sku: string;
  choose: (s: string) => void;
};
export function History({ data, products, sku, choose }: ChartProps) {
  const [hidden, hide] = useState<string[]>([]);
  const product = products.find((p) => p.sku === sku) || products[0];
  const series = [...(product?.offers || [])]
    .sort(
      (a, b) =>
        Number(b.store === "Your store") - Number(a.store === "Your store"),
    )
    .map((o, i) => ({ ...o, color: palette[i % palette.length] }));
  const rows = data.dates.map((date, i) => ({
    date,
    ...Object.fromEntries(
      series.map((o) => [
        o.id,
        o.history[i] == null ? null : o.history[i]! / 100,
      ]),
    ),
  }));
  const vals = series.flatMap((o) =>
    o.history.filter((n) => n != null).map((n) => n! / 100),
  );
  const step = Math.max(
    1,
    Math.ceil((Math.max(...vals) - Math.min(...vals)) / 60) * 10,
  );
  const floor = Math.max(
    0,
    Math.floor((Math.min(...vals) - step * 0.3) / step) * step,
  );
  const ceil = Math.ceil((Math.max(...vals) + step * 0.3) / step) * step;
  const ticks = Array.from(
    { length: Math.max(0, Math.round((ceil - floor) / step) + 1) },
    (_, i) => floor + i * step,
  );
  const gradient = useId();
  return (
    <article className="card history">
      <div className="row">
        <h2>Price history</h2>
        {product && (
          <label className="btn picker">
            {product.title}
            <ChevronDown size={15} />
            <select
              aria-label="Chart product"
              value={product.sku}
              onChange={(e) => {
                choose(e.target.value);
                hide([]);
              }}
            >
              {products.map((p) => (
                <option key={p.sku} value={p.sku}>
                  {p.title}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div className="legend">
        {series.map((o) => (
          <button
            key={o.id}
            aria-pressed={!hidden.includes(o.store)}
            style={{ opacity: hidden.includes(o.store) ? 0.4 : 1 }}
            onClick={() =>
              hide(
                hidden.includes(o.store)
                  ? hidden.filter((x) => x !== o.store)
                  : [...hidden, o.store],
              )
            }
          >
            <i style={{ background: o.color }} />
            {o.store}
          </button>
        ))}
      </div>
      <div className="plot">
        {!vals.length ? (
          <p className="empty">Run a scraper to start recording prices.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={rows}
              margin={{ top: 8, right: 18, bottom: 2, left: 0 }}
            >
              <defs>
                <linearGradient id={gradient} x2="0" y2="1">
                  <stop stopColor={palette[0]} stopOpacity=".13" />
                  <stop offset="1" stopColor={palette[0]} stopOpacity="0" />
                </linearGradient>
              </defs>
              <CartesianGrid
                stroke="#e3e8f0"
                vertical={false}
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="date"
                tickFormatter={(d) =>
                  new Date(d + "T00:00:00").toLocaleDateString("en-US", {
                    month: "short",
                    day: "numeric",
                  })
                }
                ticks={data.dates.filter(
                  (_, i) =>
                    i === 0 ||
                    i === data.dates.length - 1 ||
                    ((i + 1) % Math.ceil(data.dates.length / 6) === 0 &&
                      data.dates.length - i > 3),
                )}
                tickMargin={12}
                axisLine={false}
                tickLine={false}
                minTickGap={14}
              />
              <YAxis
                width={vals.some((x) => x >= 1000) ? 56 : 44}
                domain={[floor, ceil]}
                ticks={ticks}
                tickFormatter={(v) => "$" + v}
                axisLine={false}
                tickLine={false}
                tickMargin={9}
              />
              <Tooltip
                cursor={{ stroke: "#b0bfd6", strokeDasharray: "4 3" }}
                formatter={(v) => money(Number(v) * 100)}
                contentStyle={{
                  borderRadius: 10,
                  border: "1px solid #e1e6f0",
                  fontSize: 12,
                }}
              />
              {series.map((o, i) => {
                const props = {
                  connectNulls: true,
                  dataKey: String(o.id),
                  name: o.store,
                  hide: hidden.includes(o.store),
                  stroke: o.color,
                  strokeWidth: i ? 2.3 : 2.7,
                  dot:
                    o.history.filter((v) => v != null).length < 3
                      ? { r: 3 }
                      : false,
                  activeDot: { r: 5 },
                  isAnimationActive: false,
                };
                return i ? (
                  <Line key={o.id} type="monotone" {...props} />
                ) : (
                  <Area
                    key={o.id}
                    type="monotone"
                    fill={"url(#" + gradient + ")"}
                    {...props}
                  />
                );
              })}
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
    </article>
  );
}
export function Changes({
  data,
  all = false,
  open,
  more,
}: {
  data: Dashboard;
  all?: boolean;
  open: (sku: string) => void;
  more: () => void;
}) {
  return (
    <article className="card changes">
      <div className="row">
        <h2>{all ? "Price changes" : "Recent changes"}</h2>
        {!all && (
          <button className="link" onClick={more}>
            View all <ArrowRight size={15} />
          </button>
        )}
      </div>
      {!data.changes.length && (
        <p className="empty">No competitor price changes this period.</p>
      )}
      {data.changes.slice(0, all ? 200 : 5).map((c) => {
        const offer = data.listings.find((o) => o.id === c.listing)!,
          down = c.price < c.previous;
        return (
          <button key={c.id} className="change" onClick={() => open(offer.sku)}>
            <Thumb title={offer.title} />
            <span className="min-w-0 flex-1 text-left">
              <b className="truncate block">{offer.title}</b>
              <small>
                {offer.store} · {age(c.at)}
              </small>
            </span>
            <span className="text-right">
              <b>{money(c.price)}</b>
              <span
                className={
                  "flex justify-end items-center gap-0.5 " +
                  (down ? "green" : "red")
                }
              >
                {down ? (
                  <ArrowDownRight size={14} />
                ) : (
                  <ArrowUpRight size={14} />
                )}
                {pct((c.price / c.previous - 1) * 100)}
              </span>
            </span>
          </button>
        );
      })}
    </article>
  );
}
