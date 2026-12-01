from support_ai.rag.dtos import (
    RAGQueryDialogOptions,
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

@pytest.mark.parametrize(
    ["message_count"],
    [
        (1,),
        (0,),
        (None,)
    ]
)
def test_query_dialog_options_positive(message_count):
    RAGQueryDialogOptions(0, True, message_count, False)

def test_query_dialog_options_negative():
    with pytest.raises(ValidationError):
        RAGQueryDialogOptions(0, True, -3, False)