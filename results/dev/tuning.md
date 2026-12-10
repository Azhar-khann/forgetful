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

## reinforce

The version `reinforce`, run again with the repeat threshold set from the `SAME` labels checked by hand (spec section 8.2). Compared with its run before the change. Folder: `tuning/reinforce`.

Changed from reinforce: `reinforcement.same_fact_threshold` 0.85 → 0.8.

The config every one of its 100 memories was made with:

```json
{"reinforcement": {"repeat_boost": 0.5, "same_fact_threshold": 0.8, "search_boost": 0.1, "search_min_similarity": 0.3, "search_top": 5, "strength_cap": 2}, "w": 0.5}
```

### Accuracy

Each read: 0.760, 0.750, 0.790.

| Kind | Questions | plain | reinforce | tuning/reinforce | Difference from plain (95% range) | Difference from reinforce (95% range) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) |
| single-session-preference | 6 | 0.833 | 0.667 | 0.778 | -0.056 (-0.167 to +0.000) | +0.111 (+0.000 to +0.222) |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.697 | -0.030 (-0.091 to +0.000) | -0.030 (-0.091 to +0.000) |
| multi-session | 26 | 0.615 | 0.538 | 0.564 | -0.051 (-0.128 to +0.026) | +0.026 (-0.077 to +0.128) |
| temporal-reasoning | 27 | 0.741 | 0.716 | 0.778 | +0.037 (-0.025 to +0.111) | +0.062 (-0.025 to +0.173) |
| knowledge-update | 16 | 0.896 | 0.854 | 0.917 | +0.021 (+0.000 to +0.062) | +0.062 (+0.000 to +0.125) |
| **Overall** | 100 | 0.773 | 0.730 | 0.767 | -0.007 (-0.037 to +0.023) | +0.037 (-0.003 to +0.080) |

On the 79 questions that got the same notes as reinforce, in any order, the difference from it is +0.025 (-0.017 to +0.068): there it can only come from the reader's randomness.

### What changed underneath

|  | reinforce | tuning/reinforce |
| --- | ---: | ---: |
| Search touches | 41,221 | 41,211 |
| of which on a note at the cap | 1,608 (3.9%) | 1,655 (4.0%) |
| Repeat touches | 166 | 337 |
| of which on a note at the cap | 6 (3.6%) | 19 (5.6%) |
| Questions with any repeat touch | 61 | 89 |
| Evidence messages with a note returned | 164 of 167 | 164 of 167 |

### Cost

Model calls counted from 2026-12-10T07:33:05.000Z.

| Part | Cost |
| --- | ---: |
| Embedding the notes (`embed`) | $0.055 |
| Embedding the user messages (`reinforce`) | $0.026 |
| Embedding the questions (`search`) | $0.000 |
| Reader, three reads | $0.050 |
| Judge, estimated | $0.007 |
| **Total** | **$0.14** |

### The rule

The rule of section 12.1 does not apply: the run is a version, run again with a setting already decided.

## all

The version `all`, run again with the new repeat threshold, with the half-life of 21 days it had then. Compared with its run before the change. `all` was dropped on 10 December 2026 (see "`all` dropped"), so this run is kept as a record only. Folder: `tuning/all`.

Changed from all: `reinforcement.same_fact_threshold` 0.85 → 0.8.

The config every one of its 100 memories was made with:

```json
{"consolidation": {"candidate_threshold": 0.6, "candidates_max": 10, "reasoning_effort": "low"}, "decay": {"fade_cutoff": 0.2, "half_life_days": 21}, "reinforcement": {"repeat_boost": 0.5, "same_fact_threshold": 0.8, "search_boost": 0.1, "search_min_similarity": 0.3, "search_top": 5, "strength_cap": 2}, "w": 0.5}
```

### Accuracy

Each read: 0.730, 0.720, 0.730.

| Kind | Questions | plain | all | tuning/all | Difference from plain (95% range) | Difference from all (95% range) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) |
| single-session-preference | 6 | 0.833 | 0.667 | 0.667 | -0.167 (-0.389 to +0.000) | +0.000 (-0.167 to +0.167) |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.727 | +0.000 (-0.091 to +0.091) | +0.000 (-0.091 to +0.091) |
| multi-session | 26 | 0.615 | 0.564 | 0.590 | -0.026 (-0.141 to +0.077) | +0.026 (-0.038 to +0.103) |
| temporal-reasoning | 27 | 0.741 | 0.741 | 0.716 | -0.025 (-0.148 to +0.086) | -0.025 (-0.136 to +0.074) |
| knowledge-update | 16 | 0.896 | 0.771 | 0.750 | -0.146 (-0.333 to +0.021) | -0.021 (-0.062 to +0.000) |
| **Overall** | 100 | 0.773 | 0.730 | 0.727 | -0.047 (-0.103 to +0.007) | -0.003 (-0.040 to +0.033) |

On the 68 questions that got the same notes as all, in any order, the difference from it is -0.015 (-0.064 to +0.029): there it can only come from the reader's randomness.

### What changed underneath

|  | all | tuning/all |
| --- | ---: | ---: |
| Notes faded, per question | 52.8 | 52.8 |
| Questions with any note faded | 18 | 18 |
| Emptied memories: no active note when asked | 2 | 2 |
| Old value forgotten, of 15 knowledge-update questions | 9 | 9 |
| Wrongly forgotten, of 94 answerable questions | 3 | 4 |
| of which no note left | 3 | 3 |
| of which replaced by an update | 0 | 1 |
| Search touches | 40,106 | 40,103 |
| of which on a note at the cap | 334 (0.8%) | 353 (0.9%) |
| Repeat touches | 157 | 317 |
| of which on a note at the cap | 1 (0.6%) | 5 (1.6%) |
| Questions with any repeat touch | 58 | 85 |
| Notes hidden by consolidation, per question | 3.0 | 3.1 |
| Evidence messages with a note returned | 149 of 167 | 148 of 167 |

### Cost

Model calls counted from 2026-12-10T07:33:05.000Z.

| Part | Cost |
| --- | ---: |
| Labelling calls (`consolidate`) | $2.273 |
| Embedding the notes (`embed`) | $0.055 |
| Embedding the user messages (`reinforce`) | $0.026 |
| Embedding the questions (`search`) | $0.000 |
| Reader, three reads | $0.051 |
| Judge, estimated | $0.007 |
| **Total** | **$2.41** |

### The rule

The rule of section 12.1 does not apply: the run is a version, run again with a setting already decided.

## decay-half-life-42

A check: `decay` with a half-life of 42 days. It was chosen (see "The choice"), so this run is `decay`'s development result. Folder: `tuning/decay-half-life-42`.

Changed from decay: `decay.half_life_days` 21 → 42.

The config every one of its 100 memories was made with:

```json
{"decay": {"fade_cutoff": 0.2, "half_life_days": 42}, "w": 0.5}
```

### Accuracy

Each read: 0.770, 0.760, 0.750.

| Kind | Questions | plain | decay | tuning/decay-half-life-42 | Difference from plain (95% range) | Difference from decay (95% range) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) |
| single-session-preference | 6 | 0.833 | 0.500 | 0.556 | -0.278 (-0.444 to -0.111) | +0.056 (-0.167 to +0.333) |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.758 | +0.030 (+0.000 to +0.091) | +0.030 (+0.000 to +0.091) |
| multi-session | 26 | 0.615 | 0.526 | 0.590 | -0.026 (-0.141 to +0.077) | +0.064 (-0.026 to +0.179) |
| temporal-reasoning | 27 | 0.741 | 0.704 | 0.790 | +0.049 (-0.062 to +0.160) | +0.086 (-0.037 to +0.222) |
| knowledge-update | 16 | 0.896 | 0.708 | 0.854 | -0.042 (-0.208 to +0.104) | +0.146 (+0.021 to +0.292) |
| **Overall** | 100 | 0.773 | 0.690 | 0.760 | -0.013 (-0.067 to +0.037) | +0.070 (+0.020 to +0.123) |

On the 30 questions that got the same notes as decay, in any order, the difference from it is +0.078 (+0.000 to +0.167): there it can only come from the reader's randomness.

### What changed underneath

|  | decay | tuning/decay-half-life-42 |
| --- | ---: | ---: |
| Notes faded, per question | 55.0 | 24.0 |
| Questions with any note faded | 18 | 11 |
| Emptied memories: no active note when asked | 2 | 2 |
| Old value forgotten, of 15 knowledge-update questions | 9 | 5 |
| Wrongly forgotten, of 94 answerable questions | 3 | 2 |
| of which no note left | 3 | 2 |
| of which replaced by an update | 0 | 0 |
| Evidence messages with a note returned | 150 of 167 | 157 of 167 |

### Cost

Model calls counted from 2026-12-10T07:33:05.000Z.

| Part | Cost |
| --- | ---: |
| Embedding the notes (`embed`) | $0.055 |
| Embedding the questions (`search`) | $0.000 |
| Reader, three reads | $0.050 |
| Judge, estimated | $0.007 |
| **Total** | **$0.11** |

### The rule

**Measurably better than decay**, +0.070 (+0.020 to +0.123): by the rule of section 12.1 it may replace the setting. Chosen on 10 December 2026 (see "The choice").

## decay-half-life-84

A check: `decay` with a half-life of 84 days. Folder: `tuning/decay-half-life-84`.

Changed from decay: `decay.half_life_days` 21 → 84.

The config every one of its 100 memories was made with:

```json
{"decay": {"fade_cutoff": 0.2, "half_life_days": 84}, "w": 0.5}
```

### Accuracy

Each read: 0.750, 0.750, 0.770.

| Kind | Questions | plain | decay | tuning/decay-half-life-84 | Difference from plain (95% range) | Difference from decay (95% range) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) |
| single-session-preference | 6 | 0.833 | 0.500 | 0.611 | -0.222 (-0.444 to -0.056) | +0.111 (-0.167 to +0.500) |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.727 | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) |
| multi-session | 26 | 0.615 | 0.526 | 0.590 | -0.026 (-0.141 to +0.090) | +0.064 (-0.013 to +0.141) |
| temporal-reasoning | 27 | 0.741 | 0.704 | 0.778 | +0.037 (-0.012 to +0.086) | +0.074 (-0.037 to +0.210) |
| knowledge-update | 16 | 0.896 | 0.708 | 0.854 | -0.042 (-0.146 to +0.042) | +0.146 (+0.000 to +0.312) |
| **Overall** | 100 | 0.773 | 0.690 | 0.757 | -0.017 (-0.057 to +0.023) | +0.067 (+0.017 to +0.120) |

On the 20 questions that got the same notes as decay, in any order, the difference from it is +0.000 (-0.100 to +0.100): there it can only come from the reader's randomness.

### What changed underneath

|  | decay | tuning/decay-half-life-84 |
| --- | ---: | ---: |
| Notes faded, per question | 55.0 | 5.7 |
| Questions with any note faded | 18 | 2 |
| Emptied memories: no active note when asked | 2 | 0 |
| Old value forgotten, of 15 knowledge-update questions | 9 | 0 |
| Wrongly forgotten, of 94 answerable questions | 3 | 1 |
| of which no note left | 3 | 1 |
| of which replaced by an update | 0 | 0 |
| Evidence messages with a note returned | 150 of 167 | 165 of 167 |

### Cost

Model calls counted from 2026-12-10T07:33:05.000Z.

| Part | Cost |
| --- | ---: |
| Embedding the notes (`embed`) | $0.055 |
| Embedding the questions (`search`) | $0.000 |
| Reader, three reads | $0.051 |
| Judge, estimated | $0.007 |
| **Total** | **$0.11** |

### The rule

**Measurably better than decay**, +0.067 (+0.017 to +0.120): by the rule of section 12.1 it may replace the setting. Not chosen (see "The choice").

## reinforce-min-similarity-0.4

A check: `reinforce`, with the new repeat threshold, with a minimum similarity of 0.4 for search touches. Its first attempt stopped at 13 of the 100 questions when question `2a1811e2` failed: the service's connection to OpenAI was reset (`read ECONNRESET`, in the service's log). It was resumed from there, and `2a1811e2` went through. Its cost counts both attempts, with the calls of the questions under way when the first one was stopped. Folder: `tuning/reinforce-min-similarity-0.4`.

Changed from tuning/reinforce: `reinforcement.search_min_similarity` 0.3 → 0.4.

The config every one of its 100 memories was made with:

```json
{"reinforcement": {"repeat_boost": 0.5, "same_fact_threshold": 0.8, "search_boost": 0.1, "search_min_similarity": 0.4, "search_top": 5, "strength_cap": 2}, "w": 0.5}
```

### Accuracy

Each read: 0.750, 0.770, 0.780.

| Kind | Questions | plain | tuning/reinforce | tuning/reinforce-min-similarity-0.4 | Difference from plain (95% range) | Difference from tuning/reinforce (95% range) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) |
| single-session-preference | 6 | 0.833 | 0.778 | 0.667 | -0.167 (-0.389 to +0.000) | -0.111 (-0.333 to +0.000) |
| single-session-assistant | 11 | 0.727 | 0.697 | 0.727 | +0.000 (+0.000 to +0.000) | +0.030 (+0.000 to +0.091) |
| multi-session | 26 | 0.615 | 0.564 | 0.577 | -0.038 (-0.103 to +0.026) | +0.013 (-0.064 to +0.090) |
| temporal-reasoning | 27 | 0.741 | 0.778 | 0.790 | +0.049 (-0.012 to +0.123) | +0.012 (-0.025 to +0.049) |
| knowledge-update | 16 | 0.896 | 0.917 | 0.896 | +0.000 (-0.083 to +0.104) | -0.021 (-0.083 to +0.042) |
| **Overall** | 100 | 0.773 | 0.767 | 0.767 | -0.007 (-0.040 to +0.027) | +0.000 (-0.030 to +0.030) |

On the 4 questions that got the same notes as tuning/reinforce, in any order, the difference from it is +0.167 (+0.000 to +0.333): there it can only come from the reader's randomness.

### What changed underneath

|  | tuning/reinforce | tuning/reinforce-min-similarity-0.4 |
| --- | ---: | ---: |
| Search touches | 41,211 | 9,137 |
| of which on a note at the cap | 1,655 (4.0%) | 16 (0.2%) |
| Repeat touches | 337 | 337 |
| of which on a note at the cap | 19 (5.6%) | 5 (1.5%) |
| Questions with any repeat touch | 89 | 89 |
| Evidence messages with a note returned | 164 of 167 | 165 of 167 |

### Cost

Model calls counted from 2026-12-10T07:33:05.000Z.

| Part | Cost |
| --- | ---: |
| Embedding the notes (`embed`) | $0.062 |
| Embedding the user messages (`reinforce`) | $0.029 |
| Embedding the questions (`search`) | $0.000 |
| Reader, three reads | $0.051 |
| Judge, estimated | $0.007 |
| **Total** | **$0.15** |

### The rule

Not measurably better than tuning/reinforce, +0.000 (-0.030 to +0.030): by the rule of section 12.1 the setting stays.

## The rule, for each check

| Check | Setting | Based on | Difference (95% range) | Measurably better? |
| --- | ---: | ---: | ---: | ---: |
| decay-half-life-42 | `decay.half_life_days` 21 → 42 | decay | +0.070 (+0.020 to +0.123) | yes; chosen |
| decay-half-life-84 | `decay.half_life_days` 21 → 84 | decay | +0.067 (+0.017 to +0.120) | yes; not chosen |
| reinforce-min-similarity-0.4 | `reinforcement.search_min_similarity` 0.3 → 0.4 | tuning/reinforce | +0.000 (-0.030 to +0.030) | no; the setting stays |

## The choice (10 December 2026)

Both decay checks passed the rule of section 12.1: against 21 days, a half-life of 42 days
scored +0.070 (+0.020 to +0.123) and one of 84 days +0.067 (+0.017 to +0.120).
They score the same, but at 84 days decay barely acts (2 questions with any note
faded, 0 old values forgotten). That is the drift towards "off" that
section 12.1 warns about, and 42 is the smaller change from the setting chosen before any results.
So Azhar chose 42 days: `decay`'s config is now `half_life_days` 42, and the run of the check is
`decay`'s development result. The reinforce check was not measurably better, so its setting
stays.

## `all` dropped (10 December 2026)

`all` was dropped from the project on 10 December 2026: its development results already show that
its loss is all decay's, so it adds cost without a finding. The test set runs four versions:
`plain`, `decay`, `reinforce` and `consolidate`. A run of `all` with the frozen settings was
started and stopped before any question was answered; it cost $0.20, and its
folder was deleted. The run of `all` above, with the threshold of 0.80 and the half-life of 21
days, is kept as a record.

## Where each version's development result is

The settings are frozen here. Each version's development result is a run made with its frozen
config, as its memories recorded it:

| Version | Development result | Run | Accuracy | Difference from plain (95% range) |
| --- | ---: | ---: | ---: | ---: |
| `plain` | `plain` | task 2.5, 8 December 2026 | 0.773 | - |
| `decay` | `tuning/decay-half-life-42` | task 4.1, 10 December 2026: the check chosen | 0.760 | -0.013 (-0.067 to +0.037) |
| `reinforce` | `tuning/reinforce` | task 4.1, 10 December 2026 | 0.767 | -0.007 (-0.037 to +0.023) |
| `consolidate` | `consolidate` | task 3.7, 9 December 2026 | 0.777 | +0.003 (-0.030 to +0.040) |

## Cost

Each run's model calls are taken from the usage table by time, by
`npm run memories:check -- <name> --since <time>`, from the start of that run. A memory's stats
cannot be used for this: they count every call ever made for the memory's id, because the usage
table keeps its rows when a memory is deleted, so a reused memory id, such as `all` run again,
carries its earlier runs' costs in its stats. The reader's cost is from the token counts in the
three results files of each run, and the judge's is estimated from the length of its prompts.

| Run | Cost |
| --- | ---: |
| `tuning/reinforce` | $0.14 |
| `tuning/all` | $2.41 |
| `tuning/decay-half-life-42` | $0.11 |
| `tuning/decay-half-life-84` | $0.11 |
| `tuning/reinforce-min-similarity-0.4` | $0.15 |
| `all, frozen settings, stopped` | $0.20 |
| **All runs of task 4.1** | **$3.12** |
