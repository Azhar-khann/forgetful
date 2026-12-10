"""Writes the tuning log of task 4.1 (spec section 12.1), results/dev/tuning.md, from the runs'
folders and from what `npm run memories:check` read from their memories.

For each run: its exact config, as its memories recorded it; its accuracy, overall and by kind;
its difference from plain and from the run it is based on, each with its 95% range; what changed
underneath; and its cost. Then the rule of section 12.1 for each check, the choice made, and which
run holds the development result of each version.

A run under results/dev/tuning/ has its memory check in its folder, as memories.json. The other
runs' folders stay as they were, so theirs are in results/dev/tuning/bases/, taken before the
runs of task 4.1 replaced the reinforce and all memories.

Usage:
  .venv/bin/python -m eval.stats.tuning [--out results/dev/tuning.md]
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from eval.runner.batch import DATA_FILE
from eval.runner.run import VARIANTS, VERSIONS, config_of
from eval.stats.common import (
    evidence_messages,
    is_unanswerable,
    load_answer_key,
    load_results,
    table,
)
from eval.stats.reads import (
    READS,
    VersionRun,
    kinds_and_overall,
    load_run,
    mean,
    number,
    results_file,
    signed,
)
from eval.stats.version import forgotten_evidence, split_wrongly, stale_questions
from eval.stats.versus import difference, different_notes, overall_difference

DEV = Path("results") / "dev"
TUNING = DEV / "tuning"
PLAIN = DEV / "plain"

# Luna's prices per token (spec section 13). Reasoning tokens are in the output tokens.
INPUT_PRICE = 0.10 / 1_000_000
OUTPUT_PRICE = 0.50 / 1_000_000
# The judge's calls are not logged. Each is estimated from the length of its prompt, at 4
# characters a token: its instructions (about 650 characters), the question, the correct answer
# and the answer judged; it answers in 1 token.
JUDGE_INSTRUCTION_CHARACTERS = 650


@dataclass(frozen=True)
class TuningRun:
    name: str  # the version or variant run
    folder: Path
    base: Path  # the run it is compared with
    change: dict[str, object]  # the one setting it changes from the base run, named as settings()
    what: str  # what it is, for the log


RUNS = [
    TuningRun(
        "reinforce", TUNING / "reinforce", DEV / "reinforce",
        {"reinforcement.same_fact_threshold": 0.8},
        "The version `reinforce`, run again with the repeat threshold set from the `SAME` labels "
        "checked by hand (spec section 8.2). Compared with its run before the change.",
    ),
    TuningRun(
        "all", TUNING / "all", DEV / "all",
        {"reinforcement.same_fact_threshold": 0.8},
        "The version `all`, run again with the new repeat threshold, with the half-life of 21 days "
        "it had then. Compared with its run before the change. `all` was dropped on 10 December "
        "2026 (see \"`all` dropped\"), so this run is kept as a record only.",
    ),
    TuningRun(
        "decay-half-life-42", TUNING / "decay-half-life-42", DEV / "decay",
        {"decay.half_life_days": 42},
        "A check: `decay` with a half-life of 42 days. It was chosen (see \"The choice\"), so this "
        "run is `decay`'s development result.",
    ),
    TuningRun(
        "decay-half-life-84", TUNING / "decay-half-life-84", DEV / "decay",
        {"decay.half_life_days": 84},
        "A check: `decay` with a half-life of 84 days.",
    ),
    TuningRun(
        "reinforce-min-similarity-0.4", TUNING / "reinforce-min-similarity-0.4",
        TUNING / "reinforce",
        {"reinforcement.search_min_similarity": 0.4},
        "A check: `reinforce`, with the new repeat threshold, with a minimum similarity of 0.4 for "
        "search touches. Its first attempt stopped at 13 of the 100 questions when question "
        "`2a1811e2` failed: the service's connection to OpenAI was reset (`read ECONNRESET`, in "
        "the service's log). It was resumed from there, and `2a1811e2` went through. Its cost "
        "counts both attempts, with the calls of the questions under way when the first one was "
        "stopped.",
    ),
]

# The checks taken: their setting is now the version's own (10 December 2026).
CHOSEN = {"decay-half-life-42"}

# Where each version's development result is: the run made with the settings that are frozen.
# `all` was dropped on 10 December 2026, so the test set runs these four.
FROZEN = {
    "plain": (PLAIN, "task 2.5, 8 December 2026"),
    "decay": (TUNING / "decay-half-life-42", "task 4.1, 10 December 2026: the check chosen"),
    "reinforce": (TUNING / "reinforce", "task 4.1, 10 December 2026"),
    "consolidate": (DEV / "consolidate", "task 3.7, 9 December 2026"),
}

# A run of `all` with the frozen settings was started at 2026-12-10T09:42:42Z and stopped before
# any question was answered, when `all` was dropped. Its folder was deleted. Its model calls, from
# `npm run usage -- 2026-12-10T09:42:42Z`, cost this much (labelling $0.192, embeddings $0.007),
# counted once the service had finished the requests it had already received (the last at
# 09:47:14). No answer was read, so it has no reader or judge cost.
STOPPED_ALL_COST = 0.199


def memory_check(folder: Path) -> dict:
    """What `npm run memories:check` read from the memories of the run in this folder."""
    if folder.parent == TUNING:
        return json.loads((folder / "memories.json").read_text(encoding="utf-8"))
    return json.loads((TUNING / "bases" / f"{folder.name}.json").read_text(encoding="utf-8"))


def recorded_config(check: dict) -> dict:
    """The one config every memory of the run was made with."""
    configs = check["configs"]
    if len(configs) != 1 or check["memories"] != 100:
        raise ValueError(f"{check['name']}: {check['memories']} memories with "
                         f"{len(configs)} configs, not 100 with one")
    return configs[0]["config"]


def settings(config: dict) -> dict[str, object]:
    """Each setting, named block.setting, or w."""
    return {
        f"{block}.{name}" if isinstance(values, dict) else block: value
        for block, values in config.items()
        for name, value in (values.items() if isinstance(values, dict) else [("", values)])
    }


def changes(base: dict, other: dict) -> dict[str, object]:
    """The settings that differ, with their values in `other`."""
    one, two = settings(base), settings(other)
    return {name: two.get(name) for name in one.keys() | two.keys()
            if one.get(name) != two.get(name)}


def changed_settings(base: dict, other: dict) -> list[str]:
    one, two = settings(base), settings(other)
    return [
        f"`{name}` {one.get(name, 'not set')} → {two.get(name, 'not set')}"
        for name in sorted(one.keys() | two.keys())
        if one.get(name) != two.get(name)
    ]


@dataclass(frozen=True)
class Loaded:
    run: TuningRun
    this: VersionRun
    base: VersionRun
    config: dict
    base_config: dict
    check: dict
    base_check: dict


def load(run: TuningRun) -> Loaded:
    """The run and its base, after checking that their memories differ in exactly the setting
    the run says it changes."""
    check, base_check = memory_check(run.folder), memory_check(run.base)
    config, base_config = recorded_config(check), recorded_config(base_check)
    changed = changes(base_config, config)
    if changed != run.change:
        raise ValueError(f"{label_of(run.folder)} changes {changed} from {label_of(run.base)}, "
                         f"not {run.change}")
    if run.name in VARIANTS and config != config_of(run.name):
        raise ValueError(f"{run.name}'s memories were made with another config than run.py's")
    this, base = load_run(run.folder), load_run(run.base)
    if this.version != run.name:
        raise ValueError(f"{run.folder} holds {this.version}, not {run.name}")
    expected = VARIANTS[run.name].base if run.name in VARIANTS else run.name
    if base.version != expected:
        raise ValueError(f"{run.base} holds {base.version}, not {expected}")
    return Loaded(run, this, base, config, base_config, check, base_check)


def label_of(folder: Path) -> str:
    return str(folder.relative_to(DEV)) if folder.is_relative_to(DEV) else str(folder)


def accuracy_table(loaded: Loaded, plain: VersionRun, key: dict[str, dict]) -> str:
    """Accuracy by kind, and the differences from plain and from the base run with ranges."""
    rows = []
    for label, ids in kinds_and_overall(loaded.this, key).items():
        cells = [label, len(ids)]
        for run in (plain, loaded.base, loaded.this):
            cells.append(number(mean([run.score(i) for i in ids])))
        for base in (plain, loaded.base):
            cells.append(ranged(difference(base, loaded.this, ids)))
        rows.append(cells)
    base, this = label_of(loaded.run.base), label_of(loaded.run.folder)
    return table(
        ["Kind", "Questions", "plain", base, this, "Difference from plain (95% range)",
         f"Difference from {base} (95% range)"],
        rows,
    )


def ranged(found: tuple[float, float, float]) -> str:
    value, low, high = found
    return f"{signed(value)} ({signed(low)} to {signed(high)})"


def same_notes_line(loaded: Loaded) -> str:
    """The difference from the base run on the questions that got the same notes, in any order:
    there it can only come from the reader's randomness."""
    different = different_notes(loaded.base.results, loaded.this.results)
    same = [i for i in sorted(loaded.base.results) if not different.get(i, False)]
    base = label_of(loaded.run.base)
    if not same:
        return f"No question got the same notes as {base}."
    return (f"On the {len(same)} questions that got the same notes as {base}, in any order, the "
            f"difference from it is {ranged(difference(loaded.base, loaded.this, same))}: there it "
            f"can only come from the reader's randomness.")


def reads_line(run: VersionRun) -> str:
    reads = [mean([read.correct[i] for i in run.results]) for read in run.verdicts]
    return ", ".join(number(value) for value in reads)


@dataclass(frozen=True)
class Underneath:
    """What a run's memories did, over the development questions."""

    faded: float  # per question
    with_faded: int  # questions
    emptied: int  # memories with no active note when the question is asked
    hidden: float  # notes consolidation hid, per question
    old_value_forgotten: int  # of the answerable knowledge-update questions
    old_value_questions: int
    wrongly_forgotten: int  # of the answerable questions
    no_note_left: int
    replaced: int
    answerable: int
    search_touches: int
    repeat_touches: int
    questions_with_repeats: int
    search_at_cap: int
    repeat_at_cap: int
    evidence_returned: int  # evidence messages with a note among those returned
    evidence_with_notes: int


def underneath(run: VersionRun, check: dict, key: dict[str, dict]) -> Underneath:
    lines = run.results
    answerable = [i for i in sorted(lines) if not is_unanswerable(i)]
    forgotten = {i: forgotten_evidence(lines[i], key[i]) for i in answerable}
    wrongly = [i for i in answerable if forgotten[i].wrongly]
    split = {i: split_wrongly(lines[i], forgotten[i]) for i in wrongly}
    updates = stale_questions(lines, key)
    returned = with_notes = 0
    for i in answerable:
        found = {m for note in lines[i]["retrieved"] for m in note["source_messages"]}
        for message in evidence_messages(lines[i], key[i]):
            if message.has_note:
                with_notes += 1
                returned += message.id in found
    notes = [line["memory"]["notes"] for line in lines.values()]
    touches = [line["memory"]["reinforcement"] for line in lines.values()]
    return Underneath(
        faded=mean([n["faded"] for n in notes]),
        with_faded=sum(n["faded"] > 0 for n in notes),
        emptied=sum(n["active"] == 0 for n in notes),
        hidden=mean([n["merged"] + n["superseded"] + n["removed"] for n in notes]),
        old_value_forgotten=sum(bool(forgotten[i].old_values) for i in updates),
        old_value_questions=len(updates),
        wrongly_forgotten=len(wrongly),
        no_note_left=sum(bool(split[i][0]) for i in wrongly),
        replaced=sum(bool(split[i][1]) for i in wrongly),
        answerable=len(answerable),
        search_touches=sum(t["search"]["touches"] for t in touches),
        repeat_touches=sum(t["repeat"]["touches"] for t in touches),
        questions_with_repeats=sum(t["repeat"]["touches"] > 0 for t in touches),
        search_at_cap=check["touches"]["search"]["at_cap"],
        repeat_at_cap=check["touches"]["repeat"]["at_cap"],
        evidence_returned=returned,
        evidence_with_notes=with_notes,
    )


def share(part: int, whole: int) -> str:
    return f"{part:,} ({100 * part / whole:.1f}%)" if whole else "0"


def underneath_table(loaded: Loaded, key: dict[str, dict]) -> str:
    one = underneath(loaded.base, loaded.base_check, key)
    two = underneath(loaded.this, loaded.check, key)
    rows = []
    if "decay" in loaded.config:
        rows += [
            ["Notes faded, per question", f"{one.faded:.1f}", f"{two.faded:.1f}"],
            ["Questions with any note faded", one.with_faded, two.with_faded],
            ["Emptied memories: no active note when asked", one.emptied, two.emptied],
            [f"Old value forgotten, of {one.old_value_questions} knowledge-update questions",
             one.old_value_forgotten, two.old_value_forgotten],
            [f"Wrongly forgotten, of {one.answerable} answerable questions",
             one.wrongly_forgotten, two.wrongly_forgotten],
            ["of which no note left", one.no_note_left, two.no_note_left],
            ["of which replaced by an update", one.replaced, two.replaced],
        ]
    if "reinforcement" in loaded.config:
        rows += [
            ["Search touches", f"{one.search_touches:,}", f"{two.search_touches:,}"],
            ["of which on a note at the cap", share(one.search_at_cap, one.search_touches),
             share(two.search_at_cap, two.search_touches)],
            ["Repeat touches", f"{one.repeat_touches:,}", f"{two.repeat_touches:,}"],
            ["of which on a note at the cap", share(one.repeat_at_cap, one.repeat_touches),
             share(two.repeat_at_cap, two.repeat_touches)],
            ["Questions with any repeat touch", one.questions_with_repeats,
             two.questions_with_repeats],
        ]
    if "consolidation" in loaded.config:
        rows.append(["Notes hidden by consolidation, per question", f"{one.hidden:.1f}",
                     f"{two.hidden:.1f}"])
    rows.append([
        "Evidence messages with a note returned",
        f"{one.evidence_returned} of {one.evidence_with_notes}",
        f"{two.evidence_returned} of {two.evidence_with_notes}",
    ])
    return table(["", label_of(loaded.run.base), label_of(loaded.run.folder)], rows)


def cost(folder: Path, run: VersionRun, check: dict, key: dict[str, dict]) -> dict[str, float]:
    """The run's cost by part, in dollars. The memory service's calls are in the usage table,
    counted from the start of task 4.1 by `npm run memories:check --since`: a memory's own stats
    would count every earlier run of the same memory id too. The reader's tokens are in each
    read's results file. The judge's cost is estimated."""
    if "usage" not in check:
        raise ValueError(f"{check['name']}'s memory check has no usage; give it --since")
    parts = {phase: used["cost_usd"] for phase, used in check["usage"].items()}
    parts["reader, three reads"] = sum(
        line["reader"]["input_tokens"] * INPUT_PRICE
        + line["reader"]["output_tokens"] * OUTPUT_PRICE
        for read in READS
        for line in load_results(results_file(folder, read)).values()
    )
    characters = sum(
        JUDGE_INSTRUCTION_CHARACTERS + len(key[i]["question"]) + len(str(key[i]["answer"]))
        + len(line["hypothesis"])
        for i, line in run.results.items()
    )
    parts["judge, estimated"] = len(run.verdicts) * (
        characters / 4 * INPUT_PRICE + len(run.results) * OUTPUT_PRICE
    )
    return parts


def cost_table(
    folder: Path, run: VersionRun, check: dict, key: dict[str, dict]
) -> tuple[str, float]:
    parts = cost(folder, run, check, key)
    names = {"embed": "Embedding the notes (`embed`)",
             "reinforce": "Embedding the user messages (`reinforce`)",
             "search": "Embedding the questions (`search`)",
             "consolidate": "Labelling calls (`consolidate`)"}
    rows = [[names.get(part, part.capitalize()), f"${value:.3f}"] for part, value in parts.items()]
    total = sum(parts.values())
    rows.append(["**Total**", f"**${total:.2f}**"])
    return table(["Part", "Cost"], rows), total


def verdict(loaded: Loaded) -> tuple[tuple[float, float, float], bool]:
    """The difference from the base run with its range, and whether the range is above zero."""
    found = overall_difference(loaded.base, loaded.this)
    return found, found[1] > 0


def rule_text(loaded: Loaded) -> str:
    base = label_of(loaded.run.base)
    if loaded.run.name not in VARIANTS:
        return ("The rule of section 12.1 does not apply: the run is a version, run again with a "
                "setting already decided.")
    found, better = verdict(loaded)
    if not better:
        return (f"Not measurably better than {base}, {ranged(found)}: by the rule of section 12.1 "
                f"the setting stays.")
    chosen = ("Chosen on 10 December 2026" if loaded.run.name in CHOSEN
              else "Not chosen")
    return (f"**Measurably better than {base}**, {ranged(found)}: by the rule of section 12.1 it "
            f"may replace the setting. {chosen} (see \"The choice\").")


def run_section(loaded: Loaded, plain: VersionRun, key: dict[str, dict]) -> tuple[str, float]:
    run = loaded.run
    changes = changed_settings(loaded.base_config, loaded.config)
    costs, total = cost_table(run.folder, loaded.this, loaded.check, key)
    return f"""\
## {run.folder.name}

{run.what} Folder: `{label_of(run.folder)}`.

Changed from {label_of(run.base)}: {"; ".join(changes)}.

The config every one of its {loaded.check["memories"]} memories was made with:

```json
{json.dumps(loaded.config, sort_keys=True)}
```

### Accuracy

Each read: {reads_line(loaded.this)}.

{accuracy_table(loaded, plain, key)}

{same_notes_line(loaded)}

### What changed underneath

{underneath_table(loaded, key)}

### Cost

Model calls counted from {loaded.check["usage_since"]}.

{costs}

### The rule

{rule_text(loaded)}
""", total


def verdict_table(loaded: list[Loaded]) -> str:
    rows = []
    for one in loaded:
        if one.run.name not in VARIANTS:
            continue
        variant = VARIANTS[one.run.name]
        setting = f"{variant.block}.{variant.setting}"
        found, better = verdict(one)
        chosen = "chosen" if one.run.name in CHOSEN else "not chosen"
        rows.append([
            one.run.name,
            f"`{setting}` {settings(one.base_config)[setting]} → {variant.value}",
            label_of(one.run.base),
            ranged(found),
            f"yes; {chosen}" if better else "no; the setting stays",
        ])
    return table(["Check", "Setting", "Based on", "Difference (95% range)",
                  "Measurably better?"], rows)


def frozen_table(plain: VersionRun) -> str:
    """Each version's development result, after checking that its memories were made with the
    version's frozen config."""
    rows = []
    for version, (folder, when) in FROZEN.items():
        run = load_run(folder)
        if config_of(run.version) != VERSIONS[version]:
            raise ValueError(f"{folder} holds {run.version}, not {version}")
        if recorded_config(memory_check(folder)) != VERSIONS[version]:
            raise ValueError(f"{folder}'s memories were not made with {version}'s config")
        against = "-" if version == "plain" else ranged(overall_difference(plain, run))
        rows.append([
            f"`{version}`",
            f"`{label_of(folder)}`",
            when,
            number(mean([run.score(i) for i in run.results])),
            against,
        ])
    return table(["Version", "Development result", "Run", "Accuracy",
                  "Difference from plain (95% range)"], rows)


def choice_section(loaded: list[Loaded], key: dict[str, dict]) -> str:
    """Azhar's choice of half-life (10 December 2026), with the numbers it rests on."""
    by_name = {one.run.name: one for one in loaded}
    found = {name: verdict(by_name[name])[0]
             for name in ("decay-half-life-42", "decay-half-life-84")}
    long = by_name["decay-half-life-84"]
    at_84 = underneath(long.this, long.check, key)
    reinforce = "was" if verdict(by_name["reinforce-min-similarity-0.4"])[1] else "was not"
    at_42, at_84_found = ranged(found["decay-half-life-42"]), ranged(found["decay-half-life-84"])
    return f"""\
## The choice (10 December 2026)

Both decay checks passed the rule of section 12.1: against 21 days, a half-life of 42 days
scored {at_42} and one of 84 days {at_84_found}.
They score the same, but at 84 days decay barely acts ({at_84.with_faded} questions with any note
faded, {at_84.old_value_forgotten} old values forgotten). That is the drift towards "off" that
section 12.1 warns about, and 42 is the smaller change from the setting chosen before any results.
So Azhar chose 42 days: `decay`'s config is now `half_life_days` 42, and the run of the check is
`decay`'s development result. The reinforce check {reinforce} measurably better, so its setting
stays.
"""


def write_log(runs: list[TuningRun] = RUNS, data_file: Path = DATA_FILE) -> str:
    plain = load_run(PLAIN)
    key = load_answer_key(data_file, plain.results)
    loaded = [load(run) for run in runs]
    sections, totals = [], []
    for one in loaded:
        text, total = run_section(one, plain, key)
        sections.append(text)
        totals.append((label_of(one.run.folder), total))
    totals.append(("all, frozen settings, stopped", STOPPED_ALL_COST))
    rows = [[f"`{name}`", f"${total:.2f}"] for name, total in totals]
    rows.append(["**All runs of task 4.1**", f"**${sum(total for _, total in totals):.2f}**"])
    return f"""\
# Tuning log (task 4.1)

Written by `.venv/bin/python -m eval.stats.tuning` from the runs' folders and from
`npm run memories:check`, which reads each run's memories: the config they were made with, the
reinforcement touches that found a note already at the strength cap, and the model calls made.

How task 4.1 tunes (spec section 12.1, decided 10 December 2026): the settings chosen before any
results stay, with two exceptions. `same_fact_threshold` is set from the `SAME` labels checked by
hand: 0.80 (section 8.2), so `reinforce` and `all` are run again with it. And a check may replace
the current setting only if it is measurably better than the version it is based on, compared
question by question, with its 95% range above zero. Three checks are run, each changing one
setting: `decay` with a half-life of 42 and of 84 days, and `reinforce` with a minimum similarity
of 0.4. Whatever they show is reported in the README as a check of how much the results depend on
the settings. A half-life of 42 days was chosen (see "The choice"), and `all` was dropped (see
"`all` dropped").

Every run is on the 100 development questions, each answer read three times. A question's score is
the share of its reads judged right, and a difference is taken question by question, with a 95%
range from 10,000 bootstrap resamples of the questions. plain is `results/dev/plain` (0.773).

{chr(10).join(sections)}
## The rule, for each check

{verdict_table(loaded)}

{choice_section(loaded, key)}
## `all` dropped (10 December 2026)

`all` was dropped from the project on 10 December 2026: its development results already show that
its loss is all decay's, so it adds cost without a finding. The test set runs four versions:
`plain`, `decay`, `reinforce` and `consolidate`. A run of `all` with the frozen settings was
started and stopped before any question was answered; it cost ${STOPPED_ALL_COST:.2f}, and its
folder was deleted. The run of `all` above, with the threshold of 0.80 and the half-life of 21
days, is kept as a record.

## Where each version's development result is

The settings are frozen here. Each version's development result is a run made with its frozen
config, as its memories recorded it:

{frozen_table(plain)}

## Cost

Each run's model calls are taken from the usage table by time, by
`npm run memories:check -- <name> --since <time>`, from the start of that run. A memory's stats
cannot be used for this: they count every call ever made for the memory's id, because the usage
table keeps its rows when a memory is deleted, so a reused memory id, such as `all` run again,
carries its earlier runs' costs in its stats. The reader's cost is from the token counts in the
three results files of each run, and the judge's is estimated from the length of its prompts.

{table(["Run", "Cost"], rows)}
"""


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.tuning")
    parser.add_argument("--out", type=Path, default=DEV / "tuning.md")
    args = parser.parse_args()
    text = write_log()
    args.out.write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
