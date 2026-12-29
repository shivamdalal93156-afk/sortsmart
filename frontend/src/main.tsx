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
import Evidence from "./Evidence";
import Stats from "./Stats";
import Tasks from "./Tasks";
import "./style.css";
const nav: any = {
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
};
const pages: any = {
  admin: [
    "Overview",
    "Evidence",
    "Impact",
    "Wards",
    "Collections",
    "Verification",
    "Reports",
    "People",
    "Rules",
    "Imports",
    "Assistant",
  ],
  worker: ["Overview", "Collections", "Reports"],
  household: [
    "Overview",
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
function App() {
  const path = useLocation().pathname.slice(1) || "Overview";
  const [v, refresh] = useState(0),
    [me, user] = useState<any>(),
    [error, set] = useState("");
  const { data: cfg, error: err } = useData("/config", v);
  function reload() {
    refresh((x) => x + 1);
  }
  useEffect(() => {
    if (sessionStorage.token)
      api
        .get("/auth/me")
        .then((r) => user(r.data))
        .catch((e) => {
          delete sessionStorage.token;
          set(message(e));
          user(null);
        });
  }, [v]);
  function logout() {
    delete sessionStorage.token;
    user(null);
    location.hash = "/";
  }
  if (err)
    return (
      <main>
        {err} <button onClick={reload}>Retry</button>
      </main>
    );
  if (!cfg) return <main>Connecting to SortSmart…</main>;
  const auth = async (data: any) => {
    sessionStorage.token = (await api.post("/auth/" + path, data)).data.token;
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
            <Link to="/about">About</Link>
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
          <section className="card auth" key={path}>
            <small>CHALAKUDY / KERALA</small>
            <h2>{path === "login" ? "Welcome back" : "Create a household"}</h2>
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
        ) : path === "Evidence" ? (
          <Evidence />
        ) : path === "guide" ? (
          <>
            <h2>Waste guide</h2>
            <div className="grid2">
              {cfg.categories.map((c) => (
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
            <div className="hero">
              <div>
                <small>CHALAKUDY / KERALA</small>
                <h1>
                  Sort at home.
                  <br />
                  <em>See the impact.</em>
                </h1>
                <p>
                  Identify everyday waste, arrange a pickup and follow each
                  batch through to verified recycling.
                </p>
                <div className="flex gap-3 flex-wrap">
                  <Link to="/Evidence" className="btn">
                    Try route check <ArrowRight size={18} />
                  </Link>
                  <Link to="/register" className="btn light">
                    Register a household
                  </Link>
                </div>
              </div>
              <Land />
            </div>
            <h2>{path === "about" ? "About SortSmart" : "How it works"}</h2>
            <p>
              From household waste to measurable environmental impact. An
              independent project for Chalakudy, designed to complement local
              collection services.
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
                  "03 / Municipality",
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
  const page = pages[me.role].includes(path) ? path : "Overview";
  const props = { page, me, cfg, v, reload, profile: profile(cfg) };
  return (
    <div className="shell">
      <aside>
        {brand}
        <small>{me.role} workspace</small>
        <nav>
          {pages[me.role].map((p) => {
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
          Sign out
        </button>
      </aside>
      <main>
        <header>
          <small>CHALAKUDY &nbsp; / &nbsp; {me.name}</small>
        </header>
        <h2>
          {page === "Overview" ? "Welcome, " + me.name.split(" ")[0] : page}
        </h2>
        {page === "Evidence" ? (
          <Evidence />
        ) : me.role !== "worker" &&
          ["Overview", "Impact", "Wards"].includes(page) ? (
          <Stats key={page} {...props} />
        ) : (
          <Tasks key={page} {...props} />
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <App />
  </HashRouter>,
);
