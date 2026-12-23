import { type Dashboard, type Listing, request } from "./data";
import { useState } from "react";
type Save = { saved: (s: string) => void };
export function SourceForm({
  x,
  data,
  saved,
}: { x?: Listing; data: Dashboard } & Save) {
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget),
          v = Object.fromEntries(f);
        setPending(true);
        try {
          const selectors = {
            name: v.name,
            availability: v.availability,
            price: v.price,
            out: v.out,
          };
          await request(
            "listings" + (x ? "/" + x.id : ""),
            x ? "PUT" : "POST",
            {
              ...v,
              selectors,
              hours: Number(v.hours),
              enabled: f.has("enabled"),
              render: f.has("render"),
              permission: f.has("permission"),
            },
          );
          saved(x ? "Settings saved" : "Scraper added and queued");
        } catch (e) {
          setError((e as Error).message);
        } finally {
          setPending(false);
        }
      }}
    >
      <h2>{x ? "Edit scraper" : "Add scraper"}</h2>
      <div className="pair">
        <label>
          SKU
          <input
            name="sku"
            required
            readOnly={!!x}
            defaultValue={x?.sku}
            placeholder="WH-1000XM5"
          />
        </label>
        <label>
          Store
          <input
            name="store"
            required
            readOnly={!!x}
            defaultValue={x?.store}
            placeholder="Your store"
          />
        </label>
      </div>
      <label>
        Product URL
        <input
          name="url"
          type="url"
          required
          readOnly={!!x}
          defaultValue={x?.url}
        />
      </label>
      {!x && (
        <small>
          Allowed origins ·{" "}
          {data.origins.join(", ") || "Add an authorized origin to .env first"}.
          Match SKUs to compare stores. Use “Your store” as your baseline.
        </small>
      )}
      <div className="pair">
        {[
          ["name", "Name selector", "h1"],
          ["price", "Price selector", ".price"],
          ["availability", "Availability selector", ".stock"],
          ["out", "Out-of-stock phrase", "Out of stock"],
        ].map(([name, label, value]) => (
          <label key={name}>
            {label}
            <input
              required
              name={name}
              defaultValue={x?.selectors[name] || value}
            />
          </label>
        ))}
      </div>
      <label>
        Interval in hours
        <input
          required
          name="hours"
          type="number"
          min="1"
          max="720"
          defaultValue={x?.hours || 12}
        />
      </label>
      <label className="check">
        <input type="checkbox" name="render" defaultChecked={x?.render} />
        Render JavaScript with Playwright
      </label>
      {x ? (
        <label className="check">
          <input type="checkbox" name="enabled" defaultChecked={x.enabled} />
          Scheduled collection enabled
        </label>
      ) : (
        <label className="check">
          <input required type="checkbox" name="permission" />I have permission
          and the site's terms allow collection.
        </label>
      )}
      {error && (
        <p role="alert" className="red">
          {error}
        </p>
      )}
      <button disabled={pending} className="btn primary">
        {x ? "Save changes" : "Add and run"}
      </button>
    </form>
  );
}
export function Settings({
  data,
  saved,
  profile,
}: { data: Dashboard; profile: string } & Save) {
  const [error, setError] = useState("");
  return (
    <div className="grid gap-5">
      <form
        className="card"
        onSubmit={async (e) => {
          e.preventDefault();
          const fields = new FormData(e.currentTarget);
          try {
            await request("settings", "PUT", {
              threshold: Number(fields.get("threshold")),
              enabled: fields.getAll("channel"),
            });
            localStorage.setItem(
              "displayName",
              String(fields.get("profile")).trim(),
            );
            saved("Preferences saved");
          } catch (e) {
            setError((e as Error).message);
          }
        }}
      >
        <h2>Workspace</h2>
        <label>
          Display name on this device
          <input
            name="profile"
            required
            maxLength={36}
            defaultValue={profile}
          />
        </label>
        <h2>Notifications & integrations</h2>
        <p>
          Send alerts for changes at or above the threshold. Google Sheets
          receives each new observation. Configure credentials in .env and
          restart the services to connect.
        </p>
        <label>
          Minimum change (%)
          <input
            name="threshold"
            required
            type="number"
            defaultValue={data.threshold}
            step=".01"
            min="0"
            max="100"
          />
        </label>
        {Object.entries(data.channels).map(([k, ready]) => (
          <label className="check" key={k}>
            <input
              name="channel"
              type="checkbox"
              value={k}
              defaultChecked={data.enabled.includes(k)}
            />
            {
              { telegram: "Telegram", email: "Email", sheets: "Google Sheets" }[
                k
              ]
            }
            <span className={"delta ml-auto " + (ready ? "green" : "muted")}>
              {ready ? "Configured" : "Not configured"}
            </span>
          </label>
        ))}
        {error && <p className="red">{error}</p>}
        <button className="btn primary">Save preferences</button>
      </form>
      <article className="card">
        <div className="row">
          <h2>Delivery log</h2>
        </div>
        {data.deliveries.length === 0 ? (
          <p className="empty">No delivery attempts yet.</p>
        ) : (
          data.deliveries.map((d) => (
            <div key={d.id} className="row border-t border-slate-100">
              <b>
                {d.channel} · Observation #{d.quote}
              </b>
              {d.state} · {d.attempt} attempts {d.error}
            </div>
          ))
        )}
      </article>
    </div>
  );
}
