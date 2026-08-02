from pydantic import BaseModel, Field
from support_ai.rag.rag import (
    RAGGitlabLoadingOptions,
    RAGRegenerationOptions,
    RAGDialogSession,
    RAGChatReply
)
from support_ai.structs.dialog_quan import DialogQuan

class ChatBody(RAGDialogSession):
    question : str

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

class ApproveAnswerBody(BaseModel):
    ids : list[str] = Field(description="Рейтинг указанных вопросов-ответов будет повышен.")

class RegenerateAnswerBody(RAGRegenerationOptions):
    pass

class MistakeReportBody(BaseModel):
    correct_result : DialogQuan
    ids : list[str] = Field(description="Рейтинг указанных вопросов-ответов будет понижен.")

class ParseAttachmentForm(RAGGitlabLoadingOptions):
    pass

class ChatResponse(RAGChatReply):
    pass

class ErrorResponse(BaseModel):
    error : str