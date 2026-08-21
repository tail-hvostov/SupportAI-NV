from copy import copy
import pytest
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogMessageOrigins,
    DialogStates,
    DialogSubanswer
)
from support_ai.rag.dtos import (
    RAGAskOptions,
    RAGAskSubanswer,
    RAGDialogStates,
    RAGReviewOptions,
    RAGReviewParagraph,
    RAGReviewSubanswer,
    RAGReviewSubanswerMark
)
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
    assert final_dialog.state == DialogStates.REVIEW, "Wrong dialog state."
    assert response.dialog_state == RAGDialogStates.REVIEW, "Wrong dialog state in the response."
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
    assert dialog.state == DialogStates.REVIEW, "Wrong dialog state."
    assert len(response.subanswers) > 0, "Response must contain subanswers."
    last_messages = rag.dialog_dao.get_last_messages(dialog.dialog_id)
    assert len(last_messages) == 1, "Ask method must add new messages."

def test_ask_conflict(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    messages = [DialogMessage(0, dialog.dialog_id, "Не получается войти в eduroam.", DialogMessageOrigins.USER)]
    rag.dialog_dao.add_messages(dialog.dialog_id, messages)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    with pytest.raises(ServiceConflictException):
        rag.ask(options)

def test_ask_wrong_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    rag.dialog_dao.delete_dialog(dialog.dialog_id)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    with pytest.raises(ServiceObjectNotFoundException):
        rag.ask(options)

def test_review_smoke_without_rating(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
           "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
           "билета, и пароль от ИИС."
    par2 = "Используйте настройки Wi-Fi как на фото."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam?", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1)])
    subans_id = dialog_dao.get_subanswers(dialog.dialog_id)[0].subans_id

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_id, None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewParagraph(par2)])
    response = rag.review(options)
    assert response.dialog_id == dialog.dialog_id, "Dialog ids don't match."
    assert response.dialog_state == RAGDialogStates.AWAIT_ASKING, "Wrong dialog state in response."
    assert response.full_answer == (f"{par1}\n{par2}"), "Full answer does not match the content."

    dialog2 = dialog_dao.get_dialog(dialog.dialog_id)
    assert dialog2.state == DialogStates.AWAIT_REQUESTS, "Wrong dialog state."
    assert 0 == len(dialog_dao.get_subanswers(dialog.dialog_id)), "Subanswers must be destroyed."
    messages = dialog_dao.get_last_messages(dialog.dialog_id)
    assert 2 == len(messages), "There must be 2 messages."
    assert response.full_answer == messages[-1].content

def test_review_full_answer_order(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
           "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
           "билета, и пароль от ИИС."
    par2 = "Используйте настройки Wi-Fi как на фото."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam? И ещё я не могу войти в СЭО.", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3), DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewParagraph(par2),
                                RAGReviewSubanswer(subans_ids[1], None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewParagraph(par2),
                                RAGReviewSubanswer(subans_ids[0], None, None, RAGReviewSubanswerMark.CONFIRMED)])
    response = rag.review(options)
    assert response.full_answer == (f"{par2}\n{par1}\n{par2}\n{par3}"), "Full answer does not match the provided order."

def test_review_answer_modification(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
           "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
           "билета, и пароль от ИИС."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam? И ещё я не могу войти в СЭО.", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    ans0 = "a1"
    ans1 = "a2"
    ans2 = "a3"

    options = RAGReviewOptions(dialog.dialog_id, False,
                                [RAGReviewSubanswer(subans_ids[0], None, ans0, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewSubanswer(subans_ids[1], None, ans1, RAGReviewSubanswerMark.CONFIRMED),
                                RAGReviewSubanswer(subans_ids[2], "wow", ans2, RAGReviewSubanswerMark.REPLACED)])
    response = rag.review(options)
    assert response.full_answer == (f"{ans0}\n{ans1}\n{ans2}"), "Answers must be replaced."

def test_review_wrong_dialog_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par2 = "Используйте настройки Wi-Fi как на фото."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    dialog_dao.delete_dialog(dialog.dialog_id)

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(0, None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewParagraph(par2)])
    with pytest.raises(ServiceObjectNotFoundException):
        rag.review(options)

def test_review_wrong_dialog_state(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
               "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
               "билета, и пароль от ИИС."
    par2 = "Используйте настройки Wi-Fi как на фото."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam? И ещё я не могу войти в СЭО.", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3),
                                                    DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1),
                                                    DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_ids[0], None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewParagraph(par2)])
    with pytest.raises(ServiceConflictException):
        rag.review(options)

def test_review_wrong_subanswer_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
           "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
           "билета, и пароль от ИИС."
    par2 = "Используйте настройки Wi-Fi как на фото."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam?", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1)])
    subans_id = dialog_dao.get_subanswers(dialog.dialog_id)[0].subans_id

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_id + 1, None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewParagraph(par2)])
    with pytest.raises(ServiceConflictException):
        rag.review(options)
