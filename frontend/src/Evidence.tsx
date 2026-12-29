import React, { useState } from "react";
import rows from "./municipal.json";
import RouteCheck from "./RouteCheck";
import { useData } from "./core";
import { Download } from "lucide-react";
const pct = (v: number) => (100 * v).toFixed(1) + "%";
export function ModelReport({ evaluation: e }: any) {
  const [id, set] = useState(0);
  if (!e) return <p>Evaluation unavailable</p>;
  const r = e.report;
  return (
    <>
      <section>
        <small>PHOTO CHECK · MULTIPLE ITEMS</small>
        <h3>What the scanner found in 50 Indian litter photos</h3>
        <p>
          It suggested multiple items in 25 photos. Of 92 suggested regions, 61
          matched one of the 145 annotated objects. Among 49 matches with
          comparable material labels, 35 materials were correct.
        </p>
        <p>
          Each match required at least 50% intersection over union with a
          distinct labelled box. This small IURWDD test sample covers outdoor
          litter. Items can be missed, so try a close-up if needed.
        </p>
        <p>
          In a separate check the scanner declined 50 of 50 Imagenette
          validation photos, five per class. Other unrelated images may still
          receive suggestions.
        </p>
      </section>
      <h3>Single-item classifier only</h3>
      <p>The scores below exclude scene screening and object location.</p>
      <div className="kpis">
        {[
          ["Test examples", e.partitions?.test],
          ["Top-1 accuracy", pct(r.accuracy)],
          ["Macro F1", r["macro avg"]["f1-score"].toFixed(3)],
        ].map(([name, value]) => (
          <section key={name}>
            <small>{name}</small>
            <strong>{value}</strong>
          </section>
        ))}
      </div>
      {e.india && (
        <section className="india-card">
          <small>INDIA / INDEPENDENT OF THE POOLED TEST</small>
          <h3>How well does it handle outdoor waste?</h3>
          <p>
            On {e.india.specialist.n} labelled object crops from the IURWDD test
            set, mostly photographed in West Bengal, the five-material
            classifier identified {e.india.specialist.correct} correctly. The
            comparison below restricts both models to the same five possible
            answers.
          </p>
          {[
            ["General model · five choices", e.india.restricted],
            ["Trained on Indian crops", e.india.specialist],
          ].map(([k, v]) => (
            <div className="my-4" key={k}>
              <b>
                {k} · {pct(v.accuracy)}
              </b>{" "}
              · Macro F1 {v.macro_f1.toFixed(3)}
              <div className="h-2 mt-2 rounded bg-stone-100">
                <div
                  className="h-2 rounded bg-emerald-700"
                  style={{ width: pct(v.accuracy) }}
                />
              </div>
            </div>
          ))}
          <p>
            The full ten-class model scored {pct(e.india.general.accuracy)}.
            Always guessing plastic would score{" "}
            {pct(
              e.india.matrix[4].reduce((a, b) => a + b, 0) /
                e.india.specialist.n,
            )}
            . Class imbalance matters here.
          </p>
          <details>
            <summary>Correct predictions by actual material</summary>
            {e.india.classes.map((name, i) => (
              <p key={i}>
                {name} · {e.india.matrix[i][i]} /{" "}
                {e.india.matrix[i].reduce((a, b) => a + b, 0)}
              </p>
            ))}
          </details>
          <p>
            We supplied the object boundaries. This does not test automatic
            detection, mixed bags or local households. Small class counts make
            some estimates unstable.
          </p>
          <a
            href="https://github.com/asfakali/IURWDD"
            target="_blank"
            rel="noreferrer"
          >
            IURWDD dataset and authors ↗
          </a>
        </section>
      )}
      {e.triage && (
        <section style={{ background: "#eff6e4" }}>
          <small>HELD-OUT REPLAY / REVIEW POLICY</small>
          <h3>
            {e.triage.flagged_errors} of {e.triage.raw_errors} incorrect
            suggestions flagged for review
          </h3>
          <p>
            The rule flags scores below 80%, special waste and residual waste.
            It marked {e.triage.flagged} of {e.triage.total} items.{" "}
            {e.triage.unflagged_errors} errors still passed the screen. No human
            corrections or kilograms saved are assumed.
          </p>
        </section>
      )}
      <div className="grid2">
        <section>
          <h3>Performance by source</h3>
          {Object.entries(e.by_source || {}).map(([key, v]: any) => (
            <div key={key} className="my-3">
              <b>
                {key === "taco" ? "TACO · outdoor litter" : key} ·{" "}
                {pct(v.accuracy)}
              </b>{" "}
              ({v.n})
              <div className="rounded h-2 bg-stone-100 mt-1">
                <div
                  className="rounded h-2 bg-emerald-700"
                  style={{ width: pct(v.accuracy) }}
                />
              </div>
            </div>
          ))}
          <p>
            Public test images. The dataset mix affects the overall score. Local
            household performance has yet to be measured.
          </p>
        </section>
        <section>
          <h3>Where the model gets confused</h3>
          <select
            aria-label="Actual category"
            value={id}
            onChange={(event) => set(Number(event.target.value))}
          >
            {e.classes.map((x, i) => (
              <option value={i} key={x}>
                {x}
              </option>
            ))}
          </select>
          {e.confusion[id]
            .map((n, i) => ({ n, name: e.classes[i] }))
            .filter((x) => x.n)
            .sort((a, b) => b.n - a.n)
            .map((x) => (
              <div key={x.name} className="flex justify-between mt-2">
                <span>
                  {x.name === e.classes[id] ? "Correct" : "Predicted " + x.name}
                </span>
                <b>{x.n}</b>
              </div>
            ))}
        </section>
      </div>
      <details>
        <summary>Precision, recall and F1 for each category</summary>
        <table>
          <thead>
            <tr>
              {["Category", "Test count", "Precision", "Recall", "F1"].map(
                (x) => (
                  <th key={x}>{x}</th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {e.classes.map((k) => (
              <tr key={k}>
                <td>{k}</td>
                <td>{r[k].support}</td>
                <td>{pct(r[k].precision)}</td>
                <td>{pct(r[k].recall)}</td>
                <td>{r[k]["f1-score"].toFixed(3)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <details>
        <summary>Score distribution and full evaluation</summary>
        <pre>{JSON.stringify(e, null, 2)}</pre>
      </details>
    </>
  );
}
export default function Evidence() {
  const [first, set] = useState(0);
  const { data, error } = useData("/model-report");
  const diff = rows[2].nonResidential - rows[first].nonResidential;
  const csv = [
    "Period,Household dry coverage %,Non-residential dry coverage %,Estimated generation TPD,Reported collected TPD,Reported processed TPD,Collectors,Page,Source",
    ...rows.map((r) =>
      [
        r.year,
        r.household,
        r.nonResidential,
        r.estimated,
        r.collected,
        r.processed,
        r.collectors,
        r.page,
        r.source,
      ].join(","),
    ),
  ].join("\n");
  return (
    <div className="evidence">
      <small>PUBLISHED MUNICIPAL DATA / THRISSUR DISTRICT</small>
      <h2>What happens after pickup?</h2>
      <p>
        Chalakkudy Municipality reported full household coverage for
        door-to-door dry waste collection in three annual reports. These figures
        leave a separate question open. How much material was sorted correctly
        and actually recycled?
      </p>
      <RouteCheck report={data} />
      <section>
        <small>CHALAKUDY / 2023–24 · TWO DIFFERENT QUESTIONS</small>
        <h3>Did the service reach homes? Did homes use it?</h3>
        <p>
          The pollution board reported 100% household coverage for door-to-door
          dry collection. The state audit listed 14,300 occupied homes and
          reported that 83% of homes used Haritha Karma Sena services.
        </p>
        <p>
          The reports measure coverage and use. Neither gives the proportion of
          contaminated material in a household’s dry bag. The percentages cannot
          be subtracted to estimate waste lost.
        </p>
        <div className="actions">
          <a
            href="https://ksad.kerala.gov.in/wp-content/uploads/2025/05/Chalakkudy-mun-23-24-1.pdf#page=70"
            target="_blank"
            rel="noreferrer"
          >
            State audit · p. 70 ↗
          </a>
          <a
            href={rows[0].source + "#page=19"}
            target="_blank"
            rel="noreferrer"
          >
            Pollution board · p. 19 ↗
          </a>
        </div>
      </section>
      <div className="banner">
        <div>
          <small>NON-RESIDENTIAL DRY COLLECTION COVERAGE</small>
          <h2>
            {rows[first].nonResidential}% → {rows[2].nonResidential}%
          </h2>
          {diff ? "Up " + diff + " percentage points" : "No change"} between{" "}
          {rows[first].year} and {rows[2].year}.
        </div>
        <label style={{ maxWidth: 190 }}>
          Compare with
          <select value={first} onChange={(e) => set(+e.target.value)}>
            <option value="0">2023–24</option>
            <option value="1">2024–25</option>
          </select>
        </label>
      </div>
      <section>
        <h3>Kerala State Pollution Control Board</h3>
        <p>
          Annual solid waste management reports · Thrissur table, row 2. Select
          any year to see the original PDF.
        </p>
        <table>
          <thead>
            <tr>
              {[
                "Report",
                "Households",
                "Other premises",
                "Est. generated",
                "Collected",
                "Processed",
                "Collectors",
              ].map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((x) => (
              <tr key={x.year}>
                <td>
                  <a
                    href={x.source + "#page=" + x.page}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {x.year} · p. {x.page} ↗
                  </a>
                </td>
                <td>{x.household}%</td>
                <td>{x.nonResidential}%</td>
                <td>{x.estimated}</td>
                <td>
                  {x.collected}
                  {x.collected > x.estimated ? " *" : ""}
                </td>
                <td>{x.processed}</td>
                <td>{x.collectors}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          Coverage is for dry waste collection. Mass columns are tonnes per day
          across reported waste streams. Generation is population-based.
          Processing can include treatment other than recycling.
        </p>
        <p className="p-4 rounded-xl bg-amber-50">
          * In 2024–25 reported collection exceeded the generation estimate by{" "}
          {(rows[1].collected - rows[1].estimated).toFixed(2)} tonnes/day. The
          scope needs reconciliation. We exclude these figures from diversion
          calculations.
        </p>
        <div className="actions">
          <a
            className="btn light"
            href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
            download="Chalakudy-KSPCB.csv"
          >
            <Download size={16} />
            Download observations
          </a>
          <a
            href="https://kspcb.kerala.gov.in/activities/waste-management/solid-waste"
            target="_blank"
            rel="noreferrer"
          >
            Report directory ↗
          </a>
        </div>
      </section>
      <section>
        <small>EXTERNAL FIELD STUDY / ONEHUNGA, NEW ZEALAND</small>
        <h3>Contamination by weight fell from 25% to 15%</h3>
        <p>
          Auckland Council reported a 10 percentage point decline in truck
          audits after inspections and feedback on a mixed residential and
          commercial route. This is an example of the outcome we want to
          measure. SortSmart was not involved.
        </p>
        <a
          href="https://ourauckland.aucklandcouncil.govt.nz/media-centre/2026/september/targeted-onehunga-initiative-cuts-recycling-contamination/"
          target="_blank"
          rel="noreferrer"
        >
          Read the council report ↗
        </a>
      </section>
      <section>
        <small>PROPOSED FIELD PILOT · NO RESULTS YET</small>
        <h3>Test sorting quality at handover</h3>
        <p>
          For the same households, compare two equal collection periods before
          and after guidance. Weigh contaminants in each audited dry batch,
          record participation and attach destination receipts. Only verified
          outcomes contribute to diversion.
        </p>
        <b>
          Historical trends above predate this project. Model scores never count
          as municipal impact.
        </b>
      </section>
      <section>
        <small>LOCAL MOBILENETV3 / HELD-OUT TEST</small>
        <h3>How well does the scanner identify materials?</h3>
        {error ||
          (!data ? "Reading evaluation…" : <ModelReport evaluation={data} />)}
      </section>
    </div>
  );
}
