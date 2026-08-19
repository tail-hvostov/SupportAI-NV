from copy import copy
import pytest
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogMessageOrigins,
    DialogStates
)
from support_ai.rag.dtos import RAGAskOptions, RAGAskSubanswer, RAGDialogStates
from support_ai.rag.rag import RAG
from support_ai.web.service_exceptions import ServiceConflictException, ServiceObjectNotFoundException

def test_ask_smoke(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS))
    messages = [DialogMessage(0, dialog.dialog_id, "Не получается войти в eduroam.", DialogMessageOrigins.USER),
                DialogMessage(0, dialog.dialog_id, "Используйте логин вида XXXXXXXX@bsuir.by как логин, где XXXXXXXX - номер вашего студенческого, и пароль от ИИС.", DialogMessageOrigins.USER)]
    rag.dialog_dao.add_messages(dialog.dialog_id, messages)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    response = rag.ask(options)

    final_dialog = rag.dialog_dao.get_dialog(dialog.dialog_id)
    assert final_dialog.state == DialogStates.SUBANSWER_REVIEW, "Wrong dialog state."
    assert response.dialog_state == RAGDialogStates.SUBANSWER_REVIEW, "Wrong dialog state in the response."
    assert response.dialog_id == dialog.dialog_id, "Dialog ids must be equal."
    assert len(response.subanswers) > 0, "Response must contain subanswers."
    last_messages = rag.dialog_dao.get_last_messages(dialog.dialog_id)
    assert len(last_messages) == (len(messages) + 1), "Ask method must add new messages."
    assert last_messages[-1].content == requests[-1]
    db_subans = rag.dialog_dao.get_subanswers(dialog.dialog_id)
    assert len(db_subans) == len(response.subanswers), "Response subanswers list does not math the database."
    db_subans = [RAGAskSubanswer(item.subans_id, item.question, item.answer) for item in db_subans]
    db_subans.sort(key=lambda x: x.subans_id)
    rs_subans = copy(response.subanswers)
    rs_subans.sort(key=lambda x: x.subans_id)
    for s1, s2 in zip(db_subans, rs_subans):
        assert s1 == s2

def test_ask_new_dialog(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    options = RAGAskOptions(None, ["Как войти в eduroam?"])

    old_count = rag.dialog_dao.get_dialog_count()
    response = rag.ask(options)
    assert (old_count + 1) == rag.dialog_dao.get_dialog_count(), "New dialog must have been created."
    
    dialog = rag.dialog_dao.get_dialog(response.dialog_id)
    assert dialog.state == DialogStates.SUBANSWER_REVIEW, "Wrong dialog state."
    assert len(response.subanswers) > 0, "Response must contain subanswers."
    last_messages = rag.dialog_dao.get_last_messages(dialog.dialog_id)
    assert len(last_messages) == 1, "Ask method must add new messages."

def test_ask_conflict(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.FINAL_REVIEW))
    messages = [DialogMessage(0, dialog.dialog_id, "Не получается войти в eduroam.", DialogMessageOrigins.USER)]
    rag.dialog_dao.add_messages(dialog.dialog_id, messages)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    with pytest.raises(ServiceConflictException):
        rag.ask(options)

def test_ask_wrong_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.FINAL_REVIEW))
    rag.dialog_dao.delete_dialog(dialog.dialog_id)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    with pytest.raises(ServiceObjectNotFoundException):
        rag.ask(options)