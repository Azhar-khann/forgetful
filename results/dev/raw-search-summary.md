# Summary of results/dev/raw-search.jsonl

- Version: raw-search
- Questions: 100
- Judge: gpt-6-luna

## Accuracy

Computed as in LongMemEval's `print_qa_metrics.py`. Task-averaged is the mean of the six
kinds. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy |
| --- | ---: | ---: |
| single-session-user | 14 | 0.8571 |
| single-session-preference | 6 | 0.5 |
| single-session-assistant | 11 | 1.0 |
| multi-session | 26 | 0.5 |
| temporal-reasoning | 27 | 0.7407 |
| knowledge-update | 16 | 0.9375 |
| **Task-averaged** |  | 0.7559 |
| **Overall** | 100 | 0.74 |
| **Abstention** (unanswerable questions) | 6 | 0.6667 |

## Evidence found

For the answerable questions: the share, and in brackets the number, where at least one
returned chat is an evidence session.

| Kind | Questions | By session |
| --- | ---: | ---: |
| single-session-user | 13 | 0.8462 (11) |
| single-session-preference | 6 | 0.8333 (5) |
| single-session-assistant | 11 | 1.0 (11) |
| multi-session | 23 | 1.0 (23) |
| temporal-reasoning | 26 | 1.0 (26) |
| knowledge-update | 15 | 1.0 (15) |
| **Overall** | 94 | 0.9681 (91) |

## Size of the histories

|  | Mean | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Chats per question | 47.4 | 41 | 54 |

## Reader tokens

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 2,497,611 | 24,976.1 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 6,129 | 61.3 |
| of which reasoning | 2,444 | 24.4 |

## Embedding tokens

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 10,440,907 | 104,409.1 |
