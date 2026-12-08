"""A version's run: every answer read three times from the same notes, and each read judged
(spec section 12.2). The run is one folder, for example results/dev/decay/."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from eval.stats.common import KINDS, Verdicts, load_results, load_verdicts

READS = ("read1", "read2", "read3")
JUDGE = "gpt-6-luna"


@dataclass(frozen=True)
class VersionRun:
    version: str
    # Read 1's lines, by question id. The other reads' lines differ only in the answer and
    # the reader's tokens.
    results: dict[str, dict]
    verdicts: list[Verdicts]  # one for each read

    def right(self, question_id: str) -> int:
        """How many of the question's reads were judged right."""
        return sum(read.correct[question_id] for read in self.verdicts)

    def score(self, question_id: str) -> float:
        """The share of the question's reads judged right: 0, 1/3, 2/3 or 1."""
        return self.right(question_id) / len(self.verdicts)


def results_file(folder: Path, read: str) -> Path:
    return folder / f"{read}.jsonl"


def verdicts_file(results: Path) -> Path:
    """Where evaluate_qa.py writes the verdicts on a results file."""
    return results.with_name(f"{results.name}.eval-results-{JUDGE}")


def load_run(folder: Path) -> VersionRun:
    files = [results_file(folder, read) for read in READS]
    reads = [load_results(path) for path in files]
    first = reads[0]
    for path, read in zip(files[1:], reads[1:], strict=True):
        if notes_by_question(read) != notes_by_question(first):
            raise ValueError(f"{path} was not read from the same notes as {files[0]}")
    versions = {line["version"] for read in reads for line in read.values()}
    if len(versions) != 1:
        raise ValueError(f"{folder} must hold results for exactly one version")
    verdicts = [
        load_verdicts(verdicts_file(path), read) for path, read in zip(files, reads, strict=True)
    ]
    return VersionRun(versions.pop(), first, verdicts)


def notes_by_question(results: dict[str, dict]) -> dict[str, list]:
    return {question_id: line["retrieved"] for question_id, line in results.items()}


def kinds_and_overall(run: VersionRun, key: dict[str, dict]) -> dict[str, list[str]]:
    """The question ids of each row of a table. They are sorted, because the order of the
    lines in a results file is chance."""
    ids = sorted(run.results)
    rows = {kind: [i for i in ids if key[i]["question_type"] == kind] for kind in KINDS}
    return {**rows, "**Overall**": ids}


def mean(values: list) -> float:
    return float(np.mean(values)) if values else float("nan")


def number(value: float) -> str:
    return f"{value:.3f}"


def signed(value: float) -> str:
    # Adding 0 turns -0.0 into 0.0.
    return f"{round(value, 3) + 0.0:+.3f}"
