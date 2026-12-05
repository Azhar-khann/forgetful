# LongMemEval scoring code (vendored)

The files in this folder are copied unchanged from the LongMemEval repository:

- Repository: https://github.com/xiaowu0162/LongMemEval
- Commit: `9e0b455f4ef0e2ab8f2e582289761153549043fc`
- Copied on: 2026-12-05

| File here | Path in the repository |
|---|---|
| `evaluate_qa.py` | `src/evaluation/evaluate_qa.py` |
| `print_qa_metrics.py` | `src/evaluation/print_qa_metrics.py` |
| `LICENSE` | `LICENSE` (MIT, Copyright (c) 2024 Di Wu) |

## Checking the copies are unchanged

`git hash-object <file>` on each file matches the blob sha that GitHub reports
for that path at the commit above:

| File | Git blob sha | sha256 |
|---|---|---|
| `evaluate_qa.py` | `4732f3772b04a2b9069121ade304e6320494abc2` | `ecce9c4c79dc89d99534ac17b383a5cbb5b9f0c69ee98adaf0684742e3d95251` |
| `print_qa_metrics.py` | `f1f68505865960188f239d0f8ccd0a10f8d7b906` | `e9283933a0cefb7a0ded7365e436ae3d1be5aac41853325e6155d83bf07607f0` |
| `LICENSE` | `2e2c8491038bf0383c324a478b66a4663833efea` | `d3c4b9aa54759df6ded337978a6f3b55b75615e5e4525c3b82d7e2627d4b9732` |

The judging prompts in `evaluate_qa.py` must not change. Only its request
settings may change (docs/02-spec.md, section 12.5), and any such change should
be listed in this file.
