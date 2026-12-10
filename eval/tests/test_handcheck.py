import unittest

from eval.stats.handcheck import (
    count_decisions,
    count_dropped,
    count_right,
    read_decisions,
    read_dropped,
    read_entries,
)


def entry(number, none, low, right):
    return f"""\
### {number}. q_a__plain, 2023-03-01

- **New note** (2): A note.
- **Older note** (1): Another note.
- **Similarity:** 0.700
- **Effort none:** {none}. A reason.
- **Effort low:** {low}

Right label: {right}
"""


class HandcheckTest(unittest.TestCase):
    def test_counts_each_efforts_right_labels(self):
        text = "\n".join([
            "# Consolidation labels\n\n## The efforts disagree\n",
            entry(1, "SAME", "UNRELATED", "UNRELATED"),
            entry(2, "UPDATES", "UNRELATED", "UPDATES"),
            entry(3, "UNRELATED", "SAME", "SAME"),
            "## The efforts agree on a relation: 0 of 0 pairs\n",
        ])
        entries = read_entries(text)
        self.assertEqual(entries[3], {"none": "UNRELATED", "low": "SAME", "right": "SAME"})
        self.assertEqual(count_right(entries), {"none": 1, "low": 2})

    def test_a_pair_without_a_right_label_is_an_error(self):
        for right in ("", "MAYBE"):
            with self.subTest(right), self.assertRaisesRegex(ValueError, "pair 1"):
                read_entries(entry(1, "SAME", "UNRELATED", right))


def decision(number, relation, right):
    return f"""\
### {number}. {relation}, knowledge-update, question `q{number}`

- **New note** (2, 2023-03-01T10:00:00): A note.
- **Older note** (1, 2023-03-01T09:00:00): Another note.
- **Relation:** {relation}, which hid the new note
- **Reason:** Why.
- **Similarity:** 0.700

Right? {right}
"""


class DecisionsTest(unittest.TestCase):
    def test_counts_right_labels_by_relation(self):
        text = "\n".join([
            "# Consolidation decisions to check by hand\n\nWrite yes or no after each \"Right?\".\n",
            decision(1, "SAME", "yes"),
            decision(2, "SAME", "no"),
            decision(3, "UPDATES", "yes"),
            decision(4, "UPDATES", "yes"),
            decision(5, "REMOVES", "no"),
        ])
        decisions = read_decisions(text)
        self.assertEqual(decisions[2], ("SAME", False))
        self.assertEqual(count_decisions(decisions),
                         {"SAME": (1, 2), "UPDATES": (2, 2), "REMOVES": (0, 1)})

    def test_a_decision_without_yes_or_no_is_an_error(self):
        for right in ("", "maybe"):
            with self.subTest(right), self.assertRaisesRegex(ValueError, "decision 1"):
                read_decisions(decision(1, "SAME", right))


def dropped(number, relation, why, right):
    return f"""\
### {number}. {relation}, knowledge-update, question `q{number}`

- **New note** (2, 2023-03-01T10:00:00): A note.
- **Older note** (1, 2023-03-01T09:00:00): Another note.
- **Relation:** {relation}, which would have hidden the new note
- **Reason:** Why.
- **Quote from the new note:** “a note”
- **Quote from the older note:** “another note”
- **Why dropped:** the new note's quote is {why} note 7
- **Similarity:** 0.700

Would the label have been right? {right}
"""


class DroppedTest(unittest.TestCase):
    TEXT = "\n".join([
        "# Pairs the quote check dropped, to check by hand\n",
        dropped(1, "SAME", "also in", "yes"),
        dropped(2, "SAME", "not in", "no"),
        dropped(3, "SAME", "not in", "yes"),
        dropped(4, "UPDATES", "not in", "no"),
        dropped(5, "UPDATES", "also in", "no"),
    ])

    def test_counts_by_relation_and_by_reason(self):
        pairs = read_dropped(self.TEXT, mixups={2, 4})
        self.assertEqual(pairs[3], ("SAME", "quote not copied exactly", True))
        self.assertEqual(count_dropped(pairs), {
            "SAME": (2, 3),
            "UPDATES": (0, 2),
            "mix-up": (0, 2),
            "quote not copied exactly": (1, 1),
            "quote also in another note of the call": (1, 2),
        })

    def test_without_mixups_a_quote_not_in_its_note_is_not_copied_exactly(self):
        counts = count_dropped(read_dropped(self.TEXT))
        self.assertNotIn("mix-up", counts)
        self.assertEqual(counts["quote not copied exactly"], (1, 3))

    def test_a_mixup_must_be_a_dropped_pair_whose_quote_is_not_in_its_note(self):
        with self.assertRaisesRegex(ValueError, "pair 1 .* not a mix-up"):
            read_dropped(self.TEXT, mixups={1})
        with self.assertRaisesRegex(ValueError, r"no dropped pair \[9\]"):
            read_dropped(self.TEXT, mixups={9})

    def test_a_pair_without_yes_or_no_is_an_error(self):
        for right in ("", "maybe"):
            with self.subTest(right), self.assertRaisesRegex(ValueError, "pair 1"):
                read_dropped(dropped(1, "SAME", "not in", right))


if __name__ == "__main__":
    unittest.main()
