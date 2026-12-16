import json
import logging
import random
import re

from pydantic import ValidationError
from ai.llm import ask, ask_structured
from core.models import Question

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2

INSTRUCTIONS = """You write trivia questions for a quiz game.

Write multiple-choice question in Polish that can be answered using only the text below.
Rules:
- Exactly one choice is correct; the other three must be plausible but clearly wrong
  according to the text, and of the same type as the correct one (years with years, etc.).
- Don't use any knowledge that isn't in the text.
- source_quote must be copied word for word from the text.
- difficulty: easy, medium or hard.
- Reply with a single JSON object.
"""


def clean_text(text: str) -> str:
    text = re.sub(r"\[\d+\]", "", text)
    return " ".join(text.split())


def normalize(s: str) -> str:
    return " ".join(s.split()).casefold()


def build_prompt(text: str) -> str:
    schema = json.dumps(Question.model_json_schema(), ensure_ascii=False)
    return f'{INSTRUCTIONS}{schema}\n\nTEXT:\n"""\n{text}\n"""'


def passes_checks(q: Question, text: str) -> bool:
    if normalize(q.source_quote) not in normalize(text):
        logging.warning("Rejected: source_quote not found in text" + q.source_quote)
        return False
    normalized_choices = [normalize(c) for c in q.choices]
    if len(set(normalized_choices)) != len(normalized_choices) or "" in normalized_choices:
        logging.warning("Rejected: duplicate or empty choices")
        return False
    return True


def shuffle_choices(q: Question) -> Question:
    correct_text = q.choices[q.correct_index]
    choices = q.choices[:]
    random.shuffle(choices)
    return q.model_copy(update={"choices": choices, "correct_index": choices.index(correct_text)})


def generate_question(text: str) -> Question | None:
    text = clean_text(text)
    prompt = build_prompt(text)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            q = ask_structured(prompt, "simple", Question)
        except ValidationError as e:
            logging.warning("Attempt %d: invalid format: %s | raw: %.200s", attempt, e, raw)
            continue
        if passes_checks(q, text):
            return shuffle_choices(q)

    logging.error("Giving up after %d attempts", MAX_ATTEMPTS)
    return None