import { useState } from "react";
import { api } from "./api.js";

export default function Account({ account, signIn }) {
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const field = (key) => ({ required: true, value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });

  if (account) {
    return (
      <section className="card">
        <p>Signed in as <strong>{account.name}</strong>. Your chats and grievances are saved to this account.</p>
        <button onClick={() => signIn(null)}>Sign out</button>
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
      <h2>{creating ? "Create an account" : "Sign in"}</h2>
      {creating && <label>Name<input maxLength={100} {...field("name")} /></label>}
      <label>Email<input type="email" autoComplete="email" {...field("email")} /></label>
      <label>Password (8 characters or more)<input type="password" minLength={creating ? 8 : 1} {...field("password")} /></label>
      <div className="row">
        <button>{creating ? "Create account" : "Sign in"}</button>
        <button type="button" onClick={() => setCreating(!creating)}>
          {creating ? "I have an account" : "New here? Create one"}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
