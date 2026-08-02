import pytest
from support_ai.llm.encoders.base_encoder import BaseEncoder
from support_ai.llm.generators.base_generator import BaseGenerator
from support_ai.llm.rerankers.base_reranker import BaseReranker
from support_ai.web.service_provider import init_models

@pytest.fixture(scope="session")
def loaded_llms() -> tuple[BaseGenerator, BaseEncoder, BaseReranker | None]:
    llms = init_models()
    return llms
