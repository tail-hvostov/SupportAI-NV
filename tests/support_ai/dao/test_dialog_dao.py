import pytest
from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.dialog.mysql_dialog_dao import MySQLDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogStates,
    DialogMessageOrigins,
    DialogSubanswer
)
from support_ai.dao.sqlalchemy import SQLAlchemyConfig, create_sqlalchemy_engine

def __empty_init_factory() -> dict:
    return {}

def __sqlite_init_factory() -> dict:
    options = SQLAlchemyConfig(
        user="root",
        password="11111111",
        db_name="test",
        in_memory=True
    )
    engine = create_sqlalchemy_engine(options)
    return {"engine": engine}

test_params = {
    "argnames":     ["dao_type", "init_factory"],
    "argvalues":    [
                        (MemDialogDAO, __empty_init_factory),
                        (MySQLDialogDAO, __sqlite_init_factory)
                    ],
    "ids":          [
                        "MemDialogDAO",
                        "MySQLDialogDAO"
                    ]
}

@pytest.mark.parametrize(**test_params)
def test_create_dialog(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 4)
    old_count = instance.get_dialog_count()
    dialog = instance.create_dialog(sample)
    new_count = instance.get_dialog_count()
    sample.dialog_id = dialog.dialog_id

    assert dialog == sample, f"Saved dialog must match the original one."
    assert 1 == (new_count - old_count), f"Create dialog must create 1 dialog. Actual count: {new_count}. Expected: {old_count + 1}."
    assert len(instance.get_last_messages(dialog.dialog_id, None)) == 0, "New dialog must not have messages."
    assert len(instance.get_subanswers(dialog.dialog_id)) == 0, "New dialog must not have subanswers."
    assert 4 == dialog.msg_stack, "msg_stack must be 4."

    dialog2 = instance.create_dialog(sample)
    assert dialog.dialog_id != dialog2.dialog_id, "Dialog ids must be different."

@pytest.mark.parametrize(**test_params)
def test_get_dialog(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 4)
    dialog = instance.create_dialog(sample)
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "Value from get_dialog must match the original one."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_delete_dialog(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 5)
    dialog = instance.create_dialog(sample)
    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_get_dialogs(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    true_dialogs : list[Dialog] = []

    sample = Dialog(0, DialogStates.AWAIT_REQUESTS, 5)
    dialog = instance.create_dialog(sample)
    true_dialogs.append(dialog)
    sample = Dialog(0, DialogStates.REVIEW, 5)
    dialog = instance.create_dialog(sample)
    true_dialogs.append(dialog)
    if true_dialogs[1].dialog_id < true_dialogs[0].dialog_id:
        temp = true_dialogs[0]
        true_dialogs[0] = true_dialogs[1]
        true_dialogs[1] = temp

    actual_dialogs = instance.get_dialogs()
    if actual_dialogs[1].dialog_id < actual_dialogs[0].dialog_id:
        temp = actual_dialogs[0]
        actual_dialogs[0] = actual_dialogs[1]
        actual_dialogs[1] = temp

    assert len(actual_dialogs) == len(true_dialogs), "List does not match the returned values."
    for true, actual in zip(true_dialogs, actual_dialogs):
        assert true == actual, "List does not match the returned values."

    instance.delete_dialog(dialog.dialog_id)
    true_dialogs.remove(dialog)
    actual_dialogs = instance.get_dialogs()

    assert len(actual_dialogs) == len(true_dialogs), "List must not include deleted dialogs."
    for true, actual in zip(true_dialogs, actual_dialogs):
        assert true == actual, "List must not include deleted dialogs."

@pytest.mark.parametrize(**test_params)
def test_get_dialog_count(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 2)
    count1 = instance.get_dialog_count()
    dialog1 = instance.create_dialog(sample)
    instance.create_dialog(sample)
    count2 = instance.get_dialog_count()
    assert count2 == (2 + count1), f"Wrong dialog count. Actual: {count2}. Expected: {count1 + 2}."

    instance.delete_dialog(dialog1.dialog_id)
    count3 = instance.get_dialog_count()
    assert count3 == (count2 - 1), f"Wrong dialog count. Actual: {count3}. Expected: {count2 - 1}."

@pytest.mark.parametrize(**test_params)
def test_get_last_messages(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 4)
    dialog = instance.create_dialog(sample)
    requests = [
        DialogMessage(0, dialog.dialog_id, "lorem", DialogMessageOrigins.USER),
        DialogMessage(0, dialog.dialog_id, "ipsum", DialogMessageOrigins.SUPPORT),
        DialogMessage(0, dialog.dialog_id, "dolor", DialogMessageOrigins.SUPPORT)
    ]
    assert 0 == len(instance.get_last_messages(dialog.dialog_id)), "Dialog must be empty."

    instance.add_messages(dialog.dialog_id, requests)

    messages = instance.get_last_messages(dialog.dialog_id, None)
    assert len(requests) == len(messages), f"Dialog must contain {len(requests)} messages."
    for i in range(len(messages)):
        requests[i].msg_id = messages[i].msg_id
        assert messages[i] == requests[i], "Wrong message fields."

    messages = instance.get_last_messages(dialog.dialog_id, 2)
    assert 2 == len(messages), "Two messages must be returned."
    for i in range(len(messages)):
        requests[i + 1].msg_id = messages[i].msg_id
        assert messages[i] == requests[i + 1], "Wrong message fields."

@pytest.mark.parametrize(**test_params)
def test_get_subanswers(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 6)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", ["xxx"]),
             DialogSubanswer(0, dialog.dialog_id, "amet", "sit", ["yyy", "zzz"])]
    assert 0 == len(instance.get_subanswers(dialog.dialog_id)), "Dialog must be empty."

    instance.set_subanswers(dialog.dialog_id, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id)
    for i in range(len(quans)):
        quans[i].subans_id = subanswers[i].subans_id
        assert subanswers[i] == quans[i], "Wrong subanswer fields."

@pytest.mark.parametrize(**test_params)
def test_update_dialog(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 1)
    dialog = instance.create_dialog(sample)

    dialog.state = DialogStates.REVIEW
    dialog.msg_stack = 5
    instance.update_dialog(dialog)
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "New value must match the updated."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.update_dialog(dialog)

@pytest.mark.parametrize(**test_params)
def test_add_messages(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 2)
    dialog = instance.create_dialog(sample)
    requests = [DialogMessage(0, dialog.dialog_id, "lorem", DialogMessageOrigins.USER),
                DialogMessage(0, dialog.dialog_id, "ipsum", DialogMessageOrigins.SUPPORT)]

    instance.add_messages(dialog.dialog_id, requests)

    messages = instance.get_last_messages(dialog.dialog_id, None)
    assert 2 == len(messages), "Dialog must contain two messages."
    ids = set()
    for i in range(len(messages)):
        requests[i].msg_id = messages[i].msg_id
        assert messages[i] == requests[i], "Wrong message fields."
        ids.add(messages[i].msg_id)
    assert len(ids) == len(messages), "Message ids must be different."

    instance.add_messages(dialog.dialog_id, requests)
    messages = instance.get_last_messages(dialog.dialog_id, None)
    assert 4 == len(messages), "Dialog must contain four messages."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.add_messages(dialog.dialog_id, requests)

@pytest.mark.parametrize(**test_params)
def test_set_dialog_subanswers(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)

    sample = Dialog(0, DialogStates.REVIEW, 4)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", ["xxx"]),
             DialogSubanswer(0, dialog.dialog_id, "amet", "sit", ["yyy", "zzz"])]

    instance.set_subanswers(dialog.dialog_id, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id)
    ids = set()
    for i in range(len(quans)):
        quans[i].subans_id = subanswers[i].subans_id
        ids.add(subanswers[i].subans_id)
        assert subanswers[i] == quans[i], "Wrong subanswer fields."
    assert len(ids) == len(quans), "Ids must be different."

    quans.reverse()
    instance.set_subanswers(dialog.dialog_id, quans)
    subanswers = instance.get_subanswers(dialog.dialog_id)
    for i in range(len(quans)):
        quans[i].subans_id = subanswers[i].subans_id
        assert subanswers[i] == quans[i], "Wrong subanswer fields."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.set_subanswers(dialog.dialog_id, quans)

@pytest.mark.parametrize(**test_params)
def test_pop_messages(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)
    
    sample = Dialog(0, DialogStates.REVIEW, 2)
    dialog = instance.create_dialog(sample)
    requests = [DialogMessage(0, dialog.dialog_id, "lorem", DialogMessageOrigins.USER),
                DialogMessage(0, dialog.dialog_id, "ipsum", DialogMessageOrigins.SUPPORT)]
    instance.add_messages(dialog.dialog_id, requests)

    instance.pop_messages(dialog.dialog_id, 3)
    assert 0 == len(instance.get_last_messages(dialog.dialog_id)), "Conversation must be empty."

    instance.add_messages(dialog.dialog_id, requests)
    instance.pop_messages(dialog.dialog_id, 1)
    messages = instance.get_last_messages(dialog.dialog_id)
    assert 1 == len(messages), "There must be one message."
    assert messages[0].content == "lorem"

@pytest.mark.parametrize(**test_params)
def test_get_subanswer(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)
    
    sample = Dialog(0, DialogStates.REVIEW, 4)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", ["xxx"]),
                DialogSubanswer(0, dialog.dialog_id, "amet", "sit", ["yyy", "zzz"])]

    instance.set_subanswers(dialog.dialog_id, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id)
    exp_subans = subanswers[1]

    act_subans = instance.get_subanswer(exp_subans.subans_id)
    assert act_subans == exp_subans, "Values must be equal."

    instance.set_subanswers(dialog.dialog_id, quans)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_subanswer(exp_subans.subans_id)

@pytest.mark.parametrize(**test_params)
def test_subanswer_existence(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)
        
    sample = Dialog(0, DialogStates.REVIEW, 4)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", ["xxx"]),
                DialogSubanswer(0, dialog.dialog_id, "amet", "sit", ["yyy", "zzz"])]

    instance.set_subanswers(dialog.dialog_id, quans)
    subanswers = instance.get_subanswers(dialog.dialog_id)
    exp_subans = subanswers[1]
    instance.set_subanswers(dialog.dialog_id, quans)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_subanswer(exp_subans.subans_id)

    instance.set_subanswers(dialog.dialog_id, quans)
    subanswers = instance.get_subanswers(dialog.dialog_id)
    exp_subans = subanswers[1]
    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_subanswer(exp_subans.subans_id)

@pytest.mark.parametrize(**test_params)
def test_update_subanswer(dao_type, init_factory):
    init_args : dict = init_factory()
    instance : BaseDialogDAO = dao_type(**init_args)
    
    sample = Dialog(0, DialogStates.REVIEW, 4)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", ["xxx"]),
                DialogSubanswer(0, dialog.dialog_id, "amet", "sit", ["yyy", "zzz"])]

    instance.set_subanswers(dialog.dialog_id, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id)
    test_subans = subanswers[1]
    test_subans.question = "qqq"
    test_subans.answer = "sss"
    test_subans.quan_ids = []
    instance.update_subanswer(test_subans)

    act_subans = instance.get_subanswer(test_subans.subans_id)
    assert act_subans == test_subans, "Subanswer should have been updated."

    new_subanswers = instance.get_subanswers(dialog.dialog_id)
    assert len(new_subanswers) == len(subanswers)
    new_subanswers.index(test_subans)

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.update_subanswer(test_subans)