# LongMemEval-S data profile

Source: `data/longmemeval_s_cleaned.json`, 500 questions. Written by `eval/profile/profile_data.py`; per-question figures are in `per_question.csv`.
Tokens are counted with tiktoken's o200k_base encoding (an estimate).

## a. Per-question figures

Statistics are computed from the values as written in `per_question.csv` (day figures rounded to 1 decimal).

### chats

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 38 | 48 | 47.73 | 62 |
| knowledge-update | 78 | 39 | 48 | 47.51 | 55 |
| temporal-reasoning | 133 | 41 | 47 | 47.46 | 61 |
| multi-session | 133 | 38 | 47 | 47.18 | 54 |
| single-session-user | 70 | 41 | 50 | 48.86 | 57 |
| single-session-assistant | 56 | 42 | 48 | 48.7 | 62 |
| single-session-preference | 30 | 42 | 47.5 | 47.57 | 55 |

### messages

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 396 | 491 | 493.5 | 616 |
| knowledge-update | 78 | 396 | 487 | 488.32 | 550 |
| temporal-reasoning | 133 | 429 | 489 | 492.62 | 614 |
| multi-session | 133 | 409 | 490 | 489.96 | 567 |
| single-session-user | 70 | 453 | 498 | 502.57 | 616 |
| single-session-assistant | 56 | 439 | 495 | 501.12 | 606 |
| single-session-preference | 30 | 437 | 494 | 491.13 | 548 |

### tokens

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 95,244 | 101,715.5 | 101,571.08 | 103,899 |
| knowledge-update | 78 | 99,252 | 101,619 | 101,598.37 | 103,557 |
| temporal-reasoning | 133 | 98,269 | 101,559 | 101,497.23 | 103,656 |
| multi-session | 133 | 95,244 | 101,716 | 101,511.67 | 103,899 |
| single-session-user | 70 | 98,096 | 101,803 | 101,546.51 | 103,379 |
| single-session-assistant | 56 | 98,554 | 102,001 | 101,654.7 | 103,375 |
| single-session-preference | 30 | 98,909 | 102,162.5 | 101,992.1 | 103,657 |

### span_days

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 0.9 | 10.6 | 27.9 | 304.2 |
| knowledge-update | 78 | 20.3 | 70.7 | 96.42 | 304.2 |
| temporal-reasoning | 133 | 0.9 | 28.5 | 28.13 | 209.4 |
| multi-session | 133 | 0.9 | 10.3 | 8.2 | 11 |
| single-session-user | 70 | 0.9 | 10.5 | 10.28 | 10.9 |
| single-session-assistant | 56 | 9.5 | 10.5 | 10.44 | 10.9 |
| single-session-preference | 30 | 0.9 | 10.5 | 9.76 | 10.9 |

### chat_days

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 1 | 11 | 12.82 | 43 |
| knowledge-update | 78 | 4 | 29 | 27.45 | 43 |
| temporal-reasoning | 133 | 1 | 9 | 11.06 | 38 |
| multi-session | 133 | 1 | 11 | 8.56 | 11 |
| single-session-user | 70 | 1 | 11 | 10.73 | 11 |
| single-session-assistant | 56 | 10 | 11 | 10.82 | 11 |
| single-session-preference | 30 | 1 | 11 | 10.17 | 11 |

### gap_days

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | -1 | 0.2 | 4.54 | 187.8 |
| knowledge-update | 78 | -0.6 | 1.35 | 4.6 | 30.1 |
| temporal-reasoning | 133 | -1 | 3.5 | 13.95 | 187.8 |
| multi-session | 133 | 0 | 0.1 | 0.17 | 1.3 |
| single-session-user | 70 | 0 | 0.1 | 0.21 | 1.3 |
| single-session-assistant | 56 | 0 | 0.1 | 0.19 | 0.9 |
| single-session-preference | 30 | 0 | 0.1 | 0.21 | 0.9 |

### chats_after_question

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 0 | 0 | 2.95 | 47 |
| knowledge-update | 78 | 0 | 0 | 0.74 | 11 |
| temporal-reasoning | 133 | 0 | 0 | 10.65 | 47 |
| multi-session | 133 | 0 | 0 | 0 | 0 |
| single-session-user | 70 | 0 | 0 | 0 | 0 |
| single-session-assistant | 56 | 0 | 0 | 0 | 0 |
| single-session-preference | 30 | 0 | 0 | 0 | 0 |

### evidence_chats

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 1 | 2 | 1.9 | 6 |
| knowledge-update | 78 | 2 | 2 | 2 | 2 |
| temporal-reasoning | 133 | 1 | 2 | 2.2 | 6 |
| multi-session | 133 | 2 | 2 | 2.59 | 5 |
| single-session-user | 70 | 1 | 1 | 1 | 1 |
| single-session-assistant | 56 | 1 | 1 | 1 | 1 |
| single-session-preference | 30 | 1 | 1 | 1 | 1 |

### evidence_after_question

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 0 | 0 | 0.15 | 6 |
| knowledge-update | 78 | 0 | 0 | 0.01 | 1 |
| temporal-reasoning | 133 | 0 | 0 | 0.56 | 6 |
| multi-session | 133 | 0 | 0 | 0 | 0 |
| single-session-user | 70 | 0 | 0 | 0 | 0 |
| single-session-assistant | 56 | 0 | 0 | 0 | 0 |
| single-session-preference | 30 | 0 | 0 | 0 | 0 |

### same_time_chats

| kind | n | min | median | mean | max |
|---|---:|---:|---:|---:|---:|
| all | 500 | 0 | 0 | 0.24 | 4 |
| knowledge-update | 78 | 0 | 0 | 0.08 | 1 |
| temporal-reasoning | 133 | 0 | 0 | 0.5 | 4 |
| multi-session | 133 | 0 | 0 | 0.24 | 3 |
| single-session-user | 70 | 0 | 0 | 0.11 | 2 |
| single-session-assistant | 56 | 0 | 0 | 0.07 | 1 |
| single-session-preference | 30 | 0 | 0 | 0.17 | 1 |

## b. Questions meeting each condition

| kind | n | chat_days = 1 | chats_after_question > 0 | evidence_after_question > 0 | dates_in_order = false | same_time_chats > 0 |
|---|---:|---:|---:|---:|---:|---:|
| all | 500 | 94 | 76 | 44 | 211 | 95 |
| knowledge-update | 78 | 0 | 16 | 1 | 78 | 6 |
| temporal-reasoning | 133 | 60 | 60 | 43 | 133 | 49 |
| multi-session | 133 | 31 | 0 | 0 | 0 | 24 |
| single-session-user | 70 | 1 | 0 | 0 | 0 | 7 |
| single-session-assistant | 56 | 0 | 0 | 0 | 0 | 4 |
| single-session-preference | 30 | 2 | 0 | 0 | 0 | 5 |

## c. Chats repeated across questions

A chat is identified by a sha256 hash of its messages' role and content only (`has_answer` and any other key ignored). "Appears in" counts distinct questions, so a chat repeated within one question counts once for that question.

| measure | value |
|---|---:|
| total chats across all questions | 23,867 |
| distinct chats | 18,464 |
| distinct chats appearing in 2 or more questions | 4,366 |
| largest number of questions one chat appears in | 8 |
| total tokens over all chats | 50,785,539 |
| total tokens over distinct chats only | 38,963,668 |

## d. Session ids

Non-evidence ids are counted per position in `haystack_session_ids`, so an id listed twice in one question counts twice.

| ids | count | starting with `answer_` |
|---|---:|---:|
| evidence (all ids in answer_session_ids) | 948 | 948 |
| non-evidence (in haystack_session_ids) | 22,919 | 0 |
