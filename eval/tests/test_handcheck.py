import unittest

from eval.stats.handcheck import count_decisions, count_right, read_decisions, read_entries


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


if __name__ == "__main__":
    unittest.main()
