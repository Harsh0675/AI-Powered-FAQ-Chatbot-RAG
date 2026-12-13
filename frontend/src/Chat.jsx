import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { StatusCheck } from "./Grievance.jsx";

const TILES = ["Certificates", "Examinations", "Admissions", "Payments", "Kiosk"];

export default function Chat({ account, config }) {
  const session = useRef(null);
  const end = useRef(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState("");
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

  useEffect(() => {
    if (!account) return;
    run(async () => {
      const past = await api("/chat/history");
      session.current = past.session_id;
      setMessages(past.messages);
    });
  }, []);

  useEffect(() => {
    if (messages.length || pending) end.current?.scrollIntoView({ block: "end" });
  }, [messages.length, pending]);

  async function send(text) {
    text = text.trim();
    if (!text || pending) return;
    setPending(text);
    setQuestion("");
    await run(async () => {
      try {
        const reply = await api("/chat/messages", {
          method: "POST",
          body: { session_id: await ensureSession(), question: text },
        });
        setMessages((list) => [...list, reply]);
      } catch (problem) {
        setQuestion(text); // give the question back so it can be retried
        throw problem;
      }
    });
    setPending("");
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

  const empty = messages.length === 0 && !pending;
  return (
    <section className="chat">
      {empty ? (
        <div className="welcome">
          <h2>{account ? `Hello, ${account.name}` : "Hello"} 👋</h2>
          <p>Ask about a service in your own words, or start with a topic.</p>
          <div className="tiles">
            {TILES.map((name) => (
              <button key={name} onClick={() => send(`Tell me about ${name.toLowerCase()}`)}>{name}</button>
            ))}
          </div>
          {config.suggestions.length > 0 && (
            <div className="row">
              {config.suggestions.map((text) => <button key={text} className="chip" onClick={() => send(text)}>{text}</button>)}
            </div>
          )}
        </div>
      ) : (
        <div className="row end"><button onClick={newChat}>New chat</button></div>
      )}

      <div aria-live="polite" className="thread">
        {messages.map((m) => (
          <div key={m.id} className="exchange">
            <p className="bubble mine">{m.question}</p>
            <div className="bubble theirs">
              <p>{m.answer}</p>
              {m.sources.length > 0 && (
                <div className="sources">
                  {m.sources.map((s, i) => (
                    <details key={i}>
                      <summary>{s.title}{s.page ? ` · page ${s.page}` : ""}</summary>
                      <p>{s.excerpt}</p>
                    </details>
                  ))}
                </div>
              )}
              {m.kind !== "chat" && (
                <div className="row actions">
                  <button aria-pressed={m.helpful === true} onClick={() => rate(m.id, true)}>👍 Helpful</button>
                  <button aria-pressed={m.helpful === false} onClick={() => rate(m.id, false)}>👎 Not helpful</button>
                  {(!m.answered || m.helpful === false) && (
                    <button onClick={() => setExpert({ question: m.question })}>Ask an Expert</button>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        {pending && (
          <div className="exchange">
            <p className="bubble mine">{pending}</p>
            <p className="bubble theirs typing" role="status" aria-label="Looking for an answer"><i /><i /><i /></p>
          </div>
        )}
      </div>

      <StatusCheck />
      <div ref={end} className="anchor" />
      <form className="composer" onSubmit={(e) => { e.preventDefault(); send(question); }}>
        {error && <p role="alert">{error}</p>}
        <div className="row">
          <input aria-label="Your question" placeholder="Type your question" maxLength={1000}
            value={question} onChange={(e) => setQuestion(e.target.value)} />
          <button className="primary" disabled={!!pending}>Send</button>
        </div>
      </form>
      {expert && <ExpertDialog initial={expert.question} ensureSession={ensureSession} close={() => setExpert(null)} />}
    </section>
  );
}

function ExpertDialog({ initial, ensureSession, close }) {
  const dialog = useRef(null);
  const [form, setForm] = useState({ question: initial, name: "", contact: "" });
  const [reference, setReference] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const field = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });

  useEffect(() => { dialog.current.showModal(); }, []);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setNote("");
    try {
      const reply = await api("/escalations", {
        method: "POST",
        body: { ...form, session_id: await ensureSession() },
      });
      setReference(reply.reference);
    } catch (problem) {
      setNote(problem.message);
      setBusy(false);
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(reference);
      setNote("Copied.");
    } catch {
      setNote("Could not copy. Select the number and copy it yourself.");
    }
  }

  return (
    <dialog ref={dialog} onClose={close} aria-label="Ask an Expert">
      <h2>Ask an Expert</h2>
      {reference ? (
        <>
          <p>Sent. Keep this reference number to check the status.</p>
          <p className="reference">{reference}</p>
          <div className="row">
            <button onClick={copy}>Copy</button>
            <button className="primary" onClick={() => dialog.current.close()}>Done</button>
          </div>
        </>
      ) : (
        <form onSubmit={submit}>
          <label>Question<textarea required maxLength={2000} {...field("question")} /></label>
          <label>Name (optional)<input maxLength={100} {...field("name")} /></label>
          <label>Contact (optional)<input maxLength={200} {...field("contact")} /></label>
          <div className="row">
            <button className="primary" disabled={busy}>Send to expert</button>
            <button type="button" onClick={() => dialog.current.close()}>Cancel</button>
          </div>
        </form>
      )}
      {note && <p role="status">{note}</p>}
    </dialog>
  );
}
