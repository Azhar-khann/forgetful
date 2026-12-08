import contextlib
import io
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eval.dev import DEV_IDS_FILE, DevRunError, is_judged, judge, main, make_reads, write_summary
from eval.runner.run import VERSIONS
from eval.stats.common import KINDS, Verdicts
from eval.stats.reads import READS, VersionRun, load_run, results_file, signed, verdicts_file
from eval.stats.version import forgotten_messages, summarise_version
from eval.stats.versus import bootstrap_range, different_notes, versus_plain
from eval.tests.stats_files import judged, question, result, write_lines
from eval.tests.test_runner import FIXTURE, TEST_IDS, FakeReader, FakeService

USER, PREFERENCE, ASSISTANT, MULTI, TEMPORAL, UPDATE = KINDS

# Question id, kind, and how many of the three reads were right with plain and with decay.
COMPARED = [
    ("u1", USER, 3, 3),
    ("u2", USER, 3, 1),
    ("u3_abs", USER, 0, 1),
    ("m1", MULTI, 1, 3),
    ("m2", MULTI, 2, 2),
    ("k1", UPDATE, 0, 0),
]
KEY = {question_id: question(question_id, kind) for question_id, kind, *_ in COMPARED}


def memory(active=None, faded=0, total=10, search=(0, 0.0, None), repeat=(0, 0.0)):
    """A memory's stats. `search` gives the touches, the strength added and the bands."""
    return {
        "clock": "2023-05-20T10:00:00",
        "notes": {"active": total - faded, "faded": faded, "total": total},
        # By default every message that produced a note still has an active one.
        "active_messages": {"s01": [1, 2, 4], "s02": [1, 3], "s03": [3]} if active is None else active,
        "reinforcement": {
            "search": {"touches": search[0], "strength_added": search[1],
                       "similarity_bands": search[2] or {}},
            "repeat": {"touches": repeat[0], "strength_added": repeat[1]},
        },
    }


def run(version, column, order=1, **lines):
    """A run in which each question has the given number of reads right, the first ones.
    `lines` gives other fields for a question's line."""
    rows = COMPARED[::order]
    results = {
        row[0]: result(row[0], [["s02:3"]], **{"version": version, "memory": memory(),
                                               **lines.get(row[0], {})})
        for row in rows
    }
    for line in results.values():
        for note in line["retrieved"]:
            note.setdefault("text", "A note.")
    verdicts = [Verdicts("judge-1", {row[0]: row[column] > i for row in rows}) for i in range(3)]
    return VersionRun(version, results, verdicts)


def row_of(text, label):
    """The cells of the first table row with this label."""
    line = next(line for line in text.splitlines() if line.startswith(f"| {label} |"))
    return [cell.strip() for cell in line.strip("|").split("|")][1:]


def section(text, title):
    return re.search(rf"^## {title}\n(.*?)(?=^## |\Z)", text, re.M | re.S)[1]


class ScoreTest(unittest.TestCase):
    def test_a_question_scores_the_share_of_its_reads_judged_right(self):
        plain = run("plain", 2)
        self.assertEqual([plain.score(i) for i in ("k1", "m1", "m2", "u1")], [0, 1 / 3, 2 / 3, 1])
        self.assertEqual([plain.right(i) for i in ("k1", "m1", "m2", "u1")], [0, 1, 2, 3])


    def test_a_tiny_negative_number_is_not_shown_as_minus_zero(self):
        self.assertEqual([signed(v) for v in (-1e-17, 0.0, -0.0004, -0.0006, 0.1)],
                         ["+0.000", "+0.000", "+0.000", "-0.001", "+0.100"])


class BootstrapTest(unittest.TestCase):
    VALUES = [(i * 37 % 101) / 101 - 0.45 for i in range(60)]

    def test_the_range_is_always_the_same(self):
        low, high = bootstrap_range(self.VALUES)
        self.assertEqual((low, high), bootstrap_range(self.VALUES))
        # Pinned, so that a change to the method or the seed shows.
        self.assertAlmostEqual(low, -0.0308622112, places=9)
        self.assertAlmostEqual(high, 0.1127062706, places=9)

    def test_another_seed_gives_almost_the_same_range(self):
        one, two = bootstrap_range(self.VALUES), bootstrap_range(self.VALUES, seed=1)
        self.assertNotEqual(one, two)
        for a, b in zip(one, two, strict=True):
            self.assertAlmostEqual(a, b, delta=0.005)

    def test_the_range_agrees_with_the_usual_formula(self):
        # 100 values, 30 of them 1 and the others 0: 0.3 ± 1.96 × √(0.3 × 0.7 / 100).
        low, high = bootstrap_range([1.0] * 30 + [0.0] * 70)
        self.assertAlmostEqual(low, 0.3 - 1.96 * 0.0458, delta=0.011)
        self.assertAlmostEqual(high, 0.3 + 1.96 * 0.0458, delta=0.011)

    def test_values_that_are_all_the_same_have_no_range(self):
        for bound in bootstrap_range([1 / 3] * 20):
            self.assertAlmostEqual(bound, 1 / 3)


class ForgottenTest(unittest.TestCase):
    """k1's evidence message is s02:3 unless its evidence is another chat."""

    def forgotten(self, active, evidence=("answer_1",)):
        line = result("k1", memory=memory(active))
        return [m.id for m in forgotten_messages(line, question("k1", UPDATE, evidence))]

    def test_a_message_with_an_active_note_is_not_forgotten(self):
        self.assertEqual(self.forgotten({"s02": [1, 3]}), [])

    def test_a_message_without_an_active_note_is_forgotten(self):
        self.assertEqual(self.forgotten({"s01": [3], "s02": [1]}), ["s02:3"])
        self.assertEqual(self.forgotten({}), ["s02:3"])

    def test_a_message_that_never_had_a_note_is_not_forgotten(self):
        # s03:2 and s03:3 are evidence, and only s03:3 produced a note.
        self.assertEqual(self.forgotten({}, ("answer_2",)), ["s03:3"])
        self.assertEqual(self.forgotten({"s03": [3]}, ("answer_2",)), [])


class SummaryTest(unittest.TestCase):
    def test_accuracy(self):
        text = section(summarise_version(run("plain", 2), KEY), "Accuracy")
        # (3 + 3 + 0) / 9, and then each read on its own.
        self.assertEqual(row_of(text, USER), ["3", "**0.667**", "0.667", "0.667", "0.667"])
        self.assertEqual(row_of(text, MULTI), ["2", "**0.500**", "1.000", "0.500", "0.000"])
        self.assertEqual(row_of(text, "**Overall**"), ["6", "**0.500**", "0.667", "0.500", "0.333"])
        self.assertEqual(row_of(text, "**Unanswerable questions**")[:2], ["1", "**0.000**"])

    def test_notes(self):
        decay = run("decay", 2, u1={"memory": memory(faded=6, total=12)},
                    u2={"memory": memory(faded=0, total=9)},
                    u3_abs={"memory": memory(faded=3, total=9)})
        text = section(summarise_version(decay, KEY), "Notes per question")
        self.assertEqual(row_of(text, USER), ["3", "10.0", "7.0", "3.0", "6", "2"])
        self.assertEqual(row_of(text, MULTI), ["2", "10.0", "10.0", "0.0", "0", "0"])

    def test_wrongly_forgotten(self):
        lost = {"memory": memory({"s01": [1]})}
        decay = run("decay", 2, u1=lost, u3_abs=lost)  # the unanswerable one does not count
        text = section(summarise_version(decay, KEY), "Wrongly forgotten")
        self.assertEqual(row_of(text, USER), ["2", "0.500 (1)", "1 of 2"])
        self.assertEqual(row_of(text, "**Overall**"), ["5", "0.200 (1)", "1 of 5"])

    def test_reinforcement(self):
        touched = {
            "u1": {"memory": memory(search=(10, 1.0, {"0.9": 1, "0.3": 7, "-0.1": 2}),
                                    repeat=(2, 1.0))},
            "m1": {"memory": memory(search=(5, 0.5, {"0.3": 5}), repeat=(1, 0.5))},
        }
        text = section(summarise_version(run("reinforce", 2, **touched), KEY), "Reinforcement")
        self.assertEqual(row_of(text, "By search"), ["15", "2.5", "1.5", "0.2", "0.500"])
        self.assertEqual(row_of(text, "By repeat"), ["3", "0.5", "1.5", "0.2", "0.500"])
        self.assertEqual(row_of(text, "0.3 to 0.4"), ["12", "0.800"])
        bands = re.findall(r"^\| (-?[\d.]+ to -?[\d.]+) ", text, re.M)
        self.assertEqual(bands, ["-0.1 to 0.0", "0.3 to 0.4", "0.9 to 1.0"])

    def test_no_reinforcement_section_without_touches(self):
        self.assertNotIn("Reinforcement", summarise_version(run("plain", 2), KEY))


class VersusTest(unittest.TestCase):
    def test_differences(self):
        text = versus_plain(run("plain", 2), run("decay", 3), KEY)
        # Differences: 0, -2/3 and +1/3; +2/3 and 0; 0.
        user, overall = row_of(text, USER), row_of(text, "**Overall**")
        self.assertEqual(user[:4], ["3", "0.667", "0.556", "**-0.111**"])
        self.assertEqual(user[5:], ["1", "1", "1"])
        self.assertEqual(overall[:4], ["6", "0.500", "0.556", "**+0.056**"])
        self.assertEqual(overall[5:], ["2", "1", "3"])
        # In order of id: k1, m1, m2, u1, u2, u3_abs.
        low, high = bootstrap_range([0, 2 / 3, 0, 0, -2 / 3, 1 / 3])
        self.assertEqual(overall[4], f"{low:+.3f} to {high:+.3f}")

    def test_the_order_of_the_lines_does_not_matter(self):
        self.assertEqual(
            versus_plain(run("plain", 2), run("decay", 3), KEY),
            versus_plain(run("plain", 2, order=-1), run("decay", 3, order=-1), KEY),
        )

    def test_every_changed_question_is_listed_with_the_largest_falls_first(self):
        text = section(versus_plain(run("plain", 2), run("decay", 3), KEY),
                       "Every question whose score changed")
        ids = re.findall(r"^\| (\w+) \| (?:single|multi|temp|know)", text, re.M)
        self.assertEqual(ids, ["u2", "u3_abs", "m1"])
        self.assertEqual(row_of(text, "u2"), [USER, "3 of 3", "1 of 3", "the same"])

    def test_different_notes(self):
        def lines(**texts):
            return {i: {"retrieved": [{"text": t} for t in value]} for i, value in texts.items()}

        self.assertEqual(
            different_notes(lines(a="xyz", b="xyz", c="xyz", d="xxy"),
                            lines(a="xyz", b="xzy", c="xyw", d="xyy")),
            {"b": False, "c": True, "d": True},
        )

    def test_runs_that_cannot_be_compared_are_an_error(self):
        plain, decay = run("plain", 2), run("decay", 3)
        fewer = VersionRun("decay", dict(list(decay.results.items())[:-1]), decay.verdicts)
        with self.assertRaisesRegex(ValueError, "same questions"):
            versus_plain(plain, fewer, KEY)
        other_judge = [Verdicts("judge-2", read.correct) for read in decay.verdicts]
        with self.assertRaisesRegex(ValueError, "different models"):
            versus_plain(plain, VersionRun("decay", decay.results, other_judge), KEY)


class FolderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write_run(self, name, column=2, **changes):
        """The six files of a run. `changes` gives other fields for a read's lines."""
        folder = self.folder / name
        folder.mkdir()
        complete = run(name, column)
        for read, verdicts in zip(READS, complete.verdicts, strict=True):
            lines = [{**line, "hypothesis": f"{read} {i}", **changes.get(read, {})}
                     for i, line in complete.results.items()]
            path = write_lines(results_file(folder, read), lines)
            write_lines(verdicts_file(path), [
                judged(line, verdicts.correct[line["question_id"]]) for line in lines])
        return folder


class LoadRunTest(FolderTest):
    def test_a_run_is_loaded(self):
        loaded = load_run(self.write_run("decay"))
        self.assertEqual(loaded.version, "decay")
        self.assertEqual([loaded.right(i) for i in ("u1", "m1", "m2", "k1")], [3, 1, 2, 0])
        self.assertEqual(loaded.results["u1"]["hypothesis"], "read1 u1")

    def test_a_read_from_other_notes_is_an_error(self):
        folder = self.write_run("decay", read3={"retrieved": []})
        with self.assertRaisesRegex(ValueError, "read3.jsonl was not read from the same notes"):
            load_run(folder)

    def test_a_read_of_another_version_is_an_error(self):
        folder = self.write_run("decay", read2={"version": "plain"})
        with self.assertRaisesRegex(ValueError, "exactly one version"):
            load_run(folder)


class DevCommandTest(FolderTest):
    """eval.dev, with the service, the reader and the judge replaced."""

    def setUp(self):
        super().setUp()
        self.ids = ["one", "two"]
        self.data_file = self.folder / "data.json"
        questions = [{**FIXTURE, "question_id": i, "question": f"Question {i}?"} for i in self.ids]
        self.data_file.write_text(json.dumps(questions), encoding="utf-8")
        self.out = self.folder / "out"

    def make_reads(self, reader=None):
        self.service, self.reader = FakeService(), reader or FakeReader()
        with contextlib.redirect_stdout(io.StringIO()):
            make_reads(self.out, "decay", self.ids, 2, self.service.send, self.reader.read,
                       self.data_file)

    def lines(self, read):
        text = results_file(self.out, read).read_text(encoding="utf-8")
        return {line["question_id"]: line for line in map(json.loads, text.splitlines())}

    def test_three_reads_from_one_memory(self):
        self.make_reads()
        self.assertEqual(len(self.service.bodies("/users")), 2)  # one memory for each question
        self.assertEqual(len(self.reader.calls), 6)
        first = self.lines("read1")
        self.assertEqual(sorted(first), sorted(self.ids))
        for read in ("read2", "read3"):
            for i, line in self.lines(read).items():
                self.assertEqual(line.pop("reread_from"), str(results_file(self.out, "read1")))
                self.assertEqual(line, first[i])

        # A second run finds everything done.
        self.make_reads()
        self.assertEqual((self.service.requests, self.reader.calls), ([], []))

    def test_a_question_that_fails_stops_the_run_before_the_next_read(self):
        with self.assertRaisesRegex(DevRunError, "read1.jsonl is not complete"):
            self.make_reads(FakeReader(fail_on="Question one?"))
        self.assertFalse(results_file(self.out, "read2").exists())
        self.make_reads()
        self.assertEqual(len(self.reader.calls), 1 + 2 + 2)

    def judge(self, returncode=0, writes=True):
        path = results_file(self.out, "read1")

        def script(command, **options):
            self.command, self.env = command, options["env"]
            if writes:
                lines = self.lines("read1").values()
                write_lines(verdicts_file(path), [judged(line, True) for line in lines])
            return subprocess.CompletedProcess(command, returncode, "", "what went wrong")

        with (
            mock.patch("eval.dev.subprocess.run", side_effect=script) as ran,
            mock.patch("eval.dev.load_api_key", return_value="key"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            judge(path, self.data_file)
        return ran.call_count

    def test_the_judge_is_lunas_unchanged_script_and_runs_once(self):
        self.make_reads()
        self.assertFalse(is_judged(results_file(self.out, "read1")))
        self.assertEqual(self.judge(), 1)
        script, *arguments = self.command[1:]
        self.assertTrue(script.endswith("eval/longmemeval/evaluate_qa.py"))
        path = str(results_file(self.out, "read1"))
        self.assertEqual(arguments, ["gpt-6-luna", path, str(self.data_file)])
        self.assertEqual(self.env["OPENAI_API_KEY"], "key")
        self.assertEqual(self.judge(), 0)

    def test_a_judge_that_fails_or_stops_early_is_an_error(self):
        self.make_reads()
        for result_of_script in ({"returncode": 1}, {"writes": False}):
            verdicts_file(results_file(self.out, "read1")).unlink(missing_ok=True)
            with self.subTest(result_of_script), self.assertRaisesRegex(DevRunError, "went wrong"):
                self.judge(**result_of_script)

    def test_the_summary_and_the_comparison_are_written(self):
        self.data_file.write_text(json.dumps(list(KEY.values())), encoding="utf-8")
        plain, decay = self.write_run("plain"), self.write_run("decay", column=3)
        with contextlib.redirect_stdout(io.StringIO()):
            for folder in (plain, decay):
                write_summary(folder, self.data_file, plain)
        self.assertIn("# Summary of plain", (plain / "summary.md").read_text(encoding="utf-8"))
        self.assertIn("# Summary of decay", (decay / "summary.md").read_text(encoding="utf-8"))
        self.assertIn("# decay against plain", (decay / "vs-plain.md").read_text(encoding="utf-8"))
        self.assertFalse((plain / "vs-plain.md").exists())

    def test_only_development_questions_are_run(self):
        ids = []
        with (
            mock.patch("eval.dev.make_reads", side_effect=lambda _, __, given, *___: ids.extend(given)),
            mock.patch("eval.dev.make_reader"),
            mock.patch("eval.dev.judge"),
            mock.patch("eval.dev.write_summary"),
        ):
            self.assertEqual(main(["--version", "decay", "--out", str(self.out)]), 0)
        self.assertEqual(ids, DEV_IDS_FILE.read_text(encoding="utf-8").split())
        self.assertEqual(len(ids), 100)
        self.assertEqual(set(ids) & set(TEST_IDS), set())
        self.assertIn("decay", VERSIONS)


if __name__ == "__main__":
    unittest.main()
