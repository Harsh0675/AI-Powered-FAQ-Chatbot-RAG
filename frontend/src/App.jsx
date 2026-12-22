import { useEffect, useState } from "react";
import Account, { LoginPage } from "./Account.jsx";
import { api, auth } from "./api.js";
import Chat from "./Chat.jsx";
import Grievance from "./Grievance.jsx";
import Staff from "./Staff.jsx";
import { LanguageProvider, useT } from "./ui.jsx";

// A setting remembered in this browser.
function useSetting(key, initial) {
  const [value, setValue] = useState(() => localStorage.getItem(key) ?? initial);
  useEffect(() => { localStorage.setItem(key, value); }, [value]);
  return [value, setValue];
}

export default function App() {
  const [language, setLanguage] = useSetting("faq-language", "en");
  const [theme, setTheme] = useSetting("faq-theme", window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  const [size, setSize] = useSetting("faq-size", "normal");

  useEffect(() => {
    Object.assign(document.documentElement.dataset, { theme, size });
    document.documentElement.lang = language;
  }, [theme, size, language]);

  return (
    <LanguageProvider value={language}>
      <Shell toggles={{
        language, theme, size,
        language_: () => setLanguage(language === "en" ? "hi" : "en"),
        theme_: () => setTheme(theme === "light" ? "dark" : "light"),
        size_: () => setSize(size === "normal" ? "large" : "normal"),
      }} />
    </LanguageProvider>
  );
}

function Shell({ toggles }) {
  const t = useT();
  const [tab, setTab] = useState("chat");
  const [account, setAccount] = useState(auth.get);
  const [config, setConfig] = useState({ categories: [], suggestions: [] });
  const [guest, setGuest] = useState(() => sessionStorage.getItem("faq-guest") === "1");

  useEffect(() => {
    api("/config").then(setConfig).catch(() => auth.set(null));
  }, [tab]);

  function signIn(next) {
    auth.set(next);
    setAccount(next);
    if (!next) leaveGuest();
    else setTab("chat");
  }

  function leaveGuest() {
    sessionStorage.removeItem("faq-guest");
    setGuest(false);
  }

  function continueAsGuest() {
    sessionStorage.setItem("faq-guest", "1");
    setGuest(true);
    setTab("chat");
  }

  const prefs = (
    <div className="row prefs">
      <button onClick={toggles.language_}>{toggles.language === "en" ? "हिन्दी" : "English"}</button>
      <button onClick={toggles.theme_}>{t(toggles.theme === "light" ? "Dark mode" : "Light mode")}</button>
      <button onClick={toggles.size_}>{t(toggles.size === "normal" ? "Larger text" : "Normal text")}</button>
    </div>
  );
  const staffLink = <footer><button className="link" onClick={() => setTab("staff")}>{t("Staff sign-in")}</button></footer>;

  // The login page comes first. Guests may skip it; staff use their own sign-in.
  if (!account && !guest && tab !== "staff") {
    return (
      <main>
        <header>{prefs}</header>
        <LoginPage signIn={signIn} continueAsGuest={continueAsGuest} />
        {staffLink}
      </main>
    );
  }

  const tabs = [["chat", t("Chat")], ["grievance", t("Grievance")], ["account", account ? account.name : t("Sign in")]];
  return (
    <main className={tab === "staff" ? "wide" : ""}>
      <header>
        {prefs}
        <h1>MPOnline FAQ Assistant</h1>
        <p>{t("Student project, not an official MPOnline service.")}</p>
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
      {staffLink}
    </main>
  );
}
