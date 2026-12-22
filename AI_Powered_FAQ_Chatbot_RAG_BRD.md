# Business Requirements Document

## AI-Powered FAQ Chatbot (RAG) for MPOnline Services

| Document Control | Detail |
|---|---|
| Document ID | MPON-RAG-BRD-001 |
| Project | AI-powered FAQ chatbot using Retrieval-Augmented Generation (RAG) |
| Prepared by | Harsh Nagar |
| Prepared for | MPOnline Internship Program |
| Status | Final |
| Date | December 2026 |
| Live system | https://mponline-faq-chatbot.onrender.com |
| Source code | https://github.com/Harsh0675/AI-Powered-FAQ-Chatbot-RAG |

## 1. Purpose and Scope

Citizens repeatedly ask the same questions about MPOnline services: which documents a certificate requires, what a fee is, and what to do when a payment fails. The answers exist in rulebooks that are difficult to search. This project delivers a chatbot that retrieves the relevant passages from approved documents and answers in plain language, always identifying the source document.

When the approved documents do not contain an answer, the system declines to answer and offers to forward the question to an expert. It does not speculate.

## 2. Problem Statement

- Support staff answer the same questions repeatedly.
- Citizens cannot easily locate the applicable rule within long documents.
- Answers given by different people are inconsistent and cannot be traced to a source.
- There is no simple way to see which questions are asked and which remain unanswered.

## 3. Business Objectives

1. Answer questions from approved documents only, with the source displayed.
2. Decline and escalate to an expert instead of producing an unsupported answer.
3. Allow staff to upload and publish documents without programming.
4. Allow citizens to register a grievance and track its progress.
5. Provide staff with reports on popular questions, unanswered questions and feedback.

## 4. Users and Roles

The system defines five roles. The role determines which screens a person may open.

| Role | Permitted actions |
|---|---|
| Guest | Ask questions, give feedback, ask an expert and register a grievance. Chats are not linked to an account, so no history is saved. |
| User (registered) | All guest actions, plus saved chat history and a list of the user's own grievances. |
| Expert | Views the questions escalated by the chatbot and writes the reply. |
| Officer | Views grievances and updates their status. |
| Admin | Uploads and publishes documents, manages users, and views analytics and the audit log. |

## 5. Functional Requirements

### 5.1 Citizen functions

- The system shall provide a chat interface for phone and computer in English and Hindi, with dark mode and larger text.
- The system shall display the source document (and the page, for PDFs) and a "Strong match" or "Possible match" label with each answer.
- The system shall allow a helpful or not-helpful rating on every answer, with an optional comment.
- The system shall offer "Ask an Expert" when an answer is missing or not helpful.
- The system shall provide a grievance form that issues a ticket number and shows a progress tracker.
- The system shall open with a login page offering sign in, account creation or continuing as a guest.

### 5.2 Staff functions

- The system shall accept PDF, Word, text and scanned files, allow preview, and allow publishing or retiring of documents. Earlier editions are retained.
- The system shall provide queues for expert requests and grievances, with status updates.
- The system shall provide analytics by week and by category, exportable as CSV without personal text.
- The system shall maintain an audit log of changes made by staff.

## 6. Exclusions

- The system does not provide legal advice or determine eligibility.
- The system does not process payments or verify official documents.
- The system does not close a grievance without review by a person.
- Phone, SMS and a native mobile application are not provided. The website is usable on mobile devices.

## 7. Solution Overview

The system answers questions using Retrieval-Augmented Generation in five steps:

1. Staff upload a document. The system divides it into passages and records the page number.
2. A citizen asks a question.
3. The system searches the passages by exact words (BM25) and by meaning (embeddings), then merges the two ranked lists.
4. The best passages are sent to the language model, which writes a concise answer using only those passages.
5. The answer is displayed with its sources. If no relevant passage is found, the system states that it cannot answer.

Keyword search is precise but misses reworded questions. Meaning search handles rewording and Hindi but can match incorrectly. Combining both produced better results than either alone (Section 9).

## 8. Technology

| Component | Technology | Rationale |
|---|---|---|
| Backend | Python 3.13, FastAPI | Rapid development, clear API, automatic validation |
| Database | PostgreSQL (SQLite for local use), SQLAlchemy | Stores users, documents, chats and grievances |
| Frontend | React 19, Vite | Chat widget, login page and staff screens |
| Search | BM25 and embeddings, merged by Reciprocal Rank Fusion | Retrieves the right passage when the wording differs |
| Embeddings | Local multilingual MiniLM model (optional; not used on the free live deployment) | Meaning search, including Hindi, without a paid service |
| Language model | Google Gemini through an OpenAI-compatible API | Writes the answer from the passages; replaceable by another model |
| Documents | pypdf, python-docx, a vision model for scans | Reads PDF, Word, text and scanned pages |
| Security | JWT sign-in, scrypt password hashing, roles, rate limiting | Restricts staff screens to authorised users |
| Testing | pytest (36 tests), GitHub Actions | Automated tests on every code change |
| Hosting | Render (web service and PostgreSQL) | Public deployment, updated automatically from GitHub |

## 9. Targets and Results

Testing used six invented sample documents and 19 questions that were not used during development, including reworded, Hindi and out-of-scope questions. Scores were measured without the language model.

| Measure | Target | Result | Status |
|---|---|---|---|
| Right document found | 85% or more | 85% (11 of 13) | Met |
| Questions handled correctly overall | 90% or more | 79% (15 of 19) | Not met |
| Out-of-scope questions refused | All | 6 of 6 | Met |
| Every answer shows its source | 100% | Yes | Met |
| Automated tests | All pass | 36 of 36 | Met |
| Live system available | Yes | Deployed on Render | Met |

The main gap is reworded and Hindi questions. Keyword-only search handled 47% of questions correctly; adding meaning search raised this to 79%. A requirement-by-requirement check against the detailed requirements is in docs/BRD_TRACEABILITY.md.

## 10. Data Stored

- Users (name, email, role, hashed password), documents and their passages.
- Chat messages with the sources used, and feedback.
- Expert requests, grievances and their status history.
- An audit log of staff actions.

## 11. Security and Privacy

- Passwords are never stored in plain text.
- Staff screens require a staff role or the administrator token.
- Chats containing passwords, one-time passwords or card details are refused and not stored.
- Text inside uploaded documents is treated as data, not as instructions to the model.
- Secrets such as API keys are held in environment variables, not in the source code.
- Reports and exports contain no personal text.

## 12. Risks and Mitigation

| Risk | Mitigation |
|---|---|
| The chatbot gives a wrong answer | Answers only from retrieved passages, declines when unsure, shows the source, and offers expert escalation |
| Documents become outdated | Publish and retire workflow, with earlier editions retained |
| Instructions hidden inside a document | Passages are marked as reference data in the prompt |
| Free hosting limits | The live system uses keyword search with the language model; the first load after a quiet period is slow |

## 13. Project Plan

| Week | Work |
|---|---|
| 1 | Requirements, database design, document upload |
| 2 | Chunking, search and the chat answer flow |
| 3 | Escalation, grievances, feedback, sign-in and roles |
| 4 | Analytics, testing, improving search quality |
| 5 | Deployment, documentation and presentation |

## 14. Supporting Documents

- Detailed functional requirements: docs/BRD_detailed_reference.md
- Requirement-by-requirement verification: docs/BRD_TRACEABILITY.md
- Evaluation results: evaluation/RESULTS.md
