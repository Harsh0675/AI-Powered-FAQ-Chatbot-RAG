"""Small in-process BM25 ranking over published chunks."""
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


def retrieve(query: str, chunks: list, query_vector: list | None, top_k: int = 4, threshold: float = 0.55) -> list:
    """Keyword matches first, then passages that are close in meaning (when embeddings exist)."""
    found = rank(query, chunks, top_k)
    if query_vector:
        close = sorted(((cosine(query_vector, c.embedding), c) for c in chunks
                        if c.embedding and len(c.embedding) == len(query_vector)),
                       key=lambda pair: pair[0], reverse=True)
        found += [c for score, c in close[:top_k] if score >= threshold and c not in found]
    return found[:top_k]
