# AI-Powered FAQ Chatbot (RAG) for MPOnline Services

Business requirements for an AI-powered FAQ chatbot that answers citizen questions using approved MPOnline service documents, cites source passages, and escalates unanswered or sensitive questions.

## Project documents

- [Business Requirements Document (Markdown)](AI_Powered_FAQ_Chatbot_RAG_BRD.md)
- [Business Requirements Document (Word)](AI_Powered_FAQ_Chatbot_RAG_BRD.docx)

The brief describes the proposed scope and a five-week plan. This repository now contains a first working version covering part of it.

## What works

- **Chat:** source-cited answers from published documents, greetings, follow-up questions, suggested questions, feedback, saved history when signed in, and a refusal for OTP or password sharing.
- **Documents:** PDF, DOCX, TXT, MD and images; draft, review, publish and retire; a new version replaces the old one.
- **Help:** Ask an Expert and grievance registration, both trackable by reference number.
- **Staff:** accounts with user, expert, officer and admin roles; request and grievance queues; analytics with CSV export; audit log.
- **With an AI key:** written answers in the question's language, meaning-based search, and reading of scanned pages.

## How an answer is produced

```mermaid
flowchart LR
    Q[Question] --> S{Asks for or shares<br>a secret, or small talk?}
    S -- yes --> C[Fixed reply]
    S -- no --> R[Search published passages<br>keywords, plus meaning if enabled]
    R -- nothing relevant --> E[No answer: Ask an Expert]
    R -- matches --> K{AI key set?}
    K -- no --> X[Quote the best sentences<br>with their source]
    K -- yes --> M[Model writes an answer<br>from those passages only]
    M -- not covered --> E
```

The API is FastAPI with SQLAlchemy (SQLite or PostgreSQL), and the chat page is React built with Vite.

## Not built yet

Grievance attachments, email or SMS updates, malware scanning of uploads, password reset, database migrations and backups, and the accuracy and load testing in the requirements document.

## Run it locally

Needs Python 3.13 and Node.js. Commands are for Windows PowerShell, from the repository root. On Windows, keep the virtual environment on a short path to avoid "filename too long" errors.

```powershell
python -m venv $HOME\faq-venv
& $HOME\faq-venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
# Edit .env and set ADMIN_TOKEN
& $HOME\faq-venv\Scripts\python.exe backend\run.py
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. To try it, go to **Admin**, sign in with your token, upload `sample_docs/sample-domicile-certificate.txt` (invented test content, not official rules) and publish it. The database file is created where you start the backend.

## Settings

| Variable | Purpose |
|---|---|
| `ADMIN_TOKEN` | Server owner's key for the Staff screen. Use it to give the first account the admin role. |
| `DATABASE_URL` | PostgreSQL URL. Without it, a local SQLite file is used. |
| `JWT_SECRET` | Long random value that keeps people signed in across restarts. |
| `LLM_API_KEY`, `LLM_MODEL` | Turn on written answers and scan reading (any OpenAI-compatible API; the model must accept images for scans). |
| `LLM_BASE_URL` | The provider's API address. |
| `LLM_EMBEDDING_MODEL` | Turns on meaning-based search for documents uploaded afterwards. |

With an AI key set, questions, matching passages, document text and scanned pages are sent to that provider.

## Deploy on Render

`render.yaml` describes one web service that builds the chat page and serves it with the API. Set the variables above under the service's **Environment** tab. Without a PostgreSQL `DATABASE_URL`, everything stored is erased on each restart or deploy.

## Tests

```powershell
cd backend
& $HOME\faq-venv\Scripts\python.exe -m pytest
```
