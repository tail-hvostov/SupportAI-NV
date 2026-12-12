from pydantic import (
    BaseModel,
    RootModel,
    Field,
    model_validator
)
from support_ai.rag.dtos import (
    RAGAskResponse,
    RAGDialogHeader,
    RAGDialogMessage,
    RAGGitlabLoadingOptions,
    RAGQueryDialogResponse,
    RAGRegenerateStrategies,
    RAGReviewParagraph,
    RAGReviewResponse,
    RAGReviewSubanswer,
    RAGSubanswer
)

class UpdateQuansBody(BaseModel):
    question : str
    answer : str
    num_questions : int

class UpdateQuanBody(BaseModel):
    question : str
    answer : str

class RegenerateResponse(BaseModel, RAGSubanswer):
    pass

class GetDialogQuery(BaseModel):
    include_messages : bool = Field(default=False, description="Флаг, говорящий о том, нужно ли включать сообщения в вывод.")
    message_count : int | None = Field(default=None, description="Количество возвращаемых сообщений. Пустое значение означает, что нужно включить все сообщения.", ge=0)
    include_subanswers : bool = Field(default=False, description="Флаг, говорящий о том, нужно ли включать промежуточные ответы в вывод.")

class AskBody(BaseModel):
    incoming_requests : list[str] = Field(min_length=1, description="Список новых сообщений пользователя.")

class RegenerateBody(BaseModel):
    correct_question : str | None = Field(default=None, description="Корректная формулировка промежуточного запроса.")
    strategy : RAGRegenerateStrategies = Field(default=RAGRegenerateStrategies.SAMPLING, description="Способ перегенерации.")

class ReviewBody(BaseModel):
    """
    DTO для оценки и ручной доработки ответа.
    Если в списке отсутствует id какого-либо промежуточного ответа, то он считается отклонённым.
    """
    split_complete : bool = Field(description="Флаг, обозначающий правильность расчленения запроса. Может использоваться для статистики.")
    content : list[RAGReviewParagraph | RAGReviewSubanswer] = Field(description="Список, представляющий конечный вид полного ответа на запрос, составленный из отредактированных промежуточных ответов и дополнительных вставок.")

    @model_validator(mode="after")
    def check_subans_uniqueness(self) -> 'ReviewBody':
        expected_len = 0
        subans_ids = set()

        for item in self.content:
            if isinstance(item, RAGReviewSubanswer):
                expected_len += 1
                subans_ids.add(item.subans_id)
                if len(subans_ids) != expected_len:
                    raise ValueError("Subanswers' ids must be unique.")
        return self

class PushMessagesBody(BaseModel):
    messages : list[RAGDialogMessage] = Field(description="Список новых сообщений.", min_length=1)

class SystemPromptBody(BaseModel):
    message : str

class GetDialogsResponse(RootModel[list[RAGDialogHeader]]):
    pass

class GetDialogResponse(BaseModel, RAGQueryDialogResponse):
    pass

class AskResponse(BaseModel, RAGAskResponse):
    pass

class ReviewResponse(BaseModel, RAGReviewResponse):
    pass

class AddQuansBody(BaseModel):
    questions : list[str]
    answers : list[str]

class GitlabBody(BaseModel, RAGGitlabLoadingOptions):
    url : str
    token : str

class ParseAttachmentForm(BaseModel, RAGGitlabLoadingOptions):
    pass

class ErrorResponse(BaseModel):
    error : str