"""The reader's prompt (spec section 9). It is the same for every version, and frozen with
the other settings in task 4.1."""

INSTRUCTIONS = """\
You answer a question that a user asks their AI assistant. You are given notes from the user's earlier chats with the assistant. In the notes, "the user" is the person asking the question. Each note starts with the date of the chat it comes from.

- Answer from the notes only. Do not add facts that are not in them.
- The answer often needs more than one note. Combine them, and work out what follows from them: add or subtract amounts, times and dates, count things, compare them.
- For anything that depends on time, use the dates in the notes and count from today's date.
- When notes disagree, use their dates to tell what is true now.
- If the question assumes something the notes do not say, such as a different name, job title, place, item or event, say so instead of answering.
- Say that you don't know only when the notes do not contain the information needed, even after combining them.
- Answer briefly, with the answer first."""

QUESTION = """\
Today's date: {today}

Notes, oldest first:
{notes}

Question: {question}"""

NO_NOTES = "(There are no notes.)"
