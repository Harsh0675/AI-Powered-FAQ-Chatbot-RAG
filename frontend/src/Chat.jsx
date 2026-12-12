import { useRef, useState } from "react";
import { api } from "./api.js";

export default function Chat() {
  const session = useRef(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [expert, setExpert] = useState(null);

  async function ensureSession() {
    session.current ??= (await api("/chat/sessions", { method: "POST" })).session_id;
    return session.current;
  }

  async function run(action) {
    setError("");
    try {
      await action();
    } catch (problem) {
      setError(problem.message);
    }
  }

  function send(event) {
    event.preventDefault();
    const text = question.trim();
    if (!text) return;
    setBusy(true);
    run(async () => {
      const reply = await api("/chat/messages", {
        method: "POST",
        body: { session_id: await ensureSession(), question: text },
      });
      setMessages((list) => [...list, { ...reply, question: text }]);
      setQuestion("");
    }).finally(() => setBusy(false));
  }

  function rate(id, helpful) {
    run(async () => {
      await api(`/chat/messages/${id}/feedback`, {
        method: "POST",
        body: { session_id: session.current, helpful },
      });
      setMessages((list) => list.map((m) => (m.id === id ? { ...m, helpful } : m)));
    });
  }

  function newChat() {
    session.current = null;
    setMessages([]);
    setExpert(null);
    setError("");
  }

  return (
    <section>
      <div className="row">
        <button onClick={newChat}>New chat</button>
      </div>
      <div aria-live="polite">
        {messages.map((m) => (
          <article key={m.id}>
            <p className="question">{m.question}</p>
            <p>{m.answer}</p>
            {m.sources.map((s, i) => (
              <details key={i}>
                <summary>Source: {s.title}{s.page ? `, page ${s.page}` : ""}</summary>
                <p>{s.excerpt}</p>
              </details>
            ))}
            <div className="row">
              <button aria-pressed={m.helpful === true} onClick={() => rate(m.id, true)}>Helpful</button>
              <button aria-pressed={m.helpful === false} onClick={() => rate(m.id, false)}>Not helpful</button>
              {(!m.answered || m.helpful === false) && (
                <button onClick={() => setExpert({ question: m.question })}>Ask an Expert</button>
              )}
            </div>
          </article>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      <form onSubmit={send} className="row">
        <input aria-label="Your question" placeholder="Type your question" maxLength={1000}
          value={question} onChange={(e) => setQuestion(e.target.value)} />
        <button disabled={busy}>{busy ? "Checking…" : "Ask"}</button>
      </form>
      {expert && <ExpertForm key={expert.question} initial={expert.question} ensureSession={ensureSession} />}
      <StatusCheck />
    </section>
  );
}

function ExpertForm({ initial, ensureSession }) {
  const [form, setForm] = useState({ question: initial, name: "", contact: "" });
  const [result, setResult] = useState("");
  const [busy, setBusy] = useState(false);
  const field = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const reply = await api("/escalations", {
        method: "POST",
        body: { ...form, session_id: await ensureSession() },
      });
      setResult(`Sent. Your reference number is ${reply.reference}. Keep it to check the status.`);
    } catch (problem) {
      setResult(problem.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="card">
      <h2>Ask an Expert</h2>
      <label>Question<textarea required maxLength={2000} {...field("question")} /></label>
      <label>Name (optional)<input maxLength={100} {...field("name")} /></label>
      <label>Contact (optional)<input maxLength={200} {...field("contact")} /></label>
      <button disabled={busy}>Send to expert</button>
      {result && <p role="status">{result}</p>}
    </form>
  );
}

function StatusCheck() {
  const [reference, setReference] = useState("");
  const [result, setResult] = useState("");

  async function check(event) {
    event.preventDefault();
    try {
      const item = await api(`/escalations/${encodeURIComponent(reference.trim())}`);
      setResult(`${item.status.replace("_", " ")}${item.response ? `: ${item.response}` : ""}`);
    } catch (problem) {
      setResult(problem.message);
    }
  }

  return (
    <details>
      <summary>Check an expert request</summary>
      <form onSubmit={check} className="row">
        <input required aria-label="Reference number" placeholder="ESC-…" value={reference}
          onChange={(e) => setReference(e.target.value)} />
        <button>Check</button>
      </form>
      {result && <p role="status">{result}</p>}
    </details>
  );
}
