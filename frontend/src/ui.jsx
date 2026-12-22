import { createContext, useContext, useState } from "react";

// Interface text only. Answers and documents stay in the language they were written in.
const HINDI = {
  "Student project, not an official MPOnline service.": "छात्र परियोजना, यह MPOnline की आधिकारिक सेवा नहीं है।",
  "Chat": "चैट", "Grievance": "शिकायत", "Sign in": "साइन इन", "Staff sign-in": "स्टाफ़ साइन इन",
  "Dark mode": "डार्क मोड", "Light mode": "लाइट मोड", "Larger text": "बड़े अक्षर", "Normal text": "सामान्य अक्षर",
  "Hello": "नमस्ते", "Ask about a service in your own words, or start with a topic.": "किसी सेवा के बारे में अपने शब्दों में पूछें, या कोई विषय चुनें।",
  "Certificates": "प्रमाण पत्र", "Examinations": "परीक्षाएँ", "Admissions": "प्रवेश", "Payments": "भुगतान", "Kiosk": "कियोस्क",
  "General": "सामान्य", "Other": "अन्य",
  "New chat": "नई चैट", "Helpful": "उपयोगी", "Not helpful": "उपयोगी नहीं", "Ask an Expert": "विशेषज्ञ से पूछें",
  "Type your question": "अपना प्रश्न लिखें", "Your question": "आपका प्रश्न", "Send": "भेजें", "page": "पृष्ठ",
  "Strong match": "मज़बूत मेल", "Possible match": "संभावित मेल",
  "The words and the meaning of your question both match this document.": "आपके प्रश्न के शब्द और अर्थ दोनों इस दस्तावेज़ से मेल खाते हैं।",
  "Only the words or only the meaning matched. Please check the source.": "केवल शब्द या केवल अर्थ मेल खाया। कृपया स्रोत जाँच लें।",
  "Add a comment (optional)": "टिप्पणी जोड़ें (वैकल्पिक)", "Send comment": "टिप्पणी भेजें", "Skip": "छोड़ें",
  "Thank you for your comment.": "आपकी टिप्पणी के लिए धन्यवाद।",
  "MPOnline Assistant": "MPOnline सहायक", "Online now": "अभी ऑनलाइन",
  "Sign in to save your chats and track your grievances.": "अपनी चैट सहेजने और शिकायतों की स्थिति देखने के लिए साइन इन करें।", "Continue as guest": "अतिथि के रूप में जारी रखें",
  "Menu": "मेन्यू", "Sign out": "साइन आउट", "Staff": "स्टाफ",
  "Looking for an answer": "उत्तर खोजा जा रहा है",
  "Question": "प्रश्न", "Name (optional)": "नाम (वैकल्पिक)", "Contact (optional)": "संपर्क (वैकल्पिक)",
  "Send to expert": "विशेषज्ञ को भेजें", "Cancel": "रद्द करें", "Done": "हो गया",
  "Sent. Keep this reference number to check the status.": "भेज दिया गया। स्थिति जानने के लिए यह संदर्भ संख्या रखें।",
  "Copy": "कॉपी करें", "Copied": "कॉपी हो गया", "Select and copy it": "चुनकर कॉपी करें",
  "Register a grievance": "शिकायत दर्ज करें", "Category": "श्रेणी", "What happened?": "क्या हुआ?",
  "Service location": "सेवा का स्थान", "Submit": "जमा करें",
  "Registered. Keep this ticket number to check the status.": "दर्ज हो गई। स्थिति जानने के लिए यह टिकट संख्या रखें।",
  "Check a grievance or expert request": "शिकायत या विशेषज्ञ अनुरोध की स्थिति देखें", "Reference number": "संदर्भ संख्या", "Check": "देखें",
  "open": "खुला", "in progress": "प्रगति पर", "resolved": "हल हो गया", "rejected": "अस्वीकृत", "closed": "बंद",
  "Create an account": "खाता बनाएँ", "Create account": "खाता बनाएँ", "Name": "नाम", "Email": "ईमेल",
  "Password (8 characters or more)": "पासवर्ड (कम से कम 8 अक्षर)", "I have an account": "मेरा खाता है",
  "New here? Create one": "नए हैं? खाता बनाएँ", "Sign out": "साइन आउट", "Signed in as": "साइन इन:",
  "Your chats and grievances are saved to this account.": "आपकी चैट और शिकायतें इस खाते में सहेजी जाती हैं।",
};

const Language = createContext("en");
export const LanguageProvider = Language.Provider;

export function useT() {
  const language = useContext(Language);
  return (text) => (language === "hi" ? HINDI[text] ?? text : text);
}

export function CopyButton({ text }) {
  const t = useT();
  const [label, setLabel] = useState("Copy");

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setLabel("Copied");
    } catch {
      setLabel("Select and copy it");
    }
  }

  return <button type="button" onClick={copy}>{t(label)}</button>;
}

export function Reference({ value }) {
  return (
    <div className="row center">
      <span className="reference">{value}</span>
      <CopyButton text={value} />
    </div>
  );
}

export function Timeline({ status }) {
  const t = useT();
  const last = status === "rejected" ? "rejected" : status === "closed" ? "closed" : "resolved";
  const steps = ["open", "in progress", last];
  const now = steps.indexOf(status.replace("_", " "));
  return (
    <ol className="timeline">
      {steps.map((step, i) => (
        <li key={step} className={i <= now ? "reached" : ""} aria-current={i === now ? "step" : undefined}>{t(step)}</li>
      ))}
    </ol>
  );
}

// A small friendly robot, drawn here so there is no image file to load.
export function Avatar({ size = 40, ring = false }) {
  return (
    <svg className={ring ? "avatar ring" : "avatar"} width={size} height={size} viewBox="0 0 48 48" role="img" aria-label="">
      <circle cx="24" cy="24" r="24" fill="#ece0f6" />
      <line x1="24" y1="8" x2="24" y2="13" stroke="#4b2a82" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="24" cy="7.5" r="2.4" fill="#4b2a82" />
      <rect x="9" y="13" width="30" height="21" rx="9" fill="#4b2a82" />
      <rect x="13.5" y="19" width="21" height="9" rx="4.5" fill="#fff" />
      <circle cx="19.5" cy="23.5" r="2.4" fill="#4b2a82" />
      <circle cx="28.5" cy="23.5" r="2.4" fill="#4b2a82" />
      <path d="M15 40c2-3 5-4 9-4s7 1 9 4" fill="#4b2a82" />
    </svg>
  );
}
