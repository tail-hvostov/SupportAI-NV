from rag.rag import RAG
from llm.llm_factory import (
    create_encoder,
    BaseEncoder,
    create_generator,
    BaseGenerator,
    create_reranker,
    BaseReranker
)
from vector_api.db_client import DatabaseClient
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from config import settings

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

generator : BaseGenerator
encoder : BaseEncoder
reranker : BaseReranker | None

for item in config.init_order:
    match item:
        case "generator":
            generator = create_generator()
        case "reranker":
            reranker = create_reranker()
        case "encoder":
            encoder = create_encoder()
        

db : DatabaseClient = DatabaseClient(encoder.get_embedding_size())
rag = RAG(generator, encoder, reranker, db)