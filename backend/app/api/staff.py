import csv
import io
from collections import Counter
from datetime import date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import embeddings
from ..deps import STAFF_ROLES, audit, get_db, require_role, require_row
from ..ingest import ALLOWED, Rejected, chunk_text, extract_pages
from ..models import AuditEntry, Chunk, Document, Escalation, Grievance, Message, User, now
from ..schemas import CATEGORIES, EscalationUpdate, GrievanceUpdate, RoleUpdate

router = APIRouter(prefix="/api/admin")
admin = require_role("admin")
expert = require_role("expert")
officer = require_role("officer")


def document_info(doc: Document) -> dict:
    return {"id": doc.id, "title": doc.title, "filename": doc.filename, "category": doc.category,
            "version": doc.version, "status": doc.status, "uploaded_by": doc.uploaded_by,
            "chunks": len(doc.chunks), "updated_at": doc.updated_at.isoformat()}


@router.get("/me")
def me(actor: str = Depends(require_role(*STAFF_ROLES)), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == actor))
    return {"role": user.role if user else "admin"}


@router.post("/documents", status_code=201)
def upload(request: Request, file: UploadFile = File(...), title: str = Form(""), category: str = Form("General"),
           actor: str = Depends(admin), db: Session = Depends(get_db)):
    settings = request.app.state.settings
    filename = file.filename or ""
    if not filename.lower().endswith(ALLOWED):
        raise HTTPException(415, "Upload a PDF, DOCX, TXT, MD, PNG or JPG file.")
    if category not in CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "File is larger than 10 MB.")
    try:
        pages = extract_pages(filename, data, settings)
    except Rejected as error:
        raise HTTPException(422, str(error))
    except Exception:
        raise HTTPException(422, "Could not read that file.")
    chunks = [Chunk(page=page, text=text) for page, body in pages for text in chunk_text(body)]
    if not chunks:
        raise HTTPException(422, "No text found in that file.")
    title = (title.strip() or filename)[:200]
    versions = db.scalars(select(Document.version).where(Document.title == title)).all()
    for chunk, vector in zip(chunks, embeddings.embed(settings, [c.text for c in chunks]) or []):
        chunk.embedding = vector
    doc = Document(title=title, filename=filename[:255], category=category, uploaded_by=actor,
                   version=max(versions, default=0) + 1, chunks=chunks)
    db.add(doc)
    db.flush()
    audit(db, actor, "uploaded document", f"document {doc.id}")
    db.commit()
    return document_info(doc)


@router.get("/documents", dependencies=[Depends(admin)])
def list_documents(db: Session = Depends(get_db)):
    return [document_info(d) for d in db.scalars(select(Document).order_by(Document.id.desc()))]


@router.get("/documents/{doc_id}", dependencies=[Depends(admin)])
def preview(doc_id: int, db: Session = Depends(get_db)):
    doc = require_row(db, Document, doc_id)
    return {**document_info(doc), "text": [{"page": c.page, "text": c.text} for c in doc.chunks]}


@router.post("/documents/{doc_id}/{action}")
def set_status(doc_id: int, action: Literal["review", "publish", "retire"],
               actor: str = Depends(admin), db: Session = Depends(get_db)):
    doc = require_row(db, Document, doc_id)
    doc.status = {"review": "review", "publish": "published", "retire": "retired"}[action]
    if action == "publish":
        # A new published version replaces the older one with the same title.
        for old in db.scalars(select(Document).where(Document.title == doc.title, Document.id != doc.id,
                                                     Document.status == "published")):
            old.status = "retired"
            audit(db, actor, "retired document (replaced)", f"document {old.id}")
    audit(db, actor, f"set document to {doc.status}", f"document {doc.id}")
    db.commit()
    return document_info(doc)


@router.get("/escalations", dependencies=[Depends(expert)])
def list_escalations(db: Session = Depends(get_db)):
    rows = db.scalars(select(Escalation).order_by(Escalation.id.desc()).limit(200))
    return [{"id": e.id, "reference": e.reference, "question": e.question, "context": e.context,
             "name": e.name, "contact": e.contact, "status": e.status, "assignee": e.assignee,
             "response": e.response} for e in rows]


@router.patch("/escalations/{item_id}")
def update_escalation(item_id: int, body: EscalationUpdate, actor: str = Depends(expert),
                      db: Session = Depends(get_db)):
    item = require_row(db, Escalation, item_id)
    item.status, item.assignee = body.status, actor
    if body.response is not None:
        item.response = body.response
    audit(db, actor, f"set request to {body.status}", item.reference)
    db.commit()
    return {"reference": item.reference, "status": item.status, "response": item.response}


@router.get("/flagged", dependencies=[Depends(expert)])
def flagged(db: Session = Depends(get_db)):
    rows = db.scalars(select(Message).where(Message.helpful.is_(False)).order_by(Message.id.desc()).limit(50))
    return [{"id": m.id, "question": m.question, "answer": m.answer, "comment": m.comment} for m in rows]


@router.get("/grievances", dependencies=[Depends(officer)])
def list_grievances(db: Session = Depends(get_db)):
    rows = db.scalars(select(Grievance).order_by(Grievance.id.desc()).limit(200))
    return [{"id": g.id, "ticket": g.ticket, "category": g.category, "description": g.description,
             "location": g.location, "name": g.name, "contact": g.contact, "status": g.status,
             "history": g.history} for g in rows]


@router.patch("/grievances/{item_id}")
def update_grievance(item_id: int, body: GrievanceUpdate, actor: str = Depends(officer),
                     db: Session = Depends(get_db)):
    item = require_row(db, Grievance, item_id)
    item.status = body.status
    item.history = [*item.history, {"status": body.status, "comment": body.comment, "at": now().isoformat()}]
    audit(db, actor, f"set grievance to {body.status}", item.ticket)
    db.commit()
    return {"ticket": item.ticket, "status": item.status, "history": item.history}


def known_category(category: str | None) -> str | None:
    if category and category not in CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    return category or None


def summarise(db: Session, start: date | None, end: date | None, category: str | None = None) -> dict:
    end = end or now().date()
    start = start or end - timedelta(days=29)
    low, high = datetime.combine(start, time.min), datetime.combine(end, time.max)

    def between(model):
        return db.scalars(select(model).where(model.created_at >= low, model.created_at <= high)).all()

    messages = between(Message)
    grievances = between(Grievance)
    escalations = between(Escalation)
    if category:
        # Only an answered question knows its category (that of the document it came from).
        # Expert requests are not categorised, so they are left out of a category view.
        messages = [m for m in messages if m.sources and m.sources[0].get("category") == category]
        grievances = [g for g in grievances if g.category == category]
        escalations = []
    questions = [m for m in messages if m.kind == "question"]
    weeks = Counter((m.created_at.date() - timedelta(days=m.created_at.weekday())).isoformat() for m in questions)
    return {
        "from": start.isoformat(), "to": end.isoformat(), "category": category,
        "questions": len(questions),
        "answered": sum(m.answered for m in questions),
        "feedback": {"positive": sum(m.helpful is True for m in messages),
                     "negative": sum(m.helpful is False for m in messages),
                     "none": sum(m.helpful is None for m in questions)},
        "per_day": dict(sorted(Counter(m.created_at.date().isoformat() for m in questions).items())),
        "per_week": dict(sorted(weeks.items())),
        "topics": dict(Counter(m.sources[0]["title"] for m in questions if m.sources).most_common(5)),
        "unanswered": [q for q, _ in Counter(m.question for m in questions if not m.answered).most_common(10)],
        "escalations": dict(Counter(e.status for e in escalations)),
        "grievances": dict(Counter(g.status for g in grievances)),
    }


@router.get("/analytics", dependencies=[Depends(admin)])
def analytics(start: date | None = None, end: date | None = None, category: str | None = None,
              db: Session = Depends(get_db)):
    return summarise(db, start, end, known_category(category))


@router.get("/analytics.csv", dependencies=[Depends(admin)])
def analytics_csv(start: date | None = None, end: date | None = None, category: str | None = None,
                  db: Session = Depends(get_db)):
    """Counts only: no question text or personal details leave in the export."""
    data = summarise(db, start, end, known_category(category))
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["metric", "name", "value"])
    for key in ("questions", "answered"):
        writer.writerow([key, "", data[key]])
    for key in ("feedback", "per_day", "per_week", "topics", "escalations", "grievances"):
        for name, value in data[key].items():
            # Stop spreadsheet programs treating a title as a formula.
            writer.writerow([key, f"'{name}" if str(name)[:1] in "=+-@" else name, value])
    return Response(out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=analytics.csv"})


@router.get("/users", dependencies=[Depends(admin)])
def users(db: Session = Depends(get_db)):
    return [{"id": u.id, "name": u.name, "email": u.email, "role": u.role}
            for u in db.scalars(select(User).order_by(User.id))]


@router.patch("/users/{user_id}")
def set_role(user_id: int, body: RoleUpdate, actor: str = Depends(admin), db: Session = Depends(get_db)):
    user = require_row(db, User, user_id)
    user.role = body.role
    audit(db, actor, f"set role to {body.role}", f"user {user.id}")
    db.commit()
    return {"id": user.id, "role": user.role}


@router.get("/audit", dependencies=[Depends(admin)])
def audit_log(db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditEntry).order_by(AuditEntry.id.desc()).limit(100))
    return [{"at": a.created_at.isoformat(), "actor": a.actor, "action": a.action, "target": a.target} for a in rows]
