import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eval.runner.batch import REPO_ROOT
from eval.stats.answers import list_answers
from eval.stats.common import (
    KINDS,
    Verdicts,
    accuracy,
    best_chat_position,
    best_message_position,
    every_session_found,
    evidence_messages,
    load_answer_key,
    load_results,
    load_verdicts,
)
from eval.stats.coverage import list_missed
from eval.stats.summary import Found, evidence_found, summarise
from eval.tests.stats_files import judged, question, reference_result, result, write_lines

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
        # Chat s02 is evidence, and its evidence message is s02:3.
        for returned, by_chat, by_message in [
            ([["s02:3"]], 1, 1),
            ([["s01:3"], ["s02:1"], ["s01:1"], ["s02:3"]], 2, 4),
            ([["s01:3"], ["s02:2", "s02:3"]], 2, 2),  # a note from two messages
            ([["s01:1", "s02:3"]], 1, 1),  # a merged note from two chats
            ([["s02:1"], ["s02:4"]], 1, None),  # the right chat, but the wrong messages
            ([["s01:3"], ["s01:3"]], None, None),
            ([], None, None),
        ]:
            with self.subTest(returned):
                line = result("k1", returned)
                self.assertEqual(best_chat_position(line, KEY["k1"]), by_chat)
                self.assertEqual(best_message_position(line, KEY["k1"]), by_message)

    def test_evidence_messages_are_in_time_order_with_their_labels(self):
        raw = question("k1", UPDATE, evidence=["answer_3", "answer_2", "answer_1"])
        self.assertEqual(
            [(m.id, m.role, m.content, m.has_note) for m in evidence_messages(result("k1"), raw)],
            [
                ("s02:3", "user", "answer_1 3", True),
                ("s03:2", "assistant", "answer_2 2", False),
                ("s03:3", "user", "answer_2 3", True),
            ],
        )

    def test_every_session(self):
        # s02 and s03 must each have a note from one of their evidence messages. s04 is an
        # evidence chat too, but it has no evidence messages.
        raw = question("k1", UPDATE, evidence=["answer_1", "answer_2", "answer_3"])
        for returned, found in [
            ([["s02:3"], ["s03:2"]], True),
            ([["s02:3"], ["s03:3"]], True),
            ([["s02:3", "s03:3"]], True),
            ([["s02:3"], ["s03:1"]], False),
            ([["s03:2"], ["s03:3"]], False),
            ([], False),
        ]:
            with self.subTest(returned):
                self.assertEqual(every_session_found(result("k1", returned), raw), found)

    def test_found_per_kind_without_the_unanswerable_questions(self):
        key = {
            **KEY,
            "k2": question("k2", UPDATE, evidence=["answer_1", "answer_2"]),
            "u3_abs": question("u3_abs", USER),
        }
        results = {
            "k1": result("k1", [["s01:1"], ["s02:3"]]),
            "k2": result("k2", [["s02:3"], ["s03:1"]]),  # only one of its two chats
            "k3": result("k3", [["s02:1"]]),  # the right chat, but the wrong message
            "u1": result("u1", []),  # no evidence note returned
            "u3_abs": result("u3_abs", [["s02:3"]]),  # unanswerable: left out
        }
        found = evidence_found(results, key)
        self.assertEqual(
            found[UPDATE],
            [
                Found(by_message=True, every_session=True, by_session=True),
                Found(by_message=True, every_session=False, by_session=True),
                Found(by_message=False, every_session=False, by_session=True),
            ],
        )
        self.assertEqual(
            found[USER], [Found(by_message=False, every_session=False, by_session=False)]
        )
        self.assertEqual(found[MULTI], [])


class SummaryTest(unittest.TestCase):
    def test_summary(self):
        returned = {"k1": [], "k2": [["s02:1"]]}  # for every other question, the evidence
        results = {i: result(i, returned.get(i, [["s02:3"]])) for i in CORRECT}
        results["u1"]["sessions"] = results["u1"]["sessions"][1:2]  # 1 chat and 3 notes
        results["u2"]["sessions"][1]["messages_with_notes"] = [1]  # not its evidence message
        key = {**KEY, "m1": question("m1", MULTI, evidence=["answer_1", "answer_2"])}
        text = summarise("plain.jsonl", results, Verdicts("judge-1", CORRECT), key)
        for expected in [
            "- Version: plain\n- Questions: 13\n- Judge: judge-1\n",
            "| knowledge-update | 3 | 0.3333 |",
            "| **Task-averaged** |  | 0.5278 |",
            "| **Overall** | 13 | 0.5385 |",
            "| **Abstention** (unanswerable questions) | 2 | 0.5 |",
            # Evidence found: 2 of the 13 questions are unanswerable.
            "| single-session-user | 2 | 1.0 (2) | 1.0 (2) | 1.0 (2) |",
            "| multi-session | 2 | 1.0 (2) | 0.5 (1) | 1.0 (2) |",
            "| knowledge-update | 3 | 0.3333 (1) | 0.3333 (1) | 0.6667 (2) |",
            "| **Overall** | 11 | 0.8182 (9) | 0.7273 (8) | 0.9091 (10) |",
            # Coverage: one evidence message each, but m1 has three: s02:3, s03:2 and s03:3.
            # Those without a note are u2's s02:3 and m1's s03:2.
            "| single-session-user | 2 | 1 | 0.5 |",
            "| multi-session | 4 | 3 | 0.75 |",
            "| **Overall** | 13 | 11 | 0.8462 |",
            "| From the user | 12 | 11 | 0.9167 |",
            "| From the assistant | 1 | 0 | 0.0 |",
            # 12 questions with 4 chats and 9 notes, and one with 1 chat and 3 notes.
            "| Chats per question | 3.8 | 1 | 4 |",
            "| Notes per question | 8.5 | 3 | 9 |",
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
        returned = [["s01:1"], ["s02:1"], ["s02:3"]]
        line = result("k1", returned, hypothesis="First line.\nSecond line.")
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
            "s03, `answer_2`, notes created: 1\n"
            "- **Note from an evidence chat returned:** yes, best position 2 of 3\n"
            "- **Evidence messages:** s02:3, user, produced a note; "
            "s03:2, assistant, no note; s03:3, user, produced a note\n"
            "- **Note from an evidence message returned:** yes, best position 3 of 3\n",
            text,
        )

    def test_an_answer_without_evidence(self):
        line = result("k1", [["s01:1"], ["s01:3"]])
        text = list_answers("x", {"k1": line}, Verdicts("judge-1", {"k1": False}), KEY)
        self.assertIn("evidence chat returned:** no, none of the 2 notes returned\n", text)
        self.assertIn("evidence message returned:** no, none of the 2 notes returned\n", text)


class ReferencePointsTest(unittest.TestCase):
    """raw-search returns whole chats, and full-history searches nothing."""

    def test_raw_search_summary(self):
        # s02 is every question's evidence chat.
        returned = {"k1": ["s01", "s03"], "k2": ["s03", "s02"]}
        results = {
            i: reference_result(i, "raw-search", returned.get(i, ["s02"])) for i in CORRECT
        }
        text = summarise("raw.jsonl", results, Verdicts("judge-1", CORRECT), KEY)
        for expected in [
            "- Version: raw-search\n",
            "| **Overall** | 13 | 0.5385 |",
            "| Kind | Questions | By session |",
            "| knowledge-update | 3 | 0.6667 (2) |",
            "| single-session-user | 2 | 1.0 (2) |",  # without u3_abs, which is unanswerable
            "| **Overall** | 11 | 0.9091 (10) |",
            "| Chats per question | 4.0 | 4 | 4 |",
            "## Reader tokens\n",
            "## Embedding tokens\n\n|  | Total | Per question |\n| --- | ---: | ---: |\n"
            "| Input | 26,000 | 2,000.0 |\n",
        ]:
            with self.subTest(expected):
                self.assertIn(expected, text)
        for absent in ["By message", "Every session", "coverage", "Notes", "note came from"]:
            with self.subTest(absent):
                self.assertNotIn(absent, text)

    def test_full_history_summary(self):
        results = {i: reference_result(i, "full-history") for i in CORRECT}
        text = summarise("full.jsonl", results, Verdicts("judge-1", CORRECT), KEY)
        self.assertEqual(
            re.findall(r"^## (.*)$", text, re.MULTILINE),
            ["Accuracy", "Size of the histories", "Reader tokens"],
        )
        self.assertIn("| **Overall** | 13 | 0.5385 |", text)

    def test_raw_search_answers(self):
        for returned, expected in [
            (["s01", "s03", "s02"], "yes, best position 3 of 3"),
            (["s01", "s03"], "no, none of the 2 chats returned"),
        ]:
            line = reference_result("k1", "raw-search", returned)
            text = list_answers("x", {"k1": line}, Verdicts("judge-1", {"k1": True}), KEY)
            self.assertTrue(
                text.endswith(
                    "- **Evidence chats:** s02, `answer_1`\n"
                    f"- **Evidence chat returned:** {expected}\n"
                ),
                text,
            )

    def test_full_history_answers(self):
        line = reference_result("k1", "full-history")
        text = list_answers("x", {"k1": line}, Verdicts("judge-1", {"k1": True}), KEY)
        self.assertTrue(text.endswith("- **Evidence chats:** s02, `answer_1`\n"), text)


class CoverageTest(unittest.TestCase):
    def test_every_evidence_message_without_a_note_is_listed(self):
        both = ["answer_1", "answer_2"]
        key = {
            "u1": question("u1", USER, both),  # s03:2 has no note
            "k1": question("k1", UPDATE, both),  # none of its three has a note
            "k2": question("k2", UPDATE),  # its only one, s02:3, has a note
            "k3_abs": question("k3_abs", UPDATE, both),  # unanswerable: left out
        }
        results = {i: result(i) for i in reversed(key)}
        for session in results["k1"]["sessions"]:
            session["messages_with_notes"] = []
        long = "Line one.\n\n" + "x" * 900
        key["k1"]["haystack_sessions"][1][1]["content"] = long  # answer_2's second message

        text = list_missed("plain.jsonl", results, key)

        self.assertEqual(
            re.findall(r"^## (.*)$", text, re.MULTILINE),
            ["u1, s03:2", "k1, s02:3", "k1, s03:2", "k1, s03:3"],
        )
        self.assertIn("4 of the 7 evidence messages of the answerable questions", text)
        self.assertIn(
            "## u1, s03:2\n\n"
            "- **Kind:** single-session-user\n"
            "- **Question:** Question u1?\n"
            "- **Correct answer:** Answer u1.\n"
            "- **Message:** s03:2, from the assistant\n\n"
            "> answer_2 2\n",
            text,
        )
        self.assertIn("> Line one.\n> \n> " + "x" * (800 - len("Line one.\n\n")) + "\n", text)


if __name__ == "__main__":
    unittest.main()
