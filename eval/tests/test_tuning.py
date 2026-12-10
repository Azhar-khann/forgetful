import tempfile
import unittest
from pathlib import Path

from eval.stats.common import Verdicts
from eval.stats.reads import READS, VersionRun, results_file
from eval.stats.tuning import (
    Loaded,
    TuningRun,
    changed_settings,
    changes,
    cost,
    recorded_config,
    rule_text,
    settings,
    underneath,
    verdict,
)
from eval.tests.test_reads import KEY, memory, run
from eval.tests.stats_files import write_lines

DECAY = {"w": 0.5, "decay": {"half_life_days": 21, "fade_cutoff": 0.2}}


def check(touches=(0, 0, 0, 0), usage=None, configs=None):
    """What npm run memories:check writes: search and repeat touches, each with those at the
    cap."""
    found = {
        "name": "decay",
        "memories": 100,
        "configs": configs or [{"config": DECAY, "memories": 100}],
        "touches": {"search": {"touches": touches[0], "at_cap": touches[1]},
                    "repeat": {"touches": touches[2], "at_cap": touches[3]}},
    }
    if usage is not None:
        found["usage"] = usage
    return found


def loaded(base, other, name="decay-half-life-42"):
    folder = Path("results/dev/tuning") / name
    run = TuningRun(name, folder, Path("results/dev/decay"), {}, "A check.")
    return Loaded(run, other, base, DECAY, DECAY, check(), check())


class SettingsTest(unittest.TestCase):
    def test_each_setting_is_named_by_its_block(self):
        self.assertEqual(settings(DECAY), {
            "w": 0.5, "decay.half_life_days": 21, "decay.fade_cutoff": 0.2})

    def test_only_the_changed_settings_are_listed(self):
        changed = {**DECAY, "decay": {**DECAY["decay"], "half_life_days": 42}}
        self.assertEqual(changed_settings(DECAY, changed), ["`decay.half_life_days` 21 → 42"])
        self.assertEqual(changed_settings(DECAY, DECAY), [])
        self.assertEqual(changed_settings({}, {"w": 0.5}), ["`w` not set → 0.5"])

    def test_the_changes_a_run_is_checked_against(self):
        changed = {**DECAY, "decay": {**DECAY["decay"], "half_life_days": 42}}
        self.assertEqual(changes(DECAY, changed), {"decay.half_life_days": 42})
        self.assertEqual(changes(DECAY, DECAY), {})
        self.assertEqual(changes({"w": 0.5}, {}), {"w": None})

    def test_every_memory_must_have_the_same_config(self):
        self.assertEqual(recorded_config(check()), DECAY)
        two = check(configs=[{"config": DECAY, "memories": 99}, {"config": {}, "memories": 1}])
        with self.assertRaisesRegex(ValueError, "with 2 configs"):
            recorded_config(two)
        with self.assertRaisesRegex(ValueError, "99 memories"):
            recorded_config({**check(), "memories": 99})


class RuleTest(unittest.TestCase):
    @staticmethod
    def scored(version, rights):
        """A run whose questions have these numbers of reads judged right."""
        verdicts = [Verdicts("judge-1", {i: right > k for i, right in rights.items()})
                    for k in range(3)]
        return VersionRun(version, {i: {} for i in rights}, verdicts)

    def compare(self, base, other):
        ids = [f"q{n}" for n in range(len(base))]
        return verdict(loaded(self.scored("decay", dict(zip(ids, base))),
                              self.scored("decay-half-life-42", dict(zip(ids, other)))))

    def test_measurably_better_only_when_the_whole_range_is_above_zero(self):
        (difference, low, high), better = self.compare([1] * 6, [2] * 6)
        self.assertTrue(better)
        self.assertAlmostEqual(low, 1 / 3)
        # Up on more questions than down, but the range holds zero.
        (difference, low, high), better = self.compare([1] * 6, [2, 2, 2, 0, 1, 1])
        self.assertGreater(difference, 0)
        self.assertLessEqual(low, 0)
        self.assertFalse(better)
        # A range that starts at zero is not above it.
        (_, low, _), better = self.compare([1] * 6, [1, 1, 1, 1, 1, 1])
        self.assertEqual((low, better), (0, False))

    def test_the_rule_says_whether_a_better_check_was_chosen(self):
        def text(name, base, other):
            ids = [f"q{n}" for n in range(len(base))]
            return rule_text(loaded(self.scored("decay", dict(zip(ids, base))),
                                    self.scored(name, dict(zip(ids, other))), name))

        self.assertIn("may replace the setting. Chosen on 10 December 2026",
                      text("decay-half-life-42", [1] * 6, [2] * 6))
        self.assertIn("may replace the setting. Not chosen",
                      text("decay-half-life-84", [1] * 6, [2] * 6))
        self.assertIn("Not measurably better than decay",
                      text("decay-half-life-84", [1] * 6, [1] * 6))
        self.assertIn("does not apply", text("all", [1] * 6, [2] * 6))


class UnderneathTest(unittest.TestCase):
    def test_counts_over_the_questions(self):
        base = run("decay", 2, u1={"memory": memory({}, faded=10)},
                   m1={"memory": memory(faded=3, repeat=(2, 1.0))})
        found = underneath(base, check(touches=(40, 4, 2, 1)), KEY)
        self.assertEqual((found.emptied, found.with_faded), (1, 2))
        self.assertAlmostEqual(found.faded, 13 / 6)
        self.assertEqual((found.search_at_cap, found.repeat_at_cap), (4, 1))
        self.assertEqual((found.repeat_touches, found.questions_with_repeats), (2, 1))


class CostTest(unittest.TestCase):
    def test_the_memory_service_from_its_usage_and_the_reader_from_every_read(self):
        this = run("decay", 2)
        with tempfile.TemporaryDirectory() as folder:
            for position, read in enumerate(READS, start=1):
                lines = [{**line, "reader": {"input_tokens": 1_000_000 * position,
                                             "output_tokens": 0}}
                         for line in this.results.values()]
                write_lines(results_file(Path(folder), read), lines)
            usage = {"embed": {"calls": 3, "cost_usd": 0.5}}
            parts = cost(Path(folder), this, check(usage=usage), KEY)
        self.assertEqual(parts["embed"], 0.5)
        # 6 questions, read with 1, 2 and 3 million input tokens at $0.10 a million.
        self.assertAlmostEqual(parts["reader, three reads"], 6 * (0.1 + 0.2 + 0.3))
        self.assertGreater(parts["judge, estimated"], 0)
        with self.assertRaisesRegex(ValueError, "no usage"):
            cost(Path("."), this, check(), KEY)


if __name__ == "__main__":
    unittest.main()
