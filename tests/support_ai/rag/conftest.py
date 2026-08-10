import pytest
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.history_block.base_history_block_dao import BaseHistoryBlockDAO
from support_ai.rag.history_selector import HistorySelector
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
    mock_dialog_dao.get_messages.return_value = []
    splitter = RequestSplitter(generator, mock_dialog_dao, rag_config.request_split)
    return splitter, mock_dialog_dao

@pytest.fixture(scope="function")
def history_selector_with_dao(rag_config, loaded_llms, mocker) -> tuple[HistorySelector, BaseHistoryBlockDAO]:
    #encoder = loaded_llms[1]
    reranker = loaded_llms[2]
    mock_block_dao = mocker.MagicMock(spec=BaseHistoryBlockDAO)
    mock_block_dao.get_history_blocks.return_value = []
    selector = HistorySelector(reranker, mock_block_dao, rag_config.history_selection)
    return selector, mock_block_dao