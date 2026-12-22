# Viva questions and answers

Short answers you can say in your own words. Numbers come from [evaluation/RESULTS.md](../evaluation/RESULTS.md).

## The basics

**What does your project do?**
It answers citizens' questions about MPOnline services from approved documents only, shows the source and a confidence badge, works in English and Hindi, and passes unanswered questions to a human expert.

**What is RAG?**
Retrieval-Augmented Generation. First *retrieve* the relevant passages from our documents, then *generate* the answer from those passages. The model never answers from its own memory, so it cannot invent a fee.

**Why not just use ChatGPT?**
It can sound sure while being wrong, cannot cite our approved documents, and we cannot control or audit what it says. RAG keeps answers tied to published, versioned sources.

**What if the answer is not in the documents?**
The bot says it cannot answer and offers "Ask an Expert". In the evaluation it correctly refused all 6 out-of-scope test questions.

## Search and AI

**What is an embedding?**
A list of numbers (384 here) that captures the meaning of a text. Texts with similar meaning get vectors pointing in similar directions, even in different languages.

**What is cosine similarity?**
The angle between two vectors, from 0 (unrelated) to 1 (same direction). We compare the question's vector with every chunk's vector.

**What is BM25?**
A classic keyword ranking. It rewards passages that contain the question's words, counting rare words more than common ones, and not over-rewarding long passages.

**Why use both (hybrid)?**
Keywords are precise when the words match but fail when the question is reworded or in Hindi. Meaning search handles rewording and Hindi but can be fuzzy. Together: right document found 85% of the time versus 31% for keywords alone.

**What is Reciprocal Rank Fusion?**
A simple way to merge two ranked lists. Each passage gets `1 / (60 + position)` from each list and the scores are added. No need to compare BM25 scores with cosine scores, which are on different scales.

**How does Hindi work if the documents are English?**
The embedding model is multilingual: a Hindi question and its English answer land close together in vector space.

**What is the similarity threshold and how did you choose it?**
The minimum closeness for a passage to count. Too low and the bot answers things it should not; too high and it refuses valid questions. I tried 0.25 to 0.65 on a dev set (0.35 and 0.40 tied at 83%; I took the stricter 0.40) and reported results on a separate test set.

**What does the confidence badge mean?**
"Strong match": both keyword and meaning search found the top passage. "Possible match": only one did, so check the source.

**What is chunking and why overlap?**
Documents are cut into pieces of about 120 words so the search can return the relevant part. Chunks overlap by 30 words so a sentence cut at the edge still appears whole in one chunk.

**What happens without an AI key?**
The bot quotes the best sentences from the top passage (from each document, if a broad question like "certificates" names several). Sentences are scored by rare-word matches plus meaning similarity.

**What happens when an AI key is set?**
A language model writes the answer from the retrieved passages only, in the question's language, and must reply `NO_ANSWER` if they do not cover it.

## Results and honesty

**How accurate is it?**
On 19 held-out test questions: 79% correct behaviour (right answer, or correct refusal) versus 47% for keyword search alone.

**What are the weak points?**
Reworded questions (3/6 correct) and one Hindi question. The set is small and uses invented documents, so it demonstrates the method; real documents need a bigger test.

**What bug did the evaluation reveal?**
The right document was found but the wrong sentences were quoted, because topic words repeated in every sentence outscored the word that mattered (*fee*). I weighted rare words higher and added a regression test.

**How would you improve it?**
A reranker for the top results, heading-aware chunking, pgvector for large collections, and testing on real MPOnline documents.

## Engineering and security

**How do you keep it secure?**
Hashed passwords (scrypt), expiring JWT tokens, role-based access, rate limits, refusal of OTP/password messages, no personal text in analytics exports, an audit log, and instructions inside documents treated as data.

**What does each role do?**
User: chat and track. Expert: answer escalations. Officer: manage grievances. Admin: documents, users, analytics, audit log.

**How is a document published?**
Upload creates a draft; staff review and publish it. A new version of the same title retires the old one. Only published documents are searched.

**How do you test it?**
30 automated tests run on every push (GitHub Actions), plus the repeatable evaluation script.

**Why FastAPI and React?**
FastAPI validates requests automatically and is quick to test; React gives a responsive chat screen. Both are widely used.

**Why is the local model not used on Render's free plan?**
It needs a few hundred MB of memory. The app detects that it is missing and falls back to keyword search, so the deployment still works.
