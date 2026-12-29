import React, { useState } from "react";
import { api, message } from "./core";

export default function RouteCheck({ report }: any) {
  const [rows, set] = useState<any[]>([]),
    [busy, working] = useState(false),
    [error, warn] = useState(""),
    [budget, choose] = useState(10);
  const b = report?.budgets?.find((x) => x.percent === budget);
  async function check(files: File[]) {
    set([]);
    warn("");
    if (files.length > 10 || files.some((f) => f.size > 4000000)) {
      warn("Choose up to 10 photos, each under 4 MB.");
      return;
    }
    working(true);
    try {
      for (const f of files) {
        const d = new FormData();
        d.append("file", f);
        const { data } = await api.post("/check-item", d);
        set((prev) =>
          [...prev, { ...data, name: f.name }].sort(
            (a, b) => b.route.risk - a.route.risk,
          ),
        );
      }
    } catch (e) {
      warn(message(e));
    } finally {
      working(false);
    }
  }
  return (
    <section id="check">
      <small>BEFORE HANDOVER / ROUTE CHECK</small>
      <h3>Which item deserves a second look first?</h3>
      <p>
        Paper and cardboard can share a dry collection bag. Paper and food
        scraps need different handling. We add the model scores for materials on
        the same route, then rank items by how much evidence points elsewhere.
      </p>
      <p>
        Choose up to 10 single-item photos. The server processes each in memory
        and saves no photos in this check. Avoid faces and addresses.
      </p>
      <input
        aria-label="Check items"
        type="file"
        multiple
        disabled={busy}
        accept="image/jpeg,image/png,image/webp"
        onChange={(e) => {
          check(Array.from(e.target.files || []));
          e.target.value = "";
        }}
      />
      <div aria-live="polite">
        {busy && "Checking photos…"}
        {error}
      </div>
      {rows.map((x, i) => (
        <div
          key={i}
          className="p-4 my-2 rounded-xl bg-stone-100"
          style={{ overflowWrap: "anywhere" }}
        >
          <small>
            {i + 1} · {x.name}
          </small>
          <h3>
            {x.item.name} · {x.route.target}
          </h3>
          <p>
            {x.route.risk < 0.001
              ? "Less than 0.1"
              : (x.route.risk * 100).toFixed(1)}
            % of the model score falls outside this route.{" "}
            {x.route.risk >= 0.1
              ? "The next most likely route is " + x.route.alternative + "."
              : "Confirm the material and local collection rules."}
          </p>
        </div>
      ))}
      {rows.length > 0 && (
        <button disabled={busy} className="btn light" onClick={() => set([])}>
          Clear results
        </button>
      )}
      <p>
        Always confirm every item. Six broad routes group the five dry materials
        together and keep organic, residual, battery, electronic and sanitary
        items separate. Local rules may differ. Batteries are the only hazardous
        examples in training. This cannot detect all hazards, food residue or
        mixed bags.
      </p>
      {b && (
        <div className="p-4 rounded-xl bg-emerald-50">
          <small>
            REPLAY / {report.partitions.test.toLocaleString()} LABELLED EXAMPLES
          </small>
          <h3>Compare the same number of checks</h3>
          <label>
            Share reviewed
            <select
              aria-label="Share reviewed"
              value={budget}
              onChange={(e) => choose(+e.target.value)}
            >
              {report.budgets.map((x) => (
                <option key={x.percent} value={x.percent}>
                  {x.percent}% · {x.n} items
                </option>
              ))}
            </select>
          </label>
          {[
            ["Lowest material confidence", b.confidence],
            ["Highest route uncertainty", b.route],
          ].map(([k, n]) => (
            <div key={k} className="my-3">
              {k} ·{" "}
              <b>
                {n} / {report.route_errors} route errors flagged
              </b>
              <div className="h-2 rounded bg-white">
                <div
                  className="h-2 rounded bg-emerald-700"
                  style={{ width: (100 * n) / report.route_errors + "%" }}
                />
              </div>
            </div>
          ))}
          <p>
            {report.route_errors - b.route} route errors remain outside the
            second queue. A flag invites a check. Whether a person fixes it or
            saves any material is unknown.
          </p>
          <p>
            Same test images and labels for both models. Material accuracy
            changed from {(100 * report.previous).toFixed(2)}% to{" "}
            {(100 * report.report.accuracy).toFixed(2)}%. Both queues above use
            the newer model.
          </p>
        </div>
      )}
    </section>
  );
}
