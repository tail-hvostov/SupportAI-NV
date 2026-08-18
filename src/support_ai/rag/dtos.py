from pydantic import Field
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

@dataclass
class RAGAskResponse:
    dialog_id : int = Field(description="id диалога.")
    subanswers : list[RAGAskSubanswer] = Field(description="Список промежуточных ответов.")