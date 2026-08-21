from support_ai.rag.dtos import (
    RAGReviewOptions,
    RAGReviewParagraph,
    RAGReviewSubanswerMark,
    RAGReviewSubanswer
)
from pydantic import ValidationError
import pytest

@pytest.mark.parametrize(
    ["question", "answer", "mark"],
    [
        ("q", "a", RAGReviewSubanswerMark.CONFIRMED),
        ("q", None, RAGReviewSubanswerMark.CONFIRMED),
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

def test_review_options_positive():
    approved = [1, 2, 3]
    subanswers : list[RAGReviewSubanswer | RAGReviewParagraph] = [RAGReviewSubanswer(i, None, None, RAGReviewSubanswerMark.APPROVED) for i in approved]
    RAGReviewOptions(0, False, subanswers)

def test_review_options_negative():
    approved = [1, 1, 2, 3]
    subanswers : list[RAGReviewSubanswer | RAGReviewParagraph] = [RAGReviewSubanswer(i, None, None, RAGReviewSubanswerMark.APPROVED) for i in approved]
    with pytest.raises(ValidationError):
        RAGReviewOptions(0, False, subanswers)