import React, { useState } from "react";
import { ArrowRight, ChartColumn, Home, Truck } from "lucide-react";
import { message } from "./core";
import "./demo.css";

const accounts = [
  {
    role: "Admin",
    icon: ChartColumn,
    email: "admin@demo.invalid",
    password: "AdminView27",
    tip: "Compare wards, pickups and audit results.",
  },
  {
    role: "Collector",
    icon: Truck,
    email: "collector@demo.invalid",
    password: "CollectView27",
    tip: "Find assigned pickups on the map.",
  },
  {
    role: "Household",
    icon: Home,
    email: "home@demo.invalid",
    password: "HomeView27",
    tip: "Explore the waste ledger and feedback.",
  },
];

export default function DemoLogin({ login }: any) {
  const [busy, setBusy] = useState("");
  const [error, show] = useState("");
  return (
    <section className="demo-login">
      <small>FOR JUDGES & VISITORS</small>
      <h2>Try a demo account</h2>
      <p>
        Choose a role for instant access. All demo data is fictional and
        read-only.
      </p>
      {accounts.map(({ role, icon: Icon, email, password, tip }) => (
        <div className="demo-role" key={role}>
          <button
            type="button"
            disabled={!!busy}
            onClick={async () => {
              setBusy(role);
              show("");
              try {
                await login({ email, password });
              } catch (e) {
                show(message(e));
                setBusy("");
              }
            }}
          >
            <Icon size={20} />
            {busy === role ? "Opening…" : "Open " + role + " demo"}
            <ArrowRight size={18} />
          </button>
          <p>{tip}</p>
          <dl>
            <dt>Email</dt>
            <dd>{email}</dd>
            <dt>Password</dt>
            <dd>{password}</dd>
          </dl>
        </div>
      ))}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
