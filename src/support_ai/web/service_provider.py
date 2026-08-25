from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.quan.base_quan_dao import BaseQuanDAO
from support_ai.dao.quan.qdrant_quan_dao import QdrantQuanDAO, QdrantQuanDAOConfig
from support_ai.rag.rag import RAG, RAGConfig
from support_ai.llm.llm_factory import (
    create_encoder,
    BaseEncoder,
    create_generator,
    BaseGenerator,
    create_reranker,
    BaseReranker
)
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from support_ai.config import settings

ALLOWED_TYPES = Literal["generator", "encoder", "reranker"]
TOTAL_COUNT = 3

class ServiceProviderConfig(BaseModel):
    init_order : list[ALLOWED_TYPES] = Field(..., min_length=TOTAL_COUNT, max_length=TOTAL_COUNT)

    @field_validator("init_order")
    @classmethod
    def check_unique(cls, v: list[str]) -> list[str]:
        if len(v) != len(set(v)):
            raise ValueError
        return v

config = ServiceProviderConfig.model_validate(settings.get("service_provider") or {})

def init_models() -> tuple[BaseGenerator, BaseEncoder, BaseReranker | None]:
    """
    Инициализация моделей
    """
    for item in config.init_order:
        match item:
            case "generator":
                generator = create_generator()
            case "reranker":
                reranker = create_reranker()
            case "encoder":
                encoder = create_encoder()
    return (generator, encoder, reranker)

def init_dao(encoder : BaseEncoder) -> tuple[BaseQuanDAO, BaseDialogDAO]:
    quan_dao_config = QdrantQuanDAOConfig.model_validate(settings.get("qdrant") or {})
    return QdrantQuanDAO(encoder.get_embedding_size(), quan_dao_config), MemDialogDAO() # TODO

def extract_rag_config() -> RAGConfig:
    return RAGConfig.model_validate(settings.get("rag") or {})

def init_rag() -> RAG:
    generator, encoder, reranker = init_models()
    quan_dao, dialog_dao = init_dao(encoder)
    return RAG(generator, encoder, reranker, quan_dao, dialog_dao, extract_rag_config())