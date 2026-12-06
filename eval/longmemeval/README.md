# LongMemEval scoring code (vendored)

The files in this folder are copied from the LongMemEval repository.
`print_qa_metrics.py` and `LICENSE` are unchanged. `evaluate_qa.py` has the
changes listed below.

- Repository: https://github.com/xiaowu0162/LongMemEval
- Commit: `9e0b455f4ef0e2ab8f2e582289761153549043fc`
- Copied on: 2026-12-05

| File here | Path in the repository |
|---|---|
| `evaluate_qa.py` | `src/evaluation/evaluate_qa.py` |
| `print_qa_metrics.py` | `src/evaluation/print_qa_metrics.py` |
| `LICENSE` | `LICENSE` (MIT, Copyright (c) 2024 Di Wu) |

## Changes to `evaluate_qa.py`

OpenAI removes GPT-4o, the official judge, from its API on 14 January 2027, so
the script also needs to work with newer judges (docs/02-spec.md, section
12.5). All changes are added lines:

1. **Two entries in `model_zoo`**, `gpt-6-luna` and `gpt-6.2-sol`, so that they
   can be chosen as the judge.
2. **A new dict, `JUDGE_REQUEST_SETTINGS`**, with the request settings for
   those two models. Other scripts can import it.
3. **An `if` after the request is built**, which uses those settings for those
   two models. Every other model, including `gpt-4o` and `gpt-4o-mini`, gets
   the original request.

| Setting | Original request | `gpt-6-luna` | `gpt-6.2-sol` | Why |
|---|---|---|---|---|
| `reasoning_effort` | not sent | `'none'` | `'low'` | Reasoning counts towards the token limit. Luna uses medium if it is not set. Sol rejects none |
| token limit | `max_tokens`: 10 | `max_completion_tokens`: 10 | `max_completion_tokens`: 4000 | Reasoning could use up a 10-token limit and leave the reply empty, which the script counts as "no". Sol may reason, so it gets more room |
| `temperature` | 0 | 0 | not sent | Sol rejects 0 (see below) |
| `n` | 1 | 1 | not sent | Sol rejects it (see below) |

The judging prompts and the "yes" check are unchanged.

### Temperature test, 2026-12-06

One short call to each model with the settings above plus `temperature: 0`:

- `gpt-6-luna` accepted it, at reasoning effort none. It was also tested at
  reasoning effort low, the reader's setting, on 2026-12-06, and rejected
  temperature 0 with the same 400 error as `gpt-6.2-sol` below. So the judge,
  at effort none, keeps temperature 0, and the reader runs without it.
- `gpt-6.2-sol` rejected it:
  `Error code: 400 - Unsupported value: 'temperature' does not support 0 with this model. Only the default (1) value is supported.`

Sol's first test call also sent `n: 1` and was rejected for that:
`Error code: 400 - Unsupported parameter: 'n' is not supported with this model. Omit 'n' from the request.`

## `print_qa_metrics.py` is unchanged

It accepts only results judged by `gpt-4o-2024-08-06`, and is used only for
those.

## Checking the copies

`git hash-object <file>` on `print_qa_metrics.py` and `LICENSE` matches the blob
sha that GitHub reports for that path at the commit above. The values for
`evaluate_qa.py` are those of the original, before the changes. To see every
change since the original:

```
git diff 4732f3772b04a2b9069121ade304e6320494abc2 eval/longmemeval/evaluate_qa.py
```

| File | Git blob sha | sha256 |
|---|---|---|
| `evaluate_qa.py` (original) | `4732f3772b04a2b9069121ade304e6320494abc2` | `ecce9c4c79dc89d99534ac17b383a5cbb5b9f0c69ee98adaf0684742e3d95251` |
| `print_qa_metrics.py` | `f1f68505865960188f239d0f8ccd0a10f8d7b906` | `e9283933a0cefb7a0ded7365e436ae3d1be5aac41853325e6155d83bf07607f0` |
| `LICENSE` | `2e2c8491038bf0383c324a478b66a4663833efea` | `d3c4b9aa54759df6ded337978a6f3b55b75615e5e4525c3b82d7e2627d4b9732` |

The judging prompts in `evaluate_qa.py` must not change. Only its request
settings may change (docs/02-spec.md, section 12.5), and any such change should
be listed in this file.
