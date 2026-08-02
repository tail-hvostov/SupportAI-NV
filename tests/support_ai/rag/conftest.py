import pytest
from support_ai.rag.rag import RAG, RAGConfig
from support_ai.rag.request_splitter import RequestSplitter

@pytest.fixture(scope="session")
def rag_config() -> RAGConfig:
    config = RAG.extract_config()
    return config

@pytest.fixture(scope="function")
def request_splitter(rag_config, loaded_llms) -> RequestSplitter:
    generator = loaded_llms[0]
    splitter = RequestSplitter(generator, rag_config.request_split)
    return splitter