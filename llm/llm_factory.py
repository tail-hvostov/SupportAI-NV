from llm.encoders.base_encoder import BaseEncoder
from llm.encoders.e5_base_encoder import E5BaseEncoder
from llm.generators.base_generator import BaseGenerator
from llm.generators.t_lite_generator import TLiteGenerator
from llm.rerankers.base_reranker import BaseReranker
from llm.rerankers.qwen3_reranker import Qwen3Reranker
from config import settings
from pydantic import BaseModel
from typing import Literal

class LlmFactoryConfig(BaseModel):
    encoder_type : Literal["e5base"]
    generator_type : Literal["tlite"]
    reranker_type : Literal["pseudo", "qwen3"]

config = LlmFactoryConfig.model_validate(settings.get("llm_factory"))

def create_encoder() -> BaseEncoder:
    match config.encoder_type:
        case "e5base":
            return E5BaseEncoder()

def create_generator() -> BaseGenerator:
    match config.generator_type:
        case "tlite":
            return TLiteGenerator()

def create_reranker() -> BaseReranker | None:
    match config.reranker_type:
        case "pseudo":
            return None
        case "qwen3":
            return Qwen3Reranker()