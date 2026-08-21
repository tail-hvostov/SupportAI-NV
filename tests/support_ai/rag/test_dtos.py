from support_ai.rag.dtos import RAGReviewSubanswerMark, RAGReviewSubanswer
from pydantic import ValidationError
import pytest

@pytest.mark.parametrize(
    ["question", "answer", "mark"],
    [
        ("q", "a", RAGReviewSubanswerMark.CONFIRMED),
        ("q", None, RAGReviewSubanswerMark.REJECTED),
        (None, "a", RAGReviewSubanswerMark.APPROVED),
        (None, None, RAGReviewSubanswerMark.CONFIRMED),
        ("q", "a", RAGReviewSubanswerMark.REPLACED)
    ]
)
def test_subanswer_review_validation_positive(question, answer, mark):
    RAGReviewSubanswer(0, question, answer, mark)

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
        RAGReviewSubanswer(0, question, answer, RAGReviewSubanswerMark.REPLACED)