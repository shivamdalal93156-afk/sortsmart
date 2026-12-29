import React, { useState } from "react";
import { Link } from "react-router-dom";
export default function RouteCheck({ report }: any) {
  const [budget, choose] = useState(10);
  const b = report?.budgets?.find((x) => x.percent === budget);
  return (
    <section>
      <small>REVIEW PRIORITY</small>
      <h3>Which mistake would send an item to the wrong bag?</h3>
      <p>
        We group five dry materials together and score how much evidence points
        to other routes. Compare this with reviewing the least confident
        material predictions first.
      </p>
      <Link className="btn mb-4" to="/Check">
        Try the photo check
      </Link>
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
            changed from{" "}
            {(100 * (report.comparison_accuracy ?? report.previous)).toFixed(2)}
            % to {(100 * report.report.accuracy).toFixed(2)}%. Both queues above
            use the newer model.
          </p>
        </div>
      )}
    </section>
  );
}
