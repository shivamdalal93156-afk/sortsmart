import React, { useState } from "react";
import { ArrowRight, ChartColumn, Home, Truck } from "lucide-react";
import { Link } from "react-router-dom";
import { Form, message } from "./core";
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
  const [choice, select] = useState("");
  const [custom, setCustom] = useState(false);
  const selected = accounts.find((a) => a.role === choice);
  const saved = !!sessionStorage.workspace;
  const roles = (
    <div className="role-picker">
      {[accounts[0], accounts[2], accounts[1]].map(
        ({ role, icon: Icon, tip }) => (
          <button
            key={role}
            type="button"
            aria-pressed={choice === role}
            disabled={!!busy}
            onClick={() => {
              select(role);
              show("");
              setCustom(false);
            }}
          >
            <Icon size={23} />
            <strong>{role}</strong>
            {!selected && (
              <>
                <span>{tip}</span>
                <ArrowRight size={18} />
              </>
            )}
          </button>
        ),
      )}
    </div>
  );
  const reset = saved && (
    <button
      type="button"
      className="reset-demo"
      onClick={() => {
        delete sessionStorage.workspace;
        delete sessionStorage.demoId;
        location.reload();
      }}
    >
      Reset demo data
    </button>
  );
  if (!selected)
    return (
      <section className="role-stage">
        <small>SORTSMART / SIGN IN</small>
        <h2>Choose your role</h2>
        <p>Select your workspace to sign in or try a demo.</p>
        {roles}
        <p>
          New here? <Link to="/register">Register a household</Link>
        </p>
        {reset}
      </section>
    );
  const { role, icon: Icon, email, password, tip } = selected;
  const signIn = (data: any) =>
    login({
      ...data,
      role: role === "Collector" ? "worker" : role.toLowerCase(),
    });
  return (
    <div className="role-stage">
      {roles}
      <div className="login-layout" key={role}>
        <section className="card auth">
          <small>YOUR ACCOUNT</small>
          <h2>{role} sign in</h2>
          {role === "Collector" && (
            <p>Use the account your admin created under People.</p>
          )}
          {role === "Admin" && <p>Use your assigned administrator account.</p>}
          <Form
            fields={[
              ["email", "Email", "email"],
              ["password", "Password", "password"],
            ]}
            submit={(data: any) => signIn({ ...data, demo: custom })}
            label={"Sign in as " + role}
          />
          {role === "Household" && (
            <Link to="/register">Register a household</Link>
          )}
          {role === "Collector" && saved && (
            <label>
              <input
                type="checkbox"
                checked={custom}
                onChange={(e) => setCustom(e.target.checked)}
              />{" "}
              Use a worker created in this demo
            </label>
          )}
        </section>
        <section className="demo-login">
          <small>FOR JUDGES &amp; VISITORS</small>
          <h2>Try the {role.toLowerCase()} demo</h2>
          <p>
            Edit fictional data and switch roles in this tab. Exit demo clears
            changes. Use sample details only.
          </p>
          <div className="demo-role" key={role}>
            <button
              type="button"
              disabled={!!busy}
              onClick={async () => {
                setBusy(role);
                show("");
                try {
                  await signIn({ email, password });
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
          {reset}
          {error && <p role="alert">{error}</p>}
        </section>
      </div>
    </div>
  );
}
