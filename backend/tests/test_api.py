from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.ingest import chunk_text
from app.main import create_app

ADMIN = {"X-Admin-Token": "test-token"}
DOC = b"To apply for a domicile certificate, visit an MPOnline kiosk. The application fee is 40 rupees. Carry your Aadhaar card."


def make_client(tmp_path, **overrides):
    settings = Settings()
    settings.database_url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    settings.admin_token = "test-token"
    settings.llm_api_key = ""
    settings.local_embedding_model = ""
    settings.seed_samples = False
    settings.rate_limit_per_minute = 1000
    for key, value in overrides.items():
        setattr(settings, key, value)
    return TestClient(create_app(settings))


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)


def upload(client, data=DOC, name="domicile.txt"):
    return client.post("/api/admin/documents", headers=ADMIN, files={"file": (name, data)},
                       data={"title": "Domicile rules"})


def set_status(client, doc_id, action):
    return client.post(f"/api/admin/documents/{doc_id}/{action}", headers=ADMIN)


def session_id(client):
    return client.post("/api/chat/sessions").json()["session_id"]


def ask(client, sid, question):
    return client.post("/api/chat/messages", json={"session_id": sid, "question": question}).json()


def test_only_published_documents_are_used(client):
    doc_id = upload(client).json()["id"]
    sid = session_id(client)
    question = "What is the fee for a domicile certificate?"
    assert ask(client, sid, question)["answered"] is False
    set_status(client, doc_id, "publish")
    reply = ask(client, sid, question)
    assert reply["answered"] and "40 rupees" in reply["answer"]
    assert reply["sources"][0]["title"] == "Domicile rules"
    set_status(client, doc_id, "retire")
    assert ask(client, sid, question)["answered"] is False


def test_unrelated_question_gets_no_answer(client):
    set_status(client, upload(client).json()["id"], "publish")
    reply = ask(client, session_id(client), "How do I renew a passport?")
    assert reply["answered"] is False and reply["sources"] == []


def test_sensitive_question_is_refused_and_not_stored(client):
    sid = session_id(client)
    reply = ask(client, sid, "my OTP is 482913, please verify")
    assert "OTP" in reply["answer"] and reply["answered"] is False
    client.post("/api/escalations", json={"session_id": sid, "question": "help"})
    stored = client.get("/api/admin/escalations", headers=ADMIN).json()[0]["context"]
    assert "482913" not in str(stored)


def test_admin_routes_need_the_token(client, tmp_path):
    assert client.get("/api/admin/documents").status_code == 401
    assert client.get("/api/admin/escalations", headers={"X-Admin-Token": "wrong"}).status_code == 401
    assert make_client(tmp_path, admin_token="").get("/api/admin/documents", headers=ADMIN).status_code == 401


def test_upload_validation(client):
    assert upload(client, name="virus.exe").status_code == 415
    assert upload(client, data=b"   ").status_code == 422
    assert upload(client, data=b"not a pdf", name="bad.pdf").status_code == 422


def test_docx_upload(client, tmp_path):
    from docx import Document

    path = tmp_path / "a.docx"
    doc = Document()
    doc.add_paragraph("Ration card correction takes seven days.")
    doc.save(path)
    assert upload(client, data=path.read_bytes(), name="a.docx").status_code == 201


def test_feedback_is_tied_to_its_session(client):
    sid = session_id(client)
    message = ask(client, sid, "anything")["id"]
    url = f"/api/chat/messages/{message}/feedback"
    assert client.post(url, json={"session_id": session_id(client), "helpful": True}).status_code == 404
    assert client.post(url, json={"session_id": sid, "helpful": False}).status_code == 200


def test_escalation_flow(client):
    sid = session_id(client)
    ask(client, sid, "Is there a late fee?")
    created = client.post("/api/escalations", json={"session_id": sid, "question": "Late fee?", "contact": "x@example.com"})
    reference = created.json()["reference"]
    item = client.get("/api/admin/escalations", headers=ADMIN).json()[0]
    assert item["context"][0]["question"] == "Is there a late fee?"
    client.patch(f"/api/admin/escalations/{item['id']}", headers=ADMIN,
                 json={"status": "closed", "response": "No late fee."})
    status = client.get(f"/api/status/{reference}").json()
    assert status == {"ticket": reference, "status": "closed", "response": "No late fee."}


def test_rate_limit(tmp_path):
    client = make_client(tmp_path, rate_limit_per_minute=2)
    codes = [client.post("/api/chat/sessions").status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_chunks_overlap_and_end_cleanly():
    chunks = chunk_text(" ".join(str(i) for i in range(250)))
    assert len(chunks) == 3 and chunks[1].split()[0] == "90" and chunks[-1].split()[-1] == "249"


class FakeReply:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": self.text}}]}


@pytest.mark.parametrize("model_text, answered", [("The fee is 40 rupees.", True), ("NO_ANSWER", False)])
def test_model_reply_is_used(tmp_path, monkeypatch, model_text, answered):
    client = make_client(tmp_path, llm_api_key="fake", llm_model="fake-model")
    set_status(client, upload(client).json()["id"], "publish")
    monkeypatch.setattr("app.llm.httpx.post", lambda *a, **k: FakeReply(model_text))
    reply = ask(client, session_id(client), "What is the domicile certificate fee?")
    assert reply["answered"] is answered
    assert bool(reply["sources"]) is answered


def test_model_keywords_find_a_loosely_worded_question(tmp_path, monkeypatch):
    client = make_client(tmp_path, llm_api_key="fake", llm_model="fake-model")
    set_status(client, upload(client).json()["id"], "publish")
    calls = []

    def fake(url, json, **kwargs):  # the first call writes keywords, the next writes the answer
        calls.append(json["messages"][0]["role"])
        return FakeReply("domicile certificate fee charges payment amount cost" if len(calls) == 1 else "The fee is 40 rupees.")

    monkeypatch.setattr("app.llm.httpx.post", fake)
    reply = ask(client, session_id(client), "how much money do I pay for the residence paper")
    assert reply["answered"] and "40" in reply["answer"]


@pytest.mark.parametrize("text", ["Hi, thanks", "hello and thank you", "Thanks!"])
def test_greetings_in_a_row_are_small_talk(text):
    from app.answer import small_talk
    assert small_talk(text)
    assert small_talk("hello, what is the domicile fee") is None


def register(client, email="asha@example.com"):
    body = {"name": "Asha", "email": email, "password": "test-password-1"}
    token = client.post("/api/auth/register", json=body).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_accounts_and_roles(client):
    user = register(client)
    assert client.post("/api/auth/register", json={"name": "A", "email": "ASHA@example.com",
                                                   "password": "test-password-1"}).status_code == 409
    wrong = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "nope-nope"})
    assert wrong.status_code == 401
    assert client.get("/api/admin/grievances", headers=user).status_code == 403
    uid = client.get("/api/admin/users", headers=ADMIN).json()[0]["id"]
    client.patch(f"/api/admin/users/{uid}", headers=ADMIN, json={"role": "officer"})
    assert client.get("/api/admin/grievances", headers=user).status_code == 200
    assert client.get("/api/admin/documents", headers=user).status_code == 403
    assert client.get("/api/admin/documents", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_signed_in_chat_is_private_and_restorable(client):
    user = register(client)
    sid = client.post("/api/chat/sessions", headers=user).json()["session_id"]
    body = {"session_id": sid, "question": "hello"}
    assert client.post("/api/chat/messages", json=body).status_code == 404
    assert client.post("/api/chat/messages", json=body, headers=user).json()["kind"] == "chat"
    assert client.get("/api/chat/history", headers=user).json()["session_id"] == sid


def test_follow_up_uses_the_earlier_topic(client):
    set_status(client, upload(client).json()["id"], "publish")
    sid = session_id(client)
    ask(client, sid, "Domicile certificate application")
    assert "40 rupees" in ask(client, sid, "What is its fee?")["answer"]


def test_grievance_flow(client):
    body = {"category": "Payments", "description": "Charged twice", "location": "Bhopal kiosk"}
    ticket = client.post("/api/grievances", json=body).json()["ticket"]
    item = client.get("/api/admin/grievances", headers=ADMIN).json()[0]
    client.patch(f"/api/admin/grievances/{item['id']}", headers=ADMIN,
                 json={"status": "resolved", "comment": "Refund raised"})
    status = client.get(f"/api/status/{ticket}").json()
    assert status["status"] == "resolved" and len(status["history"]) == 2
    assert "Charged twice" not in str(status)
    assert client.post("/api/grievances", json={**body, "category": "Nope"}).status_code == 422


def test_analytics_and_export_have_no_personal_text(client):
    sid = session_id(client)
    ask(client, sid, "hello")
    ask(client, sid, "Passport renewal for Ravi?")
    data = client.get("/api/admin/analytics", headers=ADMIN).json()
    assert data["questions"] == 1 and data["unanswered"] == ["Passport renewal for Ravi?"]
    export = client.get("/api/admin/analytics.csv", headers=ADMIN).text
    assert "questions,,1" in export and "Ravi" not in export


def test_new_version_replaces_old_and_is_audited(client):
    first = upload(client).json()
    set_status(client, first["id"], "publish")
    second = upload(client).json()
    assert second["version"] == 2
    set_status(client, second["id"], "publish")
    statuses = {d["id"]: d["status"] for d in client.get("/api/admin/documents", headers=ADMIN).json()}
    assert statuses == {first["id"]: "retired", second["id"]: "published"}
    assert client.get("/api/admin/audit", headers=ADMIN).json()


def test_meaning_search_and_scan_reading(tmp_path, monkeypatch):
    client = make_client(tmp_path, llm_api_key="fake", llm_model="m", embedding_model="e")

    def fake(url, json, **kwargs):
        class Reply(FakeReply):
            def json(self_inner):
                if url.endswith("/embeddings"):
                    return {"data": [{"embedding": [1.0, 0.0]} for _ in json["input"]]}
                return super().json()
        content = json.get("messages", [{}])[-1].get("content")
        return Reply("Ration cards take seven days." if isinstance(content, list) else "Seven days.")

    monkeypatch.setattr("app.llm.httpx.post", fake)
    doc = upload(client, data=b"fake image bytes", name="scan.png")
    assert doc.status_code == 201
    set_status(client, doc.json()["id"], "publish")
    reply = ask(client, session_id(client), "Completely different wording here?")
    assert reply["answered"] and reply["answer"] == "Seven days."


def test_scan_without_model_is_explained(client):
    response = upload(client, data=b"x", name="scan.jpg")
    assert response.status_code == 422 and "LLM_API_KEY" in response.json()["detail"]


def test_postgres_urls_name_the_driver(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host/db")
    assert Settings().database_url == "postgresql+psycopg://u:p@host/db"


def test_sample_documents_load_only_into_an_empty_database(tmp_path):
    assert make_client(tmp_path).get("/api/config").json()["suggestions"] == []  # off by default
    client = make_client(tmp_path, seed_samples=True)
    sid = session_id(client)
    assert "30 rupees" in ask(client, sid, "What is the fee for an income certificate?")["answer"]
    again = make_client(tmp_path, seed_samples=True)  # a restart must not add copies
    assert len(again.get("/api/admin/documents", headers=ADMIN).json()) == 6


def test_a_topic_shared_by_two_documents_quotes_both(tmp_path):
    client = make_client(tmp_path, seed_samples=True)
    sid = session_id(client)
    broad = ask(client, sid, "Tell me about certificates")
    assert {s["title"] for s in broad["sources"]} == {"Income certificate", "Domicile certificate"}
    assert "yearly earnings" in broad["answer"] and "domicile certificate" in broad["answer"].lower()
    narrow = ask(client, sid, "What is the fee for an income certificate?")
    assert [s["title"] for s in narrow["sources"]] == ["Income certificate"]


def test_analytics_by_category_and_week(client):
    def publish(title, category, text):
        doc = client.post("/api/admin/documents", headers=ADMIN, files={"file": (f"{title}.txt", text)},
                          data={"title": title, "category": category}).json()
        set_status(client, doc["id"], "publish")

    publish("Domicile rules", "Certificates", b"The domicile certificate application fee is 40 rupees.")
    publish("Admit card", "Examinations", b"The admit card can be downloaded seven days before the examination.")
    sid = session_id(client)
    ask(client, sid, "What is the domicile certificate fee?")
    ask(client, sid, "When can I download the admit card?")
    ask(client, sid, "Passport renewal?")
    client.post("/api/grievances", json={"category": "Examinations", "description": "Late", "location": "Bhopal"})

    everything = client.get("/api/admin/analytics", headers=ADMIN).json()
    assert everything["questions"] == 3
    assert list(everything["per_week"].values()) == [3]
    monday = date.fromisoformat(next(iter(everything["per_week"])))
    assert monday.weekday() == 0

    certificates = client.get("/api/admin/analytics?category=Certificates", headers=ADMIN).json()
    assert certificates["questions"] == 1 and list(certificates["topics"]) == ["Domicile rules"]
    assert certificates["grievances"] == {}
    exams = client.get("/api/admin/analytics?category=Examinations", headers=ADMIN).json()
    assert exams["questions"] == 1 and exams["grievances"] == {"open": 1}
    assert client.get("/api/admin/analytics?category=Nonsense", headers=ADMIN).status_code == 422
    assert "per_week" in client.get("/api/admin/analytics.csv?category=Certificates", headers=ADMIN).text


def test_busy_model_is_retried(monkeypatch):
    import httpx
    from app import llm

    calls = []

    def fake_post(settings, path, payload, timeout=30):
        calls.append(1)
        if len(calls) < 3:
            raise httpx.HTTPStatusError("busy", request=httpx.Request("POST", "http://x"),
                                        response=httpx.Response(503, text="high demand"))
        return {"choices": [{"message": {"content": " ok "}}]}

    monkeypatch.setattr(llm, "_post", fake_post)
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    assert llm.chat(Settings(), [{"role": "user", "content": "hi"}]) == "ok"
    assert len(calls) == 3


def test_wrong_model_name_is_not_retried(monkeypatch):
    import httpx
    from app import llm

    calls = []

    def fake_post(settings, path, payload, timeout=30):
        calls.append(1)
        raise httpx.HTTPStatusError("gone", request=httpx.Request("POST", "http://x"),
                                    response=httpx.Response(404, text="model not found"))

    monkeypatch.setattr(llm, "_post", fake_post)
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    assert llm.chat(Settings(), [{"role": "user", "content": "hi"}]) is None
    assert len(calls) == 1
