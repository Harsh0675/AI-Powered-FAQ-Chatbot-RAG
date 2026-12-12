import { useState } from "react";
import Admin from "./Admin.jsx";
import Chat from "./Chat.jsx";

export default function App() {
  const [tab, setTab] = useState("chat");
  return (
    <main>
      <header>
        <h1>MPOnline FAQ Assistant</h1>
        <p>Student project, not an official MPOnline service.</p>
        <nav>
          {[["chat", "Ask a question"], ["admin", "Admin"]].map(([key, label]) => (
            <button key={key} aria-current={tab === key} onClick={() => setTab(key)}>{label}</button>
          ))}
        </nav>
      </header>
      <div hidden={tab !== "chat"}><Chat /></div>
      {tab === "admin" && <Admin />}
    </main>
  );
}
