import { useEffect, useState } from "react";
import { api } from "./api.js";

const SECTIONS = {
  admin: ["Documents", "Requests", "Grievances", "Analytics", "Users", "Audit"],
  expert: ["Requests"],
  officer: ["Grievances"],
};

export default function Staff({ account, categories }) {
  const [token, setToken] = useState("");
  const [role, setRole] = useState(SECTIONS[account?.role] ? account.role : null);
  const [section, setSection] = useState(SECTIONS[account?.role]?.[0]);
  const [error, setError] = useState("");

  async function unlock(event) {
    event.preventDefault();
    setError("");
    try {
      const me = await api("/admin/me", { token });
      setRole(me.role);
      setSection(SECTIONS[me.role][0]);
    } catch (problem) {
      setError(problem.message);
    }
  }

  if (!role) {
    return (
      <form className="card" onSubmit={unlock}>
        <p>Staff accounts sign in under "Sign in". The server owner can use the admin token here.</p>
        <label>Admin token<input type="password" required value={token} onChange={(e) => setToken(e.target.value)} /></label>
        <button>Unlock</button>
        {error && <p role="alert">{error}</p>}
      </form>
    );
  }

  const Panel = { Documents, Requests, Grievances, Analytics, Users, Audit }[section];
  return (
    <section>
      <nav>{SECTIONS[role].map((name) => <button key={name} aria-current={section === name} onClick={() => setSection(name)}>{name}</button>)}</nav>
      <Panel key={section} token={token} categories={categories} />
    </section>
  );
}

// Load a staff list once, and reload after each change.
function useStaff(path, token) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const load = () => api(path, { token }).then(setData).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  async function run(action) {
    setError("");
    try {
      await action();
      await load();
    } catch (problem) {
      setError(problem.message);
    }
  }
  return { data, error, run, alert: error && <p role="alert">{error}</p> };
}

function Documents({ token, categories }) {
  const { data, run, alert } = useStaff("/admin/documents", token);
  const [preview, setPreview] = useState(null);
  const change = (id, action) => run(() => api(`/admin/documents/${id}/${action}`, { method: "POST", token }));

  function upload(event) {
    event.preventDefault();
    const element = event.target;
    run(async () => {
      await api("/admin/documents", { method: "POST", token, form: new FormData(element) });
      element.reset();
    });
  }

  return (
    <>
      {alert}
      <form className="card" onSubmit={upload}>
        <h2>Upload a document</h2>
        <label>Title (use the same title to publish a new version)<input name="title" maxLength={200} /></label>
        <label>Category<select name="category">{categories.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label>File (PDF, DOCX, TXT, MD, PNG, JPG)<input name="file" type="file" required accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg" /></label>
        <button>Upload as draft</button>
      </form>
      {data?.length === 0 && <p>No documents yet.</p>}
      {data?.map((d) => (
        <article key={d.id}>
          <p><strong>{d.title}</strong> · v{d.version} · {d.category} · {d.status} · {d.chunks} section(s)</p>
          <div className="row">
            <button onClick={() => run(async () => setPreview(await api(`/admin/documents/${d.id}`, { token })))}>Preview</button>
            {d.status === "draft" && <button onClick={() => change(d.id, "review")}>Send to review</button>}
            {d.status !== "published" && <button onClick={() => change(d.id, "publish")}>Publish</button>}
            {d.status === "published" && <button onClick={() => change(d.id, "retire")}>Retire</button>}
          </div>
          {preview?.id === d.id && preview.text.map((part, i) => <p key={i} className="preview">{part.text}</p>)}
        </article>
      ))}
    </>
  );
}

function Requests({ token }) {
  const { data, run, alert } = useStaff("/admin/escalations", token);
  const flagged = useStaff("/admin/flagged", token);
  return (
    <>
      {alert}
      <h2>Expert requests</h2>
      {data?.length === 0 && <p>No requests yet.</p>}
      {data?.map((item) => (
        <Ticket key={item.id} item={item} options={["open", "in_progress", "closed"]} field="response" label="Response"
          title={`${item.reference} · ${item.question}`}
          save={(values) => run(() => api(`/admin/escalations/${item.id}`, { method: "PATCH", token, body: values }))}>
          {item.assignee && <p>Handled by {item.assignee}</p>}
          <details>
            <summary>Chat context</summary>
            {item.context.map((turn, i) => <p key={i}><strong>{turn.question}</strong><br />{turn.answer}</p>)}
          </details>
        </Ticket>
      ))}
      <h2>Answers marked not helpful</h2>
      {flagged.data?.length === 0 && <p>None.</p>}
      {flagged.data?.map((m) => <article key={m.id}><p><strong>{m.question}</strong></p><p>{m.answer}</p></article>)}
    </>
  );
}

function Grievances({ token }) {
  const { data, run, alert } = useStaff("/admin/grievances", token);
  return (
    <>
      {alert}
      {data?.length === 0 && <p>No grievances yet.</p>}
      {data?.map((g) => (
        <Ticket key={g.id} item={g} options={["open", "in_progress", "resolved", "rejected"]} field="comment" label="Comment for the citizen"
          title={`${g.ticket} · ${g.category} · ${g.location}`}
          save={(values) => run(() => api(`/admin/grievances/${g.id}`, { method: "PATCH", token, body: values }))}>
          <p>{g.description}</p>
          {(g.name || g.contact) && <p>{[g.name, g.contact].filter(Boolean).join(" · ")}</p>}
        </Ticket>
      ))}
    </>
  );
}

function Ticket({ item, title, options, field, label, save, children }) {
  const [status, setStatus] = useState(item.status);
  const [text, setText] = useState(field === "response" ? item.response ?? "" : "");
  return (
    <form className="card" onSubmit={(e) => { e.preventDefault(); save({ status, [field]: text }); }}>
      <p><strong>{title}</strong></p>
      {children}
      <label>Status<select value={status} onChange={(e) => setStatus(e.target.value)}>
        {options.map((o) => <option key={o} value={o}>{o.replace("_", " ")}</option>)}
      </select></label>
      <label>{label}<textarea maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} /></label>
      <button>Save</button>
    </form>
  );
}

function Analytics({ token }) {
  const [range, setRange] = useState({ start: "", end: "" });
  const query = () => new URLSearchParams(Object.entries(range).filter(([, v]) => v)).toString();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const load = () => api(`/admin/analytics?${query()}`, { token }).then(setData).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  async function download() {
    try {
      const url = URL.createObjectURL(await api(`/admin/analytics.csv?${query()}`, { token, raw: true }));
      Object.assign(document.createElement("a"), { href: url, download: "analytics.csv" }).click();
      URL.revokeObjectURL(url);
    } catch (problem) {
      setError(problem.message);
    }
  }

  return (
    <>
      <div className="row">
        <label>From<input type="date" value={range.start} onChange={(e) => setRange({ ...range, start: e.target.value })} /></label>
        <label>To<input type="date" value={range.end} onChange={(e) => setRange({ ...range, end: e.target.value })} /></label>
        <button onClick={load}>Apply</button>
        <button onClick={download}>Export CSV</button>
      </div>
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <p>{data.from} to {data.to}: {data.questions} question(s), {data.answered} answered.</p>
          <Counts title="Feedback" values={data.feedback} />
          <Counts title="Questions per day" values={data.per_day} />
          <Counts title="Top topics" values={data.topics} />
          <Counts title="Expert requests by status" values={data.escalations} />
          <Counts title="Grievances by status" values={data.grievances} />
          <div className="card"><h2>Unanswered questions</h2>
            {data.unanswered.length === 0 ? <p>None.</p> : <ul>{data.unanswered.map((q) => <li key={q}>{q}</li>)}</ul>}
          </div>
        </>
      )}
    </>
  );
}

function Counts({ title, values }) {
  const rows = Object.entries(values);
  const top = Math.max(1, ...rows.map(([, n]) => n));
  return (
    <div className="card">
      <h2>{title}</h2>
      {rows.length === 0 && <p>No data.</p>}
      {rows.map(([name, n]) => (
        <p key={name} className="bar"><span>{name.replace("_", " ")}</span><meter max={top} value={n} /><strong>{n}</strong></p>
      ))}
    </div>
  );
}

function Users({ token }) {
  const { data, run, alert } = useStaff("/admin/users", token);
  return (
    <>
      {alert}
      {data?.length === 0 && <p>No accounts yet.</p>}
      {data?.map((u) => (
        <article key={u.id}>
          <label>{u.name} ({u.email})
            <select value={u.role} onChange={(e) => run(() => api(`/admin/users/${u.id}`, { method: "PATCH", token, body: { role: e.target.value } }))}>
              {["user", "expert", "officer", "admin"].map((r) => <option key={r}>{r}</option>)}
            </select>
          </label>
        </article>
      ))}
    </>
  );
}

function Audit({ token }) {
  const { data, alert } = useStaff("/admin/audit", token);
  return (
    <>
      {alert}
      {data?.map((a, i) => <p key={i} className="preview">{new Date(`${a.at}Z`).toLocaleString()} · {a.actor} · {a.action} · {a.target}</p>)}
    </>
  );
}
