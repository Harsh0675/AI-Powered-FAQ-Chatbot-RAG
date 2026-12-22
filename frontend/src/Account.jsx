import { useState } from "react";
import { api } from "./api.js";
import { Avatar, useT } from "./ui.jsx";

export default function Account({ account, signIn }) {
  const t = useT();
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const field = (key) => ({ required: true, value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });

  if (account) {
    return (
      <section className="card">
        <p>{t("Signed in as")} <strong>{account.name}</strong>. {t("Your chats and grievances are saved to this account.")}</p>
        <button onClick={() => signIn(null)}>{t("Sign out")}</button>
      </section>
    );
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      const body = creating ? form : { email: form.email, password: form.password };
      signIn(await api(creating ? "/auth/register" : "/auth/login", { method: "POST", body }));
    } catch (problem) {
      setError(problem.message);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>{t(creating ? "Create an account" : "Sign in")}</h2>
      {creating && <label>{t("Name")}<input maxLength={100} {...field("name")} /></label>}
      <label>{t("Email")}<input type="email" autoComplete="email" {...field("email")} /></label>
      <label>{t("Password (8 characters or more)")}<input type="password" minLength={creating ? 8 : 1} {...field("password")} /></label>
      <div className="row">
        <button className="primary">{t(creating ? "Create account" : "Sign in")}</button>
        <button type="button" onClick={() => setCreating(!creating)}>
          {t(creating ? "I have an account" : "New here? Create one")}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

// The first page: sign in or create an account, or carry on as a guest.
export function LoginPage({ signIn, continueAsGuest }) {
  const t = useT();
  return (
    <section className="widget login">
      <div className="widget-head">
        <Avatar size={52} ring />
        <div className="who">
          <strong>{t("MPOnline Assistant")}</strong>
          <span className="online"><i aria-hidden="true" />{t("Online now")}</span>
        </div>
      </div>
      <div className="widget-body">
        <p className="login-lead">{t("Sign in to save your chats and track your grievances.")}</p>
        <Account account={null} signIn={signIn} />
        <button className="guest" onClick={continueAsGuest}>{t("Continue as guest")}</button>
      </div>
    </section>
  );
}
