from support_ai.dao.dialog.structs import Dialog
from support_ai.rag.dtos import RAGAskOptions
from support_ai.rag.rag import RAG

def test_ask_smoke(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    rag.dialog_dao.create_dialog(Dialog())
    options = RAGAskOptions()