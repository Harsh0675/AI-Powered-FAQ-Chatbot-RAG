# Business Requirements Document

## AI-Powered FAQ Chatbot (RAG) for MPOnline Services

| Document Detail | Information |
|---|---|
| Document ID | MPON-RAG-BRD-001 |
| Version | 1.0 |
| Prepared For | MPOnline Internship Program |
| Prepared By | Harsh Nagar |
| Status | Final for Review |
| Target Duration | 5 weeks |

---

## 1. Executive Summary

MPOnline requires an AI-powered FAQ chatbot that provides accurate answers to citizen questions using approved MPOnline service rulebooks and related documents. The chatbot will use retrieval-augmented generation (RAG) to retrieve relevant source passages before generating a response, display source references, and escalate unanswered or sensitive questions to an expert.

The system will support document ingestion, OCR for scanned documents, conversational search, answer feedback, escalation, basic analytics, role-based administration, and grievance registration, as identified in the project brief.

## 2. Business Objectives

1. Reduce response time and repetitive workload for MPOnline support teams.
2. Give citizens a searchable, conversational source of approved service information.
3. Improve consistency and traceability of answers.
4. Provide an escalation path when automated answers are insufficient.
5. Measure usage, unanswered questions, satisfaction, and document coverage.
6. Demonstrate a complete software engineering lifecycle within five weeks.

## 3. Success Metrics

| KPI | Target |
|---|---:|
| Answered questions during testing | At least 90% of approved test cases |
| Retrieval relevance | At least 85% relevant context in evaluation set |
| Average chatbot response time | Under 5 seconds for warm requests |
| Citizen satisfaction | At least 80% positive feedback |
| Escalation capture completeness | 100% of escalations contain question and context |
| Critical service accuracy | 100% supported by approved source documents |
| System availability during presentation | 99% excluding planned maintenance |

## 4. Project Scope

### 4.1 In Scope

- Citizen-facing responsive chat interface.
- Text queries and retrieval-based responses.
- Knowledge base of PDFs and text documents.
- OCR extraction for text and scanned PDFs.
- Document chunking, embedding, indexing, and semantic search.
- Source citations and document-section references.
- Conversation history for the current session.
- “Ask an Expert” escalation form.
- Grievance registration from a chat or direct form.
- Feedback submission for chatbot answers.
- Administrator document upload and publishing workflow.
- Categories for FAQs, grievances, feedback, and escalation.
- Analytics for popular questions, unanswered questions, and satisfaction.
- Role-based access for public users, experts, support officers, and administrators.
- JWT-based authentication for protected user actions.
- REST APIs, React frontend, and FastAPI backend.
- PostgreSQL persistence and vector storage.
- Basic audit logging.

### 4.2 Out of Scope

- Legal or final decision-making authority.
- Government payment processing.
- Official document verification or digital signature issuance.
- Automated grievance closure without human review.
- Voice calls or telephony support.
- Native mobile applications.
- Full enterprise identity federation.
- Continuous high-volume production operations.
- Human translation of documents unless content is supplied.

## 5. Primary Stakeholders

| Stakeholder | Responsibility |
|---|---|
| Citizens / users | Ask questions, provide feedback, submit grievances |
| MPOnline administrators | Upload, review, publish, and retire documents |
| Content/subject-matter experts | Validate answers and resolve escalations |
| Support officers | Review grievances and feedback |
| Harsh Nagar (project developer) | Build, document, test, and present the solution |
| Mentor / evaluator | Review progress, quality, and technical demonstration |

## 6. User Roles

| Role | Permissions |
|---|---|
| Guest | Ask public questions, submit feedback, submit anonymous or identified grievance |
| Registered User | All guest capabilities plus conversation and escalation history |
| Expert | View escalations, add responses, update escalation status |
| Support Officer | View and manage grievances and service feedback |
| Administrator | Manage users, documents, categories, and system reports |

## 7. Functional Requirements

### 7.1 Knowledge Base and Document Management

| ID | Requirement | Priority |
|---|---|---|
| FR-DOC-01 | Administrators shall upload PDF, DOCX, or TXT service documents. | Must |
| FR-DOC-02 | The system shall validate file type, size, and malware where applicable. | Must |
| FR-DOC-03 | The system shall extract text from digital PDFs and scanned PDFs using OCR. | Must |
| FR-DOC-04 | The system shall split documents into traceable chunks containing document and page metadata. | Must |
| FR-DOC-05 | The system shall create and store vector embeddings for searchable chunks. | Must |
| FR-DOC-06 | Administrators shall preview extracted text before publishing. | Must |
| FR-DOC-07 | Administrators shall approve document status: Draft, Review, Published, or Retired. | Must |
| FR-DOC-08 | Publishing a document shall make it available to the chatbot after validation. | Must |
| FR-DOC-09 | Retiring a document shall remove it from future retrieval while preserving audit history. | Should |
| FR-DOC-10 | The system shall prevent published answers from relying on draft or retired documents. | Must |
| FR-DOC-11 | The system shall record uploader, timestamp, version, and status change. | Must |

### 7.2 Chat and RAG Query Handling

| ID | Requirement | Priority |
|---|---|---|
| FR-CHAT-01 | Users shall enter questions through a responsive chat interface. | Must |
| FR-CHAT-02 | The system shall accept multi-turn conversations and use recent context safely. | Should |
| FR-CHAT-03 | The system shall retrieve relevant document chunks before generating an answer. | Must |
| FR-CHAT-04 | The system shall produce a grounded answer containing only or mainly supported information. | Must |
| FR-CHAT-05 | The answer shall show document title, page, and/or section as source references. | Must |
| FR-CHAT-06 | When confidence is low or no source is found, the system shall say that it cannot answer confidently. | Must |
| FR-CHAT-07 | The system shall offer “Ask an Expert” when an answer is unsupported or not helpful. | Must |
| FR-CHAT-08 | The system shall reject or redirect requests for credentials, passwords, OTPs, or illegal activity. | Must |
| FR-CHAT-09 | The system shall create a session identifier for both guests and authenticated users. | Must |
| FR-CHAT-10 | The system shall allow users to start a new chat and preserve the prior conversation when logged in. | Should |
| FR-CHAT-11 | The system shall support optional suggested follow-up questions. | Could |

### 7.3 Escalation

| ID | Requirement | Priority |
|---|---|---|
| FR-ESC-01 | Users shall submit name or contact details optionally based on privacy choice. | Must |
| FR-ESC-02 | Escalations shall include question, chat context, sources, and submission time. | Must |
| FR-ESC-03 | The system shall generate an escalation reference number. | Must |
| FR-ESC-04 | Experts shall view, assign, answer, and close escalations. | Must |
| FR-ESC-05 | The user shall receive an escalation status update if contact details are provided. | Should |
| FR-ESC-06 | All escalation state changes shall be audit logged. | Must |

### 7.4 Grievance and Feedback

| ID | Requirement | Priority |
|---|---|---|
| FR-GRV-01 | Users shall submit a grievance with category, description, service location, and optional attachments. | Must |
| FR-GRV-02 | The system shall generate a unique grievance ticket number. | Must |
| FR-GRV-03 | Logged-in users shall track their grievance status and history. | Must |
| FR-GRV-04 | Anonymous grievance submissions shall be supported where policy permits. | Should |
| FR-GRV-05 | Support officers shall update grievance status and add resolution comments. | Must |
| FR-GRV-06 | Users shall submit answer and service feedback using a five-point scale or thumbs up/down. | Must |
| FR-GRV-07 | Users shall optionally submit a text comment for feedback. | Must |
| FR-GRV-08 | Negative feedback shall trigger a flag for expert review. | Should |

### 7.5 Analytics and Reporting

| ID | Requirement | Priority |
|---|---|---|
| FR-ANL-01 | Administrators shall view daily and weekly chat volumes. | Must |
| FR-ANL-02 | The system shall report top queried topics and unanswered queries. | Must |
| FR-ANL-03 | The system shall report positive, negative, and neutral answer feedback. | Must |
| FR-ANL-04 | The system shall report grievance and escalation volumes and status distribution. | Must |
| FR-ANL-05 | Reports shall be filterable by date range and category. | Must |
| FR-ANL-06 | Analytics shall exclude sensitive fields and secrets. | Must |
| FR-ANL-07 | Administrators shall export an approved summary as CSV or PDF. | Could |

## 8. Core User Stories

- As a citizen, I want to ask a service question in plain language so that I can receive a useful answer quickly.
- As a citizen, I want to see the source of an answer so that I can verify it.
- As a citizen, I want to continue a conversation so that I do not repeat context.
- As a citizen, I want to escalate an unanswered question so that an expert can respond.
- As a citizen, I want to submit and track a grievance so that I know it is being processed.
- As an administrator, I want to upload and publish approved documents so that the chatbot uses current information.
- As an administrator, I want to retire outdated documents so that old answers are not reused.
- As an expert, I want to review escalation context and sources so that I can respond accurately.
- As a support officer, I want to update grievance statuses so that citizens receive timely resolution.
- As a mentor, I want to view project usage and unanswered topics so that knowledge gaps can be identified.

## 9. Business Rules

1. Only published documents shall be available for chatbot retrieval.
2. Chat responses shall include source references whenever a source is used.
3. Low-confidence answers shall not be presented as authoritative.
4. The chatbot shall not automatically approve eligibility or determine a legal outcome.
5. Personal information shall be collected only for a declared purpose.
6. Anonymous grievance support is optional and subject to required follow-up limitations.
7. Every grievance and escalation shall have a unique reference number.
8. Document versions shall be retained; no published version shall be overwritten without audit history.
9. Negative feedback shall not be publicly displayed.
10. Experts and administrators shall be limited by role-based access.

## 10. User Journeys

### 10.1 Ask a Question

1. User opens the chatbot.
2. User submits a question.
3. System validates the request and retrieves relevant chunks.
4. System generates a grounded answer and sources.
5. User reads the answer.
6. User submits positive or negative feedback.
7. If confidence is low or feedback is negative, system offers escalation.

### 10.2 Upload a Document

1. Administrator uploads a document.
2. System validates format and size.
3. System extracts text and performs OCR as needed.
4. Administrator reviews extracted content and metadata.
5. Administrator sends it for review or publishes it.
6. System chunks, embeds, indexes, and activates the published document.
7. Audit and ingestion status are recorded.

### 10.3 Escalate to an Expert

1. User selects “Ask an Expert.”
2. System carries over the question and relevant chat history.
3. User enters optional contact details and description.
4. System creates an escalation reference.
5. Expert views and responds to the escalation.
6. System sends or exposes a status update.
7. Expert closes the escalation after resolution.

### 10.4 Submit a Grievance

1. User chooses grievance registration.
2. User enters category, description, location, and optional evidence.
3. System validates required fields and generates a ticket number.
4. Support officer receives and processes the ticket.
5. Status and comments are updated.
6. Citizen receives or checks the final resolution status.

## 11. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Availability | System shall be usable during evaluation and scheduled demos |
| Performance | 95% of chat requests shall return in under 5 seconds under an agreed test load |
| Scalability | Architecture shall support at least 100 concurrent demo users |
| Security | Passwords shall be hashed; JWT secrets shall be environment-protected |
| Privacy | Personal data shall be minimized and excluded from analytics exports |
| Reliability | Failed document jobs shall be visible and retryable |
| Maintainability | Backend and frontend shall use modular code and environment configuration |
| Accessibility | Interface shall support keyboard navigation and readable contrast |
| Responsiveness | Interface shall be usable from desktop, tablet, and mobile viewports |
| Browser Support | Latest Chrome, Edge, and Firefox |
| Auditability | Administrative, authentication, and status-change events shall be logged |
| Backup | Database and uploaded document backup procedure shall be documented |

## 12. Data Requirements

### 12.1 Principal Entities

| Entity | Key Data |
|---|---|
| User | ID, name, email, role, status, password hash |
| Document | ID, title, category, version, uploader, status, source URI |
| DocumentChunk | ID, document ID, chunk text, page, section, embedding reference |
| ChatSession | ID, user ID or guest ID, start/end time |
| ChatMessage | ID, session ID, sender, content, timestamp, sources |
| Feedback | ID, message ID, rating, comment, timestamp |
| Escalation | ID, reference number, question, context, status, assignee |
| Grievance | ID, ticket number, category, description, status, location |
| StatusHistory | Entity type, entity ID, old status, new status, actor, timestamp |
| AnalyticsEvent | Event type, timestamp, anonymized metadata |

### 12.2 Data Retention

- User chat history should be retained only for the approved project period unless deletion is requested.
- Escalations and grievances shall retain status history for audit.
- Uploaded source documents and versions shall remain until administrative deletion or policy expiry.
- Analytics records shall not contain chat text or personal identifiers.
- A data deletion mechanism shall be available for the administrator in the final implementation.

## 13. API Requirements

The following REST endpoints are representative and not a final implementation contract.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Authenticate a user |
| POST | `/api/chat/sessions` | Create a chat session |
| POST | `/api/chat/messages` | Submit a question and receive a grounded answer |
| POST | `/api/chat/messages/{id}/feedback` | Submit answer feedback |
| POST | `/api/documents` | Upload a knowledge document |
| GET | `/api/documents` | List documents and status |
| POST | `/api/documents/{id}/publish` | Publish a document |
| POST | `/api/documents/{id}/retire` | Retire a document |
| POST | `/api/escalations` | Submit an expert escalation |
| GET | `/api/escalations/{id}` | Retrieve escalation status |
| PATCH | `/api/escalations/{id}/status` | Update escalation status |
| POST | `/api/grievances` | Submit a grievance |
| GET | `/api/grievances/{ticket}` | Retrieve grievance status |
| PATCH | `/api/grievances/{ticket}/status` | Update grievance status |
| GET | `/api/analytics/summary` | Retrieve dashboard metrics |

## 14. RAG Technical Requirements

1. Use FastAPI for backend services.
2. Use React for the citizen and administrator interfaces.
3. Use PostgreSQL for users, documents, feedback, escalation, and grievance records.
4. Use a vector store or PostgreSQL vector support for embeddings.
5. Use document chunking with overlap and source metadata.
6. Retrieve the top relevant chunks using semantic similarity.
7. Apply a relevance threshold and no-answer policy.
8. Generate responses with OpenAI, Gemini, or a comparable approved model.
9. Never send secrets or sensitive administrative records to the model.
10. Record model response, source IDs, and evaluation metadata for testing.
11. Prevent prompt injection in retrieved documents from altering system instructions.
12. Use environment variables for API keys, database credentials, and configuration.

### 14.1 Technology Stack (As Implemented)

The table lists the technologies used in the implemented system. They satisfy the requirements above.

| Layer | Technology | Used for |
|---|---|---|
| Backend API | Python 3.13, FastAPI, Uvicorn | REST endpoints for chat, documents, escalation, grievances, analytics |
| Database | PostgreSQL (SQLite for local runs), SQLAlchemy ORM | Users, documents, chunks, feedback, escalations, grievances, audit log |
| Frontend | React 19, Vite, plain CSS | Chat widget, login page, grievance screens, staff screens, Hindi and dark mode |
| Retrieval | BM25 keyword ranking plus embedding cosine similarity, merged by Reciprocal Rank Fusion | Hybrid search over document chunks with a relevance threshold |
| Embeddings | fastembed multilingual MiniLM (local, optional) or an OpenAI-compatible embeddings API | Meaning-based search, including Hindi questions over English documents |
| Language model | Google Gemini through an OpenAI-compatible API (any compatible model can be used) | Writes answers from retrieved passages only; reads scanned pages (OCR); rewrites vague questions into search keywords |
| Document ingestion | pypdf, python-docx, Pillow | PDF, DOCX, TXT and scanned image uploads, chunking with overlap and page metadata |
| Security | PyJWT tokens, scrypt password hashing, role-based access, rate limiting | Citizen, expert, officer and admin roles; sign-in; abuse protection |
| Testing and CI | pytest (36 tests), GitHub Actions | Automated tests and frontend build on every push |
| Hosting | Render web service and managed PostgreSQL, render.yaml blueprint, GitHub | Live deployment at mponline-faq-chatbot.onrender.com with automatic deploys from main |

## 15. Security and Privacy Requirements

- Passwords shall not be stored as plain text.
- Protected endpoints shall validate JWT authorization.
- Administrative and expert actions shall enforce role checks.
- Uploaded files shall be validated for format and size.
- Database and API communications shall use HTTPS in deployment.
- Source and chat endpoints shall be rate-limited.
- Errors shall not expose internal stack traces or credentials.
- Logs shall omit passwords, tokens, OTPs, and full sensitive form fields.
- Cross-origin access shall be restricted to approved frontend origins.
- Destructive operations shall require authorization.

## 16. Acceptance Criteria

| ID | Acceptance Criteria |
|---|---|
| AC-01 | Administrator can upload, review, publish, and retire a PDF document |
| AC-02 | Chat system returns a relevant answer with at least one source for known approved questions |
| AC-03 | Chat system provides a no-answer or escalation option for unsupported questions |
| AC-04 | OCR successfully extracts text from at least one supplied scanned document |
| AC-05 | Guest and logged-in chat sessions operate correctly |
| AC-06 | An escalation creates a unique reference and is visible to an assigned expert |
| AC-07 | A grievance creates a unique ticket and displays status changes |
| AC-08 | Feedback is stored and reflected in the analytics summary |
| AC-09 | Unauthorized users cannot access administrator or expert endpoints |
| AC-10 | The application is responsive on mobile and desktop |
| AC-11 | API, functional, and RAG evaluation tests pass |
| AC-12 | Source, setup, API documentation, and database scripts are available in GitHub |

## 17. Assumptions

- Approved PDF or text rulebooks will be supplied for evaluation.
- Internet access is available for an approved external AI API or a local model.
- API usage costs and limits are available to the project team.
- Evaluation will use a small data set representative of MPOnline services.
- Email or SMS notifications may be implemented using approved local or hosted services.
- One project team will be responsible for frontend, backend, AI, database, and testing.

## 18. Dependencies

- OpenAI, Gemini, or approved alternative AI provider.
- OCR library or cloud OCR service.
- Vector database or PostgreSQL vector extension.
- React charting components.
- PostgreSQL database.
- SMTP or notification provider.
- Hosting platform for demo deployment.

## 19. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Incorrect or unsupported AI answers | High | Retrieval grounding, no-answer threshold, citations, expert escalation |
| Outdated knowledge documents | High | Publication workflow, document versioning, periodic review |
| Prompt injection in documents | High | Separate system instructions, strict prompt boundaries, output review |
| OCR extraction errors | Medium | Text preview, manual correction, source page references |
| API cost or quota exhaustion | Medium | Caching, query limits, and fallback demo mode |
| Privacy breach | High | Data minimization, role controls, audit logs, secure configuration |
| Scope growth | High | Prioritize Must requirements and defer Could features |
| Integration delays | Medium | Use API contracts, mock services, and weekly integration checkpoints |
| Unrealistic response-time target | Medium | Cache frequent questions and optimize retrieval parameters |

## 20. Proposed Five-Week Execution Plan

| Week | Focus | Major Deliverables |
|---|---|---|
| 1 | Requirements and architecture | Approved BRD, ER diagram, API contract, UI wireframes, repository and backend boilerplate |
| 2 | Core backend and ingestion | Authentication, database migrations, document upload, OCR, chunking, embeddings, vector search |
| 3 | Chat, frontend, and workflow | React chat UI, RAG endpoint, sources, feedback, escalation, grievance, and analytics interfaces |
| 4 | Integration and quality | Full frontend-backend integration, security review, RAG test set, bug fixes, UI polish |
| 5 | Final assessment | Deployed demo, automated tests, report, database backup, presentation, and GitHub submission |

### 20.1 Weekly Progress Reporting

Each weekly progress report should include:

- Tasks completed.
- Evidence and GitHub commit references.
- Percentage of work completed.
- Blockers and owner.
- Risks and mitigations.
- Tasks planned for the next week.
- Screenshots or demo link where applicable.

## 21. Testing Strategy

| Test Type | Examples |
|---|---|
| Unit tests | Text chunking, relevance threshold, document status, ticket generation |
| API tests | Authentication, chat, document, escalation, grievance, analytics |
| Integration tests | Upload -> OCR -> embeddings -> retrieval -> generated answer |
| RAG evaluation | At least 30 approved questions covering known answers and no-answer cases |
| Security tests | Unauthorized access, rate limiting, file validation, secret exposure |
| UI tests | Chat flow, mobile responsiveness, feedback, escalation, document management |
| Usability tests | Task completion and clarity of citations |
| Performance tests | Concurrent chat and document retrieval response time |
| User acceptance tests | Stakeholder approval against acceptance criteria |

## 22. Deliverables

1. Detailed BRD.
2. ER diagram and database schema.
3. API documentation.
4. React frontend.
5. FastAPI backend.
6. OCR and RAG ingestion pipeline.
7. Source-linked chatbot.
8. Escalation and grievance modules.
9. Analytics dashboard.
10. Automated test suite.
11. Setup and deployment documentation.
12. Weekly progress reports.
13. Final project report and presentation.
14. GitHub repository containing source code and database scripts.

## 23. Definition of Done

A requirement is considered complete only if:

- Source code is committed to the main branch.
- Automated or documented test evidence is available.
- API behavior is documented.
- UI actions and results are verified.
- Role permissions and privacy controls are respected.
- Citations and source metadata are tested.
- No known critical or high-severity defect remains.
- Setup instructions allow a reviewer to run the project.

## 24. Approval

| Name | Role | Decision | Date |
|---|---|---|---|
| | Project Mentor | Approve / Changes Requested | |
| Harsh Nagar | Project Lead | Accepted | |
