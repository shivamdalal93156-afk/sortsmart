import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, Link, NavLink, useLocation } from "react-router-dom";
import {
  Layers3,
  Home,
  ScanLine,
  BookOpen,
  Truck,
  ChartColumn,
  Users,
  Flag,
  Settings,
  ClipboardCheck,
  LogOut,
  GraduationCap,
  Map,
  ArrowRight,
  FileInput,
  MessagesSquare,
} from "lucide-react";
import { api, Form, useData, message } from "./core";
import Land from "./Land";
import DemoLogin from "./DemoLogin";
import Check from "./Check";
import { lazy, Suspense } from "react";
const Stats = lazy(() => import("./Stats"));
const Tasks = lazy(() => import("./Tasks"));
const Evidence = lazy(() => import("./Evidence"));
import "./style.css";
const nav: any = {
  Check: ScanLine,
  Evidence: BookOpen,
  Overview: Home,
  Scanner: ScanLine,
  Ledger: BookOpen,
  Collections: Truck,
  Impact: ChartColumn,
  Coach: GraduationCap,
  Reports: Flag,
  Profile: Settings,
  Verification: ClipboardCheck,
  Wards: Map,
  People: Users,
  Rules: Settings,
  Imports: FileInput,
  Assistant: MessagesSquare,
  "Pickup map": Map,
  Alerts: MessagesSquare,
};
const pages: any = {
  admin: [
    "Overview",
    "Check",
    "Evidence",
    "Impact",
    "Wards",
    "Pickup map",
    "Alerts",
    "Collections",
    "Verification",
    "Reports",
    "People",
    "Rules",
    "Imports",
    "Assistant",
  ],
  worker: ["Overview", "Pickup map", "Collections", "Alerts", "Reports"],
  household: [
    "Overview",
    "Check",
    "Evidence",
    "Scanner",
    "Ledger",
    "Impact",
    "Coach",
    "Collections",
    "Reports",
    "Profile",
    "Assistant",
  ],
};
const brand = (
  <span className="brand">
    <Layers3 size={29} strokeWidth={2.7} />
    SortSmart
  </span>
);
const profile = (cfg: any) => [
  ["name", "Full name"],
  ["location", "Pickup address"],
  ["size", "Household size", "number"],
  ["ward", "Ward", cfg.wards],
];
export function App() {
  const path =
    useLocation().pathname.slice(1).replaceAll("%20", " ") || "Overview";
  useEffect(() => {
    window.scrollTo(0, 0);
    document.title =
      (path === "Overview" ? "SortSmart" : path + " · SortSmart") +
      " | Chalakudy";
  }, [path]);
  const [search, setSearch] = useState("");
  const [v, refresh] = useState(0),
    [me, user] = useState<any>(),
    [error, set] = useState("");
  const signed = typeof window !== "undefined" && !!sessionStorage.token;
  const needsConfig = signed || !!me || path === "register" || path === "guide";
  const { data: cfg, error: err } = useData(
    needsConfig || path === "Check" ? "/config" : null,
    v,
  );
  function reload() {
    refresh((x) => x + 1);
  }
  useEffect(() => {
    let current = true;
    if (sessionStorage.token)
      api
        .get("/auth/me")
        .then((r) => {
          if (current && sessionStorage.token) user(r.data);
        })
        .catch((e) => {
          if (!current) return;
          if (e.response?.status === 401 || e.response?.status === 403)
            delete sessionStorage.token;
          set(message(e));
          user(null);
        });
    return () => {
      current = false;
    };
  }, [v]);
  function logout() {
    delete sessionStorage.token;
    user(null);
    location.hash = me?.preview ? "/login" : "/";
  }
  if (needsConfig && (err || (signed && !me && error)))
    return (
      <main>
        {err || error}{" "}
        <button
          onClick={() => {
            set("");
            reload();
          }}
        >
          Retry
        </button>
        {signed && <button onClick={logout}>Sign out</button>}
      </main>
    );
  if (needsConfig && (!cfg || (signed && !me)))
    return (
      <main role="status">
        Loading{" "}
        {signed ? "your workspace" : path === "guide" ? "waste guide" : "wards"}
        …
      </main>
    );
  const auth = async (data: any) => {
    const preview =
      path === "login" &&
      ["admin", "collector", "home"].some(
        (role) => data.email.trim().toLowerCase() === role + "@demo.invalid",
      );
    const endpoint = preview ? "/preview/login" : "/auth/" + path;
    const { token } = (await api.post(endpoint, data)).data;
    sessionStorage.token = preview ? "preview:" + token : token;
    location.hash = "/";
    set("");
    reload();
  };
  if (!me)
    return (
      <div className="public">
        <header>
          <Link to="/">{brand}</Link>
          <nav>
            <Link to="/Check">Photo check</Link>
            <Link to="/how">How it works</Link>
            <Link to="/guide">Waste guide</Link>
            <Link to="/Evidence">Local evidence</Link>
          </nav>
          <Link className="btn" to="/login">
            Sign in <ArrowRight size={17} />
          </Link>
        </header>
        {error && <p>{error}</p>}
        {["login", "register"].includes(path) ? (
          <div className={path === "login" ? "login-layout" : ""}>
            <section className="card auth" key={path}>
              <small>CHALAKUDY / KERALA</small>
              <h2>
                {path === "login" ? "Welcome back" : "Create a household"}
              </h2>
              {path === "login" && (
                <p>Sign in with your own account or try a demo role.</p>
              )}
              <Form
                fields={[
                  ["email", "Email", "email"],
                  ["password", "Password · 10–72 bytes", "password"],
                  ...(path === "register" ? profile(cfg) : []),
                ]}
                submit={auth}
                label={path === "login" ? "Sign in" : "Register"}
              />
              <Link to={path === "login" ? "/register" : "/login"}>
                {path === "login"
                  ? "Register a household"
                  : "Already registered? Sign in"}
              </Link>
            </section>
            {path === "login" && <DemoLogin login={auth} />}
          </div>
        ) : path === "Check" ? (
          <>
            {err && (
              <p role="alert">
                Disposal guidance unavailable.{" "}
                <button onClick={reload}>Retry</button>
              </p>
            )}
            <Check cfg={cfg ?? { categories: [] }} />
          </>
        ) : path === "Evidence" ? (
          <Suspense fallback={<p role="status">Loading evidence…</p>}>
            <Evidence />
          </Suspense>
        ) : path === "guide" ? (
          <>
            <h2>Waste guide</h2>
            <label className="guide-search">
              Find a material or disposal instruction
              <input
                type="search"
                placeholder="Try batteries, paper or food"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </label>
            {!cfg.categories.some((c) =>
              Object.values(c)
                .join(" ")
                .toLowerCase()
                .includes(search.trim().toLowerCase()),
            ) && (
              <p role="status">
                No match. Try a material name or ask your collector.
              </p>
            )}
            <div className="grid2">
              {cfg.categories
                .filter((c) =>
                  Object.values(c)
                    .join(" ")
                    .toLowerCase()
                    .includes(search.trim().toLowerCase()),
                )
                .map((c) => (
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
        ) : (
          <>
            {path !== "how" && path !== "about" && (
              <div className="hero">
                <div>
                  <small>CHALAKUDY / KERALA</small>
                  <h1>
                    Sort at home.
                    <br />
                    <em>See the impact.</em>
                  </h1>
                  <p>
                    Check a photo before sorting. Track what the collector
                    accepts and see which materials reach a verified
                    destination.
                  </p>
                  <div className="flex gap-3 flex-wrap">
                    <Link to="/Check" className="btn">
                      <ScanLine size={18} /> Check an item{" "}
                      <ArrowRight size={18} />
                    </Link>
                    <Link to="/register" className="btn light">
                      Register a household
                    </Link>
                  </div>
                  <p className="privacy">No sign-in needed for a photo check</p>
                </div>
                <Land />
              </div>
            )}
            <h2>How it works</h2>
            <p>
              SortSmart records each step separately. Only verified final
              destinations count toward diversion.
            </p>
            <div className="grid3">
              {[
                [
                  "01 / Households",
                  "Sort and record",
                  "Check guidance and log each batch in kilograms.",
                ],
                [
                  "02 / Collectors",
                  "Check each pickup",
                  "Weigh accepted and rejected material and audit sorting.",
                ],
                [
                  "03 / Reviewers",
                  "Verify the destination",
                  "Compare audited accuracy, contamination and verified diversion across wards.",
                ],
              ].map(([a, b, c]) => (
                <section key={a}>
                  <small>{a}</small>
                  <h3>{b}</h3>
                  {c}
                </section>
              ))}
            </div>
          </>
        )}
        <footer>
          SortSmart · Chalakudy &nbsp; / &nbsp; Independent project · No
          municipal integration
        </footer>
      </div>
    );
  const menu = me.preview
    ? pages[me.role].filter(
        (p) =>
          ![
            "Profile",
            "Scanner",
            "Rules",
            "Assistant",
            "Imports",
            "Verification",
            "Alerts",
          ].includes(p),
      )
    : pages[me.role];
  const page = menu.includes(path) ? path : "Overview";
  const props = { page, me, cfg, v, reload, profile: profile(cfg) };
  return (
    <div
      className={me.preview ? "shell preview-shell" : "shell"}
      data-page={page}
    >
      <aside>
        {brand}
        <small>
          {me.preview && me.role === "worker" ? "collector" : me.role} workspace
        </small>
        <nav>
          {menu.map((p) => {
            const Icon = nav[p];
            return (
              <NavLink key={p} to={p === "Overview" ? "/" : "/" + p}>
                <Icon size={18} />
                {p}
              </NavLink>
            );
          })}
        </nav>
        <button onClick={logout}>
          <LogOut size={17} />
          {me.preview ? "Exit demo" : "Sign out"}
        </button>
      </aside>
      <main>
        {me.preview && (
          <div className="preview-notice">
            <b>
              Demo ·{" "}
              {me.role === "worker"
                ? "Collector"
                : me.role === "admin"
                  ? "Admin"
                  : "Household"}
            </b>
            <span>Read-only sample records · No measured local impact</span>
            <button onClick={logout}>Switch role</button>
          </div>
        )}
        <header>
          <small>CHALAKUDY &nbsp; / &nbsp; {me.name}</small>
        </header>
        <h2>
          {page === "Overview" ? "Welcome, " + me.name.split(" ")[0] : page}
        </h2>
        {page === "Check" ? (
          <Check cfg={cfg} />
        ) : page === "Evidence" ? (
          <Suspense fallback={<p role="status">Loading evidence…</p>}>
            <Evidence />
          </Suspense>
        ) : me.role !== "worker" &&
          ["Overview", "Impact", "Wards"].includes(page) ? (
          <Suspense fallback={<p role="status">Loading charts…</p>}>
            <Stats key={page} {...props} />
          </Suspense>
        ) : (
          <Suspense fallback={<p role="status">Loading workspace…</p>}>
            <Tasks key={page} {...props} />
          </Suspense>
        )}
      </main>
    </div>
  );
}
if (!import.meta.env.SSR)
  createRoot(document.getElementById("root")!).render(
    <HashRouter>
      <App />
    </HashRouter>,
  );
