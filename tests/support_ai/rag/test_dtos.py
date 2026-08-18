from support_ai.rag.dtos import RAGSubanswerMark, RAGSubanswerReview
from pydantic import ValidationError
import pytest

@pytest.mark.parametrize(
    ["question", "answer", "mark"],
    [
        ("q", "a", RAGSubanswerMark.CONFIRMED),
        ("q", None, RAGSubanswerMark.REJECTED),
        (None, "a", RAGSubanswerMark.APPROVED),
        (None, None, RAGSubanswerMark.CONFIRMED),
        ("q", "a", RAGSubanswerMark.REPLACED)
    ]
)
def test_subanswer_review_validation_positive(question, answer, mark):
    RAGSubanswerReview(0, question, answer, mark)

@pytest.mark.parametrize(
    ["question", "answer"],
    [
        ("q", None),
        (None, "a"),
        (None, None)
    ]
)
def test_subanswer_review_validation_negative(question, answer):
    with pytest.raises(ValidationError):
        RAGSubanswerReview(0, question, answer, RAGSubanswerMark.REPLACED)