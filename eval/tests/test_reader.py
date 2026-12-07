import unittest
from types import SimpleNamespace

from eval.reader.prompt import INSTRUCTIONS, NO_NOTES
from eval.reader.reader import ReaderError, build_request, parse_reply


def note(text, created_at):
    return {"id": 1, "text": text, "created_at": created_at, "source_sessions": ["s01"],
            "similarity": 0.5}


class RequestTest(unittest.TestCase):
    def build(self, notes=()):
        return build_request("How many ferns do I have?", "2023-11-08T09:08:00", list(notes))

    def test_settings(self):
        request = self.build()
        messages = request.pop("messages")
        # Exactly these settings, so no temperature.
        self.assertEqual(
            request,
            {
                "model": "gpt-6-luna",
                "reasoning_effort": "low",
                "max_completion_tokens": 4000,
                "prompt_cache_options": {"mode": "explicit"},
            },
        )
        self.assertEqual([message["role"] for message in messages], ["system", "user"])
        self.assertEqual(messages[0]["content"], INSTRUCTIONS)

    def test_notes_are_listed_oldest_first(self):
        # In search order: best first.
        request = self.build(
            [
                note("newest", "2023-10-09T07:00:00"),
                note("middle, found first", "2023-08-16T09:37:00"),
                note("oldest {braces}", "2022-12-31T23:59:00"),
                note("middle, found second", "2023-08-16T09:37:00"),
            ]
        )
        self.assertEqual(
            request["messages"][1]["content"],
            "Today's date: 2023-11-08 (Wednesday) 09:08\n"
            "\n"
            "Notes, oldest first:\n"
            "- oldest {braces}\n"
            "- middle, found first\n"
            "- middle, found second\n"
            "- newest\n"
            "\n"
            "Question: How many ferns do I have?",
        )

    def test_no_notes(self):
        content = self.build()["messages"][1]["content"]
        self.assertIn(f"Notes, oldest first:\n{NO_NOTES}\n", content)


class ReplyTest(unittest.TestCase):
    def reply(self, content="Three.", finish_reason="stop", cache_write_tokens=20):
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason=finish_reason, message=SimpleNamespace(content=content)
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=900,
                completion_tokens=70,
                prompt_tokens_details=SimpleNamespace(
                    cached_tokens=10, cache_write_tokens=cache_write_tokens
                ),
                completion_tokens_details=SimpleNamespace(reasoning_tokens=60),
            ),
        )

    def test_answer_and_token_counts(self):
        answer, tokens = parse_reply(self.reply(" Three.\n"))
        self.assertEqual(answer, "Three.")
        self.assertEqual(
            tokens,
            {
                "model": "gpt-6-luna",
                "input_tokens": 900,
                "cached_tokens": 10,
                "cache_write_tokens": 20,
                "output_tokens": 70,
                "reasoning_tokens": 60,
            },
        )

    def test_missing_counts_are_zero(self):
        _, tokens = parse_reply(self.reply(cache_write_tokens=None))
        self.assertEqual(tokens["cache_write_tokens"], 0)

    def test_an_answer_cut_off_at_the_token_limit_raises(self):
        with self.assertRaisesRegex(ReaderError, '"length"'):
            parse_reply(self.reply(finish_reason="length"))

    def test_an_empty_answer_raises(self):
        for content in ("", " \n", None):
            with self.subTest(content), self.assertRaisesRegex(ReaderError, "empty"):
                parse_reply(self.reply(content))


if __name__ == "__main__":
    unittest.main()
