"""Hybrid search: BM25 keyword ranking combined with meaning (vector) ranking."""
import math
import re
from collections import Counter

STOPWORDS = set(
    "a an and any are as at be been by can could do does for from get has have how i if in into is it me my "
    "need of on or our please should tell that the their there this to us was we what when where which who "
    "why will with would you your about am".split()
)


def tokenize(text: str) -> list[str]:
    tokens = []
    for word in re.findall(r"[a-z0-9ऀ-ॿ]+", text.lower()):
        if word in STOPWORDS:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        tokens.append(word)
    return tokens


def rank(query: str, chunks: list, top_k: int = 4, min_coverage: float = 0.6) -> list:
    """Return the best chunks that cover enough of the question's terms."""
    terms = set(tokenize(query))
    if not terms or not chunks:
        return []
    docs = [Counter(tokenize(f"{c.document.title} {c.text}")) for c in chunks]
    average = sum(sum(d.values()) for d in docs) / len(docs) or 1
    idf = {}
    for term in terms:
        hits = sum(1 for d in docs if term in d)
        idf[term] = math.log(1 + (len(docs) - hits + 0.5) / (hits + 0.5))
    scored = []
    for chunk, doc in zip(chunks, docs):
        matched = [t for t in terms if t in doc]
        if len(matched) / len(terms) < min_coverage:
            continue
        length = sum(doc.values())
        score = sum(idf[t] * doc[t] * 2.5 / (doc[t] + 1.5 * (0.25 + 0.75 * length / average)) for t in matched)
        scored.append((score, chunk))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [chunk for _, chunk in scored[:top_k]]


def cosine(a: list, b: list) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


def retrieve(query: str, chunks: list, query_vector: list | None, top_k: int = 4,
             threshold: float = 0.55, min_coverage: float = 0.6) -> tuple[list, str | None]:
    """Return (passages, confidence).

    Each search ranks the passages on its own, and Reciprocal Rank Fusion adds 1 / (60 + position)
    from each list, so a passage both searches like rises to the top. Confidence is "high" when
    both found the best passage and "medium" when only one did.
    """
    by_words = rank(query, chunks, top_k=top_k * 2, min_coverage=min_coverage)
    by_meaning = []
    if query_vector:
        close = sorted(((cosine(query_vector, c.embedding), c) for c in chunks
                        if c.embedding and len(c.embedding) == len(query_vector)),
                       key=lambda pair: pair[0], reverse=True)
        by_meaning = [c for score, c in close[:top_k * 2] if score >= threshold]
    scores = {}
    for ranking in (by_words, by_meaning):
        for position, chunk in enumerate(ranking, 1):
            scores[chunk] = scores.get(chunk, 0) + 1 / (60 + position)
    found = sorted(scores, key=scores.get, reverse=True)[:top_k]
    if not found:
        return [], None
    return found, "high" if found[0] in by_words and found[0] in by_meaning else "medium"
