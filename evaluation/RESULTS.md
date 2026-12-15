# Evaluation results

Produced by `python evaluation/evaluate.py` on the held-out test questions (invented sample documents, no paid AI service).

| Measure | Keyword search only | Hybrid search |
|---|---|---|
| Right document found (answerable questions) | 4/13 (31%) | 11/13 (85%) |
| Correct answer: same words | 3/4 (75%) | 4/4 (100%) |
| Correct answer: reworded | 0/6 (0%) | 3/6 (50%) |
| Correct answer: Hindi | 0/3 (0%) | 2/3 (67%) |
| Correctly refused: out of scope | 6/6 (100%) | 6/6 (100%) |
| **Overall correct behaviour** | 9/19 (47%) | 15/19 (79%) |
| Slowest response | 0.13 s | 0.22 s |

## Questions hybrid search still gets wrong

- (reworded) How much do I need to pay to get a residence proof made?
- (reworded) I typed my name wrong on the test application, can I fix it?
- (reworded) What should my shop have before I become an operator?
- (Hindi) निवास प्रमाण पत्र बनने में कितने दिन लगते हैं?
