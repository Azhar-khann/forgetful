# Summary of results/dev/full-history.jsonl

- Version: full-history
- Questions: 100
- Judge: gpt-6-luna

## Accuracy

Computed as in LongMemEval's `print_qa_metrics.py`. Task-averaged is the mean of the six
kinds. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy |
| --- | ---: | ---: |
| single-session-user | 14 | 1.0 |
| single-session-preference | 6 | 0.5 |
| single-session-assistant | 11 | 1.0 |
| multi-session | 26 | 0.6538 |
| temporal-reasoning | 27 | 0.7778 |
| knowledge-update | 16 | 0.875 |
| **Task-averaged** |  | 0.8011 |
| **Overall** | 100 | 0.8 |
| **Abstention** (unanswerable questions) | 6 | 0.8333 |

## Size of the histories

|  | Mean | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Chats per question | 47.4 | 41 | 54 |

## Reader tokens

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 10,402,386 | 104,023.9 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 8,210 | 82.1 |
| of which reasoning | 4,541 | 45.4 |
