import { useEffect, useState } from "react";
import { api } from "./api.js";
import { Reference, Timeline, useT } from "./ui.jsx";

const empty = { category: "General", description: "", location: "", name: "", contact: "" };

export default function Grievance({ account, categories }) {
  const t = useT();
  const [ticket, setTicket] = useState("");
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
      setTicket(reply.ticket);
      setMessage("");
      setForm(empty);
      load();
    } catch (problem) {
      setMessage(problem.message);
    }
  }

  return (
    <section>
      <form className="card" onSubmit={submit}>
        <h2>{t("Register a grievance")}</h2>
        <label>{t("Category")}<select {...field("category")}>{categories.map((c) => <option key={c} value={c}>{t(c)}</option>)}</select></label>
        <label>{t("What happened?")}<textarea required maxLength={4000} {...field("description")} /></label>
        <label>{t("Service location")}<input required maxLength={200} {...field("location")} /></label>
        <label>{t("Name (optional)")}<input maxLength={100} {...field("name")} /></label>
        <label>{t("Contact (optional)")}<input maxLength={200} {...field("contact")} /></label>
        <button className="primary">{t("Submit")}</button>
        {ticket && (
          <div role="status">
            <p>{t("Registered. Keep this ticket number to check the status.")}</p>
            <Reference value={ticket} />
          </div>
        )}
        {message && <p role="status">{message}</p>}
      </form>
      <StatusCheck />
      {account && mine.map((g) => <Progress key={g.ticket} item={g} />)}
    </section>
  );
}

export function Progress({ item }) {
  const t = useT();
  return (
    <article>
      <p><strong>{item.ticket}</strong></p>
      <Timeline status={item.status} />
      {item.response && <p>{item.response}</p>}
      {item.history?.map((h, i) => (
        <p key={i} className="preview">{new Date(`${h.at}Z`).toLocaleString()}: {t(h.status.replace("_", " "))}{h.comment && `, ${h.comment}`}</p>
      ))}
    </article>
  );
}

export function StatusCheck() {
  const t = useT();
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
      <summary>{t("Check a grievance or expert request")}</summary>
      <form onSubmit={check} className="row">
        <input required aria-label={t("Reference number")} placeholder="GRV-… or ESC-…" value={reference}
          onChange={(e) => setReference(e.target.value)} />
        <button>{t("Check")}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {item && <Progress item={item} />}
    </details>
  );
}
