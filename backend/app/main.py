import secrets
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from .answer import NO_ANSWER, REFUSAL, SENSITIVE, generate
from .config import Settings
from .ingest import ALLOWED, chunk_text, extract_pages
from .models import Base, ChatSession, Chunk, Document, Escalation, Message
from .search import rank


def _not_blank(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be blank")
    return value


class Question(BaseModel):
    session_id: str
    question: str = Field(max_length=1000)
    _strip = field_validator("question")(_not_blank)


class Feedback(BaseModel):
    session_id: str
    helpful: bool
    comment: str | None = Field(default=None, max_length=1000)


class EscalationIn(BaseModel):
    session_id: str
    question: str = Field(max_length=2000)
    name: str | None = Field(default=None, max_length=100)
    contact: str | None = Field(default=None, max_length=200)
    _strip = field_validator("question")(_not_blank)


class EscalationUpdate(BaseModel):
    status: Literal["open", "in_progress", "closed"]
    response: str | None = Field(default=None, max_length=4000)


def document_info(doc: Document) -> dict:
    return {"id": doc.id, "title": doc.title, "filename": doc.filename, "status": doc.status,
            "chunks": len(doc.chunks), "updated_at": doc.updated_at.isoformat()}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    sqlite = settings.database_url.startswith("sqlite")
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if sqlite else {})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(engine)

    app = FastAPI(title="MPOnline FAQ Chatbot")
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["*"], allow_headers=["*"])
    hits: dict[str, deque] = defaultdict(deque)

    def db():
        with SessionLocal() as session:
            yield session

    def admin(x_admin_token: str = Header(default="")):
        if not settings.admin_token:
            raise HTTPException(503, "Admin access is off: set ADMIN_TOKEN on the server.")
        if not secrets.compare_digest(x_admin_token.encode(), settings.admin_token.encode()):
            raise HTTPException(401, "Wrong admin token.")

    def limit(request: Request):
        window = hits[request.client.host if request.client else "unknown"]
        current = time.monotonic()
        while window and current - window[0] > 60:
            window.popleft()
        if len(window) >= settings.rate_limit_per_minute:
            raise HTTPException(429, "Too many requests. Please wait a minute.")
        window.append(current)

    def require(session: Session, model, key):
        row = session.get(model, key)
        if row is None:
            raise HTTPException(404, "Not found.")
        return row

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/chat/sessions", dependencies=[Depends(limit)])
    def new_session(session: Session = Depends(db)):
        chat = ChatSession(id=secrets.token_urlsafe(24))
        session.add(chat)
        session.commit()
        return {"session_id": chat.id}

    @app.post("/api/chat/messages", dependencies=[Depends(limit)])
    def ask(body: Question, session: Session = Depends(db)):
        require(session, ChatSession, body.session_id)
        question, sources, text = body.question, [], None
        if SENSITIVE.search(question):
            question, text, answered = "[sensitive question not stored]", REFUSAL, False
        else:
            published = session.scalars(
                select(Chunk).join(Document).where(Document.status == "published")
                .options(selectinload(Chunk.document))).all()
            found = rank(question, published)
            if found:
                text = generate(question, found, settings)
            answered = text is not None
            if answered:
                # Without a model the answer is quoted from the top passage only.
                used = found if settings.llm_api_key and settings.llm_model else found[:1]
                seen = set()
                for chunk in used:
                    key = (chunk.document_id, chunk.page)
                    if key not in seen:
                        seen.add(key)
                        sources.append({"title": chunk.document.title, "page": chunk.page,
                                        "excerpt": chunk.text[:300]})
            else:
                text = NO_ANSWER
        message = Message(session_id=body.session_id, question=question, answer=text,
                          answered=answered, sources=sources)
        session.add(message)
        session.commit()
        return {"id": message.id, "answer": text, "answered": answered, "sources": sources}

    @app.post("/api/chat/messages/{message_id}/feedback", dependencies=[Depends(limit)])
    def feedback(message_id: int, body: Feedback, session: Session = Depends(db)):
        message = require(session, Message, message_id)
        if message.session_id != body.session_id:
            raise HTTPException(404, "Not found.")
        message.helpful, message.comment = body.helpful, body.comment
        session.commit()
        return {"saved": True}

    @app.post("/api/escalations", status_code=201, dependencies=[Depends(limit)])
    def escalate(body: EscalationIn, session: Session = Depends(db)):
        require(session, ChatSession, body.session_id)
        recent = session.scalars(select(Message).where(Message.session_id == body.session_id)
                                 .order_by(Message.id.desc()).limit(5)).all()
        context = [{"question": m.question, "answer": m.answer, "sources": m.sources} for m in reversed(recent)]
        item = Escalation(reference=f"ESC-{secrets.token_hex(6).upper()}", session_id=body.session_id,
                          question=body.question, context=context, name=body.name, contact=body.contact)
        session.add(item)
        session.commit()
        return {"reference": item.reference, "status": item.status}

    @app.get("/api/escalations/{reference}", dependencies=[Depends(limit)])
    def escalation_status(reference: str, session: Session = Depends(db)):
        item = session.scalar(select(Escalation).where(Escalation.reference == reference.strip().upper()))
        if item is None:
            raise HTTPException(404, "No escalation with that reference.")
        return {"reference": item.reference, "status": item.status, "response": item.response}

    @app.get("/api/admin/escalations", dependencies=[Depends(admin)])
    def list_escalations(session: Session = Depends(db)):
        rows = session.scalars(select(Escalation).order_by(Escalation.id.desc())).all()
        return [{"id": e.id, "reference": e.reference, "question": e.question, "context": e.context,
                 "name": e.name, "contact": e.contact, "status": e.status, "response": e.response} for e in rows]

    @app.patch("/api/admin/escalations/{item_id}", dependencies=[Depends(admin)])
    def update_escalation(item_id: int, body: EscalationUpdate, session: Session = Depends(db)):
        item = require(session, Escalation, item_id)
        item.status = body.status
        if body.response is not None:
            item.response = body.response
        session.commit()
        return {"reference": item.reference, "status": item.status, "response": item.response}

    @app.post("/api/admin/documents", status_code=201, dependencies=[Depends(admin)])
    def upload(file: UploadFile = File(...), title: str = Form(""), session: Session = Depends(db)):
        filename = file.filename or ""
        if not filename.lower().endswith(ALLOWED):
            raise HTTPException(415, "Upload a PDF, DOCX, TXT or MD file.")
        data = file.file.read(settings.max_upload_bytes + 1)
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(413, "File is larger than 10 MB.")
        try:
            pages = extract_pages(filename, data)
        except Exception:
            raise HTTPException(422, "Could not read that file.")
        chunks = [Chunk(page=page, text=text) for page, body in pages for text in chunk_text(body)]
        if not chunks:
            raise HTTPException(422, "No text found. Scanned documents need OCR, which isn't supported yet.")
        doc = Document(title=(title.strip() or filename)[:200], filename=filename[:255], chunks=chunks)
        session.add(doc)
        session.commit()
        return document_info(doc)

    @app.get("/api/admin/documents", dependencies=[Depends(admin)])
    def list_documents(session: Session = Depends(db)):
        return [document_info(d) for d in session.scalars(select(Document).order_by(Document.id.desc()))]

    @app.get("/api/admin/documents/{doc_id}", dependencies=[Depends(admin)])
    def preview(doc_id: int, session: Session = Depends(db)):
        doc = require(session, Document, doc_id)
        return {**document_info(doc), "text": [{"page": c.page, "text": c.text} for c in doc.chunks]}

    @app.post("/api/admin/documents/{doc_id}/{action}", dependencies=[Depends(admin)])
    def set_status(doc_id: int, action: Literal["publish", "retire"], session: Session = Depends(db)):
        doc = require(session, Document, doc_id)
        doc.status = "published" if action == "publish" else "retired"
        session.commit()
        return document_info(doc)

    # Serve the built chat page, if present. Mounted last so the API routes win.
    web = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if web.is_dir():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")

    return app
