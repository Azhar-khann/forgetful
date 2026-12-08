import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eval.runner.batch import REPO_ROOT
from eval.runner.reread import main, reread_all
from eval.tests.stats_files import write_lines
from eval.tests.test_runner import FIXTURE

IDS = ["one", "two", "three"]
NEW_READER = {"model": "fake", "input_tokens": 9}


def line(question_id):
    """A line of a results file. Its notes are in search order, not in time order."""
    return {
        "question_id": question_id,
        "hypothesis": f"Old answer {question_id}.",
        "version": "plain",
        "question_date": f"2023-05-20T10:00:0{IDS.index(question_id)}",
        "search_time": "2023-05-20T18:30:00",
        "sessions": [{"label": "s01", "session_id": "answer_1"}],
        "retrieved": [
            {"id": 2, "text": f"Newer {question_id}", "created_at": "2023-05-02T00:00:00"},
            {"id": 1, "text": f"Older {question_id}", "created_at": "2023-05-01T00:00:00"},
        ],
        "reader": {"model": "fake", "input_tokens": 1},
    }


class FakeReader:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def read(self, question, question_date, notes):
        self.calls.append((question, question_date, copy.deepcopy(notes)))
        if question == self.fail_on:
            raise RuntimeError("the reader failed")
        return f"New answer to {question}", dict(NEW_READER)


class RereadTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.results = write_lines(self.folder / "plain.jsonl", map(line, IDS))
        self.before = self.results.read_bytes()
        self.out = self.folder / "new" / "reread.jsonl"
        # In another order than the results file.
        questions = [{**FIXTURE, "question_id": i, "question": f"Question {i}?"} for i in IDS]
        self.data_file = self.folder / "data.json"
        self.data_file.write_text(json.dumps(questions[::-1]), encoding="utf-8")

    def reread(self, reader=None):
        self.reader = reader or FakeReader()
        self.printed = io.StringIO()
        with contextlib.redirect_stdout(self.printed):
            return reread_all(self.results, self.out, 2, self.reader.read, self.data_file)

    def written(self):
        lines = map(json.loads, self.out.read_text(encoding="utf-8").splitlines())
        return {line["question_id"]: line for line in lines}

    def test_only_the_answer_and_the_reader_change(self):
        self.assertEqual(self.reread(), (3, 0, 0))
        self.assertEqual(
            self.written(),
            {
                i: {
                    **line(i),
                    "hypothesis": f"New answer to Question {i}?",
                    "reader": NEW_READER,
                    "reread_from": str(self.results),
                }
                for i in IDS
            },
        )
        self.assertEqual(self.results.read_bytes(), self.before)

    def test_the_reader_gets_the_question_its_date_and_the_notes_in_order(self):
        self.reread()
        self.assertEqual(
            sorted(self.reader.calls),
            sorted((f"Question {i}?", line(i)["question_date"], line(i)["retrieved"]) for i in IDS),
        )

    def test_questions_already_written_are_skipped(self):
        self.out.parent.mkdir()
        write_lines(self.out, [{**line("two"), "hypothesis": "Kept."}])
        self.assertEqual(self.reread(), (2, 1, 0))
        self.assertEqual(sorted(call[0] for call in self.reader.calls),
                         ["Question one?", "Question three?"])
        self.assertEqual(self.written()["two"]["hypothesis"], "Kept.")
        self.assertEqual(self.reread(), (0, 3, 0))
        self.assertEqual(self.reader.calls, [])

    def test_a_question_that_fails_is_not_written_and_the_others_are(self):
        self.assertEqual(self.reread(FakeReader(fail_on="Question one?")), (2, 0, 1))
        self.assertEqual(sorted(self.written()), ["three", "two"])
        self.assertIn("FAILED one: RuntimeError: the reader failed", self.printed.getvalue())
        self.assertEqual(self.reread(), (1, 2, 0))
        self.assertEqual(sorted(self.written()), sorted(IDS))

    def test_the_results_file_cannot_be_its_own_output(self):
        self.out = self.results
        with self.assertRaisesRegex(ValueError, "the same file"):
            self.reread()
        self.assertEqual(self.results.read_bytes(), self.before)


class CommandTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name) / "plain.jsonl"
        self.args = ["--results", str(self.results), "--out", str(self.results) + ".new"]

    def test_the_exit_code_is_1_if_any_question_failed(self):
        write_lines(self.results, [line("one")])
        for counts, code in [((1, 2, 0), 0), ((1, 2, 3), 1)]:
            with (
                mock.patch("eval.runner.reread.reread_all", return_value=counts),
                mock.patch("eval.runner.reread.make_reader"),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(main(self.args), code)

    def test_test_set_questions_are_refused(self):
        test_ids = (REPO_ROOT / "eval" / "splits" / "test.txt").read_text(encoding="utf-8").split()
        write_lines(self.results, [{**line("one"), "question_id": test_ids[0]}])
        printed = io.StringIO()
        with contextlib.redirect_stderr(printed), self.assertRaises(SystemExit):
            main(self.args)
        self.assertIn("test-set questions need --allow-test", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
