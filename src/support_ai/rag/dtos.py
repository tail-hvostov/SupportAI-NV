from enum import Enum
from pydantic import Field, model_validator
from pydantic.dataclasses import dataclass

@dataclass
class RAGAskOptions:
    dialog_id : int | None = Field(default=None, description="Идентификатор диалога в системе. Если не указан, то создаётся новый диалог.")
    incoming_requests : list[str] = Field(min_length=1, description="Список новых сообщений пользователя.")

@dataclass
class RAGAskSubanswer:
    subans_id : int = Field(description="id промежуточного ответа.")
    question : str = Field(description="Выделенный вопрос (запрос) пользователя.")
    answer : str = Field(description="Предлагаемый ответ на вопрос.")

class RAGDialogStates(str, Enum):
    AWAIT_ASKING = "await_asking"
    """Все предыдущие вопросы и ответы подтверждены и сохранены. Возможно получение новых вопросов."""
    SUBANSWER_REVIEW = "subanswer_review"
    """Ожидается проверка промежуточных ответов."""
    FINAL_REVIEW = "final_review"
    """Промежуточные вопросы и ответы сохранены."""

@dataclass
class RAGAskResponse:
    dialog_id : int = Field(description="id диалога.")
    dialog_state : RAGDialogStates = Field(description="Текущее состояние диалога.")
    subanswers : list[RAGAskSubanswer] = Field(description="Список промежуточных ответов.")

class RAGSubanswerMark(str, Enum):
    APPROVED = "approved"
    """Оценка, когда промежуточный ответ полностью устраивает. За такую оценку система начисляет вознаграждения."""
    REPLACED = "replaced"
    """Оценка, когда промежуточный ответ не устроил полностью и работник указал свой ответ. За такую оценку начисляются сильные штрафы."""
    CONFIRMED = "confirmed"
    """Оценка, когда ответ в целом устраивает. Бонусы за такую оценку не предусмотрены."""
    REJECTED = "rejected"
    """Промежуточный ответ расценён как избыточный и должен быть отброшен."""

@dataclass
class RAGSubanswerReview:
    subans_id : int = Field(description="id промежуточного ответа.")
    correct_question : str | None = Field(default=None, description="Корректная формулировка промежуточного запроса. Обязательна для REPLACED.")
    correct_answer : str | None = Field(default=None, description="Корректная формулировка промежуточного ответа. Обязательна для REPLACED.")
    mark : RAGSubanswerMark = Field(description="Оценка промежуточного ответа.")

    @model_validator(mode="after")
    def check_mark_compliance(self) -> 'RAGSubanswerReview':
        if self.mark == RAGSubanswerMark.REPLACED:
            if (self.correct_question is None) or (self.correct_answer is None):
                raise ValueError("Correct question and answer must be provided for \"replaced\".")
        return self

@dataclass
class RAGReviewOptions:
    dialog_id : int = Field(description="Идентификатор диалога в системе.")