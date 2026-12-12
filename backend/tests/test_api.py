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
    assert make_client(tmp_path, admin_token="").get("/api/admin/documents", headers=ADMIN).status_code == 503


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
    status = client.get(f"/api/escalations/{reference}").json()
    assert status == {"reference": reference, "status": "closed", "response": "No late fee."}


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
    monkeypatch.setattr("app.answer.httpx.post", lambda *a, **k: FakeReply(model_text))
    reply = ask(client, session_id(client), "What is the domicile certificate fee?")
    assert reply["answered"] is answered
    assert bool(reply["sources"]) is answered
