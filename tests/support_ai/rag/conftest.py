import pytest
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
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