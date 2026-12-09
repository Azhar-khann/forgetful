import unittest

from eval.stats.consolidation_check import (
    DROPPED,
    Decision,
    applied_decisions,
    choose,
    choose_any,
    choose_recount,
    write_decisions,
    write_dropped,
    write_question,
)
from eval.tests.stats_files import question, result

UPDATE = "knowledge-update"


def note(id, status="active", messages=(), labels=None, merged_into=None, superseded_by=None):
    return {
        "id": id,
        "text": f"Note {id}.",
        "created_at": "2023-05-01T10:00:00",
        "status": status,
        "labels": labels,
        "merged_into": merged_into,
        "superseded_by": superseded_by,
        "source_messages": list(messages),
    }


def label(candidate, relation, outcome="applied"):
    return {"candidate": candidate, "relation": relation, "reason": "Why.", "similarity": 0.7,
            "outcome": outcome}


def decision(i, relation):
    return Decision(f"q{i:03d}", UPDATE, note(1000 + i), note(i), label(i, relation))


class ChooseTest(unittest.TestCase):
    def test_up_to_10_of_each_relation_then_the_rest_from_the_others(self):
        decisions = ([decision(i, "SAME") for i in range(25)]
                     + [decision(100 + i, "UPDATES") for i in range(12)]
                     + [decision(200 + i, "REMOVES") for i in range(3)])
        chosen = choose(decisions)
        counts = {r: sum(d.label["relation"] == r for d in chosen)
                  for r in ("SAME", "UPDATES", "REMOVES")}
        self.assertEqual(len(chosen), 30)
        self.assertEqual(counts["REMOVES"], 3)
        self.assertEqual(counts["SAME"] + counts["UPDATES"], 27)
        self.assertGreaterEqual(min(counts["SAME"], counts["UPDATES"]), 10)
        self.assertEqual(len({d.question_id for d in chosen}), 30)
        # The same seed chooses the same, whatever the order given.
        self.assertEqual(choose(decisions), chosen)

    def test_fewer_than_30_are_all_taken(self):
        decisions = [decision(i, "UPDATES") for i in range(4)]
        self.assertEqual(sorted(choose(decisions), key=lambda d: d.question_id), decisions)

    def test_only_applied_labels_are_decisions(self):
        labels = [label(1, "SAME"), label(1, "UPDATES", "older note not active")]
        notes = {1: note(1), 2: note(2, labels=labels), 3: note(3, labels=[])}
        line = result("q1", memory_id="m1")
        found = applied_decisions({"q1": line}, {"q1": question("q1", UPDATE)}, {"m1": notes})
        self.assertEqual([(d.new_note["id"], d.older_note["id"]) for d in found], [(2, 1)])


class QuotesTest(unittest.TestCase):
    def quoted(self, outcome="applied", problem=None):
        labelled = {**label(1, "SAME", outcome), "quotes": {"new": "the dog food bag",
                                                           "candidate": "got their new binoculars"}}
        if problem:
            labelled["quote_problem"] = problem
        return Decision("q1", UPDATE, note(2), note(1), labelled)

    def test_decisions_show_both_quotes(self):
        text = write_decisions([self.quoted()], 1, seed=7)
        self.assertIn("with seed 7: 1 SAME, 0 UPDATES, 0 REMOVES", text)
        self.assertIn("- **Relation:** SAME, which hid the new note", text)
        self.assertIn("- **Quote from the new note:** “the dog food bag”", text)
        self.assertIn("- **Quote from the older note:** “got their new binoculars”", text)
        self.assertNotIn("Why dropped", text)
        self.assertTrue(text.rstrip().endswith("Right?"))

    def test_decisions_without_quotes_are_as_before(self):
        text = write_decisions([decision(1, "UPDATES")], 1)
        self.assertNotIn("Quote", text)
        self.assertIn("- **Reason:** Why.\n- **Similarity:** 0.700\n\nRight?", text)

    def test_dropped_pairs_are_their_own_decisions(self):
        labels = [label(1, "SAME"), label(1, "UPDATES", DROPPED)]
        notes = {1: note(1), 2: note(2, labels=labels)}
        found = applied_decisions(
            {"q1": result("q1", memory_id="m1")}, {"q1": question("q1", UPDATE)}, {"m1": notes},
            DROPPED,
        )
        self.assertEqual([d.label["relation"] for d in found], ["UPDATES"])

    def test_dropped_pairs_show_why(self):
        problem = "the new note's quote is not in note 2"
        text = write_dropped([self.quoted(DROPPED, problem)], 12, seed=7)
        self.assertIn("1 of the 12 pairs the quote check dropped", text)
        self.assertIn("- **Relation:** SAME, which would have hidden the new note", text)
        self.assertIn(f"- **Why dropped:** {problem}\n- **Similarity:** 0.700", text)
        self.assertTrue(text.rstrip().endswith("Would the label have been right?"))

    def test_up_to_30_dropped_pairs_of_any_relation(self):
        decisions = [decision(i, "SAME") for i in range(40)] + [decision(100, "UPDATES")]
        chosen = choose_any(decisions)
        self.assertEqual(len(chosen), 30)
        self.assertEqual(choose_any(decisions), chosen)  # the same seed chooses the same
        self.assertEqual(len(choose_any(decisions[:5])), 5)


class RecountTest(unittest.TestCase):
    # s02 (answer_1) is the older evidence chat, with s02:3; s03 (answer_2) the latest, with
    # s03:2 and s03:3.
    RAW = question("k1", UPDATE, ("answer_2", "answer_1"))

    def notes(self):
        return {
            1: note(1, "superseded", ["s02:3"], superseded_by=3),
            2: note(2, "merged", ["s03:2"], merged_into=3),
            3: note(3, "active", ["s03:3", "s03:2"]),
            4: note(4, "active", ["s01:1"]),
        }

    def test_a_question(self):
        line = result("k1", returned=[["s03:3", "s03:2"]], memory={
            "active_messages": {"s03": [2, 3], "s01": [1]}})
        line["retrieved"][0]["id"] = 3
        text = write_question(line, self.RAW, self.notes())
        self.assertIn("- s02 (older evidence chat): s02:3", text)
        self.assertIn("- s03 (latest evidence chat): s03:2, s03:3", text)
        self.assertIn("- **Note 1**, from s02:3: superseded. Returned: no.", text)
        self.assertIn("  - Hidden by note 3: Note 3.", text)
        self.assertIn("- **Note 2**, from s03:2: merged. Returned: no.", text)
        self.assertIn("- **Note 3**, from s03:2, s03:3: active. Returned: yes, rank 1.", text)
        self.assertNotIn("Note 4", text)
        self.assertIn("returned): no", text)
        self.assertIn("no active note): s02:3", text)
        self.assertIn("(the latest chat's message with no active note): none", text)

    def test_a_question_with_a_hidden_old_value_comes_first(self):
        keys = {f"k{i}": question(f"k{i}", UPDATE, ("answer_2", "answer_1")) for i in range(5)}
        keys["k9_abs"] = question("k9_abs", UPDATE, ("answer_2", "answer_1"))
        results = {i: result(i, memory_id=f"m_{i}") for i in keys}
        memories = {f"m_{i}": {4: note(4, "active", ["s02:3"])} for i in keys}
        memories["m_k3"] = self.notes()
        chosen, hidden = choose_recount(results, keys, memories)
        self.assertEqual(hidden, ["k3"])
        self.assertEqual(chosen[0], "k3")
        self.assertEqual(len(chosen), 3)
        self.assertNotIn("k9_abs", chosen)


if __name__ == "__main__":
    unittest.main()
