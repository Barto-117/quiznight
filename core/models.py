from typing import Literal
from pydantic import BaseModel, Field

class Question(BaseModel):
    question: str
    choices: list[str] = Field(int, min_items=4, max_items=4)
    correct_index: int = Field(ge=0, le=3)
    difficulty: Literal["easy", "medium", "hard"]
    explanation: str
    source_quote: str