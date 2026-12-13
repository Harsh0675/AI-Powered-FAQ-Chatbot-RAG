import { useEffect, useState } from "react";
import { api } from "./api.js";

const empty = { category: "General", description: "", location: "", name: "", contact: "" };

export default function Grievance({ account, categories }) {
  const [form, setForm] = useState(empty);
  const [message, setMessage] = useState("");
  const [mine, setMine] = useState([]);
  const field = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });
  const load = () => account && api("/grievances/mine").then(setMine).catch((e) => setMessage(e.message));

  useEffect(() => { load(); }, [account]);

  async function submit(event) {
    event.preventDefault();
    try {
      const reply = await api("/grievances", { method: "POST", body: form });
      setMessage(`Registered. Your ticket number is ${reply.ticket}. Keep it to check the status.`);
      setForm(empty);
      load();
    } catch (problem) {
      setMessage(problem.message);
    }
  }

  return (
    <section>
      <form className="card" onSubmit={submit}>
        <h2>Register a grievance</h2>
        <label>Category<select {...field("category")}>{categories.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label>What happened?<textarea required maxLength={4000} {...field("description")} /></label>
        <label>Service location<input required maxLength={200} {...field("location")} /></label>
        <label>Name (optional)<input maxLength={100} {...field("name")} /></label>
        <label>Contact (optional)<input maxLength={200} {...field("contact")} /></label>
        <button>Submit</button>
        {message && <p role="status">{message}</p>}
      </form>
      <StatusCheck />
      {account && mine.map((g) => <Progress key={g.ticket} item={g} />)}
    </section>
  );
}

export function Progress({ item }) {
  return (
    <article>
      <p><strong>{item.ticket}</strong> · {item.status.replace("_", " ")}</p>
      {item.response && <p>{item.response}</p>}
      {item.history?.map((h, i) => (
        <p key={i} className="preview">{new Date(`${h.at}Z`).toLocaleString()}: {h.status.replace("_", " ")}{h.comment && `, ${h.comment}`}</p>
      ))}
    </article>
  );
}

export function StatusCheck() {
  const [reference, setReference] = useState("");
  const [item, setItem] = useState(null);
  const [error, setError] = useState("");

  async function check(event) {
    event.preventDefault();
    setItem(null);
    setError("");
    try {
      setItem(await api(`/status/${encodeURIComponent(reference.trim())}`));
    } catch (problem) {
      setError(problem.message);
    }
  }

  return (
    <details>
      <summary>Check a grievance or expert request</summary>
      <form onSubmit={check} className="row">
        <input required aria-label="Reference number" placeholder="GRV-… or ESC-…" value={reference}
          onChange={(e) => setReference(e.target.value)} />
        <button>Check</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {item && <Progress item={item} />}
    </details>
  );
}
