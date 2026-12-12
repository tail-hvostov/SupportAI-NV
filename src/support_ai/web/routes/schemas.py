from pydantic import (
    BaseModel,
    RootModel,
    Field
)
from support_ai.rag.dtos import (
    RAGAskOptions,
    RAGAskResponse,
    RAGDialogHeader,
    RAGGitlabLoadingOptions,
    RAGPushMessagesOptions,
    RAGQueryDialogResponse,
    RAGRegenerateOptions,
    RAGReviewOptions,
    RAGReviewResponse,
    RAGSubanswer
)

class AskBody(BaseModel, RAGAskOptions):
    pass

class ReviewBody(BaseModel, RAGReviewOptions):
    pass

class PushMessagesBody(BaseModel, RAGPushMessagesOptions):
    pass

class ResetDialogBody(BaseModel):
    dialog_id : int

class AddBody(BaseModel):
    questions : list[str]
    answers : list[str]

class GitlabBody(BaseModel, RAGGitlabLoadingOptions):
    url : str
    token : str

class UpdateQuansBody(BaseModel):
    question : str
    answer : str
    num_questions : int

class UpdateQuanBody(BaseModel):
    question : str
    answer : str

class RegenerateBody(BaseModel, RAGRegenerateOptions):
    pass

class ParseAttachmentForm(BaseModel, RAGGitlabLoadingOptions):
    pass

class AskResponse(BaseModel, RAGAskResponse):
    pass

class ReviewResponse(BaseModel, RAGReviewResponse):
    pass

class RegenerateResponse(BaseModel, RAGSubanswer):
    pass

class GetDialogQuery(BaseModel):
    include_messages : bool = Field(default=False, description="Флаг, говорящий о том, нужно ли включать сообщения в вывод.")
    message_count : int | None = Field(default=None, description="Количество возвращаемых сообщений. Пустое значение означает, что нужно включить все сообщения.", ge=0)
    include_subanswers : bool = Field(default=False, description="Флаг, говорящий о том, нужно ли включать промежуточные ответы в вывод.")

class SystemPromptBody(BaseModel):
    message : str

class GetDialogsResponse(RootModel[list[RAGDialogHeader]]):
    pass

class GetDialogResponse(BaseModel, RAGQueryDialogResponse):
    pass

class ErrorResponse(BaseModel):
    error : str