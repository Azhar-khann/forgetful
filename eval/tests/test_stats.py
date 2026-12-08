import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eval.runner.run import REPO_ROOT
from eval.stats.answers import list_answers
from eval.stats.common import (
    KINDS,
    Verdicts,
    accuracy,
    best_evidence_position,
    load_answer_key,
    load_results,
    load_verdicts,
)
from eval.stats.summary import evidence_found, summarise
from eval.tests.stats_files import judged, question, result, write_lines

USER, PREFERENCE, ASSISTANT, MULTI, TEMPORAL, UPDATE = KINDS

# Question id, kind and verdict. Of the 3 about updates, 1 is right, and so on.
ASKED = [
    ("u1", USER, True),
    ("u2", USER, True),
    ("u3_abs", USER, False),
    ("p1", PREFERENCE, False),
    ("a1", ASSISTANT, True),
    ("m1", MULTI, True),
    ("m2", MULTI, False),
    ("m3_abs", MULTI, True),
    ("t1", TEMPORAL, False),
    ("t2", TEMPORAL, True),
    ("k1", UPDATE, False),
    ("k2", UPDATE, False),
    ("k3", UPDATE, True),
]
KEY = {question_id: question(question_id, kind) for question_id, kind, _ in ASKED}
CORRECT = {question_id: verdict for question_id, _, verdict in ASKED}


class FilesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, name, lines):
        return write_lines(self.folder / name, lines)


class AccuracyTest(FilesTest):
    def test_numbers(self):
        scores = accuracy(CORRECT, KEY)
        self.assertEqual(
            scores.per_kind,
            {
                USER: (0.6667, 3),
                PREFERENCE: (0.0, 1),
                ASSISTANT: (1.0, 1),
                MULTI: (0.6667, 3),
                TEMPORAL: (0.5, 2),
                UPDATE: (0.3333, 3),
            },
        )
        # (2/3 + 0 + 1 + 2/3 + 1/2 + 1/3) / 6
        self.assertEqual(scores.task_averaged, 0.5278)
        self.assertEqual(scores.overall, (0.5385, 13))  # 7 of 13
        self.assertEqual(scores.abstention, (0.5, 2))  # u3_abs wrong, m3_abs right

    def test_numbers_are_the_same_as_longmemevals_own_script(self):
        results = [result(question_id) for question_id in CORRECT]
        judge = "gpt-4o-2024-08-06"  # the only one that script accepts
        judged_file = self.write(
            "judged", [judged(line, CORRECT[line["question_id"]], judge) for line in results]
        )
        data_file = self.folder / "data.json"
        data_file.write_text(json.dumps(list(KEY.values())), encoding="utf-8")
        script = REPO_ROOT / "eval" / "longmemeval" / "print_qa_metrics.py"
        theirs = subprocess.run(
            [sys.executable, str(script), str(judged_file), str(data_file)],
            capture_output=True, text=True, check=True,
        ).stdout

        ours = accuracy(CORRECT, KEY)
        kinds = {kind: re.search(rf"\t{kind}: (\S+) \((\d+)\)", theirs) for kind in KINDS}
        self.assertEqual(
            {kind: (float(m[1]), int(m[2])) for kind, m in kinds.items()}, ours.per_kind
        )
        averaged = re.search(r"Task-averaged Accuracy: (\S+)", theirs)
        overall = re.search(r"Overall Accuracy: (\S+)", theirs)
        abstention = re.search(r"Abstention Accuracy: (\S+) \((\d+)\)", theirs)
        self.assertEqual(float(averaged[1]), ours.task_averaged)
        self.assertEqual(float(overall[1]), ours.overall[0])
        self.assertEqual((float(abstention[1]), int(abstention[2])), ours.abstention)


class LoadingTest(FilesTest):
    def test_verdicts(self):
        results_file = self.write("results", [result("k1"), result("k2")])
        results = load_results(results_file)
        path = self.write("judged", [judged(result("k2"), False), judged(result("k1"), True)])
        self.assertEqual(
            load_verdicts(path, results), Verdicts("judge-1", {"k1": True, "k2": False})
        )

    def test_verdicts_on_other_answers_are_an_error(self):
        results = {"k1": result("k1"), "k2": result("k2")}
        for name, lines in {
            "one missing": [judged(result("k1"), True)],
            "one extra": [judged(result(i), True) for i in ("k1", "k2", "k3")],
            "an older answer": [
                judged(result("k1", hypothesis="Something else."), True),
                judged(result("k2"), True),
            ],
        }.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, "same answers"):
                load_verdicts(self.write("judged", lines), results)

    def test_two_judges_in_one_file_are_an_error(self):
        results = {"k1": result("k1"), "k2": result("k2")}
        lines = [judged(result("k1"), True, "judge-1"), judged(result("k2"), True, "judge-2")]
        with self.assertRaisesRegex(ValueError, "2 judges"):
            load_verdicts(self.write("judged", lines), results)

    def test_a_question_twice_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "more than once"):
            load_results(self.write("results", [result("k1"), result("k1")]))

    def test_answer_key_holds_only_the_questions_asked(self):
        path = self.folder / "data.json"
        path.write_text(json.dumps(list(KEY.values())), encoding="utf-8")
        self.assertEqual(load_answer_key(path, {"k1": result("k1")}), {"k1": KEY["k1"]})


class EvidenceTest(unittest.TestCase):
    def test_best_position(self):
        for returned, position in [
            ([["s01"], ["s01"], ["s02"], ["s02"]], 3),
            ([["s02"]], 1),
            ([["s01"], ["s01", "s02"]], 2),  # a merged note comes from several chats
            ([["s01"], ["s01"]], None),
            ([], None),
        ]:
            with self.subTest(returned):
                self.assertEqual(
                    best_evidence_position(result("k1", returned), KEY["k1"]), position
                )

    def test_any_evidence_chat_counts(self):
        raw = question("k1", UPDATE, evidence=["answer_1", "answer_2"])
        self.assertEqual(best_evidence_position(result("k1", [["s01"], ["s03"]]), raw), 2)

    def test_found_per_kind_without_the_unanswerable_questions(self):
        results = {
            "k1": result("k1", [["s01"], ["s02"]]),  # found
            "k2": result("k2", [["s01"], ["s01"]]),  # not found
            "k3": result("k3", []),  # nothing returned at all
            "u1": result("u1", [["s02"]]),  # found
            "u3_abs": result("u3_abs", [["s02"]]),  # unanswerable: left out
        }
        found = evidence_found(results, KEY)
        self.assertEqual(found[UPDATE], [True, False, False])
        self.assertEqual(found[USER], [True])
        self.assertEqual(found[MULTI], [])


class SummaryTest(unittest.TestCase):
    def test_summary(self):
        results = {i: result(i, [["s02"]] if i != "k1" else []) for i in CORRECT}
        results["u1"]["sessions"] = results["u1"]["sessions"][1:2]  # 1 chat and 3 notes
        text = summarise("plain.jsonl", results, Verdicts("judge-1", CORRECT), KEY)
        for expected in [
            "- Version: plain\n- Questions: 13\n- Judge: judge-1\n",
            "| knowledge-update | 3 | 0.3333 |",
            "| **Task-averaged** |  | 0.5278 |",
            "| **Overall** | 13 | 0.5385 |",
            "| **Abstention** (unanswerable questions) | 2 | 0.5 |",
            # Evidence: 3 about updates, of which k1 had none. 2 of the 13 are unanswerable.
            "| knowledge-update | 3 | 2 | 0.6667 |",
            "| single-session-user | 2 | 2 | 1.0 |",
            "| **Overall** | 11 | 10 | 0.9091 |",
            # 12 questions with 3 chats and 8 notes, and one with 1 chat and 3 notes.
            "| Chats per question | 2.8 | 1 | 3 |",
            "| Notes per question | 7.6 | 3 | 8 |",
            "| Input | 13,000 | 1,000.0 |",
            "| of which reasoning | 130 | 10.0 |",
        ]:
            with self.subTest(expected):
                self.assertIn(expected, text)


class AnswersTest(unittest.TestCase):
    def test_grouped_by_kind_with_wrong_answers_first(self):
        # In another order in the file.
        results = {i: result(i) for i in reversed(CORRECT)}
        text = list_answers("plain.jsonl", results, Verdicts("judge-1", CORRECT), KEY)
        headings = re.findall(r"^##+ (.*)$", text, re.MULTILINE)
        self.assertEqual(
            headings,
            [
                "single-session-user: 1 wrong of 3",
                "u3_abs: wrong", "u1: correct", "u2: correct",
                "single-session-preference: 1 wrong of 1",
                "p1: wrong",
                "single-session-assistant: 0 wrong of 1",
                "a1: correct",
                "multi-session: 1 wrong of 3",
                "m2: wrong", "m1: correct", "m3_abs: correct",
                "temporal-reasoning: 1 wrong of 2",
                "t1: wrong", "t2: correct",
                "knowledge-update: 2 wrong of 3",
                "k1: wrong", "k2: wrong", "k3: correct",
            ],
        )

    def test_one_answer(self):
        raw = question("k1", UPDATE, evidence=["answer_1", "answer_2"], answer=5)
        line = result("k1", [["s01"], ["s02"]], hypothesis="First line.\nSecond line.")
        text = list_answers("plain.jsonl", {"k1": line}, Verdicts("judge-1", {"k1": True}),
                            {"k1": raw})
        self.assertIn(
            "### k1: correct\n\n"
            "- **Question:** Question k1?\n"
            "- **Question date:** 2023-05-20T10:00:00\n"
            "- **Correct answer:** 5\n"
            "- **Our answer:** First line.\n  Second line.\n"
            "- **Verdict of judge-1:** correct\n"
            "- **Evidence chats:** s02, `answer_1`, notes created: 3; "
            "s03, `answer_2`, notes created: 0\n"
            "- **Note from an evidence chat returned:** yes, best position 2 of 2\n",
            text,
        )

    def test_an_answer_without_evidence(self):
        line = result("k1", [["s01"], ["s01"]])
        text = list_answers("x", {"k1": line}, Verdicts("judge-1", {"k1": False}), KEY)
        self.assertIn("evidence chat returned:** no, none of the 2 notes returned\n", text)


if __name__ == "__main__":
    unittest.main()
