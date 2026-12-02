from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mysql_dialog_dao import MySQLDialogDAO
from support_ai.dao.quan.base_quan_dao import BaseQuanDAO
from support_ai.dao.quan.qdrant_quan_dao import QdrantQuanDAO, QdrantQuanDAOConfig
from support_ai.dao.sqlalchemy import SQLAlchemyConfig, create_sqlalchemy_engine
from support_ai.llm.encoders.base_encoder import BaseEncoder
from support_ai.llm.encoders.e5_base_encoder import E5BaseEncoder, E5BaseEncoderConfig
from support_ai.llm.generators.base_generator import BaseGenerator
from support_ai.llm.generators.t_lite_generator import TLiteGenerator, TLiteGeneratorConfig
from support_ai.llm.rerankers.base_reranker import BaseReranker
from support_ai.llm.rerankers.qwen3_reranker import Qwen3Reranker, Qwen3RerankerConfig
from support_ai.rag.rag import RAG, RAGConfig
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from support_ai.config import settings

ALLOWED_TYPES = Literal["generator", "encoder", "reranker"]
TOTAL_COUNT = 3

class ServiceProviderConfig(BaseModel):
    init_order : list[ALLOWED_TYPES] = Field(..., min_length=TOTAL_COUNT, max_length=TOTAL_COUNT)
    reranker_enabled : bool = True

    @field_validator("init_order")
    @classmethod
    def check_unique(cls, v: list[str]) -> list[str]:
        if len(v) != len(set(v)):
            raise ValueError
        return v

config = ServiceProviderConfig.model_validate(settings.get("service_provider") or {})

def __create_encoder() -> BaseEncoder:
    return E5BaseEncoder(E5BaseEncoderConfig.model_validate(settings.get("e5_base_encoder") or {}))

def __create_generator() -> BaseGenerator:
    return TLiteGenerator(TLiteGeneratorConfig.model_validate(settings.get("tlite_generator") or {}))

def __create_reranker() -> BaseReranker | None:
    if config.reranker_enabled:
        return Qwen3Reranker(Qwen3RerankerConfig.model_validate(settings.get("qwen3_reranker") or {}))
    else:
        return None

def init_models() -> tuple[BaseGenerator, BaseEncoder, BaseReranker | None]:
    """
    Инициализация моделей
    """
    for item in config.init_order:
        match item:
            case "generator":
                generator = __create_generator()
            case "reranker":
                reranker = __create_reranker()
            case "encoder":
                encoder = __create_encoder()
    return (generator, encoder, reranker)

def init_dao(encoder : BaseEncoder) -> tuple[BaseQuanDAO, BaseDialogDAO]:
    quan_dao_config = QdrantQuanDAOConfig.model_validate(settings.get("qdrant") or {})
    engine = create_sqlalchemy_engine(SQLAlchemyConfig.model_validate(settings.get("sql") or {}))
    return QdrantQuanDAO(encoder.get_embedding_size(), quan_dao_config), MySQLDialogDAO(engine)

def extract_rag_config() -> RAGConfig:
    return RAGConfig.model_validate(settings.get("rag") or {})

def init_rag() -> RAG:
    generator, encoder, reranker = init_models()
    quan_dao, dialog_dao = init_dao(encoder)
    return RAG(generator, encoder, reranker, quan_dao, dialog_dao, extract_rag_config())