# AI-Powered FAQ Chatbot (RAG) for MPOnline Services

Business requirements for an AI-powered FAQ chatbot that answers citizen questions using approved MPOnline service documents, cites source passages, and escalates unanswered or sensitive questions.

## Project documents

- [Business Requirements Document (Markdown)](AI_Powered_FAQ_Chatbot_RAG_BRD.md)
- [Business Requirements Document (Word)](AI_Powered_FAQ_Chatbot_RAG_BRD.docx)

The brief describes the proposed scope and a five-week plan. This repository now contains a first working version covering part of it.

## What works

- Upload PDF, DOCX, TXT or MD documents as drafts, preview them, publish and retire them.
- Ask questions; only published documents are searched, and answers list their source.
- A "can't answer confidently" reply when no passage covers the question.
- Ask an Expert with a reference number, status check, and an admin reply screen.
- Helpful / Not helpful feedback, a basic per-address rate limit, and refusal of OTP or password sharing.

## Not built yet

OCR for scanned PDFs, vector embeddings (search is keyword based, so a question worded very differently from the document may get no answer), user accounts with JWT and roles (the admin screen uses one shared token), multi-turn context, grievances, analytics, the review stage, audit logs and PostgreSQL testing.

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

## AI answers (optional)

Set `LLM_API_KEY` and `LLM_MODEL` (any OpenAI-compatible API, see `LLM_BASE_URL`) in `.env`. Without them the app quotes sentences from the best matching passage. With them, questions and matching passages are sent to that provider.

## Deploy on Render

`render.yaml` describes one web service that builds the chat page and serves it with the API. In Render choose **New > Blueprint** and pick this repository. Then open the service's **Environment** tab and copy the generated `ADMIN_TOKEN` to use the Admin screen.

On the free plan the service sleeps when idle, and the SQLite database (including uploaded documents) is erased on each restart or deploy. Use a PostgreSQL `DATABASE_URL` to keep data.

## Tests

```powershell
cd backend
& $HOME\faq-venv\Scripts\python.exe -m pytest
```
