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
