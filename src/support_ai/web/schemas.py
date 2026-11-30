from pydantic import BaseModel
from support_ai.rag.dtos import (
    RAGAskOptions,
    RAGAskResponse,
    RAGPushMessagesOptions,
    RAGQueryDialogOptions,
    RAGQueryDialogResponse,
    RAGRegenerateOptions,
    RAGReviewOptions,
    RAGReviewResponse,
    RAGSubanswer
)
from support_ai.rag.rag import (
    RAGGitlabLoadingOptions,
    RAGChatReply
)

class AskBody(BaseModel, RAGAskOptions):
    pass

class ReviewBody(BaseModel, RAGReviewOptions):
    pass

class QueryDialogBody(BaseModel, RAGQueryDialogOptions):
    pass

class PushMessagesBody(BaseModel, RAGPushMessagesOptions):
    pass

class ResetDialogBody(BaseModel):
    dialog_id : int

class AddBody(BaseModel):
    questions : list[str]
    answers : list[str]

class GitlabBody(RAGGitlabLoadingOptions):
    url : str
    token : str

class SysPromptBody(BaseModel):
    message : str

class UpdateQuansBody(BaseModel):
    question : str
    answer : str
    num_questions : int

class UpdateQuanBody(BaseModel):
    question : str
    answer : str

class RegenerateBody(BaseModel, RAGRegenerateOptions):
    pass

class ParseAttachmentForm(RAGGitlabLoadingOptions):
    pass

class ChatResponse(RAGChatReply):
    pass

class AskResponse(BaseModel, RAGAskResponse):
    pass

class ReviewResponse(BaseModel, RAGReviewResponse):
    pass

class QueryDialogResponse(BaseModel, RAGQueryDialogResponse):
    pass

class RegenerateResponse(BaseModel, RAGSubanswer):
    pass

class ErrorResponse(BaseModel):
    error : str