# Summary of results/dev/plain.jsonl

- Version: plain
- Questions: 100
- Judge: gpt-6-luna

## Accuracy

Computed as in LongMemEval's `print_qa_metrics.py`. Task-averaged is the mean of the six
kinds. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy |
| --- | ---: | ---: |
| single-session-user | 14 | 1.0 |
| single-session-preference | 6 | 0.8333 |
| single-session-assistant | 11 | 0.9091 |
| multi-session | 26 | 0.5769 |
| temporal-reasoning | 27 | 0.8148 |
| knowledge-update | 16 | 0.875 |
| **Task-averaged** |  | 0.8349 |
| **Overall** | 100 | 0.8 |
| **Abstention** (unanswerable questions) | 6 | 0.6667 |

## Evidence found

The share of answerable questions where at least one returned note came from an evidence
chat (spec section 12.3).

| Kind | Answerable questions | Evidence found | Share |
| --- | ---: | ---: | ---: |
| single-session-user | 13 | 13 | 1.0 |
| single-session-preference | 6 | 6 | 1.0 |
| single-session-assistant | 11 | 11 | 1.0 |
| multi-session | 23 | 23 | 1.0 |
| temporal-reasoning | 26 | 26 | 1.0 |
| knowledge-update | 15 | 15 | 1.0 |
| **Overall** | 94 | 94 | 1.0 |

## Size of the memories

|  | Mean | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Chats per question | 47.4 | 41 | 54 |
| Notes per question | 636.6 | 533 | 738 |

## Reader tokens

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 137,013 | 1,370.1 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,223 | 42.2 |
| of which reasoning | 881 | 8.8 |
