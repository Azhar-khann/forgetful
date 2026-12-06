"""Check that the judges added to LongMemEval's scoring script reply properly.

Sends the 5 smoke-test answers to each model in JUDGE_REQUEST_SETTINGS, with
the prompts and request settings from eval/longmemeval/evaluate_qa.py, and
prints one row per call. That is 10 calls.

It calls OpenAI directly: evaluate_qa.py's chat_completions_with_backoff
retries every API error without limit, so a rejected setting would never show.

Usage: set -a && source .env && set +a && .venv/bin/python -B eval/smoke/check_judges.py
"""

import json
import sys
from pathlib import Path

from openai import OpenAI

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "data" / "longmemeval_s_cleaned.json"
HYPOTHESES_FILE = REPO_ROOT / "results" / "smoke" / "hypotheses.jsonl"

sys.path.insert(0, str(REPO_ROOT / "eval" / "longmemeval"))
from evaluate_qa import JUDGE_REQUEST_SETTINGS, get_anscheck_prompt, model_zoo

ROW = "{:<14} {:<12} {:<10} {:<14} {:>17} {:>17}"


def main() -> None:
    with open(HYPOTHESES_FILE, encoding="utf-8") as f:
        hypotheses = [json.loads(line) for line in f]
    with open(DATA_FILE, encoding="utf-8") as f:
        questions = {q["question_id"]: q for q in json.load(f)}

    client = OpenAI()
    empty, not_stop, missing = [], [], []
    reasoning_total = {model: 0 for model in JUDGE_REQUEST_SETTINGS}

    print(ROW.format("question_id", "model", "reply", "finish_reason", "completion_tokens", "reasoning_tokens"))
    for hypothesis in hypotheses:
        question_id = hypothesis["question_id"]
        q = questions[question_id]
        prompt = get_anscheck_prompt(
            q["question_type"],
            q["question"],
            q["answer"],
            hypothesis["hypothesis"],
            abstention="_abs" in question_id,
        )
        for model, settings in JUDGE_REQUEST_SETTINGS.items():
            completion = client.chat.completions.create(
                model=model_zoo[model][0],
                messages=[{"role": "user", "content": prompt}],
                **settings,
            )
            call = f"{question_id} {model}"
            choice = completion.choices[0]
            reply = choice.message.content
            if not (reply or "").strip():
                empty.append(call)
            if choice.finish_reason != "stop":
                not_stop.append(call)

            details = completion.usage.completion_tokens_details
            reasoning = details.reasoning_tokens if details else None
            if reasoning is None:
                missing.append(call)
            else:
                reasoning_total[model] += reasoning

            print(
                ROW.format(
                    question_id,
                    model,
                    repr(reply),
                    choice.finish_reason,
                    completion.usage.completion_tokens,
                    "missing" if reasoning is None else reasoning,
                ),
                flush=True,
            )

    print()
    print("Empty replies:", ", ".join(empty) or "none")
    print('finish_reason not "stop":', ", ".join(not_stop) or "none")
    print("Total reasoning tokens:")
    for model, total in reasoning_total.items():
        print(f"  {model}: {total}")
    if missing:
        print("Reasoning tokens not reported, so not in the totals:", ", ".join(missing))


if __name__ == "__main__":
    main()
