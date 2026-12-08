import contextlib
import copy
import io
import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from eval.reader.reader import build_request
from eval.reference import common, full_history, raw_search
from eval.runner.batch import DATA_FILE, REPO_ROOT, answer_questions
from eval.runner.questions import Chat, Question, parse_question
from eval.tests.test_runner import DEV_IDS, FIXTURE, TEST_IDS, find_leaks

TOKENS = {"model": "fake", "input_tokens": 7}


def chat(label, timestamp, *contents):
    """A chat whose messages are alternately from the user and the assistant."""
    roles = ["user", "assistant"] * len(contents)
    turns = [{"role": role, "content": text} for role, text in zip(roles, contents)]
    return Chat(label, f"raw_{label}", timestamp, turns)


class FakeReader:
    """Records what it was given, and the request the real reader would send."""

    def __init__(self):
        self.calls = []
        self.requests = []

    def read(self, question, question_date, notes):
        self.calls.append((question, question_date, copy.deepcopy(notes)))
        self.requests.append(build_request(question, question_date, notes))
        return "An answer.", dict(TOKENS)


class FakeOpenAI:
    """Stands in for the OpenAI client's embeddings. `vectors` gives each text's vector."""

    def __init__(self, vectors=lambda texts: [[1.0, 0.0]] * len(texts)):
        self.requests = []
        self.vectors = vectors
        self.embeddings = SimpleNamespace(create=self.create)

    def create(self, **request):
        self.requests.append(copy.deepcopy(request))
        data = [
            SimpleNamespace(index=i, embedding=vector)
            for i, vector in enumerate(self.vectors(request["input"]))
        ]
        # Out of order: only the index says which text each belongs to.
        return SimpleNamespace(data=data[::-1], usage=SimpleNamespace(prompt_tokens=123))


class WrittenChatTest(unittest.TestCase):
    def test_a_chat_is_its_date_and_then_its_messages(self):
        written = common.write_chat(
            chat("s01", "2023-10-09T07:00:00", "I moved.\nTo Dubai.", "Welcome!", "")
        )
        self.assertEqual(
            written,
            "Chat on 2023-10-09 (Monday) 07:00:\n"
            "user: I moved.\nTo Dubai.\n"
            "assistant: Welcome!\n"
            "user: ",
        )

    def test_the_reader_gets_the_chats_as_its_notes(self):
        question = parse_question(FIXTURE)
        reader = FakeReader()
        full_history.answer_question(question, reader.read)
        content = reader.requests[0]["messages"][1]["content"]
        # Oldest first; the two chats at the same time keep their order in the file.
        dates = [line for line in content.splitlines() if line.startswith("- Chat on")]
        self.assertEqual(
            dates,
            [
                "- Chat on 2023-04-28 (Friday) 07:05:",
                "- Chat on 2023-05-02 (Tuesday) 23:59:",
                "- Chat on 2023-05-10 (Wednesday) 09:00:",
                "- Chat on 2023-05-10 (Wednesday) 09:00:",
                "- Chat on 2023-05-20 (Saturday) 18:30:",
            ],
        )
        self.assertLess(content.index("good soup"), content.index("third fern"))
        # The question's own date, although a chat is later.
        self.assertTrue(content.startswith("Today's date: 2023-05-20 (Saturday) 10:00\n"))


class FullHistoryTest(unittest.TestCase):
    def test_results_line(self):
        line = full_history.answer_question(parse_question(FIXTURE), FakeReader().read)
        sessions = line.pop("sessions")
        self.assertEqual(
            line,
            {
                "question_id": "fixture01_abs",
                "hypothesis": "An answer.",
                "version": "full-history",
                "question_date": "2023-05-20T10:00:00",
                "reader": TOKENS,
            },
        )
        self.assertEqual(len(sessions), 5)
        self.assertEqual(
            sessions[1],
            {"label": "s02", "session_id": "answer_9f8e_1", "timestamp": "2023-05-02T23:59:00"},
        )


class CutTest(unittest.TestCase):
    def test_only_the_first_8000_tokens_are_kept(self):
        encode = raw_search.encoding().encode_ordinary
        text = " apple" * 9000
        self.assertEqual(len(encode(text)), 9000)  # one token each
        self.assertEqual(raw_search.cut(text), " apple" * 8000)

    def test_a_text_of_8000_tokens_or_fewer_is_unchanged(self):
        for text in [" apple" * 8000, "user: Hi <|endoftext|> é 🚲", ""]:
            self.assertEqual(raw_search.cut(text), text)

    def test_chats_and_question_are_cut_before_they_are_embedded(self):
        long = " apple" * 9000
        question = Question("q", long, "2023-01-02T00:00:00",
                            [chat("s01", "2023-01-01T00:00:00", long)])
        client = FakeOpenAI()
        reader = FakeReader()
        raw_search.answer_question(question, raw_search.make_embed(client), reader.read)
        for text in client.requests[0]["input"]:
            self.assertEqual(len(raw_search.encoding().encode_ordinary(text)), 8000)
        # The reader still gets the whole chat and the whole question.
        self.assertEqual(reader.calls[0][0], long)
        self.assertIn(long, reader.calls[0][2][0]["text"])


class RawSearchTest(unittest.TestCase):
    def search(self, similarities):
        """Runs a question with one chat a day, each at this similarity to the question."""
        chats = [chat(f"s{i:02d}", f"2023-01-{i:02d}T00:00:00", f"Message {i}")
                 for i in range(1, len(similarities) + 1)]
        question = Question("q1", "Which?", "2023-02-01T09:08:00", chats)

        def vectors(texts):
            # The question points along the first axis. Each chat's vector has its own
            # length, which must not matter.
            angles = [math.acos(s) for s in similarities]
            return [
                [(i + 1) * math.cos(a), (i + 1) * math.sin(a)] for i, a in enumerate(angles)
            ] + [[5.0, 0.0]]

        self.client = FakeOpenAI(vectors)
        self.reader = FakeReader()
        return raw_search.answer_question(
            question, raw_search.make_embed(self.client), self.reader.read
        )

    def test_the_top_10_go_to_the_reader_oldest_first(self):
        #               s01  s02  s03  s04  s05  s06  s07  s08  s09  s10  s11  s12
        line = self.search([.10, .90, .20, .80, .05, .70, .30, .60, .40, .50, .95, .15])
        best_first = ["s11", "s02", "s04", "s06", "s08", "s10", "s09", "s07", "s03", "s12"]
        self.assertEqual([found["label"] for found in line["retrieved"]], best_first)
        for found, similarity in zip(
            line["retrieved"], [.95, .90, .80, .70, .60, .50, .40, .30, .20, .15], strict=True
        ):
            self.assertAlmostEqual(found["similarity"], similarity)

        _, date, notes = self.reader.calls[0]
        self.assertEqual(date, "2023-02-01T09:08:00")
        self.assertEqual(
            [note["created_at"][8:10] for note in notes],
            ["02", "03", "04", "06", "07", "08", "09", "10", "11", "12"],  # not 01 or 05
        )
        self.assertEqual(notes[0]["text"], "Chat on 2023-01-02 (Monday) 00:00:\nuser: Message 2")

    def test_equally_similar_chats_stay_in_time_order(self):
        chats = [chat(f"s{i:02d}", f"2023-01-{i:02d}T00:00:00", "Hi") for i in range(1, 13)]
        question = Question("q1", "Which?", "2023-02-01T09:08:00", chats)
        embed = raw_search.make_embed(FakeOpenAI())  # the same vector for every text
        line = raw_search.answer_question(question, embed, FakeReader().read)
        self.assertEqual(
            [found["label"] for found in line["retrieved"]], [f"s{i:02d}" for i in range(1, 11)]
        )

    def test_fewer_than_10_chats(self):
        self.assertEqual(len(self.search([.1, .2])["retrieved"]), 2)

    def test_one_embeddings_call_for_all_chats_and_the_question(self):
        self.search([.1, .2, .3])
        self.assertEqual(
            self.client.requests,
            [
                {
                    "model": "text-embedding-3-small",
                    # Without the chats' dates.
                    "input": ["user: Message 1", "user: Message 2", "user: Message 3", "Which?"],
                    "encoding_format": "float",
                }
            ],
        )

    def test_results_line(self):
        line = self.search([.1, 1.0])
        self.assertEqual(
            line,
            {
                "question_id": "q1",
                "hypothesis": "An answer.",
                "version": "raw-search",
                "question_date": "2023-02-01T09:08:00",
                "sessions": [
                    {"label": "s01", "session_id": "raw_s01", "timestamp": "2023-01-01T00:00:00"},
                    {"label": "s02", "session_id": "raw_s02", "timestamp": "2023-01-02T00:00:00"},
                ],
                "retrieved": [
                    {"label": "s02", "similarity": mock.ANY},
                    {"label": "s01", "similarity": mock.ANY},
                ],
                "reader": TOKENS,
                "embedding": {"model": "text-embedding-3-small", "input_tokens": 123},
            },
        )
        json.dumps(line)  # plain numbers, not numpy's

    def test_a_missing_embedding_is_an_error(self):
        question = parse_question(FIXTURE)
        embed = raw_search.make_embed(FakeOpenAI(lambda texts: [[1.0, 0.0]] * (len(texts) - 1)))
        with self.assertRaisesRegex(ValueError, "expected 6 embeddings, got 5"):
            raw_search.answer_question(question, embed, FakeReader().read)


class LeakTest(unittest.TestCase):
    """Nothing sent to OpenAI holds the answer key or a raw id (spec section 6)."""

    def sent(self, raw):
        question = parse_question(raw)
        client, reader = FakeOpenAI(), FakeReader()
        raw_search.answer_question(question, raw_search.make_embed(client), reader.read)
        full_history.answer_question(question, reader.read)
        requests = [("POST", "/openai", body) for body in client.requests + reader.requests]
        self.assertEqual(len(requests), 3)
        return requests

    def test_fixture(self):
        requests = self.sent(FIXTURE)
        self.assertEqual(find_leaks(requests, FIXTURE), set())
        self.assertNotIn(FIXTURE["answer"], json.dumps(requests))
        # The chats themselves were sent.
        self.assertTrue(all("two ferns" in json.dumps(request) for request in requests))

    @unittest.skipUnless(DATA_FILE.exists(), "the LongMemEval data is not here")
    def test_ten_development_questions(self):
        with open(DATA_FILE, encoding="utf-8") as f:
            by_id = {raw["question_id"]: raw for raw in json.load(f)}
        for question_id in DEV_IDS[::10]:
            raw = by_id[question_id]
            self.assertEqual(find_leaks(self.sent(raw), raw), set(), f"question {question_id}")


class CommandTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "new" / "results.jsonl"
        self.data_file = Path(folder.name) / "data.json"
        self.ids = ["one", "two", "three"]
        copies = [{**FIXTURE, "question_id": i, "question": f"Question {i}?"} for i in self.ids]
        self.data_file.write_text(json.dumps(copies), encoding="utf-8")

    def answer_all(self, fail_on=None, ids=None):
        self.asked = []

        def read(question, question_date, notes):
            self.asked.append(question)
            if question == fail_on:
                raise RuntimeError("the reader failed")
            return "An answer.", dict(TOKENS)

        self.printed = io.StringIO()
        with contextlib.redirect_stdout(self.printed):
            return answer_questions(
                ids or self.ids, "full-history", self.out, 2,
                lambda question: full_history.answer_question(question, read),
                lambda line: "answered", self.data_file,
            )

    def written(self):
        lines = self.out.read_text(encoding="utf-8").splitlines()
        return sorted(json.loads(line)["question_id"] for line in lines)

    def test_finished_questions_are_skipped(self):
        self.assertEqual(self.answer_all(ids=["two"]), (1, 0, 0))
        self.assertEqual(self.answer_all(), (2, 1, 0))
        self.assertEqual(sorted(self.asked), ["Question one?", "Question three?"])
        self.assertEqual(self.written(), sorted(self.ids))

    def test_a_question_that_fails_is_not_written_and_the_others_are(self):
        self.assertEqual(self.answer_all(fail_on="Question one?"), (2, 0, 1))
        self.assertEqual(self.written(), ["three", "two"])
        self.assertIn("FAILED one: RuntimeError: the reader failed", self.printed.getvalue())

    def test_the_two_reference_points_cannot_share_a_file(self):
        self.answer_all(ids=["two"])
        line = json.loads(self.out.read_text(encoding="utf-8"))
        self.out.write_text(json.dumps({**line, "version": "raw-search"}) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "another version: raw-search"):
            self.answer_all()

    def test_exit_codes(self):
        args = ["--questions", DEV_IDS[0], "--out", str(self.out)]
        for module in (raw_search, full_history):
            for counts, code in [((1, 2, 0), 0), ((1, 2, 3), 1)]:
                with (
                    mock.patch.object(module, "make_answer"),
                    mock.patch("eval.reference.common.answer_questions", return_value=counts),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    self.assertEqual(module.main(args), code)

    def test_test_set_questions_are_refused(self):
        for module in (raw_search, full_history):
            for ids in (TEST_IDS[0], str(REPO_ROOT / "eval" / "splits" / "test.txt")):
                printed = io.StringIO()
                with contextlib.redirect_stderr(printed), self.assertRaises(SystemExit):
                    module.main(["--questions", ids, "--out", str(self.out)])
                self.assertIn("test-set questions need --allow-test", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
