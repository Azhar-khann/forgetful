import contextlib
import copy
import http.server
import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from eval.runner.batch import DATA_FILE, REPO_ROOT
from eval.runner.questions import load_questions, parse_question, to_time
from eval.runner.run import (
    VARIANTS,
    VERSIONS,
    Variant,
    config_of,
    main,
    memory_id,
    run_all,
    run_question,
)
from eval.runner.service import ServiceError, connect

FIXTURE_FILE = Path(__file__).parent / "fixture.json"
FIXTURE = json.loads(FIXTURE_FILE.read_text(encoding="utf-8"))[0]
DEV_IDS = (REPO_ROOT / "eval" / "splits" / "dev.txt").read_text(encoding="utf-8").split()
TEST_IDS = (REPO_ROOT / "eval" / "splits" / "test.txt").read_text(encoding="utf-8").split()

NOTE = {
    "id": 7,
    "text": "On 2023-05-02 the user said they keep two ferns by the window.",
    "created_at": "2023-05-02T23:59:00",
    "source_sessions": ["s02"],
    "source_messages": ["s02:1"],
    "similarity": 0.5,
    "score": 0.5,
}
STATS = {
    "clock": "2023-05-20T18:30:00",
    "notes": {"active": 9, "faded": 1, "total": 10},
    "active_messages": {"s02": [1]},
}
TOKENS = {
    "model": "fake",
    "input_tokens": 1,
    "cached_tokens": 0,
    "cache_write_tokens": 0,
    "output_tokens": 1,
    "reasoning_tokens": 0,
}

FORBIDDEN_KEYS = {
    "question_type",
    "answer",
    "answer_session_ids",
    "has_answer",
    "haystack_session_ids",
    "question_id",
}


class FakeService:
    """Stands in for the memory service and records every request."""

    def __init__(self):
        self.requests = []

    def send(self, method, path, body=None):
        self.requests.append((method, path, copy.deepcopy(body)))
        if method == "DELETE":
            raise ServiceError(404, "There is no such memory.")
        if path.endswith("/sessions"):
            return {"notes_created": 2, "messages_with_notes": [1, 2]}
        if path.endswith("/search"):
            return {"notes": [copy.deepcopy(NOTE)]}
        if path.endswith("/end-of-day"):
            return {"days_ended": 0, "faded": 0}
        if path.endswith("/stats"):
            return copy.deepcopy(STATS)
        return {"id": body["id"]}

    def bodies(self, ending):
        return [body for _, path, body in self.requests if path.endswith(ending)]


class FakeReader:
    """Stands in for the reader and records what it was given."""

    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def read(self, question, question_date, notes):
        self.calls.append((question, question_date, notes))
        if question == self.fail_on:
            raise RuntimeError("the reader failed")
        return "I don't know.", dict(TOKENS)


def run_fixture(raw=FIXTURE, version="plain"):
    service, reader = FakeService(), FakeReader()
    line = run_question(parse_question(raw), version, service.send, reader.read)
    return service, reader, line


def keys_in(value):
    if isinstance(value, dict):
        yield from value
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from keys_in(item)


def find_leaks(requests, raw):
    """Everything in the requests that would tell the service something it must not know."""
    secrets = {"_abs", raw["question_id"], *raw["haystack_session_ids"]}
    leaks = set()
    for _, path, body in requests:
        leaks |= {f"key {key}" for key in FORBIDDEN_KEYS & set(keys_in(body))}
        leaks |= {f"path has {key}" for key in FORBIDDEN_KEYS if key in path}
        text = path + " " + json.dumps(body, ensure_ascii=False)
        leaks |= {f"text {secret}" for secret in secrets if secret in text}
    return leaks


class LeakTest(unittest.TestCase):
    """The memory service never sees the answer key or a raw id (spec section 6)."""

    def test_fixture(self):
        service, _, _ = run_fixture()
        self.assertEqual(len(service.requests), 1 + 1 + 5 + 1 + 1 + 1)
        self.assertEqual(find_leaks(service.requests, FIXTURE), set())

    def test_every_version(self):
        for version in [*VERSIONS, *VARIANTS]:
            with self.subTest(version):
                service, _, _ = run_fixture(version=version)
                self.assertEqual(find_leaks(service.requests, FIXTURE), set())

    @unittest.skipUnless(DATA_FILE.exists(), "the LongMemEval data is not here")
    def test_every_development_question(self):
        with open(DATA_FILE, encoding="utf-8") as f:
            by_id = {raw["question_id"]: raw for raw in json.load(f)}
        self.assertEqual(len(DEV_IDS), 100)
        for question_id in DEV_IDS:
            raw = by_id[question_id]
            service, _, _ = run_fixture(raw)
            self.assertEqual(len(service.requests), len(raw["haystack_sessions"]) + 5)
            leaks = find_leaks(service.requests, raw)
            self.assertEqual(leaks, set(), f"question {question_id}")

    def test_the_check_notices_each_kind_of_leak(self):
        turn = {"role": "user", "content": "Hello"}
        leaky = [
            ("POST", "/users", {"id": "q_fixture01_abs__plain", "config": {}}),
            ("DELETE", "/users/fixture01_abs", None),
            ("POST", "/users/q_1/sessions", {"label": "answer_9f8e_1"}),
            ("POST", "/users/q_1/sessions", {"label": "filler_bb22"}),
            ("POST", "/users/q_1/sessions", {"turns": [{**turn, "has_answer": True}]}),
            ("POST", "/users/q_1/search", {"query": "x", "question_type": "y"}),
            ("POST", "/users/q_1/search", {"query": "x", "answer": "y"}),
            ("POST", "/users/q_1/search", {"query": "x", "answer_session_ids": []}),
            ("POST", "/users/q_1/search", {"query": "x", "haystack_session_ids": []}),
            ("POST", "/users/q_1/search", {"query": "x", "question_id": "y"}),
            ("GET", "/users/q_1?question_id=1", None),
        ]
        for request in leaky:
            with self.subTest(request):
                self.assertNotEqual(find_leaks([request], FIXTURE), set())


class ChatsTest(unittest.TestCase):
    def test_labels_follow_time_and_equal_times_keep_file_order(self):
        chats = parse_question(FIXTURE).chats
        self.assertEqual(
            [(chat.label, chat.session_id, chat.timestamp) for chat in chats],
            [
                ("s01", "filler_cc33", "2023-04-28T07:05:00"),
                ("s02", "answer_9f8e_1", "2023-05-02T23:59:00"),
                ("s03", "filler_aa11", "2023-05-10T09:00:00"),
                ("s04", "answer_9f8e_2", "2023-05-10T09:00:00"),
                ("s05", "filler_bb22", "2023-05-20T18:30:00"),
            ],
        )

    def test_dates_are_converted(self):
        self.assertEqual(to_time("2023/08/16 (Wed) 09:37"), "2023-08-16T09:37:00")
        self.assertEqual(to_time("2023/12/31 (Sun) 00:00"), "2023-12-31T00:00:00")
        with self.assertRaises(ValueError):
            to_time("2023-08-16 09:37")

    def test_chats_are_sent_in_order_with_only_role_and_content(self):
        service, _, _ = run_fixture()
        sent = service.bodies("/sessions")
        self.assertEqual([body["label"] for body in sent], ["s01", "s02", "s03", "s04", "s05"])
        for body in sent:
            self.assertEqual(set(body), {"label", "timestamp", "turns"})
            for turn in body["turns"]:
                self.assertEqual(set(turn), {"role", "content"})
        self.assertEqual(
            sent[1]["turns"],
            [
                {"role": "user", "content": "I keep two ferns by the window."},
                {"role": "assistant", "content": "Ferns like shade."},
            ],
        )

    def test_history_lists_of_different_lengths_are_an_error(self):
        raw = {**FIXTURE, "haystack_dates": FIXTURE["haystack_dates"][:-1]}
        with self.assertRaises(ValueError):
            parse_question(raw)


class MemoryTest(unittest.TestCase):
    def test_memory_id_is_a_hash_of_the_question_id(self):
        self.assertEqual(memory_id("06db6396", "plain"), "q_275ca884cc41__plain")

    def test_an_old_memory_is_deleted_before_a_new_one_is_made(self):
        service, _, _ = run_fixture()
        memory = memory_id("fixture01_abs", "plain")
        self.assertEqual(
            service.requests[:2],
            [
                ("DELETE", f"/users/{memory}", None),
                ("POST", "/users", {"id": memory, "config": {}}),
            ],
        )
        # And it is kept after the run.
        self.assertEqual([r[0] for r in service.requests].count("DELETE"), 1)

    def test_each_versions_config(self):
        decay = {"half_life_days": 42, "fade_cutoff": 0.2}
        reinforcement = {
            "search_top": 5, "search_min_similarity": 0.3, "search_boost": 0.1,
            "repeat_boost": 0.5, "same_fact_threshold": 0.80, "strength_cap": 2.0,
        }
        consolidation = {
            "candidate_threshold": 0.6, "candidates_max": 10, "reasoning_effort": "low",
        }
        for version, config in {
            "plain": {},
            "decay": {"w": 0.5, "decay": decay},
            "reinforce": {"w": 0.5, "reinforcement": reinforcement},
            "consolidate": {"consolidation": consolidation},
            "all": {"w": 0.5, "decay": decay, "reinforcement": reinforcement,
                    "consolidation": consolidation},
        }.items():
            with self.subTest(version):
                service, _, line = run_fixture(version=version)
                memory = memory_id("fixture01_abs", version)
                self.assertIn(
                    ("POST", "/users", {"id": memory, "config": config}), service.requests
                )
                self.assertEqual((line["version"], line["memory_id"]), (version, memory))

    def test_each_variants_config(self):
        """Each variant of task 4.1 is its version with one setting changed."""
        decay, reinforcement = VERSIONS["decay"]["decay"], VERSIONS["reinforce"]["reinforcement"]
        for name, config in {
            "decay-half-life-42": {"w": 0.5, "decay": {**decay, "half_life_days": 42}},
            "decay-half-life-84": {"w": 0.5, "decay": {**decay, "half_life_days": 84}},
            "reinforce-min-similarity-0.4": {
                "w": 0.5, "reinforcement": {**reinforcement, "search_min_similarity": 0.4}},
        }.items():
            with self.subTest(name):
                service, _, line = run_fixture(version=name)
                memory = memory_id("fixture01_abs", name)
                self.assertIn(("POST", "/users", {"id": memory, "config": config}),
                              service.requests)
                self.assertEqual((line["version"], line["memory_id"]), (name, memory))
        self.assertEqual(len(VARIANTS), 3)

    def test_a_variant_changes_only_its_setting_and_no_version(self):
        def settings(config):
            return {(block, setting): value for block, values in config.items()
                    for setting, value in (values.items() if isinstance(values, dict)
                                           else [("", values)])}

        before = {name: settings(config) for name, config in VERSIONS.items()}
        for name, variant in VARIANTS.items():
            with self.subTest(name):
                base, changed = before[variant.base], settings(config_of(name))
                self.assertEqual(base.keys(), changed.keys())
                # decay-half-life-42 was chosen in task 4.1, so it is decay's config now.
                own = (variant.block, variant.setting)
                expected = [] if name == "decay-half-life-42" else [own]
                self.assertEqual([k for k in base if base[k] != changed[k]], expected)
                self.assertEqual(changed[own], variant.value)
        self.assertEqual(config_of("decay-half-life-42"), VERSIONS["decay"])
        self.assertEqual({name: settings(config) for name, config in VERSIONS.items()}, before)
        self.assertEqual(set(VARIANTS) & set(VERSIONS), set())

    def test_a_variant_of_a_setting_its_version_lacks_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "plain has no setting decay.half_life_days"):
            Variant("plain", "decay", "half_life_days", 42).config

    def test_a_delete_that_fails_for_another_reason_is_an_error(self):
        service = FakeService()

        def send(method, path, body=None):
            if method == "DELETE":
                raise ServiceError(500, "broken")
            return service.send(method, path, body)

        with self.assertRaisesRegex(ServiceError, "500: broken"):
            run_question(parse_question(FIXTURE), "plain", send, FakeReader().read)
        self.assertEqual(service.requests, [])


class SearchTest(unittest.TestCase):
    def test_search_is_at_the_last_chat_when_the_question_is_earlier(self):
        service, reader, _ = run_fixture()
        self.assertEqual(
            service.bodies("/search"),
            [
                {
                    "query": "How many bonsai trees do I have?",
                    "time": "2023-05-20T18:30:00",
                    "limit": 30,
                }
            ],
        )
        # The reader still gets the question's own date.
        self.assertEqual(
            reader.calls, [("How many bonsai trees do I have?", "2023-05-20T10:00:00", [NOTE])]
        )

    def test_search_is_at_the_question_when_it_is_later(self):
        raw = {**FIXTURE, "question_date": "2023/06/01 (Thu) 08:00"}
        service, reader, _ = run_fixture(raw)
        self.assertEqual(service.bodies("/search")[0]["time"], "2023-06-01T08:00:00")
        self.assertEqual(reader.calls[0][1], "2023-06-01T08:00:00")


class EndOfDayTest(unittest.TestCase):
    def test_after_the_last_chat_the_days_end_then_the_search_then_the_stats(self):
        for date, time in [
            ("2023/06/01 (Thu) 08:00", "2023-06-01T08:00:00"),
            # Before the last chat, so the time is that chat's.
            ("2023/05/20 (Sat) 10:00", "2023-05-20T18:30:00"),
        ]:
            with self.subTest(date):
                service, _, line = run_fixture({**FIXTURE, "question_date": date})
                users = f"/users/{line['memory_id']}"
                self.assertEqual(
                    [(method, path) for method, path, _ in service.requests[-4:]],
                    [("POST", f"{users}/sessions"), ("POST", f"{users}/end-of-day"),
                     ("POST", f"{users}/search"), ("GET", f"{users}/stats")],
                )
                self.assertEqual(service.bodies("/end-of-day"), [{"time": time}])
                self.assertEqual(service.bodies("/search")[0]["time"], time)
                self.assertEqual(line["memory"], STATS)


class ResultsTest(unittest.TestCase):
    def test_the_line_has_every_field_and_no_answer_key(self):
        _, _, line = run_fixture()
        chat = {"notes_created": 2, "messages_with_notes": [1, 2]}
        self.assertEqual(
            line,
            {
                "question_id": "fixture01_abs",
                "hypothesis": "I don't know.",
                "version": "plain",
                "memory_id": memory_id("fixture01_abs", "plain"),
                "question_date": "2023-05-20T10:00:00",
                "search_time": "2023-05-20T18:30:00",
                "sessions": [
                    {"label": "s01", "session_id": "filler_cc33",
                     "timestamp": "2023-04-28T07:05:00", **chat},
                    {"label": "s02", "session_id": "answer_9f8e_1",
                     "timestamp": "2023-05-02T23:59:00", **chat},
                    {"label": "s03", "session_id": "filler_aa11",
                     "timestamp": "2023-05-10T09:00:00", **chat},
                    {"label": "s04", "session_id": "answer_9f8e_2",
                     "timestamp": "2023-05-10T09:00:00", **chat},
                    {"label": "s05", "session_id": "filler_bb22",
                     "timestamp": "2023-05-20T18:30:00", **chat},
                ],
                "retrieved": [NOTE],
                "memory": STATS,
                "reader": TOKENS,
            },
        )
        answer_key = {"question_type", "answer", "answer_session_ids", "has_answer"}
        self.assertEqual(answer_key & set(keys_in(line)), set())
        self.assertNotIn(FIXTURE["answer"], json.dumps(line))


class RunAllTest(unittest.TestCase):
    """Several questions at once: copies of the fixture with other ids and texts."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "new" / "results.jsonl"
        self.data_file = Path(folder.name) / "data.json"
        self.ids = ["one", "two", "three"]
        copies = [{**FIXTURE, "question_id": i, "question": f"Question {i}?"} for i in self.ids]
        self.data_file.write_text(json.dumps(copies), encoding="utf-8")

    def run_all(self, ids=None, reader=None, workers=2):
        self.service = FakeService()
        self.reader = reader or FakeReader()
        self.printed = io.StringIO()
        with contextlib.redirect_stdout(self.printed):
            return run_all(
                ids or self.ids, "plain", self.out, workers,
                self.service.send, self.reader.read, self.data_file,
            )

    def written(self):
        lines = self.out.read_text(encoding="utf-8").splitlines()
        return [json.loads(line)["question_id"] for line in lines]

    def test_every_question_is_written_once(self):
        self.assertEqual(self.run_all(), (3, 0, 0))
        self.assertEqual(sorted(self.written()), sorted(self.ids))

    def test_questions_already_written_are_skipped(self):
        self.assertEqual(self.run_all(["two"]), (1, 0, 0))
        self.assertEqual(self.run_all(), (2, 1, 0))
        self.assertEqual(sorted(call[0] for call in self.reader.calls),
                         ["Question one?", "Question three?"])
        self.assertEqual(sorted(self.written()), sorted(self.ids))
        self.assertEqual(self.run_all(), (0, 3, 0))
        self.assertEqual(self.service.requests, [])

    def test_a_question_that_fails_is_not_written_and_the_others_are(self):
        self.assertEqual(self.run_all(reader=FakeReader(fail_on="Question one?")), (2, 0, 1))
        self.assertEqual(sorted(self.written()), ["three", "two"])
        self.assertIn("FAILED one: RuntimeError: the reader failed", self.printed.getvalue())
        # Running again tries only the one that failed.
        self.assertEqual(self.run_all(), (1, 2, 0))
        self.assertEqual(sorted(self.written()), sorted(self.ids))

    def test_questions_run_at_the_same_time_but_their_chats_one_after_another(self):
        # Each reader call waits until all 3 have started. With fewer questions running at
        # the same time, this would time out and the questions would fail.
        barrier = threading.Barrier(3, timeout=10)

        class WaitingReader(FakeReader):
            def read(self, *args):
                barrier.wait()
                return super().read(*args)

        self.assertEqual(self.run_all(reader=WaitingReader(), workers=3), (3, 0, 0))
        for question_id in self.ids:
            path = f"/users/{memory_id(question_id, 'plain')}/sessions"
            labels = [body["label"] for _, p, body in self.service.requests if p == path]
            self.assertEqual(labels, ["s01", "s02", "s03", "s04", "s05"])

    def test_results_of_another_version_are_not_mixed_in(self):
        self.run_all(["one"])
        line = json.loads(self.out.read_text(encoding="utf-8"))
        self.out.write_text(json.dumps({**line, "version": "decay"}) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "another version: decay"):
            self.run_all()

    def test_an_incomplete_last_line_is_an_error(self):
        self.run_all(["one"])
        with open(self.out, "a", encoding="utf-8") as f:
            f.write('{"question_id": "tw')
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.run_all()

    def test_an_unknown_question_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "not in data.json: four"):
            load_questions(self.data_file, ["one", "four"])


class CommandTest(unittest.TestCase):
    def refused(self, *args):
        printed = io.StringIO()
        with contextlib.redirect_stderr(printed), self.assertRaises(SystemExit) as stopped:
            main(list(args))
        self.assertEqual(stopped.exception.code, 2)
        return printed.getvalue()

    def test_a_test_set_question_is_refused(self):
        for ids in (TEST_IDS[0], f"{DEV_IDS[0]},{TEST_IDS[-1]}", "eval/splits/test.txt"):
            if "/" in ids:
                ids = str(REPO_ROOT / ids)
            with self.subTest(ids):
                message = self.refused("--version", "plain", "--questions", ids, "--out", "x")
                self.assertIn("test-set questions need --allow-test", message)

    def test_the_exit_code_is_1_if_any_question_failed(self):
        args = ["--version", "plain", "--questions", DEV_IDS[0], "--out", "x"]
        for counts, code in [((1, 2, 0), 0), ((1, 2, 3), 1)]:
            printed = io.StringIO()
            with (
                mock.patch("eval.runner.run.run_all", return_value=counts),
                mock.patch("eval.runner.run.make_reader"),
                contextlib.redirect_stdout(printed),
            ):
                self.assertEqual(main(args), code)
            self.assertIn(f"done: 1, skipped: 2, failed: {counts[2]}", printed.getvalue())

    def test_an_unknown_version_is_refused(self):
        message = self.refused("--version", "none", "--questions", DEV_IDS[0], "--out", "x")
        self.assertIn("invalid choice: 'none'", message)

    def test_a_variant_is_refused_so_no_test_run_can_use_one(self):
        for name in VARIANTS:
            with self.subTest(name):
                message = self.refused("--version", name, "--questions", DEV_IDS[0], "--out", "x")
                self.assertIn(f"invalid choice: '{name}'", message)


class ServiceTest(unittest.TestCase):
    """The real connection, to a small server on this machine."""

    def setUp(self):
        test = self
        test.received = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def reply(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length).decode("utf-8")
                test.received.append((self.command, self.path, body))
                status, text = test.reply
                self.send_response(status)
                self.end_headers()
                self.wfile.write(text.encode("utf-8"))

            do_GET = do_POST = do_DELETE = reply

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.send = connect(f"http://127.0.0.1:{server.server_port}/")

    def test_a_reply_is_returned(self):
        self.reply = (201, '{"notes_created": 3}')
        self.assertEqual(self.send("POST", "/users/a", {"x": "é"}), {"notes_created": 3})
        method, path, body = self.received[0]
        self.assertEqual((method, path, json.loads(body)), ("POST", "/users/a", {"x": "é"}))

    def test_a_get_sends_no_body(self):
        self.reply = (200, "{}")
        self.assertEqual(self.send("GET", "/users/a/stats"), {})
        self.assertEqual(self.received, [("GET", "/users/a/stats", "")])

    def test_an_empty_reply_is_none(self):
        self.reply = (204, "")
        self.assertIsNone(self.send("DELETE", "/users/a"))

    def test_any_other_status_raises_with_the_services_message(self):
        for status, text, message in [
            (409, '{"error": "There is already a memory."}', "There is already a memory."),
            (500, "not JSON", "not JSON"),
        ]:
            with self.subTest(status):
                self.reply = (status, text)
                with self.assertRaises(ServiceError) as raised:
                    self.send("POST", "/users", {})
                self.assertEqual(raised.exception.status, status)
                self.assertIn(message, str(raised.exception))


if __name__ == "__main__":
    unittest.main()
