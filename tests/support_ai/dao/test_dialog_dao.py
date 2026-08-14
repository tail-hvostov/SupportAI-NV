import pytest
from support_ai.dao.dao_exceptions import DAOObjectNotFoundException
from support_ai.dao.dialog.base_dialog_dao import BaseDialogDAO
from support_ai.dao.dialog.mem_dialog_dao import MemDialogDAO
from support_ai.dao.dialog.structs import (
    Dialog,
    DialogMessage,
    DialogStates,
    DialogMessageOrigins,
    DialogSubanswer,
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

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    old_count = instance.get_dialog_count()
    dialog = instance.create_dialog(sample)
    new_count = instance.get_dialog_count()
    sample.dialog_id = dialog.dialog_id

    assert dialog == sample, f"Saved dialog must match the original one."
    assert 1 == (new_count - old_count), f"Create dialog must create 1 dialog. Actual count: {new_count}. Expected: {old_count + 1}."
    assert len(instance.get_last_messages(dialog.dialog_id, None)) == 0, "New dialog must not have messages."
    assert len(instance.get_subanswers(dialog.dialog_id)) == 0, "New dialog must not have subanswers."

    dialog2 = instance.create_dialog(sample)
    assert dialog.dialog_id != dialog2.dialog_id, "Dialog ids must be different."

@pytest.mark.parametrize(**test_params)
def test_get_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "Value from get_dialog must match the original one."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_delete_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)
    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_dialog(dialog.dialog_id)

@pytest.mark.parametrize(**test_params)
def test_get_dialog_count(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    count1 = instance.get_dialog_count()
    dialog1 = instance.create_dialog(sample)
    instance.create_dialog(sample)
    count2 = instance.get_dialog_count()
    assert count2 == (2 + count1), f"Wrong dialog count. Actual: {count2}. Expected: {count1 + 2}."

    instance.delete_dialog(dialog1.dialog_id)
    count3 = instance.get_dialog_count()
    assert count3 == (count2 - 1), f"Wrong dialog count. Actual: {count3}. Expected: {count2 - 1}."

'''
@pytest.mark.parametrize(**test_params)
def test_continue_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    requests = ["lorem", "ipsum"]
    quans = [("dolor", "sit")]
    dialog = instance.create_dialog(sample)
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
'''

@pytest.mark.parametrize(**test_params)
def test_get_last_messages(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)
    requests = [DialogMessage(0, dialog.dialog_id, "lorem", DialogMessageOrigins.USER), DialogMessage(0, dialog.dialog_id, "ipsum", DialogMessageOrigins.SUPPORT)]
    assert 0 == len(instance.get_last_messages(dialog.dialog_id)), "Dialog must be empty."

    instance.add_messages(dialog.dialog_id, requests)

    messages = instance.get_last_messages(dialog.dialog_id, None)
    assert 2 == len(messages), "Dialog must contain two messages."
    for i in range(len(messages)):
        requests[i].msg_id = messages[i].msg_id
        assert messages[i] == requests[i], "Wrong message fields."
    messages2 = instance.get_last_messages(dialog.dialog_id, 1)
    assert 1 == len(messages2), "One message must be returned."
    assert messages2[0] == messages[1], "The last message must be returned."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_last_messages(dialog.dialog_id, None)

@pytest.mark.parametrize(**test_params)
def test_get_subanswers(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", DialogSubanswerStates.CONFIRMED),
             DialogSubanswer(0, dialog.dialog_id, "amet", "sit", DialogSubanswerStates.REPLACED)]
    assert 0 == len(instance.get_subanswers(dialog.dialog_id)), "Dialog must be empty."

    instance.set_subanswers(dialog.dialog_id, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id, False)
    for i in range(len(quans)):
        quans[i].subans_id = subanswers[i].subans_id
        assert subanswers[i] == quans[i], "Wrong subanswer fields."

    subanswers = instance.get_subanswers(dialog.dialog_id, True)
    assert 0 == len(subanswers), "Evaluated answers must be removed."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.get_subanswers(dialog.dialog_id, False)

@pytest.mark.parametrize(**test_params)
def test_update_dialog(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)

    dialog.state = DialogStates.SUBANSWER_REVIEW
    instance.update_dialog(dialog)
    dialog2 = instance.get_dialog(dialog.dialog_id)
    assert dialog == dialog2, "New value must match the updated."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.update_dialog(dialog)

@pytest.mark.parametrize(**test_params)
def test_add_messages(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)
    requests = [DialogMessage(0, dialog.dialog_id, "lorem", DialogMessageOrigins.USER), DialogMessage(0, dialog.dialog_id, "ipsum", DialogMessageOrigins.SUPPORT)]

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
def test_set_dialog_subanswers(dao_type):
    instance : BaseDialogDAO = dao_type()

    sample = Dialog(0, DialogStates.FINAL_REVIEW)
    dialog = instance.create_dialog(sample)
    quans = [DialogSubanswer(0, dialog.dialog_id, "dolor", "sit", DialogSubanswerStates.CONFIRMED),
             DialogSubanswer(0, dialog.dialog_id, "amet", "sit", DialogSubanswerStates.REPLACED)]

    instance.set_subanswers(dialog.dialog_id, quans)
    
    subanswers = instance.get_subanswers(dialog.dialog_id, False)
    ids = set()
    for i in range(len(quans)):
        quans[i].subans_id = subanswers[i].subans_id
        ids.add(subanswers[i].subans_id)
        assert subanswers[i] == quans[i], "Wrong subanswer fields."
    assert len(ids) == len(quans), "Ids must be different."

    quans.reverse()
    instance.set_subanswers(dialog.dialog_id, quans)
    subanswers = instance.get_subanswers(dialog.dialog_id, False)
    for i in range(len(quans)):
        quans[i].subans_id = subanswers[i].subans_id
        assert subanswers[i] == quans[i], "Wrong subanswer fields."

    instance.delete_dialog(dialog.dialog_id)
    with pytest.raises(DAOObjectNotFoundException):
        instance.set_subanswers(dialog.dialog_id, quans)