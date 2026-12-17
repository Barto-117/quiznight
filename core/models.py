from typing import Literal
from pydantic import BaseModel, Field

class Question(BaseModel):
    question: str
    choices: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3, description="Index (0-3) of the correct option in choices")
    difficulty: Literal["easy", "medium", "hard"]
    explanation: str = Field(description="One sentence explaining why the answer is correct")
    source_quote: str = Field(description="Sentence copied word for word from the text that proves the answer")

class Questions(BaseModel):
    questions: list[Question] = Field(min_length=1, max_length=10)