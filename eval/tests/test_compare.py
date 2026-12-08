import re
import unittest

from eval.stats.common import KINDS, Verdicts
from eval.stats.compare import Run, changes, compare, identical_answers
from eval.tests.stats_files import question, result

USER, PREFERENCE, ASSISTANT, MULTI, TEMPORAL, UPDATE = KINDS

# Question id, kind, right in the first run, right in the second.
COMPARED = [
    ("u1", USER, True, True),
    ("u2", USER, True, False),
    ("u3_abs", USER, False, True),
    ("p1", PREFERENCE, True, True),
    ("a1", ASSISTANT, False, False),
    ("m1", MULTI, False, True),
    ("m2", MULTI, False, True),
    ("m3_abs", MULTI, True, False),
    ("t1", TEMPORAL, False, False),
    ("k1", UPDATE, True, True),
]
KEY = {question_id: question(question_id, kind) for question_id, kind, *_ in COMPARED}


def run(name, column, order=1, judge="judge-1"):
    """The first run (column 2) or the second (column 3)."""
    rows = COMPARED[::order]
    results = {row[0]: result(row[0], hypothesis=f"{name} {row[0]}.") for row in rows}
    return Run(f"{name}.jsonl", results, Verdicts(judge, {row[0]: row[column] for row in rows}))


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.first = run("First", 2)
        self.second = run("Second", 3, order=-1)  # in another order in the file

    def test_changes(self):
        self.assertEqual(
            changes(self.first, self.second),
            {
                "u1": "stayed right",
                "u2": "right to wrong",
                "u3_abs": "wrong to right",
                "p1": "stayed right",
                "a1": "stayed wrong",
                "m1": "wrong to right",
                "m2": "wrong to right",
                "m3_abs": "right to wrong",
                "t1": "stayed wrong",
                "k1": "stayed right",
            },
        )

    def test_identical_answers(self):
        # Every answer differs, until three are made the same.
        self.assertEqual(identical_answers(self.first, self.second), 0)
        for question_id in ("u1", "t1", "m1"):
            answer = self.first.results[question_id]["hypothesis"]
            self.second.results[question_id]["hypothesis"] = answer
        # Nearly the same is not the same.
        self.second.results["k1"]["hypothesis"] = self.first.results["k1"]["hypothesis"] + " "
        self.assertEqual(identical_answers(self.first, self.second), 3)
        text = compare(self.first, self.second, KEY)
        self.assertIn(
            "- Identical answers, character for character: 3 of 10\n"
            "- Verdicts that changed: 5 of 10\n",
            text,
        )

    def test_report(self):
        text = compare(self.first, self.second, KEY)
        for expected in [
            "- First: First.jsonl\n- Second: Second.jsonl\n- Judge of both: judge-1\n",
            # Accuracy
            "| single-session-user | 3 | 0.6667 | 0.6667 |",
            "| multi-session | 3 | 0.3333 | 0.6667 |",
            "| **Overall** | 10 | 0.5 | 0.6 |",
            "| **Unanswerable questions** | 2 | 0.5 | 0.5 |",
            # Questions, stayed right, stayed wrong, right to wrong, wrong to right
            "| Kind | Questions | Stayed right | Stayed wrong | Right to wrong | Wrong to right |",
            "| single-session-user | 3 | 1 | 0 | 1 | 1 |",
            "| single-session-assistant | 1 | 0 | 1 | 0 | 0 |",
            "| multi-session | 3 | 0 | 0 | 1 | 2 |",
            "| **Overall** | 10 | 3 | 2 | 2 | 3 |",
            "| **Unanswerable questions** | 2 | 0 | 0 | 1 | 1 |",
        ]:
            with self.subTest(expected):
                self.assertIn(expected, text)

    def test_every_changed_verdict_is_listed(self):
        text = compare(self.first, self.second, KEY)
        self.assertEqual(
            re.findall(r"^### (.*)$", text, re.MULTILINE),
            [
                "u2 (single-session-user): right to wrong",
                "u3_abs (single-session-user, unanswerable): wrong to right",
                "m1 (multi-session): wrong to right",
                "m2 (multi-session): wrong to right",
                "m3_abs (multi-session, unanswerable): right to wrong",
            ],
        )
        self.assertIn(
            "### u2 (single-session-user): right to wrong\n\n"
            "- **Question:** Question u2?\n"
            "- **Correct answer:** Answer u2.\n"
            "- **First answer:** First u2.\n"
            "- **Second answer:** Second u2.\n",
            text,
        )

    def test_identical_runs(self):
        text = compare(self.first, self.first, KEY)
        self.assertIn("| **Overall** | 10 | 5 | 5 | 0 | 0 |", text)
        self.assertTrue(text.endswith("## Every question whose verdict changed\n\nNone.\n"))

    def test_other_questions_are_an_error(self):
        del self.second.results["u1"]
        with self.assertRaisesRegex(ValueError, "same questions"):
            changes(self.first, self.second)

    def test_another_judge_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "different models"):
            changes(self.first, run("Second", 3, judge="judge-2"))


if __name__ == "__main__":
    unittest.main()
