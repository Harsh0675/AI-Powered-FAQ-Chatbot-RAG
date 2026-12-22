import { Fragment, useEffect, useState } from "react";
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
        <p>Staff accounts sign in on the login page. The server owner can use the admin token here.</p>
        <label>Admin token<input type="password" required value={token} onChange={(e) => setToken(e.target.value)} /></label>
        <button>Unlock</button>
        {error && <p role="alert">{error}</p>}
      </form>
    );
  }

  const Panel = { Documents, Requests, Grievances, Analytics, Users, Audit }[section];
  return (
    <section className="staff">
      <nav>{SECTIONS[role].map((name) => <button key={name} aria-current={section === name} onClick={() => setSection(name)}>{name}</button>)}</nav>
      <div><Panel key={section} token={token} categories={categories} /></div>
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

// A searchable table with an optional status filter and an expandable row.
function DataTable({ rows, columns, status, detail, open, empty }) {
  const [search, setSearch] = useState("");
  const [wanted, setWanted] = useState("");
  if (!rows) return <p>Loading…</p>;
  const statuses = status ? [...new Set(rows.map(status))] : [];
  const words = search.trim().toLowerCase();
  const shown = rows.filter((row) => (!wanted || status(row) === wanted)
    && columns.some(([, , text]) => String(text?.(row) ?? "").toLowerCase().includes(words)));
  return (
    <>
      <div className="row">
        <input type="search" aria-label="Search this list" placeholder="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
        {status && (
          <select aria-label="Filter by status" value={wanted} onChange={(e) => setWanted(e.target.value)}>
            <option value="">All statuses</option>
            {statuses.map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
          </select>
        )}
      </div>
      {shown.length === 0 ? <p>{rows.length === 0 ? empty : "Nothing matches."}</p> : (
        <div className="table">
          <table>
            <thead><tr>{columns.map(([title]) => <th key={title}>{title}</th>)}</tr></thead>
            <tbody>
              {shown.map((row, i) => (
                <Fragment key={row.id ?? i}>
                  <tr>{columns.map(([title, cell, text]) => <td key={title}>{cell ? cell(row) : text(row)}</td>)}</tr>
                  {detail && open === row.id && <tr><td colSpan={columns.length}>{detail(row)}</td></tr>}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

const plain = (status) => status.replace("_", " ");
const when = (at) => new Date(`${at}Z`).toLocaleString();

function Documents({ token, categories }) {
  const { data, run, alert } = useStaff("/admin/documents", token);
  const [preview, setPreview] = useState(null);
  const change = (id, action) => run(() => api(`/admin/documents/${id}/${action}`, { method: "POST", token }));
  const toggle = (id) => run(async () => setPreview(preview?.id === id ? null : await api(`/admin/documents/${id}`, { token })));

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
        <button className="primary">Upload as draft</button>
      </form>
      <DataTable rows={data} status={(d) => d.status} empty="No documents yet." open={preview?.id}
        columns={[
          ["Title", null, (d) => d.title],
          ["Version", null, (d) => `v${d.version}`],
          ["Category", null, (d) => d.category],
          ["Status", null, (d) => d.status],
          ["Actions", (d) => (
            <div className="row">
              <button onClick={() => toggle(d.id)}>Preview</button>
              {d.status === "draft" && <button onClick={() => change(d.id, "review")}>Review</button>}
              {d.status !== "published" && <button onClick={() => change(d.id, "publish")}>Publish</button>}
              {d.status === "published" && <button onClick={() => change(d.id, "retire")}>Retire</button>}
            </div>
          )],
        ]}
        detail={() => preview.text.map((part, i) => <p key={i} className="preview">{part.text}</p>)} />
    </>
  );
}

const openButton = (open, setOpen) => ["", (row) => (
  <button aria-expanded={open === row.id} onClick={() => setOpen(open === row.id ? null : row.id)}>
    {open === row.id ? "Close" : "Open"}
  </button>
)];

function Requests({ token }) {
  const { data, run, alert } = useStaff("/admin/escalations", token);
  const flagged = useStaff("/admin/flagged", token);
  const [open, setOpen] = useState(null);
  return (
    <>
      {alert}
      <h2>Expert requests</h2>
      <DataTable rows={data} status={(e) => e.status} empty="No requests yet." open={open}
        columns={[
          ["Reference", null, (e) => e.reference],
          ["Question", null, (e) => e.question],
          ["Handled by", null, (e) => e.assignee ?? "—"],
          ["Status", null, (e) => plain(e.status)],
          openButton(open, setOpen),
        ]}
        detail={(item) => (
          <Ticket item={item} options={["open", "in_progress", "closed"]} field="response" label="Response"
            title={item.question}
            save={(values) => run(() => api(`/admin/escalations/${item.id}`, { method: "PATCH", token, body: values }))}>
            {(item.name || item.contact) && <p>{[item.name, item.contact].filter(Boolean).join(" · ")}</p>}
            <details>
              <summary>Chat context</summary>
              {item.context.map((turn, i) => <p key={i}><strong>{turn.question}</strong><br />{turn.answer}</p>)}
            </details>
          </Ticket>
        )} />
      <h2>Answers marked not helpful</h2>
      <DataTable rows={flagged.data} empty="None."
        columns={[["Question", null, (m) => m.question], ["Answer", null, (m) => m.answer], ["Comment", null, (m) => m.comment ?? "—"]]} />
    </>
  );
}

function Grievances({ token }) {
  const { data, run, alert } = useStaff("/admin/grievances", token);
  const [open, setOpen] = useState(null);
  return (
    <>
      {alert}
      <DataTable rows={data} status={(g) => g.status} empty="No grievances yet." open={open}
        columns={[
          ["Ticket", null, (g) => g.ticket],
          ["Category", null, (g) => g.category],
          ["Location", null, (g) => g.location],
          ["Status", null, (g) => plain(g.status)],
          openButton(open, setOpen),
        ]}
        detail={(g) => (
          <Ticket item={g} options={["open", "in_progress", "resolved", "rejected"]} field="comment" label="Comment for the citizen"
            title={g.ticket}
            save={(values) => run(() => api(`/admin/grievances/${g.id}`, { method: "PATCH", token, body: values }))}>
            <p>{g.description}</p>
            {(g.name || g.contact) && <p>{[g.name, g.contact].filter(Boolean).join(" · ")}</p>}
          </Ticket>
        )} />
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
  const [range, setRange] = useState({ start: "", end: "", category: "" });
  const [categories, setCategories] = useState([]);
  const query = () => new URLSearchParams(Object.entries(range).filter(([, v]) => v)).toString();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const load = () => api(`/admin/analytics?${query()}`, { token }).then(setData).catch((e) => setError(e.message));
  useEffect(() => { load(); api("/config").then((c) => setCategories(c.categories)).catch(() => {}); }, []);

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
        <label>Category
          <select value={range.category} onChange={(e) => setRange({ ...range, category: e.target.value })}>
            <option value="">All</option>
            {categories.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <button onClick={load}>Apply</button>
        <button onClick={download}>Export CSV</button>
      </div>
      {range.category && <p className="note">A category view counts questions answered from that category's documents and its grievances. Expert requests and unanswered questions have no category, so they are left out.</p>}
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <p>{data.from} to {data.to}: {data.questions} question(s), {data.answered} answered.</p>
          <Counts title="Feedback" values={data.feedback} />
          <Counts title="Questions per day" values={data.per_day} />
          <Counts title="Questions per week (week starting Monday)" values={data.per_week} />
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
      <DataTable rows={data} empty="No accounts yet."
        columns={[
          ["Name", null, (u) => u.name],
          ["Email", null, (u) => u.email],
          ["Role", (u) => (
            <select aria-label={`Role for ${u.email}`} value={u.role}
              onChange={(e) => run(() => api(`/admin/users/${u.id}`, { method: "PATCH", token, body: { role: e.target.value } }))}>
              {["user", "expert", "officer", "admin"].map((r) => <option key={r}>{r}</option>)}
            </select>
          ), (u) => u.role],
        ]} />
    </>
  );
}

function Audit({ token }) {
  const { data, alert } = useStaff("/admin/audit", token);
  return (
    <>
      {alert}
      <DataTable rows={data} empty="Nothing recorded yet."
        columns={[
          ["When", null, (a) => when(a.at)],
          ["Who", null, (a) => a.actor],
          ["Action", null, (a) => a.action],
          ["Target", null, (a) => a.target],
        ]} />
    </>
  );
}
