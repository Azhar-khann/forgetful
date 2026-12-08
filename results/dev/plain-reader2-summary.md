# Summary of results/dev/plain-reader2.jsonl

- Version: plain
- Questions: 100
- Judge: gpt-6-luna

## Accuracy

Computed as in LongMemEval's `print_qa_metrics.py`. Task-averaged is the mean of the six
kinds. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy |
| --- | ---: | ---: |
| single-session-user | 14 | 1.0 |
| single-session-preference | 6 | 1.0 |
| single-session-assistant | 11 | 0.7273 |
| multi-session | 26 | 0.6538 |
| temporal-reasoning | 27 | 0.8148 |
| knowledge-update | 16 | 0.875 |
| **Task-averaged** |  | 0.8452 |
| **Overall** | 100 | 0.81 |
| **Abstention** (unanswerable questions) | 6 | 0.6667 |

## Evidence found

For the answerable questions: the share, and in brackets the number, where

- by message: at least one returned note came from an evidence message
- every session: for each evidence session that has evidence messages, at least one returned
  note came from one of them
- by session: at least one returned note came from an evidence session (the old measure)

| Kind | Questions | By message | Every session | By session |
| --- | ---: | ---: | ---: | ---: |
| single-session-user | 13 | 1.0 (13) | 1.0 (13) | 1.0 (13) |
| single-session-preference | 6 | 1.0 (6) | 1.0 (6) | 1.0 (6) |
| single-session-assistant | 11 | 1.0 (11) | 1.0 (11) | 1.0 (11) |
| multi-session | 23 | 1.0 (23) | 0.9565 (22) | 1.0 (23) |
| temporal-reasoning | 26 | 0.9615 (25) | 0.9615 (25) | 1.0 (26) |
| knowledge-update | 15 | 1.0 (15) | 1.0 (15) | 1.0 (15) |
| **Overall** | 94 | 0.9894 (93) | 0.9787 (92) | 1.0 (94) |

## Extraction coverage

Of the evidence messages of the answerable questions, how many produced at least one note.

|  | Evidence messages | Produced a note | Share |
| --- | ---: | ---: | ---: |
| single-session-user | 14 | 14 | 1.0 |
| single-session-preference | 9 | 8 | 0.8889 |
| single-session-assistant | 11 | 11 | 1.0 |
| multi-session | 56 | 55 | 0.9821 |
| temporal-reasoning | 50 | 50 | 1.0 |
| knowledge-update | 29 | 29 | 1.0 |
| **Overall** | 169 | 167 | 0.9882 |
| From the user | 159 | 157 | 0.9874 |
| From the assistant | 10 | 10 | 1.0 |

## Size of the memories

|  | Mean | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Chats per question | 47.4 | 41 | 54 |
| Notes per question | 650.9 | 568 | 777 |

## Reader tokens

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 144,836 | 1,448.4 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,601 | 46.0 |
| of which reasoning | 1,163 | 11.6 |
