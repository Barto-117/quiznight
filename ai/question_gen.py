import json
import logging
import random
import re

from pydantic import ValidationError

from ai.llm import ask_structured
from core.models import Question, Questions

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2

RULES = """Rules:
- Exactly one choice is correct; the other three must be plausible but clearly wrong
  according to the text, and of the same type as the correct one (years with years, etc.).
- Don't use any knowledge that isn't in the text.
- Questions must address different facts from the text and must not answer each other.
- source_quote must be copied word for word from the text.
- difficulty: easy, medium or hard.
- Reply with a single JSON object.
"""


def build_instructions(n: int) -> str:
    plural = "s" if n != 1 else ""
    return (
        "You write trivia questions for a quiz game.\n\n"
        f"Write exactly {n} multiple-choice question{plural} in Polish "
        "that can be answered using only the text below.\n"
        f"{RULES}"
    )


def build_prompt(instructions: str, text: str) -> str:
    return f'{instructions}\n\nTEXT:\n"""\n{text}\n"""'


def clean_text(text: str) -> str:
    text = re.sub(r"\[\d+\]", "", text)
    return " ".join(text.split())


def normalize(s: str) -> str:
    return " ".join(s.split()).casefold()


def passes_checks(q: Question, text: str) -> bool:
    if normalize(q.source_quote) not in normalize(text):
        logger.warning("Rejected: source_quote not found in text: %s", q.source_quote)
        return False
    normalized_choices = [normalize(c) for c in q.choices]
    if len(set(normalized_choices)) != len(normalized_choices) or "" in normalized_choices:
        logger.warning("Rejected: duplicate or empty choices: %s", q.question)
        return False
    return True


def is_duplicate(q: Question, accepted: list[Question]) -> bool:
    for other in accepted:
        if (normalize(q.source_quote) == normalize(other.source_quote)
                or normalize(q.question) == normalize(other.question)):
            logger.warning("Rejected: duplicate of an accepted question: %s", q.question)
            return True
    return False


def shuffle_choices(q: Question) -> Question:
    correct_text = q.choices[q.correct_index]
    choices = q.choices[:]
    random.shuffle(choices)
    return q.model_copy(update={"choices": choices, "correct_index": choices.index(correct_text)})


def generate_questions(text: str, n: int = 5, task: str = "simple") -> list[Question]:
    text = clean_text(text)
    prompt = build_prompt(build_instructions(n), text)
    accepted: list[Question] = []

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            batch = ask_structured(prompt, task, Questions)
        except ValidationError as e:
            logger.warning("Attempt %d: invalid format: %s", attempt, e)
            continue

        for q in batch.questions:
            if is_duplicate(q, accepted) or not passes_checks(q, text):
                continue
            accepted.append(shuffle_choices(q))

        logger.info("Attempt %d: %d of %d questions accepted", attempt, len(accepted), len(batch.questions))
        if accepted:
            save_questions(accepted)
            break
    if not accepted:
        logger.error("Giving up after %d attempts", MAX_ATTEMPTS)
    return accepted[:n]

def save_questions(questions: list[Question], filename: str = "data/sample_questions.json"):
    data = [q.model_dump(mode="json") for q in questions]

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)