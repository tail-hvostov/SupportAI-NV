import pytest
from support_ai.dao.dao_exceptions import DAOConflictException, DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.dialog.structs import (
    DialogStates,
    DialogMessageOrigins,
    DialogSubanswerStates
)

test_params = {
    "argnames":     ["dao_type"],
    "argvalues":    [
                        (MemDialogDAO,)
                    ],
    "ids":          [
                        "MemDialogDAO"
                    ]
}

@pytest.mark.parametrize(**test_params)
def test_create_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    old_count = instance.get_dialog_count()
    dialog = instance.create_dialog()
    new_count = instance.get_dialog_count()

    assert dialog.state == DialogStates.AWAIT_REQUESTS, f"Wrong dialog initial state. Actual: {dialog.state}. Expected: {DialogStates.AWAIT_REQUESTS}"
    assert 1 == (new_count - old_count), f"Create dialog must create 1 dialog. Actual count: {new_count}. Expected: {old_count + 1}."
    assert len(instance.get_last_messages(dialog.dialog_id, None)) == 0, "New dialog must not have messages."

@pytest.mark.parametrize(**test_params)
def test_get_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    dialog = instance.create_dialog()
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "Value from get_dialog must match the original one."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_delete_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()
    
    dialog = instance.create_dialog()
    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_get_dialog_count(dao_type):
    instance : BaseDialogDAO = dao_type()

    count1 = instance.get_dialog_count()
    dialog1 = instance.create_dialog()
    instance.create_dialog()
    count2 = instance.get_dialog_count()
    assert count2 == (2 + count1), f"Wrong dialog count. Actual: {count2}. Expected: {count1 + 2}."

    instance.delete_dialog(dialog1.dialog_id)
    count3 = instance.get_dialog_count()
    assert count3 == (count2 - 1), f"Wrong dialog count. Actual: {count3}. Expected: {count2 - 1}."

@pytest.mark.parametrize(**test_params)
def test_continue_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    requests = ["lorem", "ipsum"]
    quans = [("dolor", "sit")]
    dialog = instance.create_dialog()
    instance.continue_dialog(dialog.dialog_id, requests, quans)

    messages = instance.get_last_messages(dialog.dialog_id, None)
    assert 2 == len(messages), "Dialog must contain two messages."
    for i in range(len(messages)):
        assert messages[i].content == requests[i], "Wrong message content."
        assert messages[i].origin == DialogMessageOrigins.USER, "Wrong message origin."
    subanswers = instance.get_subanswers(dialog.dialog_id, False)
    for i in range(len(quans)):
        assert (subanswers[i].question == quans[i][0]) and (subanswers[i].answer == quans[i][1]), "Wrong subanswer content."
        assert subanswers[i].state == DialogSubanswerStates.NOT_EVALUATED, "Wrong message state."

    with pytest.raises(DAOConflictException):
        instance.continue_dialog(dialog.dialog_id, ["lorem"], [("ipsum", "dolor")])

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.continue_dialog(dialog.dialog_id, ["lorem"], [("ipsum", "dolor")])

@pytest.mark.parametrize(**test_params)
def test_get_last_messages(dao_type):
    instance : BaseDialogDAO = dao_type()

    requests = ["lorem", "ipsum"]
    quans = [("dolor", "sit")]
    dialog = instance.create_dialog()
    assert 0 == len(instance.get_last_messages(dialog.dialog_id)), "Dialog must be empty."

    instance.continue_dialog(dialog.dialog_id, requests, quans)

    messages = instance.get_last_messages(dialog.dialog_id, None)
    assert 2 == len(messages), "Dialog must contain two messages."
    for i in range(len(messages)):
        assert messages[i].content == requests[i], "Wrong message content."
        assert messages[i].origin == DialogMessageOrigins.USER, "Wrong message origin."
    messages2 = instance.get_last_messages(dialog.dialog_id, 1)
    assert 1 == len(messages2), "One message must be returned."
    assert messages2[0] == messages[1], "The last message must be returned."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_last_messages(dialog.dialog_id, None)

@pytest.mark.parametrize(**test_params)
def test_get_dialog_subanswers(dao_type):
    instance : BaseDialogDAO = dao_type()

    requests = ["lorem", "ipsum"]
    quans = [("dolor", "sit")]
    dialog = instance.create_dialog()
    assert 0 == len(instance.get_subanswers(dialog.dialog_id)), "Dialog must be empty."

    instance.continue_dialog(dialog.dialog_id, requests, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id, False)
    for i in range(len(quans)):
        assert (subanswers[i].question == quans[i][0]) and (subanswers[i].answer == quans[i][1]), "Wrong subanswer content."
        assert subanswers[i].state == DialogSubanswerStates.NOT_EVALUATED, "Wrong message state."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.continue_dialog(dialog.dialog_id, ["lorem"], [("ipsum", "dolor")])
