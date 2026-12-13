import { useEffect, useState } from "react";
import Account from "./Account.jsx";
import { api, auth } from "./api.js";
import Chat from "./Chat.jsx";
import Grievance from "./Grievance.jsx";
import Staff from "./Staff.jsx";

export default function App() {
  const [tab, setTab] = useState("chat");
  const [account, setAccount] = useState(auth.get);
  const [config, setConfig] = useState({ categories: [], suggestions: [] });

  useEffect(() => {
    api("/config").then(setConfig).catch(() => auth.set(null));
  }, [tab]);

  function signIn(next) {
    auth.set(next);
    setAccount(next);
  }

  const tabs = [["chat", "Chat"], ["grievance", "Grievance"], ["account", account ? account.name : "Sign in"], ["staff", "Staff"]];
  return (
    <main>
      <header>
        <h1>MPOnline FAQ Assistant</h1>
        <p>Student project, not an official MPOnline service.</p>
        <nav>
          {tabs.map(([key, label]) => (
            <button key={key} aria-current={tab === key} onClick={() => setTab(key)}>{label}</button>
          ))}
        </nav>
      </header>
      <div hidden={tab !== "chat"}><Chat key={account?.token ?? "guest"} account={account} config={config} /></div>
      {tab === "grievance" && <Grievance account={account} categories={config.categories} />}
      {tab === "account" && <Account account={account} signIn={signIn} />}
      {tab === "staff" && <Staff key={account?.token ?? "guest"} account={account} categories={config.categories} />}
    </main>
  );
}
