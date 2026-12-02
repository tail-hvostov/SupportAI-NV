from copy import copy
from datetime import date
import datetime
import pytest
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogMessageOrigins,
    DialogStates,
    DialogSubanswer
)
from support_ai.dao.quan.base_quan_dao import BaseQuanDAO
from support_ai.dao.quan.structs import Quan, SignedQuan
from support_ai.rag.dtos import (
    RAGAskOptions,
    RAGDialogMessage,
    RAGDialogMessageOrigins,
    RAGPushMessagesOptions,
    RAGQueryDialogOptions,
    RAGRegenerateOptions,
    RAGRegenerateStrategies,
    RAGSubanswer,
    RAGDialogStates,
    RAGReviewOptions,
    RAGReviewParagraph,
    RAGReviewSubanswer,
    RAGReviewSubanswerMark
)
from support_ai.rag.rag import RAG, RAGConfig
from support_ai.web.service_exceptions import ServiceConflictException, ServiceObjectNotFoundException

def test_ask_smoke(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 0))
    messages = [DialogMessage(0, dialog.dialog_id, "Не получается войти в eduroam.", DialogMessageOrigins.USER),
                DialogMessage(0, dialog.dialog_id, "Используйте логин вида XXXXXXXX@bsuir.by как логин, где XXXXXXXX - номер вашего студенческого, и пароль от ИИС.", DialogMessageOrigins.SUPPORT)]
    rag.dialog_dao.add_messages(dialog.dialog_id, messages)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    response = rag.ask(options)

    final_dialog = rag.dialog_dao.get_dialog(dialog.dialog_id)
    assert final_dialog.state == DialogStates.REVIEW, "Wrong dialog state."
    assert final_dialog.msg_stack == 1, "Two messages must be in the stack."
    assert response.dialog_state == RAGDialogStates.REVIEW, "Wrong dialog state in the response."
    assert response.dialog_id == dialog.dialog_id, "Dialog ids must be equal."
    assert len(response.subanswers) > 0, "Response must contain subanswers."
    last_messages = rag.dialog_dao.get_last_messages(dialog.dialog_id)
    assert len(last_messages) == (len(messages) + 1), "Ask method must add new messages."
    assert last_messages[-1].content == requests[-1]
    db_subans = rag.dialog_dao.get_subanswers(dialog.dialog_id)
    assert len(db_subans) == len(response.subanswers), "Response subanswers list does not math the database."
    db_subans = [RAGSubanswer(item.subans_id, item.question, item.answer) for item in db_subans]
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

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 0))
    messages = [DialogMessage(0, dialog.dialog_id, "Не получается войти в eduroam.", DialogMessageOrigins.USER)]
    rag.dialog_dao.add_messages(dialog.dialog_id, messages)
    requests = ["Что-то всё равно не работает."]
    options = RAGAskOptions(dialog.dialog_id, requests)

    with pytest.raises(ServiceConflictException):
        rag.ask(options)

def test_ask_wrong_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan

    dialog = rag.dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 0))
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

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam?", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])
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
    assert dialog2.msg_stack == 0, "Message stack must be empty."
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

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam? И ещё я не могу войти в СЭО.", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, []), DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])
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

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam? И ещё я не могу войти в СЭО.", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, []),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, []),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])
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

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 0))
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
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam? И ещё я не могу войти в СЭО.", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, []),
                                                    DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, []),
                                                    DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])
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

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, "Как войти в eduroam?", DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])
    subans_id = dialog_dao.get_subanswers(dialog.dialog_id)[0].subans_id

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_id + 1, None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewParagraph(par2)])
    with pytest.raises(ServiceConflictException):
        rag.review(options)

def test_query_dialog_smoke(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
                   "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
                   "билета, и пароль от ИИС."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."
    msg1 = "Как войти в eduroam? И ещё я не могу войти в СЭО."
    msg2 = "Ожидайте ответа."
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 2))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg2, DialogMessageOrigins.SUPPORT)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, ["xxx"]),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, ["yyy", "zzz"])])

    options = RAGQueryDialogOptions(dialog.dialog_id, True, None, True)
    response = rag.query_dialog(options)

    assert response.dialog_id == dialog.dialog_id, "Wrong dialog id."
    assert response.dialog_state == RAGDialogStates.REVIEW
    assert len(response.messages if response.messages is not None else []) == 2, "There must be two messages."
    assert len(response.subanswers if response.subanswers is not None else []) == 2, "There must be two subanswers."
    assert (response.messages[0].content == msg1) and (response.messages[1].content == msg2), "Wrong messages' content."
    assert (response.messages[0].origin == RAGDialogMessageOrigins.USER) and (response.messages[1].origin == RAGDialogMessageOrigins.SUPPORT), "Wrong message types."

    raw_subans = dialog_dao.get_subanswers(dialog.dialog_id)
    raw_subans.sort(key=lambda x: x.subans_id)
    db_subans = [RAGSubanswer(i.subans_id, i.question, i.answer) for i in raw_subans]
    response.subanswers.sort(key=lambda x: x.subans_id)
    for a, b in zip(response.subanswers, db_subans): # pyright: ignore[reportArgumentType]
        assert a == b, "Subanswers' properties are wrong."

def test_query_dialog_subanswer_response(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
                   "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
                   "билета, и пароль от ИИС."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."
    msg1 = "Как войти в eduroam? И ещё я не могу войти в СЭО."
    msg2 = "Ожидайте ответа."
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 2))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg2, DialogMessageOrigins.SUPPORT)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, ["xxx"]),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, ["yyy", "zzz"])])

    options = RAGQueryDialogOptions(dialog.dialog_id, True, None, True)
    response = rag.query_dialog(options)

    assert len(response.subanswers if response.subanswers is not None else []) == 2, "There must be two subanswers."
    raw_subans = dialog_dao.get_subanswers(dialog.dialog_id)
    raw_subans.sort(key=lambda x: x.subans_id)
    db_subans = [RAGSubanswer(i.subans_id, i.question, i.answer) for i in raw_subans]
    response.subanswers.sort(key=lambda x: x.subans_id)
    for a, b in zip(response.subanswers, db_subans): # pyright: ignore[reportArgumentType]
        assert a == b, "Subanswers' properties are wrong."

    options.include_subanswers = False
    response = rag.query_dialog(options)
    assert response.subanswers is None, "There should not be subanswers."

    options.include_subanswers = True
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER)])
    options.dialog_id = dialog.dialog_id
    response = rag.query_dialog(options)
    assert response.dialog_state == RAGDialogStates.AWAIT_ASKING
    assert response.subanswers is None, "There should not be subanswers."

def test_query_dialog_msg_response(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    par1 = "Используйте логин в " \
                   "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
                   "билета, и пароль от ИИС."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."
    msg1 = "Как войти в eduroam? И ещё я не могу войти в СЭО."
    msg2 = "Ожидайте ответа."
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 2))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg2, DialogMessageOrigins.SUPPORT)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, ["xxx"]),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, ["yyy", "zzz"])])

    options = RAGQueryDialogOptions(dialog.dialog_id, True, None, True)
    response = rag.query_dialog(options)

    assert len(response.messages if response.messages is not None else []) == 2, "There must be two messages."
    assert (response.messages[0].content == msg1) and (response.messages[1].content == msg2), "Wrong messages' content."
    assert (response.messages[0].origin == RAGDialogMessageOrigins.USER) and (response.messages[1].origin == RAGDialogMessageOrigins.SUPPORT), "Wrong message types."

    options.message_count = 1
    response2 = rag.query_dialog(options)
    assert len(response2.messages if response2.messages is not None else []) == 1, "There must be one message."
    assert response2.messages[0] == response.messages[1]

    options.include_messages = False
    response3 = rag.query_dialog(options)
    assert response3.messages is None, "There must not be messages."

def test_query_dialog_wrong_dialog_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 0))
    dialog_dao.delete_dialog(dialog.dialog_id)

    options = RAGQueryDialogOptions(dialog.dialog_id, True, None, True)
    with pytest.raises(ServiceObjectNotFoundException):
        rag.query_dialog(options)

def test_push_messages_smoke(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    msg1 = "Как войти в eduroam?"
    msg2 = "Хз, честно"

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 0))
    options = RAGPushMessagesOptions(dialog.dialog_id, [RAGDialogMessage(msg1, RAGDialogMessageOrigins.USER),
                                                        RAGDialogMessage(msg2, RAGDialogMessageOrigins.SUPPORT)])
    rag.push_messages(options)

    messages = dialog_dao.get_last_messages(dialog.dialog_id, None)
    assert len(messages) == 2, "There must be two messages."
    assert (messages[0].content == msg1) and (messages[1].content == msg2)
    assert (messages[0].origin == DialogMessageOrigins.USER) and (messages[1].origin == DialogMessageOrigins.SUPPORT)

    dialog2 = dialog_dao.get_dialog(dialog.dialog_id)
    assert dialog2.msg_stack == 0, "msg_stack should not have changed."

def test_push_messages_wrong_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    msg1 = "Как войти в eduroam?"
    msg2 = "Хз, честно"

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 0))
    dialog_dao.delete_dialog(dialog.dialog_id)
    options = RAGPushMessagesOptions(dialog.dialog_id, [RAGDialogMessage(msg1, RAGDialogMessageOrigins.USER),
                                                        RAGDialogMessage(msg2, RAGDialogMessageOrigins.SUPPORT)])

    with pytest.raises(ServiceObjectNotFoundException):
        rag.push_messages(options)

def test_push_messages_wrong_state(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    msg1 = "Как войти в eduroam?"
    msg2 = "Хз, честно"
    par1 = "Используйте логин в " \
                       "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
                       "билета, и пароль от ИИС."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 2))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg2, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, []),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])
    options = RAGPushMessagesOptions(dialog.dialog_id, [RAGDialogMessage(msg1, RAGDialogMessageOrigins.USER),
                                                        RAGDialogMessage(msg2, RAGDialogMessageOrigins.SUPPORT)])

    with pytest.raises(ServiceConflictException):
        rag.push_messages(options)

def test_reset_dialog_smoke(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    msg1 = "Как войти в eduroam?"
    msg2 = "Хз, честно"
    msg3 = "Дароу"
    msg4 = "Вечер в хату"
    par1 = "Используйте логин в " \
                       "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
                       "билета, и пароль от ИИС."
    par3 = "Чтобы войти в СЭО, сбросьте пароль."

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 2))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg3, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg4, DialogMessageOrigins.SUPPORT),
                                               DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg2, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, "Не могу войти в СЭО", par3, []),
                                                 DialogSubanswer(0, dialog.dialog_id, "Как войти в eduroam?", par1, [])])

    rag.reset_dialog(dialog.dialog_id)

    dialog2 = dialog_dao.get_dialog(dialog.dialog_id)
    assert dialog2.msg_stack == 0, "msg_stack must be empty."
    assert dialog2.state == DialogStates.AWAIT_REQUESTS, "Wrong dialog state."

    messages = dialog_dao.get_last_messages(dialog.dialog_id)
    assert 2 == len(messages), "There must be 2 messages."
    assert (messages[0].content == msg3) and (messages[1].content == msg4)
    assert 0 == len(dialog_dao.get_subanswers(dialog.dialog_id))

def test_reset_dialog_nothing(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    msg1 = "Как войти в eduroam?"
    msg2 = "Хз, честно"
    msg3 = "Дароу"
    msg4 = "Вечер в хату"

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.AWAIT_REQUESTS, 0))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg3, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg4, DialogMessageOrigins.SUPPORT),
                                               DialogMessage(0, dialog.dialog_id, msg1, DialogMessageOrigins.USER),
                                               DialogMessage(0, dialog.dialog_id, msg2, DialogMessageOrigins.SUPPORT)])

    rag.reset_dialog(dialog.dialog_id)

    dialog2 = dialog_dao.get_dialog(dialog.dialog_id)
    assert dialog2.msg_stack == 0, "msg_stack must be empty."
    assert dialog2.state == DialogStates.AWAIT_REQUESTS, "Wrong dialog state."
    messages = dialog_dao.get_last_messages(dialog.dialog_id)
    assert 4 == len(messages), "There must be 4 messages."

def test_reset_dialog_wrong_id(rag_mem_dial_empty_quan):
    rag : RAG = rag_mem_dial_empty_quan
    dialog_dao : BaseDialogDAO = rag.dialog_dao

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 2))
    dialog_dao.delete_dialog(dialog.dialog_id)

    with pytest.raises(ServiceObjectNotFoundException):
        rag.reset_dialog(dialog.dialog_id)

def test_ask_quan_references(loaded_llms, mocker, rag_config):
    generator, encoder, _ = loaded_llms
    mock_quan_dao = mocker.MagicMock(spec=BaseQuanDAO)
    rag : RAG = RAG(generator, encoder, None, mock_quan_dao, MemDialogDAO(), rag_config)
    options = RAGAskOptions(None, ["Как войти в eduroam?"])

    mock_quan_dao.search_data.return_value = [SignedQuan("xxx", Quan("q1", "a1", 7, date.today()), 0.95),
                                                SignedQuan("yyy", Quan("q2", "a2", 6, date.today()), 0.94)]
    response = rag.ask(options)
    subanswers = rag.dialog_dao.get_subanswers(response.dialog_id)
    assert len(subanswers) == 1
    assert set(subanswers[0].quan_ids) == {"xxx", "yyy"}, "Quans must be referenced."

    mock_quan_dao.search_data.return_value = []
    response = rag.ask(options)
    subanswers = rag.dialog_dao.get_subanswers(response.dialog_id)
    assert len(subanswers[0].quan_ids) == 0, "There should not be quans' references."

def test_review_rating_adjustments(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao
    rag_config : RAGConfig = rag.config

    msg = "Как войти в eduroam? Можете также подсказать, как восстановить студенческий билет? " \
            "Студент тут спрашивает. Сделайте ещё выгрузку отчисленных за 2026 год."
    questions = [
        "Как войти в eduroam?",
        "Как восстановить студенческий билет?",
        "Сделать выгрузку отчисленных за 2026 год."
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС.",
        "Положите компьютерную мышь под подушку, три раза похлопайте - и всё будет.",
        "Выгрузка сделана."
    ]
    rag.add_answers(questions, answers)
    quan_ids = [quan_dao.search_by_question(q).id for q in questions]

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, i[0], i[1], [i[2]]) for i in zip(questions, answers, quan_ids)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_ids[0], None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewSubanswer(subans_ids[1], questions[1] + '?', "Чтобы восстановить студенческий билет, нужно обратиться в свой деканат.", RAGReviewSubanswerMark.REPLACED),
                                RAGReviewSubanswer(subans_ids[2], None, None, RAGReviewSubanswerMark.CONFIRMED)])
    rag.review(options)

    updated_quans = quan_dao.search_by_ids(quan_ids)
    assert updated_quans[0].quan.rating > rag_config.manual_rating, "Rating should have been increased for APPROVED."
    assert updated_quans[1].quan.rating < rag_config.manual_rating, "Rating should have been decreased for REPLACED."
    assert updated_quans[2].quan.rating == rag_config.manual_rating, "Rating should not be changed for CONFIRMED."

def test_review_rating_justice(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao

    msg = "Не могу войти в eduroam"
    questions = [
        "Как войти в eduroam?",
        "Не получается войти в eduroam"
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС.",
        "Вводите так: логин - эл. почта университета, пароль как в ИИС."
    ]
    rag.add_answers(questions, answers)
    quan_ids = [quan_dao.search_by_question(q).id for q in questions]

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, msg, answers[0], quan_ids)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_ids[0], None, None, RAGReviewSubanswerMark.APPROVED)])
    rag.review(options)

    updated_quans = [quan_dao.search_by_question(q) for q in questions]
    assert updated_quans[0].quan.rating > updated_quans[1].quan.rating, "Bonuses must be different for different examples."

def test_review_rating_old_ver_usage(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao
    rag_config : RAGConfig = rag.config

    msg = "Не могу войти в eduroam"
    questions = [
        "Как войти в eduroam?"
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС."
    ]
    rag.add_answers(questions, answers)
    quan_ids = [quan_dao.search_by_question(q).id for q in questions]

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, msg, answers[0], quan_ids)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_ids[0], None, "Откройте наконец FAQ и прочитайте.", RAGReviewSubanswerMark.APPROVED)])
    rag.review(options)

    updated_quans = [quan_dao.search_by_question(q) for q in questions]
    assert (updated_quans[0].quan.rating - rag_config.manual_rating) > (rag_config.approvement_bonus / 2), "Old versions of answers must be used for rewarding."

def test_review_rating_bounds(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao
    rag_config : RAGConfig = rag.config

    msg = "Как войти в eduroam? Можете также подсказать, как восстановить студенческий билет? " \
            "Студент тут спрашивает. Сделайте ещё выгрузку отчисленных за 2026 год."
    questions = [
        "Как войти в eduroam?",
        "Как восстановить студенческий билет?"
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС.",
        "Положите компьютерную мышь под подушку, три раза похлопайте - и всё будет."
    ]
    rag.add_answers(questions, answers)
    quan_ids = [quan_dao.search_by_question(q).id for q in questions]

    original_quans = quan_dao.search_by_ids(quan_ids)
    modified_quans = [Quan(i.quan.question, i.quan.answer, 0, datetime.date.today()) for i in original_quans]
    modified_quans[0].rating = rag_config.max_rating - rag_config.approvement_bonus / 4
    modified_quans[1].rating = rag_config.min_rating + rag_config.replaced_fine / 4
    quan_dao.update_answer(original_quans[0].id, modified_quans[0])
    quan_dao.update_answer(original_quans[1].id, modified_quans[1])

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, i[0], i[1], [i[2]]) for i in zip(questions, answers, quan_ids)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_ids[0], None, None, RAGReviewSubanswerMark.APPROVED),
                                RAGReviewSubanswer(subans_ids[1], questions[1], "Чтобы восстановить студенческий билет, нужно обратиться в свой деканат.", RAGReviewSubanswerMark.REPLACED)])
    rag.review(options)

    updated_quans = quan_dao.search_by_ids(quan_ids)
    assert updated_quans[0].quan.rating == rag_config.max_rating, "Upper rating bound exceeded."
    assert updated_quans[1].quan.rating == rag_config.min_rating, "Lower rating bound exceeded."

def test_review_rating_date_update(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao

    msg = "Как войти в eduroam?"
    questions = [
        "Как войти в eduroam?"
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС."
    ]
    rag.add_answers(questions, answers)
    quan_ids = [quan_dao.search_by_question(q).id for q in questions]

    original_quan = quan_dao.search_by_ids(quan_ids)[0]
    modified_quan = Quan(original_quan.quan.question, original_quan.quan.answer, original_quan.quan.rating, datetime.date.min)
    quan_dao.update_answer(original_quan.id, modified_quan)

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, i[0], i[1], [i[2]]) for i in zip(questions, answers, quan_ids)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                               [RAGReviewSubanswer(subans_ids[0], None, None, RAGReviewSubanswerMark.APPROVED)])
    rag.review(options)

    updated_quans = [quan_dao.search_by_question(q) for q in questions]
    assert updated_quans[0].quan.rating_updated == datetime.date.today(), "The date of the last rating update must be updated."

def test_review_new_quan(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao

    msg = "Как войти в eduroam? Можете также подсказать, как восстановить студенческий билет? " \
            "Студент тут спрашивает. Сделайте ещё выгрузку отчисленных за 2026 год."
    questions = [
        "Как войти в eduroam?",
        "Как восстановить студенческий билет?",
        "Сделать выгрузку отчисленных за 2026 год."
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС.",
        "Положите компьютерную мышь под подушку, три раза похлопайте - и всё будет.",
        "Выгрузка сделана."
    ]

    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, i[0], i[1], []) for i in zip(questions, answers)])
    subans_ids = [i.subans_id for i in dialog_dao.get_subanswers(dialog.dialog_id)]

    options = RAGReviewOptions(dialog.dialog_id, False,
                                [RAGReviewSubanswer(subans_ids[0], questions[0], "Решай проблему сам.", RAGReviewSubanswerMark.APPROVED),
                                RAGReviewSubanswer(subans_ids[1], questions[1], "Чтобы восстановить студенческий билет, нужно обратиться в свой деканат.", RAGReviewSubanswerMark.REPLACED),
                                RAGReviewSubanswer(subans_ids[2], questions[2], "Решай проблему сам.", RAGReviewSubanswerMark.CONFIRMED)])
    rag.review(options)

    quans = [quan_dao.search_by_question(q) for q in questions]
    assert quans[0] is None, "New quans should not be created for APPROVED."
    assert quans[1] is not None, "New quans should be created for REPLACED."
    assert quans[2] is None, "New quans should not be created for CONFIRMED."

def test_regenerate_fine(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao

    msg = "Как войти в eduroam?"

    questions = [
        "Как войти в eduroam?",
        "Не могу войти в eduroam?"
    ]
    answers = [
        "Используйте логин в " \
        "формате XXXXXXXX@bsuir.by, где XXXXXXXX - номер Вашего студенческого " \
        "билета, и пароль от ИИС.",
        "Поплачьте в подушку - мы ничего сделать не можем."
    ]

    rag.add_answers(questions, answers)
    old_quans = [quan_dao.search_by_question(q) for q in questions]
    
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, msg, answers[0], [i.id for i in old_quans])])
    subans = dialog_dao.get_subanswers(dialog.dialog_id)[0]

    rag.regenerate(RAGRegenerateOptions(subans.subans_id, None, RAGRegenerateStrategies.FINE))
    new_quans = [quan_dao.search_by_question(q) for q in questions]

    assert new_quans[0].quan.rating < old_quans[0].quan.rating, "FINE strategy must reduce rating."
    assert new_quans[1].quan.rating > new_quans[0].quan.rating, "Fines must be issued according to similarity."

def test_regenerate_sampling(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao

    msg = "Не получается войти в eduroam"

    questions = [
        "Как войти в eduroam?",
        "Не могу войти в eduroam",
        "Не могу подключиться к eduroam"
    ]
    answers = [
        "Логин для eduroam - это ваш студенческий билет с @bsuir.by, а пароль совпадает с тем, что у вас в ИИС.",
        "Как вы вводили данные? Логин - это ваша студенческая почта, а пароль из ИИС.",
        "Здравствуйте. Сеть eduroam временно недоступна. Сейчас проводятся технические работы."
    ]

    rag.add_answers(questions, answers)
    old_quans = [quan_dao.search_by_question(q) for q in questions]
    
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, msg, answers[0], [i.id for i in old_quans])])
    subans = dialog_dao.get_subanswers(dialog.dialog_id)[0]

    ans1 = rag.regenerate(RAGRegenerateOptions(subans.subans_id, None, RAGRegenerateStrategies.SAMPLING))
    new_quans = [quan_dao.search_by_question(q) for q in questions]

    assert new_quans[0].quan.rating == old_quans[0].quan.rating, "SAMPLING strategy must not affect rating."
    assert new_quans[1].quan.rating == old_quans[1].quan.rating, "SAMPLING strategy must not affect rating."

    test_answers = set()
    test_answers.add(ans1.answer)

    for _ in range(8):
        test_answers.add(rag.regenerate(RAGRegenerateOptions(subans.subans_id, None, RAGRegenerateStrategies.SAMPLING)).answer)

    assert len(test_answers) > 1, "Regeneration results should be different."

def test_regenerate_wrong_id(rag_mem_dial_mem_quan_without_fading):
    rag : RAG = rag_mem_dial_mem_quan_without_fading
    dialog_dao : BaseDialogDAO = rag.dialog_dao
    quan_dao : BaseQuanDAO = rag.quan_dao

    msg = "Не получается войти в eduroam"

    questions = [
        "Как войти в eduroam?"
    ]
    answers = [
        "Логин для eduroam - это ваш студенческий билет с @bsuir.by, а пароль совпадает с тем, что у вас в ИИС."
    ]

    rag.add_answers(questions, answers)
    
    dialog = dialog_dao.create_dialog(Dialog(0, DialogStates.REVIEW, 1))
    dialog_dao.add_messages(dialog.dialog_id, [DialogMessage(0, dialog.dialog_id, msg, DialogMessageOrigins.USER)])
    dialog_dao.set_subanswers(dialog.dialog_id, [DialogSubanswer(0, dialog.dialog_id, msg, answers[0], [])])
    subans = dialog_dao.get_subanswers(dialog.dialog_id)[0]

    with pytest.raises(ServiceObjectNotFoundException):
        rag.regenerate(RAGRegenerateOptions(subans.subans_id + 1, None, RAGRegenerateStrategies.SAMPLING))