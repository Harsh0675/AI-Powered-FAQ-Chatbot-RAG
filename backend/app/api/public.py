import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import embeddings
from ..answer import NO_ANSWER, REFUSAL, SENSITIVE, generate, quoted_passages, rewrite_query, search_query, small_talk
from ..auth import check_password, hash_password, make_token
from ..deps import audit, current_user, get_db, limit, require_row
from ..models import ChatSession, Chunk, Document, Escalation, Grievance, Message, User, now
from ..schemas import CATEGORIES, EscalationIn, Feedback, GrievanceIn, Login, Question, Register
from ..search import retrieve

router = APIRouter(prefix="/api")


def account(user: User, settings) -> dict:
    return {"token": make_token(user.id, settings.jwt_secret), "name": user.name, "role": user.role}


@router.post("/auth/register", status_code=201, dependencies=[Depends(limit)])
def register(body: Register, request: Request, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "That email is already registered.")
    user = User(name=body.name, email=email, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return account(user, request.app.state.settings)


@router.post("/auth/login", dependencies=[Depends(limit)])
def login(body: Login, request: Request, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    request.app.state.limiter.check(f"login:{email}", 8)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not check_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password.")
    audit(db, user.email, "signed in", f"user {user.id}")
    db.commit()
    return account(user, request.app.state.settings)


@router.get("/config")
def config(request: Request, db: Session = Depends(get_db)):
    titles = db.scalars(select(Document.title).where(Document.status == "published")
                        .order_by(Document.id.desc()).limit(4)).all()
    return {"categories": CATEGORIES, "ai": request.app.state.settings.llm_ready,
            "suggestions": [f"Tell me about {t}" for t in titles]}


def own_session(db, session_id: str, user) -> ChatSession:
    chat = require_row(db, ChatSession, session_id)
    if chat.user_id and (user is None or user.id != chat.user_id):
        raise HTTPException(404, "Not found.")
    return chat


@router.post("/chat/sessions", dependencies=[Depends(limit)])
def new_session(user=Depends(current_user), db: Session = Depends(get_db)):
    chat = ChatSession(id=secrets.token_urlsafe(24), user_id=user.id if user else None)
    db.add(chat)
    db.commit()
    return {"session_id": chat.id}


def turn(message: Message) -> dict:
    return {"id": message.id, "question": message.question, "answer": message.answer,
            "answered": message.answered, "kind": message.kind, "sources": message.sources,
            "helpful": message.helpful,
            "confidence": message.sources[0].get("confidence") if message.sources else None}


@router.get("/chat/history")
def history(user=Depends(current_user), db: Session = Depends(get_db)):
    """The signed-in user's most recent conversation."""
    if user is None:
        raise HTTPException(401, "Please sign in.")
    latest = db.scalar(select(Message).join(ChatSession, ChatSession.id == Message.session_id)
                       .where(ChatSession.user_id == user.id).order_by(Message.id.desc()).limit(1))
    if latest is None:
        return {"session_id": None, "messages": []}
    rows = db.scalars(select(Message).where(Message.session_id == latest.session_id)
                      .order_by(Message.id.desc()).limit(30)).all()
    return {"session_id": latest.session_id, "messages": [turn(m) for m in reversed(rows)]}


@router.post("/chat/messages", dependencies=[Depends(limit)])
def ask(body: Question, request: Request, user=Depends(current_user), db: Session = Depends(get_db)):
    own_session(db, body.session_id, user)
    settings = request.app.state.settings
    question, sources, answered, kind = body.question, [], False, "question"
    greeting = small_talk(question)
    if SENSITIVE.search(question):
        question, text, kind = "[sensitive question not stored]", REFUSAL, "refused"
    elif greeting:
        text, answered, kind = greeting, True, "chat"
    else:
        earlier = db.scalars(select(Message).where(Message.session_id == body.session_id, Message.kind == "question")
                             .order_by(Message.id.desc()).limit(3)).all()[::-1]
        query = search_query(question, earlier)
        published = db.scalars(select(Chunk).join(Document).where(Document.status == "published")
                               .options(selectinload(Chunk.document))).all()
        vector = embeddings.embed(settings, [query]) if published else None
        found, confidence = retrieve(query, published, vector[0] if vector else None,
                                     threshold=settings.similarity_threshold)
        if not found and published:  # loosely worded: let the model suggest the words a document would use
            keywords = rewrite_query(query, settings)
            if keywords:
                query = keywords
                # The keywords include synonyms a document may not use, so far fewer have to match.
                # The model still reads the passage and says NO_ANSWER if it does not cover the question.
                found, confidence = retrieve(query, published, vector[0] if vector else None,
                                             threshold=settings.similarity_threshold, min_coverage=0.25)
        text = None
        if found:
            text, by_model = generate(question, query, found, earlier, settings)
        if text is None:
            text = NO_ANSWER
        else:
            answered = True
            # Show as sources only the passages the answer was taken from.
            seen = set()
            for chunk in found if by_model else quoted_passages(query, found):
                key = (chunk.document_id, chunk.page)
                if key not in seen:
                    seen.add(key)
                    sources.append({"title": chunk.document.title, "page": chunk.page, "excerpt": chunk.text[:300],
                                    "category": chunk.document.category})
            sources[0]["confidence"] = confidence
    message = Message(session_id=body.session_id, question=question, answer=text,
                      answered=answered, kind=kind, sources=sources)
    db.add(message)
    db.commit()
    return turn(message)


@router.post("/chat/messages/{message_id}/feedback", dependencies=[Depends(limit)])
def feedback(message_id: int, body: Feedback, user=Depends(current_user), db: Session = Depends(get_db)):
    own_session(db, body.session_id, user)
    message = require_row(db, Message, message_id)
    if message.session_id != body.session_id:
        raise HTTPException(404, "Not found.")
    message.helpful, message.comment = body.helpful, body.comment
    db.commit()
    return {"saved": True}


@router.post("/escalations", status_code=201, dependencies=[Depends(limit)])
def escalate(body: EscalationIn, user=Depends(current_user), db: Session = Depends(get_db)):
    own_session(db, body.session_id, user)
    recent = db.scalars(select(Message).where(Message.session_id == body.session_id)
                        .order_by(Message.id.desc()).limit(5)).all()
    context = [{"question": m.question, "answer": m.answer, "sources": m.sources} for m in reversed(recent)]
    item = Escalation(reference=f"ESC-{secrets.token_hex(6).upper()}", session_id=body.session_id,
                      user_id=user.id if user else None, question=body.question, context=context,
                      name=body.name, contact=body.contact)
    db.add(item)
    db.commit()
    return {"reference": item.reference, "status": item.status}


@router.post("/grievances", status_code=201, dependencies=[Depends(limit)])
def file_grievance(body: GrievanceIn, user=Depends(current_user), db: Session = Depends(get_db)):
    item = Grievance(ticket=f"GRV-{secrets.token_hex(6).upper()}", user_id=user.id if user else None,
                     history=[{"status": "open", "comment": "Registered", "at": now().isoformat()}],
                     **body.model_dump())
    db.add(item)
    db.commit()
    return {"ticket": item.ticket, "status": item.status}


def progress(item: Grievance) -> dict:
    return {"ticket": item.ticket, "category": item.category, "status": item.status, "history": item.history}


@router.get("/grievances/mine")
def my_grievances(user=Depends(current_user), db: Session = Depends(get_db)):
    if user is None:
        raise HTTPException(401, "Please sign in.")
    rows = db.scalars(select(Grievance).where(Grievance.user_id == user.id).order_by(Grievance.id.desc()))
    return [progress(g) for g in rows]


@router.get("/status/{reference}", dependencies=[Depends(limit)])
def status(reference: str, db: Session = Depends(get_db)):
    """Track an expert request or grievance by its hard-to-guess reference."""
    reference = reference.strip().upper()
    item = db.scalar(select(Grievance).where(Grievance.ticket == reference))
    if item:
        return progress(item)
    request = db.scalar(select(Escalation).where(Escalation.reference == reference))
    if request is None:
        raise HTTPException(404, "Nothing found with that reference.")
    return {"ticket": request.reference, "status": request.status, "response": request.response}
