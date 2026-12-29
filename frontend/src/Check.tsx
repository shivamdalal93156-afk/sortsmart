import React, { useRef, useState, useEffect } from "react";
import {
  ArrowRight,
  Camera,
  Download,
  ImagePlus,
  ShieldCheck,
  Trash2,
  ScanLine,
} from "lucide-react";
import { Link } from "react-router-dom";
import { api, message } from "./core";
const routes = [
  "Dry",
  "Organic",
  "Battery",
  "Electronic",
  "Sanitary",
  "Residual",
  "Unsure",
];
type Pick = {
  id: string;
  url: string;
  file: File;
  before: string;
  after: string;
  reference?: string;
  result?: any;
  error?: string;
};
function choice(
  value: string,
  label: string,
  set: (s: string) => void,
  disabled = false,
) {
  return (
    <label>
      {label}
      <select
        value={value}
        disabled={disabled}
        onChange={(e) => set(e.target.value)}
      >
        <option value="">Choose a route</option>
        {routes.map((t) => (
          <option key={t}>{t}</option>
        ))}
      </select>
    </label>
  );
}
function Focus({ src, add, disabled }: any) {
  const [open, show] = useState(false);
  const [area, select] = useState<number[]>([]);
  const img = useRef<HTMLImageElement>(null);
  function point(e: React.PointerEvent) {
    const r = e.currentTarget.getBoundingClientRect();
    return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height].map(
      (n) => Math.min(1, Math.max(0, n)),
    );
  }
  const [a, b, c, d] = area;
  const x = Math.min(a, c),
    y = Math.min(b, d),
    w = Math.abs(c - a),
    h = Math.abs(d - b);
  const valid =
    area.length === 4 &&
    w * img.current!.naturalWidth >= 48 &&
    h * img.current!.naturalHeight >= 48;
  async function crop() {
    const photo = img.current!;
    const canvas = document.createElement("canvas");
    const W = photo.naturalWidth,
      H = photo.naturalHeight;
    const scale = Math.min(1, 1280 / Math.max(W * w, H * h));
    canvas.width = Math.round(W * w * scale);
    canvas.height = Math.round(H * h * scale);
    canvas
      .getContext("2d")!
      .drawImage(
        photo,
        x * W,
        y * H,
        w * W,
        h * H,
        0,
        0,
        canvas.width,
        canvas.height,
      );
    canvas.toBlob(
      (blob) => {
        if (blob)
          add([new File([blob], "closeup.jpg", { type: "image/jpeg" })]);
        show(false);
        select([]);
      },
      "image/jpeg",
      0.94,
    );
  }
  return (
    <div style={{ gridColumn: "1 / -1" }}>
      <button
        className="light"
        disabled={disabled}
        aria-expanded={open}
        onClick={() => {
          show(!open);
          select([]);
        }}
      >
        {open ? "Cancel crop" : "Missed an item? Crop it"}
      </button>
      {open && (
        <>
          <p>
            Drag a rectangle around one item, then add the close-up to this
            batch.
          </p>
          <div
            className="scene-map"
            style={{
              touchAction: "none",
              cursor: "crosshair",
              userSelect: "none",
            }}
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId);
              select(point(e));
            }}
            onPointerMove={(e) => {
              if (e.currentTarget.hasPointerCapture(e.pointerId))
                select([...area.slice(0, 2), ...point(e)]);
            }}
          >
            <img
              ref={img}
              src={src}
              draggable={false}
              alt="Select the item to check again"
            />
            {area.length === 4 && (
              <span
                style={{
                  left: x * 100 + "%",
                  top: y * 100 + "%",
                  width: w * 100 + "%",
                  height: h * 100 + "%",
                }}
              />
            )}
          </div>
          <button disabled={disabled || !valid} onClick={crop}>
            {valid ? "Add close-up" : "Select at least 48 × 48 pixels"}
          </button>
        </>
      )}
    </div>
  );
}
export default function Check({ cfg }: any) {
  const [stage, go] = useState("choose");
  const [items, update] = useState<Pick[]>([]),
    [blind, mode] = useState(false),
    [dry, setDry] = useState(false),
    [pending, wait] = useState(false),
    [note, tell] = useState(""),
    [drag, over] = useState(false);
  const urls = useRef(new Set<string>());
  useEffect(
    () => () => {
      urls.current.forEach((x) => URL.revokeObjectURL(x));
    },
    [],
  );
  function remove(id?: string) {
    for (const x of items)
      if (!id || x.id === id) {
        URL.revokeObjectURL(x.url);
        urls.current.delete(x.url);
      }
    update((a) => a.filter((x) => id && x.id !== id));
    tell("");
  }
  function add(files: File[]) {
    tell("");
    if (pending) return;
    if (blind && items.some((x) => x.result)) {
      tell(
        "Clear this batch to start a new assessment. All first choices must be recorded before seeing suggestions.",
      );
      return;
    }
    if (files.length + items.length > 10) {
      tell("Up to ten items per batch. Remove an item or start a new batch.");
      return;
    }
    const next: Pick[] = [];
    for (const file of files) {
      if (
        !["image/jpeg", "image/webp", "image/png"].includes(file.type) ||
        !file.size ||
        file.size > 4000000
      ) {
        tell(
          "Skipped unsupported or oversized photos. Use JPEG, PNG or WebP up to 4 MB.",
        );
        continue;
      }
      const url = URL.createObjectURL(file);
      urls.current.add(url);
      next.push({ url, file, id: crypto.randomUUID(), before: "", after: "" });
    }
    update((a) => [...a, ...next]);
  }
  const change = (id: string, data: Partial<Pick>) =>
    update((a) => a.map((x) => (x.id === id ? { ...x, ...data } : x)));
  const ready = items.filter((x) => !x.result);
  const completed = items.filter((x) => x.result && x.before && x.after);
  async function check() {
    wait(true);
    tell("");
    try {
      for (const x of ready) {
        const form = new FormData();
        form.append("file", x.file);
        try {
          const { data } = await api.post(
            dry ? "/check-item?dry=true" : "/check-item",
            form,
            {
              timeout: 60000,
            },
          );
          change(x.id, { result: data, error: "" });
        } catch (e) {
          change(x.id, { error: message(e) });
        }
      }
    } finally {
      wait(false);
    }
  }
  const csv = [
    "item_code,before_route,model_label,model_route,after_route,independent_route",
    ...completed.map((x) =>
      [
        x.id,
        x.before,
        x.result.item.name,
        x.result.route.target,
        x.after,
        stage === "results" ? x.reference : "",
      ].join(","),
    ),
  ].join("\n");
  if (stage === "review")
    return (
      <div className="check-page">
        <small>INDEPENDENT REVIEW · ANSWERS HIDDEN</small>
        <h2>Where does each item belong?</h2>
        <p>
          Pass the device to a collector or independent reviewer. Select the
          locally correct route for each photo. Use Unsure for ambiguous items.
          These are excluded from scoring.
        </p>
        {items.map((x, i) => (
          <section className="check-row" key={x.id}>
            <img src={x.url} alt={"Item " + (i + 1)} />
            <div>
              <small>ITEM {i + 1}</small>
              {choice(x.reference || "", "Reviewer route", (v) =>
                change(x.id, { reference: v }),
              )}
            </div>
          </section>
        ))}
        <div className="actions">
          <button
            disabled={items.some((x) => !x.reference)}
            onClick={() => {
              go("results");
              window.scrollTo(0, 0);
            }}
          >
            Compare decisions
          </button>
          <button
            className="light"
            onClick={() => {
              update((a) => a.map((x) => ({ ...x, reference: "" })));
              go("choose");
            }}
          >
            Cancel review
          </button>
        </div>
      </div>
    );
  if (stage === "results") {
    const scored = items.filter((x) => x.reference && x.reference !== "Unsure");
    const before = scored.filter((x) => x.before === x.reference).length;
    const after = scored.filter((x) => x.after === x.reference).length;
    const gains = scored.filter(
      (x) => x.before !== x.reference && x.after === x.reference,
    ).length;
    const losses = scored.filter(
      (x) => x.before === x.reference && x.after !== x.reference,
    ).length;
    return (
      <div className="check-page">
        <small>DECISION AUDIT · THIS BATCH ONLY</small>
        <h2>
          {scored.length ? "Agreement with the reviewer" : "No scorable items"}
        </h2>
        {scored.length > 0 && (
          <>
            <div className="kpis">
              {[
                ["Before advice", before + " / " + scored.length],
                ["After advice", after + " / " + scored.length],
                [
                  "Difference",
                  (((after - before) * 100) / scored.length).toFixed(1) + " pp",
                ],
              ].map(([k, v]) => (
                <section key={k}>
                  <small>{k}</small>
                  <strong>{v}</strong>
                </section>
              ))}
            </div>
            <h3>
              {gains} changed to match · {losses} changed away
            </h3>
          </>
        )}
        <p>
          {items.length - scored.length} excluded because the reviewer was
          unsure. Participant uncertainty counts as no match. This measures
          choices against a human judgment. No kilograms, recycling outcomes or
          causal effects are inferred.
        </p>
        <section>
          <table>
            <thead>
              <tr>
                {["Item", "Before", "AI", "After", "Reviewer"].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((x, i) => (
                <tr key={x.id}>
                  <td>{i + 1}</td>
                  <td>{x.before}</td>
                  <td>{x.result.route.target}</td>
                  <td>{x.after}</td>
                  <td>{x.reference}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <div className="actions">
          <a
            className="btn"
            download="sortsmart-review.csv"
            href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
          >
            Download reviewed CSV
          </a>
          <button
            className="light"
            onClick={() => {
              remove();
              go("choose");
            }}
          >
            Clear batch
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className="check-page">
      <small>HOUSEHOLD SORTING &nbsp; / &nbsp; PHOTO CHECK</small>
      <h2>Check before handover</h2>
      <p>
        Space items apart on a plain surface. We check up to eight visible
        regions per photo. Avoid people and addresses. Touching items may merge
        and small objects may be missed.
      </p>
      <div className="check-layout">
        <div>
          <section
            className={"drop " + (drag ? "over" : "")}
            onDragOver={(e) => {
              e.preventDefault();
              over(true);
            }}
            onDragLeave={() => over(false)}
            onDrop={(e) => {
              e.preventDefault();
              over(false);
              add(Array.from(e.dataTransfer.files));
            }}
          >
            <ImagePlus size={38} />
            <h3>
              {items.length
                ? items.length + " of 10 photos"
                : "Drop your photos here"}
            </h3>
            <div className="pick-actions">
              {[false, true].map((camera) => (
                <label
                  className={"btn " + (camera ? "light" : "")}
                  key={String(camera)}
                >
                  {camera ? <Camera size={17} /> : <ImagePlus size={17} />}
                  {camera ? "Take photo" : "Choose photos"}
                  <input
                    aria-label={camera ? "Camera" : "Check items"}
                    type="file"
                    className="sr-only"
                    capture={camera ? "environment" : undefined}
                    accept="image/jpeg,image/png,image/webp"
                    multiple={!camera}
                    disabled={pending}
                    onChange={(e) => {
                      add(Array.from(e.target.files || []));
                      e.target.value = "";
                    }}
                  />
                </label>
              ))}
            </div>
            <p>JPG, PNG or WebP · 4 MB each · 10 photos max</p>
          </section>
          <p role="alert">{note}</p>
          {items.length > 0 && (
            <div className="row mb-4">
              <b aria-live="polite">
                {pending
                  ? "Checking photos…"
                  : items.some((x) => x.result)
                    ? "Review queue"
                    : "Ready to review"}
              </b>
              <button
                className="light"
                disabled={pending}
                onClick={() => remove()}
              >
                Clear results
              </button>
            </div>
          )}
          {[...items]
            .sort((a, b) =>
              blind
                ? 0
                : (b.result?.route?.risk ?? -1) - (a.result?.route?.risk ?? -1),
            )
            .map((x) => {
              const r = x.result,
                guide = cfg.categories.find((c) => c.name === r?.item?.name);
              const visible = r && (!blind || !pending);
              const marked =
                visible &&
                r.items.some(
                  (d) => d.box[2] - d.box[0] < 1 || d.box[3] - d.box[1] < 1,
                );
              return (
                <section key={x.id} className="check-row">
                  {marked ? (
                    <div className="scene-map">
                      <img
                        src={x.url}
                        alt="Uploaded photo with numbered regions"
                      />
                      {r.items.map(({ box: [l, t, right, b] }, i) => (
                        <span
                          key={i}
                          style={{
                            left: l * 100 + "%",
                            top: t * 100 + "%",
                            width: (right - l) * 100 + "%",
                            height: (b - t) * 100 + "%",
                          }}
                        >
                          <b>{i + 1}</b>
                        </span>
                      ))}
                    </div>
                  ) : (
                    <img src={x.url} alt="Selected photo" />
                  )}
                  <div>
                    <small>
                      PHOTO {items.indexOf(x) + 1} · {x.id.slice(0, 8)}
                    </small>
                    {blind &&
                      choice(
                        x.before,
                        "Your first choice",
                        (v) => change(x.id, { before: v }),
                        !!r || pending,
                      )}
                    {x.error && <p role="alert">{x.error}</p>}
                    {!r && !blind && <p>Waiting for a check</p>}
                    {visible && !r.items.length && (
                      <>
                        <h3>No waste detected</h3>
                        <p>
                          Try a clearer close-up with no faces. If this is
                          waste, remove this photo and try again.
                        </p>
                      </>
                    )}
                    {visible && r.items.length > 1 && (
                      <>
                        <h3>{r.items.length} possible items</h3>
                        {blind ? (
                          <p>
                            Remove this photo and check each item separately to
                            compare decisions.
                          </p>
                        ) : (
                          r.items.map((d, i) => (
                            <div className="scene-result" key={i}>
                              <b>
                                {i + 1}. {d.item.name}
                                {d.route && " · " + d.route.target}
                              </b>
                              {d.item.confidence < 0.8 && (
                                <p>
                                  Uncertain · Check this item before sorting.
                                </p>
                              )}
                              <p>
                                {
                                  cfg.categories.find(
                                    (c) => c.name === d.item.name,
                                  )?.instruction
                                }
                              </p>
                            </div>
                          ))
                        )}
                        <p>
                          Check each numbered suggestion. Photograph missed
                          items separately.
                        </p>
                      </>
                    )}
                    {visible && r.item && r.dry && (
                      <>
                        <h3>{r.item.name}</h3>
                        <p>
                          Five-material suggestion · Confirm this material with
                          your collector. This mode cannot identify other items.
                        </p>
                        <p>{guide?.instruction}</p>
                      </>
                    )}
                    {visible && r.item && !r.dry && (
                      <>
                        <h3>
                          {r.item.name} · {r.route.target}
                        </h3>
                        {r.item.confidence < 0.8 && (
                          <p>Uncertain · Check this item before sorting.</p>
                        )}
                        <p>{guide?.instruction}</p>
                        <b>
                          {r.route.risk >= 0.1
                            ? "Also check the " +
                              r.route.alternative.toLowerCase() +
                              " route."
                            : "Confirm acceptance locally."}
                        </b>
                        <p>
                          {r.route.risk < 0.001
                            ? "Under 0.1"
                            : (r.route.risk * 100).toFixed(1)}
                          % of the model score points to other routes.
                        </p>
                        {blind &&
                          choice(x.after, "Your final choice", (v) =>
                            change(x.id, { after: v }),
                          )}
                      </>
                    )}
                  </div>
                  <button
                    className="light"
                    aria-label={"Remove item " + (items.indexOf(x) + 1)}
                    disabled={pending}
                    onClick={() => remove(x.id)}
                  >
                    <Trash2 size={16} />
                  </button>
                  {visible && !blind && items.length < 10 && (
                    <Focus src={x.url} add={add} disabled={pending} />
                  )}
                </section>
              );
            })}
          {ready.length > 0 && (
            <button
              className="w-full"
              disabled={pending || (blind && ready.some((x) => !x.before))}
              onClick={check}
            >
              <ScanLine size={18} />
              {pending
                ? "Checking…"
                : "Check " +
                  ready.length +
                  " photo" +
                  (ready.length === 1 ? "" : "s")}
            </button>
          )}
          {completed.length > 0 && (
            <section>
              <small>SELF-REPORTED DECISIONS</small>
              <h3>
                {completed.filter((x) => x.before !== x.after).length} of{" "}
                {completed.length} choices changed
              </h3>
              <p>
                A changed choice can be better or worse. Have an independent
                reviewer record the correct route without seeing your answers.
                Use the item codes to match their decisions later.
              </p>
              {completed.length === items.length && !pending && (
                <button
                  className="mb-3 mr-3"
                  onClick={() => {
                    go("review");
                    window.scrollTo(0, 0);
                  }}
                >
                  Hide answers for reviewer
                </button>
              )}
              <a
                className="btn"
                download="sortsmart-decisions.csv"
                href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
              >
                <Download size={16} />
                Export {completed.length} completed choices
              </a>
            </section>
          )}
        </div>
        <div>
          <section className="mode-panel">
            <small>HOW TO CHECK</small>
            <h3>Choose a check</h3>
            <div className="actions">
              {["Quick check", "Before & after", "Dry materials"].map(
                (s, i) => (
                  <button
                    key={s}
                    aria-pressed={(dry ? 2 : blind ? 1 : 0) === i}
                    disabled={pending || items.some((x) => x.result)}
                    onClick={() => {
                      mode(i === 1);
                      setDry(i === 2);
                    }}
                    className={(dry ? 2 : blind ? 1 : 0) === i ? "" : "light"}
                  >
                    {s}
                  </button>
                ),
              )}
            </div>
            <p>
              {dry
                ? "Only use for a known dry item made of paper, cardboard, glass, metal or plastic. Trained on Indian outdoor photos. Use Quick check if unsure."
                : blind
                  ? "Use one item per photo. Choose a route before revealing the AI suggestion. Record your final choice, then pass the screen to an independent reviewer."
                  : "Check photos together. Items with the most uncertainty about their route appear first."}
            </p>
            <p>
              <ShieldCheck size={17} /> Photos are processed in memory and
              discarded. Close this page to discard the batch.
            </p>
          </section>
          <section>
            <h3>What belongs together?</h3>
            <p>
              We group paper, cardboard, plastic, glass and metal under Dry.
              Keep organic, battery, electronic, sanitary and residual items
              separate. Confirm the local rules.
            </p>
            <p>
              The model cannot certify safety, spot every hazard or measure
              contamination. Its hazardous training examples cover batteries
              only.
            </p>
            <Link to="/Evidence">
              See the benchmark <ArrowRight size={15} />
            </Link>
          </section>
        </div>
      </div>
    </div>
  );
}
