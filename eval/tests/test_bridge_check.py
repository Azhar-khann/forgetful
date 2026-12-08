import tempfile
import unittest
from pathlib import Path

from eval.stats.bridge_check import (
    JUDGES,
    RULE,
    agreement_section,
    disagreement_list,
    disagreements,
    report,
)
from eval.stats.common import KINDS, load_results, load_verdicts
from eval.tests.stats_files import judged, question, result, write_lines

USER, PREFERENCE, ASSISTANT, MULTI, TEMPORAL, UPDATE = KINDS

# Question id, kind, and the verdicts of GPT-4o, Luna and Sol.
# Luna differs on u2, k1 and k2_abs; Sol differs on k1 and t1.
JUDGED = [
    ("u1", USER, True, True, True),
    ("u2", USER, True, False, True),
    ("p1", PREFERENCE, False, False, False),
    ("a1", ASSISTANT, True, True, True),
    ("m1", MULTI, False, False, False),
    ("t1", TEMPORAL, False, False, True),
    ("k1", UPDATE, True, False, False),
    ("k2_abs", UPDATE, False, True, False),
]
KEY = {question_id: question(question_id, kind) for question_id, kind, *_ in JUDGED}


class BridgeCheckTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "plain.jsonl"
        self.results = load_results(write_lines(path, [result(i) for i, *_ in JUDGED]))
        self.judges = {}
        for column, (name, model) in enumerate(JUDGES.items(), start=2):
            # Each judge's file is in a different order.
            rows = JUDGED[column:] + JUDGED[:column]
            lines = [judged(result(row[0]), row[column], model) for row in rows]
            file = write_lines(Path(f"{path}.eval-results-{model}"), lines)
            self.judges[name] = load_verdicts(file, self.results)

    def test_disagreements(self):
        official = self.judges["GPT-4o"]
        self.assertEqual(sorted(disagreements(official, self.judges["Luna"])),
                         ["k1", "k2_abs", "u2"])
        self.assertEqual(sorted(disagreements(official, self.judges["Sol"])), ["k1", "t1"])
        self.assertEqual(disagreements(official, official), [])

    def test_agreement_counts(self):
        text = agreement_section(self.judges, KEY)
        for expected in [
            "| Luna and GPT-4o | 8 | 5 | 3 | 62.5% |",
            "| Sol and GPT-4o | 8 | 6 | 2 | 75.0% |",
            "| Kind | Answers | Luna differs from GPT-4o | Sol differs from GPT-4o |",
            "| single-session-user | 2 | 1 | 0 |",
            "| single-session-preference | 1 | 0 | 0 |",
            "| temporal-reasoning | 1 | 0 | 1 |",
            "| knowledge-update | 2 | 2 | 1 |",
            "| **Total** | 8 | 3 | 2 |",
        ]:
            with self.subTest(expected):
                self.assertIn(expected, text)

    def test_every_disagreement_is_listed_in_full(self):
        text = disagreement_list(self.results, self.judges, KEY)
        headings = [line for line in text.splitlines() if line.startswith("### ")]
        self.assertEqual(
            headings,
            [
                "### u2 (single-session-user)",
                "### t1 (temporal-reasoning)",
                "### k1 (knowledge-update)",
                "### k2_abs (knowledge-update, unanswerable)",
            ],
        )
        self.assertIn(
            "### t1 (temporal-reasoning)\n\n"
            "- **Question:** Question t1?\n"
            "- **Correct answer:** Answer t1.\n"
            "- **Our answer:** Our answer t1.\n"
            "- **Is our answer correct?** GPT-4o no, Luna no, Sol yes\n",
            text,
        )

    def test_report(self):
        text = report("plain.jsonl", self.results, self.judges, KEY)
        self.assertIn(f"> {RULE}\n", text)
        # Each judge's accuracy, side by side: GPT-4o, Luna, Sol.
        self.assertIn("| single-session-user | 2 | 1.0 | 0.5 | 1.0 |", text)
        self.assertIn("| knowledge-update | 2 | 0.5 | 0.5 | 0.0 |", text)
        self.assertIn("| **Overall** | 8 | 0.5 | 0.375 | 0.5 |", text)
        self.assertIn("| **Abstention** (unanswerable questions) | 1 | 0.0 | 1.0 | 0.0 |", text)

    def test_judges_that_agree_on_everything(self):
        judges = {name: self.judges["GPT-4o"] for name in JUDGES}
        self.assertIn("| Luna and GPT-4o | 8 | 8 | 0 | 100.0% |", agreement_section(judges, KEY))
        self.assertEqual(disagreement_list(self.results, judges, KEY), "None.\n")


if __name__ == "__main__":
    unittest.main()
