import React, { useState, useEffect } from "react";
import axios from "axios";
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  timeout: 30000,
});
// Only the mounted demo receives snapshots. Keep them out of URLs, logs and real requests.
api.interceptors.request.use(async (c) => {
  const opening = c.url === "/preview/login";
  if (opening || sessionStorage.token?.startsWith("preview:")) {
    if (c.url?.startsWith("/check-item")) return c;
    if (!opening) {
      c.url = "/preview" + c.url;
      c.headers.Authorization = "Bearer " + sessionStorage.token.slice(8);
    }
    sessionStorage.demoId ||= crypto.randomUUID();
    c.headers["X-Demo-Id"] = sessionStorage.demoId;
    const state = sessionStorage.workspace || "";
    if (state) {
      c.headers["X-Demo-Method"] = c.method!.toUpperCase();
      c.method = "post";
      const payload =
        c.data instanceof FormData
          ? new Response(c.data)
          : new Response(JSON.stringify(c.data), {
              headers: { "Content-Type": "application/json" },
            });
      c.headers.setContentType(payload.headers.get("content-type")!);
      c.data = new Blob([state, "\n", await payload.blob()]);
      c.transformRequest = [(data) => data];
    }
    Object.assign(c, { originalWorkspace: state });
    return c;
  }
  if (sessionStorage.token)
    c.headers.Authorization = "Bearer " + sessionStorage.token;
  return c;
});
api.interceptors.response.use((r) => {
  if (r.config.url?.startsWith("/preview/") && r.data?.workspace) {
    if (
      sessionStorage.demoId !== r.config.headers["X-Demo-Id"] ||
      (sessionStorage.workspace || "") !== (r.config as any).originalWorkspace
    )
      throw new Error("Demo changed. Refresh and try again.");
    sessionStorage.workspace = r.data.workspace;
    r.data = r.data.result;
  }
  return r;
});
export function message(e: any) {
  const d = e.response?.data?.detail;
  return Array.isArray(d)
    ? d.map((x) => x.loc.at(-1) + " • " + x.msg).join(", ")
    : d || e.message || "Connection unavailable";
}
export function useData(path: string | null, refresh = 0) {
  const [state, set] = useState<any>({});
  useEffect(() => {
    if (!path) {
      set({});
      return;
    }
    let ok = true;
    set({});
    api
      .get(path)
      .then((x) => ok && set({ data: x.data }))
      .catch((e) => ok && set({ error: message(e) }));
    return () => {
      ok = false;
    };
  }, [path, refresh]);
  return state;
}
export function dateText(n = 0) {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
}
export const kg = (x: any) =>
  x == null
    ? "—"
    : Number(x).toLocaleString("en", { maximumFractionDigits: 3 }) + " kg";
export const rate = (x: any) => (x == null ? "—" : x + "%");
export function Form({
  fields,
  submit,
  label = "Save",
  init = {},
  children,
}: any) {
  const [busy, set] = useState(false),
    [msg, notify] = useState("");
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        set(true);
        notify("");
        try {
          const obj: any = Object.fromEntries(new FormData(form));
          if (obj.photo instanceof File) {
            if (obj.photo.size) {
              let fd = new FormData();
              fd.append("file", obj.photo);
              obj.photo = (await api.post("/photos", fd)).data;
            } else delete obj.photo;
          }
          const result = await submit(obj);
          if (result !== false) {
            form.reset();
            notify(typeof result === "string" ? result : "Saved");
          }
        } catch (e) {
          notify(message(e));
        } finally {
          set(false);
        }
      }}
    >
      {fields.map(([key, title, kind = "text", optional = false]: any) => {
        const props = {
          name: key,
          required: !optional,
          defaultValue: init[key] ?? (key === "day" ? dateText() : ""),
        };
        return (
          <label key={key}>
            {title}
            {Array.isArray(kind) ? (
              <select {...props}>
                <option value="">Select…</option>
                {kind.map((o: any) => (
                  <option key={o.id ?? o} value={o.id ?? o}>
                    {o.name ?? o}
                  </option>
                ))}
              </select>
            ) : (
              <input
                {...props}
                type={kind}
                step={
                  kind === "number"
                    ? key === "size"
                      ? "1"
                      : "0.001"
                    : undefined
                }
                min={kind === "number" ? (key === "size" ? 1 : 0) : undefined}
                accept={
                  kind === "file"
                    ? key === "photo"
                      ? "image/jpeg,image/png,image/webp"
                      : ".csv,text/csv"
                    : undefined
                }
              />
            )}
          </label>
        );
      })}
      {children}
      <button disabled={busy}>{busy ? "Working…" : label}</button>
      {msg && <p role="status">{msg}</p>}
    </form>
  );
}
export function Rows({ rows, render }: any) {
  return rows?.length ? (
    rows.map((x: any, i: number) => (
      <div className="row" key={x.id ?? i}>
        {render(x)}
      </div>
    ))
  ) : (
    <p className="empty">No records here yet.</p>
  );
}
export function Action({ run, children }: any) {
  const [m, set] = useState("");
  return (
    <span>
      <button
        className="light"
        disabled={m === "…"}
        onClick={async () => {
          set("…");
          try {
            await run();
            set("");
          } catch (e) {
            set(message(e));
          }
        }}
      >
        {children}
      </button>
      {m}
    </span>
  );
}
