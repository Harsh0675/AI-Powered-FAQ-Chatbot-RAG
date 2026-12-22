# BRD traceability: what was built against the requirements

This table checks every requirement group in the [Business Requirements Document](../AI_Powered_FAQ_Chatbot_RAG_BRD.md) against the code. It was written by reading the code and running the tests, not from memory. **Met** means it works and is covered by a test or was checked by hand. **Partly** means a smaller version exists. **Not built** means the requirement is not in the project.

## Functional requirements

| ID | Requirement (short) | Status | Evidence or gap |
|---|---|---|---|
| FR-DOC-01 | Upload PDF, DOCX, TXT | Met | Also MD, PNG and JPG. `test_docx_upload`, `test_upload_validation` |
| FR-DOC-02 | Validate type, size, malware | Partly | Type and 10 MB size are checked. **No malware scan.** |
| FR-DOC-03 | Extract text, OCR for scans | Partly | OCR works only with an AI key and a vision model. Tested with a fake model (`test_meaning_search_and_scan_reading`), **never with a real scanned file**. |
| FR-DOC-04 | Chunks with document and page | Partly | Document and page (PDF only). **No section field.** |
| FR-DOC-05 | Store embeddings | Met | Stored in a JSON column, compared in Python (not pgvector). |
| FR-DOC-06 | Preview extracted text | Met | Staff screen, Preview button |
| FR-DOC-07 | Draft, Review, Published, Retired | Met | `set_status` in `api/staff.py` |
| FR-DOC-08, 10 | Only published documents reach the chatbot | Met | `test_only_published_documents_are_used` |
| FR-DOC-09 | Retire keeps audit history | Met | `test_new_version_replaces_old_and_is_audited` |
| FR-DOC-11 | Record uploader, time, version, status change | Met | Document columns and the audit log |
| FR-CHAT-01 to 09 | Chat, context, retrieval, grounded answer, sources, no-answer, expert offer, refusal, sessions | Met | `test_follow_up_uses_the_earlier_topic`, `test_unrelated_question_gets_no_answer`, `test_sensitive_question_is_refused_and_not_stored` |
| FR-CHAT-05 | Source title, page or section | Partly | Title always; page for PDFs only |
| FR-CHAT-08 | Reject credentials, OTPs, **illegal activity** | Partly | Credential and forgery patterns are refused. Other illegal requests are only handled by "not in the documents". |
| FR-CHAT-10 | New chat; keep earlier chat when signed in | Met | `test_signed_in_chat_is_private_and_restorable` |
| FR-CHAT-11 | Suggested questions | Met | Topic tiles and "Tell me about ..." chips |
| FR-ESC-01 to 03 | Optional details, question + context + sources + time, reference number | Met | `test_escalation_flow` |
| FR-ESC-04 | Experts view, assign, answer, close | Partly | View, answer and close work. **Assignment is automatic** (the person who answers), not chosen. |
| FR-ESC-05 | Status update to the user | Partly | The user checks the reference number. **No email or SMS.** |
| FR-ESC-06 | Escalation changes audit logged | Met | `update_escalation` writes an audit entry |
| FR-GRV-01 | Category, description, location, attachments | Partly | **No attachments.** |
| FR-GRV-02 to 05 | Ticket number, tracking, anonymous, officer updates | Met | `test_grievance_flow` |
| FR-GRV-06 | Five-point scale or thumbs | Met | Thumbs up and down |
| FR-GRV-07 | Optional text comment on feedback | Met | After a rating, the chat offers an optional comment. `test_feedback_is_tied_to_its_session` covers the API. |
| FR-GRV-08 | Negative feedback flagged for expert | Met | "Answers marked not helpful" queue |
| FR-ANL-01 | Daily and weekly volumes | Met | Per day and per week (weeks start on Monday). `test_analytics_by_category_and_week` |
| FR-ANL-02 to 04 | Top topics, unanswered, feedback, volumes | Met | `test_analytics_and_export_have_no_personal_text` |
| FR-ANL-05 | Filter by date range and category | Met | A category view counts questions answered from that category's documents and its grievances. Expert requests and unanswered questions have no category, so they are left out. |
| FR-ANL-06 | No sensitive data in analytics | Met | Same test |
| FR-ANL-07 | CSV or PDF export | Met | CSV (priority was Could) |

## Business rules, data and API

| Item | Status | Notes |
|---|---|---|
| Business rules 1 to 10 | Met | Rule 8 holds because an older version is retired, never deleted. |
| Data retention and **administrator data deletion** (section 12.2) | Not built | No deletion screen or retention schedule. |
| Entity list (section 12.1) | Partly | A separate `StatusHistory` table was not built. Status changes live in the audit log, and grievance history is stored on the ticket. `AnalyticsEvent` is not stored: analytics are computed from messages. |
| API list (section 13) | Met, with other paths | The BRD calls its list representative. Real paths: `/api/admin/documents`, `/api/admin/escalations/{id}`, `/api/admin/grievances/{id}`, `/api/admin/analytics`, `/api/status/{reference}`. Live API documentation is at `/docs`. |

## RAG, security and non-functional requirements

| Item | Status | Notes |
|---|---|---|
| RAG requirements 1 to 12 | Met, 2 partly | Vector storage is a JSON column, not a vector extension. Model response and evaluation metadata are not stored per answer. |
| Security and privacy (section 15) | Met | Hashed passwords, JWT, role checks, rate limits, CORS list, HTTPS on Render. |
| Performance | Met locally | Slowest evaluation answer was 1.0 s. **No load test.** |
| Scalability (100 concurrent users) | Not tested | |
| Availability (99%) | Not met | The free Render plan sleeps when idle. |
| Backup procedure documented | Not built | |
| Failed document jobs retryable | Not applicable | Uploads are processed at once and errors are shown, so there are no background jobs. |
| Accessibility, browsers | Partly | Keyboard use, larger text and dark mode exist. No audit was done, and only a Chromium browser was used for checks. |

## Success metrics (section 3)

| KPI | Target | Result |
|---|---|---|
| Answered questions | at least 90% | 79% overall correct behaviour on 19 held-out questions |
| Retrieval relevance | at least 85% | 85% (11 of 13) |
| Response time | under 5 s | 1.0 s slowest locally |
| Citizen satisfaction | at least 80% | Not measured: no real users |
| Escalation completeness | 100% | Met: question, context and sources are stored with each request |
| Critical accuracy | 100% from approved documents | Met without an AI key, because answers are quoted. Not checked for a model-written answer. |

## Acceptance criteria

AC-02, 03, 05, 06, 07, 08, 09, 10 and 11 are met. AC-01 is met for any file type. **AC-04 (OCR on a real scanned document) was not shown.** AC-12 is partly met: source, setup instructions and the API documentation page exist, but there are no database scripts (tables are created at startup) and no migrations.

## Deliverables

Met: BRD, React frontend, FastAPI backend, source-linked chatbot, escalation and grievance modules, analytics dashboard, automated tests, setup and deployment notes, GitHub repository, presentation. The database schema is drawn in the README. **Not in the repository:** weekly progress reports and a separate final report (the README and this document cover that ground).

## Biggest gaps to mention honestly

1. No attachments on grievances, no malware scan.
2. OCR never tried on a real scan.
3. No data deletion screen, no backup procedure.
4. Analytics categories skip expert requests and unanswered questions, because those have no category.
