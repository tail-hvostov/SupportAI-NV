from enum import Enum
from pydantic import Field, model_validator
from pydantic.dataclasses import dataclass

from support_ai.gitlab.issue_trial.issue_trial import IssueTrialOptions

@dataclass
class RAGAskOptions:
    dialog_id : int | None = Field(default=None, description="Идентификатор диалога в системе. Если не указан, то создаётся новый диалог.")
    incoming_requests : list[str] = Field(min_length=1, description="Список новых сообщений пользователя.")

@dataclass
class RAGSubanswer:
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
    subanswers : list[RAGSubanswer] = Field(description="Список промежуточных ответов.")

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
    text : str = Field(description="Содержимое дополнительного блока текста.")

@dataclass
class RAGReviewOptions:
    """
    DTO для оценки и ручной доработки ответа.
    Если в списке отсутствует id какого-либо промежуточного ответа, то он считается отклонённым.
    """
    
    dialog_id : int = Field(description="Идентификатор диалога в системе.")
    split_complete : bool = Field(description="Флаг, обозначающий правильность расчленения запроса. Может использоваться для статистики.")
    content : list[RAGReviewParagraph | RAGReviewSubanswer] = Field(description="Список, представляющий конечный вид полного ответа на запрос, составленный из отредактированных промежуточных ответов и дополнительных вставок.")

    @model_validator(mode="after")
    def check_subans_uniqueness(self) -> 'RAGReviewOptions':
        expected_len = 0
        subans_ids = set()

        for item in self.content:
            if isinstance(item, RAGReviewSubanswer):
                expected_len += 1
                subans_ids.add(item.subans_id)
                if len(subans_ids) != expected_len:
                    raise ValueError("Subanswers' ids must be unique.")
        return self

@dataclass
class RAGReviewResponse:
    dialog_id : int = Field(description="id диалога.")
    dialog_state : RAGDialogStates = Field(description="Текущее состояние диалога.")
    full_answer : str = Field(description="Полный ответ на исходный запрос.")

@dataclass
class RAGQueryDialogOptions:
    dialog_id : int = Field(description="id диалога.")
    include_messages : bool = Field(default=False, description="Флаг, говорящий о том, нужно ли включать сообщения в вывод.")
    message_count : int | None = Field(default=None, description="Количество возвращаемых сообщений. Пустое значение означает, что нужно включить все сообщения.", ge=0)
    include_subanswers : bool = Field(default=False, description="Флаг, говорящий о том, нужно ли включать промежуточные ответы в вывод.")

class RAGDialogMessageOrigins(str, Enum):
    SUPPORT = "SUPPORT"
    USER = "USER"

@dataclass
class RAGDialogMessage:
    content : str = Field(description="Содержимое сообщения.")
    origin : RAGDialogMessageOrigins = Field(description="Автор сообщения.")

@dataclass
class RAGDialogHeader:
    dialog_id : int = Field(description="id диалога.")
    dialog_state : RAGDialogStates = Field(description="Текущее состояние диалога.")

@dataclass
class RAGQueryDialogResponse(RAGDialogHeader):
    subanswers : list[RAGSubanswer] | None = Field(description="Список промежуточных ответов. Отсутствует, если промежуточные ответы не запрашивались или не должны существовать.")
    messages : list[RAGDialogMessage] | None = Field(description="Список сообщений в порядке их получения. Отсутствует, если сообщения не запрашивались.")

@dataclass
class RAGPushMessagesOptions:
    dialog_id : int = Field(description="id диалога.")
    messages : list[RAGDialogMessage] = Field(description="Список новых сообщений.", min_length=1)

class RAGRegenerateStrategies(str, Enum):
    FINE = "approved"
    """Перегенерация ответов за счёт штрафов."""
    SAMPLING = "replaced"
    """Переформулировка ответа с помощью сэмплирования."""

@dataclass
class RAGRegenerateOptions:
    subans_id : int = Field(description="id промежуточного ответа.")
    correct_question : str | None = Field(default=None, description="Корректная формулировка промежуточного запроса.")
    strategy : RAGRegenerateStrategies = Field(default=RAGRegenerateStrategies.SAMPLING, description="Способ перегенерации.")

class RAGGitlabLoadingOptions(IssueTrialOptions):
    compression_needed : bool = True
    compression_threshold : float | None = Field(default=None, gt=0.0, lt=1.0)