import React, { useState } from "react";
import { Link } from "react-router-dom";
import {
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  BarChart,
  Bar,
  Tooltip,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Legend,
} from "recharts";
import { dateText, kg, rate, useData } from "./core";
const colors = [
  "#18664f",
  "#a6ca56",
  "#f1ac60",
  "#77bbc7",
  "#917cb7",
  "#e97668",
  "#bcc6c0",
  "#59882d",
  "#595380",
  "#175980",
];
function Chart({ title, data, keys, type = "line" }: any) {
  const Frame = type === "bar" ? BarChart : LineChart;
  return (
    <section>
      <h3>{title}</h3>
      {!data.length ? (
        <p>No records for these filters.</p>
      ) : (
        <ResponsiveContainer width="100%" height={226}>
          {type === "pie" ? (
            <PieChart>
              <Pie
                data={data}
                innerRadius={48}
                outerRadius={72}
                dataKey="value"
              >
                {data.map((x, i) => (
                  <Cell key={i} fill={colors[i % 10]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          ) : (
            <Frame data={data}>
              <XAxis dataKey="label" fontSize={11} />
              <YAxis width={38} fontSize={11} />
              <Tooltip />
              <Legend />
              {keys.map((k, i) =>
                type === "bar" ? (
                  <Bar
                    key={k}
                    dataKey={k}
                    fill={colors[i]}
                    radius={[6, 6, 0, 0]}
                  />
                ) : (
                  <Line
                    key={k}
                    type="linear"
                    dataKey={k}
                    stroke={colors[i]}
                    strokeWidth={3}
                  />
                ),
              )}
            </Frame>
          )}
        </ResponsiveContainer>
      )}
    </section>
  );
}
const metrics = {
  generated: "Recorded",
  collected: "Collected",
  diversion: "Diversion",
  accuracy: "Sorting accuracy",
  contamination: "Contamination",
  completion: "Completed pickups",
  Recycled: "Verified recycling",
  Composted: "Verified compost",
  Reused: "Verified reuse",
  diverted: "Total diverted",
  participation: "Participation",
  coverage: "Audit coverage",
  audited: "Audited",
  correct: "Correctly sorted",
  stream: "Audited recyclables",
  contaminant: "Contaminants",
  Organic: "Organic",
  Dry: "Dry material",
  Special: "Special waste",
  reported_compost: "Marked for compost",
  per_home: "Per household",
  per_person: "Per resident",
  active: "Active households",
  households: "Households",
};
const percent = [
  "participation",
  "coverage",
  "diversion",
  "accuracy",
  "contamination",
  "completion",
];
function show(k, n) {
  return percent.includes(k)
    ? rate(n)
    : ["active", "households"].includes(k)
      ? n
      : kg(n);
}
export default function Stats({ cfg, page, me, v }: any) {
  const admin = me.role === "admin";
  const [filters, set] = useState<any>({
    start: dateText(-27),
    end: dateText(),
  });
  const [threshold, thresholdSet] = useState(15);
  const { data: r, error } = useData(
    "/analytics/overview?" +
      new URLSearchParams(
        Object.fromEntries(
          Object.entries(filters).filter(([k, v]) => v),
        ) as any,
      ),
    v,
  );
  const f = (k, label, opts?: any[]) => (
    <label>
      {label}
      {opts ? (
        <select
          value={filters[k] || ""}
          onChange={(e) => set({ ...filters, [k]: e.target.value })}
        >
          <option value="">All</option>
          {opts.map((o) => (
            <option key={o.id || o} value={o.id || o}>
              {o.name || o}
            </option>
          ))}
        </select>
      ) : (
        <input
          type="date"
          value={filters[k] || ""}
          onChange={(e) => set({ ...filters, [k]: e.target.value })}
        />
      )}
    </label>
  );
  const n = r?.now;
  return (
    <>
      <div className="filters">
        {[1, 7, 30].map((d, i) => (
          <button
            className="light"
            key={d}
            onClick={() =>
              set({
                ...filters,
                start: dateText(1 - d),
                end: dateText(),
                baseline: "",
              })
            }
          >
            {["Today", "7 days", "30 days"][i]}
          </button>
        ))}
        {f("start", "From")}
        {f("end", "Through")}
        {page === "Impact" && f("baseline", "Baseline starts")}
        {admin && f("ward", "Ward", cfg.wards)}
        {f("category", "Category", cfg.categories)}
        {admin &&
          f("status", "Pickup", [
            "Pending",
            "Assigned",
            "In Progress",
            "Completed",
            "Partially Completed",
            "Rejected",
            "Cancelled",
          ])}
        {admin && f("participation", "Participation", ["active", "inactive"])}
      </div>
      {error ||
        (!n ? (
          "Updating…"
        ) : (
          <>
            {page === "Overview" && (
              <div className="banner">
                <div>
                  <small>
                    {admin ? "MUNICIPAL OVERVIEW" : "YOUR HOUSEHOLD"}
                  </small>
                  <h2>
                    {n.active
                      ? kg(n.diverted) + " verified diversion"
                      : admin
                        ? "Waiting for household records"
                        : "Start your waste record"}
                  </h2>
                  <div>
                    {n.active
                      ? "Includes verified recycling, reuse and composting."
                      : admin
                        ? "Check the dates and filters, or set up workers and collection schedules."
                        : "Record a measured weight to start tracking what happens after pickup."}
                  </div>
                </div>
                <Link
                  className="btn lime"
                  to={
                    admin ? (n.active ? "/Verification" : "/People") : "/Ledger"
                  }
                >
                  {admin
                    ? n.active
                      ? "Verify a batch"
                      : "Manage people"
                    : "+ Log waste"}
                </Link>
              </div>
            )}
            {!n.audited && (
              <p>
                No audit coverage for this period. Unavailable rates are shown
                as —.
              </p>
            )}
            {page === "Impact" && (
              <section>
                <button className="light" onClick={() => print()}>
                  Print / Save PDF
                </button>
                <h3>Equal periods · {r.days} days each</h3>
                <p>
                  Baseline {r.before} – {r.stop} · Comparison {filters.start} –{" "}
                  {filters.end}
                </p>
                {(!r.base.active || !n.active) && (
                  <p>
                    Missing records in one or both periods. Change is
                    unavailable.
                  </p>
                )}
                <table>
                  <thead>
                    <tr>
                      {["Measure", "Before", "After", "Change", "Relative"].map(
                        (h) => (
                          <th key={h}>{h}</th>
                        ),
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(r.delta).map(([k, d]: any) => (
                      <tr key={k}>
                        <td>{metrics[k]}</td>
                        <td>{r.base.active ? show(k, r.base[k]) : "—"}</td>
                        <td>{n.active ? show(k, n[k]) : "—"}</td>
                        <td>
                          {d
                            ? d.change + (percent.includes(k) ? " pp" : " kg")
                            : "—"}
                        </td>
                        <td>{rate(d?.relative)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p>
                  Waste reduction per resident{" "}
                  {r.delta.per_person?.relative != null
                    ? rate(-r.delta.per_person.relative)
                    : "—"}{" "}
                  · Baseline audit coverage {rate(r.base.coverage)} · Current{" "}
                  {rate(n.coverage)}
                </p>
                <p>
                  Grouped by ledger date using current household sizes. Accuracy
                  uses correct mass / audited mass. Contamination uses
                  contaminant / audited recyclable mass. Diversion uses verified
                  reuse, compost and recycling / generated mass. Completion
                  excludes cancellations. Participation counts homes logging
                  waste. Changes in rates are percentage points (pp). Missing
                  logs do not establish zero waste.
                </p>
              </section>
            )}
            {page === "Wards" && (
              <section>
                <h3>Ward priorities</h3>
                <label>
                  Flag contamination at (%)
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={threshold}
                    onChange={(e) => thresholdSet(+e.target.value)}
                  />
                </label>
                <table>
                  <thead>
                    <tr>
                      {[
                        "Ward",
                        "Homes",
                        "Recorded",
                        "Avg/home",
                        "Accuracy",
                        "Contamination",
                        "Recycled",
                        "Completed",
                        "Review",
                      ].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {r.wards.map((w) => (
                      <tr key={w.name}>
                        <td>{w.name}</td>
                        {[
                          "households",
                          "generated",
                          "per_home",
                          "accuracy",
                          "contamination",
                          "Recycled",
                          "completion",
                        ].map((k) => (
                          <td key={k}>{show(k, w[k])}</td>
                        ))}
                        <td>
                          {w.contamination == null
                            ? "No audit"
                            : w.contamination >= threshold
                              ? "Review sorting"
                              : "Monitor"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
            )}
            <div className="kpis">
              {Object.entries(metrics)
                .slice(0, page === "Overview" ? 6 : 24)
                .map(([k, t]) => (
                  <section key={k}>
                    <small>{t}</small>
                    <strong>{show(k, n[k])}</strong>
                  </section>
                ))}
            </div>
            <div className="grid2">
              <Chart
                title="Weekly waste · kg"
                data={r.weekly}
                keys={["generated", "Recycled"]}
              />
              <Chart
                title="Material mix · kg"
                data={Object.entries(n.materials).map(([name, value]) => ({
                  name,
                  value: Number(value),
                }))}
                type="pie"
              />
              <Chart
                title="Audit trends · %"
                data={r.weekly}
                keys={["accuracy", "contamination"]}
              />
              <Chart
                title="Monthly waste · kg"
                data={r.monthly}
                keys={["generated", "diverted"]}
                type="bar"
              />
              <Chart
                title="Collection requests"
                data={Object.entries(n.statuses).map(([label, count]) => ({
                  label,
                  count,
                }))}
                keys={["count"]}
                type="bar"
              />
              {admin && (
                <Chart
                  title="Ward totals · kg"
                  keys={["generated", "Recycled"]}
                  data={r.wards.map((x) => ({ ...x, label: x.name }))}
                  type="bar"
                />
              )}
            </div>
          </>
        ))}
    </>
  );
}
