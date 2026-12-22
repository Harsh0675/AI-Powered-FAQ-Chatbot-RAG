# AI-Powered FAQ Chatbot (RAG) for MPOnline Services

[![CI](https://github.com/Harsh0675/AI-Powered-FAQ-Chatbot-RAG/actions/workflows/ci.yml/badge.svg)](https://github.com/Harsh0675/AI-Powered-FAQ-Chatbot-RAG/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![React 19](https://img.shields.io/badge/react-19-61dafb)
![Tests](https://img.shields.io/badge/tests-34%20passing-brightgreen)

A chatbot that answers citizens' questions about MPOnline services **only from approved documents**, shows the **source** of every answer and how **confident** it is, understands **English and Hindi**, and hands anything it cannot answer to a human expert.

> Student project built for an MPOnline internship. It is not an official MPOnline service, and the sample documents contain invented details.

**Live demo:** https://mponline-faq-chatbot.onrender.com (free hosting: the first page load after a quiet period can take about a minute).

![The chat widget answering a Hindi question from English documents, with the source and helpful buttons](docs/chat-screenshot.jpg)

## At a glance

| | |
|---|---|
| **Live demo** | https://mponline-faq-chatbot.onrender.com |
| **What it does** | Answers only from approved documents, shows the source and a confidence badge, hands unanswered questions to an expert |
| **How** | RAG: keyword search (BM25) + meaning search (embeddings), merged by Reciprocal Rank Fusion; a language model (Google Gemini) writes the answer from the passages |
| **Languages** | English and Hindi (question and interface) |
| **Measured** | 47% → 79% correct on 19 held-out questions; right document found 31% → 85% |
| **Stack** | FastAPI, SQLAlchemy, React 19, Vite, SQLite or PostgreSQL |
| **Quality** | 34 automated tests, GitHub Actions CI |

### Try these questions

| Ask | Shows |
|---|---|
| *What is the application fee for a domicile certificate?* | Quoted answer with its source (works on the live site) |
| *Tell me about certificates* (or click the **Certificates** tile) | A broad topic quotes every matching document |
| *I typed my name wrong on the exam form, how do I fix it?* | A reworded question still finds the right document |
| *पैसे कट गए लेकिन रसीद नहीं मिली, क्या करें?* | A Hindi question answered from English documents |
| *How do I renew my passport?* | Not in the documents, so it says so and offers **Ask an Expert** |

## Contents

1. [The problem and the idea](#1-the-problem-and-the-idea)
2. [Features](#2-features)
3. [What makes this version advanced](#3-what-makes-this-version-advanced)
4. [How an answer is produced (RAG)](#4-how-an-answer-is-produced-rag)
5. [Architecture and tech stack](#5-architecture-and-tech-stack)
6. [Evaluation results](#6-evaluation-results)
7. [Run it locally](#7-run-it-locally)
8. [Settings](#8-settings)
9. [Tests](#9-tests)
10. [Deploy on Render](#10-deploy-on-render)
11. [Security and privacy](#11-security-and-privacy)
12. [Project structure](#12-project-structure)
13. [Limitations and future work](#13-limitations-and-future-work)

Also in this repository: the [Business Requirements Document](AI_Powered_FAQ_Chatbot_RAG_BRD.md) ([Word version](AI_Powered_FAQ_Chatbot_RAG_BRD.docx); the [full detailed requirements](docs/BRD_detailed_reference.md) are kept too), the [evaluation results](evaluation/RESULTS.md), [BRD requirement-by-requirement check](docs/BRD_TRACEABILITY.md), [viva questions with answers](docs/VIVA_QA.md) and the [viva presentation](docs/AI_FAQ_Chatbot_Viva.pptx).

---

## 1. The problem and the idea

Support staff answer the same questions about fees, documents and deadlines again and again, and citizens cannot easily search long rulebooks.

A plain chatbot built on a language model can sound confident while inventing a fee or a deadline, which is unacceptable for government services. This project uses **RAG (Retrieval-Augmented Generation)**: the bot first *retrieves* the relevant passages from approved documents, then answers *from those passages only*. Every answer shows where it came from. If nothing relevant is found, it says so and offers an expert instead of guessing.

## 2. Features

**For citizens**
- A login page that opens first (sign in, create an account, or continue as a guest; staff use their own sign-in), then a chat-widget screen (purple header, assistant avatar, quick-reply buttons) with source-cited answers, suggested questions, follow-up questions ("what is *its* fee?"), and feedback (helpful or not, with an optional comment).
- English and Hindi: ask in either language; the interface also switches to Hindi, with dark mode and larger text.
- A **Strong match / Possible match** badge on each answer. A broad topic such as "certificates" quotes every matching document, each with its own source.
- *Ask an Expert* and *Grievance* forms, each giving a reference number that can be tracked.
- Optional account: saved chat history and a list of your grievances.

**For staff** (roles: user, expert, officer, admin)
- Upload PDF, DOCX, TXT, MD or scanned images; review, publish and retire documents. A new version replaces the old one.
- Queues for expert requests and grievances, flagged (unhelpful) answers, analytics (by date range, category and week) with CSV export, and an audit log.

## 3. What makes this version advanced

| Upgrade | What it does | Where |
|---|---|---|
| **Hybrid search** | Combines keyword search (BM25) with *meaning* search (vector similarity). A reworded question or a Hindi question still finds the right English passage. | `backend/app/search.py` |
| **Free local embeddings** | A small multilingual model runs on your computer, so meaning search works with no paid AI key. If it is not installed, the app falls back to keywords. | `backend/app/embeddings.py` |
| **Reciprocal Rank Fusion** | Merges the two rankings fairly: a passage that both searches like rises to the top. | `search.retrieve` |
| **Confidence badge** | "Strong match" when keywords and meaning agree, "Possible match" when only one does. | `search.retrieve`, `Chat.jsx` |
| **Language model answers** | Google Gemini (any OpenAI-compatible API) writes a short answer from the retrieved passages only, and rewords a vague question into search keywords when the first search finds nothing. | `backend/app/llm.py`, `answer.py` |
| **Smarter quoted answers** | Without an AI key, the bot quotes the best sentences. Rare words (like *fee*) now count more than words repeated in every sentence (like the topic). | `answer.extractive_answer` |
| **Automatic indexing** | Documents uploaded before the model existed get their vectors when the server starts. | `ingest.index_missing` |
| **Measured accuracy** | A repeatable evaluation compares keyword-only and hybrid search on held-out questions. | `evaluation/` |

## 4. How an answer is produced (RAG)

```mermaid
flowchart TD
    Q[Question] --> S{Asks for or shares a secret,<br>or small talk?}
    S -- yes --> C[Fixed reply]
    S -- no --> F[Add the earlier topic<br>if it is a follow-up]
    F --> K[Keyword search<br>BM25 ranking]
    F --> V[Meaning search<br>embedding + cosine similarity]
    K --> M[Reciprocal Rank Fusion<br>merge the two rankings]
    V --> M
    M -- nothing relevant --> W[Model rewords the question<br>into keywords, search again]
    W -- still nothing --> E[No answer: offer Ask an Expert]
    W -- found --> A
    M -- passages found --> A{AI key set?}
    A -- no --> X[Quote the best sentences<br>with their source]
    A -- yes --> L[Model writes an answer<br>from those passages only]
    L -- not covered --> E
    X --> R[Answer + source + confidence]
    L --> R
```

In words:

1. **Ingest:** a document is read (OCR for scans), split into overlapping chunks of about 120 words, and each chunk is turned into a vector (a list of numbers that captures its meaning).
2. **Retrieve:** the question is searched two ways. *BM25* rewards shared rare words. *Cosine similarity* between the question vector and each chunk vector rewards shared meaning, even in another language.
3. **Fuse:** Reciprocal Rank Fusion gives each passage `1 / (60 + position)` from each list and adds them up.
4. **Answer:** only the top passages are used. With an AI key, the model must reply `NO_ANSWER` if they do not cover the question; without one, the best sentences are quoted.
5. **Safety:** only *published* documents are searched. OTP, password or card details are refused and not stored.

## 5. Architecture and tech stack

```mermaid
flowchart LR
    U[Browser<br>React + Vite] -- REST / JSON --> A[FastAPI backend]
    A --> D[(SQLite or PostgreSQL<br>via SQLAlchemy)]
    A --> E[Local embedding model<br>fastembed, optional]
    A --> P[Google Gemini via an<br>OpenAI-compatible API<br>answers, keyword rewording, scan reading]
```

The tables (from `backend/app/models.py`):

```mermaid
erDiagram
    USERS ||--o{ CHAT_SESSIONS : starts
    USERS ||--o{ GRIEVANCES : files
    USERS ||--o{ ESCALATIONS : asks
    DOCUMENTS ||--o{ CHUNKS : "split into"
    CHAT_SESSIONS ||--o{ MESSAGES : contains
    CHAT_SESSIONS ||--o{ ESCALATIONS : "context of"
    USERS { int id string name string email string password_hash string role }
    DOCUMENTS { int id string title string category int version string status string uploaded_by }
    CHUNKS { int id int document_id int page text text json embedding }
    CHAT_SESSIONS { string id int user_id }
    MESSAGES { int id string session_id text question text answer bool answered json sources bool helpful text comment }
    ESCALATIONS { int id string reference text question json context string status string assignee text response }
    GRIEVANCES { int id string ticket string category text description string location string status json history }
    AUDIT_LOG { int id string actor string action string target }
```

| Part | Technology | Why |
|---|---|---|
| Backend | Python 3.13, FastAPI | Fast to build, automatic validation, easy tests |
| Database | SQLAlchemy with SQLite (local) or PostgreSQL (hosted) | The same code runs in both |
| Search | Own BM25 plus cosine similarity over stored vectors | Small, transparent and explainable |
| Language model | Google Gemini through an OpenAI-compatible API | Writes the answer from the passages; can be swapped by changing three settings |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` via `fastembed` (optional) | Free, runs on CPU, supports Hindi |
| Documents | `pypdf`, `python-docx` (and a vision model for scans) | PDF, Word and scanned pages |
| Sign-in | JWT tokens, `scrypt` password hashing | Standard and secure |
| Frontend | React 19, Vite | Small, fast single-page app |
| Delivery | GitHub Actions CI, Render | Tests and build on every push; one-service deploy |

## 6. Evaluation results

`python evaluation/evaluate.py` publishes six invented sample documents and asks 37 questions through the real API: plain, reworded, Hindi, and out-of-scope. Half are used to choose the similarity setting (`SIMILARITY_THRESHOLD`, 0.40); the other half are held back and scored.

| Measure (held-out test questions) | Keyword search only | Hybrid search |
|---|---|---|
| Right document found | 4/13 (31%) | **11/13 (85%)** |
| Correct answer, same words | 3/4 (75%) | 4/4 (100%) |
| Correct answer, reworded | 0/6 (0%) | 3/6 (50%) |
| Correct answer, Hindi | 0/3 (0%) | 2/3 (67%) |
| Correctly refused, out of scope | 6/6 (100%) | 6/6 (100%) |
| **Overall correct behaviour** | **9/19 (47%)** | **15/19 (79%)** |
| Slowest response | 0.13 s | 0.22 s |

How to read this honestly:
- The test set is small (19 questions) and the documents are short, so treat it as a demonstration of the method, not a guarantee for real MPOnline documents.
- While reading the first test run, a real bug in sentence selection was found and fixed (and a regression test added). Test results before and after: 14/19 and 15/19. The threshold was chosen on the dev half only.
- The requirements document sets a target of at least 90% answered questions and 85% relevant retrieval. Retrieval reached 85% here; overall answer correctness (79%) is below 90%, and the four remaining misses are listed in [evaluation/RESULTS.md](evaluation/RESULTS.md).
- These scores were measured with the local embedding model and no language model, so they are repeatable. The live site uses keyword search plus Gemini instead, and was checked by hand on sample questions, not scored.

## 7. Run it locally

Needs Python 3.13 and Node.js. Commands are for Windows PowerShell, from the repository root. Keep the virtual environment on a short path to avoid "filename too long" errors.

```powershell
git clone https://github.com/Harsh0675/AI-Powered-FAQ-Chatbot-RAG.git
cd AI-Powered-FAQ-Chatbot-RAG
python -m venv $HOME\faq-venv
& $HOME\faq-venv\Scripts\python.exe -m pip install -r backend\requirements-ai.txt
Copy-Item .env.example .env
# Edit .env: set ADMIN_TOKEN, and set SEED_SAMPLES=true to publish the sample documents automatically
& $HOME\faq-venv\Scripts\python.exe backend\run.py
```

`requirements-ai.txt` adds the local meaning-search model (about 220 MB, downloaded the first time it is used). Use `requirements.txt` instead for keyword search only.

In a second terminal, for development with live reload:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Or run `npm run build` once in `frontend` and open http://localhost:8000, where the API also serves the built page. This route was checked from a fresh clone of this repository.

With `SEED_SAMPLES=true` the six sample documents are already published on first start. Otherwise open `http://localhost:8000/#staff` (the staff screen has no link on the public pages), enter your `ADMIN_TOKEN`, upload the files in `evaluation/documents/`, and publish them. Press Ctrl+C in the terminal to stop the server. Ask, for example: *"I typed my name wrong on the exam form, how do I fix it?"* or *"पैसे कट गए लेकिन रसीद नहीं मिली, क्या करें?"*

## 8. Settings

| Variable | Purpose |
|---|---|
| `ADMIN_TOKEN` | Server owner's key for the Staff screen. Use it to give the first account the admin role. |
| `DATABASE_URL` | PostgreSQL URL. Without it, a local SQLite file is used. |
| `JWT_SECRET` | Long random value that keeps people signed in across restarts. |
| `LOCAL_EMBEDDING_MODEL` | Model for free meaning search. Default is the multilingual MiniLM model. Set to `off` for keywords only. |
| `SIMILARITY_THRESHOLD` | How close in meaning a passage must be (0 to 1). Default 0.40, chosen on the evaluation's dev questions. |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | Optional: written answers and scan reading from any OpenAI-compatible API (the model must accept images for scans). |
| `LLM_EMBEDDING_MODEL` | Optional: use the API's embeddings instead of the local model. |
| `SEED_SAMPLES` | `true` publishes the six invented sample documents when the database has no documents. For demos only. |
| `CORS_ORIGINS`, `RATE_LIMIT_PER_MINUTE` | Allowed browser origins and per-address request limit. |

With an AI key set, questions, matching passages, document text and scanned pages are sent to that provider. The local model sends nothing anywhere.

## 9. Tests

```powershell
cd backend
& $HOME\faq-venv\Scripts\python.exe -m pytest
```

34 tests cover the answer flow, publishing rules, sign-in and roles, privacy of chat history, rate limiting, uploads, analytics, grievances, and the hybrid search (with a fake embedding model so no download is needed). GitHub Actions runs them and builds the frontend on every push.

To repeat the evaluation: `python evaluation/evaluate.py` (add `--tune` to compare thresholds on the dev questions).

## 10. Deploy on Render

`render.yaml` describes one web service that builds the chat page and serves it with the API, plus a PostgreSQL database. Set the variables above under the service's **Environment** tab. Without a PostgreSQL `DATABASE_URL`, everything stored is erased on each restart or deploy.

The deployment installs `requirements.txt` only, because the free plan does not have enough memory for the local model. The live site therefore uses keyword search plus the language model (set `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` for any OpenAI-compatible API such as Gemini). Use `requirements-ai.txt` on a plan with at least 1 GB of memory to get full hybrid search.

`render.yaml` sets `SEED_SAMPLES=true`, so the six sample documents are published automatically when the database is empty. Remove that setting before using real documents.

## 11. Security and privacy

- Passwords are hashed with `scrypt`; sign-ins use signed JWT tokens that expire after 12 hours.
- Roles limit what staff can do; the server's `ADMIN_TOKEN` is compared in constant time.
- Rate limits on every public action, and a stricter limit on sign-in attempts.
- Questions containing OTPs, passwords or card numbers are refused and never stored.
- Analytics exports contain counts only, with no question text or personal details, and are protected against spreadsheet formula injection.
- Retrieved passages are treated as data: the model is told to ignore instructions written inside them.
- Every document and account change is written to an audit log.

## 12. Project structure

```
backend/
  app/
    main.py          app setup, serves the built frontend
    api/public.py    chat, accounts, grievances, status lookup
    api/staff.py     documents, queues, analytics, users, audit log
    search.py        BM25, cosine similarity, Reciprocal Rank Fusion
    embeddings.py    local or API embeddings
    answer.py        small talk, safety check, quoted or model-written answer
    ingest.py        reading documents, chunking, indexing
    llm.py           optional OpenAI-compatible API calls
    models.py        database tables
  tests/             34 automated tests
frontend/src/        React screens: Chat, Grievance, Account, Staff
evaluation/          sample documents, questions, evaluate.py, RESULTS.md
docs/                screenshot and viva questions
```

## 13. Limitations and future work

- **Small evaluation:** 37 questions on invented documents. Next step: test with real approved documents and many more questions.
- **Chunking:** fixed-size word chunks. Splitting by headings and sentences would keep rules together.
- **Search speed:** all published vectors are compared on each question, which is fine for hundreds of documents. A vector database (such as pgvector) would scale further.
- **Reranking:** a cross-encoder could reorder the top results to fix reworded misses.
- **Not built yet:** grievance attachments, email or SMS updates, malware scanning of uploads, password reset, database migrations and backups, and load testing from the requirements document.
