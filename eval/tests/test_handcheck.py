import unittest

from eval.stats.handcheck import count_right, read_entries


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


if __name__ == "__main__":
    unittest.main()
