"""Measure how well the chatbot answers, using the real API on a temporary database.

    python evaluation/evaluate.py          # score the test questions and write evaluation/RESULTS.md
    python evaluation/evaluate.py --tune   # compare similarity thresholds on the dev questions
"""
import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "backend")]

from app import embeddings  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from questions import QUESTIONS  # noqa: E402

KINDS = ["same words", "reworded", "Hindi", "out of scope"]


def run(split: str, meaning: bool, threshold: float | None = None) -> list[dict]:
    """Publish the sample documents into an empty database and ask every question of one split."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        settings = Settings()
        settings.database_url = f"sqlite:///{Path(folder, 'eval.db').as_posix()}"
        settings.admin_token, settings.llm_api_key = "eval", ""  # no paid AI: results are repeatable
        settings.rate_limit_per_minute = 10_000
        if not meaning:
            settings.local_embedding_model = ""
        if threshold is not None:
            settings.similarity_threshold = threshold
        client = TestClient(create_app(settings))
        headers = {"X-Admin-Token": "eval"}
        for path in sorted((HERE / "documents").glob("*.txt")):
            doc = client.post("/api/admin/documents", headers=headers, data={"title": path.stem},
                              files={"file": (path.name, path.read_bytes())}).json()
            client.post(f"/api/admin/documents/{doc['id']}/publish", headers=headers)
        results = []
        for part, kind, question, expected, text in QUESTIONS:
            if part != split:
                continue
            session = client.post("/api/chat/sessions").json()["session_id"]
            start = time.perf_counter()
            reply = client.post("/api/chat/messages", json={"session_id": session, "question": question}).json()
            seconds = time.perf_counter() - start
            source = reply["sources"][0]["title"] if reply["sources"] else None
            results.append({
                "kind": kind, "question": question, "seconds": seconds,
                "found": expected is not None and source == expected,
                "correct": not reply["answered"] if expected is None
                else source == expected and text.lower() in reply["answer"].lower(),
            })
        client.app.state.sessions.kw["bind"].dispose()
        return results


def share(rows: list[dict], key: str = "correct") -> str:
    return f"{sum(r[key] for r in rows)}/{len(rows)} ({100 * sum(r[key] for r in rows) / len(rows):.0f}%)"


def tune():
    for threshold in (0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65):
        rows = run("dev", True, threshold)
        outside = [r for r in rows if r["kind"] == "out of scope"]
        inside = [r for r in rows if r["kind"] != "out of scope"]
        print(f"{threshold:.2f}  all {share(rows)}  answerable {share(inside)}  refused {share(outside)}")


def report():
    keyword, hybrid = run("test", False), run("test", True)
    lines = ["# Evaluation results", "",
             "Produced by `python evaluation/evaluate.py` on the held-out test questions "
             "(invented sample documents, no paid AI service).", "",
             "| Measure | Keyword search only | Hybrid search |", "|---|---|---|"]

    def row(name, pick, key="correct"):
        lines.append(f"| {name} | {share(pick(keyword), key)} | {share(pick(hybrid), key)} |")

    row("Right document found (answerable questions)", lambda r: [x for x in r if x["kind"] != "out of scope"], "found")
    for kind in KINDS:
        label = "Correctly refused: out of scope" if kind == "out of scope" else f"Correct answer: {kind}"
        row(label, lambda r, kind=kind: [x for x in r if x["kind"] == kind])
    row("**Overall correct behaviour**", lambda r: r)
    slow = [max(r["seconds"] for r in rows) for rows in (keyword, hybrid)]
    lines.append(f"| Slowest response | {slow[0]:.2f} s | {slow[1]:.2f} s |")
    lines += ["", "## Questions hybrid search still gets wrong", ""]
    lines += [f"- ({r['kind']}) {r['question']}" for r in hybrid if not r["correct"]] or ["- None"]
    text = "\n".join(lines) + "\n"
    (HERE / "RESULTS.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if embeddings.embed(Settings(), ["check"]) is None:
        sys.exit("The meaning-search model is not available. Run: pip install -r backend/requirements-ai.txt")
    tune() if "--tune" in sys.argv else report()
