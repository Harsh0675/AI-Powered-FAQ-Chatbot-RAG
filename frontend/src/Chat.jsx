import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { StatusCheck } from "./Grievance.jsx";
import { Avatar, Reference, useT } from "./ui.jsx";

const TILES = ["Certificates", "Examinations", "Admissions", "Payments", "Kiosk"];

export default function Chat({ account, config, onAccount }) {
  const t = useT();
  const session = useRef(null);
  const body = useRef(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState("");
  const [error, setError] = useState("");
  const [expert, setExpert] = useState(null);
  const [commenting, setCommenting] = useState(null); // id of the answer being commented on
  const [comment, setComment] = useState("");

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
    if (messages.length || pending) body.current?.scrollTo({ top: body.current.scrollHeight });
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
      setCommenting(id);
      setComment("");
    });
  }

  function sendComment(m) {
    run(async () => {
      if (comment.trim()) {
        await api(`/chat/messages/${m.id}/feedback`, {
          method: "POST",
          body: { session_id: session.current, helpful: m.helpful, comment: comment.trim() },
        });
        setMessages((list) => list.map((x) => (x.id === m.id ? { ...x, commented: true } : x)));
      }
      setCommenting(null);
    });
  }

  const [menu, setMenu] = useState(false);

  function newChat() {
    session.current = null;
    setMessages([]);
    setExpert(null);
    setError("");
  }

  const empty = messages.length === 0 && !pending;
  const quick = [
    ...TILES.map((name) => ({ label: t(name), text: `Tell me about ${name.toLowerCase()}` })),
    ...config.suggestions.map((text) => ({ label: text, text })),
  ];
  return (
    <section className="chat">
      <div className="widget">
        <div className="widget-head">
          <Avatar size={52} ring />
          <div className="who">
            <strong>{t("MPOnline Assistant")}</strong>
            <span className="online"><i aria-hidden="true" />{t("Online now")}</span>
          </div>
          <div className="menu-wrap">
            <button className="menu" onClick={() => setMenu(!menu)} aria-label={t("Menu")} aria-expanded={menu}>•••</button>
            {menu && (
              <div className="menu-list" role="menu" onMouseLeave={() => setMenu(false)}>
                <button role="menuitem" onClick={() => { setMenu(false); newChat(); }}>{t("New chat")}</button>
                <button role="menuitem" onClick={() => { setMenu(false); onAccount(); }}>
                  {t(account ? "Sign out" : "Sign in")}
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="widget-body" ref={body}>
          <div aria-live="polite" className="thread">
            {empty && (
              <BotRow>
                <p className="bubble theirs">{t("Hello")}{account && `, ${account.name}`} 👋 {t("Ask about a service in your own words, or start with a topic.")}</p>
                <div className="quick">
                  {quick.map((q) => <button key={q.text} className="chip" onClick={() => send(q.text)}>{q.label}</button>)}
                </div>
              </BotRow>
            )}
            {messages.map((m) => (
              <div key={m.id} className="exchange">
                <p className="bubble mine">{m.question}</p>
                <BotRow>
                  <div className="bubble theirs">
                    <p>{m.answer}</p>
                    {m.confidence && (
                      <p className={`confidence ${m.confidence}`} title={t(m.confidence === "high"
                        ? "The words and the meaning of your question both match this document."
                        : "Only the words or only the meaning matched. Please check the source.")}>
                        {t(m.confidence === "high" ? "Strong match" : "Possible match")}
                      </p>
                    )}
                    {m.sources.length > 0 && (
                      <div className="sources">
                        {m.sources.map((s, i) => (
                          <details key={i}>
                            <summary>{s.title}{s.page ? ` · ${t("page")} ${s.page}` : ""}</summary>
                            <p>{s.excerpt}</p>
                          </details>
                        ))}
                      </div>
                    )}
                    {m.kind !== "chat" && (
                      <div className="row actions">
                        <button aria-pressed={m.helpful === true} onClick={() => rate(m.id, true)}>👍 {t("Helpful")}</button>
                        <button aria-pressed={m.helpful === false} onClick={() => rate(m.id, false)}>👎 {t("Not helpful")}</button>
                        {(!m.answered || m.helpful === false) && (
                          <button onClick={() => setExpert({ question: m.question })}>{t("Ask an Expert")}</button>
                        )}
                      </div>
                    )}
                    {commenting === m.id && (
                      <form className="row comment" onSubmit={(e) => { e.preventDefault(); sendComment(m); }}>
                        <input aria-label={t("Add a comment (optional)")} placeholder={t("Add a comment (optional)")}
                          maxLength={1000} value={comment} onChange={(e) => setComment(e.target.value)} />
                        <button>{comment.trim() ? t("Send comment") : t("Skip")}</button>
                      </form>
                    )}
                    {m.commented && commenting !== m.id && <p className="note">{t("Thank you for your comment.")}</p>}
                  </div>
                </BotRow>
              </div>
            ))}
            {pending && (
              <div className="exchange">
                <p className="bubble mine">{pending}</p>
                <BotRow>
                  <p className="bubble theirs typing" role="status" aria-label={t("Looking for an answer")}><i /><i /><i /></p>
                </BotRow>
              </div>
            )}
          </div>
        </div>

        <form className="composer" onSubmit={(e) => { e.preventDefault(); send(question); }}>
          {error && <p role="alert">{error}</p>}
          <div className="row">
            <input aria-label={t("Your question")} placeholder={t("Type your question")} maxLength={1000}
              value={question} onChange={(e) => setQuestion(e.target.value)} />
            <button className="send" disabled={!!pending}>{t("Send")}</button>
          </div>
        </form>
      </div>

      <StatusCheck />
      {expert && <ExpertDialog initial={expert.question} ensureSession={ensureSession} close={() => setExpert(null)} />}
    </section>
  );
}

// One reply from the assistant: its name, avatar and the message(s) beside it.
function BotRow({ children }) {
  const t = useT();
  return (
    <div className="bot-row">
      <p className="bot-name">{t("MPOnline Assistant")}</p>
      <Avatar size={36} />
      <div className="bot-col">{children}</div>
    </div>
  );
}

function ExpertDialog({ initial, ensureSession, close }) {
  const t = useT();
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

  return (
    <dialog ref={dialog} onClose={close} aria-label={t("Ask an Expert")}>
      <h2>{t("Ask an Expert")}</h2>
      {reference ? (
        <>
          <p>{t("Sent. Keep this reference number to check the status.")}</p>
          <Reference value={reference} />
          <div className="row">
            <button className="primary" onClick={() => dialog.current.close()}>{t("Done")}</button>
          </div>
        </>
      ) : (
        <form onSubmit={submit}>
          <label>{t("Question")}<textarea required maxLength={2000} {...field("question")} /></label>
          <label>{t("Name (optional)")}<input maxLength={100} {...field("name")} /></label>
          <label>{t("Contact (optional)")}<input maxLength={200} {...field("contact")} /></label>
          <div className="row">
            <button className="primary" disabled={busy}>{t("Send to expert")}</button>
            <button type="button" onClick={() => dialog.current.close()}>{t("Cancel")}</button>
          </div>
        </form>
      )}
      {note && <p role="status">{note}</p>}
    </dialog>
  );
}
