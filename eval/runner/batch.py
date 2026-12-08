"""What the runner and the re-reader share: answering many questions at the same time, and
adding each answer to a results file."""

import argparse
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "data" / "longmemeval_s_cleaned.json"
TEST_IDS_FILE = REPO_ROOT / "eval" / "splits" / "test.txt"


def finished_ids(out: Path, version: str) -> set[str]:
    """The ids of the questions already in the results file."""
    if not out.exists():
        return set()
    text = out.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        raise ValueError(f"the last line of {out} is incomplete; delete that line first")
    lines = [json.loads(line) for line in text.splitlines()]
    others = {line["version"] for line in lines} - {version}
    if others:
        raise ValueError(f"{out} already holds results for another version: {', '.join(others)}")
    return {line["question_id"] for line in lines}


def answer_all(
    jobs: dict[str, Callable[[], dict]],
    out: Path,
    workers: int,
    describe: Callable[[dict], str],
) -> tuple[int, int]:
    """Runs each question's job, which returns its line for the results file. A job that
    fails is reported and the others go on. Returns (done, failed)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    done = failed = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(job): question_id for question_id, job in jobs.items()}
        try:
            # Only this thread writes, one line at a time.
            for future in as_completed(futures):
                question_id = futures[future]
                try:
                    line = future.result()
                except Exception as error:
                    failed += 1
                    print(f"FAILED {question_id}: {type(error).__name__}: {error}", flush=True)
                    continue
                with open(out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(line) + "\n")
                done += 1
                progress = f"[{done + failed}/{len(jobs)}]"
                print(f"{progress} {question_id}: {describe(line)}", flush=True)
        except KeyboardInterrupt:
            print("Stopping once the questions already started have ended.", flush=True)
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    return done, failed


def refuse_test_set(parser: argparse.ArgumentParser, ids: list[str]) -> None:
    """Stops the command if any question is in the test set."""
    test_ids = set(TEST_IDS_FILE.read_text(encoding="utf-8").split())
    refused = [question_id for question_id in ids if question_id in test_ids]
    if refused:
        parser.error(f"test-set questions need --allow-test: {', '.join(refused[:5])}")


def report(done: int, skipped: int, failed: int) -> int:
    """Prints the counts and returns the exit code."""
    print(f"done: {done}, skipped: {skipped}, failed: {failed}")
    return 1 if failed else 0
