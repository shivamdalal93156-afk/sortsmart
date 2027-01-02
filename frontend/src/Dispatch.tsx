import React, { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { api, Action, useData, kg, message } from "./core";

type Point = [number, number];
function MapPanel({ rows, onPick, focus }: any) {
  const ref = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const [failed, fail] = useState(false);
  const coords = JSON.stringify(rows.map((x) => [x.id, x.pin, x.status]));
  useEffect(() => {
    const m = L.map(ref.current!, {
      scrollWheelZoom: false,
      zoomAnimation: false,
      fadeAnimation: false,
      inertia: false,
    }).setView([10.307, 76.334], 13);
    map.current = m;
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    })
      .on("tileerror", () => fail(true))
      .addTo(m);
    if (onPick)
      m.on("click", (e) => onPick([e.latlng.lat, e.latlng.wrap().lng]));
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
          : "Pickup #" + x.id + " · " + x.status;
        const color = onPick
          ? "#103f33"
          : x.status === "Pending"
            ? "#944607"
            : x.status === "Assigned"
              ? "#16589d"
              : "#067453";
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
          .bindPopup(label)
          .addTo(group);
      }
    if (points.length && !onPick)
      m.fitBounds(points, { padding: [32, 32], maxZoom: 16, animate: false });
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
          Some map tiles could not load. Use the pickup address or retry later.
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

function Pickups({ data, cat, me, staff, reload }: any) {
  const [filter, choose] = useState("");
  const [focus, pan] = useState<Point>();
  const [worker, select] = useState("");
  const admin = me.role === "admin";
  const rows = data.filter(
    (x) =>
      ["Pending", "Assigned", "In Progress"].includes(x.status) &&
      (!filter || x.status === filter) &&
      (!worker || String(x.worker || 0) === worker),
  );
  const count = rows.filter((x) => x.pin).length;
  return (
    <section>
      <div className="actions">
        <Link to="/Collections">Manage collections</Link>
        <button className="light" onClick={reload}>
          Refresh pickups
        </button>
      </div>
      <h3>
        {count} pinned · {rows.length - count} address only
      </h3>
      <div className="grid2">
        <label>
          Pickup status
          <select value={filter} onChange={(e) => choose(e.target.value)}>
            <option value="">All open pickups</option>
            {admin && <option>Pending</option>}
            <option>Assigned</option>
            <option>In Progress</option>
          </select>
        </label>
        {admin && (
          <label>
            Collector
            <select value={worker} onChange={(e) => select(e.target.value)}>
              <option value="">All collectors</option>
              <option value="0">Unassigned</option>
              {staff
                ?.filter((u) => u.role === "worker")
                .map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name}
                  </option>
                ))}
            </select>
          </label>
        )}
      </div>
      <MapPanel rows={rows} focus={focus} />
      <p>Orange · Pending &nbsp; Blue · Assigned &nbsp; Green · In progress</p>
      {!rows.length && <p>No open pickups in this view.</p>}
      {rows.map((x) => (
        <div className="row" key={x.id}>
          <div>
            <b>
              #{x.id} · {x.status} · {cat(x.category)} · {kg(x.weight)}
            </b>
            <p>
              {x.location} · {x.pin ? "Shared pin" : "Address only"}
            </p>
            {admin && (
              <small>
                {staff?.find((u) => u.id === x.worker)?.name ||
                  (x.worker ? "Assigned" : "Unassigned")}
              </small>
            )}
          </div>
          <div className="actions">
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
              Directions ↗
            </a>
          </div>
        </div>
      ))}
      <small>
        Directions opens Google Maps with the selected destination. Only
        household-shared pins are plotted.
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
        <button className="light" onClick={reload}>
          Refresh alerts
        </button>
        {!data.records.length && <p>New pickup updates will appear here.</p>}
        {data.records.map((x) => (
          <div key={x.id} className="py-4 border-b">
            <b>{x.body}</b>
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
              <a href="/email.json" download>
                Email workflow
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
