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
    REVIEW = "subanswer_review"
    """Ожидается проверка промежуточных ответов и дополнение полного ответа."""

@dataclass
class RAGAskResponse:
    dialog_id : int = Field(description="id диалога.")
    dialog_state : RAGDialogStates = Field(description="Текущее состояние диалога.")
    subanswers : list[RAGAskSubanswer] = Field(description="Список промежуточных ответов.")

class RAGReviewSubanswerMark(str, Enum):
    APPROVED = "approved"
    """Оценка, когда промежуточный ответ полностью устраивает. За такую оценку система начисляет вознаграждения."""
    REPLACED = "replaced"
    """Оценка, когда промежуточный ответ не устроил полностью и работник указал свой ответ. За такую оценку начисляются сильные штрафы."""
    CONFIRMED = "confirmed"
    """Оценка, когда ответ в целом устраивает. Бонусы за такую оценку не предусмотрены."""

@dataclass
class RAGReviewSubanswer:
    subans_id : int = Field(description="id промежуточного ответа.")
    correct_question : str | None = Field(default=None, description="Корректная формулировка промежуточного запроса. Обязательна для REPLACED.")
    correct_answer : str | None = Field(default=None, description="Корректная формулировка промежуточного ответа. Обязательна для REPLACED.")
    mark : RAGReviewSubanswerMark = Field(description="Оценка промежуточного ответа.")

    @model_validator(mode="after")
    def check_mark_compliance(self) -> 'RAGReviewSubanswer':
        if self.mark == RAGReviewSubanswerMark.REPLACED:
            if (self.correct_question is None) or (self.correct_answer is None):
                raise ValueError("Correct question and answer must be provided for \"replaced\".")
        return self

@dataclass
class RAGReviewParagraph:
    text : str

@dataclass
class RAGReviewOptions:
    dialog_id : int = Field(description="Идентификатор диалога в системе.")
    split_complete : bool = Field(description="Флаг, обозначающий правильность расчленения запроса. Может использоваться для статистики.")
    content : list[RAGReviewParagraph | RAGReviewSubanswer] = Field(description="Список, представляющий конечный вид полного ответа на запрос, составленный из отредактированных промежуточных ответов и дополнительных вставок.")
    rejected_subanswers : list[int] = Field(description="Список идентификаторов промежуточных ответов, которые были признаны избыточными и должны быть отброшены. Для отброшенных ответов не применяются какие-либо штрафы.")

@dataclass
class RAGReviewResponse:
    full_answer : str