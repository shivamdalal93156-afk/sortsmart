import React, { useState } from "react";
const Dispatch = React.lazy(() => import("./Dispatch"));
function PinControl({ pickup, reload }: any) {
  const [show, toggle] = useState(false);
  return (
    <>
      <button className="light" onClick={() => toggle(!show)}>
        {show
          ? "Close location"
          : pickup.pin
            ? "Edit pickup pin"
            : "Share pickup location"}
      </button>
      {show && (
        <React.Suspense fallback={<p>Loading map…</p>}>
          <Dispatch page="pin" data={pickup} reload={reload} />
        </React.Suspense>
      )}
    </>
  );
}
import { Link } from "react-router-dom";
import { ModelReport } from "./Evidence";
import { api, useData, Form, Rows, Action, kg, rate, dateText } from "./core";
const audit = [
  ["audited", "Audited kg", "number"],
  ["correct", "Correctly sorted kg", "number"],
  ["stream", "Audited recyclable stream kg", "number"],
  ["contaminant", "Contaminant kg", "number"],
];
const image = ["photo", "Optional photograph", "file", true];
function PhotoView({ id }: any) {
  const [url, set] = useState("");
  return url ? (
    <img width="220" src={url} />
  ) : (
    <Action
      run={async () =>
        set(
          URL.createObjectURL(
            (await api.get("/photos/" + id, { responseType: "blob" })).data,
          ),
        )
      }
    >
      View photo
    </Action>
  );
}
function Scanner({ cfg }: any) {
  const [items, set] = useState<any[]>();
  return (
    <div className="grid2">
      <section>
        <h3>Identify waste</h3>
        <p>
          Space items apart and avoid faces or addresses. Accepted images or
          item crops are saved privately for review.
        </p>
        <p>
          We check up to eight regions. Try a close-up for missed items.
          Hazardous examples cover batteries only. Check every suggestion before
          handover.
        </p>
        <Form
          fields={[]}
          label="Review photo"
          submit={async (d) => {
            const body = new FormData();
            body.append("file", d.file);
            const r = (await api.post("/scanner/predict", body)).data;
            set(r.items);
            return "Photo processed";
          }}
        >
          <label>
            Take or select a photo · 4 MB maximum
            <input
              type="file"
              name="file"
              required
              accept="image/jpeg,image/png,image/webp"
            />
          </label>
        </Form>
      </section>
      {items?.length === 0 && (
        <section role="status">
          <h3>No waste detected</h3>
          <p>No photo saved. Try a clear, close-up photo with no faces.</p>
        </section>
      )}
      {items?.map((x, i) => (
        <ScanItem key={x.id} x={x} cfg={cfg} number={i + 1} />
      ))}
    </div>
  );
}
function ScanItem({ x, cfg, number }: any) {
  const [cat, choose] = useState(x.category || 0);
  const [done, finish] = useState(false);
  const c = cfg.categories.find((y) => y.id === cat);
  return (
    <section key={x.id}>
      <small>
        Item {number} · {x.mode}
      </small>
      <PhotoView id={x.photo} />
      <h3>
        {x.category
          ? x.predicted_class + " · " + rate(Math.round(x.confidence * 100))
          : "Manual classification"}
      </h3>
      {x.requires_manual_review && <p>Manual review recommended.</p>}
      {x.route && (
        <p>
          Check the handover route · {x.route.target}.{" "}
          {x.route.risk >= 0.1 &&
            "The next most likely route is " + x.route.alternative + "."}{" "}
          Model score outside the first route is{" "}
          {x.route.risk < 0.001 ? "under 0.1" : (100 * x.route.risk).toFixed(1)}
          %. Confirm acceptance locally.
        </p>
      )}
      {x.alternatives.map((a) => (
        <p key={a.name}>
          {a.name} · {rate(Math.round(a.confidence * 100))}
        </p>
      ))}
      <select
        disabled={done}
        value={cat}
        onChange={(e) => choose(+e.target.value)}
      >
        <option value={0}>Select material</option>
        {cfg.categories.map((y) => (
          <option key={y.id} value={y.id}>
            {y.name}
          </option>
        ))}
      </select>
      {c && (
        <>
          <h3>{c.stream}</h3>
          {c.instruction}
          <p>Avoid — {c.mistake}</p>
          <small>{c.source}</small>
          {done ? (
            <Link
              className="btn"
              to={"/Ledger?category=" + cat + "&photo=" + x.photo}
            >
              Record weight
            </Link>
          ) : (
            <Action
              run={async () => {
                await api.post("/scanner/feedback", {
                  category: cat,
                  prediction: x.id,
                });
                finish(true);
              }}
            >
              {!x.category
                ? "Save manual label"
                : cat === x.category
                  ? "Confirm"
                  : "Correct prediction"}
            </Action>
          )}
        </>
      )}
    </section>
  );
}
export default function Tasks({
  me,
  page,
  cfg,
  v,
  reload,
  profile,
  pickupView,
}: any) {
  const [num, move] = useState(1),
    [editing, edit] = useState<any>(),
    [answer, say] = useState(""),
    [filter, select] = useState("");
  const home = me.role === "household",
    admin = me.role === "admin",
    worker = me.role === "worker";
  const paths = {
    Overview: "collection/requests",
    "Pickup map": "collection/requests",
    Collections: "collection/requests",
    Ledger: "waste/records?page=" + num,
    Verification: "waste/records?page=" + num,
    Reports: "reports",
    Coach: "education",
    People: "users",
    Imports: "imports",
  };
  const { data: remote, error } = useData(
    paths[page] ? "/" + paths[page] : null,
    v,
  );
  const data = paths[page] ? remote : cfg;
  const staff = useData(
    admin && ["Reports", "Collections", "Pickup map"].includes(page)
      ? "/users"
      : null,
    v,
  ).data;
  const history = useData(
    !worker && ["Verification", "Collections", "Ledger"].includes(page)
      ? "/recycling/records"
      : null,
    v,
  ).data;
  const evaluation = useData(
    admin && page === "Imports" ? "/evaluation" : null,
    v,
  ).data;
  const stats = useData(
    page === "Coach"
      ? "/waste/summary?start=" + dateText(-6) + "&end=" + dateText()
      : null,
    v,
  ).data;
  const workers = admin
    ? staff?.filter((x) => x.active && x.role === "worker") || []
    : [];
  const cats = cfg.categories,
    cat = (id) => cats.find((x) => x.id === id)?.name;
  const ward = cfg.wards.find((w) => w.id === me.home?.ward);
  async function send(path, d = {}, method = "post") {
    await api.request({ url: path, method, data: d });
    reload();
  }
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p>Loading…</p>;
  const pager = (
    <div className="filters">
      <button disabled={num === 1} onClick={() => move(num - 1)}>
        Previous
      </button>
      Page {num}
      <button disabled={data.length < 50} onClick={() => move(num + 1)}>
        Next
      </button>
    </div>
  );
  const trace = (id) => (
    <div>
      {Array.isArray(history) &&
        history
          .filter((x) => x.waste === id)
          .map((x, i) => (
            <p key={i}>
              {x.kind} · {kg(x.weight)} · {x.day.slice(0, 10)} {x.proof}
            </p>
          ))}
    </div>
  );
  const query = new URLSearchParams(location.hash.split("?")[1]);
  if (page === "Scanner") return <Scanner cfg={cfg} />;
  if (page === "Pickup map" || page === "Alerts")
    return (
      <Dispatch {...{ page, data, cat, me, staff, reload, v, pickupView }} />
    );
  if (page === "Profile")
    return (
      <section>
        <h3>{me.email}</h3>
        <Form
          fields={profile}
          init={{ ...me.home, name: me.name }}
          submit={(d) => send("/households/me", d, "put")}
        />
      </section>
    );
  if (page === "Ledger" || page === "Verification")
    return (
      <>
        {home && (
          <section>
            <h3>{editing ? "Edit batch" : "Record waste"}</h3>
            <Form
              key={editing?.id ?? 0}
              init={
                editing || {
                  category: query.get("category"),
                  method: "Handover",
                }
              }
              fields={[
                ["category", "Material", cats],
                ["weight", "Weight · kg", "number"],
                ["day", "Date", "date"],
                ["method", "Method", ["Handover", "Compost", "Reuse", "Other"]],
                ["notes", "Notes", "text", true],
                image,
              ]}
              label="Save entry"
              submit={async (d) => {
                if (!d.photo && (editing?.photo || query.has("photo")))
                  d.photo = editing?.photo || Number(query.get("photo"));
                await send(
                  "/waste/records" + (editing ? "/" + editing.id : ""),
                  d,
                  editing ? "put" : "post",
                );
                edit(null);
                location.hash = "/Ledger";
              }}
            />
          </section>
        )}
        <section>
          <h3>Batch history</h3>
          <Rows
            rows={data}
            render={(x) => (
              <>
                <div>
                  <b>
                    #{x.id} · {cat(x.category)} · {kg(x.weight)}
                  </b>
                  <p>
                    {x.day} · {x.method}
                  </p>
                  {home && x.notes}
                  {home && x.photo && <PhotoView id={x.photo} />}
                  {trace(x.id)}
                </div>
                {home ? (
                  <div className="actions">
                    {x.method === "Handover" && x.can_request && (
                      <Action
                        run={() =>
                          send("/collection/requests", { waste: x.id })
                        }
                      >
                        Request pickup
                      </Action>
                    )}
                    {x.locked ? (
                      x.can_request ? (
                        <small>Cancelled · you can request again</small>
                      ) : (
                        <small>Tracked batch</small>
                      )
                    ) : (
                      <>
                        <button
                          className="light"
                          onClick={() => {
                            edit(x);
                            window.scrollTo(0, 0);
                          }}
                        >
                          Edit
                        </button>
                        <Action
                          run={() =>
                            confirm("Delete entry?") &&
                            send("/waste/records/" + x.id, {}, "delete")
                          }
                        >
                          Delete
                        </Action>
                      </>
                    )}
                  </div>
                ) : (
                  <details>
                    <summary>Review batch</summary>
                    {x.method !== "Handover" && (
                      <Form
                        label="Audit"
                        fields={audit}
                        submit={(d) => send("/audits", { ...d, waste: x.id })}
                      />
                    )}
                    <Form
                      label="Record movement"
                      fields={[
                        [
                          "kind",
                          "Stage",
                          [
                            "MCF",
                            "Sorting",
                            "Recycled",
                            "Composted",
                            "Reused",
                            "Recovery",
                            "Disposal",
                          ],
                        ],
                        ["weight", "kg", "number"],
                        ["proof", "Destination and evidence reference"],
                      ]}
                      submit={(d) =>
                        send("/recycling/records", { ...d, waste: x.id })
                      }
                    />
                  </details>
                )}
              </>
            )}
          />
          {pager}
        </section>
      </>
    );
  if (page === "Collections" || (worker && page === "Overview")) {
    const pending = ["Pending", "Assigned", "In Progress"];
    return (
      <>
        {home && (
          <section>
            <h3>
              {ward.name} · {ward.zone}
            </h3>
            <p>{ward.schedule || "No schedule published"}</p>
            <p>
              After requesting a pickup, open its location below to share an
              optional map pin.
            </p>
            <Link className="btn" to="/Ledger">
              Request from ledger
            </Link>{" "}
            <Link to="/Reports">Report a missed pickup</Link>
          </section>
        )}
        <section>
          {!home && (
            <div className="actions">
              <Link className="btn light" to="/Pickup map">
                Pickup map
              </Link>
              <Link to="/Alerts">Alerts</Link>
            </div>
          )}
          <h3>
            {data.filter((r) => pending.includes(r.status)).length} open pickups
          </h3>
          <select value={filter} onChange={(e) => select(e.target.value)}>
            <option value="">Open requests</option>
            <option>History</option>
          </select>
          <Rows
            rows={data.filter((r) => pending.includes(r.status) === !filter)}
            render={(x) => {
              const path = "/collection/" + x.id;
              return (
                <>
                  <div>
                    <small>
                      {x.status} · Batch #{x.waste}
                    </small>
                    <b>
                      {cat(x.category)} / {kg(x.weight)}
                    </b>
                    <p>
                      {x.location ? x.location + " · " : ""}
                      {x.day}
                    </p>
                    {x.result && (
                      <p>
                        {cat(x.result.category)} · Accepted{" "}
                        {kg(x.result.accepted)} · Rejected{" "}
                        {kg(x.result.rejected)} {x.result.reason}{" "}
                        {x.result.notes}
                      </p>
                    )}
                    {trace(x.waste)}
                    {home && x.location && (
                      <PinControl pickup={x} reload={reload} />
                    )}
                  </div>
                  {admin &&
                    ["Pending", "Assigned"].includes(x.status) &&
                    (staff && !workers.length ? (
                      <Link to="/People" className="btn light">
                        Add an active worker
                      </Link>
                    ) : (
                      <Form
                        fields={[["worker", "Worker", workers]]}
                        init={{ worker: x.worker }}
                        submit={(d) => send(path + "/assign", d)}
                        label="Assign"
                      />
                    ))}
                  {((worker && x.status === "Assigned") ||
                    (home && x.status === "Pending")) && (
                    <Action run={() => send(path, {}, "patch")}>
                      {worker ? "Mark arrival" : "Cancel"}
                    </Action>
                  )}
                  {worker && x.status === "In Progress" && (
                    <details open>
                      <summary>Weigh and audit</summary>
                      <Form
                        fields={[
                          ["category", "Observed material", cats],
                          ["accepted", "Accepted kg", "number"],
                          ["rejected", "Rejected kg", "number"],
                          ["reason", "Rejection reason", "text", true],
                          ["notes", "Observations", "text", true],
                          ...audit,
                        ]}
                        init={{ category: x.category, audited: x.weight }}
                        submit={(d) => send(path + "/finish", d)}
                        label="Complete pickup"
                      />
                    </details>
                  )}
                </>
              );
            }}
          />
        </section>
      </>
    );
  }

  if (page === "Reports")
    return (
      <>
        {home && (
          <section>
            <h3>Report an issue</h3>
            <Form
              fields={[
                ["title", "Title"],
                [
                  "issue",
                  "Issue",
                  [
                    "Dumping",
                    "Mixed waste",
                    "Missed pickup",
                    "Overflow",
                    "Burning",
                    "Illegal disposal",
                    "Rejected waste",
                  ],
                ],
                ["description", "Details"],
                ["location", "Location"],
                image,
              ]}
              submit={(d) => send("/reports", d)}
              label="Submit report"
            />
          </section>
        )}
        <section>
          <Rows
            rows={data}
            render={(x) => (
              <>
                <div>
                  <small>
                    {x.time.slice(0, 10)} · {x.issue} · {x.status}
                  </small>
                  <b>{x.title}</b>
                  <p>
                    {x.description} · {x.location}
                  </p>
                  {x.photo && <PhotoView id={x.photo} />}
                </div>
                {admin && (
                  <Form
                    fields={[
                      [
                        "status",
                        "Update status",
                        [
                          "Under Review",
                          "Verified",
                          "Assigned",
                          "Resolved",
                          "Rejected",
                        ],
                      ],
                      ["worker", "Assign to", workers, true],
                    ]}
                    submit={(d) =>
                      send(
                        "/reports/" + x.id,
                        { ...d, worker: d.worker || null },
                        "patch",
                      )
                    }
                  />
                )}
              </>
            )}
          />
        </section>
      </>
    );
  if (page === "People")
    return (
      <>
        <section>
          <h3>Add worker</h3>
          <Form
            fields={[
              ["name", "Name"],
              ["email", "Email", "email"],
              ["password", "Worker password · 10–72 bytes", "password"],
            ]}
            submit={(d) => send("/users", d)}
          />
        </section>
        <section>
          <Rows
            rows={data}
            render={(x) => (
              <>
                <div>
                  {x.name} · {x.role}{" "}
                  {cfg.wards.find((w) => w.id === x.ward)?.name}
                </div>
                {x.role !== "admin" && (
                  <Action run={() => send("/users/" + x.id, {}, "patch")}>
                    {x.active ? "Deactivate" : "Activate"}
                  </Action>
                )}
              </>
            )}
          />
        </section>
      </>
    );
  if (page === "Rules")
    return (
      <>
        <section>
          <h3>Ward and collection zone</h3>
          <p>Use an existing name to update its schedule.</p>
          <Form
            fields={[
              ["name", "Ward name"],
              ["zone", "Zone"],
              ["schedule", "Schedule", "text", true],
            ]}
            submit={(d) => send("/wards", d)}
          />
          <Rows
            rows={cfg.wards}
            render={(x) => (
              <p>
                {x.name} · {x.zone} · {x.schedule}
              </p>
            )}
          />
        </section>
        <section>
          <h3>Local guidance</h3>
          {[...cats, { id: 0 }].map((c) => (
            <details key={c.id}>
              <summary>{c.name || "Add category"}</summary>
              <Form
                init={c}
                fields={[
                  ["name", "Category"],
                  [
                    "stream",
                    "Stream",
                    ["Organic", "Dry", "Special", "Residual"],
                  ],
                  ["instruction", "Guidance"],
                  ["mistake", "Common mistake"],
                  ["source", "Source"],
                ]}
                submit={(d) => send("/rules", d)}
              />
            </details>
          ))}
        </section>
      </>
    );
  if (page === "Coach") {
    const lesson =
      data.lessons.find((l) => !data.passed.includes(l.id)) || data.lessons[0];
    const n = stats?.now;
    return (
      <>
        <section>
          <h3>
            {data.passed.length} of {data.lessons.length} lessons complete ·{" "}
            {data.week} this week
          </h3>
          <progress value={data.passed.length} max={data.lessons.length} />
          <p>
            {data.scans} scans · {data.counts.confirmed || 0} confirmed ·{" "}
            {data.counts.corrected || 0} corrected · {data.counts.manual || 0}{" "}
            manual
          </p>
          <p>
            7-day audit accuracy {rate(n?.accuracy)} · Change{" "}
            {stats?.delta?.accuracy ? stats.delta.accuracy.change + " pp" : "—"}
          </p>
          <b>
            {n?.contamination > 0
              ? "Review dry material guidance before your next pickup."
              : n?.audited
                ? "Keep reviewing your largest waste stream."
                : "Request an audit with your next pickup."}
          </b>
        </section>
        <section>
          <small>COLLECTOR FEEDBACK / YOUR HANDOVERS</small>
          <h3>What should change at the next pickup?</h3>
          {!data.followup?.length && (
            <p>
              Waiting for a dry collection with a weighed audit. Scans alone
              cannot measure contamination.
            </p>
          )}
          {data.followup?.map(({ name, checks, instruction, source }) => (
            <div key={name} className="my-4">
              <h3>{name}</h3>
              {checks.map((a, i) => (
                <p key={a.batch}>
                  {i ? "Previous" : "Latest"} · {a.day} · Batch #{a.batch} ·{" "}
                  {kg(a.contaminant)} contaminants in {kg(a.kg)} audited (
                  {a.rate.toFixed(1)}%)
                  {a.reason ? " · Collector note — " + a.reason : ""}
                </p>
              ))}
              <b>
                {checks.length === 2
                  ? "Change in contamination share · " +
                    (checks[0].rate - checks[1].rate).toFixed(1) +
                    " percentage points"
                  : "Waiting for another audit of this material"}
              </b>
              <p>
                {instruction} <small>{source}</small>
              </p>
            </div>
          ))}
          <p>
            Ordered by contaminant weight in the latest batch. Two batches can
            differ in size and composition. This comparison cannot establish the
            effect of advice.
          </p>
        </section>
        {lesson && (
          <section>
            <h3>{lesson.question}</h3>
            <p>{cats.find((c) => c.id === lesson.category).instruction}</p>
            <Form
              fields={[["category", "Your answer", cats]]}
              submit={async (d) => {
                let ok = (
                  await api.post("/education", { ...d, lesson: lesson.id })
                ).data;
                if (ok) {
                  reload();
                  return "Correct!";
                }
                return "Try again";
              }}
              label="Check answer"
            />
          </section>
        )}
        <div className="grid2">
          {cats.map((c) => (
            <section key={c.id}>
              <small>{c.stream}</small>
              <h3>{c.name}</h3>
              {c.instruction}
              <p>Avoid — {c.mistake}</p>
              <small>{c.source}</small>
            </section>
          ))}
        </div>
      </>
    );
  }
  if (page === "Imports")
    return (
      <>
        <section>
          <h3>Evidence register</h3>
          <p>
            Upload only verified CSVs. Reference measurements stay separate from
            ledger totals.
          </p>
          <code>source,day,scope,unit,verified,kind,value</code>
          <Form
            fields={[["file", "CSV · up to 1 MB", "file"]]}
            label="Import"
            submit={(d) => {
              let fd = new FormData();
              fd.append("file", d.file);
              return send("/imports", fd);
            }}
          />
          <Rows
            rows={data}
            render={(x) => (
              <p>
                {x.day} · {x.kind} · {x.scope} · {x.value} {x.unit} · {x.source}{" "}
                · Attested by uploader
              </p>
            )}
          />
        </section>
        <section>
          <h3>Held-out model evaluation</h3>
          {evaluation ? (
            <ModelReport evaluation={evaluation} />
          ) : (
            "No model evaluation available."
          )}
        </section>
      </>
    );
  return (
    <section>
      <h3>Ask about local guidance</h3>
      <p>
        {cfg.localGuide
          ? "Guide · Search over rules, schedules and your 28-day summary. Try “When is pickup?” or “How much did we divert?”"
          : "External assistant enabled. Questions, rules, schedules and aggregate totals go to the configured provider. Omit personal details."}
      </p>
      <Form
        fields={[["question", "Question"]]}
        submit={async (d) => {
          say((await api.post("/assistant", d)).data);
          return "Response received";
        }}
        label="Ask"
      />
      <p>{answer}</p>
      <Link to={home ? "/Coach" : "/Rules"}>Browse guidance</Link>
    </section>
  );
}
