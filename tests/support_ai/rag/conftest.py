import pytest
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.quan.base_quan_dao import BaseQuanDAO
from support_ai.rag.answer_comparator import AnswerComparator
from support_ai.rag.rag import RAG, RAGConfig
from support_ai.rag.request_splitter import RequestSplitter

@pytest.fixture(scope="session")
def rag_config() -> RAGConfig:
    config = RAG.extract_config()
    return config

@pytest.fixture(scope="function")
def request_splitter_with_dao(rag_config, loaded_llms, mocker) -> tuple[RequestSplitter, BaseDialogDAO]:
    generator = loaded_llms[0]
    mock_dialog_dao = mocker.MagicMock(spec=BaseDialogDAO)
    mock_dialog_dao.get_last_messages.return_value = []
    splitter = RequestSplitter(generator, mock_dialog_dao, rag_config.request_split)
    return splitter, mock_dialog_dao

@pytest.fixture(scope="function")
def rag_mem_dial_empty_quan(loaded_llms, mocker) -> RAG:
    generator, encoder, reranker = loaded_llms
    mock_quan_dao = mocker.MagicMock(spec=BaseQuanDAO)
    mock_quan_dao.search_data.return_value = []
    return RAG(generator, encoder, reranker, mock_quan_dao, MemDialogDAO())

@pytest.fixture(scope="function")
def answer_comparator(rag_config, loaded_llms) -> AnswerComparator:
    _, encoder, _ = loaded_llms
    return AnswerComparator(encoder, rag_config.answer_comp)