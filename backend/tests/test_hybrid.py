"""Meaning search with the on-computer model, faked here so tests need no download."""
import pytest

from test_api import client  # noqa: F401  (fixture)

from app import embeddings

from test_api import ask, make_client, session_id, set_status, upload

WORDS = {"charge": 0, "fee": 0, "cost": 0, "price": 0, "passport": 1, "ration": 2}


def fake_vectors(texts):
    """Words with the same meaning point the same way."""
    vectors = []
    for text in texts:
        vector = [0.0, 0.0, 0.0, 0.1]
        for word, axis in WORDS.items():
            if word in text.lower():
                vector[axis] = 1.0
        vectors.append(vector)
    return vectors


@pytest.fixture
def local_model(monkeypatch):
    monkeypatch.setattr(embeddings, "_local_model", lambda name: fake_vectors)


def publish(client, **kwargs):
    set_status(client, upload(client, **kwargs).json()["id"], "publish")


def hybrid_client(tmp_path):
    return make_client(tmp_path, local_embedding_model="fake", similarity_threshold=0.6)


def test_differently_worded_question_is_found_by_meaning(tmp_path, local_model):
    client = hybrid_client(tmp_path)
    publish(client)
    reply = ask(client, session_id(client), "What price must somebody hand over?")
    assert reply["answered"] and "40 rupees" in reply["answer"]
    assert reply["confidence"] == "medium"


def test_words_and_meaning_together_give_high_confidence(tmp_path, local_model):
    client = hybrid_client(tmp_path)
    publish(client)
    reply = ask(client, session_id(client), "What is the domicile certificate application fee?")
    assert reply["confidence"] == "high"


def test_unrelated_question_still_gets_no_answer(tmp_path, local_model):
    client = hybrid_client(tmp_path)
    publish(client)
    reply = ask(client, session_id(client), "Passport renewal?")
    assert reply["answered"] is False and reply["confidence"] is None


def test_documents_uploaded_before_the_model_are_indexed_at_startup(tmp_path, local_model):
    publish(make_client(tmp_path))  # keyword search only
    client = hybrid_client(tmp_path)
    assert ask(client, session_id(client), "What price must somebody hand over?")["answered"]


def test_missing_model_falls_back_to_keywords(tmp_path, monkeypatch):
    monkeypatch.setattr(embeddings, "_local_model", lambda name: None)
    client = hybrid_client(tmp_path)
    publish(client)
    reply = ask(client, session_id(client), "What is the domicile certificate fee?")
    assert reply["answered"] and reply["confidence"] == "medium"


def test_quoted_answer_picks_the_sentence_with_the_rare_word(client):
    """Words that repeat in every sentence (the topic) must not outweigh the one that was asked about."""
    text = (b"Income certificate. An income certificate states the yearly earnings of a family. "
            b"The sample application fee is 30 rupees. The income certificate stays valid for one year.")
    set_status(client, upload(client, data=text).json()["id"], "publish")
    reply = ask(client, session_id(client), "What is the fee for an income certificate?")
    assert "30 rupees" in reply["answer"]
