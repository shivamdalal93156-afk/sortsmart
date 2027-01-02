import React, { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { api, Action, useData, kg, message } from "./core";

import "./priority.css";
const colors = {
  High: "#b52437",
  Watch: "#a35707",
  Low: "#007256",
  Unknown: "#546478",
};
const layers = {
  risk: "Overall priority",
  quality: "Waste quality risk",
  staffing: "Staffing pressure",
  delay: "Pickup delay",
};
type Point = [number, number];
function MapPanel({ rows, onPick, focus }: any) {
  const ref = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const [failed, fail] = useState(false);
  const coords = JSON.stringify(
    rows.map((x) => [x.id, x.pin, x.status, x.level, x.area?.name]),
  );
  useEffect(() => {
    const m = L.map(ref.current!, {
      scrollWheelZoom: false,
      zoomAnimation: false,
      fadeAnimation: false,
      inertia: false,
    }).setView([10.307, 76.334], 13);
    map.current = m;
    const tiles = L.tileLayer(
      "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      {
        maxZoom: 19,
        referrerPolicy: "strict-origin",
        crossOrigin: "anonymous",
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
      },
    )
      .on("tileerror", () => fail(true))
      .on("tileload", ({ tile }: any) => {
        // Some blocked responses are valid PNGs. Never leave the warning graphic under stops.
        const c = document.createElement("canvas").getContext("2d");
        if (!c) return;
        c.drawImage(tile, 0, 0);
        const edge = c.getImageData(3, 0, 1, 128).data;
        let yellow = 0,
          black = 0;
        for (let i = 0; i < edge.length; i += 4) {
          if (edge[i] > 225 && edge[i + 1] > 215 && edge[i + 2] < 50) yellow++;
          if (edge[i] < 40 && edge[i + 1] < 40 && edge[i + 2] < 40) black++;
        }
        if (yellow > 24 && black > 24) {
          fail(true);
          tiles.remove();
        }
      })
      .addTo(m);
    if (onPick)
      m.on(
        "click",
        (e) => m.hasLayer(tiles) && onPick([e.latlng.lat, e.latlng.wrap().lng]),
      );
    const observer = new ResizeObserver(() => m.invalidateSize());
    observer.observe(ref.current!);
    return () => {
      observer.disconnect();
      m.remove();
      map.current = null;
    };
  }, []);
  useEffect(() => {
    const m = map.current!,
      group = L.layerGroup().addTo(m);
    const points: Point[] = [];
    for (const x of rows)
      if (x.pin) {
        points.push(x.pin);
        const label = onPick
          ? "Pickup point"
          : "Pickup #" +
            x.id +
            " / " +
            x.status +
            " / " +
            x.area.name +
            " / " +
            x.level +
            " / " +
            x.stop.hours +
            "h";
        const color = onPick ? "#103f33" : colors[x.level];
        if (!onPick)
          L.circle(x.pin, {
            radius: 125,
            interactive: false,
            color,
            weight: 1.5,
            fillOpacity: 0.21,
            dashArray: x.level === "Unknown" ? "4 5" : undefined,
            className: "risk-halo",
          }).addTo(group);
        const popup = document.createElement("div");
        popup.textContent = label;
        const icon = L.divIcon({
          className: "pickup-marker",
          html:
            '<b style="display:grid;place-items:center;background:' +
            color +
            ';color:white;border:2px solid white;border-radius:18px;min-width:34px;height:34px;box-shadow:0 2px 6px #0005">' +
            (onPick ? "✓" : Number(x.id)) +
            "</b>",
          iconSize: [34, 34],
        });
        L.marker(x.pin, { icon, title: label, alt: label })
          .bindPopup(popup)
          .addTo(group);
      }
    if (!points.length && !onPick) m.setView([10.307, 76.334], 13);
    if (points.length && !onPick)
      m.fitBounds(points, { padding: [60, 60], maxZoom: 16, animate: false });
    else if (onPick && points.length && !m.getBounds().contains(points[0]))
      m.setView(points[0], 17, { animate: false });
    return () => {
      group.remove();
    };
  }, [coords]);
  useEffect(() => {
    if (focus) map.current?.setView(focus, 18, { animate: false });
  }, [focus]);
  return (
    <>
      {failed && (
        <p role="alert">
          Street map unavailable or incomplete. Pins still show relative
          positions. Use addresses or Directions to navigate.
        </p>
      )}
      <div
        ref={ref}
        aria-label="Pickup locations"
        style={{
          height: onPick ? 260 : 390,
          width: "100%",
          isolation: "isolate",
          borderRadius: 14,
          background: "#e4eee3",
        }}
      />
    </>
  );
}

function Pin({ data, reload }: any) {
  const [point, set] = useState<Point | null>(data.pin);
  const [error, show] = useState("");
  const save = async (pin: Point | null) => {
    await api.put(
      "/collection/" + data.id + "/pin",
      pin ? { lat: pin[0], lng: pin[1] } : undefined,
    );
    reload();
  };
  return (
    <div style={{ width: "min(480px,68vw)" }}>
      <p>
        Tap your pickup point or use your device location. Check the marker
        before saving. Admins and the assigned collector can see it until this
        pickup closes.
      </p>
      <MapPanel rows={[{ pin: point }]} onPick={set} focus={point} />
      {point && <p>{point.map((x) => x.toFixed(5)).join(", ")}</p>}
      <p role="alert">{error}</p>
      <div className="actions">
        <button
          className="light"
          onClick={() => {
            show("Finding location…");
            if (!navigator.geolocation)
              return show("Tap the map to select a point.");
            navigator.geolocation.getCurrentPosition(
              (p) => {
                set([p.coords.latitude, p.coords.longitude]);
                show("");
              },
              () => show("Location unavailable. Tap the map instead."),
              { timeout: 10000, enableHighAccuracy: true },
            );
          }}
        >
          Use my location
        </button>
        {point && <Action run={() => save(point)}>Save pin</Action>}
        {data.pin && <Action run={() => save(null)}>Remove pin</Action>}
      </div>
    </div>
  );
}

function Pickups({ data, cat, me, reload, v, pickupView }: any) {
  const owner = (me.preview ? "demo" : "live") + me.id;
  const saved = pickupView.current.owner === owner ? pickupView.current : {};
  const [days, period] = useState<string>(saved.days || "28");
  const [layer, paint] = useState<string>(saved.layer || "risk");
  const [filters, set] = useState<any>(saved.filters || {});
  const [notice] = useState<string>(saved.notice || "");
  useEffect(() => {
    pickupView.current = { owner, days, layer, filters };
  }, [owner, days, layer, filters, pickupView]);
  const [focus, pan] = useState<Point>();
  const { data: board, error } = useData("/dispatch/zones?days=" + days, v);
  const admin = me.role === "admin";
  if (error)
    return (
      <section role="alert">
        {error}
        <button onClick={reload}>Retry</button>
      </section>
    );
  if (!board) return <section role="status">Reading pickup areas...</section>;
  const { zones, team } = board;
  const stops = new Map<number, any>();
  for (const z of zones)
    for (const stop of z.stops)
      stops.set(stop.id, { area: z, stop, level: z[layer] });
  const open = data
    .filter((x) => stops.has(x.id))
    .map((x) => ({ ...x, ...stops.get(x.id) }));
  const field = (key, title, options) => (
    <label>
      {title}
      <select
        value={filters[key] || ""}
        onChange={(e) => set({ ...filters, [key]: e.target.value })}
      >
        <option value="">All</option>
        {options.map((o) => (
          <option key={o.id ?? o} value={o.id ?? o}>
            {o.name ?? o}
          </option>
        ))}
      </select>
    </label>
  );
  const rows = open
    .filter((x) =>
      Object.entries({
        level: x.level,
        ward: x.area.id,
        status: x.status,
        material: x.category,
        worker: x.worker || 0,
        pin: x.pin ? "Pinned" : "Address only",
        coverage: x.stop.covered ? "Covered" : "Needs staff",
      }).every(([k, val]) => !filters[k] || filters[k] === String(val)),
    )
    .sort(
      (a, b) =>
        zones.indexOf(a.area) - zones.indexOf(b.area) ||
        b.stop.hours - a.stop.hours,
    );
  const visible = zones.filter((z) => rows.some((x) => x.area === z));
  const pinned = rows.filter((x) => x.pin).length;
  const materials = Array.from(new Set(open.map((x) => x.category))).map(
    (id) => ({ id, name: cat(id) }),
  );
  const suggested = team[0];
  return (
    <section className="dispatch-board">
      <div className="actions">
        <Link to="/Collections">Manage collections</Link>
        <button className="light" onClick={reload}>
          Refresh pickups
        </button>
      </div>
      <h3>Where to act first</h3>
      {notice && <p role="status">{notice}</p>}
      <p>
        {admin
          ? "All open pickups and ward audits"
          : "Only your assigned stops and your own audits"}
        . {me.preview ? "Fictional sample locations and audit results." : ""}
      </p>
      <div className="risk-controls">
        <label>
          Map layer
          <select
            value={layer}
            onChange={(e) => {
              paint(e.target.value);
              set({ ...filters, level: "" });
            }}
          >
            {Object.entries(layers).map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Audit window
          <select value={days} onChange={(e) => period(e.target.value)}>
            {["7", "28", "90"].map((n) => (
              <option key={n} value={n}>
                {n} days
              </option>
            ))}
          </select>
        </label>
        {field("ward", "Ward", zones)}
        {field("level", "Risk level", Object.keys(colors))}
      </div>
      <details
        className="more-filters"
        open={
          !!(
            filters.status ||
            filters.worker ||
            filters.coverage ||
            filters.material ||
            filters.pin
          )
        }
      >
        <summary>Status, material, staffing and location</summary>
        <div className="risk-controls">
          {field(
            "status",
            "Pickup status",
            admin
              ? ["Pending", "Assigned", "In Progress"]
              : ["Assigned", "In Progress"],
          )}
          {field("material", "Material", materials)}
          {admin &&
            field("worker", "Collector", [
              { id: 0, name: "Unassigned" },
              ...team,
            ])}
          {admin && field("coverage", "Staffing", ["Covered", "Needs staff"])}
          {field("pin", "Location", ["Pinned", "Address only"])}
        </div>
      </details>
      <div className="risk-key">
        {Object.entries(colors).map(([level, color]) => (
          <span key={level}>
            <i style={{ background: color }} />
            {level}
          </span>
        ))}
        <button
          className="light"
          onClick={() => {
            set({});
            period("28");
            paint("risk");
            pan(undefined);
          }}
        >
          Reset filters
        </button>
      </div>
      <MapPanel rows={rows} focus={focus} />
      <p>
        {pinned} pinned / {rows.length - pinned} address only. Circles highlight
        shared stops within each ward. They do not mark boundaries or pollution
        spread.
      </p>
      <details>
        <summary>How priority is calculated</summary>
        <p>
          These are planning thresholds. A ward is high if any factor is high,
          then watch, then unknown, then low. Filters narrow stops. Ward ratings
          still use the full visible workload for your role.
        </p>
        <p>
          Quality uses contaminant kg divided by audited recyclable stream kg.
          At least 3 stream audits are required. Watch starts at 8%, high at
          15%. Time since request reaches watch at 24 hours and high at 48
          hours.
        </p>
        <p>
          Staffing is high with no active assigned collector. A coverage gap or
          a collector with more than 4 open stops across wards triggers watch.
          Counts do not establish shift availability.
        </p>
      </details>
      {!rows.length && (
        <p>No matching open pickups. Try resetting the filters.</p>
      )}
      {admin && team.length > 0 && (
        <div className="crew-strip">
          <b>Open workload</b>
          {team.map((w) => (
            <span key={w.id}>
              {w.name} / {w.load} stops
            </span>
          ))}
        </div>
      )}
      <div className="zone-list">
        {visible.map((z) => (
          <article
            key={z.id}
            className="zone-card"
            style={{ borderColor: colors[z[layer]] }}
          >
            <small style={{ color: colors[z[layer]] }}>
              {layers[layer]} / {z[layer]}
            </small>
            <h3>{z.name}</h3>
            <b>{z.action}</b>
            <p>
              {z.count} stream audits / {kg(z.loss)} in {kg(z.stream)} /{" "}
              {z.quality === "Unknown"
                ? "Insufficient audits"
                : z.rate + "% contamination"}
            </p>
            <p>
              {z.stops.length} open / {z.crew} collectors / {z.uncovered}{" "}
              uncovered / oldest {z.hours}h
            </p>
            <button
              className="light"
              onClick={() =>
                set({
                  ...filters,
                  ward: filters.ward === String(z.id) ? "" : String(z.id),
                })
              }
            >
              {filters.ward === String(z.id) ? "Show all wards" : "Focus ward"}
            </button>
          </article>
        ))}
      </div>
      {rows.map((x) => (
        <div className="row" key={x.id}>
          <div>
            <small style={{ color: colors[x.level] }}>
              {x.area.name} / {x.level} / {x.stop.hours}h
            </small>
            <b>
              #{x.id} / {x.status} / {cat(x.category)} / {kg(x.weight)}
            </b>
            <p>
              {x.location} / {x.pin ? "Shared pin" : "Address only"}
            </p>
            {admin && (
              <small>
                {team.find((w) => w.id === x.worker)?.name ||
                  (x.worker ? "Inactive collector" : "Unassigned")}
              </small>
            )}
          </div>
          <div className="actions">
            {admin &&
              !x.stop.covered &&
              x.status !== "In Progress" &&
              (suggested ? (
                <Action
                  run={async () => {
                    await api.post("/collection/" + x.id + "/assign", {
                      worker: suggested.id,
                    });
                    pickupView.current.notice =
                      "Pickup #" +
                      x.id +
                      " assigned to " +
                      suggested.name +
                      ". The collector can now see this stop.";
                    reload();
                  }}
                >
                  Assign to {suggested.name} ({suggested.load} open)
                </Action>
              ) : (
                <Link to="/People">Add collector</Link>
              ))}
            {x.pin && (
              <button
                className="light"
                onClick={() => pan([...x.pin] as Point)}
              >
                Locate #{x.id}
              </button>
            )}
            <a
              target="_blank"
              rel="noreferrer"
              href={
                "https://www.google.com/maps/dir/?api=1&destination=" +
                encodeURIComponent(x.pin ? x.pin.join(",") : x.location)
              }
            >
              Directions
            </a>
          </div>
        </div>
      ))}
      <small>
        Assignment suggests the active collector with the fewest open stops.
        Confirm availability before assigning. Directions shares the destination
        with Google Maps.
      </small>
    </section>
  );
}

function Alerts({ reload, me }: any) {
  const { data, error } = useData("/alerts");
  const [key, setKey] = useState("");
  const [note, show] = useState("");
  const [busy, wait] = useState(false);
  if (!data) return <p>{error || "Reading pickup alerts…"}</p>;
  return (
    <div className="grid2">
      <section>
        <small>STAFF INBOX</small>
        <h3>Recent pickup changes</h3>
        <p>
          {me.role === "admin"
            ? "New requests, cancellations, arrivals and outcomes go to admins."
            : "Assignments and reassignments go to the affected collector."}{" "}
          Email includes current priority when the pickup is open.
        </p>
        <button className="light" onClick={reload}>
          Refresh alerts
        </button>
        {!data.records.length && <p>New pickup updates will appear here.</p>}
        {data.records.map((x) => (
          <div key={x.id} className="py-4 border-b">
            <b>{x.body}</b>
            {x.context && <p>Current conditions / {x.context}</p>}
            {x.context && <Link to="/Pickup map">Open priority map</Link>}
            <p>{new Date(x.date).toLocaleString()}</p>
            <small>
              Email · {x.email} / SMS · {x.sms}
            </small>
          </div>
        ))}
      </section>
      <section>
        <h3>{me.preview ? "Test alert settings" : "Optional n8n delivery"}</h3>
        {me.preview ? (
          <p>
            Use fictional contact details only. Changes stay in this tab. Queued
            alerts simulate delivery and never send email or SMS.
          </p>
        ) : (
          <p>
            Use only your own contact details. Leave a channel blank to opt out.
            Saving replaces your key and cancels waiting messages. Both fields
            blank disconnects automation.
          </p>
        )}
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            wait(true);
            show("");
            setKey("");
            try {
              const r = await api.put(
                "/alerts",
                Object.fromEntries(new FormData(e.currentTarget)),
              );
              setKey(me.preview ? "" : r.data.key || "");
              show(
                me.preview
                  ? "Saved in this demo."
                  : r.data.key
                    ? "Saved. Copy the private key now. It is shown once."
                    : "Disconnected.",
              );
            } catch (ex) {
              show(message(ex));
            } finally {
              wait(false);
            }
          }}
        >
          <label>
            My email
            <input type="email" name="email" defaultValue={data.email} />
          </label>
          <label>
            My SMS number with country code
            <input
              type="tel"
              name="phone"
              placeholder="+91…"
              defaultValue={data.phone}
            />
          </label>
          <button disabled={busy}>Save alert settings</button>
        </form>
        <p role="status">
          {note ||
            (me.preview
              ? "External delivery disabled in demo."
              : data.connected
                ? "Key issued. Check your n8n workflow for delivery status."
                : "External delivery off.")}
        </p>
        {key && (
          <label>
            Private X-Alert-Key
            <input
              readOnly
              type="password"
              value={key}
              onFocus={(e) => e.target.select()}
            />
            <Action
              run={async () => {
                await navigator.clipboard.writeText(key);
                show("Key copied. Keep it private.");
              }}
            >
              Copy key
            </Action>
          </label>
        )}
        {!me.preview && (
          <>
            <p>
              Import each desired workflow into n8n. Add the private header and
              sender credentials before activating. SMS may incur mobile carrier
              fees.
            </p>
            <div className="actions">
              <a href="/gmail.json" download>
                Gmail workflow
              </a>
              <a href="/email.json" download>
                SMTP workflow
              </a>
              <a href="/sms.json" download>
                SMS workflow
              </a>
            </div>
            <p>
              Queued means waiting for n8n. Claimed means processing or awaiting
              review. Submitted means the provider accepted the request.
              Delivery is unconfirmed.
            </p>
          </>
        )}
      </section>
    </div>
  );
}
export default function Dispatch(props: any) {
  if (props.page === "pin") return <Pin {...props} />;
  if (props.page === "Alerts") return <Alerts key={props.v} {...props} />;
  return <Pickups {...props} />;
}
