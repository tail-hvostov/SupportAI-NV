from pydantic import Field
from pydantic.dataclasses import dataclass

@dataclass
class RAGAskOptions:
    dialog_id : int | None = Field(default=None, description="Идентификатор диалога в системе. Если не указан, то создаётся новый диалог.")
    incoming_requests : list[str] = Field(min_length=1, description="Список новых сообщений пользователя.")

@dataclass
class RAGAskSubanswer:
    subans_id : int
    question : str
    answer : str

@dataclass
class RAGAskResponse:
    dialog_id : int
    subanswers : list[RAGAskSubanswer]