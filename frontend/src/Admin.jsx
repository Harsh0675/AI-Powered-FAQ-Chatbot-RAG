import { useState } from "react";
import { api } from "./api.js";

export default function Admin() {
  const [token, setToken] = useState("");
  const [documents, setDocuments] = useState(null);
  const [escalations, setEscalations] = useState([]);
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState("");

  async function load() {
    setDocuments(await api("/admin/documents", { token }));
    setEscalations(await api("/admin/escalations", { token }));
  }

  async function run(action) {
    setError("");
    try {
      await action();
    } catch (problem) {
      setError(problem.message);
    }
  }

  function upload(event) {
    event.preventDefault();
    const element = event.target;
    run(async () => {
      await api("/admin/documents", { method: "POST", token, form: new FormData(element) });
      element.reset();
      await load();
    });
  }

  if (!documents) {
    return (
      <form className="card" onSubmit={(e) => { e.preventDefault(); run(load); }}>
        <label>Admin token<input type="password" required value={token} onChange={(e) => setToken(e.target.value)} /></label>
        <button>Sign in</button>
        {error && <p role="alert">{error}</p>}
      </form>
    );
  }

  return (
    <section>
      {error && <p role="alert">{error}</p>}
      <form className="card" onSubmit={upload}>
        <h2>Upload a document</h2>
        <label>Title<input name="title" maxLength={200} /></label>
        <label>File (PDF, DOCX, TXT, MD)<input name="file" type="file" required accept=".pdf,.docx,.txt,.md" /></label>
        <button>Upload as draft</button>
      </form>

      <h2>Documents</h2>
      {documents.length === 0 && <p>No documents yet.</p>}
      {documents.map((d) => (
        <article key={d.id}>
          <p><strong>{d.title}</strong> · {d.status} · {d.chunks} section(s)</p>
          <div className="row">
            <button onClick={() => run(async () => setPreview(await api(`/admin/documents/${d.id}`, { token })))}>Preview</button>
            {d.status !== "published" && (
              <button onClick={() => run(async () => { await api(`/admin/documents/${d.id}/publish`, { method: "POST", token }); await load(); })}>Publish</button>
            )}
            {d.status === "published" && (
              <button onClick={() => run(async () => { await api(`/admin/documents/${d.id}/retire`, { method: "POST", token }); await load(); })}>Retire</button>
            )}
          </div>
          {preview?.id === d.id && preview.text.map((part, i) => <p key={i} className="preview">{part.text}</p>)}
        </article>
      ))}

      <h2>Expert requests</h2>
      <button onClick={() => run(load)}>Refresh</button>
      {escalations.length === 0 && <p>No requests yet.</p>}
      {escalations.map((item) => <Request key={item.id} item={item} token={token} run={run} reload={load} />)}
    </section>
  );
}

function Request({ item, token, run, reload }) {
  const [status, setStatus] = useState(item.status);
  const [response, setResponse] = useState(item.response ?? "");

  function save(event) {
    event.preventDefault();
    run(async () => {
      await api(`/admin/escalations/${item.id}`, { method: "PATCH", token, body: { status, response } });
      await reload();
    });
  }

  return (
    <form className="card" onSubmit={save}>
      <p><strong>{item.reference}</strong> · {item.question}</p>
      {(item.name || item.contact) && <p>{[item.name, item.contact].filter(Boolean).join(" · ")}</p>}
      <details>
        <summary>Chat context</summary>
        {item.context.map((turn, i) => <p key={i}><strong>{turn.question}</strong><br />{turn.answer}</p>)}
      </details>
      <label>Status
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="open">Open</option>
          <option value="in_progress">In progress</option>
          <option value="closed">Closed</option>
        </select>
      </label>
      <label>Response<textarea maxLength={4000} value={response} onChange={(e) => setResponse(e.target.value)} /></label>
      <button>Save</button>
    </form>
  );
}
