# Business Requirements Document

## FAQ Chatbot for MPOnline Services

| Item | Detail |
|---|---|
| Project | AI-powered FAQ chatbot (RAG) for MPOnline services |
| Prepared by | Harsh Nagar |
| Prepared for | MPOnline Internship Program |
| Version | 2.0 |
| Live demo | https://mponline-faq-chatbot.onrender.com |
| Code | https://github.com/Harsh0675/AI-Powered-FAQ-Chatbot-RAG |

## 1. What this project is

Citizens often ask the same questions about MPOnline services: which documents are needed for a certificate, what a fee is, what to do when a payment fails. The answers are written in rulebooks that are hard to search. This project is a chatbot that reads those rulebooks and answers in simple words, and it always shows which document the answer came from.

If the documents do not contain the answer, the bot says so and offers to send the question to an expert. It does not guess.

## 2. The problem it solves

- Support staff answer the same questions again and again.
- Citizens cannot easily find the right rule in a long document.
- Answers from different people can be different, and nobody can check where they came from.
- There is no simple way to know which questions are being asked and which are not answered.

## 3. Goals

1. Answer questions from approved documents only, with the source shown.
2. Say "I don't know" and escalate to an expert instead of making up an answer.
3. Let staff upload and publish documents without any coding.
4. Let citizens register a grievance and track it.
5. Show staff simple reports: popular questions, unanswered questions, feedback.

## 4. Who uses it

These are the five roles that exist in the app. The role decides which screens a person can open.

| Role in the app | What they can do |
|---|---|
| Guest | Ask questions, give feedback, ask an expert, register a grievance. Chats are not linked to an account, so there is no saved history. |
| User (registered) | Everything a guest can do, plus saved chat history and a list of their own grievances. |
| Expert | Sees the questions the chatbot passed on and writes the reply. |
| Officer | Sees grievances and updates their status. |
| Admin | Uploads and publishes documents, manages users, sees analytics and the audit log. |

## 5. What it does

### For citizens

- Chat window that works on phone and computer, in English and Hindi, with dark mode and larger text.
- Answers with the document name (and the page for PDFs), and a "Strong match" or "Possible match" label.
- Thumbs up or down on every answer, with an optional comment.
- "Ask an Expert" when the answer is missing or not helpful.
- Grievance form with a ticket number and a progress tracker.

### For staff

- Upload PDF, Word, text or scanned files; preview, then publish or retire them. Old versions are kept.
- Queue of expert requests and grievances, with status updates.
- Analytics by week and by category, which can be downloaded as CSV (no personal text).
- Audit log of who changed what.

## 6. What it does not do

- It does not give legal advice or decide if someone is eligible.
- It does not take payments or verify official documents.
- It does not close a grievance without a person reviewing it.
- No phone or SMS support and no mobile app (the website works on mobile).

## 7. How it works (RAG in five steps)

1. Staff upload a document. The system splits it into small passages and keeps the page number.
2. A citizen asks a question.
3. The system searches the passages two ways: by exact words (BM25) and by meaning (embeddings), and merges the two lists.
4. The best passages are sent to the language model, which writes a short answer using only those passages.
5. The answer is shown with its sources. If nothing relevant is found, the bot says it cannot answer.

Why two searches: keyword search is precise but misses reworded questions; meaning search handles rewording and Hindi but can match the wrong thing. Using both gave better results than either one (see section 9).

## 8. Technology used

| Part | Technology | Why |
|---|---|---|
| Backend | Python 3.13, FastAPI | Fast to build, clear API, automatic validation |
| Database | PostgreSQL (SQLite for local), SQLAlchemy | Stores users, documents, chats, grievances |
| Frontend | React 19, Vite | Chat widget, login page, staff screens |
| Search | BM25 + embeddings, merged by Reciprocal Rank Fusion | Finds the right passage even when the wording differs |
| Embeddings | Local multilingual MiniLM model (optional; not on the free live site) | Meaning search, including Hindi, without a paid service |
| Language model | Google Gemini via an OpenAI-compatible API | Writes the answer from the passages; can be swapped for another model |
| Documents | pypdf, python-docx, a vision model for scans | Read PDF, Word, text and scanned pages |
| Security | JWT sign-in, scrypt password hashing, roles, rate limit | Only the right people reach staff screens |
| Testing | pytest (34 tests), GitHub Actions | Tests run on every push |
| Hosting | Render (web service + PostgreSQL) | Live site, deploys automatically from GitHub |

## 9. Targets and results

I tested with six invented sample documents and 19 questions that were not used while building (reworded, Hindi and out-of-scope questions included). The scores were measured without the language model.

| Measure | Target | Result | Status |
|---|---|---|---|
| Right document found | 85% or more | 85% (11 of 13) | Met |
| Questions handled correctly overall | 90% or more | 79% (15 of 19) | Not yet |
| Out-of-scope questions refused | All | 6 of 6 | Met |
| Every answer shows its source | 100% | Yes | Met |
| Automated tests | Pass | 34 of 34 | Met |
| Live demo available | Yes | Deployed on Render | Met |

The main gap is reworded and Hindi questions. Keyword-only search got 47% overall; adding meaning search raised it to 79%. A line-by-line check against the original long BRD is in docs/BRD_TRACEABILITY.md.

## 10. Data kept

- Users (name, email, role, hashed password), documents and their passages.
- Chat messages with the sources used, and feedback.
- Expert requests, grievances and their status history.
- An audit log of staff actions.

## 11. Security and privacy

- Passwords are never stored in plain text.
- Staff screens need a staff role or the admin token.
- Chats that contain passwords, OTPs or card details are refused and not stored.
- Text inside uploaded documents is treated as data, not as instructions to the model.
- Secrets such as API keys live in environment variables, not in the code.
- Reports and exports contain no personal text.

## 12. Main risks

| Risk | What I did about it |
|---|---|
| The bot gives a wrong answer | Answers only from retrieved passages; refuses when unsure; shows the source; expert escalation |
| Documents become outdated | Publish and retire workflow, versions kept |
| Someone hides instructions inside a document | Passages are marked as reference data in the prompt |
| Free hosting limits | The live site uses keyword search plus the language model; the first load after a quiet period is slow |

## 13. Five-week plan

| Week | Work |
|---|---|
| 1 | Requirements, database design, document upload |
| 2 | Chunking, search and the chat answer flow |
| 3 | Escalation, grievances, feedback, sign-in and roles |
| 4 | Analytics, testing, improving search quality |
| 5 | Deployment, documentation and the presentation |

More detail: the original full requirements list is in docs/BRD_detailed_reference.md.
