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
from eval.runner.run import VARIANTS, VERSIONS
from eval.stats.common import KINDS, Verdicts
from eval.stats.reads import READS, VersionRun, load_run, results_file, signed, verdicts_file
from eval.stats.version import (
    forgotten_evidence,
    old_value_replaced,
    split_wrongly,
    stale_evidence,
    summarise_version,
)
from eval.stats.versus import (
    bootstrap_range,
    compare_folders,
    different_notes,
    overall_difference,
    run_names,
    versus,
)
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
        "notes": {"active": total - faded, "faded": faded, "merged": 0, "superseded": 0,
                  "removed": 0, "total": total},
        # By default every message that produced a note still has an active one.
        "active_messages": {"s01": [1, 2, 4], "s02": [1, 3], "s03": [3]} if active is None else active,
        "reinforcement": {
            "search": {"touches": search[0], "strength_added": search[1],
                       "similarity_bands": search[2] or {}},
            "repeat": {"touches": repeat[0], "strength_added": repeat[1]},
        },
    }


def hidden(messages, by_messages, status="superseded", by_status="active", id=5, by_id=9):
    """A note consolidation hid, as the stats list it, with the note that hid it."""
    return {"id": id, "status": status, "source_messages": list(messages),
            "hidden_by": {"id": by_id, "status": by_status, "source_messages": list(by_messages)}}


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
    """The evidence message is s02:3 unless the evidence is another chat."""

    def split(self, active, evidence, kind):
        line = result("q1", memory=memory(active))
        forgotten = forgotten_evidence(line, question("q1", kind, evidence))
        return [m.id for m in forgotten.wrongly], [m.id for m in forgotten.old_values]

    def forgotten(self, active, evidence=("answer_1",)):
        wrongly, old_values = self.split(active, evidence, MULTI)
        self.assertEqual(old_values, [])
        return wrongly

    def test_a_message_with_an_active_note_is_not_forgotten(self):
        self.assertEqual(self.forgotten({"s02": [1, 3]}), [])

    def test_a_message_without_an_active_note_is_forgotten(self):
        self.assertEqual(self.forgotten({"s01": [3], "s02": [1]}), ["s02:3"])
        self.assertEqual(self.forgotten({}), ["s02:3"])

    def test_a_message_that_never_had_a_note_is_not_forgotten(self):
        # s03:2 and s03:3 are evidence, and only s03:3 produced a note.
        self.assertEqual(self.forgotten({}, ("answer_2",)), ["s03:3"])
        self.assertEqual(self.forgotten({"s03": [3]}, ("answer_2",)), [])

    def test_on_a_knowledge_update_question_only_the_latest_chat_is_wrongly_forgotten(self):
        # s02 holds the old value, in s02:3, and s03 the new one, in s03:3.
        old_and_new = ("answer_2", "answer_1")  # not in time order
        for active, wrongly, old_values in [
            ({"s02": [3], "s03": [3]}, [], []),
            ({"s03": [3]}, [], ["s02:3"]),
            ({"s02": [3]}, ["s03:3"], []),
            ({}, ["s03:3"], ["s02:3"]),
        ]:
            with self.subTest(active):
                self.assertEqual(
                    self.split(active, old_and_new, UPDATE), (wrongly, old_values)
                )
        # With one evidence chat there is no old value.
        self.assertEqual(self.split({}, ("answer_1",), UPDATE), (["s02:3"], []))

    def test_on_any_other_question_no_chat_holds_an_old_value(self):
        for kind in KINDS:
            if kind != UPDATE:
                self.assertEqual(
                    self.split({}, ("answer_1", "answer_2"), kind), (["s02:3", "s03:3"], [])
                )


class WronglyForgottenSplitTest(unittest.TestCase):
    """s02:3 is the evidence message, and it has no active note left."""

    def split(self, *notes):
        line = result("q1", memory={**memory({"s02": [1]}), "hidden_notes": list(notes)})
        forgotten = forgotten_evidence(line, question("q1", MULTI))
        no_note, replaced = split_wrongly(line, forgotten)
        return [m.id for m in no_note], [m.id for m in replaced]

    def test_a_note_superseded_by_an_active_note_is_replaced_by_an_update(self):
        self.assertEqual(self.split(hidden(["s01:1", "s02:3"], ["s05:2"])), ([], ["s02:3"]))

    def test_otherwise_no_note_is_left(self):
        for name, notes in [
            ("nothing hidden", []),
            ("a note of another message", [hidden(["s02:1"], ["s05:2"])]),
            ("superseded by a note no longer active",
             [hidden(["s02:3"], ["s05:2"], by_status="faded")]),
            ("removed", [hidden(["s02:3"], ["s05:2"], status="removed")]),
            ("merged into a note no longer active",
             [hidden(["s02:3"], ["s05:2", "s02:3"], status="merged", by_status="superseded")]),
        ]:
            with self.subTest(name):
                self.assertEqual(self.split(*notes), (["s02:3"], []))

    def test_a_file_without_hidden_notes_has_none_replaced(self):
        line = result("q1", memory=memory({"s02": [1]}))
        forgotten = forgotten_evidence(line, question("q1", MULTI))
        self.assertEqual(split_wrongly(line, forgotten), (forgotten.wrongly, []))

    def test_in_the_summary_with_the_replaced_message_listed(self):
        replaced = {"memory": {**memory({"s02": [1]}),
                               "hidden_notes": [hidden(["s02:3"], ["s05:2", "s05:4"], id=7, by_id=8)]}}
        lost = {"memory": memory({"s02": [1]})}
        version = run("consolidate", 3, u1=replaced, u2=lost)
        text = section(summarise_version(version, KEY), "Forgotten evidence")
        self.assertEqual(row_of(text, USER), ["2", "1.000 (2)", "0.500 (1)", "0.500 (1)", "2 of 2"])
        self.assertIn(
            "- `u1`, s02:3: note 7 superseded by note 8, made from s05:2, s05:4", text
        )


class OldValueReplacedTest(unittest.TestCase):
    """The old value is s02:3, in answer_1's chat, and the new one s03:3, in answer_2's: the
    latest. s03:2 is evidence too, but produced no note."""

    def replaced(self, *notes, kind=UPDATE, evidence=("answer_2", "answer_1")):
        line = result("q1", memory={**memory(), "hidden_notes": list(notes)})
        return old_value_replaced(line, question("q1", kind, evidence))

    def test_counted_when_the_latest_chats_evidence_note_hides_the_old_value(self):
        self.assertTrue(self.replaced(hidden(["s02:3"], ["s03:3"])))
        self.assertTrue(self.replaced(hidden(["s02:1", "s02:3"], ["s03:1", "s03:2"])))
        self.assertTrue(self.replaced(hidden(["s02:3"], ["s03:3"], status="removed")))

    def test_not_when_some_other_note_hides_it(self):
        for name, note in [
            ("a note of another message of the latest chat", hidden(["s02:3"], ["s03:1"])),
            ("a note of another chat", hidden(["s02:3"], ["s01:1"])),
            ("a note of the old value's own chat", hidden(["s02:3"], ["s02:4"])),
        ]:
            with self.subTest(name):
                self.assertFalse(self.replaced(note))

    def test_not_when_the_hidden_note_is_not_the_old_value(self):
        self.assertFalse(self.replaced(hidden(["s02:1"], ["s03:3"])))

    def test_not_when_the_old_value_was_merged(self):
        self.assertFalse(self.replaced(hidden(["s02:3"], ["s03:3", "s02:3"], status="merged")))

    def test_never_with_one_evidence_chat_on_other_kinds_or_without_hidden_notes(self):
        note = hidden(["s02:3"], ["s03:3"])
        self.assertFalse(self.replaced(note, evidence=("answer_1",)))
        self.assertFalse(self.replaced(note, kind=MULTI))
        line = result("q1", memory=memory())
        self.assertFalse(old_value_replaced(line, question("q1", UPDATE, ("answer_1", "answer_2"))))

    def test_in_the_summary_and_the_comparison(self):
        key = {**KEY, "k1": question("k1", UPDATE, ("answer_1", "answer_2"))}
        k1 = {"memory": {**memory(), "hidden_notes": [hidden(["s02:3"], ["s03:3"])]}}
        consolidate = run("consolidate", 3, k1=k1)
        text = section(summarise_version(consolidate, key), "Stale evidence")
        # Every question here returns a note from s02:3, so k1 is stale too.
        self.assertEqual(row_of(text, UPDATE), ["1", "1", "1.000 (1)", "1.000 (1)"])
        self.assertIn("- Old value replaced: `k1`", text)
        text = section(versus(run("plain", 2), consolidate, key), "Stale evidence")
        self.assertIn("Old value replaced with consolidate, counted by note: `k1`", text)


class StaleEvidenceTest(unittest.TestCase):
    """s02:3 is the evidence message of answer_1, and s03:2 and s03:3 those of answer_2."""

    def stale(self, returned, kind=UPDATE, evidence=("answer_2", "answer_1")):
        line = result("q1", returned)
        return stale_evidence(line, question("q1", kind, evidence))

    def test_a_note_from_the_older_evidence_chat_is_stale(self):
        # answer_1 (s02) is older than answer_2 (s03), whichever order the data lists them in.
        for evidence in (("answer_1", "answer_2"), ("answer_2", "answer_1")):
            with self.subTest(evidence):
                self.assertTrue(self.stale([["s03:3"], ["s02:3"]], evidence=evidence))
                self.assertTrue(self.stale([["s01:1", "s02:3"]], evidence=evidence))

    def test_a_note_from_the_latest_evidence_chat_is_not(self):
        self.assertFalse(self.stale([["s03:2"], ["s03:3"]]))

    def test_a_note_from_another_message_of_the_older_chat_is_not(self):
        self.assertFalse(self.stale([["s02:1"], ["s02:4"]]))

    def test_nothing_returned_is_not(self):
        self.assertFalse(self.stale([]))

    def test_there_is_no_old_value_with_one_evidence_chat_or_on_other_kinds(self):
        self.assertFalse(self.stale([["s02:3"]], evidence=("answer_1",)))
        for kind in KINDS:
            if kind != UPDATE:
                with self.subTest(kind):
                    self.assertFalse(self.stale([["s02:3"]], kind=kind))

    def test_in_the_summary_and_the_comparison(self):
        key = {
            **KEY,
            "k1": question("k1", UPDATE, ("answer_1", "answer_2")),
            "k2": question("k2", UPDATE, ("answer_1", "answer_2")),
            "k2_abs": question("k2_abs", UPDATE, ("answer_1", "answer_2")),
        }
        rows = COMPARED + [("k2", UPDATE, 3, 3), ("k2_abs", UPDATE, 3, 3)]
        def returned(message):
            label = message.split(":")[0]
            return {"retrieved": [{"text": message, "source_sessions": [label],
                                   "source_messages": [message]}]}

        stale, new = returned("s02:3"), returned("s03:3")
        with mock.patch(f"{__name__}.COMPARED", rows):
            # k1's old value is returned by both, k2's by plain only, and k2_abs does not count.
            plain = run("plain", 2, k1=stale, k2=stale, k2_abs=stale)
            decay = run("decay", 3, k1=stale, k2=new, k2_abs=new)
        text = section(summarise_version(plain, key), "Stale evidence")
        self.assertEqual(row_of(text, UPDATE), ["2", "2", "1.000 (2)", "0.000 (0)"])
        self.assertIn("- Old value replaced: none", text)
        text = section(versus(plain, decay, key), "Stale evidence")
        self.assertEqual(row_of(text, "plain"), ["2", "1.000 (2)"])
        self.assertEqual(row_of(text, "decay"), ["2", "0.500 (1)"])
        self.assertIn("No longer returned with decay: `k2`", text)
        self.assertIn("Returned only with decay: none", text)
        self.assertIn("Old value replaced with decay, counted by note: none", text)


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

    def test_forgotten_evidence(self):
        lost = {"memory": memory({"s01": [1]})}
        decay = run("decay", 2, u1=lost, u3_abs=lost)  # the unanswerable one does not count
        text = section(summarise_version(decay, KEY), "Forgotten evidence")
        # Wrongly forgotten, no note left, replaced by an update, and the messages.
        self.assertEqual(row_of(text, USER), ["2", "0.500 (1)", "0.500 (1)", "0.000 (0)", "1 of 2"])
        self.assertEqual(
            row_of(text, "**Overall**"), ["5", "0.200 (1)", "0.200 (1)", "0.000 (0)", "1 of 5"]
        )
        self.assertIn("The messages replaced by an update:\n\nNone.", text)

    def test_old_values_are_counted_apart(self):
        key = {**KEY, "k1": question("k1", UPDATE, ("answer_1", "answer_2"))}
        decay = run("decay", 2, k1={"memory": memory({"s03": [3]})})  # the old value is lost
        text = section(summarise_version(decay, key), "Forgotten evidence")
        wrongly, old_values = text.split("Old value forgotten")
        self.assertEqual(row_of(wrongly, UPDATE), ["1", *["0.000 (0)"] * 3, "0 of 1"])
        self.assertEqual(row_of(wrongly, "**Overall**"), ["5", *["0.000 (0)"] * 3, "0 of 5"])
        self.assertEqual(row_of(old_values, UPDATE), ["1", "1.000 (1)", "1 of 1"])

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

    def test_consolidation(self):
        def labels(received, applied, because=None, similarities=(), dropped=0):
            return {"received": received, "dropped": dropped, "applied": applied,
                    "skipped": received - dropped - applied, "skipped_because": because or {},
                    "applied_similarities": list(similarities)}

        def consolidated(same, updates, merged=0, superseded=0, removed=0):
            stats = memory(total=10)
            stats["notes"] = {"total": 10, "active": 10 - merged - superseded - removed,
                              "merged": merged, "superseded": superseded, "removed": removed,
                              "faded": 0}
            stats["consolidation"] = {"SAME": same, "UPDATES": updates,
                                      "REMOVES": labels(0, 0)}
            return {"memory": stats}

        nothing = labels(0, 0)
        version = run(
            "consolidate", 2,
            u1=consolidated(labels(3, 2, {"older note not active": 1}, (0.7, 0.9)),
                            labels(3, 1, similarities=(0.8,), dropped=2), merged=2, superseded=1),
            u2=consolidated(labels(2, 1, {"merged into a more similar note": 1}, (0.6,)),
                            nothing, merged=1),
            u3_abs=consolidated(nothing, nothing),
        )
        text = section(summarise_version(version, KEY), "Consolidation")
        self.assertEqual(row_of(text, "SAME"), [
            "5", "0", "3", "2", "merged into a more similar note: 1; older note not active: 1"])
        self.assertEqual(row_of(text, "UPDATES"), ["3", "2", "1", "0", ""])
        self.assertIn("Pairs dropped: 2 of 8 (0.250).", text)
        self.assertEqual(row_of(text, USER), ["3", "10.0", "8.7", "1.0", "0.3", "0.0", "0.0"])
        similarity = text.split("similarity of the two notes")[1]
        self.assertEqual(row_of(similarity, "SAME"), ["3", "0.620", "0.700", "0.860"])
        self.assertEqual(row_of(similarity, "REMOVES"), ["0", "nan", "nan", "nan"])

    def test_no_consolidation_section_without_labels(self):
        self.assertNotIn("## Consolidation", summarise_version(run("plain", 2), KEY))

    def test_no_reinforcement_section_without_touches(self):
        self.assertNotIn("Reinforcement", summarise_version(run("plain", 2), KEY))


class VersusTest(unittest.TestCase):
    def test_differences(self):
        text = versus(run("plain", 2), run("decay", 3), KEY)
        # Differences: 0, -2/3 and +1/3; +2/3 and 0; 0.
        user, overall = row_of(text, USER), row_of(text, "**Overall**")
        self.assertEqual(user[:4], ["3", "0.667", "0.556", "**-0.111**"])
        self.assertEqual(user[5:], ["1", "1", "1"])
        self.assertEqual(overall[:4], ["6", "0.500", "0.556", "**+0.056**"])
        self.assertEqual(overall[5:], ["2", "1", "3"])
        # In order of id: k1, m1, m2, u1, u2, u3_abs.
        low, high = bootstrap_range([0, 2 / 3, 0, 0, -2 / 3, 1 / 3])
        self.assertEqual(overall[4], f"{low:+.3f} to {high:+.3f}")

    def test_differences_by_what_was_forgotten(self):
        key = {**KEY, "k1": question("k1", UPDATE, ("answer_1", "answer_2"))}
        decay = run(
            "decay", 3,
            u2={"memory": memory({"s03": [3]}, faded=4)},  # evidence lost: 3 to 1
            k1={"memory": memory({"s03": [3]}, faded=2)},  # the old value lost: 0 to 0
            m1={"memory": memory(faded=1)},  # other notes lost: 1 to 3
            # evidence replaced by an update: 2 to 2
            m2={"memory": {**memory({"s02": [1]}, faded=1),
                           "hidden_notes": [hidden(["s02:3"], ["s03:1"])]}},
            u3_abs={"memory": memory({}, faded=10)},  # unanswerable: 0 to 1
        )
        text = section(versus(run("plain", 2), decay, key), "Difference by what was forgotten")
        rows = {
            label: row_of(text, label)
            for label in ("Evidence wrongly forgotten, no note left",
                          "Evidence wrongly forgotten, replaced by an update", "Old value forgotten",
                          "Notes forgotten, but no evidence", "Every note still active")
        }
        self.assertEqual({label: (row[0], row[3], row[5:]) for label, row in rows.items()}, {
            "Evidence wrongly forgotten, no note left": ("1", "**-0.667**", ["0", "1", "0"]),
            "Evidence wrongly forgotten, replaced by an update": ("1", "**+0.000**", ["0", "0", "1"]),
            "Old value forgotten": ("1", "**+0.000**", ["0", "0", "1"]),
            "Notes forgotten, but no evidence": ("2", "**+0.500**", ["2", "0", "0"]),
            "Every note still active": ("1", "**+0.000**", ["0", "0", "1"]),
        })

    def test_nothing_about_forgetting_when_every_note_is_active(self):
        text = versus(run("plain", 2), run("reinforce", 3), KEY)
        self.assertNotIn("what was forgotten", text)

    def test_the_order_of_the_lines_does_not_matter(self):
        self.assertEqual(
            versus(run("plain", 2), run("decay", 3), KEY),
            versus(run("plain", 2, order=-1), run("decay", 3, order=-1), KEY),
        )

    def test_every_changed_question_is_listed_with_the_largest_falls_first(self):
        text = section(versus(run("plain", 2), run("decay", 3), KEY),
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
            versus(plain, fewer, KEY)
        other_judge = [Verdicts("judge-2", read.correct) for read in decay.verdicts]
        with self.assertRaisesRegex(ValueError, "different models"):
            versus(plain, VersionRun("decay", decay.results, other_judge), KEY)


class VersusAnyRunTest(unittest.TestCase):
    """From task 4.1, any run is compared with any other, as a version is with plain."""

    def test_the_base_can_be_any_run(self):
        text = versus(run("decay", 2), run("decay-half-life-42", 3), KEY)
        self.assertTrue(text.startswith("# decay-half-life-42 against decay\n"))
        self.assertIn("score minus decay's", text)
        self.assertIn("| Kind | Questions | decay | decay-half-life-42 | Difference |", text)
        # The same numbers as against plain.
        self.assertEqual(row_of(text, "**Overall**"),
                         row_of(versus(run("plain", 2), run("decay", 3), KEY), "**Overall**"))

    def test_two_runs_of_one_version_need_other_names(self):
        with self.assertRaisesRegex(ValueError, "both runs are named reinforce"):
            versus(run("reinforce", 2), run("reinforce", 3), KEY)
        text = versus(run("reinforce", 2), run("reinforce", 3), KEY,
                      names=("reinforce", "tuning/reinforce"))
        self.assertTrue(text.startswith("# tuning/reinforce against reinforce\n"))
        stale = section(text, "Stale evidence")
        self.assertEqual(row_of(stale, "reinforce"), ["1", "0.000 (0)"])
        self.assertEqual(row_of(stale, "tuning/reinforce"), ["1", "0.000 (0)"])

    def test_the_overall_difference_and_its_range(self):
        difference, low, high = overall_difference(run("plain", 2), run("decay", 3))
        self.assertAlmostEqual(difference, 1 / 18)
        # In order of id: k1, m1, m2, u1, u2, u3_abs.
        expected = bootstrap_range([0, 2 / 3, 0, 0, -2 / 3, 1 / 3])
        self.assertAlmostEqual(low, expected[0])
        self.assertAlmostEqual(high, expected[1])

    def test_runs_are_named_by_version_or_by_folder_under_results_dev(self):
        dev = Path("/x/results/dev")
        self.assertEqual(run_names(dev / "decay", dev / "tuning/decay-half-life-42",
                                   ("decay", "decay-half-life-42")),
                         ("decay", "decay-half-life-42"))
        self.assertEqual(run_names(dev / "all", dev / "tuning/all", ("all", "all")),
                         ("all", "tuning/all"))
        self.assertEqual(run_names(Path("/y/all"), dev / "tuning/all", ("all", "all")),
                         ("/y/all", "tuning/all"))


class FolderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write_run(self, name, column=2, folder=None, **changes):
        """The six files of a run of version `name`, in a folder of that name unless `folder`
        gives another. `changes` gives other fields for a read's lines."""
        folder = self.folder / (folder or name)
        folder.mkdir(parents=True)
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
        self.assertFalse((decay / "vs-base.md").exists())

    def test_the_comparison_with_the_base_run(self):
        self.data_file.write_text(json.dumps(list(KEY.values())), encoding="utf-8")
        plain, decay = self.write_run("plain"), self.write_run("decay", column=3)
        check = self.write_run("decay-half-life-42", folder="results/dev/tuning/decay-half-life-42")
        later = self.write_run("decay", folder="results/dev/tuning/decay")
        with contextlib.redirect_stdout(io.StringIO()):
            write_summary(check, self.data_file, plain, base_folder=decay)
            write_summary(later, self.data_file, plain, base_folder=decay)
        self.assertTrue((check / "vs-base.md").read_text(encoding="utf-8").startswith(
            "# decay-half-life-42 against decay\n"))
        # Two runs of one version are named by their folders.
        self.assertTrue((later / "vs-base.md").read_text(encoding="utf-8").startswith(
            f"# tuning/decay against {decay}\n"))
        self.assertEqual(compare_folders(decay, check, self.data_file),
                         (check / "vs-base.md").read_text(encoding="utf-8"))

    def test_a_base_run_of_another_version_is_refused(self):
        self.data_file.write_text(json.dumps(list(KEY.values())), encoding="utf-8")
        plain = self.write_run("plain")
        check = self.write_run("reinforce-min-similarity-0.4")
        with self.assertRaisesRegex(ValueError, "compared with reinforce, but .* holds plain"):
            write_summary(check, self.data_file, plain, base_folder=plain)
        decay = self.write_run("decay")
        with self.assertRaisesRegex(ValueError, "compared with decay, but .* holds plain"):
            write_summary(decay, self.data_file, plain, base_folder=plain)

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

    def run_main(self, *args):
        """eval.dev's command, with what it would run and write recorded."""
        calls = {}
        with (
            mock.patch("eval.dev.make_reads",
                       side_effect=lambda folder, name, *_: calls.update(reads=(folder, name))),
            mock.patch("eval.dev.make_reader"),
            mock.patch("eval.dev.judge"),
            mock.patch("eval.dev.write_summary",
                       side_effect=lambda folder, **kw: calls.update(summary=(folder, kw))),
        ):
            code = main(list(args))
        return code, calls

    def test_a_variant_runs_in_its_own_folder_under_tuning(self):
        base = self.write_run("decay")
        code, calls = self.run_main("--variant", "decay-half-life-84", "--base", str(base))
        folder = Path("results/dev/tuning/decay-half-life-84")
        self.assertEqual(code, 0)
        self.assertEqual(calls["reads"], (folder, "decay-half-life-84"))
        self.assertEqual(calls["summary"], (folder, {"base_folder": base}))

    def test_a_wrong_base_is_refused_before_anything_is_run(self):
        plain = self.write_run("plain")
        printed = io.StringIO()
        with contextlib.redirect_stderr(printed), self.assertRaises(SystemExit):
            self.run_main("--variant", "decay-half-life-42", "--base", str(plain))
        self.assertIn("compared with decay, but", printed.getvalue())

    def test_a_variant_is_not_a_version(self):
        printed = io.StringIO()
        for args in (["--version", "decay-half-life-42"],
                     ["--variant", "decay"],
                     ["--version", "decay", "--variant", "decay-half-life-42"]):
            with (self.subTest(args), contextlib.redirect_stderr(printed),
                  self.assertRaises(SystemExit)):
                self.run_main(*args)
        self.assertEqual(set(VARIANTS) & set(VERSIONS), set())


if __name__ == "__main__":
    unittest.main()
