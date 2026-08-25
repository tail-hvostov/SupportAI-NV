from support_ai.config import settings
from pydantic import BaseModel
from typing import Literal
from support_ai.llm.encoders.base_encoder import BaseEncoder
from support_ai.llm.encoders.e5_base_encoder import E5BaseEncoder, E5BaseEncoderConfig
from support_ai.llm.generators.base_generator import BaseGenerator
from support_ai.llm.generators.t_lite_generator import TLiteGenerator, TLiteGeneratorConfig
from support_ai.llm.rerankers.base_reranker import BaseReranker
from support_ai.llm.rerankers.qwen3_reranker import Qwen3Reranker, Qwen3RerankerConfig

class LlmFactoryConfig(BaseModel):
    encoder_type : Literal["e5base"]
    generator_type : Literal["tlite"]
    reranker_type : Literal["pseudo", "qwen3"]

config = LlmFactoryConfig.model_validate(settings.get("llm_factory"))

def create_encoder() -> BaseEncoder:
    match config.encoder_type:
        case "e5base":
            return E5BaseEncoder(E5BaseEncoderConfig.model_validate(settings.get("e5_base_encoder") or {}))

def create_generator() -> BaseGenerator:
    match config.generator_type:
        case "tlite":
            return TLiteGenerator(TLiteGeneratorConfig.model_validate(settings.get("tlite_generator") or {}))

def create_reranker() -> BaseReranker | None:
    match config.reranker_type:
        case "pseudo":
            return None
        case "qwen3":
            return Qwen3Reranker(Qwen3RerankerConfig.model_validate(settings.get("qwen3_reranker") or {}))