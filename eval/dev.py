"""Runs one version on the development set, from building the memories to the comparison with
plain (task 2.5), or one of the variants of task 4.1, each a version with one setting changed.

Usage:
  .venv/bin/python -m eval.dev (--version decay | --variant decay-half-life-42)
      [--base <folder>] [--workers 12] [--out <folder>]

The memory service must be running (cd engine && npm run start). The folder, by default
results/dev/<version>/ or results/dev/tuning/<variant>/, gets:

  read1.jsonl                  the runner's answers
  read2.jsonl, read3.jsonl     two more reads from the same notes
  read*.jsonl.eval-results-*   the judge's verdicts on each read
  summary.md                   the run's numbers
  vs-plain.md                  the comparison with results/dev/plain/, for any other version
  vs-base.md                   with --base, the comparison with the run in that folder: for a
                               variant, a run of the version it is based on; for a version, an
                               earlier run of the same version

What is already there is not done again, so a run that stopped can be started again. To run a
version again from the start, delete its folder or give another one.
"""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from eval.reader.reader import Read, ReaderError, load_api_key, make_reader
from eval.runner.batch import DATA_FILE, REPO_ROOT, report
from eval.runner.reread import reread_all
from eval.runner.run import VARIANTS, VERSIONS, run_all
from eval.runner.service import Send, connect
from eval.stats.common import load_answer_key, load_results, load_verdicts
from eval.stats.reads import JUDGE, READS, VersionRun, load_run, results_file, verdicts_file
from eval.stats.version import summarise_version
from eval.stats.versus import run_names, versus

DEV_IDS_FILE = REPO_ROOT / "eval" / "splits" / "dev.txt"
JUDGE_SCRIPT = REPO_ROOT / "eval" / "longmemeval" / "evaluate_qa.py"
DEV_RESULTS = Path("results") / "dev"
TUNING_RESULTS = DEV_RESULTS / "tuning"

# evaluate_qa.py retries every error without limit, so a wrong setting makes it hang (spec
# section 12.5). Judging 100 answers takes about 2 minutes.
JUDGE_SECONDS = 1800


class DevRunError(Exception):
    """A step failed, so the steps after it were not started."""


def make_reads(
    folder: Path,
    version: str,
    ids: list[str],
    workers: int,
    send: Send,
    read: Read,
    data_file: Path = DATA_FILE,
) -> None:
    first = results_file(folder, READS[0])
    for name in READS:
        out = results_file(folder, name)
        print(f"{out}:", flush=True)
        if out == first:
            counts = run_all(ids, version, out, workers, send, read, data_file)
        else:
            counts = reread_all(first, out, workers, read, data_file)
        if report(*counts) != 0:
            raise DevRunError(f"{out} is not complete; run the same command again")


def is_judged(results: Path) -> bool:
    """Whether the judge has judged exactly these answers."""
    try:
        load_verdicts(verdicts_file(results), load_results(results))
    except (FileNotFoundError, ValueError):
        return False
    return True


def judge(results: Path, data_file: Path = DATA_FILE) -> None:
    if is_judged(results):
        return
    print(f"judging {results}", flush=True)
    ended = subprocess.run(
        [sys.executable, str(JUDGE_SCRIPT), JUDGE, str(results), str(data_file)],
        capture_output=True,
        text=True,
        timeout=JUDGE_SECONDS,
        env={**os.environ, "OPENAI_API_KEY": load_api_key()},
    )
    if ended.returncode != 0 or not is_judged(results):
        raise DevRunError(f"judging {results} failed:\n{ended.stderr[-2000:]}")


def base_version(name: str) -> str:
    """The version a run of this version or variant is compared with by --base."""
    return VARIANTS[name].base if name in VARIANTS else name


def load_base(name: str, base_folder: Path) -> VersionRun:
    """The run in base_folder, which must hold the version this run is based on."""
    base = load_run(base_folder)
    if base.version != base_version(name):
        raise ValueError(
            f"{name} is compared with {base_version(name)}, but {base_folder} holds {base.version}"
        )
    return base


def write_summary(
    folder: Path,
    data_file: Path = DATA_FILE,
    plain_folder: Path | None = None,
    base_folder: Path | None = None,
):
    """Writes the summary, the comparison with plain if there is a run of plain, and the
    comparison with the run in base_folder if one is given."""
    plain_folder = plain_folder or DEV_RESULTS / "plain"
    run = load_run(folder)
    key = load_answer_key(data_file, run.results)
    texts = {"summary.md": summarise_version(run, key)}
    if run.version != "plain" and plain_folder.exists():
        texts["vs-plain.md"] = versus(load_run(plain_folder), run, key)
    if base_folder:
        base = load_base(run.version, base_folder)
        names = run_names(base_folder, folder, (base.version, run.version))
        texts["vs-base.md"] = versus(base, run, key, names)
    for name, text in texts.items():
        (folder / name).write_text(text, encoding="utf-8")
        print(f"\n{text}\nWritten to {folder / name}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval.dev")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--version", choices=VERSIONS)
    which.add_argument("--variant", choices=VARIANTS, help="a check of task 4.1")
    parser.add_argument("--base", type=Path, help="a run folder to compare with, as vs-base.md")
    parser.add_argument("--workers", type=int, default=12, help="questions run at the same time")
    parser.add_argument(
        "--out", type=Path,
        help="the folder, if not results/dev/<version> or results/dev/tuning/<variant>",
    )
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    name = args.version or args.variant
    folder = args.out or (DEV_RESULTS / name if args.version else TUNING_RESULTS / name)
    ids = DEV_IDS_FILE.read_text(encoding="utf-8").split()
    send = connect(os.environ.get("MEMORY_URL") or "http://localhost:3000")
    try:
        # Before anything is spent.
        if args.base:
            load_base(name, args.base)
        make_reads(folder, name, ids, args.workers, send, make_reader())
        with ThreadPoolExecutor() as pool:
            list(pool.map(judge, [results_file(folder, read) for read in READS]))
        write_summary(folder, base_folder=args.base)
    except (
        DevRunError, ReaderError, ValueError, FileNotFoundError, subprocess.TimeoutExpired
    ) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
